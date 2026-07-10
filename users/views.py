from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.messages import get_messages
from django.urls import reverse
from django.views import View
from django.utils.translation import gettext_lazy as _
from .forms import CustomUserCreationForm, UserProfileForm
from .models import UserProfile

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
            'title': 'Create Account'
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
                
                # Redirect to login page
                return redirect('users:login')
                
            except Exception as e:
                # Log the error for debugging
                print(f"Registration error: {e}")
                messages.error(
                    request, 
                    _('An error occurred while creating your account. Please try again.')
                )
        
        # If form is invalid, show errors
        context = {
            'form': form,
            'title': 'Create Account'
        }
        return render(request, self.template_name, context)


class CustomLoginView(View):
    """
    Custom Login View with email-based authentication
    """
    template_name = 'users/login.html'
    
    def get(self, request):
        storage = get_messages(request)
        storage.used = True
        
        if request.user.is_authenticated:
            try:
                profile = request.user.profile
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
            # Login the user
            login(request, user)
            
            # Handle "Remember Me"
            if remember_me:
                # Session expires in 2 weeks
                request.session.set_expiry(1209600)  # 2 weeks in seconds
            else:
                # Session expires when browser closes
                request.session.set_expiry(0)
            
            # Redirect to landing page (for now) or dashboard
            messages.success(request, _('Welcome back! You are now logged in.'))
            return redirect('myapp:dashboard')
            
        else:
            # Authentication failed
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
    Edit user profile - Only creates profile on successful form submission
    """
    try:
        profile = request.user.profile
        is_new_profile = False
    except UserProfile.DoesNotExist:
        profile = None
        is_new_profile = True
    
    if request.method == 'POST':
        if profile is None:
            profile = UserProfile(user=request.user)
        
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        
        if form.is_valid():
            form.save()
            
            if is_new_profile:
                messages.success(request, 'Profile created successfully! Welcome to your dashboard.')
            else:
                messages.success(request, 'Your profile has been updated successfully!')
            
            return redirect('users:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        if profile is None:
            form = UserProfileForm()
        else:
            form = UserProfileForm(instance=profile)
    
    context = {
        'form': form,
        'profile': profile,
        'user': request.user,
        'title': 'Complete Your Profile' if is_new_profile else 'Edit Profile',
        'is_new_profile': is_new_profile
    }
    return render(request, 'users/profile_edit.html', context)