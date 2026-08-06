from django.shortcuts import redirect, get_object_or_404
from django.views.generic import TemplateView
from django.views import View
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.http import JsonResponse
from django.urls import reverse
import json
from users.models import UserProfile, Plan, Task
from users.views import handle_daily_history, create_or_update_daily_history, get_effective_today
from users.streak_utils import get_streak_status, get_streak_history
from datetime import date, timedelta, datetime
from users.models import (
    UserProfile, Plan, Task, Backlog, 
    BacklogPriorityChoices, BacklogStatusChoices,
    TaskStatusChoices, PlanStatusChoices, ChapterRevision,
    RevisionStatusChoices, _find_next_available_revision_slot,
    _get_next_upcoming_revision,
)
from users.views import (
    create_or_update_daily_history,
    get_effective_today,
    _get_hours_left_before_cutover
)
from django.utils import timezone
from users.streak_utils import update_user_streak, get_streak_status, get_streak_history

class LandingView(TemplateView):
    template_name = 'core/landing.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            try:
                profile = request.user.profile
                return redirect('myapp:dashboard')
            except UserProfile.DoesNotExist:
                return redirect('users:profile_edit')
        return super().dispatch(request, *args, **kwargs)

@method_decorator(login_required, name='dispatch')
class DashboardView(TemplateView):
    template_name = 'myapp/dashboard.html'

    def dispatch(self, request, *args, **kwargs):
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return redirect('users:profile_edit')
        handle_daily_history(request)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        try:
            profile = user.profile
            context['profile'] = profile
            context['display_name'] = profile.first_name or user.email

            today = get_effective_today()
            today_plan = Plan.objects.filter(user=profile, plan_date=today).first()

            has_mood = today_plan and today_plan.has_mood
            has_full_plan = today_plan and today_plan.is_full_plan

            generation_status = today_plan.generation_status if today_plan else 'IDLE'
            is_generating = generation_status == 'GENERATING'
            generation_error = today_plan.generation_error if today_plan else None

            tasks = []
            display_tasks = []
            total_tasks = 0
            completed_tasks = 0
            today_remaining = 0
            study_hours = 0
            total_hours_goal = float(profile.study_hours or 4.0)
            hours_percentage = 0
            revision_tasks_count = 0

            study_tips = []
            mood_note = ''
            subject_breakdown = {}
            break_schedule = ''

            if today_plan and today_plan.is_full_plan:
                tasks = Task.objects.filter(plan=today_plan).order_by('order')
                total_tasks = tasks.count()
                completed_tasks = tasks.filter(is_completed=True).count()
                today_remaining = total_tasks - completed_tasks
                study_hours = float(today_plan.total_study_hours or 0)
                hours_percentage = round((study_hours / total_hours_goal * 100), 1) if total_hours_goal > 0 else 0

                # --------------------------------------------------------
                # TASK ORDERING: revisions (spaced-repetition recall
                # checks, linked via the ChapterRevision.task reverse FK)
                # now render inline with the regular tasks, in the SAME
                # "Today's Tasks" list, but always AFTER every regular
                # task - regardless of their stored `order` value (which
                # historically put revisions first, since
                # _execute_plan_generation() builds
                # revision_task_dicts + ai_tasks in that sequence).
                #
                # This is purely a display-order decision made here in
                # Python: fetch both groups, tag each Task instance with
                # a plain `is_revision_task` attribute (so the template
                # doesn't need to guess from title text or re-query per
                # row), then concatenate regular + revision.
                # --------------------------------------------------------
                regular_qs = list(tasks.exclude(chapter_revision__isnull=False).order_by('order'))
                revision_qs = list(tasks.filter(chapter_revision__isnull=False).order_by('order'))

                for t in regular_qs:
                    t.is_revision_task = False
                for t in revision_qs:
                    t.is_revision_task = True

                display_tasks = regular_qs + revision_qs
                revision_tasks_count = len(revision_qs)

                if today_plan.ai_response:
                    study_tips = today_plan.ai_response.get('breakdown', {}).get('study_tips', [])
                    mood_note = today_plan.ai_response.get('mood_note', '')
                    subject_breakdown = today_plan.ai_response.get('breakdown', {}).get('subject_breakdown', {})
                    break_schedule = today_plan.ai_response.get('breakdown', {}).get('break_schedule', '')

            # ============================================================
            # FIXED: all_done_today should check if ALL tasks are completed
            # AND there are no pending revisions already in the plan
            # ============================================================
            all_done_today = False
            if has_full_plan and total_tasks > 0 and completed_tasks == total_tasks:
                # Check if there are any revision tasks in the plan
                revision_tasks = tasks.filter(chapter_revision__isnull=False)
                all_revisions_completed = revision_tasks.filter(is_completed=True).count() == revision_tasks.count()
                
                # Only set all_done_today if all tasks are completed
                # AND either there are no revision tasks, or all revision tasks are completed
                if revision_tasks.count() == 0 or all_revisions_completed:
                    all_done_today = True

            streak_data = get_streak_status(profile)
            streak = streak_data.get('current_streak', 0)
            longest_streak = streak_data.get('longest_streak', 0)
            streak_history = get_streak_history(profile, days=30)

            from users.views import get_weekly_summary
            weekly_summary = get_weekly_summary(profile, today)
            weekly_hours = weekly_summary['weekly_hours']
            days_studied = weekly_summary['days_studied']

            days_remaining = 0
            if profile and profile.expected_exam_date:
                days_remaining = (profile.expected_exam_date - today).days
                if days_remaining < 0:
                    days_remaining = 0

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

            mood_choices = [
                {'value': 'ENERGETIC', 'label': 'Energetic', 'emoji': '😊'},
                {'value': 'FOCUSED', 'label': 'Focused', 'emoji': '🎯'},
                {'value': 'NEUTRAL', 'label': 'Neutral', 'emoji': '😐'},
                {'value': 'TIRED', 'label': 'Tired', 'emoji': '😴'},
                {'value': 'STRESSED', 'label': 'Stressed', 'emoji': '😰'},
            ]

            paused_task_ids = self.request.session.get('paused_tasks', [])

            encouragement_messages = [
                '"Success is the sum of small efforts, repeated day in and day out." 🌟',
                '"Great things are done by a series of small things brought together." 💫',
                '"Consistency is what transforms average into excellence." 🔥',
                '"The secret of getting ahead is getting started. The secret of staying ahead is staying consistent." 🚀',
                '"Small daily improvements over time lead to stunning results." 📈',
                '"Success is not final, failure is not fatal: it is the courage to continue that counts." 💪',
                '"The only way to achieve the impossible is to believe it is possible." ✨',
                '"Your consistency today is building the success of tomorrow." 🌅',
                '"Every master was once a beginner. Every expert was once a novice." 🎯',
                '"Keep going. Everything you need will come to you at the perfect time." 🌈'
            ]

            context.update({
                'today': today,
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
                'display_tasks': display_tasks,
                'revision_tasks_count': revision_tasks_count,
                'total_tasks': total_tasks,
                'completed_tasks': completed_tasks,
                'today_remaining': today_remaining,
                'paused_tasks': paused_task_ids,
                'encouragement_messages': encouragement_messages,
                'study_tips': study_tips,
                'mood_note': mood_note,
                'subject_breakdown': subject_breakdown,
                'break_schedule': break_schedule,
                'streak': streak,
                'longest_streak': longest_streak,
                'streak_data': streak_data,
                'streak_history': streak_history,
                'weekly_hours': weekly_hours,
                'days_studied': days_studied,
                'days_remaining': days_remaining,
                'user': user,
                'now': today,
                'generation_status': generation_status,
                'is_generating': is_generating,
                'generation_error': generation_error,
                'all_done_today': all_done_today,  # ← FIXED: Now correctly calculated
            })

        except UserProfile.DoesNotExist:
            context['profile'] = None
            context['display_name'] = user.email
            context['study_tips'] = []
            context['mood_note'] = ''
            context['subject_breakdown'] = {}
            context['break_schedule'] = ''
            context['streak'] = 0
            context['weekly_hours'] = 0
            context['days_studied'] = 0
            context['days_remaining'] = 0
            context['display_tasks'] = []
            context['revision_tasks_count'] = 0
            context['all_done_today'] = False

        context['user'] = user
        context['now'] = get_effective_today()
        return context


def get_next_task(user_profile, current_task):
    today = get_effective_today()
    today_plan = Plan.objects.filter(user=user_profile, plan_date=today).first()

    if not today_plan or not today_plan.is_full_plan:
        return None

    tasks = Task.objects.filter(plan=today_plan, is_completed=False).order_by('order')

    found_current = False
    for task in tasks:
        if found_current:
            return task
        if task.id == current_task.id:
            found_current = True

    return None


@method_decorator(login_required, name='dispatch')
class TaskView(TemplateView):
    template_name = 'myapp/task.html'

    def dispatch(self, request, *args, **kwargs):
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return redirect('users:profile_edit')

        task_id = kwargs.get('task_id')
        self.task = get_object_or_404(Task, id=task_id, user=profile)

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        try:
            profile = user.profile
            context['profile'] = profile
            context['display_name'] = profile.first_name or user.email

            total_seconds = int(float(self.task.estimated_hours) * 3600)

            subtopics = []
            if self.task.sub_topic_ids:
                from users.models import ChapterSubTopic
                subtopics = list(ChapterSubTopic.objects.filter(
                    id__in=self.task.sub_topic_ids
                ).values_list('name', flat=True))

            # Whether this task is a spaced-repetition revision - used by
            # task.html to show a "Revision X/5" indicator instead of the
            # normal Learn/Practice/Review framing, if the template opts
            # in to it. Falls back gracefully (False) for ordinary tasks.
            revision = self.task.chapter_revision.first()
            is_revision_task = revision is not None
            revision_number = revision.revision_number if revision else None

            next_task = get_next_task(profile, self.task)
            has_next_task = next_task is not None
            next_task_url = reverse('myapp:task', args=[next_task.id]) if next_task else None

            set_paused_url = reverse('myapp:set_paused_task')
            remove_paused_url = reverse('myapp:remove_paused_task')
            toggle_task_url = '/plans/toggle-task/'

            context.update({
                'task': self.task,
                'total_seconds': total_seconds,
                'task_title': self.task.title,
                'task_description': self.task.description,
                'task_subject': self.task.subject,
                'task_chapter': self.task.chapter,
                'task_hours': float(self.task.estimated_hours),
                'is_completed': self.task.is_completed,
                'task_subtopics': subtopics,
                'is_revision_task': is_revision_task,
                'revision_number': revision_number,
                'has_next_task': has_next_task,
                'next_task_url': next_task_url,
                'set_paused_url': set_paused_url,
                'remove_paused_url': remove_paused_url,
                'toggle_task_url': toggle_task_url,
            })

        except UserProfile.DoesNotExist:
            context['profile'] = None
            context['display_name'] = user.email

        context['user'] = user
        return context


@method_decorator(login_required, name='dispatch')
class SetPausedTaskView(View):
    def post(self, request, *args, **kwargs):
        try:
            data = json.loads(request.body)
            task_id = data.get('task_id')
            paused = data.get('paused', True)

            if not task_id:
                return JsonResponse({'status': 'error', 'message': 'Task ID required'})

            paused_tasks = request.session.get('paused_tasks', [])

            if paused:
                if str(task_id) not in paused_tasks:
                    paused_tasks.append(str(task_id))
            else:
                if str(task_id) in paused_tasks:
                    paused_tasks.remove(str(task_id))

            request.session['paused_tasks'] = paused_tasks
            request.session.modified = True

            return JsonResponse({'status': 'success'})

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})


@method_decorator(login_required, name='dispatch')
class RemovePausedTaskView(View):
    def post(self, request, *args, **kwargs):
        try:
            data = json.loads(request.body)
            task_id = data.get('task_id')

            if not task_id:
                return JsonResponse({'status': 'error', 'message': 'Task ID required'})

            paused_tasks = request.session.get('paused_tasks', [])
            if str(task_id) in paused_tasks:
                paused_tasks.remove(str(task_id))

            request.session['paused_tasks'] = paused_tasks
            request.session.modified = True

            return JsonResponse({'status': 'success'})

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})

@login_required
def get_task_subtopics_api(request, task_id):
    """
    Get subtopics for a task.
    """
    try:
        profile = request.user.profile
        task = get_object_or_404(Task, id=task_id, user=profile)
        
        subtopics = []
        if task.sub_topic_ids:
            from users.models import ChapterSubTopic, UserSubTopicProgress
            subtopics_queryset = ChapterSubTopic.objects.filter(id__in=task.sub_topic_ids)
            
            # Get user's progress for these subtopics
            progress_map = {
                p.sub_topic_id: p.status 
                for p in UserSubTopicProgress.objects.filter(
                    user=request.user,
                    sub_topic__in=subtopics_queryset
                )
            }
            
            for subtopic in subtopics_queryset:
                subtopics.append({
                    'id': subtopic.id,
                    'name': subtopic.name,
                    'status': progress_map.get(subtopic.id, 'NOT_STARTED')
                })
        
        return JsonResponse({
            'status': 'success',
            'subtopics': subtopics
        })
        
    except Exception as e:
        print(f"Error fetching subtopics: {e}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)


@login_required
def create_backlog_from_subtopics_api(request):
    """
    Handles the "Partially Completed" flow from the task timer.

    Creates a Backlog item for each sub-topic the user marked as
    incomplete, marks any *other* sub-topics on this task as completed
    progress, and finalizes the task itself (is_completed, plan hours,
    daily history, streak) using the actual time the user spent - so the
    dashboard can move on to the next task immediately.

    Called from two places in task.html:
      1. "Mark as Backlog & Continue" (right after picking sub-topics)
      2. "Skip & Start Next Task" (from the overtime controls)
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        data = json.loads(request.body)
        task_id = data.get('task_id')
        subtopics = data.get('subtopics', [])
        actual_hours = data.get('actual_hours')

        profile = request.user.profile
        task = get_object_or_404(Task, id=task_id, user=profile)

        if not subtopics:
            return JsonResponse({
                'status': 'error',
                'message': 'No subtopics selected for backlog.'
            })

        if task.is_completed:
            return JsonResponse({
                'status': 'error',
                'message': 'This task is already marked as completed.'
            })

        from users.models import UserSubTopicProgress

        backlog_subtopic_ids = set()

        
        for subtopic in subtopics:
            subtopic_id = subtopic.get('id')
            subtopic_name = subtopic.get('name', 'Unknown Topic')
            if subtopic_id is not None:
                backlog_subtopic_ids.add(subtopic_id)

            Backlog.objects.create(
                user=profile,
                task=task,
                plan=task.plan,
                title=f"Partially completed: {subtopic_name}",
                description=f"Task '{task.title}' - Incomplete subtopic: {subtopic_name}",
                subject=task.subject,
                chapter=task.chapter,
                priority=BacklogPriorityChoices.MEDIUM,
                status=BacklogStatusChoices.PENDING,
                estimated_hours=task.estimated_hours / len(subtopics) if len(subtopics) > 0 else task.estimated_hours,
                target_date=get_effective_today() + timedelta(days=3),
                reason=f"Partially completed from task '{task.title}'",
            )
        for subtopic_id in (task.sub_topic_ids or []):
            if subtopic_id in backlog_subtopic_ids:
                continue
            progress, created = UserSubTopicProgress.objects.get_or_create(
                user=request.user,
                sub_topic_id=subtopic_id,
                defaults={'status': 'COMPLETED', 'completed_at': timezone.now()}
            )
            if not created:
                progress.status = 'COMPLETED'
                progress.completed_at = timezone.now()
                progress.save()

        task.is_completed = True
        task.status = TaskStatusChoices.COMPLETED
        task.completed_date = timezone.now()
        if actual_hours:
            try:
                task.actual_hours = round(float(actual_hours), 1)
            except (TypeError, ValueError):
                pass
        task.save()

       
        revision = task.chapter_revision.first()
        if revision:
            from users.models import _find_next_available_revision_slot, RevisionStatusChoices
            total_subtopics = len(task.sub_topic_ids or []) or 1
            remaining_fraction = len(backlog_subtopic_ids) / total_subtopics
            new_hours = round(max(0.2, float(revision.estimated_hours) * remaining_fraction), 1)
            new_date = _find_next_available_revision_slot(
                revision.user, get_effective_today() + timedelta(days=1)
            )
            revision.estimated_hours = new_hours
            revision.scheduled_date = new_date
            revision.status = RevisionStatusChoices.PENDING
            revision.task = None
            revision.save(update_fields=['estimated_hours', 'scheduled_date', 'status', 'task', 'updated_at'])
            # NOT calling revision.mark_completed() - partial credit doesn't
            # count toward revision_count/mastery.

        plan = task.plan
        hours_to_count = float(task.actual_hours) if task.actual_hours else float(task.estimated_hours)
        plan.completed_study_hours = float(plan.completed_study_hours or 0) + hours_to_count
        plan.remaining_study_hours = float(plan.total_study_hours or 0) - float(plan.completed_study_hours or 0)

        total_tasks = Task.objects.filter(plan=plan).count()
        completed_tasks_count = Task.objects.filter(plan=plan, is_completed=True).count()
        if total_tasks > 0 and completed_tasks_count == total_tasks:
            plan.status = PlanStatusChoices.COMPLETED
        plan.save()

        create_or_update_daily_history(profile, plan, plan.plan_date)
        update_user_streak(profile)

        return JsonResponse({
            'status': 'success',
            'message': f'Created {len(subtopics)} backlog item(s).',
            'backlog_count': len(subtopics),
            'task_completed': True
        })

    except Exception as e:
        print(f"Error creating backlog: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)


# ======================================================================
# POST-COMPLETION FLOW: "extra revision offer" vs "practice mode"
# ======================================================================
#
# Single gatekeeper endpoint, called from dashboard.js once the page
# detects `CFG.allDoneToday`. It decides which of the two post-
# completion modals (if any) to show:
#
#   - show_extra_revision: there's a future revision that could be
#     pulled forward today, it fits in the remaining hours, AND no
#     extra revision has already been added today (the one-per-day cap
#     below).
#   - show_practice_mode: everything else - either nothing upcoming,
#     it doesn't fit, or the cap has already been used today.
#
# The actual task creation still goes through users.views.add_extra_
# revision_api, which re-validates independently (never trusts this
# check's result blindly).
# ======================================================================

@login_required
def check_practice_mode_api(request):
    """
    Single source of truth for what to show once today's plan is fully
    complete. See module docstring above for the decision logic.
    """
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Profile not found.'}, status=404)

    today = get_effective_today()
    today_plan = Plan.objects.filter(user=profile, plan_date=today).first()

    if not today_plan or not today_plan.is_full_plan:
        return JsonResponse({'status': 'success', 'all_done': False})

    all_tasks = Task.objects.filter(plan=today_plan)
    total_tasks = all_tasks.count()
    completed_tasks = all_tasks.filter(is_completed=True).count()

    if total_tasks == 0 or completed_tasks < total_tasks:
        return JsonResponse({'status': 'success', 'all_done': False})

    # ------------------------------------------------------------
    # ONE-EXTRA-REVISION-PER-DAY CAP: add_extra_revision_api always
    # tags the task it creates with ai_recommendation.is_extra_
    # pulled_forward = True. Checking for that tag - rather than a
    # separate model field - means no migration is needed and this
    # stays trivially correct even across plan regeneration, since a
    # regenerate wipes non-revision tasks but this flag only ever
    # lives on a revision-linked task that regeneration doesn't touch.
    # ------------------------------------------------------------
    already_added_extra = all_tasks.filter(
        ai_recommendation__is_extra_pulled_forward=True
    ).exists()

    next_revision = None
    hours_left = _get_hours_left_before_cutover()
    fits = False

    if not already_added_extra:
        next_revision = _get_next_upcoming_revision(profile.user, today)
        if next_revision:
            fits = hours_left >= float(next_revision.estimated_hours)

    show_extra_revision = bool(next_revision) and fits
    show_practice_mode = not show_extra_revision

    return JsonResponse({
        'status': 'success',
        'all_done': True,
        'already_added_extra': already_added_extra,
        'hours_left': hours_left,
        'show_extra_revision': show_extra_revision,
        'show_practice_mode': show_practice_mode,
        'next_revision': {
            'id': next_revision.id,
            'chapter_name': next_revision.chapter.name,
            'subject_name': next_revision.chapter.subject.name,
            'revision_number': next_revision.revision_number,
            'estimated_hours': float(next_revision.estimated_hours),
        } if next_revision else None,
    })


@login_required
def practice_mode_api(request):
    """
    Logs practice mode session - just records that user practiced.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Profile not found.'}, status=404)

    today = get_effective_today()
    
    # Create a practice session in daily history
    plan = Plan.objects.filter(user=profile, plan_date=today).first()
    if plan:
        create_or_update_daily_history(profile, plan, today)
    
    return JsonResponse({
        'status': 'success',
        'message': 'Practice session logged! Keep up the great work! 🎯'
    })