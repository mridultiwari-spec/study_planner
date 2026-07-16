from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.messages import get_messages
from django.urls import reverse
from django.views import View
from django.http import JsonResponse
import json
from django.utils.translation import gettext_lazy as _
from django.db import models
from django.utils import timezone
import calendar
from datetime import datetime
from .forms import CustomUserCreationForm, UserProfileForm
from .models import UserProfile, Subject, Chapter, UserChapterProgress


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
            return redirect('myapp:dashboard')
        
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
                
                # Check if user has progress records
                has_progress = UserChapterProgress.objects.filter(user=request.user).exists()
                
                if not has_progress:
                    # No progress - redirect to chapter selection
                    return redirect('users:chapter_selection')
                
                return redirect('myapp:dashboard')
                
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
            
            # After login, check if user has progress
            try:
                profile = request.user.profile
                has_progress = UserChapterProgress.objects.filter(user=request.user).exists()
                
                if not has_progress:
                    return redirect('users:chapter_selection')
                return redirect('myapp:dashboard')
                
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

    if profile and profile.expected_exam_date:
        pass
    
    context = {
        'form': form,
        'user': request.user,
        'title': 'Complete Your Profile' if is_new_profile else 'Edit Profile',
        'profile': profile,
        'is_new_profile': is_new_profile,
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
        # Get or create profile
        try:
            profile = request.user.profile
            is_new = False
        except UserProfile.DoesNotExist:
            profile = UserProfile(user=request.user)
            is_new = True
        
        # Personal Information
        profile.first_name = request.POST.get('first_name', '').strip()
        profile.last_name = request.POST.get('last_name', '').strip()
        profile.contact_no = request.POST.get('contact_no', '').strip()
        
        # Academic Information
        profile.academic_status = request.POST.get('academic_status', '11th')
        profile.years_dropped = request.POST.get('years_dropped', '').strip()
        profile.target_examination = request.POST.get('target_examination', 'jee_2027')
        profile.expected_exam_date = request.POST.get('expected_exam_date') or None
        
        # Coaching Information
        has_coaching = request.POST.get('has_coaching', 'no')
        profile.has_coaching = has_coaching == 'yes'
        
        if has_coaching == 'yes':
            profile.coaching_name = request.POST.get('coaching_name', '')
            profile.coaching_batch = request.POST.get('coaching_batch', '')
        else:
            profile.coaching_name = None
            profile.coaching_batch = None
        
        if 'image' in request.FILES:
            profile.image = request.FILES['image']
        
        profile.save()
        
        if is_new:
            messages.success(request, 'Profile created successfully! Welcome to MyApp! 🎉')
        else:
            messages.success(request, 'Your profile has been updated successfully!')
        
        # Redirect to chapter selection instead of dashboard
        return JsonResponse({'success': True, 'redirect_url': reverse('users:chapter_selection')})
        
    except Exception as e:
        print(f"Profile setup error: {e}")
        return JsonResponse({'success': False, 'message': str(e)})


# ============================================================
# CHAPTER SELECTION VIEWS
# ============================================================

@login_required
def chapter_selection(request):
    """
    Multi-step chapter selection for new users
    """
    user = request.user
    
    # Check if user has a profile
    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        messages.warning(request, 'Please complete your profile first.')
        return redirect('users:profile_edit')
    
    # Check if user already has progress records
    has_progress = UserChapterProgress.objects.filter(user=user).exists()
    
    if has_progress:
        # Check if user has any chapters marked as Partial or Completed
        has_any_progress = UserChapterProgress.objects.filter(
            user=user
        ).exclude(status='Not_Started').exists()
        
        if has_any_progress:
            return redirect('myapp:dashboard')
    
    # Get subjects based on user's exam
    exam_type = profile.target_examination
    exam_prefix = exam_type.split('_')[0].upper()
    
    # Get subjects for the user's exam
    subjects = Subject.objects.filter(
        models.Q(exam_type='BOTH') | models.Q(exam_type=exam_prefix)
    ).prefetch_related('chapters').order_by('display_order')
    
    
    # Get progress map for the template
    progress_map = {
        p.chapter_id: p.status 
        for p in UserChapterProgress.objects.filter(user=user)
    }
    
    # Build subject data for the template
    subject_data = []
    for subject in subjects:
        chapters = []
        for chapter in subject.chapters.all().order_by('display_order'):
            chapters.append({
                'id': chapter.id,
                'name': chapter.name,
                'difficulty': chapter.difficulty,
                'weightage': float(chapter.weightage_percent),
                'status': progress_map.get(chapter.id, 'Not_Started'),
            })
        subject_data.append({
            'id': subject.id,
            'name': subject.name,
            'icon': subject.icon,
            'chapters': chapters,
        })
    
    # ✅ Convert to JSON string for JavaScript
    subject_data_json = json.dumps(subject_data)
    
    context = {
        'subjects': subject_data_json,  # ✅ Pass as JSON string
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
        
        # Update or create progress for each chapter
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

# ============================================================
# PROGRESS DASHBOARD VIEW
# ============================================================

# ============================================================
# PROGRESS DASHBOARD VIEW
# ============================================================

@login_required
def progress_view(request):
    """
    Progress Dashboard View
    """
    user = request.user
    
    # Get user profile
    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        profile = None
    
    # ============================================================
    # 1. Overall Progress
    # ============================================================
    total_chapters = Chapter.objects.count()
    completed_chapters = UserChapterProgress.objects.filter(
        user=user,
        status='Completed'
    ).count()
    
    overall_progress = round((completed_chapters / total_chapters * 100), 1) if total_chapters > 0 else 0
    
    # ============================================================
    # 2. Subject-wise Progress (Filter by exam type)
    # ============================================================
    exam_prefix = 'JEE'  # Default
    if profile and profile.target_examination:
        exam_prefix = profile.target_examination.split('_')[0].upper()
    
    # Get subjects based on user's exam
    subjects = Subject.objects.filter(
        models.Q(exam_type='BOTH') | models.Q(exam_type=exam_prefix)
    ).order_by('display_order')
    
    subject_progress = []
    for subject in subjects:
        chapters = Chapter.objects.filter(subject=subject)
        total = chapters.count()
        completed = UserChapterProgress.objects.filter(
            user=user,
            chapter__in=chapters,
            status='Completed'
        ).count()
        
        progress_percent = round((completed / total * 100), 1) if total > 0 else 0
        
        subject_progress.append({
            'id': subject.id,
            'name': subject.name,
            'icon': subject.icon or '📚',
            'total': total,
            'completed': completed,
            'progress': progress_percent,
        })
    
    # ============================================================
    # 3. Streak (Placeholder)
    # ============================================================
    streak = 0
    
    # ============================================================
    # 4. Backlogs (Static for now - will be dynamic later)
    # ============================================================
    # Static placeholder data until backlog table is implemented
    backlog_data = [
        {
            'chapter': 'Oscillations',
            'subject': 'Physics',
            'subject_progress': 13.0,
        },
        {
            'chapter': 'Electrostatics',
            'subject': 'Physics',
            'subject_progress': 13.0,
        },
        {
            'chapter': 'Alternating Current',
            'subject': 'Physics',
            'subject_progress': 13.0,
        },
    ]
    
    backlog_count = len(backlog_data)
    
    # ============================================================
    # 5. Days Remaining
    # ============================================================
    days_remaining = 0
    if profile and profile.expected_exam_date:
        today = timezone.now().date()
        days_remaining = (profile.expected_exam_date - today).days
        if days_remaining < 0:
            days_remaining = 0
    
    # ============================================================
    # 6. Calendar Data (GitHub Style with levels)
    # ============================================================
    today = timezone.now().date()
    year = today.year
    month = today.month
    
    cal = calendar.monthcalendar(year, month)
    
    # Simulate activity levels (for demo)
    # In future, this will come from actual daily progress data
    activity_levels = {}
    for day in range(1, today.day + 1):
        if day <= 5:
            activity_levels[day] = 4  # Very High
        elif day <= 10:
            activity_levels[day] = 3  # High
        elif day <= 15:
            activity_levels[day] = 2  # Medium
        elif day <= 20:
            activity_levels[day] = 1  # Low
        else:
            activity_levels[day] = 0  # None
    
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
                
                week_data.append({
                    'day': day,
                    'css_class': css_class,
                    'date': date_obj,
                })
        calendar_data.append(week_data)
    
    # ============================================================
    # 7. Display Name
    # ============================================================
    try:
        display_name = profile.full_name if profile and profile.full_name else user.email
    except UserProfile.DoesNotExist:
        display_name = user.email

    # Speedometer calculations
    circumference = 2 * 3.14159 * 52  # r=52
    stroke_dashoffset = circumference * (1 - overall_progress / 100)
    
    context = {
        'overall_progress': overall_progress,
        'total_chapters': total_chapters,
        'completed_chapters': completed_chapters,
        'subject_progress': subject_progress,
        'streak': streak,
        'backlogs': backlog_data,
        'backlog_count': backlog_count,
        'days_remaining': days_remaining,
        'calendar_data': calendar_data,
        'month_name': calendar.month_name[month],
        'year': year,
        'today': today,
        'user': user,
        'profile': profile,
        'title': 'Progress Dashboard',
        'display_name': display_name,
        'exam_prefix': exam_prefix,
        'circumference': circumference,
        'stroke_dashoffset': stroke_dashoffset,
    }
    
    return render(request, 'users/progress.html', context)