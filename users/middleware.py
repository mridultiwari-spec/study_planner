from django.shortcuts import redirect
from django.urls import reverse
from .models import UserProfile


class ProfileCompletionMiddleware:
    """
    Middleware to check if user has completed their profile
    """
    
    EXEMPT_URLS = [
        '/logout/',
        '/profile/',
        '/profile/edit/',
        '/admin/',
        '/static/',
        '/media/',
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        if not request.user.is_authenticated:
            return self.get_response(request)
        
        if request.user.is_staff:
            return self.get_response(request)
        
        path = request.path
        for exempt_url in self.EXEMPT_URLS:
            if path.startswith(exempt_url):
                return self.get_response(request)
        
        try:
            profile = request.user.profile
            return self.get_response(request)
        except UserProfile.DoesNotExist:
            if path != reverse('users:profile_edit'):
                return redirect('users:profile_edit')
        
        return self.get_response(request)