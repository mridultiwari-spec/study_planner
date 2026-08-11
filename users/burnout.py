from datetime import timedelta
from django.utils import timezone

from .models import (
    Plan, DailyHistory, ChapterRevision,
    BurnoutSignalSnapshot, RecoveryWeekState, TierNotificationLog,
)

DRAINED_MOODS = {'STRESSED', 'TIRED'}
LOOKBACK_DAYS = 14
MIN_STREAK_FOR_SIGNAL = 3
HARD_RATING_WINDOW_DAYS = 7
HARD_RATING_THRESHOLD_PERCENT = 60
HARD_RATING_MIN_SAMPLE = 3
RECOVERY_COOLDOWN_DAYS = 3
STEADY_STREAK_TARGET = 3


def _walk_consecutive_qualifying_days(profile, effective_today, day_predicate,
                                       max_lookback_days=LOOKBACK_DAYS, floor_date=None):
    start_date = effective_today - timedelta(days=max_lookback_days)
    if floor_date and floor_date > start_date:
        start_date = floor_date
    end_date = effective_today - timedelta(days=1)
    if end_date < start_date:
        return 0

    plans = {
        p.plan_date: p
        for p in Plan.objects.filter(
            user=profile, plan_date__gte=start_date, plan_date__lte=end_date,
            plan_type='REGULAR', total_study_hours__isnull=False,
        )
    }
    histories = {
        h.entry_date: h
        for h in DailyHistory.objects.filter(
            user=profile, entry_date__gte=start_date, entry_date__lte=end_date,
        )
    }

    count = 0
    current = end_date
    while current >= start_date:
        plan = plans.get(current)
        if plan is None:
            current -= timedelta(days=1)
            continue
        history = histories.get(current)
        result = day_predicate(plan, history)
        if result is _SKIP:
            current -= timedelta(days=1)
            continue
        if result:
            count += 1
            current -= timedelta(days=1)
        else:
            break
    return count


def _compute_drained_streak(profile, today):
    def predicate(plan, history):
        return plan.mood_at_creation in DRAINED_MOODS
    return _walk_consecutive_qualifying_days(profile, today, predicate)


def _compute_low_completion_streak(profile, today):
    
    def predicate(plan, history):
        if history is None:
            return None 
        return float(history.completion_percentage) < 30.0
    return _walk_consecutive_qualifying_days(profile, today, _neutral_wrap(predicate))


def _compute_steady_streak(profile, today, floor_date=None):
    def predicate(plan, history):
        return plan.mood_at_creation not in DRAINED_MOODS
    return _walk_consecutive_qualifying_days(
        profile, today, predicate, max_lookback_days=7, floor_date=floor_date
    )


def _neutral_wrap(predicate):
 
    def wrapped(plan, history):
        result = predicate(plan, history)
        if result is None:
            return _SKIP
        return result
    return wrapped


class _Skip:
    """Sentinel so the walk loop can distinguish 'skip this day' from False."""
    def __bool__(self):
        raise TypeError("skip sentinel used as bool - fix caller")


_SKIP = _Skip()


def _compute_hard_rating_stats(user, today):
   
    window_start = today - timedelta(days=HARD_RATING_WINDOW_DAYS)
    ratings = list(
        ChapterRevision.objects.filter(
            user=user,
            difficulty_rating__isnull=False,
            rated_at__date__gte=window_start,
            rated_at__date__lte=today,
        ).values_list('difficulty_rating', flat=True)
    )
    sample = len(ratings)
    if sample < HARD_RATING_MIN_SAMPLE:
        return False, 0.0, sample

    hard_count = sum(1 for r in ratings if r == 'HARD')
    percent = round((hard_count / sample) * 100, 1)
    return percent >= HARD_RATING_THRESHOLD_PERCENT, percent, sample


def compute_daily_snapshot(profile, today):
    drained_days = _compute_drained_streak(profile, today)
    low_completion_days = _compute_low_completion_streak(profile, today)
    hard_active, hard_percent, hard_sample = _compute_hard_rating_stats(profile.user, today)

    signal_1 = drained_days >= MIN_STREAK_FOR_SIGNAL
    signal_2 = low_completion_days >= MIN_STREAK_FOR_SIGNAL
    signal_3 = hard_active
    active_count = sum([signal_1, signal_2, signal_3])

    snapshot, _ = BurnoutSignalSnapshot.objects.update_or_create(
        user=profile, date=today,
        defaults={
            'signal_1_drained_streak': signal_1,
            'signal_2_low_completion_streak': signal_2,
            'signal_3_hard_rating_spike': signal_3,
            'drained_streak_days': drained_days,
            'low_completion_streak_days': low_completion_days,
            'hard_rating_percent_7d': hard_percent,
            'hard_rating_sample_size_7d': hard_sample,
            'active_signal_count': active_count,
            'tier': active_count,
        }
    )
    return snapshot


def sync_tier_notifications(profile, tier):
    
    if tier < 2:
        TierNotificationLog.objects.filter(user=profile, resolved=False).update(
            resolved=True, dismissed_at=timezone.now()
        )
        return False, None

    existing = TierNotificationLog.objects.filter(
        user=profile, tier=tier, resolved=False
    ).first()
    if existing:
        return False, existing

    TierNotificationLog.objects.filter(user=profile, resolved=False).update(
        resolved=True, dismissed_at=timezone.now()
    )
    entry = TierNotificationLog.objects.create(user=profile, tier=tier)
    return True, entry


def dismiss_tier_notification(profile, tier):
    TierNotificationLog.objects.filter(user=profile, tier=tier, resolved=False).update(
        resolved=True, dismissed_at=timezone.now(), response='DISMISSED'
    )


def get_active_recovery_state(profile):
    return RecoveryWeekState.objects.filter(user=profile, status='ACTIVE').first()


def start_recovery_week(profile, today):
    if get_active_recovery_state(profile):
        return None  # already in one

    last_completed = RecoveryWeekState.objects.filter(
        user=profile, status='COMPLETED'
    ).order_by('-end_date').first()
    if last_completed and last_completed.end_date and \
            (today - last_completed.end_date).days < RECOVERY_COOLDOWN_DAYS:
        return None

    state = RecoveryWeekState.objects.create(
        user=profile, status='ACTIVE', start_date=today,
        offered_at=timezone.now(), responded_at=timezone.now(),
    )
    TierNotificationLog.objects.filter(user=profile, tier=3, resolved=False).update(
        resolved=True, dismissed_at=timezone.now(), response='ACCEPTED'
    )
    return state


def _exit_recovery(state, today, reason):
    state.status = 'COMPLETED'
    state.end_date = today
    state.exit_reason = reason
    state.save(update_fields=['status', 'end_date', 'exit_reason', 'updated_at'])


def end_recovery_week_manual(profile, today):
    state = get_active_recovery_state(profile)
    if state:
        _exit_recovery(state, today, 'MANUAL')
    return state


def check_recovery_auto_exit(profile, today):
    
    state = get_active_recovery_state(profile)
    if not state:
        return None

    day_count = (today - state.start_date).days + 1
    if day_count > 7:
        _exit_recovery(state, today, 'DAYS_COMPLETED')
        return state

    if _compute_steady_streak(profile, today, floor_date=state.start_date) >= STEADY_STREAK_TARGET:
        _exit_recovery(state, today, 'STEADY_STREAK')
        return state

    return state


def run_daily_burnout_check(profile, effective_today):
  
    try:
        check_recovery_auto_exit(profile, effective_today)
        snapshot = compute_daily_snapshot(profile, effective_today)
        sync_tier_notifications(profile, snapshot.tier)
    except Exception as e:
        print(f"Burnout check error: {e}")
        import traceback
        traceback.print_exc()

def get_recovery_context(profile, today):
    state = get_active_recovery_state(profile)
    if not state:
        return False, None
    return True, state.day_number