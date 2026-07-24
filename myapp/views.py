from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from users.models import UserProfile, Plan, Task
from users.views import handle_daily_history
from datetime import date


class LandingView(TemplateView):
    """
    Landing page - Redirects logged-in users to dashboard
    """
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
    """
    Dashboard view - Shows user profile and today's tasks
    """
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
            
            # ============================================================
            # GET TODAY'S TASKS
            # ============================================================
            today = date.today()
            today_plan = Plan.objects.filter(user=profile, plan_date=today).first()
            
            tasks = []
            has_full_plan = False
            total_tasks = 0
            completed_tasks = 0
            
            if today_plan and today_plan.is_full_plan:
                tasks = Task.objects.filter(plan=today_plan).order_by('order')
                total_tasks = tasks.count()
                completed_tasks = tasks.filter(is_completed=True).count()
                has_full_plan = True
            
            context.update({
                'today': today,
                'tasks': tasks,
                'total_tasks': total_tasks,
                'completed_tasks': completed_tasks,
                'has_full_plan': has_full_plan,
            })
            
        except UserProfile.DoesNotExist:
            context['profile'] = None
            context['display_name'] = user.email
        
        context['user'] = user
        context['now'] = date.today()
        return context