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
from django.utils.translation import gettext_lazy as _
from django.db import models
from django.utils import timezone
import calendar
from datetime import datetime, date, timedelta
from .forms import CustomUserCreationForm, UserProfileForm
from .models import (
    UserProfile, Subject, Chapter, UserChapterProgress, ChapterSubTopic,
    UserSubTopicProgress, DailyHistory, Plan, Task, Backlog, 
    MoodChoices, PlanStatusChoices, TaskStatusChoices
)
from .services.gemini_service import GeminiPlanGenerator

def create_or_update_daily_history(profile, plan, date_obj):
    """
    Create or update daily history for a specific date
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


def handle_daily_history(request):
    """
    Check if daily history needs to be created for the user.
    Creates history for previous days if the day has changed.
    """
    try:
        profile = request.user.profile
    except (UserProfile.DoesNotExist, AttributeError):
        return
    
    today = date.today()
    current_time = datetime.now().time()
    
    cutover_time = datetime.strptime('04:00', '%H:%M').time()
    
    if current_time < cutover_time:
        check_date = today - timedelta(days=1)
    else:
        check_date = today
    
    history, created = DailyHistory.objects.get_or_create(
        user=profile,
        entry_date=check_date,
        defaults={
            'data': {},
            'mood': None,
            'total_tasks': 0,
            'completed_tasks': 0,
            'completion_percentage': 0,
            'total_hours': 0,
        }
    )
    
    if created or not history.data or not history.data.get('tasks'):
        plan = Plan.objects.filter(user=profile, plan_date=check_date).first()
        if plan and plan.is_full_plan:
            create_or_update_daily_history(profile, plan, check_date)
    
    if check_date != today:
        today_history, today_created = DailyHistory.objects.get_or_create(
            user=profile,
            entry_date=today,
            defaults={
                'data': {},
                'mood': None,
                'total_tasks': 0,
                'completed_tasks': 0,
                'completion_percentage': 0,
                'total_hours': 0,
            }
        )
        
        if today_created or not today_history.data or not today_history.data.get('tasks'):
            today_plan = Plan.objects.filter(user=profile, plan_date=today).first()
            if today_plan and today_plan.is_full_plan:
                create_or_update_daily_history(profile, today_plan, today)


class RegisterView(View):
    """
    User Registration View
    """
    template_name = 'users/register.html'
    
    def get(self, request):
        """
        Display registration form
        """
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
        """
        Process registration form
        """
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
        """
        Process login form
        """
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
    """
    Custom logout view that handles GET requests
    """
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('myapp:landing')


@login_required
def profile_view(request):
    """
    Display user profile
    """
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
    """
    Multi-step profile edit for both new and existing users
    """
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
    }
    return render(request, 'users/profile_setup.html', context)


@login_required
def complete_profile_setup(request):
    """
    Handle the final submission of multi-step profile with image upload
    """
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
        
        if has_coaching == 'yes':
            profile.coaching_name = request.POST.get('coaching_name', '')
            profile.coaching_batch = request.POST.get('coaching_batch', '')
        else:
            profile.coaching_name = None
            profile.coaching_batch = None
        
        if 'coaching_schedule_image' in request.FILES:
            profile.coaching_schedule_image = request.FILES['coaching_schedule_image']
        
        study_hours = request.POST.get('study_hours')
        if study_hours:
            try:
                profile.study_hours = float(study_hours)
            except ValueError:
                profile.study_hours = 4.0
        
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
        return JsonResponse({'success': False, 'message': str(e)})


@login_required
def chapter_selection(request):
    """
    Multi-step chapter selection for new users
    """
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
    Save all chapter progress at once (called when user clicks "Go to Dashboard")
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
        
        messages.success(request, 'Your progress has been saved successfully!')
        return JsonResponse({'success': True})
        
    except Exception as e:
        print(f"Save all chapters error: {e}")
        return JsonResponse({'success': False, 'message': str(e)})


@login_required
def progress_view(request):
    """
    Progress Dashboard View - Completely Dynamic
    """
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
    
    today = date.today()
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
    
    streak = 0
    current_date = today
    while True:
        plan = Plan.objects.filter(
            user=profile,
            plan_date=current_date
        ).first()
        
        if plan and plan.is_full_plan:
            tasks = Task.objects.filter(plan=plan)
            total = tasks.count()
            completed = tasks.filter(is_completed=True).count()
            completion = round((completed / total * 100), 1) if total > 0 else 0
            
            if completion > 0:
                streak += 1
                current_date = current_date - timedelta(days=1)
            else:
                break
        else:
            break
    
    days_remaining = 0
    if profile and profile.expected_exam_date:
        days_remaining = (profile.expected_exam_date - today).days
        if days_remaining < 0:
            days_remaining = 0
    
    week_start = today - timedelta(days=today.weekday())
    weekly_plans = Plan.objects.filter(
        user=profile,
        plan_date__gte=week_start,
        plan_date__lte=today
    )
    
    weekly_hours = 0
    days_studied = 0
    
    for plan in weekly_plans:
        if plan.is_full_plan:
            weekly_hours += float(plan.total_study_hours or 0)
            tasks = Task.objects.filter(plan=plan, is_completed=True)
            if tasks.exists():
                days_studied += 1
    
    has_mood = today_plan and today_plan.has_mood
    has_full_plan = today_plan and today_plan.is_full_plan
    
    mood_display_map = {
        'HAPPY': 'Happy',
        'FOCUSED': 'Focused', 
        'NEUTRAL': 'Neutral',
        'TIRED': 'Tired',
        'STRESSED': 'Stressed',
    }
    
    mood_emoji_map = {
        'HAPPY': '😊',
        'FOCUSED': '🎯',
        'NEUTRAL': '😐',
        'TIRED': '😴',
        'STRESSED': '😰',
    }
    
    mood_subtext_map = {
        'HAPPY': 'Great day to study!',
        'FOCUSED': 'In the zone!',
        'NEUTRAL': 'Balanced and steady',
        'TIRED': 'Rest when needed',
        'STRESSED': 'Take deep breaths',
    }
    
    mood_multiplier = {
        'HAPPY': 1.2,
        'FOCUSED': 1.4,
        'NEUTRAL': 1.0,
        'TIRED': 0.6,
        'STRESSED': 0.7,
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
        {'value': 'HAPPY', 'label': 'Happy', 'emoji': '😊'},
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
        'days_remaining': days_remaining,
        'weekly_hours': round(weekly_hours, 1),
        'days_studied': days_studied,
        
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
    }
    
    return render(request, 'users/progress.html', context)


@login_required
def plans_view(request):
    """
    Study Plans Dashboard View
    """
    user = request.user
    
    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        profile = None
        messages.warning(request, 'Please complete your profile first.')
        return redirect('users:profile_edit')
    
    handle_daily_history(request)
    
    today = date.today()
    
    today_plan = Plan.objects.filter(
        user=profile,
        plan_date=today
    ).first()
    
    has_plan = today_plan is not None
    has_full_plan = has_plan and today_plan.is_full_plan
    
    if not has_plan:
        today_plan = Plan.objects.create(
            user=profile,
            plan_date=today,
            status=PlanStatusChoices.PENDING
        )
        has_plan = True
        has_full_plan = False
    
    mood_choices = [
        {'value': 'HAPPY', 'label': 'Happy', 'emoji': '😊'},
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
    
    streak = 0
    
    backlog_count = Backlog.objects.filter(
        user=profile, status__in=['PENDING', 'IN_PROGRESS']
    ).count()
    plan_day = 1
    plan_total_days = 30
    year = today.year
    month = today.month
    
    cal = calendar.monthcalendar(year, month)
    
    activity_levels = {}
    previous_plans = Plan.objects.filter(
        user=profile,
        plan_date__lt=today,
        plan_date__gte=date(today.year, today.month, 1)
    )
    
    for plan in previous_plans:
        day = plan.plan_date.day
        if plan.is_full_plan:
            level = 4 if plan.completion_percentage >= 80 else 3 if plan.completion_percentage >= 50 else 2
        else:
            level = 1
        activity_levels[day] = level
    if has_plan:
        day = today.day
        if has_full_plan:
            level = 4 if completion_percentage >= 80 else 3 if completion_percentage >= 50 else 2
        else:
            level = 1
        activity_levels[day] = level
    
    calendar_data = []
    for week in cal:
        week_data = []
        for day in week:
            if day == 0:
                week_data.append({'day': None, 'css_class': 'empty'})
            else:
                date_obj = datetime(year, month, day).date()
                
                if date_obj > today:
                    css_class = 'upcoming'
                else:
                    level = activity_levels.get(day, 0)
                    css_class = f'level-{level}'
                    if date_obj == today:
                        css_class += ' today'
                    if Plan.objects.filter(user=profile, plan_date=date_obj).exists():
                        css_class += ' has-plan'
                
                week_data.append({
                    'day': day,
                    'css_class': css_class,
                    'date': date_obj,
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
        'today': today,
        'user': user,
        'profile': profile,
        'display_name': display_name,
        'title': 'Study Plans',
    }
    
    return render(request, 'users/plans.html', context)


@login_required
def calculate_hours_api(request):
    """
    Calculate adjusted hours based on mood without saving
    Now simplified for 5 basic moods
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    
    try:
        data = json.loads(request.body)
        mood = data.get('mood')
        energy_level = data.get('energy_level', 3)
        
        print(f"Received mood: {mood}, energy: {energy_level}")
        
        if not mood:
            return JsonResponse({'status': 'error', 'message': 'Mood is required.'})
        
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})
        
        base_hours = float(profile.study_hours or 4.0)
        print(f"Base hours: {base_hours}")
        
        mood_multiplier = {
            'HAPPY': 1.2,
            'FOCUSED': 1.4,
            'NEUTRAL': 1.0,
            'TIRED': 0.6,
            'STRESSED': 0.7,
        }
        
        energy_multiplier = {1: 0.5, 2: 0.7, 3: 1.0, 4: 1.3, 5: 1.6}
        mood_factor = mood_multiplier.get(mood, 1.0)
        energy_factor = energy_multiplier.get(energy_level, 1.0)
        
        print(f"Mood factor: {mood_factor}, Energy factor: {energy_factor}")
        
        adjusted = base_hours * mood_factor * energy_factor
        adjusted_hours = round(max(2.0, min(10.0, adjusted)), 1)
        
        print(f"Adjusted hours: {adjusted_hours}")
        
        mood_display_map = {
            'HAPPY': 'Happy',
            'FOCUSED': 'Focused',
            'NEUTRAL': 'Neutral',
            'TIRED': 'Tired',
            'STRESSED': 'Stressed',
        }
        
        mood_emoji_map = {
            'HAPPY': '😊',
            'FOCUSED': '🎯',
            'NEUTRAL': '😐',
            'TIRED': '😴',
            'STRESSED': '😰',
        }
        
        response_data = {
            'status': 'success',
            'base_hours': base_hours,
            'adjusted_hours': adjusted_hours,
            'mood_display': mood_display_map.get(mood, mood),
            'mood_emoji': mood_emoji_map.get(mood, '🤔'),
            'difference': adjusted_hours - base_hours,
            'is_increase': adjusted_hours > base_hours,
            'is_decrease': adjusted_hours < base_hours
        }
        
        print(f"Response data: {response_data}")
        return JsonResponse(response_data)
        
    except Exception as e:
        print(f"Calculate hours error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})


def _get_chapter_progress_table(user, profile, exam_prefix):
    """
    Build the full, syllabus-ordered, per-subject chapter progress table
    using the new SubTopic tables for accurate sub-topic tracking.
    """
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
    """
    Filter chapters to only those with pending sub-topics.
    Returns first 10 chapters with pending sub-topics.
    """
    filtered = []
    total_chapters_added = 0
    
    for subj in chapter_progress:
        subject_chapters = []
        for ch in subj['chapters']:
            if ch['status'] == 'Completed':
                continue
            
            chapter_obj = Chapter.objects.filter(
                name=ch['name'],
                subject__name=subj['subject']
            ).first()
            
            if chapter_obj:
                all_subtopics = ChapterSubTopic.objects.filter(chapter=chapter_obj)
                completed_ids = UserSubTopicProgress.objects.filter(
                    user=user,
                    sub_topic__in=all_subtopics,
                    status='COMPLETED'
                ).values_list('sub_topic_id', flat=True)
                
                pending = all_subtopics.exclude(id__in=completed_ids)
                
                if pending.exists():
                    subject_chapters.append(ch)
            if len(subject_chapters) >= 10:
                break
        
        if subject_chapters:
            filtered.append({
                'subject': subj['subject'],
                'chapters': subject_chapters
            })
            total_chapters_added += len(subject_chapters)
        
        if total_chapters_added >= 10:
            break
    
    return filtered


def _get_completed_tasks_summary(plan):
    """
    Get summary of completed tasks to preserve.
    """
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
    """
    Pull yesterday's (or the most recent) plan and its tasks, marking which
    are complete/incomplete, so the prompt can force carry-over.
    """
    today = date.today()
    yesterday = today - timedelta(days=1)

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
    """Real backlog items, highest priority first."""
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


@login_required
def generate_plan_api(request):
    """
    Generate full plan with AI using Gemini API
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

    try:
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})

        today = date.today()
        plan = Plan.objects.filter(user=profile, plan_date=today).first()

        if not plan:
            return JsonResponse({'status': 'error', 'message': 'No plan found for today.'})
        if not plan.has_mood:
            return JsonResponse({'status': 'error', 'message': 'Please select your mood first.'})
        if not plan.total_study_hours or plan.total_study_hours <= 0:
            return JsonResponse({'status': 'error', 'message': 'No study hours set. Please save your mood first.'})

        user = request.user
        exam_prefix = 'JEE'
        if profile.target_examination:
            exam_prefix = profile.target_examination.split('_')[0].upper()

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

        all_chapter_progress = _get_chapter_progress_table(user, profile, exam_prefix)
        pending_chapters = _filter_pending_chapters(all_chapter_progress, user)

        backlog_items = _get_backlog_items(profile)
        yesterday_summary = _get_yesterday_summary(profile)
        completed_tasks_summary = _get_completed_tasks_summary(plan)

        gemini_generator = GeminiPlanGenerator()
        ai_response = gemini_generator.generate_plan(
            user_profile=profile,
            plan=plan,
            chapter_progress=pending_chapters,
            backlog_items=backlog_items,
            yesterday_summary=yesterday_summary,
            mood=plan.mood_at_creation,
            adjusted_hours=remaining_hours,
            completed_tasks=completed_tasks_summary,
            completed_hours=completed_hours,
        )
        existing_tasks.filter(is_completed=False).delete()

        plan.ai_generated = True
        plan.ai_response = ai_response
        plan.name = ai_response.get('plan_name', f"Study Plan - {today.strftime('%b %d, %Y')}")
        plan.save()

        tasks_data = ai_response.get('tasks', [])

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
            
            Task.objects.create(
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
                ai_generated=True,
                ai_recommendation={
                    'difficulty': task_data.get('difficulty', 'MEDIUM'),
                    'priority': task_data.get('priority', 'MEDIUM'),
                    'is_carry_over': task_data.get('is_carry_over', False),
                    'is_backlog': task_data.get('is_backlog', False),
                }
            )

        plan.remaining_study_hours = remaining_hours
        plan.completed_study_hours = completed_hours
        plan.status = PlanStatusChoices.ACTIVE
        plan.save()

        create_or_update_daily_history(profile, plan, today)

        return JsonResponse({
            'status': 'success',
            'message': 'AI-generated plan created successfully!',
            'plan_id': plan.id,
            'total_hours': total_hours,
            'completed_hours': completed_hours,
            'remaining_hours': remaining_hours,
            'tasks_count': len(tasks_data),
            'ai_response': {
                'mood_note': ai_response.get('mood_note', ''),
                'subject_breakdown': ai_response.get('breakdown', {}).get('subject_breakdown', {}),
                'study_tips': ai_response.get('breakdown', {}).get('study_tips', []),
            }
        })

    except Exception as e:
        print(f"Generate plan error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def save_mood_api(request):
    """
    Save mood with user's choice (adjust or keep)
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    
    try:
        data = json.loads(request.body)
        mood = data.get('mood')
        energy_level = data.get('energy_level', 3)
        choice = data.get('choice')
        adjusted_hours = data.get('adjusted_hours')
        base_hours = data.get('base_hours')
        
        if not mood:
            return JsonResponse({'status': 'error', 'message': 'Mood is required.'})
        
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})
        
        today = date.today()
        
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
        
        plan.completed_study_hours = 0
        plan.status = PlanStatusChoices.PENDING
        plan.save()
        
        create_or_update_daily_history(profile, plan, today)
        
        return JsonResponse({
            'status': 'success',
            'message': 'Mood saved successfully!',
            'plan_id': plan.id,
            'mood': mood,
            'energy_level': plan.energy_level,
            'total_hours': float(plan.total_study_hours) if plan.total_study_hours else 0
        })
        
    except Exception as e:
        print(f"Save mood error: {e}")
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required
def toggle_task(request):
    """
    Toggle task completion status
    """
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
    """
    Toggle task completion status
    """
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
            
            if task.sub_topic_ids:
                try:
                    first_subtopic = ChapterSubTopic.objects.filter(
                        id=task.sub_topic_ids[0]
                    ).first()
                    if first_subtopic:
                        _check_chapter_completion(request.user, first_subtopic.chapter)
                except Exception as e:
                    print(f"Error checking chapter completion: {e}")
            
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


def _check_chapter_completion(user, chapter):
    """
    Check if all sub-topics of a chapter are completed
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
    """
    Regenerate plan using the same mood
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})
    
    try:
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Profile not found.'})
        
        today = date.today()
        plan = Plan.objects.filter(user=profile, plan_date=today).first()
        
        if not plan:
            return JsonResponse({'status': 'error', 'message': 'No plan found for today.'})
        
        if not plan.has_mood:
            return JsonResponse({'status': 'error', 'message': 'No mood saved. Please set your mood first.'})
        
        if not plan.total_study_hours or plan.total_study_hours <= 0:
            return JsonResponse({'status': 'error', 'message': 'No study hours set. Please save your mood first.'})
        
        plan.regeneration_count += 1
        plan.save()
        
        Task.objects.filter(plan=plan, is_completed=False).delete()
        
        create_or_update_daily_history(profile, plan, today)
        
        return generate_plan_api(request)
        
    except Exception as e:
        print(f"Regenerate plan error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': str(e)})