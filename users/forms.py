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
    User Profile Form with all profile fields for multi-step setup
    """
    
    ACADEMIC_STATUS_CHOICES = [
        ('11th', '11th'),
        ('12th', '12th'),
        ('1st_year_dropper', '1st Year Dropper'),
        ('2nd_year_dropper', '2nd Year Dropper'),
        ('3rd_year_dropper', '3rd Year Dropper'),
        ('other', 'Other'),
    ]
    
    TARGET_EXAM_CHOICES = [
        ('jee_2027', 'JEE 2027'),
        ('jee_2028', 'JEE 2028'),
        ('neet_2027', 'NEET 2027'),
        ('neet_2028', 'NEET 2028'),
        ('other', 'Other'),
    ]
    
    COACHING_CHOICES = [
        ('physicswallah', 'PhysicsWallah'),
        ('resonance', 'Resonance'),
        ('allen', 'Allen'),
        ('akash', 'Akash'),
        ('unacademy', 'Unacademy'),
    ]
    
    BATCH_CHOICES = [
        ('morning', 'Morning Batch'),
        ('evening', 'Evening Batch'),
    ]
    
    first_name = forms.CharField(
        required=True,
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter your first name',
            'id': 'first_name'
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
            'placeholder': 'Enter your last name',
            'id': 'last_name'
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
            'pattern': '[0-9]{10}',
            'id': 'contact_no'
        }),
        error_messages={
            'required': 'Contact number is required',
            'max_length': 'Contact number is too long. Please add correct contact number'
        }
    )
    
    image = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-input-file',
            'accept': 'image/*',
            'id': 'profile-image-input'
        })
    )

    academic_status = forms.ChoiceField(
        required=True,
        choices=ACADEMIC_STATUS_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-input form-select',
            'id': 'academic_status'
        }),
        error_messages={
            'required': 'Please select your academic status'
        }
    )
    
    years_dropped = forms.CharField(
        required=False,
        max_length=10,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter number of years dropped',
            'id': 'years_dropped'
        })
    )
    
    target_examination = forms.ChoiceField(
        required=True,
        choices=TARGET_EXAM_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-input form-select',
            'id': 'target_examination'
        }),
        error_messages={
            'required': 'Please select your target examination'
        }
    )
    
    expected_exam_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-input',
            'type': 'date',
            'min': timezone.now().date().isoformat(),
            'id': 'expected_exam_date'
        }),
        input_formats=['%Y-%m-%d']
    )
    
    has_coaching = forms.ChoiceField(
        required=False,
        choices=[('yes', 'Yes'), ('no', 'No')],
        widget=forms.RadioSelect(attrs={
            'class': 'coaching-radio',
            'id': 'has_coaching'
        }),
        initial='no'
    )
    
    coaching_name = forms.ChoiceField(
        required=False,
        choices=COACHING_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-input form-select',
            'id': 'coaching_name'
        })
    )
    
    coaching_batch = forms.ChoiceField(
        required=False,
        choices=BATCH_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-input form-select',
            'id': 'coaching_batch'
        })
    )
    
    coaching_schedule_image = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-input-file',
            'accept': 'image/*',
            'id': 'coaching-schedule-image'
        })
    )
    
    study_hours = forms.DecimalField(
        required=True,
        max_digits=4,
        decimal_places=1,
        min_value=1,
        max_value=24,
        widget=forms.NumberInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter hours (1-24)',
            'id': 'study_hours',
            'min': '1',
            'max': '24',
            'step': '0.5'
        }),
        error_messages={
            'required': 'Please enter your daily study hours',
            'min_value': 'Study hours must be at least 1 hour',
            'max_value': 'Study hours cannot exceed 24 hours',
            'invalid': 'Please enter a valid number'
        }
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.instance and self.instance.pk:
            if self.instance.has_coaching:
                self.fields['has_coaching'].initial = 'yes'
            else:
                self.fields['has_coaching'].initial = 'no'
            
            if self.instance.expected_exam_date:
                self.initial['expected_exam_date'] = self.instance.expected_exam_date.strftime('%Y-%m-%d')
                self.fields['expected_exam_date'].widget.attrs['value'] = self.instance.expected_exam_date.strftime('%Y-%m-%d')
    
    class Meta:
        model = UserProfile
        fields = [
            'first_name',
            'last_name',
            'contact_no',
            'image',
            'academic_status',
            'years_dropped',
            'target_examination',
            'expected_exam_date',
            'has_coaching',
            'coaching_name',
            'coaching_batch',
            'coaching_schedule_image',
            'study_hours',
        ]
    
    def clean_contact_no(self):
        """Validate contact number format - exactly 10 digits"""
        contact_no = self.cleaned_data.get('contact_no')
        
        if contact_no:
            cleaned = re.sub(r'[\s\-\(\)]', '', contact_no)
            
            if not cleaned.isdigit():
                raise ValidationError('Contact number should contain only digits.')
            
            if len(cleaned) != 10:
                raise ValidationError('Contact number must be exactly 10 digits.')
            
            return cleaned
        
        return contact_no
    
    def clean_years_dropped(self):
        """Validate years dropped if academic status is 'other'"""
        academic_status = self.cleaned_data.get('academic_status')
        years_dropped = self.cleaned_data.get('years_dropped')
        
        if academic_status == 'other' and not years_dropped:
            raise ValidationError('Please enter the number of years dropped.')
        
        if years_dropped:
            if not years_dropped.isdigit():
                raise ValidationError('Years dropped must be a number.')
            
            if int(years_dropped) < 1 or int(years_dropped) > 5:
                raise ValidationError('Years dropped must be between 1 and 5.')
        
        return years_dropped
    
    def clean_coaching_name(self):
        """Validate coaching name if has_coaching is 'yes'"""
        has_coaching = self.cleaned_data.get('has_coaching')
        coaching_name = self.cleaned_data.get('coaching_name')
        
        if has_coaching == 'yes' and not coaching_name:
            raise ValidationError('Please select your coaching name.')
        
        return coaching_name
    
    def clean_coaching_batch(self):
        """Validate coaching batch if has_coaching is 'yes'"""
        has_coaching = self.cleaned_data.get('has_coaching')
        coaching_batch = self.cleaned_data.get('coaching_batch')
        
        if has_coaching == 'yes' and not coaching_batch:
            raise ValidationError('Please select your coaching batch.')
        
        return coaching_batch

    def clean_study_hours(self):
        """Validate study hours between 1 and 24"""
        study_hours = self.cleaned_data.get('study_hours')
        
        if study_hours is not None:
            if study_hours < 1:
                raise ValidationError('Study hours must be at least 1 hour.')
            if study_hours > 24:
                raise ValidationError('Study hours cannot exceed 24 hours.')
        
        return study_hours
    
    def clean_expected_exam_date(self):
        """Validate expected exam date is in the future"""
        from datetime import date
        exam_date = self.cleaned_data.get('expected_exam_date')
        
        if exam_date and exam_date < date.today():
            raise ValidationError('Expected exam date cannot be in the past.')
        
        return exam_date
    
    def clean(self):
        """Additional cross-field validation"""
        cleaned_data = super().clean()
        
        academic_status = cleaned_data.get('academic_status')
        years_dropped = cleaned_data.get('years_dropped')
        
        if academic_status == 'other' and not years_dropped:
            self.add_error('years_dropped', 'Please enter the number of years dropped.')
        
        has_coaching = cleaned_data.get('has_coaching')
        coaching_name = cleaned_data.get('coaching_name')
        coaching_batch = cleaned_data.get('coaching_batch')
        
        if has_coaching == 'yes':
            if not coaching_name:
                self.add_error('coaching_name', 'Please select your coaching name.')
            if not coaching_batch:
                self.add_error('coaching_batch', 'Please select your coaching batch.')
        
        study_hours = cleaned_data.get('study_hours')
        if study_hours is None or study_hours == '':
            self.add_error('study_hours', 'Please enter your daily study hours.')
        
        return cleaned_data
    
    def save(self, commit=True):
        """Save the profile"""
        profile = super().save(commit=False)
        
        has_coaching_value = self.cleaned_data.get('has_coaching')
        if has_coaching_value:
            profile.has_coaching = has_coaching_value == 'yes'
        else:
            profile.has_coaching = False
        
        if commit:
            profile.save()
        
        return profile