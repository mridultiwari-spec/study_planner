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
from datetime import date, timedelta, datetime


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

            tasks = []
            total_tasks = 0
            completed_tasks = 0
            today_remaining = 0
            study_hours = 0
            total_hours_goal = float(profile.study_hours or 4.0)
            hours_percentage = 0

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

                if today_plan.ai_response:
                    study_tips = today_plan.ai_response.get('breakdown', {}).get('study_tips', [])
                    mood_note = today_plan.ai_response.get('mood_note', '')
                    subject_breakdown = today_plan.ai_response.get('breakdown', {}).get('subject_breakdown', {})
                    break_schedule = today_plan.ai_response.get('breakdown', {}).get('break_schedule', '')

           
            streak = 0
            current_date = today
            while True:
                plan = Plan.objects.filter(
                    user=profile,
                    plan_date=current_date
                ).first()

                if plan and plan.is_full_plan:
                    plan_tasks = Task.objects.filter(plan=plan)
                    total = plan_tasks.count()
                    completed = plan_tasks.filter(is_completed=True).count()
                    completion = round((completed / total * 100), 1) if total > 0 else 0

                    if completion > 0:
                        streak += 1
                        current_date = current_date - timedelta(days=1)
                    else:
                        break
                else:
                    break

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
                'Energetic': '😊',
                'FOCUSED': '🎯',
                'NEUTRAL': '😐',
                'TIRED': '😴',
                'STRESSED': '😰',
            }

            mood_subtext_map = {
                'Energetic': 'Great day to study!',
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
                {'value': 'Energetic', 'label': 'Energetic', 'emoji': '😊'},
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
                'weekly_hours': weekly_hours,
                'days_studied': days_studied,
                'days_remaining': days_remaining,
                'user': user,
                'now': today,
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