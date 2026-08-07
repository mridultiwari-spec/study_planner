from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model

CustomUser = get_user_model()


def get_effective_today():
    """
    Returns today's date adjusted for 4:00 AM cutover.
    If current time is before 4:00 AM, we consider it as previous day.
    This ensures that studying at 3:00 AM counts for the previous day.
    """
    now = timezone.now()
    cutover_hour = 4 
    
    if now.hour < cutover_hour:
        return (now - timedelta(days=1)).date()
    return now.date()


def update_user_streak(user_profile):
    """
    Update user's streak when a task is completed.
    Only called when a task is marked as completed.
    
    Streak Rules (2-day grace period):
    - If user studies today, streak continues
    - If user skipped 1 day (studied yesterday), streak continues
    - If user skipped 2 days (last study was 2 days ago), streak continues 
      (2-day grace period)
    - If user skips 3+ days (last study was 3+ days ago), streak resets to 1
    
    Example:
    Day 1: Study ✅ → Streak = 1
    Day 2: Study ✅ → Streak = 2
    Day 3: Skip ❌ → Streak = 2 (still active)
    Day 4: Study ✅ → Streak = 3 (continued, 1 day gap)
    Day 5: Skip ❌ → Streak = 3 (still active)
    Day 6: Skip ❌ → Streak = 3 (still active, 2 day gap allowed)
    Day 7: Study ✅ → Streak = 4 (continued, 2 day gap)
    Day 8: Skip ❌ → Streak = 4 (still active)
    Day 9: Skip ❌ → Streak = 4 (still active)
    Day 10: Skip ❌ → Streak = 0 (RESET! 3 day gap)
    Day 11: Study ✅ → Streak = 1 (new streak starts)
    """
    if not user_profile:
        return 0
    
    today = get_effective_today()
    last_study = user_profile.last_study_date
    
    if not last_study:
        user_profile.current_streak = 1
        user_profile.longest_streak = 1
    
    elif (today - last_study).days == 0:
        pass 
    
   
    elif 0 < (today - last_study).days <= 2:
        user_profile.current_streak += 1
        
        
        if user_profile.current_streak > user_profile.longest_streak:
            user_profile.longest_streak = user_profile.current_streak
    
    
    else:
        user_profile.current_streak = 1
    
    
    user_profile.last_study_date = today
    user_profile.streak_updated_at = timezone.now()
    user_profile.save()
    
    return user_profile.current_streak


def get_streak_status(user_profile):
    """
    Get current streak status without updating it.
    Useful for displaying streak information on dashboard.
    """
    if not user_profile:
        return {
            'current_streak': 0,
            'longest_streak': 0,
            'studied_today': False,
            'streak_at_risk': False,
            'will_reset_today': False,
            'last_study_date': None,
            'days_since_last_study': None
        }
    
    today = get_effective_today()
    last_study = user_profile.last_study_date
    
    if not last_study:
        return {
            'current_streak': 0,
            'longest_streak': 0,
            'studied_today': False,
            'streak_at_risk': False,
            'will_reset_today': False,
            'last_study_date': None,
            'days_since_last_study': None
        }
    
    days_since = (today - last_study).days if last_study else None
    studied_today = days_since == 0 if days_since is not None else False
    
    
    at_risk = days_since in [1, 2] if days_since is not None else False
    
    
    will_reset_today = days_since == 2 if days_since is not None else False
    
    return {
        'current_streak': user_profile.current_streak,
        'longest_streak': user_profile.longest_streak,
        'studied_today': studied_today,
        'streak_at_risk': at_risk,
        'will_reset_today': will_reset_today,
        'last_study_date': last_study,
        'days_since_last_study': days_since
    }


def get_streak_history(user_profile, days=30):
    """
    Get daily study history for streak visualization.
    Returns a list of dates with boolean indicating if user studied.
    """
    if not user_profile:
        return []
    
    start_date = get_effective_today() - timedelta(days=days)
    
   
    history = user_profile.daily_history.filter(
        entry_date__gte=start_date,
        completed_tasks__gt=0
    ).values_list('entry_date', flat=True)
    
   
    studied_dates = set(history)
    
    
    result = []
    for i in range(days + 1):
        date = start_date + timedelta(days=i)
        result.append({
            'date': date,
            'studied': date in studied_dates
        })
    
    return result