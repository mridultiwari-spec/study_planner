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
    
    email = models.EmailField(
        _('email address'),
        unique=True,
        error_messages={
            'unique': _('A user with this email already exists.'),
        }
    )
    
    username = models.CharField(
        _('username'),
        max_length=150,
        unique=True,
        blank=True,
        null=True
    )
    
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
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    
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
    
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name=_('User')
    )
    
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
    
    image = models.ImageField(
        upload_to='profile_images/',
        blank=True,
        null=True,
        verbose_name=_('Profile Image')
    )
    
    ACADEMIC_STATUS_CHOICES = [
        ('11th', '11th'),
        ('12th', '12th'),
        ('1st_year_dropper', '1st Year Dropper'),
        ('2nd_year_dropper', '2nd Year Dropper'),
        ('3rd_year_dropper', '3rd Year Dropper'),
        ('other', 'Other'),
    ]
    
    academic_status = models.CharField(
        max_length=20,
        choices=ACADEMIC_STATUS_CHOICES,
        default='11th',
        verbose_name=_('Academic Status')
    )
    
    years_dropped = models.CharField(
        max_length=10,
        blank=True,
        null=True,
        verbose_name=_('Years Dropped')
    )
    
    TARGET_EXAM_CHOICES = [
        ('jee_2027', 'JEE 2027'),
        ('jee_2028', 'JEE 2028'),
        ('neet_2027', 'NEET 2027'),
        ('neet_2028', 'NEET 2028'),
        ('other', 'Other'),
    ]
    
    target_examination = models.CharField(
        max_length=20,
        choices=TARGET_EXAM_CHOICES,
        default='jee_2027',
        verbose_name=_('Target Examination')
    )
    
    expected_exam_date = models.DateField(
        blank=True,
        null=True,
        verbose_name=_('Expected Exam Date')
    )

    has_coaching = models.BooleanField(
        default=False,
        verbose_name=_('Has Coaching')
    )
    
    COACHING_CHOICES = [
        ('physicswallah', 'PhysicsWallah'),
        ('resonance', 'Resonance'),
        ('allen', 'Allen'),
        ('akash', 'Akash'),
        ('unacademy', 'Unacademy'),
    ]
    
    coaching_name = models.CharField(
        max_length=50,
        choices=COACHING_CHOICES,
        blank=True,
        null=True,
        verbose_name=_('Coaching Name')
    )
    
    BATCH_CHOICES = [
        ('morning', 'Morning Batch'),
        ('evening', 'Evening Batch'),
    ]
    
    coaching_batch = models.CharField(
        max_length=20,
        choices=BATCH_CHOICES,
        blank=True,
        null=True,
        verbose_name=_('Coaching Batch')
    )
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
    
    @property
    def is_coaching_joined(self):
        """Check if user has joined coaching"""
        return self.has_coaching and bool(self.coaching_name)

    def get_academic_status_display(self):
        """Get display value for academic status"""
        ACADEMIC_STATUS_DISPLAY = {
            '11th': '11th',
            '12th': '12th',
            '1st_year_dropper': '1st Year Dropper',
            '2nd_year_dropper': '2nd Year Dropper',
            'other': 'Other',
        }
        return ACADEMIC_STATUS_DISPLAY.get(self.academic_status, self.academic_status)
    
    def get_target_examination_display(self):
        """Get display value for target examination"""
        TARGET_EXAM_DISPLAY = {
            'jee_2027': 'JEE 2027',
            'jee_2028': 'JEE 2028',
            'neet_2027': 'NEET 2027',
            'neet_2028': 'NEET 2028',
            'other': 'Other',
        }
        return TARGET_EXAM_DISPLAY.get(self.target_examination, self.target_examination)
    
    def get_coaching_name_display(self):
        """Get display value for coaching name"""
        COACHING_DISPLAY = {
            'physicswallah': 'PhysicsWallah',
            'resonance': 'Resonance',
            'allen': 'Allen',
            'akash': 'Akash',
            'unacademy': 'Unacademy',
        }
        return COACHING_DISPLAY.get(self.coaching_name, 'Not specified')
    
    def get_coaching_batch_display(self):
        """Get display value for coaching batch"""
        BATCH_DISPLAY = {
            'morning': 'Morning Batch',
            'evening': 'Evening Batch',
        }
        return BATCH_DISPLAY.get(self.coaching_batch, 'Not specified')
    
    def is_profile_complete(self):
        """Check if all required fields are filled"""
        required_fields = [
            self.first_name,
            self.last_name,
            self.contact_no,
            self.academic_status,
            self.target_examination,
        ]

        if not all(required_fields):
            return False
        
        if self.academic_status == 'other' and not self.years_dropped:
            return False
        
        return True

# ============================================================
# SUBJECT, CHAPTER & PROGRESS MODELS (Add this after UserProfile)
# ============================================================

class Subject(models.Model):
    """
    Subject model - Static master data for JEE/NEET subjects
    """
    EXAM_TYPE_CHOICES = [
        ('JEE', 'JEE'),
        ('NEET', 'NEET'),
        ('BOTH', 'Both'),
    ]
    
    name = models.CharField(
        max_length=50,
        verbose_name=_('Subject Name')
    )
    
    exam_type = models.CharField(
        max_length=10,
        choices=EXAM_TYPE_CHOICES,
        verbose_name=_('Exam Type')
    )
    
    icon = models.CharField(
        max_length=20,
        blank=True,
        verbose_name=_('Icon')
    )
    
    display_order = models.IntegerField(
        default=0,
        verbose_name=_('Display Order')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_subject'
        verbose_name = _('Subject')
        verbose_name_plural = _('Subjects')
        ordering = ['display_order', 'name']
    
    def __str__(self):
        return self.name


class Chapter(models.Model):
    """
    Chapter model - Static master data for all chapters
    """
    DIFFICULTY_CHOICES = [
        ('Easy', 'Easy'),
        ('Medium', 'Medium'),
        ('Hard', 'Hard'),
    ]
    
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='chapters',
        verbose_name=_('Subject')
    )
    
    name = models.CharField(
        max_length=100,
        verbose_name=_('Chapter Name')
    )
    
    display_order = models.IntegerField(
        default=0,
        verbose_name=_('Display Order')
    )
    
    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default='Medium',
        verbose_name=_('Difficulty')
    )
    
    weightage_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        verbose_name=_('Weightage (%)')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_chapter'
        verbose_name = _('Chapter')
        verbose_name_plural = _('Chapters')
        ordering = ['subject__display_order', 'display_order']
    
    def __str__(self):
        return f"{self.subject.name} - {self.name}"


class UserChapterProgress(models.Model):
    """
    User Chapter Progress - Tracks each user's progress per chapter
    """
    STATUS_CHOICES = [
        ('Not_Started', 'Not Started'),
        ('Partial', 'Partial'),
        ('Completed', 'Completed'),
    ]
    
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='chapter_progress',
        verbose_name=_('User')
    )
    
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.CASCADE,
        verbose_name=_('Chapter')
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Not_Started',
        verbose_name=_('Status')
    )
    
    completed_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name=_('Completed At')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_user_chapter_progress'
        verbose_name = _('User Chapter Progress')
        verbose_name_plural = _('User Chapter Progress')
        ordering = ['user', 'chapter__subject__display_order', 'chapter__display_order']
        unique_together = ['user', 'chapter']
    
    def __str__(self):
        return f"{self.user.email} - {self.chapter.name}: {self.status}"
    
    def save(self, *args, **kwargs):
        """Override save to auto-set completed_at when status changes to Completed"""
        if self.status == 'Completed' and not self.completed_at:
            self.completed_at = timezone.now()
        elif self.status != 'Completed':
            self.completed_at = None
        super().save(*args, **kwargs)