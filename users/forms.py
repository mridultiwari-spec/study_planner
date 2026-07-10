from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from .models import CustomUser, UserProfile
from django.utils import timezone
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
        
        if len(password) < 8:
            raise ValidationError(
                _('Password must be at least 8 characters long.')
            )
        
        if not re.search(r'[A-Z]', password):
            raise ValidationError(
                _('Password must contain at least one uppercase letter (A-Z).')
            )
        
        if not re.search(r'[a-z]', password):
            raise ValidationError(
                _('Password must contain at least one lowercase letter (a-z).')
            )
        
        if not re.search(r'[0-9]', password):
            raise ValidationError(
                _('Password must contain at least one number (0-9).')
            )
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError(
                _('Password must contain at least one special character (!@#$%^&*()).')
            )
        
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
        user.username = self.cleaned_data['email']
        user.set_password(self.cleaned_data['password1'])
        
        if commit:
            user.save()
        return user


class UserProfileForm(forms.ModelForm):
    """
    User Profile Form with all profile fields
    """
    TARGET_EXAM_CHOICES = [
        ('jee_2027', 'JEE 2027'),
        ('jee_2028', 'JEE 2028'),
        ('neet_2027', 'NEET 2027'),
        ('neet_2029', 'NEET 2029'),
        ('other', 'Other'),
    ]
    ACADEMIC_STATUS_CHOICES = [
        ('11th', '11th'),
        ('12th', '12th'),
        ('1st_year_dropper', '1st Year Dropper'),
        ('2nd_year_dropper', '2nd Year Dropper'),
        ('other', 'Other'),
    ]
    COACHING_CHOICES = [
        ('physicswallah', 'PhysicsWallah'),
        ('allen', 'Allen'),
        ('akash', 'Akash'),
        ('resonance', 'Resonance'),
        ('unacademy', 'Unacademy'),
        ('other', 'Other'),
    ]
    first_name = forms.CharField(
        required=True,
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter your first name'
        }),
        error_messages={
            'required': 'First name is required'
        }
    )
    
    last_name = forms.CharField(
        required=True,
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter your last name'
        }),
        error_messages={
            'required': 'Last name is required'
        }
    )
    
    contact_no = forms.CharField(
        required=True,
        max_length=10,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter your contact number',
            'type': 'tel',
            'maxlength': '10',
            'pattern': '[0-9]{10}'
        }),
        error_messages={
            'required': 'Contact number is required',
            'max_length': 'Contact number is too long. Please add correct contact number'
        }
    )
    target_examination = forms.ChoiceField(
        required=True,
        choices=TARGET_EXAM_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-input form-select'
        }),
        error_messages={
            'required': 'Please select your target examination'
        }
    )
    
    academic_status = forms.ChoiceField(
        required=True,
        choices=ACADEMIC_STATUS_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-input form-select'
        }),
        error_messages={
            'required': 'Please select your academic status'
        }
    )
    coaching_joined = forms.ChoiceField(
        required=False,
        choices=COACHING_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-input form-select'
        })
    )
    
    expected_exam_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-input',
            'type': 'date',
            'min': timezone.now().date().isoformat(),
        })
    )
    image = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-input-file',
            'accept': 'image/*',
            'id': 'profile-image-input'
        })
    )
    
    class Meta:
        model = UserProfile
        fields = [
            'first_name',
            'last_name',
            'contact_no',
            'target_examination',
            'academic_status',
            'coaching_joined',
            'expected_exam_date',
            'image'
        ]
    
    def clean_contact_no(self):
        """Validate contact number format - exactly 10 digits"""
        contact_no = self.cleaned_data.get('contact_no')
        cleaned = re.sub(r'[\s\-\(\)]', '', contact_no)
        if not cleaned.isdigit():
            raise ValidationError('Contact number should contain only digits.')
        if len(cleaned) != 10:
            raise ValidationError('Contact number must be exactly 10 digits.')
        
        return cleaned
    
    def clean_expected_exam_date(self):
        """Validate expected exam date is in the future"""
        from datetime import date
        exam_date = self.cleaned_data.get('expected_exam_date')
        
        if exam_date and exam_date < date.today():
            raise ValidationError('Expected exam date cannot be in the past.')
        
        return exam_date
    
    def save(self, commit=True):
        """Save the profile"""
        profile = super().save(commit=False)
        
        if commit:
            profile.save()
        return profile