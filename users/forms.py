from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from .models import CustomUser
import re


class CustomUserCreationForm(UserCreationForm):
    """
    Custom Registration Form with email, password, and confirm password
    """
    
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter your email',
            'autofocus': True,
            'autocomplete': 'email'
        }),
        error_messages={
            'required': 'Email is required',
            'invalid': 'Please enter a valid email address'
        }
    )
    
    password1 = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Create a password',
            'autocomplete': 'new-password'
        }),
        label='Password',
        help_text=_('''
            <ul class="password-requirements">
                <li>At least 8 characters long</li>
                <li>At least one uppercase letter (A-Z)</li>
                <li>At least one lowercase letter (a-z)</li>
                <li>At least one number (0-9)</li>
                <li>At least one special character (!@#$%^&*())</li>
            </ul>
        ''')
    )
    
    password2 = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Confirm your password',
            'autocomplete': 'new-password'
        }),
        label='Confirm Password'
    )
    
    class Meta:
        model = CustomUser
        fields = ['email']
    
    def clean_email(self):
        """
        Validate that email is unique
        """
        email = self.cleaned_data.get('email')
        
        # Check if email already exists
        if CustomUser.objects.filter(email=email).exists():
            raise ValidationError(
                _('A user with this email already exists. Please login.')
            )
        
        return email
    
    def clean_password1(self):
        """
        Validate password strength
        """
        password = self.cleaned_data.get('password1')
        
        # Check minimum length
        if len(password) < 8:
            raise ValidationError(
                _('Password must be at least 8 characters long.')
            )
        
        # Check for uppercase
        if not re.search(r'[A-Z]', password):
            raise ValidationError(
                _('Password must contain at least one uppercase letter (A-Z).')
            )
        
        # Check for lowercase
        if not re.search(r'[a-z]', password):
            raise ValidationError(
                _('Password must contain at least one lowercase letter (a-z).')
            )
        
        # Check for numbers
        if not re.search(r'[0-9]', password):
            raise ValidationError(
                _('Password must contain at least one number (0-9).')
            )
        
        # Check for special characters
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError(
                _('Password must contain at least one special character (!@#$%^&*()).')
            )
        
        # Common password check
        common_passwords = [
            'password', 'password123', '12345678', 'qwertyui',
            'admin123', 'letmein', 'welcome1', 'Password123!'
        ]
        if password.lower() in common_passwords:
            raise ValidationError(
                _('This password is too common. Please choose a stronger password.')
            )
        
        return password
    
    def clean(self):
        """
        Validate that password1 and password2 match
        """
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2 and password1 != password2:
            self.add_error('password2', _('Passwords do not match.'))
        
        return cleaned_data
    
    def save(self, commit=True):
        """
        Save the user with hashed password
        """
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']  # Use email as username
        user.set_password(self.cleaned_data['password1'])
        
        if commit:
            user.save()
        return user