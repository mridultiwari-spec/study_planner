from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator


class LandingView(TemplateView):
    """
    Landing page - Redirects logged-in users to dashboard
    """
    template_name = 'core/landing.html'
    
    def dispatch(self, request, *args, **kwargs):
        """
        Check if user is authenticated before rendering
        """
        # If user is logged in, redirect to dashboard
        if request.user.is_authenticated:
            return redirect('myapp:dashboard')
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name='dispatch')
class DashboardView(TemplateView):
    """
    Dashboard view - Only accessible to logged-in users
    """
    template_name = 'myapp/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        return context
# Create your views here.
