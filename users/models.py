from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class CustomUserManager(BaseUserManager):
    """
    Custom user manager where email is the unique identifier
    for authentication instead of username.
    """
    
    def create_user(self, email, password=None, **extra_fields):
        """
        Create and save a user with the given email and password.
        """
        if not email:
            raise ValueError(_('The Email field must be set'))
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        """
        Create and save a superuser with the given email and password.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        
        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    """
    Custom User Model with email as the unique identifier
    
    Why custom user model?
    1. Email-based login instead of username
    2. Future extensibility (add custom fields)
    3. Better for production apps
    4. Django recommends it for new projects
    """
    
    # Email is the unique identifier
    email = models.EmailField(
        _('email address'),
        unique=True,
        error_messages={
            'unique': _('A user with this email already exists.'),
        }
    )
    
    # Username is not required (we use email instead)
    username = models.CharField(
        _('username'),
        max_length=150,
        unique=True,
        blank=True,
        null=True
    )
    
    # Additional fields for future use
    phone = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        help_text='Optional: Enter your phone number'
    )
    
    is_email_verified = models.BooleanField(
        default=False,
        help_text='Designates whether the user has verified their email.'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Use email for login
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  # Email & password are required by default
    
    # Use custom manager
    objects = CustomUserManager()
    
    class Meta:
        db_table = 'users_custom_user'
        verbose_name = _('User')
        verbose_name_plural = _('Users')
        ordering = ['-date_joined']
    
    def __str__(self):
        return self.email
    
    def get_full_name(self):
        """Return the full name of the user"""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.email
    
    def get_short_name(self):
        """Return the short name of the user"""
        if self.first_name:
            return self.first_name
        return self.email.split('@')[0]
    
    @property
    def is_verified(self):
        """Check if email is verified"""
        return self.is_email_verified

class UserProfile(models.Model):
    """
    User Profile model - Extends CustomUser with additional fields
    """
    
    # Link to User (One-to-One relationship)
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name=_('User')
    )
    
    # Personal Information
    first_name = models.CharField(
        max_length=50,
        verbose_name=_('First Name')
    )
    
    last_name = models.CharField(
        max_length=50,
        verbose_name=_('Last Name')
    )
    
    contact_no = models.CharField(
        max_length=15,
        verbose_name=_('Contact Number')
    )
    
    # Academic Information
    target_examination = models.CharField(
        max_length=100,
        verbose_name=_('Target Examination')
    )
    
    ACADEMIC_STATUS_CHOICES = [
        ('student', 'Student'),
        ('graduate', 'Graduate'),
        ('working', 'Working Professional'),
        ('other', 'Other'),
    ]
    
    academic_status = models.CharField(
        max_length=20,
        choices=ACADEMIC_STATUS_CHOICES,
        default='student',
        verbose_name=_('Academic Status')
    )
    
    # Optional Fields
    coaching_joined = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_('Coaching Joined')
    )
    
    expected_exam_date = models.DateField(
        blank=True,
        null=True,
        verbose_name=_('Expected Exam Date')
    )
    
    # Profile Image
    image = models.ImageField(
        upload_to='profile_images/',
        blank=True,
        null=True,
        verbose_name=_('Profile Image')
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_userprofile'
        verbose_name = _('User Profile')
        verbose_name_plural = _('User Profiles')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.user.email}"
    
    @property
    def full_name(self):
        """Return the full name"""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def has_profile_image(self):
        """Check if profile has an image"""
        return bool(self.image)