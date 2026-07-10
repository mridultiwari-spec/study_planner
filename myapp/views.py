from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from users.models import UserProfile


class LandingView(TemplateView):
    """
    Landing page - Redirects logged-in users to dashboard
    """
    template_name = 'core/landing.html'
    
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            # Check if user has a profile
            try:
                profile = request.user.profile
                return redirect('myapp:dashboard')
            except UserProfile.DoesNotExist:
                return redirect('users:profile_edit')
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name='dispatch')
class DashboardView(TemplateView):
    """
    Dashboard view - Shows user profile information
    """
    template_name = 'myapp/dashboard.html'
    
    def dispatch(self, request, *args, **kwargs):
        # Check if user has a profile before showing dashboard
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            return redirect('users:profile_edit')
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get user's profile data
        try:
            profile = user.profile
            context['profile'] = profile
            context['display_name'] = profile.first_name or user.email
        except UserProfile.DoesNotExist:
            context['profile'] = None
            context['display_name'] = user.email
        
        context['user'] = user
        return context
