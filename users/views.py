from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.messages import get_messages
from django.urls import reverse
from django.views import View
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import threading
from django.utils.translation import gettext_lazy as _
from django.db import models, close_old_connections
from django.utils import timezone
import calendar
from datetime import datetime, date, timedelta
from .forms import CustomUserCreationForm, UserProfileForm
from .models import (
    UserProfile, Subject, Chapter, UserChapterProgress, ChapterSubTopic,
    UserSubTopicProgress, DailyHistory, Plan, Task, Backlog,
    MoodChoices, PlanStatusChoices, TaskStatusChoices,
    BacklogPriorityChoices, BacklogStatusChoices, WeeklyLeaderboardCache,
    ChapterRevision, RevisionStatusChoices,
    _find_next_available_revision_slot, _get_next_upcoming_revision,
    _cascade_adjust_subsequent_revisions, _get_chapters_revised_today,
)
from .services.gemini_service import GeminiPlanGenerator
from .streak_utils import update_user_streak, get_streak_status, get_streak_history

CUTOVER_HOUR = 4

# How many due revisions get pulled into a single day's plan. Kept small
# on purpose - revisions are meant to be quick recall checks, not a
# second full study session, and capping this also caps how much of the
# day's hour budget gets reserved before Gemini even runs.
MAX_REVISIONS_PER_DAY = 2


def get_effective_today():
    """
    Single source of truth for 'what day is it, app-wise'.
    Before 4:00 AM local time we are still logically inside the previous
    calendar day - no new Plan should be offered, no new day considered
    'closeable' yet.
    """
    now = timezone.localtime()
    cutover = now.replace(hour=CUTOVER_HOUR, minute=0, second=0, microsecond=0)
    if now < cutover:
        return (now - timedelta(days=1)).date()
    return now.date()

def _get_hours_left_before_cutover():
    """
    Hours remaining (nearest 0.5) before the next 4:00 AM cutover.
    Shared by calculate_hours_api and the extra-revision APIs so the
    two paths can't drift apart.
    """
    now = timezone.localtime()
    cutover = now.replace(hour=CUTOVER_HOUR, minute=0, second=0, microsecond=0)
    if now < cutover:
        hours_left = (cutover - now).seconds / 3600
    else:
        tomorrow_cutover = cutover + timedelta(days=1)
        hours_left = (tomorrow_cutover - now).seconds / 3600
    return round(hours_left * 2) / 2

def get_week_start(ref_date):
    """
    Sunday-start week boundary. Sunday -> itself, Monday -> previous Sunday,
    Saturday -> the Sunday six days earlier.
    """
    days_since_sunday = (ref_date.weekday() + 1) % 7
    return ref_date - timedelta(days=days_since_sunday)


def get_weekly_summary(profile, effective_today):
    """
    Sunday -> Saturday rollup, computed live from Plan/Task each time it's
    needed. No separate weekly table required.
    
    Returns:
        - weekly_hours: Actual hours completed (not planned)
        - days_studied: Number of days with at least 1 completed task
    """
    week_start = get_week_start(effective_today)
    week_end = week_start + timedelta(days=6)

    plans = Plan.objects.filter(
        user=profile, plan_date__gte=week_start, plan_date__lte=week_end
    )

    weekly_hours = 0.0
    days_studied = 0
    
    for plan in plans:
        if plan.is_full_plan:
            weekly_hours += float(plan.completed_study_hours or 0)
            if Task.objects.filter(plan=plan, is_completed=True).exists():
                days_studied += 1

    return {
        'week_start': week_start,
        'week_end': week_end,
        'weekly_hours': round(weekly_hours, 1),
        'days_studied': days_studied,
    }


def create_or_update_daily_history(profile, plan, date_obj):
    """
    Create or update daily history for a specific date.
    """
    tasks = Task.objects.filter(plan=plan)
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(is_completed=True).count()
    completion_percentage = round((completed_tasks / total_tasks * 100), 2) if total_tasks > 0 else 0

    tasks_data = []
    for task in tasks:
        tasks_data.append({
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'subject': task.subject,
            'chapter': task.chapter,
            'estimated_hours': float(task.estimated_hours),
            'actual_hours': float(task.actual_hours) if task.actual_hours else None,
            'is_completed': task.is_completed,
            'status': task.status,
            'order': task.order,
            'sub_topic_ids': task.sub_topic_ids,
            'ai_generated': task.ai_generated,
        })

    history, created = DailyHistory.objects.update_or_create(
        user=profile,
        entry_date=date_obj,
        defaults={
            'data': {
                'plan_id': plan.id,
                'plan_name': plan.name,
                'mood': plan.mood_at_creation,
                'energy_level': plan.energy_level,
                'total_study_hours': float(plan.total_study_hours or 0),
                'completed_study_hours': float(plan.completed_study_hours or 0),
                'tasks': tasks_data,
                'completion_percentage': completion_percentage,
                'regeneration_count': plan.regeneration_count,
                'status': plan.status,
            },
            'mood': plan.mood_at_creation,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'completion_percentage': completion_percentage,
            'total_hours': plan.total_study_hours,
        }
    )

    return history


def _create_backlog_from_task(profile, plan, task, target_date):
    """
    Idempotently turn an incomplete task into a Backlog item.
    get_or_create keyed on `task` means calling this twice for the same
    task (e.g. sync runs on two page loads) never creates a duplicate.
    """
    recommendation = task.ai_recommendation or {}
    priority = recommendation.get('priority', BacklogPriorityChoices.MEDIUM)
    if priority not in dict(BacklogPriorityChoices.choices):
        priority = BacklogPriorityChoices.MEDIUM
    chapter_name = task.chapter
    if not chapter_name:
        title_lower = task.title.lower()
        if 'kinematics' in title_lower:
            chapter_name = 'Kinematics'
        elif 'laws of motion' in title_lower:
            chapter_name = 'Laws of Motion'
        elif 'work' in title_lower and 'energy' in title_lower:
            chapter_name = 'Work, Energy & Power'
        elif 'rotational' in title_lower:
            chapter_name = 'Rotational Motion'
        elif 'gravitation' in title_lower:
            chapter_name = 'Gravitation'
        elif 'thermodynamics' in title_lower:
            chapter_name = 'Thermodynamics'
        elif 'oscillation' in title_lower:
            chapter_name = 'Oscillations'
        elif 'waves' in title_lower:
            chapter_name = 'Waves'
        elif 'properties of matter' in title_lower:
            chapter_name = 'Properties of Matter'
        elif 'kinetic theory' in title_lower:
            chapter_name = 'Kinetic Theory of Gases'
        else:
            chapter_name = 'General'

    Backlog.objects.get_or_create(
        task=task,
        defaults={
            'user': profile,
            'plan': plan,
            'title': task.title,
            'description': task.description,
            'subject': task.subject,
            'chapter': chapter_name,
            'priority': priority,
            'status': BacklogStatusChoices.PENDING,
            'estimated_hours': task.estimated_hours,
            'target_date': target_date,
            'reason': f"Not completed on {plan.plan_date.strftime('%b %d, %Y')}",
        }
    )


def _resolve_backlogs_for_subject_chapter(profile, subject, chapter_name, sub_topic_ids=None):
    """
    When new work covers a subject/chapter, close out any open backlog
    items pointing at that same subject/chapter - the debt is caught up.
    Uses sub-topic matching for better accuracy.
    """
    if not chapter_name:
        return 0
    
    updated_count = 0
    updated_count = Backlog.objects.filter(
        user=profile,
        subject=subject,
        chapter=chapter_name,
        status__in=[BacklogStatusChoices.PENDING, BacklogStatusChoices.IN_PROGRESS],
    ).update(status=BacklogStatusChoices.RESOLVED, resolved_date=date.today())
    
    if updated_count > 0:
        print(f"✅ Resolved {updated_count} backlogs via exact chapter match: {chapter_name}")
        return updated_count
    backlogs = Backlog.objects.filter(
        user=profile,
        subject=subject,
        status__in=[BacklogStatusChoices.PENDING, BacklogStatusChoices.IN_PROGRESS],
    )
    
    for backlog in backlogs:
        if chapter_name.lower() in backlog.title.lower():
            backlog.status = BacklogStatusChoices.RESOLVED
            backlog.resolved_date = date.today()
            backlog.chapter = chapter_name
            backlog.save()
            updated_count += 1
            print(f"✅ Resolved backlog via title match: {backlog.title}")
    
    if updated_count > 0:
        return updated_count
    if sub_topic_ids:
        from .models import ChapterSubTopic
        subtopics = ChapterSubTopic.objects.filter(id__in=sub_topic_ids)
        subtopic_names = [s.name.lower() for s in subtopics]
        
        for backlog in backlogs:
            title_lower = backlog.title.lower()
            for subtopic in subtopic_names:
                if len(subtopic) > 5 and subtopic in title_lower:
                    backlog.status = BacklogStatusChoices.RESOLVED
                    backlog.resolved_date = date.today()
                    backlog.chapter = chapter_name
                    backlog.save()
                    updated_count += 1
                    print(f"✅ Resolved backlog via sub-topic match: {backlog.title} (matched: {subtopic})")
                    break
    
    return updated_count

def _reschedule_missed_revision(revision, effective_today):
    """
    A revision's Task never got completed before the day closed. Push
    the SAME revision (same number, same hours) to the next free day
    instead of leaving scheduled_date stuck in the past forever.
    Unlinking task=None lets _get_due_revisions() treat it as fresh
    once the new date arrives.
    """
    new_date = _find_next_available_revision_slot(
        revision.user, effective_today + timedelta(days=1)
    )
    revision.scheduled_date = new_date
    revision.status = RevisionStatusChoices.PENDING
    revision.task = None
    revision.save(update_fields=['scheduled_date', 'status', 'task', 'updated_at'])
    _cascade_adjust_subsequent_revisions(revision, effective_today)

def finalize_plan(profile, plan, effective_today):
    """
    Closes out one past, unfinalized plan:
      1. snapshot it into DailyHistory (captures true end-of-day state)
      2. turn incomplete tasks into Backlog items
      3. archive the plan so it's never reprocessed again

    Idempotent - safe to call even if it somehow runs twice, and has no
    dependency on how many days old the plan is.

    NOTE: incomplete revision tasks are deliberately skipped when
    building backlog items (see the `chapter_revision` guard below) -
    an unfinished revision rolls forward on its own via its
    ChapterRevision.status staying DUE and scheduled_date being in the
    past, so tomorrow's _get_due_revisions() picks it straight back up.
    Turning it into a Backlog item too would double-track the same debt.
    """
    if plan.status == PlanStatusChoices.ARCHIVED:
        return

    if plan.is_full_plan:
        create_or_update_daily_history(profile, plan, plan.plan_date)

        incomplete_tasks = Task.objects.filter(plan=plan, is_completed=False)
        for task in incomplete_tasks:
            revision = task.chapter_revision.first()
            if revision:
                _reschedule_missed_revision(revision, effective_today)
                continue
            _create_backlog_from_task(profile, plan, task, target_date=effective_today)

    plan.status = PlanStatusChoices.ARCHIVED
    plan.save(update_fields=['status', 'updated_at'])


def sync_user_progress(profile):
    """
    Walks EVERY past, unfinalized plan for this user - one day gap or
    thirty - and closes each one out. This is the cron replacement: it
    runs inline on any authenticated request. Cheap because ARCHIVED
    plans are excluded from the query, so already-closed days are never
    touched again.
    """
    effective_today = get_effective_today()

    unfinalized_plans = (
        Plan.objects.filter(user=profile, plan_date__lt=effective_today)
        .exclude(status=PlanStatusChoices.ARCHIVED)
        .order_by('plan_date')
    )

    for plan in unfinalized_plans:
        finalize_plan(profile, plan, effective_today)

    return effective_today


def handle_daily_history(request):
    """
    Called on every authenticated page load (progress, plans, dashboard).
    Finalizes any past days that haven't been closed out yet, then keeps
    today's DailyHistory row fresh if a plan already exists for today.
    """
    try:
        profile = request.user.profile
    except (UserProfile.DoesNotExist, AttributeError):
        return

    effective_today = sync_user_progress(profile)

    today_plan = Plan.objects.filter(user=profile, plan_date=effective_today).first()
    if today_plan and today_plan.is_full_plan:
        create_or_update_daily_history(profile, today_plan, effective_today)


class RegisterView(View):
    """
    User Registration View
    """
    template_name = 'users/register.html'

    def get(self, request):
        if request.user.is_authenticated:
            messages.info(request, _('You are already logged in.'))
            return redirect('users:progress')

        form = CustomUserCreationForm()

        context = {
            'form': form,
            'title': 'Create Account',
        }
        return render(request, self.template_name, context)

    def post(self, request):
        form = CustomUserCreationForm(request.POST)

        if form.is_valid():
            try:
                user = form.save()

                messages.success(
                    request,
                    _('Account created successfully! Please login to continue.')
                )

                return redirect('users:login')

            except Exception as e:
                print(f"Registration error: {e}")
                messages.error(
                    request,
                    _('An error occurred while creating your account. Please try again.')
                )
        context = {
            'form': form,
            'title': 'Create Account'
        }
        return render(request, self.template_name, context)


class CustomLoginView(View):
    template_name = 'users/login.html'

    def get(self, request):
        storage = get_messages(request)
        storage.used = True

        if request.user.is_authenticated:
            try:
                profile = request.user.profile

                has_progress = UserChapterProgress.objects.filter(user=request.user).exists()

                if not has_progress:
                    return redirect('users:chapter_selection')

                return redirect('users:progress')

            except UserProfile.DoesNotExist:
                return redirect('users:profile_edit')

        return render(request, self.template_name)

    def post(self, request):
        email = request.POST.get('email')
        password = request.POST.get('password')
        remember_me = request.POST.get('remember_me')
        user = authenticate(request, email=email, password=password)

        if user is not None:
            login(request, user)

            if remember_me:
                request.session.set_expiry(1209600)
            else:
                request.session.set_expiry(0)

            messages.success(request, _('Welcome back! You are now logged in.'))

            try:
                profile = request.user.profile
                has_progress = UserChapterProgress.objects.filter(user=request.user).exists()

                if not has_progress:
                    return redirect('users:chapter_selection')
                return redirect('users:progress')

            except UserProfile.DoesNotExist:
                return redirect('users:profile_edit')

        else:
            messages.error(request, _('Invalid email or password. Please try again.'))
            return render(request, self.template_name)


def custom_logout(request):
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('myapp:landing')




@login_required
def profile_view(request):
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(
            user=request.user,
            first_name=request.user.first_name or '',
            last_name=request.user.last_name or ''
        )

    context = {
        'profile': profile,
        'user': request.user,
        'title': 'My Profile'
    }
    return render(request, 'users/profile.html', context)


@login_required
def profile_edit_view(request):
    try:
        profile = request.user.profile
        is_new_profile = False
    except UserProfile.DoesNotExist:
        profile = None
        is_new_profile = True

    form = UserProfileForm(instance=profile) if profile else UserProfileForm()

    context = {
        'form': form,
        'user': request.user,
        'title': 'Complete Your Profile' if is_new_profile else 'Edit Profile',
        'profile': profile,
        'is_new_profile': is_new_profile,
        'has_coaching': profile.has_coaching if profile else False,
        'coaching_name': profile.coaching_name if profile else '',
        'coaching_batch': profile.coaching_batch if profile else '',
        'study_hours': float(profile.study_hours) if profile and profile.study_hours else 4.0,
        'weekday_study_hours': float(profile.weekday_study_hours) if profile and profile.weekday_study_hours else 4.0,
        'weekend_study_hours': float(profile.weekend_study_hours) if profile and profile.weekend_study_hours else 8.0,
        'same_target_everyday': profile.same_target_everyday if profile else False,
        'preferred_morning': profile.preferred_morning if profile else False,
        'preferred_midday': profile.preferred_midday if profile else False,
        'preferred_evening': profile.preferred_evening if profile else False,
        'preferred_night': profile.preferred_night if profile else False,
    }
    return render(request, 'users/profile_setup.html', context)


@login_required
def complete_profile_setup(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid request method.'})

    try:
        try:
            profile = request.user.profile
            is_new = False
        except UserProfile.DoesNotExist:
            profile = UserProfile(user=request.user)
            is_new = True

        
        profile.first_name = request.POST.get('first_name', '').strip()
        profile.last_name = request.POST.get('last_name', '').strip()
        profile.contact_no = request.POST.get('contact_no', '').strip()
        profile.academic_status = request.POST.get('academic_status', '11th')
        profile.years_dropped = request.POST.get('years_dropped', '').strip()
        profile.target_examination = request.POST.get('target_examination', 'jee_2027')
        profile.expected_exam_date = request.POST.get('expected_exam_date') or None

        
        has_coaching = request.POST.get('has_coaching', 'no')
        profile.has_coaching = has_coaching == 'yes'

        
        coaching_name = request.POST.get('coaching_name', '')
        if coaching_name == 'other_coaching':
           
            profile.coaching_name = coaching_name
        else:
            profile.coaching_name = coaching_name if coaching_name else None

        
        
        
        if 'coaching_batch' in request.POST:
            profile.coaching_batch = request.POST.get('coaching_batch', '')

        if 'coaching_schedule_image' in request.FILES:
            profile.coaching_schedule_image = request.FILES['coaching_schedule_image']

        
        weekday_hours = request.POST.get('weekday_study_hours')
        if weekday_hours:
            try:
                profile.weekday_study_hours = float(weekday_hours)
            except ValueError:
                profile.weekday_study_hours = 4.0

        weekend_hours = request.POST.get('weekend_study_hours')
        if weekend_hours:
            try:
                profile.weekend_study_hours = float(weekend_hours)
            except ValueError:
                profile.weekend_study_hours = 8.0

        profile.same_target_everyday = request.POST.get('same_target_everyday') == 'on'

        
        profile.preferred_morning = request.POST.get('preferred_morning') == 'on'
        profile.preferred_midday = request.POST.get('preferred_midday') == 'on'
        profile.preferred_evening = request.POST.get('preferred_evening') == 'on'
        profile.preferred_night = request.POST.get('preferred_night') == 'on'

        
        profile.study_hours = profile.weekday_study_hours

        
        if 'image' in request.FILES:
            profile.image = request.FILES['image']

        profile.save()

        if is_new:
            messages.success(request, 'Profile created successfully! Welcome to MyApp! 🎉')
        else:
            messages.success(request, 'Your profile has been updated successfully!')

        return JsonResponse({'success': True, 'redirect_url': reverse('users:chapter_selection')})

    except Exception as e:
        print(f"Profile setup error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'message': str(e)})

@login_required
def chapter_selection(request):
    user = request.user

    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        messages.warning(request, 'Please complete your profile first.')
        return redirect('users:profile_edit')

    has_progress = UserChapterProgress.objects.filter(user=user).exists()

    if has_progress:
        messages.info(request, 'You already have progress recorded.')
        return redirect('users:progress')

    exam_type = profile.target_examination
    exam_prefix = exam_type.split('_')[0].upper()

    subjects = Subject.objects.filter(
        models.Q(exam_type='BOTH') | models.Q(exam_type=exam_prefix)
    ).prefetch_related('chapters').order_by('display_order')

    subject_data = []
    for subject in subjects:
        chapters = []
        for chapter in subject.chapters.all().order_by('display_order'):
            chapters.append({
                'id': chapter.id,
                'name': chapter.name,
                'difficulty': chapter.difficulty,
                'weightage': float(chapter.weightage_percent),
                'status': 'Not_Started',
            })
        subject_data.append({
            'id': subject.id,
            'name': subject.name,
            'icon': subject.icon,
            'chapters': chapters,
        })

    subject_data_json = json.dumps(subject_data)

    context = {
        'subjects': subject_data_json,
        'user': user,
        'title': 'Track Your Progress',
        'exam': exam_prefix,
    }

    return render(request, 'users/chapter_selection.html', context)


@login_required
def save_all_chapters(request):
    """
    Bulk-saves onboarding chapter status choices.

    IMPORTANT (revision-system consistency): when a chapter is marked
    'Completed' here, we now also bulk-mark ALL of its sub-topics as
    COMPLETED in UserSubTopicProgress. Without this, the reconciliation
    logic in _get_chapter_progress_table() would see "Completed chapter,
    0/12 sub-topics completed" on the very next page load and silently
    downgrade the chapter back to 'Partial' - which would immediately
    cancel the 5 ChapterRevision rows the manage_chapter_revisions
    signal just created for it. Doing this keeps "Completed at
    onboarding" consistent everywhere the app reads completion from,
    and lets those chapters get real spaced-repetition revisions too.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid request method.'})

    try:
        data = json.loads(request.body)
        progress_data = data.get('progress', [])
        for item in progress_data:
            chapter_id = item.get('chapter_id')
            status = item.get('status')

            if chapter_id and status:
                progress, created = UserChapterProgress.objects.get_or_create(
                    user=request.user,
                    chapter_id=chapter_id,
                    defaults={'status': status}
                )

                if not created:
                    progress.status = status
                    if status == 'Completed' and not progress.completed_at:
                        progress.completed_at = timezone.now()
                    elif status != 'Completed':
                        progress.completed_at = None
                    progress.save()

                if status == 'Completed':
                    subtopic_ids = ChapterSubTopic.objects.filter(
                        chapter_id=chapter_id
                    ).values_list('id', flat=True)

                    existing_progress_ids = set(
                        UserSubTopicProgress.objects.filter(
                            user=request.user, sub_topic_id__in=subtopic_ids
                        ).values_list('sub_topic_id', flat=True)
                    )

                    now = timezone.now()
                    new_rows = [
                        UserSubTopicProgress(
                            user=request.user,
                            sub_topic_id=sid,
                            status='COMPLETED',
                            completed_at=now,
                        )
                        for sid in subtopic_ids if sid not in existing_progress_ids
                    ]
                    if new_rows:
                        UserSubTopicProgress.objects.bulk_create(new_rows, ignore_conflicts=True)

                    UserSubTopicProgress.objects.filter(
                        user=request.user,
                        sub_topic_id__in=existing_progress_ids
                    ).update(status='COMPLETED', completed_at=now)

        messages.success(request, 'Your progress has been saved successfully!')
        return JsonResponse({'success': True})

    except Exception as e:
        print(f"Save all chapters error: {e}")
        return JsonResponse({'success': False, 'message': str(e)})


@login_required
def progress_view(request):
    user = request.user

    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        profile = None
        messages.warning(request, 'Please complete your profile first.')
        return redirect('users:profile_edit')

    handle_daily_history(request)

    total_chapters = Chapter.objects.count()
    completed_chapters = UserChapterProgress.objects.filter(
        user=user,
        status='Completed'
    ).count()

    overall_progress = round((completed_chapters / total_chapters * 100), 1) if total_chapters > 0 else 0
    remaining_chapters = total_chapters - completed_chapters

    today = get_effective_today()
    today_plan = Plan.objects.filter(user=profile, plan_date=today).first()

    today_tasks = []
    today_completed = 0
    today_total = 0
    today_remaining = 0
    today_completion = 0

    if today_plan and today_plan.is_full_plan:
        today_tasks = Task.objects.filter(plan=today_plan).order_by('order')
        today_total = today_tasks.count()
        today_completed = today_tasks.filter(is_completed=True).count()
        today_remaining = today_total - today_completed
        today_completion = round((today_completed / today_total * 100), 1) if today_total > 0 else 0

    streak_data = get_streak_status(profile) if profile else None
    streak = streak_data.get('current_streak', 0) if streak_data else 0
    longest_streak = streak_data.get('longest_streak', 0) if streak_data else 0
    streak_history = get_streak_history(profile, days=30) if profile else []

    days_remaining = 0
    if profile and profile.expected_exam_date:
        days_remaining = (profile.expected_exam_date - today).days
        if days_remaining < 0:
            days_remaining = 0

    weekly_summary = get_weekly_summary(profile, today)
    weekly_hours = weekly_summary['weekly_hours']
    days_studied = weekly_summary['days_studied']
    week_start = weekly_summary['week_start']
    week_end = weekly_summary['week_end']

    has_mood = today_plan and today_plan.has_mood
    has_full_plan = today_plan and today_plan.is_full_plan

    mood_display_map = {
        'ENERGETIC': 'Energetic',
        'FOCUSED': 'Focused',
        'NEUTRAL': 'Neutral',
        'TIRED': 'Tired',
        'STRESSED': 'Stressed',
    }

    mood_emoji_map = {
        'ENERGETIC': '😊',
        'FOCUSED': '🎯',
        'NEUTRAL': '😐',
        'TIRED': '😴',
        'STRESSED': '😰',
    }

    mood_subtext_map = {
        'ENERGETIC': 'Great day to study!',
        'FOCUSED': 'In the zone!',
        'NEUTRAL': 'Balanced and steady',
        'TIRED': 'Rest when needed',
        'STRESSED': 'Take deep breaths',
    }

    mood_display = ''
    mood_emoji = ''
    mood_subtext = ''
    energy_level = 3

    if has_mood:
        mood_value = today_plan.mood_at_creation
        mood_display = mood_display_map.get(mood_value, 'Not Set')
        mood_emoji = mood_emoji_map.get(mood_value, '🤔')
        mood_subtext = mood_subtext_map.get(mood_value, 'Ready to study!')
        energy_level = today_plan.energy_level or 3

    study_hours = float(today_plan.total_study_hours or 0) if today_plan else 0
    total_hours_goal = float(profile.study_hours or 4.0)
    hours_percentage = round((study_hours / total_hours_goal * 100), 1) if total_hours_goal > 0 else 0

    mood_choices = [
        {'value': 'ENERGETIC', 'label': 'Energetic', 'emoji': '😊'},
        {'value': 'FOCUSED', 'label': 'Focused', 'emoji': '🎯'},
        {'value': 'NEUTRAL', 'label': 'Neutral', 'emoji': '😐'},
        {'value': 'TIRED', 'label': 'Tired', 'emoji': '😴'},
        {'value': 'STRESSED', 'label': 'Stressed', 'emoji': '😰'},
    ]

    tasks = []
    total_tasks = 0
    completed_tasks = 0

    if has_full_plan:
        tasks = Task.objects.filter(plan=today_plan).order_by('order')
        total_tasks = tasks.count()
        completed_tasks = tasks.filter(is_completed=True).count()

    circumference = 2 * 3.14159 * 50
    overall_stroke_dashoffset = circumference * (1 - overall_progress / 100)
    today_stroke_dashoffset = circumference * (1 - today_completion / 100) if today_total > 0 else circumference

    try:
        display_name = profile.full_name if profile and profile.full_name else user.email
    except UserProfile.DoesNotExist:
        display_name = user.email

    revision_pending_count = ChapterRevision.objects.filter(
        user=user, status__in=[RevisionStatusChoices.PENDING, RevisionStatusChoices.DUE]
    ).count()

    context = {
        'overall_progress': overall_progress,
        'total_chapters': total_chapters,
        'completed_chapters': completed_chapters,
        'remaining_chapters': remaining_chapters,

        'today_completion': today_completion,
        'today_completed': today_completed,
        'today_remaining': today_remaining,
        'today_total': today_total,
        'today_tasks': today_tasks,

        'streak': streak,
        'longest_streak': longest_streak,
        'streak_data': streak_data,
        'streak_history': streak_history,
        'days_remaining': days_remaining,
        'weekly_hours': weekly_hours,
        'days_studied': days_studied,
        'week_start': week_start,
        'week_end': week_end,

        'has_mood': has_mood,
        'has_full_plan': has_full_plan,
        'mood_display': mood_display,
        'mood_emoji': mood_emoji,
        'mood_subtext': mood_subtext,
        'energy_level': energy_level,
        'study_hours': study_hours,
        'total_hours_goal': total_hours_goal,
        'hours_percentage': hours_percentage,
        'mood_choices': mood_choices,

        'tasks': tasks,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,

        'circumference': circumference,
        'stroke_dashoffset': overall_stroke_dashoffset,
        'today_stroke_dashoffset': today_stroke_dashoffset,

        'today': today,
        'user': user,
        'profile': profile,
        'title': 'Progress Dashboard',
        'display_name': display_name,
        'revision_pending_count': revision_pending_count,
    }

    return render(request, 'users/progress.html', context)


@login_required
def plans_view(request):
    user = request.user

    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        profile = None
        messages.warning(request, 'Please complete your profile first.')
        return redirect('users:profile_edit')

    handle_daily_history(request)

    real_today = timezone.localtime().date()
    effective_today = get_effective_today()

    month = request.GET.get('month')
    year = request.GET.get('year')

    if month and year:
        try:
            month = int(month)
            year = int(year)
        except ValueError:
            month = real_today.month
            year = real_today.year
    else:
        month = real_today.month
        year = real_today.year

    today_plan = Plan.objects.filter(
        user=profile,
        plan_date=effective_today
    ).first()

    has_plan = today_plan is not None
    has_full_plan = has_plan and today_plan.is_full_plan

    if not has_plan:
        today_plan = Plan.objects.create(
            user=profile,
            plan_date=effective_today,
            status=PlanStatusChoices.PENDING
        )
        has_plan = True
        has_full_plan = False

    mood_choices = [
        {'value': 'ENERGETIC', 'label': 'Energetic', 'emoji': '😊'},
        {'value': 'FOCUSED', 'label': 'Focused', 'emoji': '🎯'},
        {'value': 'NEUTRAL', 'label': 'Neutral', 'emoji': '😐'},
        {'value': 'TIRED', 'label': 'Tired', 'emoji': '😴'},
        {'value': 'STRESSED', 'label': 'Stressed', 'emoji': '😰'},
    ]

    tasks = []
    total_tasks = 0
    completed_tasks = 0
    remaining_tasks = 0

    if has_full_plan:
        tasks = Task.objects.filter(plan=today_plan).order_by('order')
        total_tasks = tasks.count()
        completed_tasks = tasks.filter(is_completed=True).count()
        remaining_tasks = total_tasks - completed_tasks

    completion_percentage = today_plan.completion_percentage if has_full_plan else 0
    study_hours = float(today_plan.total_study_hours) if has_full_plan and today_plan.total_study_hours else 0

    plan_status_display = 'No Plan'
    plan_status_class = 'pending'
    if has_full_plan:
        if today_plan.status == PlanStatusChoices.ACTIVE:
            plan_status_display = 'Active'
            plan_status_class = 'active'
        elif today_plan.status == PlanStatusChoices.COMPLETED:
            plan_status_display = 'Completed'
            plan_status_class = 'completed'
        elif today_plan.status == PlanStatusChoices.ARCHIVED:
            plan_status_display = 'Archived'
            plan_status_class = 'archived'
        else:
            plan_status_display = 'Pending'
            plan_status_class = 'pending'

    plan_mood = today_plan.mood_at_creation if has_plan else None
    plan_mood_display = ''
    plan_mood_emoji = '🤔'
    plan_energy = today_plan.energy_level if has_plan and today_plan.energy_level else 3

    if plan_mood:
        mood_map = {m['value']: m for m in mood_choices}
        if plan_mood in mood_map:
            plan_mood_display = mood_map[plan_mood]['label']
            plan_mood_emoji = mood_map[plan_mood]['emoji']

    streak_data = get_streak_status(profile)
    streak = streak_data.get('current_streak', 0)

    backlog_count = Backlog.objects.filter(
        user=profile, status__in=['PENDING', 'IN_PROGRESS']
    ).count()
    plan_day = 1
    plan_total_days = 30

    cal = calendar.Calendar(firstweekday=6).monthdayscalendar(year, month)

    # ------------------------------------------------------------------
    # Build activity levels for every plan in the displayed month.
    # FIXED: this now runs correctly per-plan, inside the loop, and
    # writes into activity_levels on every iteration (not just once
    # after the loop finished).
    # ------------------------------------------------------------------
    activity_levels = {}

    month_plans = Plan.objects.filter(
        user=profile,
        plan_date__year=year,
        plan_date__month=month
    ).prefetch_related('tasks')

    for plan in month_plans:
        date_key = plan.plan_date
        level = 0

        if plan.plan_type == 'NON_STUDY':
            level = 5
        elif plan.plan_type == 'MOCK_TEST':
            level = 6
        elif plan.plan_type == 'CUSTOM':
            level = 7
        elif plan.plan_type == 'REGULAR' and plan.total_study_hours:
            is_recovery_day = (
                plan.mood_at_creation in ('STRESSED', 'TIRED')
                or (plan.energy_level is not None and plan.energy_level <= 2)
            )

            if is_recovery_day:
                level = 2
            else:
                plan_tasks = plan.tasks.all()
                total_plan_tasks = plan_tasks.count()

                if total_plan_tasks > 0:
                    completed_plan_tasks = plan_tasks.filter(is_completed=True).count()
                    completion = (completed_plan_tasks / total_plan_tasks) * 100

                    if completion >= 80:
                        level = 4
                    elif completion >= 50:
                        level = 3
                    elif completion > 0:
                        level = 1
                    else:
                        level = 0
                else:
                    level = 0

        activity_levels[date_key] = level

    calendar_data = []
    for week in cal:
        week_data = []
        for day in week:
            if day == 0:
                week_data.append({'day': None, 'css_class': 'empty'})
            else:
                date_obj = datetime(year, month, day).date()

                plan_for_date = Plan.objects.filter(
                    user=profile,
                    plan_date=date_obj,
                    total_study_hours__isnull=False
                ).first()
                has_plan_for_date = plan_for_date is not None
                is_future = date_obj > effective_today

                if is_future:
                    if has_plan_for_date:
                        if (plan_for_date.plan_type == 'REGULAR'
                                and (plan_for_date.mood_at_creation in ('STRESSED', 'TIRED')
                                     or (plan_for_date.energy_level is not None and plan_for_date.energy_level <= 2))):
                            level = 2
                        else:
                            level_map = {
                                'NON_STUDY': 5, 'MOCK_TEST': 6,
                                'CUSTOM': 7, 'REGULAR': 8,
                            }
                            level = level_map.get(plan_for_date.plan_type, 8)
                        css_class = f'upcoming-planned level-{level} has-plan'
                    else:
                        css_class = 'upcoming'
                else:
                    level = activity_levels.get(date_obj, 0)
                    css_class = f'level-{level}'
                    if date_obj == real_today:
                        css_class += ' today'
                    if has_plan_for_date:
                        css_class += ' has-plan'

                week_data.append({
                    'day': day,
                    'css_class': css_class,
                    'date': date_obj,
                    'is_future': is_future,
                    'has_plan': has_plan_for_date,
                })
        calendar_data.append(week_data)

    try:
        display_name = profile.full_name if profile and profile.full_name else user.email
    except UserProfile.DoesNotExist:
        display_name = user.email

    circumference = 2 * 3.14159 * 50
    completion_percentage_float = float(completion_percentage)
    progress_offset = circumference * (1 - completion_percentage_float / 100)

    context = {
        'has_plan': has_plan,
        'has_full_plan': has_full_plan,
        'has_mood': today_plan.has_mood,
        'today_plan': today_plan,
        'plan_mood': plan_mood,
        'plan_mood_display': plan_mood_display,
        'plan_mood_emoji': plan_mood_emoji,
        'plan_energy': plan_energy,
        'plan_status_display': plan_status_display,
        'plan_status_class': plan_status_class,
        'completion_percentage': int(completion_percentage),
        'progress_offset': progress_offset,
        'study_hours': study_hours,
        'plan_day': plan_day,
        'plan_total_days': plan_total_days,
        'tasks': tasks,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'remaining_tasks': remaining_tasks,
        'mood_choices': mood_choices,
        'streak': streak,
        'backlog_count': backlog_count,
        'calendar_data': calendar_data,
        'month_name': calendar.month_name[month],
        'year': year,
        'today': real_today,
        'effective_today': effective_today,
        'user': user,
        'profile': profile,
        'display_name': display_name,
        'title': 'Study Plans',
    }

    return render(request, 'users/plans.html', context)


@login_required
def get_date_history_api(request):
    """
    API endpoint to get history for a specific date.
    Returns the plan, tasks, mood, and completion data for that date.
    """
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    
    try:
        date_str = request.GET.get('date')
        if not date_str:
            return JsonResponse({'status': 'error', 'message': 'Date parameter is required.'})
        
        try:
            selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'status': 'error', 'message': 'Invalid date format. Use YYYY-MM-DD.'})
        
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})
        
        plan = Plan.objects.filter(user=profile, plan_date=selected_date).first()
        
        today = get_effective_today()
        is_today = selected_date == today
        is_future = selected_date > today
        
        daily_history = DailyHistory.objects.filter(
            user=profile,
            entry_date=selected_date
        ).first()
        
        response_data = {
            'status': 'success',
            'date': selected_date.isoformat(),
            'is_today': is_today,
            'is_future': is_future,
            'has_plan': plan is not None,
            'has_full_plan': plan and plan.is_full_plan if plan else False,
            'has_history': daily_history is not None,
            'is_archived': plan and plan.status == PlanStatusChoices.ARCHIVED if plan else False,
            'plan_id': plan.id if plan else None,
        }
        
        if plan:
            # ============================================================
            # ADD PLAN TYPE INFORMATION
            # ============================================================
            response_data['plan_id'] = plan.id
            response_data['plan_type'] = plan.plan_type
            response_data['plan_type_display'] = dict(Plan.PLAN_TYPE_CHOICES).get(plan.plan_type, 'Regular Study')
            
            # Add plan type specific details
            if plan.plan_type == 'NON_STUDY':
                response_data['non_study_reason'] = plan.non_study_reason
            elif plan.plan_type == 'MOCK_TEST':
                response_data['mock_test_subject'] = plan.mock_test_subject
                response_data['mock_test_duration'] = float(plan.mock_test_duration) if plan.mock_test_duration else 0
            elif plan.plan_type == 'CUSTOM':
                response_data['custom_title'] = plan.custom_title
                response_data['custom_description'] = plan.custom_description
            # ============================================================
            # END PLAN TYPE INFORMATION
            # ============================================================
            
            mood_display_map = {
                'ENERGETIC': 'Energetic',
                'FOCUSED': 'Focused',
                'NEUTRAL': 'Neutral',
                'TIRED': 'Tired',
                'STRESSED': 'Stressed',
            }
            mood_emoji_map = {
                'ENERGETIC': '😊',
                'FOCUSED': '🎯',
                'NEUTRAL': '😐',
                'TIRED': '😴',
                'STRESSED': '😰',
            }
            
            response_data['mood'] = {
                'value': plan.mood_at_creation,
                'display': mood_display_map.get(plan.mood_at_creation, 'Not Set') if plan.mood_at_creation else 'Not Set',
                'emoji': mood_emoji_map.get(plan.mood_at_creation, '🤔') if plan.mood_at_creation else '🤔',
                'energy': plan.energy_level or 3,
            }
            
            response_data['study_hours'] = float(plan.total_study_hours) if plan.total_study_hours else 0
            response_data['completed_hours'] = float(plan.completed_study_hours) if plan.completed_study_hours else 0
            
            status_display = {
                'PENDING': 'Pending',
                'ACTIVE': 'Active',
                'COMPLETED': 'Completed',
                'ARCHIVED': 'Archived',
            }
            response_data['status'] = {
                'value': plan.status,
                'display': status_display.get(plan.status, 'Unknown'),
            }
            
            response_data['completion_percentage'] = plan.completion_percentage
            
            tasks = Task.objects.filter(plan=plan).order_by('order')
            tasks_data = []
            for task in tasks:
                tasks_data.append({
                    'id': task.id,
                    'title': task.title,
                    'description': task.description,
                    'subject': task.subject,
                    'chapter': task.chapter,
                    'estimated_hours': float(task.estimated_hours),
                    'is_completed': task.is_completed,
                    'status': task.status,
                    'order': task.order,
                })
            response_data['tasks'] = tasks_data
            response_data['total_tasks'] = len(tasks_data)
            response_data['completed_tasks'] = sum(1 for t in tasks_data if t['is_completed'])
        
        if daily_history:
            response_data['history'] = {
                'completion_percentage': float(daily_history.completion_percentage),
                'total_tasks': daily_history.total_tasks,
                'completed_tasks': daily_history.completed_tasks,
                'total_hours': float(daily_history.total_hours) if daily_history.total_hours else 0,
                'mood': daily_history.mood,
            }
            
            if not plan and daily_history.data:
                history_data = daily_history.data
                response_data['tasks'] = history_data.get('tasks', [])
                response_data['total_tasks'] = len(response_data['tasks'])
                response_data['completed_tasks'] = sum(1 for t in response_data['tasks'] if t.get('is_completed', False))
                response_data['study_hours'] = history_data.get('total_study_hours', 0)
                response_data['completion_percentage'] = history_data.get('completion_percentage', 0)
                
                if history_data.get('mood'):
                    mood_display_map = {
                        'ENERGETIC': 'Energetic',
                        'FOCUSED': 'Focused',
                        'NEUTRAL': 'Neutral',
                        'TIRED': 'Tired',
                        'STRESSED': 'Stressed',
                    }
                    mood_emoji_map = {
                        'ENERGETIC': '😊',
                        'FOCUSED': '🎯',
                        'NEUTRAL': '😐',
                        'TIRED': '😴',
                        'STRESSED': '😰',
                    }
                    response_data['mood'] = {
                        'value': history_data.get('mood'),
                        'display': mood_display_map.get(history_data.get('mood'), 'Not Set'),
                        'emoji': mood_emoji_map.get(history_data.get('mood'), '🤔'),
                        'energy': history_data.get('energy_level', 3),
                    }
                response_data['is_archived'] = True
        
        if not plan and not daily_history:
            response_data['message'] = 'No activity recorded for this date.'
            if is_future:
                response_data['message'] = 'This date is in the future. Come back later!'
            elif is_today:
                response_data['message'] = 'No plan created for today yet. Generate a plan!'
        
        return JsonResponse(response_data)
        
    except Exception as e:
        print(f"Get date history error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def calculate_hours_api(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        data = json.loads(request.body)
        mood = data.get('mood')
        energy_level = data.get('energy_level', 3)

        if not mood:
            return JsonResponse({'status': 'error', 'message': 'Mood is required.'})

        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})

        base_hours = float(profile.study_hours or 4.0)

        mood_multiplier = {
            'ENERGETIC': 1.5,
            'FOCUSED': 1.3,
            'NEUTRAL': 1.0,
            'TIRED': 0.6,
            'STRESSED': 0.7,
        }

        energy_multiplier = {1: 0.5, 2: 0.7, 3: 1.0, 4: 1.3, 5: 1.6}
        mood_factor = mood_multiplier.get(mood, 1.0)
        energy_factor = energy_multiplier.get(energy_level, 1.0)

        adjusted = base_hours * mood_factor * energy_factor
        adjusted_hours = round(max(2.0, min(10.0, adjusted)), 1)

        
        hours_left = _get_hours_left_before_cutover()
        
        original_adjusted = adjusted_hours
        is_capped = False
        cap_reason = None
        
        if adjusted_hours > hours_left:
            adjusted_hours = max(1.0, round(hours_left, 1))
            is_capped = True
            cap_reason = f"Only {hours_left:.1f} hours left before cutover (4:00 AM)"

        mood_display_map = {
            'ENERGETIC': 'Energetic',
            'FOCUSED': 'Focused',
            'NEUTRAL': 'Neutral',
            'TIRED': 'Tired',
            'STRESSED': 'Stressed',
        }

        mood_emoji_map = {
            'ENERGETIC': '😊',
            'FOCUSED': '🎯',
            'NEUTRAL': '😐',
            'TIRED': '😴',
            'STRESSED': '😰',
        }

        response_data = {
            'status': 'success',
            'base_hours': base_hours,
            'adjusted_hours': adjusted_hours,
            'original_adjusted_hours': original_adjusted if is_capped else None,
            'hours_left': hours_left,
            'is_capped': is_capped,
            'cap_reason': cap_reason,
            'mood_display': mood_display_map.get(mood, mood),
            'mood_emoji': mood_emoji_map.get(mood, '🤔'),
            'difference': adjusted_hours - base_hours,
            'is_increase': adjusted_hours > base_hours,
            'is_decrease': adjusted_hours < base_hours
        }
        print(f"🔍 Hours left: {hours_left:.1f}h | Adjusted: {original_adjusted:.1f}h → Final: {adjusted_hours:.1f}h | Capped: {is_capped}")

        return JsonResponse(response_data)

    except Exception as e:
        print(f"Calculate hours error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})


def _get_chapter_progress_table(user, profile, exam_prefix):
    subjects = Subject.objects.filter(
        models.Q(exam_type='BOTH') | models.Q(exam_type=exam_prefix)
    ).prefetch_related('chapters__sub_topics').order_by('display_order')

    subtopic_progress = UserSubTopicProgress.objects.filter(
        user=user
    ).select_related('sub_topic')

    subtopic_status_map = {
        progress.sub_topic_id: progress.status
        for progress in subtopic_progress
    }

    chapter_status_map = dict(
        UserChapterProgress.objects.filter(user=user).values_list('chapter_id', 'status')
    )

    result = []
    for subject in subjects:
        chapters_out = []
        for chapter in subject.chapters.all().order_by('display_order'):
            chapter_status = chapter_status_map.get(chapter.id, 'Not_Started')
            all_subtopics = chapter.sub_topics.all().order_by('order')
            completed_subtopics = []
            pending_subtopics = []
            for subtopic in all_subtopics:
                status = subtopic_status_map.get(subtopic.id, 'NOT_STARTED')
                if status == 'COMPLETED':
                    completed_subtopics.append(subtopic.name)
                elif status in ['NOT_STARTED', 'IN_PROGRESS']:
                    pending_subtopics.append(subtopic.name)

            if chapter_status == 'Not_Started' and completed_subtopics:
                chapter_status = 'Partial'
                progress, created = UserChapterProgress.objects.get_or_create(
                    user=user,
                    chapter=chapter
                )
                if created or progress.status == 'Not_Started':
                    progress.status = 'Partial'
                    progress.save()
            elif chapter_status == 'Completed':
                total_subtopics = all_subtopics.count()
                completed_count = len(completed_subtopics)
                if total_subtopics > 0 and completed_count < total_subtopics:
                    chapter_status = 'Partial'
                    progress, created = UserChapterProgress.objects.get_or_create(
                        user=user,
                        chapter=chapter
                    )
                    progress.status = 'Partial'
                    progress.save()

            chapters_out.append({
                'name': chapter.name,
                'order': chapter.display_order,
                'status': chapter_status,
                'covered_sub_topics': completed_subtopics[:10],
                'pending_sub_topics': pending_subtopics[:5],
                'total_sub_topics': all_subtopics.count(),
                'completed_sub_topics': len(completed_subtopics),
            })
        result.append({'subject': subject.name, 'chapters': chapters_out})

    return result


def _filter_pending_chapters(chapter_progress, user):
    filtered = []
    for subj in chapter_progress:
        subject_chapters = []
        for ch in subj['chapters']:
            if ch['status'] == 'Completed':
                continue
            chapter_obj = Chapter.objects.filter(name=ch['name'], subject__name=subj['subject']).first()
            if chapter_obj:
                all_subtopics = ChapterSubTopic.objects.filter(chapter=chapter_obj)
                completed_ids = UserSubTopicProgress.objects.filter(
                    user=user, sub_topic__in=all_subtopics, status='COMPLETED'
                ).values_list('sub_topic_id', flat=True)
                if all_subtopics.exclude(id__in=completed_ids).exists():
                    subject_chapters.append(ch)
            if len(subject_chapters) >= 5:
                break
        if subject_chapters:
            filtered.append({'subject': subj['subject'], 'chapters': subject_chapters})
    return filtered


def _get_completed_tasks_summary(plan):
    completed_tasks = Task.objects.filter(plan=plan, is_completed=True)

    if not completed_tasks.exists():
        return None

    return {
        'count': completed_tasks.count(),
        'total_hours': sum(float(t.estimated_hours) for t in completed_tasks),
        'tasks': [
            {
                'title': t.title,
                'subject': t.subject,
                'chapter': t.chapter,
                'hours': float(t.estimated_hours),
                'completed_at': t.completed_date.isoformat() if t.completed_date else None,
            }
            for t in completed_tasks
        ]
    }


def _get_yesterday_summary(profile):
    effective_today = get_effective_today()
    yesterday = effective_today - timedelta(days=1)

    prev_plan = Plan.objects.filter(
        user=profile, plan_date=yesterday, total_study_hours__isnull=False
    ).first()

    if not prev_plan:
        return None

    tasks = Task.objects.filter(plan=prev_plan).order_by('order')
    if not tasks.exists():
        return None

    return {
        'plan_name': prev_plan.name or f"Plan - {yesterday.strftime('%b %d, %Y')}",
        'total_hours': float(prev_plan.total_study_hours or 0),
        'tasks': [
            {
                'title': t.title,
                'subject': t.subject,
                'chapter': t.chapter,
                'hours': float(t.estimated_hours or 0),
                'completed': t.is_completed,
                'sub_topic_ids': t.sub_topic_ids,
            }
            for t in tasks
        ],
    }


def _get_backlog_items(profile):
    priority_order = models.Case(
        models.When(priority='HIGH', then=0),
        models.When(priority='MEDIUM', then=1),
        models.When(priority='LOW', then=2),
        default=3,
        output_field=models.IntegerField(),
    )
    backlogs = Backlog.objects.filter(
        user=profile, status__in=['PENDING', 'IN_PROGRESS']
    ).annotate(_priority_order=priority_order).order_by('_priority_order', 'target_date')

    return [
        {
            'subject': b.subject,
            'chapter': b.chapter,
            'priority': b.priority,
            'reason': b.reason,
        }
        for b in backlogs
    ]

def _get_due_revisions(profile, today):
    """
    Pulls whichever ChapterRevision rows are due for this user, capped
    at MAX_REVISIONS_PER_DAY and sorted so the most overdue / earliest
    revision numbers come first (Day+1 slipping matters more to the
    forgetting curve than Day+30 slipping, and revision_number=1 - i.e.
    a chapter completed very recently - naturally sorts ahead of a
    later-revision-number entry from an older chapter when dates tie).

    Anything due today but bumped by the MAX_REVISIONS_PER_DAY cap is
    NOT left to passively go stale - it's explicitly pushed to the next
    available slot (and its own later siblings cascade-adjusted too),
    the same way a missed/partial revision would be, so "too many due
    the same day" always resolves to a concrete next date instead of
    just re-competing for a slot on every later call.
    """
    due_qs = (
        ChapterRevision.objects.filter(
            user=profile.user,
            status__in=[RevisionStatusChoices.PENDING, RevisionStatusChoices.DUE],
            scheduled_date__lte=today,
        )
        .select_related('chapter', 'chapter__subject')
        .order_by('scheduled_date', 'revision_number')
    )

    selected = list(due_qs[:MAX_REVISIONS_PER_DAY])
    overflow = list(due_qs[MAX_REVISIONS_PER_DAY:])

    for rev in overflow:
        if rev.status != RevisionStatusChoices.PENDING:
            continue
        new_date = _find_next_available_revision_slot(
            rev.user, today + timedelta(days=1)
        )
        rev.scheduled_date = new_date
        rev.save(update_fields=['scheduled_date', 'updated_at'])
        _cascade_adjust_subsequent_revisions(rev, today)

    due_revisions = []
    for rev in selected:
        due_revisions.append({
            'id': rev.id,
            'chapter_id': rev.chapter_id,
            'chapter_name': rev.chapter.name,
            'subject_name': rev.chapter.subject.name,
            'revision_number': rev.revision_number,
            'estimated_hours': float(rev.estimated_hours),
            'scheduled_date': rev.scheduled_date,
        })
    return due_revisions

def _revision_display_name(revision_number):
    return ChapterRevision.REVISION_NAMES.get(revision_number, f"Revision {revision_number}")

def _build_revision_tasks(due_revisions):
    """
    Turns due-revision dicts into Task-shaped dicts, matching the same
    schema Gemini's parsed tasks use (title/description/subject/chapter/
    sub_topics/hours/difficulty/priority/type/is_carry_over/is_backlog),
    plus one extra key `_revision_id` that _execute_plan_generation()
    reads (and strips before saving) to link the created Task back to
    its ChapterRevision row.

    Deterministic and AI-free by design - a recall check on already
    mastered material doesn't need creative reasoning, and building it
    server-side keeps the Gemini prompt/response small (see
    gemini_service.py's note about not duplicating this).
    """
    tasks = []
    for rev in due_revisions:
        subtopic_names = list(
            ChapterSubTopic.objects.filter(chapter_id=rev['chapter_id'])
            .order_by('order')
            .values_list('name', flat=True)[:3]
        )
        if not subtopic_names:
            subtopic_names = ["Full chapter recap"]

        tasks.append({
            'title': f"{_revision_display_name(rev['revision_number'])}: {rev['chapter_name']}",
            'description': (
                f"Spaced-repetition recall check for {rev['chapter_name']} "
                f"({rev['subject_name']}). Quickly work through: "
                f"{', '.join(subtopic_names)} without referring back to notes first - "
                f"then check your work."
            ),
            'subject': rev['subject_name'],
            'chapter': rev['chapter_name'],
            'sub_topics': subtopic_names,
            'hours': round(rev['estimated_hours'], 1),
            'difficulty': 'MEDIUM',
            'priority': 'HIGH' if rev['revision_number'] <= 2 else 'MEDIUM',
            'type': 'REVISE',
            'is_carry_over': False,
            'is_backlog': False,
            '_revision_id': rev['id'],
        })
    return tasks

@login_required
def check_extra_revision_api(request):
    """
    Read-only check for a single upcoming revision that could be pulled
    forward today. Called when the user completes all tasks.
    """
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Profile not found.'}, status=404)

    today = get_effective_today()
    today_plan = Plan.objects.filter(user=profile, plan_date=today).first()

    if not today_plan or not today_plan.is_full_plan:
        return JsonResponse({'status': 'success', 'available': False, 'show_practice': False})

    total_tasks = Task.objects.filter(plan=today_plan).count()
    completed_tasks = Task.objects.filter(plan=today_plan, is_completed=True).count()
    if not (total_tasks > 0 and completed_tasks == total_tasks):
        return JsonResponse({'status': 'success', 'available': False, 'show_practice': False})

    # Check if an extra revision was already added today
    already_added_extra = Task.objects.filter(
        plan=today_plan, ai_recommendation__is_extra_pulled_forward=True
    ).exists()
    if already_added_extra:
        return JsonResponse({
            'status': 'success', 
            'available': False, 
            'already_added': True,
            'show_practice': True,
            'message': 'You already added an extra revision today!'
        })

    chapters_revised_today = _get_chapters_revised_today(profile.user, today)
    revision = _get_next_upcoming_revision(
        profile.user, today, exclude_chapter_ids=chapters_revised_today
    )
    if not revision:
        # No upcoming revisions - show practice mode
        return JsonResponse({
            'status': 'success',
            'available': False,
            'show_practice': True,
            'message': '🎉 No upcoming revisions! Take a break!'
        })

    hours_left = _get_hours_left_before_cutover()
    estimated_hours = float(revision.estimated_hours)

    # If revision doesn't fit, show practice mode
    if hours_left < estimated_hours:
        return JsonResponse({
            'status': 'success',
            'available': False,
            'show_practice': True,
            'no_fit': True,
            'hours_left': hours_left,
            'message': f"Not enough time left ({hours_left}h left, needs {estimated_hours}h)",
            'revision': {
                'id': revision.id,
                'chapter_name': revision.chapter.name,
                'subject_name': revision.chapter.subject.name,
                'revision_number': revision.revision_number,
                'display_name': _revision_display_name(revision.revision_number),
                'estimated_hours': estimated_hours,
            },
        })

    # Revision available AND fits
    return JsonResponse({
        'status': 'success',
        'available': True,
        'show_practice': False,
        'fits': True,
        'hours_left': hours_left,
        'revision': {
            'id': revision.id,
            'chapter_name': revision.chapter.name,
            'subject_name': revision.chapter.subject.name,
            'revision_number': revision.revision_number,
            'display_name': _revision_display_name(revision.revision_number),
            'estimated_hours': estimated_hours,
            'scheduled_date': revision.scheduled_date.isoformat(),
        },
    })


@login_required
def add_extra_revision_api(request):
    """
    Only called after explicit user opt-in. Re-derives the revision and
    re-checks fit server-side - never trusts a stale frontend snapshot.
    Creates the Task the same way _execute_plan_generation() does for a
    normal due revision, but ADDS its hours on top of the plan's totals
    instead of drawing from an existing budget, since this is extra
    work beyond what was planned for the day.

    ONE-EXTRA-REVISION-PER-DAY CAP: re-checked here too (not just in the
    check endpoints) because this is the actual mutation - a stale
    frontend state, a double-click, or two tabs both showing the offer
    must never be able to create a second extra-revision task for the
    same day. The guard is the same ai_recommendation flag check used
    everywhere else this cap matters.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Profile not found.'}, status=404)

    today = get_effective_today()
    today_plan = Plan.objects.filter(user=profile, plan_date=today).first()

    if not today_plan or not today_plan.is_full_plan:
        return JsonResponse({'status': 'error', 'message': 'No active plan for today.'})

    already_added_extra = Task.objects.filter(
        plan=today_plan, ai_recommendation__is_extra_pulled_forward=True
    ).exists()
    if already_added_extra:
        return JsonResponse({
            'status': 'error',
            'message': "You've already added an extra revision for today.",
        })

    chapters_revised_today = _get_chapters_revised_today(profile.user, today)
    revision = _get_next_upcoming_revision(
        profile.user, today, exclude_chapter_ids=chapters_revised_today
    )
    if not revision:
        return JsonResponse({'status': 'error', 'message': 'No upcoming revision available.'})

    hours_left = _get_hours_left_before_cutover()
    estimated_hours = float(revision.estimated_hours)
    if hours_left < estimated_hours:
        return JsonResponse({
            'status': 'error',
            'message': f"Not enough time left today ({hours_left}h left, needs {estimated_hours}h).",
        })

    try:
        task_dict = _build_revision_tasks([{
            'id': revision.id,
            'chapter_id': revision.chapter_id,
            'chapter_name': revision.chapter.name,
            'subject_name': revision.chapter.subject.name,
            'revision_number': revision.revision_number,
            'estimated_hours': estimated_hours,
            'scheduled_date': revision.scheduled_date,
        }])[0]

        subtopic_ids = list(
            ChapterSubTopic.objects.filter(
                chapter_id=revision.chapter_id, name__in=task_dict['sub_topics']
            ).values_list('id', flat=True)
        )

        new_task = Task.objects.create(
            plan=today_plan,
            user=profile,
            title=task_dict['title'],
            description=task_dict['description'],
            subject=task_dict['subject'],
            chapter=task_dict['chapter'],
            sub_topic_ids=subtopic_ids,
            estimated_hours=task_dict['hours'],
            status=TaskStatusChoices.PENDING,
            due_date=today,
            order=Task.objects.filter(plan=today_plan).count(),
            ai_generated=False,
            ai_recommendation={
                'difficulty': task_dict['difficulty'],
                'priority': task_dict['priority'],
                'is_carry_over': False,
                'is_backlog': False,
                'is_revision': True,
                'is_extra_pulled_forward': True,
            },
        )

        revision.status = RevisionStatusChoices.DUE
        revision.task = new_task
        revision.save(update_fields=['status', 'task', 'updated_at'])

        today_plan.total_study_hours = float(today_plan.total_study_hours or 0) + estimated_hours
        today_plan.remaining_study_hours = float(today_plan.remaining_study_hours or 0) + estimated_hours
        today_plan.status = PlanStatusChoices.ACTIVE
        today_plan.save(update_fields=['total_study_hours', 'remaining_study_hours', 'status', 'updated_at'])

        create_or_update_daily_history(profile, today_plan, today)

        return JsonResponse({
            'status': 'success',
            'message': 'Extra revision added!',
            'task_id': new_task.id,
            'task_title': new_task.title,
        })

    except Exception as e:
        print(f"Add extra revision error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})

@login_required
def generate_plan_api(request, regeneration_reason=None):
    """
    Kicks off plan generation and returns almost immediately.

    The actual Gemini call (the slow part) now runs on a background
    thread via _execute_plan_generation - this view only validates the
    request, flips the plan into GENERATING, and starts that thread. The
    frontend loader is no longer tied to how long Gemini takes; it can
    show for a fixed 15s and move on, while `plan_generation_status_api`
    (polled from anywhere on the site) reports when the background work
    actually finishes so a toast can be shown.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})

        today = get_effective_today()
        plan = Plan.objects.filter(user=profile, plan_date=today).first()

        if not plan:
            return JsonResponse({'status': 'error', 'message': 'No plan found for today.'})
        if not plan.has_mood:
            return JsonResponse({'status': 'error', 'message': 'Please select your mood first.'})
        if not plan.total_study_hours or plan.total_study_hours <= 0:
            return JsonResponse({'status': 'error', 'message': 'No study hours set. Please save your mood first.'})

        
        if plan.generation_status == 'GENERATING':
            return JsonResponse({
                'status': 'success',
                'message': 'Your plan is already being generated.',
                'plan_id': plan.id,
                'generating': True,
            })

        existing_tasks = Task.objects.filter(plan=plan)
        completed_tasks = existing_tasks.filter(is_completed=True)
        completed_hours = sum(float(t.estimated_hours) for t in completed_tasks)

        total_hours = float(plan.total_study_hours)
        remaining_hours = total_hours - completed_hours

        if remaining_hours <= 0.1:
            plan.status = PlanStatusChoices.COMPLETED
            plan.save()
            create_or_update_daily_history(profile, plan, today)
            return JsonResponse({
                'status': 'success',
                'message': 'All tasks are completed! 🎉',
                'plan_id': plan.id,
                'is_complete': True
            })

        
        plan.generation_status = 'GENERATING'
        plan.generation_started_at = timezone.now()
        plan.generation_completed_at = None
        plan.generation_error = None
        plan.notified = False
        plan.save(update_fields=[
            'generation_status', 'generation_started_at',
            'generation_completed_at', 'generation_error', 'notified',
        ])

        thread = threading.Thread(
            target=_execute_plan_generation,
            args=(plan.id, profile.id, regeneration_reason),
            daemon=True,
        )
        thread.start()

        return JsonResponse({
            'status': 'success',
            'message': 'Plan generation started.',
            'plan_id': plan.id,
            'generating': True,
        })

    except Exception as e:
        print(f"Generate plan error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})


def _execute_plan_generation(plan_id, profile_id, regeneration_reason=None):
    """
    Runs the actual (slow) Gemini call + task creation on a background
    thread, outside the request/response cycle.

    Runs on its own thread, so it needs `close_old_connections()` at the
    start (in case this thread inherited a stale connection) and in the
    `finally` block (so it doesn't leak a connection Django doesn't know
    to reuse/close on its own, since there's no request cycle to do that
    for us here).

    REVISION INTEGRATION: before calling Gemini, we pull whatever
    ChapterRevision rows are due today (_get_due_revisions), turn them
    into ready-made Task dicts (_build_revision_tasks), and subtract
    their hours from the budget handed to Gemini. Gemini therefore only
    ever plans the LEFTOVER hours - it never has to reason about
    revisions at all, which keeps the prompt/response small and the
    call fast. The revision task dicts are prepended to whatever Gemini
    returns, and both go through the exact same Task-creation loop
    below, so revisions and AI tasks end up as ordinary Task rows -
    revisions are just tagged via the ChapterRevision.task FK afterward.
    """
    close_old_connections()
    try:
        profile = UserProfile.objects.get(id=profile_id)
        plan = Plan.objects.get(id=plan_id)
        today = get_effective_today()

        exam_prefix = 'JEE'
        if profile.target_examination:
            exam_prefix = profile.target_examination.split('_')[0].upper()

        existing_tasks = Task.objects.filter(plan=plan)
        completed_tasks = existing_tasks.filter(is_completed=True)
        completed_hours = sum(float(t.estimated_hours) for t in completed_tasks)

        total_hours = float(plan.total_study_hours)
        remaining_hours = total_hours - completed_hours

        all_chapter_progress = _get_chapter_progress_table(profile.user, profile, exam_prefix)
        pending_chapters = _filter_pending_chapters(all_chapter_progress, profile.user)

        backlog_items = _get_backlog_items(profile)
        yesterday_summary = _get_yesterday_summary(profile)
        completed_tasks_summary = _get_completed_tasks_summary(plan)

        # ---- Revisions: computed server-side, BEFORE the Gemini call ----
        due_revisions = _get_due_revisions(profile, today)
        revision_task_dicts = _build_revision_tasks(due_revisions)
        revision_hours_total = sum(t['hours'] for t in revision_task_dicts)

        ai_budget_hours = round(max(0.5, remaining_hours - revision_hours_total), 1)

        gemini_generator = GeminiPlanGenerator()
        ai_response = gemini_generator.generate_plan(
            user_profile=profile,
            plan=plan,
            chapter_progress=pending_chapters,
            backlog_items=backlog_items,
            yesterday_summary=yesterday_summary,
            mood=plan.mood_at_creation,
            adjusted_hours=ai_budget_hours,
            completed_tasks=completed_tasks_summary,
            completed_hours=completed_hours,
            regeneration_reason=regeneration_reason,
            has_scheduled_revisions=bool(revision_task_dicts),
        )
        existing_tasks.filter(is_completed=False).delete()

        plan.ai_generated = True
        plan.ai_response = ai_response
        plan.name = ai_response.get('plan_name', f"Study Plan - {today.strftime('%b %d, %Y')}")
        plan.save()

        tasks_data = revision_task_dicts + ai_response.get('tasks', [])

        for idx, task_data in enumerate(tasks_data):
            subtopic_ids = []
            subtopic_names = task_data.get('sub_topics', [])
            chapter_name = task_data.get('chapter', '')
            subject_name = task_data.get('subject', '')

            if subtopic_names and chapter_name:
                try:
                    chapter = Chapter.objects.get(
                        name=chapter_name,
                        subject__name=subject_name
                    )
                    for name in subtopic_names:
                        subtopic = ChapterSubTopic.objects.filter(
                            chapter=chapter,
                            name=name
                        ).first()
                        if subtopic:
                            subtopic_ids.append(subtopic.id)
                except Chapter.DoesNotExist:
                    pass

            revision_id = task_data.get('_revision_id')

            new_task = Task.objects.create(
                plan=plan,
                user=profile,
                title=task_data.get('title', f"Task {idx + 1}"),
                description=task_data.get('description', ''),
                subject=task_data.get('subject', 'General'),
                chapter=task_data.get('chapter', ''),
                sub_topic_ids=subtopic_ids,
                estimated_hours=task_data.get('hours', 1.0),
                status='PENDING',
                due_date=today,
                order=idx,
                ai_generated=(revision_id is None),
                ai_recommendation={
                    'difficulty': task_data.get('difficulty', 'MEDIUM'),
                    'priority': task_data.get('priority', 'MEDIUM'),
                    'is_carry_over': task_data.get('is_carry_over', False),
                    'is_backlog': task_data.get('is_backlog', False),
                    'is_revision': revision_id is not None,
                }
            )

            if revision_id is not None:
                ChapterRevision.objects.filter(id=revision_id).update(
                    status=RevisionStatusChoices.DUE, task=new_task
                )

        plan.remaining_study_hours = remaining_hours
        plan.completed_study_hours = completed_hours
        plan.status = PlanStatusChoices.ACTIVE
        plan.generation_status = 'COMPLETED'
        plan.generation_completed_at = timezone.now()

        if revision_task_dicts and plan.ai_response is not None:
            breakdown = plan.ai_response.setdefault('breakdown', {})
            subject_breakdown = breakdown.setdefault('subject_breakdown', {})
            for t in revision_task_dicts:
                subject_breakdown[t['subject']] = round(
                    subject_breakdown.get(t['subject'], 0) + t['hours'], 1
                )
            plan.ai_response['total_hours'] = round(
                float(plan.ai_response.get('total_hours', 0)) + revision_hours_total, 1
            )

        plan.save()

        create_or_update_daily_history(profile, plan, today)

    except Exception as e:
        print(f"Background plan generation error: {e}")
        import traceback
        traceback.print_exc()
        try:
            Plan.objects.filter(id=plan_id).update(
                generation_status='FAILED',
                generation_error=str(e)[:500],
                generation_completed_at=timezone.now(),
                notified=False,
            )
        except Exception as inner_e:
            print(f"Failed to record generation failure: {inner_e}")
    finally:
        close_old_connections()


@login_required
def plan_generation_status_api(request):
    """
    Polled from a small script included on every page (not just
    /plans/), so the "plan ready" toast can appear no matter where the
    user is browsing when the background thread finishes.

    `notified` flips to True the moment a COMPLETED/FAILED status is
    served from here, via an atomic filter().update(), so the toast
    fires exactly once even if two tabs happen to poll at the same
    instant.
    """
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Profile not found.'}, status=404)

    today = get_effective_today()
    plan = Plan.objects.filter(user=profile, plan_date=today).first()

    if not plan:
        return JsonResponse({'status': 'success', 'generation_status': 'IDLE', 'show_toast': False})

    show_toast = False
    if plan.generation_status in ('COMPLETED', 'FAILED') and not plan.notified:
        updated = Plan.objects.filter(id=plan.id, notified=False).update(notified=True)
        show_toast = updated > 0

    if plan.generation_status == 'COMPLETED':
        message = 'Your plan for today is successfully generated! 🎉'
    elif plan.generation_status == 'FAILED':
        message = 'Plan generation failed - please try again.'
    else:
        message = None

    return JsonResponse({
        'status': 'success',
        'generation_status': plan.generation_status,
        'show_toast': show_toast,
        'plan_id': plan.id,
        'message': message,
    })


@login_required
def save_mood_api(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        data = json.loads(request.body)
        mood = data.get('mood')
        energy_level = data.get('energy_level', 3)
        choice = data.get('choice')
        adjusted_hours = data.get('adjusted_hours')
        base_hours = data.get('base_hours')
        is_capped = data.get('is_capped', False)
        cap_reason = data.get('cap_reason', '')

        if not mood:
            return JsonResponse({'status': 'error', 'message': 'Mood is required.'})

        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})

        today = get_effective_today()

        plan, created = Plan.objects.get_or_create(
            user=profile,
            plan_date=today,
            defaults={
                'status': PlanStatusChoices.PENDING
            }
        )

        plan.mood_at_creation = mood
        plan.energy_level = int(energy_level) if energy_level else 3
        
        if choice == 'adjust':
            plan.total_study_hours = adjusted_hours
            plan.remaining_study_hours = adjusted_hours
        else:
            plan.total_study_hours = base_hours
            plan.remaining_study_hours = base_hours

        if is_capped:
            plan.name = f"Plan - {today.strftime('%b %d, %Y')} (Capped: {cap_reason})"
        else:
            plan.name = f"Plan - {today.strftime('%b %d, %Y')}"

        plan.completed_study_hours = 0
        plan.status = PlanStatusChoices.PENDING
        plan.save()

        create_or_update_daily_history(profile, plan, today)

        return JsonResponse({
            'status': 'success',
            'message': 'Mood saved successfully!' + (' (Hours were capped due to time constraint)' if is_capped else ''),
            'plan_id': plan.id,
            'mood': mood,
            'energy_level': plan.energy_level,
            'total_hours': float(plan.total_study_hours) if plan.total_study_hours else 0,
            'is_capped': is_capped,
            'cap_reason': cap_reason,
        })

    except Exception as e:
        print(f"Save mood error: {e}")
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def toggle_task(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        data = json.loads(request.body)
        task_id = data.get('task_id')
        completed = data.get('completed')

        task = get_object_or_404(Task, id=task_id, user=request.user.profile)

        if completed:
            task.mark_completed()
        else:
            task.is_completed = False
            task.status = TaskStatusChoices.PENDING
            task.completed_date = None
            task.save()

            plan = task.plan
            plan.completed_study_hours = max(0, float(plan.completed_study_hours or 0) - float(task.estimated_hours))
            plan.remaining_study_hours = float(plan.total_study_hours or 0) - float(plan.completed_study_hours or 0)
            plan.save()

        return JsonResponse({'status': 'success', 'message': 'Task updated.'})

    except Exception as e:
        print(f"Toggle task error: {e}")
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def toggle_task_api(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        data = json.loads(request.body)
        task_id = data.get('task_id')
        completed = data.get('completed')

        if not task_id:
            return JsonResponse({'status': 'error', 'message': 'Task ID is required.'})

        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})

        task = get_object_or_404(Task, id=task_id, user=profile)

        if completed:
            task.is_completed = True
            task.status = TaskStatusChoices.COMPLETED
            task.completed_date = timezone.now()
            task.save()

            plan = task.plan
            plan.completed_study_hours = float(plan.completed_study_hours or 0) + float(task.estimated_hours)
            plan.remaining_study_hours = float(plan.total_study_hours or 0) - float(plan.completed_study_hours or 0)

            total_tasks = Task.objects.filter(plan=plan).count()
            completed_tasks = Task.objects.filter(plan=plan, is_completed=True).count()
            if total_tasks > 0 and completed_tasks == total_tasks:
                plan.status = PlanStatusChoices.COMPLETED

            plan.save()

            create_or_update_daily_history(profile, plan, plan.plan_date)
            update_user_streak(profile)

            if task.sub_topic_ids:
                for subtopic_id in task.sub_topic_ids:
                    progress, created = UserSubTopicProgress.objects.get_or_create(
                        user=request.user,
                        sub_topic_id=subtopic_id,
                        defaults={'status': 'COMPLETED', 'completed_at': timezone.now()}
                    )
                    if not created:
                        progress.status = 'COMPLETED'
                        progress.completed_at = timezone.now()
                        progress.save()

                try:
                    first_subtopic = ChapterSubTopic.objects.filter(
                        id=task.sub_topic_ids[0]
                    ).first()
                    if first_subtopic:
                        _check_chapter_completion(request.user, profile, first_subtopic.chapter)
                except Exception as e:
                    print(f"Error checking chapter completion: {e}")
            _resolve_backlogs_for_subject_chapter(profile, task.subject, task.chapter, task.sub_topic_ids)

           
            revision = task.chapter_revision.first()
            if revision:
                revision.mark_completed()

            try:
                from django.db import transaction
                with transaction.atomic():
                    effective_today = get_effective_today()
                    week_start = get_week_start_for_leaderboard(effective_today)
                    cache_exists = WeeklyLeaderboardCache.objects.filter(week_start=week_start, is_active=True).exists()
                    if cache_exists:
                        update_leaderboard_for_user(profile, week_start)
            except Exception as e:
                print(f"Leaderboard update error: {e}")

            return JsonResponse({
                'status': 'success',
                'message': 'Task marked as completed! 🎉'
            })
        else:
            task.is_completed = False
            task.status = TaskStatusChoices.PENDING
            task.completed_date = None
            task.save()

            plan = task.plan
            plan.completed_study_hours = max(0, float(plan.completed_study_hours or 0) - float(task.estimated_hours))
            plan.remaining_study_hours = float(plan.total_study_hours or 0) - float(plan.completed_study_hours or 0)
            plan.status = PlanStatusChoices.ACTIVE
            plan.save()

            create_or_update_daily_history(profile, plan, plan.plan_date)

         
            revision = task.chapter_revision.first()
            if revision:
                revision.mark_incomplete()

            return JsonResponse({
                'status': 'success',
                'message': 'Task unmarked.'
            })

    except Task.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Task not found.'})
    except Exception as e:
        print(f"Toggle task error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})


def _check_chapter_completion(user, profile, chapter):
    """
    Check if all sub-topics of a chapter are completed. If so, mark the
    chapter Completed and resolve any open backlog items pointing at it.
    """
    all_subtopics = ChapterSubTopic.objects.filter(chapter=chapter)
    total_count = all_subtopics.count()

    if total_count == 0:
        return

    completed_count = UserSubTopicProgress.objects.filter(
        user=user,
        sub_topic__in=all_subtopics,
        status='COMPLETED'
    ).count()

    if completed_count == total_count:
        progress, created = UserChapterProgress.objects.get_or_create(
            user=user,
            chapter=chapter
        )
        progress.status = 'Completed'
        progress.completed_at = timezone.now()
        progress.save()
        _resolve_backlogs_for_subject_chapter(profile, chapter.subject.name, chapter.name, None)
    elif completed_count > 0:
        progress, created = UserChapterProgress.objects.get_or_create(
            user=user,
            chapter=chapter
        )
        if progress.status != 'Completed':
            progress.status = 'Partial'
            progress.save()


@login_required
def regenerate_plan_api(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})

        today = get_effective_today()
        plan = Plan.objects.filter(user=profile, plan_date=today).first()

        if not plan:
            return JsonResponse({'status': 'error', 'message': 'No plan found for today.'})

        if not plan.has_mood:
            return JsonResponse({'status': 'error', 'message': 'No mood saved. Please set your mood first.'})

        if not plan.total_study_hours or plan.total_study_hours <= 0:
            return JsonResponse({'status': 'error', 'message': 'No study hours set. Please save your mood first.'})

        try:
            body = json.loads(request.body) if request.body else {}
        except json.JSONDecodeError:
            body = {}

        allowed_reason_types = {'TOO_HEAVY', 'TOO_LIGHT', 'WRONG_SUBJECTS', 'FRESH_TAKE', 'GENERAL'}
        reason_type = body.get('reason_type') or 'GENERAL'
        if reason_type not in allowed_reason_types:
            reason_type = 'GENERAL'
        reason_note = (body.get('reason') or '').strip()

        regeneration_reason = None
        if reason_type != 'GENERAL' or reason_note:
            regeneration_reason = {'type': reason_type, 'note': reason_note}

        plan.regeneration_count += 1
        plan.save()

       
        Task.objects.filter(plan=plan, is_completed=False, chapter_revision__isnull=True).delete()
        ChapterRevision.objects.filter(
            task__plan=plan, task__is_completed=False, status=RevisionStatusChoices.DUE
        ).update(task=None, status=RevisionStatusChoices.PENDING)
        Task.objects.filter(plan=plan, is_completed=False, chapter_revision__isnull=False).delete()

        create_or_update_daily_history(profile, plan, today)

        return generate_plan_api(request, regeneration_reason=regeneration_reason)

    except Exception as e:
        print(f"Regenerate plan error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})

def get_week_start_for_leaderboard(ref_date):
    """
    Get the start of the week (Sunday) for leaderboard.
    """
    days_since_sunday = (ref_date.weekday() + 1) % 7
    return ref_date - timedelta(days=days_since_sunday)


def calculate_user_weekly_score(profile, week_start, week_end):
    """
    Calculate weekly metrics for a single user.
    """
    daily_histories = DailyHistory.objects.filter(
        user=profile,
        entry_date__gte=week_start,
        entry_date__lte=week_end
    ).order_by('entry_date')
    
    if not daily_histories.exists():
        return None
    
    avg_completion = daily_histories.aggregate(
        avg_completion=models.Avg('completion_percentage')
    )['avg_completion'] or 0
    
    user_streak = profile.current_streak if hasattr(profile, 'current_streak') else 0
    
    total_tasks = daily_histories.aggregate(
        total_tasks=models.Sum('completed_tasks')
    )['total_tasks'] or 0
    
    total_hours = daily_histories.aggregate(
        total_hours=models.Sum('total_hours')
    )['total_hours'] or 0
    
    days_active = daily_histories.count()
    days_in_week = min(7, (get_effective_today() - week_start).days + 1)
    if days_in_week > 0:
        consistency = (days_active / days_in_week) * 100
    else:
        consistency = 0
    
    perfect_days = daily_histories.filter(
        completion_percentage=100.0
    ).count()
    
    return {
        'profile': profile,
        'avg_completion': float(avg_completion),
        'weekly_streak': user_streak,
        'total_tasks': total_tasks,
        'total_hours': float(total_hours),
        'consistency': consistency,
        'perfect_days': perfect_days,
        'days_active': days_active,
        'days_in_week': days_in_week,
    }


def calculate_leaderboard_score(metrics):
    """
    Calculate scores from metrics.
    """
    if not metrics:
        return None
    
    raw_score = (
        metrics['avg_completion'] * 0.30 +
        metrics['weekly_streak'] * 0.25 +
        min(metrics['total_tasks'], 50) * 0.20 +
        min(metrics['total_hours'], 30) * 0.15 +
        metrics['consistency'] * 0.10
    )
    
    max_raw_score = (
        100 * 0.30 + 7 * 0.25 + 50 * 0.20 + 30 * 0.15 + 100 * 0.10
    )
    
    if max_raw_score > 0:
        normalized_score = (raw_score / max_raw_score) * 100
    else:
        normalized_score = 0
    
    bonus_score = 0
    bonus_score += min(metrics['total_tasks'] // 5, 10)
    bonus_score += metrics['perfect_days'] * 3
    
    final_score = (normalized_score * 0.70) + (bonus_score * 0.30)
    
    return {
        'raw_score': raw_score,
        'normalized_score': normalized_score,
        'bonus_score': bonus_score,
        'final_score': final_score,
    }


def update_weekly_leaderboard(week_start=None):
    """
    Update the weekly leaderboard cache for all users.
    Uses update_or_create to handle existing entries properly.
    """
    if not week_start:
        effective_today = get_effective_today()
        week_start = get_week_start_for_leaderboard(effective_today)
    
    week_end = week_start + timedelta(days=6)
    
    from django.db.models import Q
    from users.models import UserProfile
    
   
    active_profiles = UserProfile.objects.filter(
        Q(daily_history__entry_date__gte=week_start) &
        Q(daily_history__entry_date__lte=week_end)
    ).distinct()
    
    leaderboard_entries = []
    
    for profile in active_profiles:
        metrics = calculate_user_weekly_score(profile, week_start, week_end)
        if metrics:
            scores = calculate_leaderboard_score(metrics)
            if scores:
                leaderboard_entries.append({
                    'profile': profile,
                    'metrics': metrics,
                    'scores': scores,
                })
    
    
    leaderboard_entries.sort(
        key=lambda x: x['scores']['final_score'],
        reverse=True
    )
    
    from django.db import transaction
    
    with transaction.atomic():
        WeeklyLeaderboardCache.objects.filter(
            week_start=week_start
        ).update(is_active=False)
        
        
        for rank, entry in enumerate(leaderboard_entries, 1):
            metrics = entry['metrics']
            scores = entry['scores']

            
            cache_entry, created = WeeklyLeaderboardCache.objects.update_or_create(
                user=entry['profile'],
                week_start=week_start,
                defaults={
                    'week_end': week_end,
                    'avg_completion': metrics['avg_completion'],
                    'weekly_streak': metrics['weekly_streak'],
                    'total_tasks': metrics['total_tasks'],
                    'total_hours': metrics['total_hours'],
                    'consistency': metrics['consistency'],
                    'perfect_days': metrics['perfect_days'],
                    'raw_score': scores['raw_score'],
                    'normalized_score': scores['normalized_score'],
                    'final_score': scores['final_score'],
                    'rank': rank,
                    'is_active': True,
                }
            )
    
    return len(leaderboard_entries)


def update_leaderboard_for_user(profile, week_start):
    """
    Update leaderboard for a single user (called on task completion).
    """
    week_end = week_start + timedelta(days=6)
    
    metrics = calculate_user_weekly_score(profile, week_start, week_end)
    if not metrics:
        return
    
    scores = calculate_leaderboard_score(metrics)
    if not scores:
        return
    
    
    entry, created = WeeklyLeaderboardCache.objects.update_or_create(
        user=profile,
        week_start=week_start,
        defaults={
            'week_end': week_end,
            'avg_completion': metrics['avg_completion'],
            'weekly_streak': metrics['weekly_streak'],
            'total_tasks': metrics['total_tasks'],
            'total_hours': metrics['total_hours'],
            'consistency': metrics['consistency'],
            'perfect_days': metrics['perfect_days'],
            'raw_score': scores['raw_score'],
            'normalized_score': scores['normalized_score'],
            'final_score': scores['final_score'],
            'is_active': True,
        }
    )
    
    recalculate_ranks(week_start)


def recalculate_ranks(week_start):
    """
    Recalculate ranks for all users in a week.
    """
    from django.db import connection
    
    with connection.cursor() as cursor:
        cursor.execute("""
            UPDATE users_weekly_leaderboard_cache AS target
            SET rank = subquery.new_rank
            FROM (
                SELECT 
                    id,
                    ROW_NUMBER() OVER (ORDER BY final_score DESC) as new_rank
                FROM users_weekly_leaderboard_cache
                WHERE week_start = %s
                AND is_active = true
            ) AS subquery
            WHERE target.id = subquery.id
            AND target.week_start = %s
        """, [week_start, week_start])


def get_leaderboard_data(week_start=None, limit=100):
    """
    Get leaderboard data for display.
    """
    if not week_start:
        effective_today = get_effective_today()
        week_start = get_week_start_for_leaderboard(effective_today)
    
    entries = WeeklyLeaderboardCache.objects.filter(
        week_start=week_start,
        is_active=True
    ).select_related('user', 'user__user').order_by('rank')[:limit]
    
    
    user_ids = [entry.user.user.id for entry in entries]
    from django.contrib.auth import get_user_model
    CustomUser = get_user_model()
    users_with_profiles = CustomUser.objects.filter(id__in=user_ids).select_related('profile')
    profile_map = {u.id: u.profile for u in users_with_profiles}
    
    
    for entry in entries:
        user_id = entry.user.user.id
        if user_id in profile_map:
            entry.user.current_streak = profile_map[user_id].current_streak
        else:
            entry.user.current_streak = 0
    
    return entries


def get_user_rank(user_profile, week_start=None):
    """
    Get the current user's rank.
    """
    if not week_start:
        effective_today = get_effective_today()
        week_start = get_week_start_for_leaderboard(effective_today)
    
    entry = WeeklyLeaderboardCache.objects.filter(
        user=user_profile,
        week_start=week_start,
        is_active=True
    ).first()
    
    return entry.rank if entry else None
def get_available_leaderboard_weeks(n=4):
    """
    Week_start dates for the current week and the (n-1) preceding weeks,
    newest first. Nothing needs to be deleted between weeks for this to
    work - WeeklyLeaderboardCache rows persist once created, so the past
    4 weeks are already "stored" by the time this is called.
    """
    effective_today = get_effective_today()
    current_week_start = get_week_start_for_leaderboard(effective_today)
    return [current_week_start - timedelta(weeks=i) for i in range(n)]


def get_week_label(week_offset):
    if week_offset == 0:
        return 'This Week'
    if week_offset == 1: 
        return 'Last Week'
    return f'{week_offset} Weeks Ago'


def get_monthly_leaderboard_data(weeks=4, limit=100):
    """
    Rolls up the last `weeks` WeeklyLeaderboardCache entries per user into
    a monthly ranking. Pure aggregation over already-persisted weekly
    rows - no new model/table needed.
    """
    week_starts = get_available_leaderboard_weeks(weeks)

    entries = WeeklyLeaderboardCache.objects.filter(
        week_start__in=week_starts
    ).select_related('user', 'user__user')

    agg = {}
    for e in entries:
        pid = e.user_id
        bucket = agg.setdefault(pid, {
            'profile': e.user,
            'completion_sum': 0.0,
            'weeks_counted': 0,
            'best_streak': 0,
            'total_tasks': 0,
            'total_hours': 0.0,
            'perfect_days': 0,
            'score_sum': 0.0,
        })
        bucket['completion_sum'] += float(e.avg_completion)
        bucket['weeks_counted'] += 1
        
        user_streak = e.user.current_streak if hasattr(e.user, 'current_streak') else 0
        bucket['best_streak'] = max(bucket['best_streak'], user_streak)
        bucket['total_tasks'] += e.total_tasks
        bucket['total_hours'] += float(e.total_hours)
        bucket['perfect_days'] += e.perfect_days
        bucket['score_sum'] += float(e.final_score)

    results = []
    for pid, b in agg.items():
        avg_completion = b['completion_sum'] / b['weeks_counted'] if b['weeks_counted'] else 0
        monthly_score = b['score_sum'] / weeks
        results.append({
            'profile_id': pid,
            'profile': b['profile'],
            'avg_completion': round(avg_completion, 1),
            'best_streak': b['best_streak'],
            'total_tasks': b['total_tasks'],
            'total_hours': round(b['total_hours'], 1),
            'perfect_days': b['perfect_days'],
            'weeks_active': b['weeks_counted'],
            'monthly_score': round(monthly_score, 2),
        })

    results.sort(key=lambda x: x['monthly_score'], reverse=True)
    for idx, r in enumerate(results, 1):
        r['rank'] = idx

    return results[:limit], week_starts

@login_required
def leaderboard_page(request):
    """
    Leaderboard page view.
    """
    try:
        profile = request.user.profile
        display_name = profile.full_name if profile.full_name else request.user.email
    except UserProfile.DoesNotExist:
        display_name = request.user.email
    
    context = {
        'display_name': display_name,
        'title': 'Leaderboard',
        'today': timezone.localtime().date(),
        'user': request.user,
    }
    return render(request, 'users/leaderboard.html', context)


@login_required
def leaderboard_api(request):
    """
    API endpoint to get weekly leaderboard data.
    """
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Profile not found.'
        }, status=404)

    try:
        week_offset = int(request.GET.get('week_offset', 0))
    except (TypeError, ValueError):
        week_offset = 0
    week_offset = max(0, week_offset)

    effective_today = get_effective_today()
    current_week_start = get_week_start_for_leaderboard(effective_today)
    week_start = current_week_start - timedelta(weeks=week_offset)
    week_end = week_start + timedelta(days=6)

    cache_exists = WeeklyLeaderboardCache.objects.filter(
        week_start=week_start,
        is_active=True
    ).exists()

    if not cache_exists:
        update_weekly_leaderboard(week_start)

    entries = get_leaderboard_data(week_start)

    current_user_rank = get_user_rank(profile, week_start)
    current_user_score = None

    current_entry = WeeklyLeaderboardCache.objects.filter(
        user=profile,
        week_start=week_start,
        is_active=True
    ).first()

    if current_entry:
        current_user_score = round(current_entry.final_score, 2)

    current_user_name = profile.full_name or profile.user.email

    leaderboard_data = []
    for entry in entries:
        user_profile = entry.user
        user_streak = user_profile.current_streak if hasattr(user_profile, 'current_streak') else 0

        leaderboard_data.append({
            'rank': entry.rank,
            'user': {
                'id': user_profile.user.id,
                'name': user_profile.full_name or user_profile.user.email,
                'avatar': user_profile.image.url if user_profile.image else None,
            },
            'score': round(entry.final_score, 2),
            'metrics': {
                'completion': round(entry.avg_completion, 1),
                'streak': user_streak,
                'tasks': entry.total_tasks,
                'hours': float(entry.total_hours),
                'consistency': round(entry.consistency, 1),
                'perfect_days': entry.perfect_days,
            }
        })

    return JsonResponse({
        'status': 'success',
        'week_label': get_week_label(week_offset),
        'week': {
            'start': week_start.isoformat(),
            'end': week_end.isoformat(),
        },
        'leaderboard': leaderboard_data,
        'current_user': {
            'id': profile.user.id,
            'name': current_user_name,
            'rank': current_user_rank if current_user_rank else None,
            'score': current_user_score,
        },
        'total_users': WeeklyLeaderboardCache.objects.filter(
            week_start=week_start,
            is_active=True
        ).count(),
    })


@login_required
def update_leaderboard_manual(request):
    """
    Manually trigger leaderboard update (admin only).
    """
    if not request.user.is_superuser:
        return JsonResponse({
            'status': 'error',
            'message': 'Permission denied.'
        }, status=403)
    
    try:
        count = update_weekly_leaderboard()
        return JsonResponse({
            'status': 'success',
            'message': f'Leaderboard updated with {count} users.',
            'count': count,
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e),
        }, status=500)

LEARNING_RATE_WINDOW_DAYS = 14


def get_syllabus_forecast(user, profile, exam_prefix):
    """
    Projects whether the user will finish the syllabus before their exam
    date, based on their actual average sub-topic completion rate.
    """
    relevant_subtopics = ChapterSubTopic.objects.filter(
        models.Q(chapter__subject__exam_type='BOTH') |
        models.Q(chapter__subject__exam_type=exam_prefix)
    )
    total_subtopics = relevant_subtopics.count()

    completed_qs = UserSubTopicProgress.objects.filter(
        user=user, status='COMPLETED', sub_topic__in=relevant_subtopics
    )
    completed_subtopics = completed_qs.count()
    remaining_subtopics = max(0, total_subtopics - completed_subtopics)

    today = get_effective_today()
    
    daily_history = DailyHistory.objects.filter(
        user=profile,
        completed_tasks__gt=0
    ).order_by('entry_date')
    
    total_active_days = daily_history.count()
    
    if total_active_days > 0:
        avg_daily_pace = completed_subtopics / total_active_days
    else:
        avg_daily_pace = 0
    
    window_start = timezone.now() - timedelta(days=LEARNING_RATE_WINDOW_DAYS)
    recent_completed = completed_qs.filter(completed_at__gte=window_start).count()
    recent_daily_pace = recent_completed / LEARNING_RATE_WINDOW_DAYS if LEARNING_RATE_WINDOW_DAYS > 0 else 0
    
    if total_active_days >= 7:
        daily_pace = avg_daily_pace
        pace_source = f"{total_active_days} days average"
    else:
        daily_pace = recent_daily_pace if recent_daily_pace > 0 else avg_daily_pace
        pace_source = "recent activity"

    result = {
        'total_subtopics': total_subtopics,
        'completed_subtopics': completed_subtopics,
        'remaining_subtopics': remaining_subtopics,
        'daily_pace': round(daily_pace, 2),
        'avg_daily_pace': round(avg_daily_pace, 2),
        'recent_daily_pace': round(recent_daily_pace, 2),
        'total_active_days': total_active_days,
        'pace_source': pace_source,
        'has_exam_date': bool(profile.expected_exam_date),
        'days_until_exam': None,
        'projected_days_needed': None,
        'projected_completion_date': None,
        'completion_chance_percent': None,
        'status_label': 'Not enough data yet',
        'recommendation': None,
    }

    if remaining_subtopics == 0:
        result['completion_chance_percent'] = 100
        result['status_label'] = '🎉 Syllabus already complete! 🎉'
        result['recommendation'] = 'Focus on revision and practice now.'
        return result

    if total_active_days == 0 and daily_pace == 0:
        result['status_label'] = '📚 Start studying to see your forecast!'
        result['completion_chance_percent'] = 0
        result['recommendation'] = 'Complete at least a few topics to get an accurate forecast.'
        return result

    if profile.expected_exam_date:
        days_until_exam = (profile.expected_exam_date - today).days
        result['days_until_exam'] = days_until_exam
    else:
        days_until_exam = None

    if daily_pace <= 0.01:
        result['status_label'] = '📖 Complete a few more topics to see your forecast'
        result['completion_chance_percent'] = 0
        result['recommendation'] = 'Start completing tasks to build your study momentum.'
        return result

    projected_days_needed = remaining_subtopics / daily_pace
    result['projected_days_needed'] = round(projected_days_needed, 1)
    result['projected_completion_date'] = today + timedelta(days=round(projected_days_needed))

    if days_until_exam is None:
        result['status_label'] = f"At your current pace, you'll finish in ~{round(projected_days_needed)} days"
        result['completion_chance_percent'] = None
        result['recommendation'] = f"Add your exam date in profile for a complete forecast."
        return result

    if days_until_exam <= 0:
        result['completion_chance_percent'] = 0
        result['status_label'] = '⚠️ Exam date has passed'
        result['recommendation'] = 'Update your exam date in your profile.'
        return result

    required_pace = remaining_subtopics / days_until_exam
    
    if required_pace > 0:
        raw_chance = (daily_pace / required_pace) * 100
        chance = min(100, max(0, round(raw_chance)))
    else:
        chance = 100

    result['completion_chance_percent'] = chance
    result['required_pace'] = round(required_pace, 2)

    if chance >= 100:
        result['status_label'] = "🚀 On track to finish comfortably before your exam!"
        result['recommendation'] = "Maintain your current pace and consider adding revision, be consistent and practice under time pressure."
    elif chance >= 85:
        result['status_label'] = "✅ Great pace! You're ahead of schedule."
        result['recommendation'] = "Keep up the good work. You can add extra revision or practice."
    elif chance >= 70:
        result['status_label'] = "📊 You're mostly on pace - a small speed-up will help."
        result['recommendation'] = f"Increase daily study by {round((required_pace - daily_pace) * 0.5, 1)} topics/day to get on track."
    elif chance >= 50:
        result['status_label'] = "⚠️ Behind pace - consider increasing your study hours."
        result['recommendation'] = f"Try to complete {round(required_pace, 1)} topics/day instead of {round(daily_pace, 1)}."
    elif chance >= 30:
        result['status_label'] = "🔴 Significantly behind pace - syllabus may be at risk."
        result['recommendation'] = f"Consider increasing study hours or focus on high-weightage chapters."
    else:
        result['status_label'] = "🚨 Critical - syllabus completion is at serious risk."
        result['recommendation'] = f"Need to complete {round(required_pace, 1)} topics/day. Consider a study plan review."

    if total_active_days < 7:
        result['status_label'] += " (Based on limited data)"
        result['recommendation'] += " Your forecast will become more accurate as you study more."

    return result


def get_weekly_trend(profile, weeks=8):
    """
    Last `weeks` Sunday->Saturday buckets, oldest first, for a bar chart.
    """
    today = get_effective_today()
    current_week_start = get_week_start(today)

    trend = []
    for i in range(weeks - 1, -1, -1):
        week_start = current_week_start - timedelta(weeks=i)
        week_end = week_start + timedelta(days=6)

        plans = Plan.objects.filter(
            user=profile, plan_date__gte=week_start, plan_date__lte=week_end,
            total_study_hours__isnull=False
        )
        hours = sum(float(p.completed_study_hours or 0) for p in plans)
        days_studied = sum(
            1 for p in plans if Task.objects.filter(plan=p, is_completed=True).exists()
        )

        trend.append({
            'label': week_start.strftime('%b %d'),
            'hours': round(hours, 1),
            'days_studied': days_studied,
        })

    return trend


def get_daily_completion_trend(profile, days=30):
    """
    Last `days` days of DailyHistory completion %, oldest first, for a
    line chart. Days with no history show 0.
    """
    today = get_effective_today()
    start_date = today - timedelta(days=days - 1)

    history_map = {
        h.entry_date: float(h.completion_percentage)
        for h in DailyHistory.objects.filter(
            user=profile, entry_date__gte=start_date, entry_date__lte=today
        )
    }

    trend = []
    current = start_date
    while current <= today:
        trend.append({
            'label': current.strftime('%b %d'),
            'completion': history_map.get(current, 0),
        })
        current += timedelta(days=1)

    return trend


def get_subject_wise_stats(user, exam_prefix):
    """
    Per-subject completion % based on sub-topic counts.
    """
    subjects = Subject.objects.filter(
        models.Q(exam_type='BOTH') | models.Q(exam_type=exam_prefix)
    ).order_by('display_order')

    result = []
    for subject in subjects:
        subtopics = ChapterSubTopic.objects.filter(chapter__subject=subject)
        total = subtopics.count()
        if total == 0:
            continue
        completed = UserSubTopicProgress.objects.filter(
            user=user, sub_topic__in=subtopics, status='COMPLETED'
        ).count()
        result.append({
            'subject': subject.name,
            'total': total,
            'completed': completed,
            'percentage': round((completed / total) * 100, 1),
        })

    return result


def get_mood_distribution(profile):
    """
    How many times each mood was logged across all plans, for a doughnut
    chart.
    """
    mood_label_map = {
        'ENERGETIC': 'Energetic', 'CONFIDENT': 'Confident', 'HAPPY': 'Happy',
        'FOCUSED': 'Focused', 'MOTIVATED': 'Motivated', 'NEUTRAL': 'Neutral',
        'TIRED': 'Tired', 'STRESSED': 'Stressed', 'ANXIOUS': 'Anxious',
        'BURNT_OUT': 'Burnt Out', 'LAZY': 'Lazy', 'SAD': 'Sad',
    }

    counts = (
        Plan.objects.filter(user=profile, mood_at_creation__isnull=False)
        .values('mood_at_creation')
        .annotate(count=models.Count('id'))
        .order_by('-count')
    )

    return [
        {'label': mood_label_map.get(c['mood_at_creation'], c['mood_at_creation']),
         'count': c['count']}
        for c in counts
    ]


def get_backlog_breakdown(profile):
    """
    Pending/in-progress backlog counts by priority, for a doughnut chart.
    """
    counts = Backlog.objects.filter(
        user=profile, status__in=[BacklogStatusChoices.PENDING, BacklogStatusChoices.IN_PROGRESS]
    ).values('priority').annotate(count=models.Count('id'))

    priority_map = {'HIGH': 'High', 'MEDIUM': 'Medium', 'LOW': 'Low'}
    return [
        {'label': priority_map.get(c['priority'], c['priority']), 'count': c['count']}
        for c in counts
    ]


def get_all_time_stats(profile):
    """
    Lifetime totals across all plans - used for the top summary cards.
    """
    full_plans = Plan.objects.filter(user=profile, total_study_hours__isnull=False)
    
    total_hours_studied = sum(float(p.completed_study_hours or 0) for p in full_plans)
    total_active_days = full_plans.count()
    total_tasks_completed = Task.objects.filter(user=profile, is_completed=True).count()
    avg_hours_per_day = (
        round(total_hours_studied / total_active_days, 1) if total_active_days > 0 else 0
    )

    return {
        'total_hours_studied': round(total_hours_studied, 1),
        'total_active_days': total_active_days,
        'total_tasks_completed': total_tasks_completed,
        'avg_hours_per_day': avg_hours_per_day,
    }

@login_required
def stats_view(request):
    user = request.user

    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        messages.warning(request, 'Please complete your profile first.')
        return redirect('users:profile_edit')

    handle_daily_history(request)

    today = get_effective_today()
    exam_prefix = 'JEE'
    if profile.target_examination:
        exam_prefix = profile.target_examination.split('_')[0].upper()

    relevant_subtopics = ChapterSubTopic.objects.filter(
        models.Q(chapter__subject__exam_type='BOTH') |
        models.Q(chapter__subject__exam_type=exam_prefix)
    )
    total_subtopics = relevant_subtopics.count()
    
    completed_subtopics = UserSubTopicProgress.objects.filter(
        user=user, 
        status='COMPLETED',
        sub_topic__in=relevant_subtopics
    ).count()
    
    overall_progress = (
        round((completed_subtopics / total_subtopics * 100), 1) 
        if total_subtopics > 0 else 0
    )
    
    total_chapters = Chapter.objects.count()
    completed_chapters = UserChapterProgress.objects.filter(
        user=user, status='Completed'
    ).count()

    streak_data = get_streak_status(profile)
    streak = streak_data.get('current_streak', 0)
    longest_streak = streak_data.get('longest_streak', 0)
    streak_history = get_streak_history(profile, days=30)

    all_time = get_all_time_stats(profile)
    weekly_trend = get_weekly_trend(profile, weeks=8)
    daily_trend = get_daily_completion_trend(profile, days=30)
    subject_stats = get_subject_wise_stats(user, exam_prefix)
    mood_distribution = get_mood_distribution(profile)
    backlog_breakdown = get_backlog_breakdown(profile)
    
    forecast = get_syllabus_forecast(user, profile, exam_prefix)

    backlog_pending_count = Backlog.objects.filter(
        user=profile, status__in=[BacklogStatusChoices.PENDING, BacklogStatusChoices.IN_PROGRESS]
    ).count()

    revision_pending_count = ChapterRevision.objects.filter(
        user=user, status__in=[RevisionStatusChoices.PENDING, RevisionStatusChoices.DUE]
    ).count()

    try:
        display_name = profile.full_name if profile.full_name else user.email
    except UserProfile.DoesNotExist:
        display_name = user.email

    context = {
        'user': user,
        'profile': profile,
        'display_name': display_name,
        'title': 'Your Stats',
        'today': today,
        'overall_progress': overall_progress,
        'completed_chapters': completed_subtopics,
        'total_chapters': total_subtopics,
        'streak': streak,
        'longest_streak': longest_streak,
        'streak_data': streak_data,
        'streak_history': streak_history,
        'backlog_pending_count': backlog_pending_count,
        'revision_pending_count': revision_pending_count,
        'chapter_completed': completed_chapters,
        'chapter_total': total_chapters,
        'all_time': all_time,
        'weekly_trend_json': json.dumps(weekly_trend),
        'daily_trend_json': json.dumps(daily_trend),
        'subject_stats_json': json.dumps(subject_stats),
        'mood_distribution_json': json.dumps(mood_distribution),
        'backlog_breakdown_json': json.dumps(backlog_breakdown),
        'forecast': forecast,
    }

    return render(request, 'users/stats.html', context)

@login_required
def streak_api(request):
    """
    API endpoint to get streak data for the current user.
    Returns current streak, longest streak, status, and history.
    """
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Profile not found.'
        }, status=404)
    
    streak_status = get_streak_status(profile)
    streak_history = get_streak_history(profile, days=30)
    
    return JsonResponse({
        'status': 'success',
        'streak': streak_status,
        'history': [
            {
                'date': h['date'].isoformat(),
                'studied': h['studied']
            }
            for h in streak_history
        ]
    })

@login_required
def monthly_leaderboard_api(request):
    """
    API endpoint for the rolled-up "last 4 weeks" leaderboard. Built
    entirely from the WeeklyLeaderboardCache rows the weekly view already
    persists - no extra model/table needed.
    """
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Profile not found.'
        }, status=404)

    results, week_starts = get_monthly_leaderboard_data(weeks=4)

    leaderboard_data = []
    current_user_entry = None
    for r in results:
        user_profile = r['profile']
        user_streak = user_profile.current_streak if hasattr(user_profile, 'current_streak') else 0
        
        entry = {
            'rank': r['rank'],
            'user': {
                'id': user_profile.user.id,
                'name': user_profile.full_name or user_profile.user.email,
                'avatar': user_profile.image.url if user_profile.image else None,
            },
            'score': r['monthly_score'],
            'metrics': {
                'completion': r['avg_completion'],
                'streak': user_streak, 
                'tasks': r['total_tasks'],
                'hours': r['total_hours'],
                'perfect_days': r['perfect_days'],
                'weeks_active': r['weeks_active'],
                'consistency': round((r['weeks_active'] / 4) * 100, 1),
            },
        }
        leaderboard_data.append(entry)
        if r['profile_id'] == profile.id:
            current_user_entry = entry

   
    current_user_name = profile.full_name or profile.user.email
    
    return JsonResponse({
        'status': 'success',
        'is_monthly': True,
        'period': {
            'start': min(week_starts).isoformat(),
            'end': (max(week_starts) + timedelta(days=6)).isoformat(),
            'weeks': len(week_starts),
        },
        'leaderboard': leaderboard_data,
        'current_user': {
            'id': profile.user.id,
            'name': current_user_name,
            'rank': current_user_entry['rank'] if current_user_entry else None,
            'score': current_user_entry['score'] if current_user_entry else None,
        },
        'total_users': len(results),
    })

@login_required
def create_future_plan_api(request):
    """
    API endpoint to create OR UPDATE plans for dates.
    Supports: Regular Study, Non-Study Day, Mock Test, Custom Day
    If a plan already exists for the date, it will be updated.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    
    try:
        data = json.loads(request.body)
        future_date_str = data.get('date')
        plan_type = data.get('plan_type', 'REGULAR')
        
        if not future_date_str:
            return JsonResponse({'status': 'error', 'message': 'Date is required.'})
        
        try:
            future_date = datetime.strptime(future_date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'status': 'error', 'message': 'Invalid date format.'})
        
       
        today = get_effective_today()
        if future_date <= today:
            return JsonResponse({
                'status': 'error', 
                'message': 'Plans can only be created or edited for future dates.'
            })
        
        profile = request.user.profile
        
        
        existing_plan = Plan.objects.filter(
            user=profile,
            plan_date=future_date
        ).first()
        
        is_update = existing_plan is not None
        
        
        if is_update:
            plan = existing_plan
            
            old_tasks = Task.objects.filter(plan=plan)
            
            old_tasks.delete()
        else:
            plan = Plan.objects.create(
                user=profile,
                plan_date=future_date,
                status=PlanStatusChoices.PENDING,
                plan_type=plan_type,
            )
        
        
        plan.plan_type = plan_type
        plan.status = PlanStatusChoices.PENDING
        
        
        plan.non_study_reason = None
        plan.mock_test_subject = None
        plan.mock_test_duration = None
        plan.custom_title = None
        plan.custom_description = None
        plan.mood_at_creation = None
        plan.energy_level = None
        plan.total_study_hours = None
        plan.remaining_study_hours = None
        plan.completed_study_hours = 0
        
        
        if plan_type == 'NON_STUDY':
            plan.non_study_reason = data.get('reason', 'Not specified')
            plan.total_study_hours = 0
            plan.remaining_study_hours = 0
            
        elif plan_type == 'MOCK_TEST':
            subjects = data.get('subjects', ['General'])
            if isinstance(subjects, list):
                plan.mock_test_subject = ', '.join(subjects)
            else:
                plan.mock_test_subject = subjects

            plan.mock_test_duration = data.get('duration', 3.0)
            plan.total_study_hours = data.get('duration', 3.0)
            plan.remaining_study_hours = data.get('duration', 3.0)
            plan.custom_title = data.get('test_name', 'Mock Test')
            
        elif plan_type == 'CUSTOM':
            plan.custom_title = data.get('custom_title', 'Custom Day')
            plan.custom_description = data.get('custom_description', '')
            plan.total_study_hours = data.get('hours', 0)
            plan.remaining_study_hours = data.get('hours', 0)
            
        else:
            mood = data.get('mood', 'NEUTRAL')
            hours = data.get('hours', 4.0)
            plan.mood_at_creation = mood
            plan.energy_level = 3
            plan.total_study_hours = hours
            plan.remaining_study_hours = hours
            plan.completed_study_hours = 0
        
        
        plan.name = f"{dict(Plan.PLAN_TYPE_CHOICES).get(plan_type, 'Plan')} - {future_date.strftime('%b %d, %Y')}"
        
        plan.save()
        
        action = "updated" if is_update else "created"
        
        return JsonResponse({
            'status': 'success',
            'message': f'{dict(Plan.PLAN_TYPE_CHOICES).get(plan_type)} plan {action} for {future_date.strftime("%b %d, %Y")}!',
            'plan_id': plan.id,
            'date': future_date.isoformat(),
            'plan_type': plan_type,
            'is_update': is_update
        })
        
    except Exception as e:
        print(f"Error creating/updating plan: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

@login_required
def get_plan_details_api(request):
    """
    API endpoint to get plan details for editing by plan_id.
    """
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    
    try:
        plan_id = request.GET.get('plan_id')
        
        if not plan_id:
            return JsonResponse({'status': 'error', 'message': 'Plan ID is required.'})
        
        profile = request.user.profile
        plan = get_object_or_404(Plan, id=plan_id, user=profile)
        
        plan_data = {
            'id': plan.id,
            'date': plan.plan_date.isoformat(),
            'plan_type': plan.plan_type,
            'plan_type_display': dict(Plan.PLAN_TYPE_CHOICES).get(plan.plan_type, 'Regular Study'),
            'status': plan.status,
            'name': plan.name,
            'total_study_hours': float(plan.total_study_hours) if plan.total_study_hours else 0,
            'completed_study_hours': float(plan.completed_study_hours) if plan.completed_study_hours else 0,
            'mood': plan.mood_at_creation if plan.plan_type == 'REGULAR' else None,
            'energy_level': plan.energy_level if plan.plan_type == 'REGULAR' else None,
            'non_study_reason': plan.non_study_reason if plan.plan_type == 'NON_STUDY' else None,
            'mock_test_subject': plan.mock_test_subject if plan.plan_type == 'MOCK_TEST' else None,
            'mock_test_duration': float(plan.mock_test_duration) if plan.plan_type == 'MOCK_TEST' and plan.mock_test_duration else None,
            'custom_title': plan.custom_title if plan.plan_type == 'CUSTOM' else None,
            'custom_description': plan.custom_description if plan.plan_type == 'CUSTOM' else None,
        }
        
        return JsonResponse({
            'status': 'success',
            'plan': plan_data
        })
        
    except Exception as e:
        print(f"Error getting plan details: {e}")
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

@login_required
def delete_plan_api(request):
    """
    API endpoint to delete a plan for a specific date.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    
    try:
        data = json.loads(request.body)
        date_str = data.get('date')
        
        if not date_str:
            return JsonResponse({'status': 'error', 'message': 'Date is required.'})
        
        try:
            selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'status': 'error', 'message': 'Invalid date format.'})
        
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})
        
        
        plan = Plan.objects.filter(user=profile, plan_date=selected_date).first()
        
        if not plan:
            return JsonResponse({'status': 'error', 'message': 'No plan found for this date.'})
        
        
        Task.objects.filter(plan=plan).delete()
        
        
        plan.delete()
        
        
        DailyHistory.objects.filter(user=profile, entry_date=selected_date).delete()
        
        return JsonResponse({
            'status': 'success',
            'message': f'Plan for {selected_date.strftime("%b %d, %Y")} has been deleted.'
        })
        
    except Exception as e:
        print(f"Delete plan error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def get_plan_edit_data_api(request):
    """
    API endpoint to get plan data for editing.
    Returns the plan details for pre-filling the edit form.
    """
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    
    try:
        date_str = request.GET.get('date')
        if not date_str:
            return JsonResponse({'status': 'error', 'message': 'Date is required.'})
        
        try:
            selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'status': 'error', 'message': 'Invalid date format.'})
        
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})
        
        
        today = get_effective_today()
        if selected_date <= today:
            return JsonResponse({'status': 'error', 'message': 'Only future plans can be edited.'})
        
        plan = Plan.objects.filter(user=profile, plan_date=selected_date).first()
        
        if not plan:
            return JsonResponse({'status': 'error', 'message': 'No plan found for this date.'})
        
        response_data = {
            'status': 'success',
            'plan': {
                'id': plan.id,
                'plan_date': plan.plan_date.isoformat(),
                'plan_type': plan.plan_type,
                'plan_type_display': dict(Plan.PLAN_TYPE_CHOICES).get(plan.plan_type, 'Regular Study'),
                'mood_at_creation': plan.mood_at_creation,
                'energy_level': plan.energy_level,
                'total_study_hours': float(plan.total_study_hours) if plan.total_study_hours else 0,
                'status': plan.status,
                'name': plan.name,
            }
        }
        
        if plan.plan_type == 'NON_STUDY':
            response_data['plan']['non_study_reason'] = plan.non_study_reason
        elif plan.plan_type == 'MOCK_TEST':
            response_data['plan']['mock_test_subject'] = plan.mock_test_subject
            response_data['plan']['mock_test_duration'] = float(plan.mock_test_duration) if plan.mock_test_duration else 0
        elif plan.plan_type == 'CUSTOM':
            response_data['plan']['custom_title'] = plan.custom_title
            response_data['plan']['custom_description'] = plan.custom_description
        
        return JsonResponse(response_data)
        
    except Exception as e:
        print(f"Get plan edit data error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})

@login_required
def get_user_subjects_api(request):
    """
    API endpoint to get subjects for the current user based on their exam type.
    Returns subjects with icons for display in the mock test subject selector.
    """
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Profile not found.'})
    
    
    exam_prefix = 'JEE'
    if profile.target_examination:
        exam_prefix = profile.target_examination.split('_')[0].upper()
    
   
    subjects = Subject.objects.filter(
        models.Q(exam_type='BOTH') | models.Q(exam_type=exam_prefix)
    ).order_by('display_order')
    
    
    subject_icons = {
        'Physics': 'fa-atom',
        'Chemistry': 'fa-flask',
        'Mathematics': 'fa-square-root-variable',
        'Biology': 'fa-dna',
        'English': 'fa-language',
        'Reasoning': 'fa-brain',
        'Aptitude': 'fa-calculator',
        'General': 'fa-book',
    }
    
    subject_colors = {
        'Physics': '#FF6B6B',
        'Chemistry': '#4CAF50',
        'Mathematics': '#6C63FF',
        'Biology': '#4FD1C5',
        'English': '#FFA94D',
        'Reasoning': '#9C88FF',
        'Aptitude': '#FFD700',
        'General': '#A8A8C8',
    }
    
    subjects_data = []
    for subject in subjects:
        subjects_data.append({
            'id': subject.id,
            'name': subject.name,
            'icon': subject_icons.get(subject.name, 'fa-book'),
            'color': subject_colors.get(subject.name, '#A8A8C8'),
            'exam_type': subject.exam_type,
        })
    
    return JsonResponse({
        'status': 'success',
        'subjects': subjects_data,
        'exam_type': exam_prefix,
    })

@login_required
def revisions_view(request):
    """
    View to display revisions in 3 tabs:
    - Today's Scheduled Revisions
    - Upcoming This Week
    - Completed
    """
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        messages.warning(request, 'Please complete your profile first.')
        return redirect('users:profile_edit')
    
    handle_daily_history(request)
    
    today = get_effective_today()
    week_start = get_week_start(today)
    week_end = week_start + timedelta(days=6)
    
    all_revisions = ChapterRevision.objects.filter(
        user=request.user
    ).select_related('chapter', 'chapter__subject', 'task').order_by('scheduled_date')
    
    today_revisions = all_revisions.filter(
        scheduled_date=today,
        status__in=[RevisionStatusChoices.PENDING, RevisionStatusChoices.DUE]
    ).order_by('scheduled_date', 'revision_number')
    
    upcoming_revisions = all_revisions.filter(
        scheduled_date__gt=today,
        scheduled_date__lte=week_end,
        status__in=[RevisionStatusChoices.PENDING, RevisionStatusChoices.DUE]
    ).order_by('scheduled_date', 'revision_number')
    
    completed_revisions = all_revisions.filter(
        status=RevisionStatusChoices.COMPLETED
    ).exclude(revision_number=5).order_by('-updated_at')[:50]
    mastered_revisions = all_revisions.filter(
    revision_number=5,
    status=RevisionStatusChoices.COMPLETED
    ).order_by('-updated_at')[:50]
    streak_data = get_streak_status(profile)
    streak = streak_data.get('current_streak', 0)
    today_plan = Plan.objects.filter(user=profile, plan_date=today).first()
    has_full_plan = today_plan and today_plan.is_full_plan
    
    try:
        display_name = profile.full_name if profile.full_name else request.user.email
    except UserProfile.DoesNotExist:
        display_name = request.user.email
    
    context = {
        'user': request.user,
        'profile': profile,
        'display_name': display_name,
        'title': 'Revisions',
        'today': today,
        'week_start': week_start,
        'week_end': week_end,
        'streak': streak,
        'today_revisions': today_revisions,
        'upcoming_revisions': upcoming_revisions,
        'completed_revisions': completed_revisions,
        'mastered_revisions': mastered_revisions,
        'mastered_count': mastered_revisions.count(),
        'today_count': today_revisions.count(),
        'upcoming_count': upcoming_revisions.count(),
        'completed_count': completed_revisions.count(),
        'has_full_plan': has_full_plan,
        'total_revisions': all_revisions.count(),
    }
    
    return render(request, 'users/revisions.html', context)


@login_required
def add_custom_task_api(request):
    """
    Lets the user add a custom task (Learn/Practice/Revise) to today's plan.

    mode='add'     -> task is appended on top of today's plan; its hours
                       are ADDED to plan.total_study_hours (same pattern
                       as add_extra_revision_api).
    mode='replace' -> an existing pending task (replace_task_id) is
                       removed from today's plan and the custom task
                       takes its place. plan.total_study_hours is left
                       UNCHANGED — the user's overall daily target stays
                       the same regardless of how the custom task's own
                       hours compare to the replaced task's hours.
                       replace_action controls what happens to the
                       removed task:
                         'backlog' -> turned into a Backlog item first
                         'delete'  -> discarded with no trace
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Profile not found.'}, status=404)

    try:
        data = json.loads(request.body)
        task_type = data.get('task_type')  
        subject = (data.get('subject') or '').strip()
        chapter = (data.get('chapter') or '').strip()
        description = (data.get('description') or '').strip()
        estimated_hours = data.get('estimated_hours')
        mode = data.get('mode') 
        replace_task_id = data.get('replace_task_id')
        replace_action = data.get('replace_action') 

        allowed_types = {'LEARN': 'Learn', 'PRACTICE': 'Practice', 'REVISE': 'Revise'}
        if task_type not in allowed_types:
            return JsonResponse({'status': 'error', 'message': 'Invalid task type.'})
        if not subject:
            return JsonResponse({'status': 'error', 'message': 'Subject is required.'})
        try:
            estimated_hours = round(float(estimated_hours), 1)
        except (TypeError, ValueError):
            return JsonResponse({'status': 'error', 'message': 'Valid estimated hours required.'})
        if estimated_hours <= 0:
            return JsonResponse({'status': 'error', 'message': 'Estimated hours must be greater than 0.'})
        if mode not in ('add', 'replace'):
            return JsonResponse({'status': 'error', 'message': 'Invalid mode.'})

        today = get_effective_today()
        today_plan = Plan.objects.filter(user=profile, plan_date=today).first()
        if not today_plan or not today_plan.is_full_plan:
            return JsonResponse({'status': 'error', 'message': 'No active plan for today.'})

        replaced_task = None
        if mode == 'replace':
            if not replace_task_id:
                return JsonResponse({'status': 'error', 'message': 'Select a task to replace.'})
            if replace_action not in ('backlog', 'delete'):
                return JsonResponse({'status': 'error', 'message': 'Choose backlog or delete for the replaced task.'})
            replaced_task = Task.objects.filter(
                id=replace_task_id, plan=today_plan, is_completed=False
            ).first()
            if not replaced_task:
                return JsonResponse({'status': 'error', 'message': 'Task to replace not found or already completed.'})

        title = f"{allowed_types[task_type]}: {chapter or subject}"
        if not description:
            description = f"Custom {allowed_types[task_type].lower()} task for {chapter or subject} ({subject})."

        new_task = Task.objects.create(
            plan=today_plan,
            user=profile,
            title=title,
            description=description,
            subject=subject,
            chapter=chapter,
            sub_topic_ids=[],
            estimated_hours=estimated_hours,
            status=TaskStatusChoices.PENDING,
            due_date=today,
            order=Task.objects.filter(plan=today_plan).count(),
            ai_generated=False,
            is_from_original_plan=False,
            ai_recommendation={
                'is_custom': True,
                'custom_type': task_type,
                'placement': mode,
            },
        )

        if mode == 'add':
            today_plan.total_study_hours = float(today_plan.total_study_hours or 0) + estimated_hours
            today_plan.remaining_study_hours = float(today_plan.remaining_study_hours or 0) + estimated_hours
        else:
            if replace_action == 'backlog':
                _create_backlog_from_task(
                    profile, today_plan, replaced_task, target_date=today + timedelta(days=1)
                )
           
            revision = replaced_task.chapter_revision.first()
            if revision:
                new_date = _find_next_available_revision_slot(
                    revision.user, today + timedelta(days=1)
                )
                revision.scheduled_date = new_date
                revision.status = RevisionStatusChoices.PENDING
                revision.task = None
                revision.save(update_fields=['scheduled_date', 'status', 'task', 'updated_at'])
                _cascade_adjust_subsequent_revisions(revision, today)
            replaced_task.delete()

        today_plan.status = PlanStatusChoices.ACTIVE
        today_plan.save(update_fields=['total_study_hours', 'remaining_study_hours', 'status', 'updated_at'])

        create_or_update_daily_history(profile, today_plan, today)

        return JsonResponse({
            'status': 'success',
            'message': 'Custom task added!',
            'task_id': new_task.id,
            'task_title': new_task.title,
        })

    except Exception as e:
        print(f"Add custom task error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def get_chapters_for_subject_api(request):
    """
    Live chapter search for the custom-task modal. Returns chapters for
    a given subject_id, optionally filtered by a search query `q` for
    type-ahead search. Capped at 20 results — this backs an autocomplete
    dropdown, not a full listing page.
    """
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    subject_id = request.GET.get('subject_id')
    query = (request.GET.get('q') or '').strip()

    if not subject_id:
        return JsonResponse({'status': 'error', 'message': 'subject_id is required.'})

    try:
        chapters_qs = Chapter.objects.filter(subject_id=subject_id)
        if query:
            chapters_qs = chapters_qs.filter(name__icontains=query)
        chapters_qs = chapters_qs.order_by('display_order', 'name')[:20]

        chapters = [{'id': c.id, 'name': c.name, 'difficulty': c.difficulty} for c in chapters_qs]

        return JsonResponse({'status': 'success', 'chapters': chapters})

    except Exception as e:
        print(f"Get chapters for subject error: {e}")
        return JsonResponse({'status': 'error', 'message': str(e)})