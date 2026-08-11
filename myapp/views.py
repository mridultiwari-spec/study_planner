import profile

from django.shortcuts import redirect, get_object_or_404
from django.views.generic import TemplateView
from django.views import View
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.http import JsonResponse
from django.urls import reverse
import json
from users.burnout import get_active_recovery_state
from users.models import TierNotificationLog, UserProfile, Plan, Task
from users.views import handle_daily_history, create_or_update_daily_history, get_effective_today
from users.streak_utils import get_streak_status, get_streak_history
from datetime import date, timedelta, datetime
from users.models import (
    UserProfile, Plan, Task, Backlog, 
    BacklogPriorityChoices, BacklogStatusChoices,
    TaskStatusChoices, PlanStatusChoices, ChapterRevision,
    RevisionStatusChoices, _find_next_available_revision_slot,
    _get_next_upcoming_revision, _cascade_adjust_subsequent_revisions,
    _apply_revision_rating, RevisionQuizQuestion,
)
from users.services.gemini_service import GeminiPlanGenerator
from django.db import close_old_connections
import threading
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

        from users.models import BurnoutSignalSnapshot, TierNotificationLog
        from users.burnout import get_active_recovery_state

        try:
            profile = user.profile
            
            context['profile'] = profile
            context['display_name'] = profile.first_name or user.email

            today = get_effective_today()
            burnout_snapshot = BurnoutSignalSnapshot.objects.filter(user=profile, date=today).first()
            pending_burnout_notification = TierNotificationLog.objects.filter(user=profile, resolved=False).order_by('-shown_at').first()
            recovery_state = get_active_recovery_state(profile)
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

           
            all_done_today = False
            if has_full_plan and total_tasks > 0 and completed_tasks == total_tasks:
                revision_tasks = tasks.filter(chapter_revision__isnull=False)
                all_revisions_completed = revision_tasks.filter(is_completed=True).count() == revision_tasks.count()
                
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
                'all_done_today': all_done_today,
                'burnout_tier': burnout_snapshot.tier if burnout_snapshot else 0,
                'show_burnout_card': pending_burnout_notification is not None,
                'burnout_card_tier': pending_burnout_notification.tier if pending_burnout_notification else None,
                'recovery_active': recovery_state is not None,
                'recovery_day': recovery_state.day_number if recovery_state else None,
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
class RevisionCompleteView(TemplateView):
    """
    Shown right after a revision task is marked complete. Displays
    session length and lets the user rate recall difficulty
    (Hard/Medium/Easy), which drives the NEXT revision's interval via
    _apply_revision_rating().
    """
    template_name = 'myapp/revision_complete.html'

    def dispatch(self, request, *args, **kwargs):
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return redirect('users:profile_edit')

        task_id = kwargs.get('task_id')
        self.task = get_object_or_404(Task, id=task_id, user=profile)
        self.revision = self.task.chapter_revision.first()

        if not self.revision:
            return redirect('myapp:dashboard')

        _start_revision_quiz_generation(self.revision)

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = self.request.user.profile

        studied_hours = (
            float(self.task.actual_hours) if self.task.actual_hours
            else float(self.revision.estimated_hours)
        )

        next_task = get_next_task(profile, self.task)

        context.update({
            'display_name': profile.first_name or self.request.user.email,
            'task': self.task,
            'revision': self.revision,
            'chapter_name': self.revision.chapter.name,
            'subject_name': self.revision.chapter.subject.name,
            'revision_display_name': self.revision.display_name,
            'studied_hours': studied_hours,
            'already_rated': bool(self.revision.difficulty_rating),
            'is_final_revision': self.revision.revision_number == 5,
            'submit_rating_url': reverse('myapp:submit_revision_rating'),
            'next_task_url': reverse('myapp:task', args=[next_task.id]) if next_task else None,
            'dashboard_url': reverse('myapp:dashboard'),
            'quiz_status_url': reverse('myapp:revision_quiz_status', args=[self.task.id]),
            'start_quiz_url': reverse('myapp:start_revision_quiz'),
            'submit_quiz_url': reverse('myapp:submit_revision_quiz'),
            'initial_quiz_status': self.revision.quiz_generation_status,
            'quiz_already_submitted': self.revision.quiz_submitted_at is not None,
            'quiz_score': self.revision.quiz_score,
        })
        return context
def _execute_revision_quiz_generation(revision_id):
    """
    Background thread target - generates 5 MCQ questions for a
    ChapterRevision via Gemini. Mirrors users/views.py's
    _execute_plan_generation threading pattern exactly (close_old_connections
    at start/finally, status flips on success/failure).
    """
    close_old_connections()
    try:
        revision = ChapterRevision.objects.select_related(
            'chapter', 'chapter__subject', 'user__profile'
        ).get(id=revision_id)
        profile = revision.user.profile

        exam_type = 'JEE'
        if profile.target_examination:
            exam_type = profile.target_examination.split('_')[0].upper()

        from users.models import ChapterSubTopic
        subtopic_names = list(
            ChapterSubTopic.objects.filter(chapter=revision.chapter)
            .order_by('order').values_list('name', flat=True)[:6]
        )
        if not subtopic_names:
            subtopic_names = [revision.chapter.name]

        gemini = GeminiPlanGenerator()
        questions = gemini.generate_revision_quiz(
            chapter_name=revision.chapter.name,
            subject_name=revision.chapter.subject.name,
            exam_type=exam_type,
            subtopic_names=subtopic_names,
        )

        RevisionQuizQuestion.objects.filter(revision=revision).delete()
        objs = [
            RevisionQuizQuestion(
                revision=revision,
                order=idx + 1,
                question_text=q['question'],
                option_a=q['option_a'], option_b=q['option_b'],
                option_c=q['option_c'], option_d=q['option_d'],
                correct_option=q['correct_option'],
                explanation=q.get('explanation', ''),
            )
            for idx, q in enumerate(questions[:5])
        ]
        RevisionQuizQuestion.objects.bulk_create(objs)

        ChapterRevision.objects.filter(id=revision_id).update(quiz_generation_status='READY')

    except Exception as e:
        print(f"Revision quiz generation error: {e}")
        import traceback
        traceback.print_exc()
        ChapterRevision.objects.filter(id=revision_id).update(
            quiz_generation_status='FAILED',
            quiz_generation_error=str(e)[:500],
        )
    finally:
        close_old_connections()


def _start_revision_quiz_generation(revision):
    """
    Idempotent trigger, shared by start_revision_quiz_api (fired from
    task.html when the timer starts) and RevisionCompleteView's dispatch
    (fallback safety net in case the early trigger never fired - e.g.
    the user navigated here directly). Safe to call repeatedly.
    """
    if revision.quiz_generation_status in ('GENERATING', 'READY'):
        return revision.quiz_generation_status

    if RevisionQuizQuestion.objects.filter(revision=revision).exists():
        revision.quiz_generation_status = 'READY'
        revision.save(update_fields=['quiz_generation_status'])
        return 'READY'

    revision.quiz_generation_status = 'GENERATING'
    revision.quiz_generation_error = None
    revision.save(update_fields=['quiz_generation_status', 'quiz_generation_error'])

    thread = threading.Thread(
        target=_execute_revision_quiz_generation,
        args=(revision.id,),
        daemon=True,
    )
    thread.start()
    return 'GENERATING'


@login_required
def start_revision_quiz_api(request):
    """
    Called from task.html the moment a revision task's timer is
    confirmed to start - kicks off background quiz generation so it's
    ready by the time the student finishes studying.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    try:
        profile = request.user.profile
        data = json.loads(request.body)
        task_id = data.get('task_id')
        task = get_object_or_404(Task, id=task_id, user=profile)
        revision = task.chapter_revision.first()
        if not revision:
            return JsonResponse({'status': 'error', 'message': 'Not a revision task.'})

        quiz_status = _start_revision_quiz_generation(revision)
        return JsonResponse({'status': 'success', 'quiz_status': quiz_status})
    except Exception as e:
        print(f"Start revision quiz error: {e}")
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def revision_quiz_status_api(request, task_id):
    """
    Polled from revision_complete.html until quiz_status == 'READY'.
    Correct answers are deliberately never sent here - only after
    scoring, in submit_revision_quiz_api's response.
    """
    try:
        profile = request.user.profile
        task = get_object_or_404(Task, id=task_id, user=profile)
        revision = task.chapter_revision.first()
        if not revision:
            return JsonResponse({'status': 'error', 'message': 'Not a revision task.'})

        questions = []
        if revision.quiz_generation_status == 'READY':
            questions = [
                {
                    'id': q.id, 'order': q.order, 'question': q.question_text,
                    'option_a': q.option_a, 'option_b': q.option_b,
                    'option_c': q.option_c, 'option_d': q.option_d,
                }
                for q in revision.quiz_questions.order_by('order')
            ]

        return JsonResponse({
            'status': 'success',
            'quiz_status': revision.quiz_generation_status,
            'quiz_error': revision.quiz_generation_error,
            'questions': questions,
            'already_submitted': revision.quiz_submitted_at is not None,
            'quiz_score': revision.quiz_score,
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def submit_revision_quiz_api(request):
    """
    Scores the 5 answers server-side against the stored correct_option
    (never trusts a client-side score) and returns per-question results
    with explanations for the review UI.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    try:
        profile = request.user.profile
        data = json.loads(request.body)
        task_id = data.get('task_id')
        answers = data.get('answers', {})  # { question_id(str): 'A'|'B'|'C'|'D' }

        task = get_object_or_404(Task, id=task_id, user=profile)
        revision = task.chapter_revision.first()
        if not revision or revision.quiz_generation_status != 'READY':
            return JsonResponse({'status': 'error', 'message': 'Quiz not ready yet.'})
        if revision.quiz_submitted_at is not None:
            return JsonResponse({'status': 'error', 'message': 'Quiz already submitted.'})

        questions = list(revision.quiz_questions.order_by('order'))
        if not questions:
            return JsonResponse({'status': 'error', 'message': 'No questions found.'})

        results = []
        correct_count = 0
        for q in questions:
            selected = answers.get(str(q.id))
            is_correct = selected == q.correct_option
            q.selected_option = selected
            q.is_correct = is_correct
            q.save(update_fields=['selected_option', 'is_correct'])
            if is_correct:
                correct_count += 1
            results.append({
                'question_id': q.id,
                'question': q.question_text,
                'options': {'A': q.option_a, 'B': q.option_b, 'C': q.option_c, 'D': q.option_d},
                'selected': selected,
                'correct_option': q.correct_option,
                'is_correct': is_correct,
                'explanation': q.explanation,
            })

        revision.quiz_score = correct_count
        revision.quiz_submitted_at = timezone.now()
        revision.save(update_fields=['quiz_score', 'quiz_submitted_at'])

        return JsonResponse({
            'status': 'success',
            'score': correct_count,
            'total': len(questions),
            'results': results,
        })
    except Exception as e:
        print(f"Submit revision quiz error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})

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
            _cascade_adjust_subsequent_revisions(revision, get_effective_today())
           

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
    
    
    plan = Plan.objects.filter(user=profile, plan_date=today).first()
    if plan:
        create_or_update_daily_history(profile, plan, today)
    
    return JsonResponse({
        'status': 'success',
        'message': 'Practice session logged! Keep up the great work! 🎯'
    })

@login_required
def submit_revision_rating_api(request):
    """
    Rates a just-completed revision and adjusts the NEXT revision's
    scheduled_date:
      HARD -> resets to 1 day out. MEDIUM -> no change.
      EASY -> the gap to the next revision doubles.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Profile not found.'}, status=404)

    try:
        data = json.loads(request.body)
        task_id = data.get('task_id')
        rating = data.get('rating')

        if rating not in ('HARD', 'MEDIUM', 'EASY'):
            return JsonResponse({'status': 'error', 'message': 'Invalid rating.'})

        task = get_object_or_404(Task, id=task_id, user=profile)
        revision = task.chapter_revision.first()

        if not revision:
            return JsonResponse({'status': 'error', 'message': 'This task is not linked to a revision.'})
        if revision.status != RevisionStatusChoices.COMPLETED:
            return JsonResponse({'status': 'error', 'message': 'This revision has not been completed yet.'})
        if revision.difficulty_rating:
            return JsonResponse({'status': 'error', 'message': 'This revision has already been rated.'})

        effective_today = get_effective_today()
        next_revision = _apply_revision_rating(revision, rating, effective_today)

        return JsonResponse({
            'status': 'success',
            'message': 'Rating saved!',
            'next_revision_date': next_revision.scheduled_date.isoformat() if next_revision else None,
            'is_final_revision': revision.revision_number == 5,
        })

    except Exception as e:
        print(f"Submit revision rating error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})