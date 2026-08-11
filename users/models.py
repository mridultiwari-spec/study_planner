from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from datetime import date, timedelta



class CustomUserManager(BaseUserManager):
    
    def create_user(self, email, password=None, **extra_fields):
        
        if not email:
            raise ValueError(_('The Email field must be set'))
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        
        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    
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
    
    # FIXED: Added "Other" option
    COACHING_CHOICES = [
        ('physicswallah', 'PhysicsWallah'),
        ('resonance', 'Resonance'),
        ('allen', 'Allen'),
        ('akash', 'Akash'),
        ('unacademy', 'Unacademy'),
        ('other_coaching', 'Other'),
    ]
    
    coaching_name = models.CharField(
        max_length=50,
        choices=COACHING_CHOICES,
        blank=True,
        null=True,
        verbose_name=_('Coaching Name')
    )
    
    coaching_batch = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_('Coaching Batch'),
        help_text='Batch timing like "7:00 AM – 12:00 PM (5 hours)"'
    )
    
    coaching_schedule_image = models.ImageField(
        upload_to='coaching_schedules/',
        blank=True,
        null=True,
        verbose_name=_('Coaching Schedule Image')
    )
    
    study_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=4.0,
        blank=True,
        null=True,
        verbose_name=_('Study Hours per Day'),
        help_text='Enter hours between 1 and 24'
    )
    
    weekday_study_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=4.0,
        verbose_name=_('Weekday Study Hours per Day'),
        help_text='Enter hours between 1 and 24 for weekdays'
    )
    
    weekend_study_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=8.0,
        verbose_name=_('Weekend Study Hours per Day'),
        help_text='Enter hours between 1 and 24 for weekends'
    )

    same_target_everyday = models.BooleanField(
        default=False,
        verbose_name=_('Same target every day'),
        help_text='If checked, weekends will use weekday hours'
    )
    
    preferred_morning = models.BooleanField(
        default=False,
        verbose_name=_('Morning (5 AM – 11 AM)')
    )

    preferred_midday = models.BooleanField(
        default=False,
        verbose_name=_('Midday (11 AM – 4 PM)')
    )

    preferred_evening = models.BooleanField(
        default=False,
        verbose_name=_('Evening (4 PM – 9 PM)')
    )

    preferred_night = models.BooleanField(
        default=False,
        verbose_name=_('Night (9 PM – 4 AM)')
    )

    current_streak = models.IntegerField(
        default=0,
        help_text="Current consecutive days with at least 1 completed task (allows 2-day gap)"
    )
    longest_streak = models.IntegerField(
        default=0,
        help_text="Longest consecutive days with at least 1 completed task"
    )
    last_study_date = models.DateField(
        null=True,
        blank=True,
        help_text="Last date the user completed at least 1 task"
    )
    streak_updated_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last time streak was updated"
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
            '3rd_year_dropper': '3rd Year Dropper',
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
            'other_coaching': 'Other',
        }
        return COACHING_DISPLAY.get(self.coaching_name, 'Not specified')
    
    def get_coaching_batch_display(self):
        """Get display value for coaching batch"""
        return self.coaching_batch or 'Not specified'
    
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

 
    revision_count = models.IntegerField(
        default=0,
        verbose_name=_('Revisions Completed'),
        help_text="How many of the 5 spaced-repetition revisions are done (0-5)"
    )
    last_revision_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_('Last Revision Date'),
        help_text="Date the most recent revision for this chapter was completed"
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

class ChapterSubTopic(models.Model):
    """
    Pre-defined sub-topics for each chapter.
    This ensures consistent topic coverage across all plan generations.
    """
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.CASCADE,
        related_name='sub_topics',
        verbose_name=_('Chapter')
    )
    
    name = models.CharField(
        max_length=200,
        verbose_name=_('Sub-Topic Name')
    )
    
    description = models.TextField(
        blank=True,
        verbose_name=_('Description')
    )
    
    order = models.IntegerField(
        default=0,
        verbose_name=_('Display Order')
    )
    
    estimated_hours = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=0.5,
        verbose_name=_('Estimated Hours'),
        help_text='Average time required to complete this sub-topic'
    )
    
    difficulty = models.CharField(
        max_length=20,
        choices=Chapter.DIFFICULTY_CHOICES,
        default='Medium',
        verbose_name=_('Difficulty')
    )
    
    prerequisites = models.ManyToManyField(
        'self',
        symmetrical=False,
        blank=True,
        verbose_name=_('Prerequisites'),
        help_text='Sub-topics that must be completed before this one'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_chapter_subtopic'
        verbose_name = _('Chapter Sub-Topic')
        verbose_name_plural = _('Chapter Sub-Topics')
        ordering = ['chapter', 'order']
        unique_together = ['chapter', 'name']
    
    def __str__(self):
        return f"{self.chapter.name} - {self.name}"


class UserSubTopicProgress(models.Model):
    """
    Tracks which sub-topics a user has completed.
    This prevents duplicate tasks and ensures continuity.
    """
    STATUS_CHOICES = [
        ('NOT_STARTED', 'Not Started'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('SKIPPED', 'Skipped'),
    ]
    
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='subtopic_progress',
        verbose_name=_('User')
    )
    
    sub_topic = models.ForeignKey(
        ChapterSubTopic,
        on_delete=models.CASCADE,
        verbose_name=_('Sub-Topic')
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='NOT_STARTED',
        verbose_name=_('Status')
    )
    
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Completed At')
    )
    
    last_studied_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('Last Studied At')
    )
    
    notes = models.TextField(
        blank=True,
        verbose_name=_('Notes')
    )
    
    class Meta:
        db_table = 'users_user_subtopic_progress'
        verbose_name = _('User Sub-Topic Progress')
        verbose_name_plural = _('User Sub-Topic Progress')
        ordering = ['user', 'sub_topic__chapter', 'sub_topic__order']
        unique_together = ['user', 'sub_topic']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['user', 'sub_topic']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.sub_topic.name}: {self.status}"
    
    def mark_completed(self):
        """Mark this sub-topic as completed"""
        self.status = 'COMPLETED'
        self.completed_at = timezone.now()
        self.save()
    
    def mark_in_progress(self):
        """Mark this sub-topic as in progress"""
        self.status = 'IN_PROGRESS'
        self.save()


class DailyHistory(models.Model):
    """
    Archives daily tasks history as JSON for easy retrieval.
    One record per user per day.
    """
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='daily_history'
    )
    entry_date = models.DateField(
        default=date.today,
        help_text="Date for which this history is stored"
    )
    data = models.JSONField(
        default=dict,
        help_text="JSON containing all daily tasks, mood, completion status"
    )
    mood = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text="Mood of the day (for quick filtering)"
    )
    
    total_tasks = models.IntegerField(
        default=0,
        help_text="Total tasks for the day"
    )
    
    completed_tasks = models.IntegerField(
        default=0,
        help_text="Number of tasks completed"
    )
    
    completion_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Daily completion percentage"
    )
    
    total_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Total study hours for the day"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_daily_history'
        verbose_name = _('Daily History')
        verbose_name_plural = _('Daily Histories')
        unique_together = ['user', 'entry_date']
        ordering = ['-entry_date']
        indexes = [
            models.Index(fields=['user', 'entry_date']),
            models.Index(fields=['user', 'completion_percentage']),
        ]
    
    def __str__(self):
        return f"{self.user.full_name} - {self.entry_date} ({self.completion_percentage}%)"

class MoodChoices(models.TextChoices):
    ENERGETIC = 'ENERGETIC', 'Energetic'
    CONFIDENT = 'CONFIDENT', 'Confident'
    HAPPY = 'HAPPY', 'Happy'
    FOCUSED = 'FOCUSED', 'Focused'
    MOTIVATED = 'MOTIVATED', 'Motivated'
    NEUTRAL = 'NEUTRAL', 'Neutral'
    TIRED = 'TIRED', 'Tired'
    STRESSED = 'STRESSED', 'Stressed'
    ANXIOUS = 'ANXIOUS', 'Anxious'
    BURNT_OUT = 'BURNT_OUT', 'Burnt Out'
    LAZY = 'LAZY', 'Lazy'
    SAD = 'SAD', 'Sad'


class PlanStatusChoices(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    ACTIVE = 'ACTIVE', 'Active'
    COMPLETED = 'COMPLETED', 'Completed'
    ARCHIVED = 'ARCHIVED', 'Archived'


class TaskStatusChoices(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
    COMPLETED = 'COMPLETED', 'Completed'
    OVERDUE = 'OVERDUE', 'Overdue'


class BacklogPriorityChoices(models.TextChoices):
    HIGH = 'HIGH', 'High'
    MEDIUM = 'MEDIUM', 'Medium'
    LOW = 'LOW', 'Low'


class BacklogStatusChoices(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
    RESOLVED = 'RESOLVED', 'Resolved'
    SKIPPED = 'SKIPPED', 'Skipped'


class RevisionStatusChoices(models.TextChoices):
   
    PENDING = 'PENDING', 'Pending'
    DUE = 'DUE', 'Due'
    COMPLETED = 'COMPLETED', 'Completed'
    CANCELLED = 'CANCELLED', 'Cancelled'


class Plan(models.Model):
    """
    Study Plan for a specific date.
    One plan per user per date.
    """
    
    user = models.ForeignKey(
        UserProfile, 
        on_delete=models.CASCADE,
        related_name='plans'
    )
    
    plan_date = models.DateField(
        default=date.today,
        help_text="Date for which this plan is created"
    )
    
    mood_at_creation = models.CharField(
        max_length=20,
        choices=MoodChoices.choices,
        null=True,
        blank=True,
        help_text="User's mood when creating the plan"
    )
    energy_level = models.IntegerField(
        choices=[(1, 'Very Low'), (2, 'Low'), (3, 'Medium'), (4, 'High'), (5, 'Very High')],
        null=True,
        blank=True,
        help_text="Energy level from 1-5"
    )
    mood_updated = models.BooleanField(
        default=False,
        help_text="Whether mood was updated after initial creation"
    )
    
    name = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        help_text="Plan name/description"
    )
    total_study_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Total study hours for this plan"
    )
    completed_study_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=0,
        null=True,
        blank=True,
        help_text="Hours already completed"
    )
    remaining_study_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Hours remaining to complete"
    )
    
    status = models.CharField(
        max_length=20,
        choices=PlanStatusChoices.choices,
        default=PlanStatusChoices.PENDING,
        help_text="Current status of the plan"
    )
    
    regeneration_count = models.IntegerField(
        default=0,
        help_text="Number of times this plan was regenerated"
    )
    previous_plan = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='regenerated_plans',
        help_text="Reference to the plan before regeneration"
    )
    original_plan = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='derived_plans',
        help_text="Reference to the very first plan"
    )
    GENERATION_STATUS_CHOICES = [
        ('IDLE', 'Idle'),
        ('GENERATING', 'Generating'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
 
    generation_status = models.CharField(
        max_length=20,
        choices=GENERATION_STATUS_CHOICES,
        default='IDLE',
        help_text="Background AI generation status for this plan's current cycle"
    )
    generation_started_at = models.DateTimeField(
        null=True, blank=True,
        help_text="When the background Gemini generation was kicked off"
    )
    generation_completed_at = models.DateTimeField(
        null=True, blank=True,
        help_text="When the background generation finished (success or failure)"
    )
    generation_error = models.TextField(
        blank=True, null=True,
        help_text="Error message if generation_status is FAILED"
    )
    notified = models.BooleanField(
        default=True,
        help_text=(
            "Whether the 'plan is ready' toast has already been shown for "
            "this generation cycle. Defaults to True so existing rows "
            "aren't retroactively treated as 'unseen' after migrating - "
            "the code explicitly sets this to False right when a new "
            "generation is kicked off."
        )
    )
    
    ai_generated = models.BooleanField(
        default=False,
        help_text="Whether this plan was generated by AI"
    )
    ai_prompt_used = models.TextField(
        null=True,
        blank=True,
        help_text="The AI prompt that was used to generate this plan"
    )
    ai_response = models.JSONField(
        null=True,
        blank=True,
        help_text="Raw AI response data"
    )

    PLAN_TYPE_CHOICES = [
        ('REGULAR', 'Regular Study'),
        ('NON_STUDY', 'Non-Study Day'),
        ('MOCK_TEST', 'Mock Test'),
        ('CUSTOM', 'Custom Day'),
    ]
    
    plan_type = models.CharField(
        max_length=20,
        choices=PLAN_TYPE_CHOICES,
        default='REGULAR',
        help_text="Type of plan for this day"
    )
    
    non_study_reason = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Reason for non-study day"
    )
    
    mock_test_subject = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Subject for mock test"
    )
    mock_test_duration = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Duration of mock test in hours"
    )
    mock_test_score = models.IntegerField(
        null=True,
        blank=True,
        help_text="Mock test score"
    )
    
    custom_title = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="Custom title for the day"
    )
    custom_description = models.TextField(
        blank=True,
        null=True,
        help_text="Custom description for the day"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_plan'
        verbose_name = _('Plan')
        verbose_name_plural = _('Plans')
        unique_together = ['user', 'plan_date']
        ordering = ['-plan_date', '-created_at']
        indexes = [
            models.Index(fields=['user', 'plan_date']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.user.full_name}'s Plan - {self.plan_date}"
    
    @property
    def completion_percentage(self):
        """Calculate completion percentage"""
        if self.total_study_hours and self.total_study_hours > 0:
            return round((self.completed_study_hours / self.total_study_hours) * 100, 2)
        return 0.0
    
    @property
    def is_full_plan(self):
        """Check if plan has all data populated"""
        return self.total_study_hours is not None
    
    @property
    def has_mood(self):
        """Check if mood data exists"""
        return self.mood_at_creation is not None and self.energy_level is not None


class Task(models.Model):
    """
    Individual tasks within a plan.
    """
    plan = models.ForeignKey(
        Plan,
        on_delete=models.CASCADE,
        related_name='tasks'
    )
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='tasks'
    )
    title = models.CharField(
        max_length=200,
        help_text="Task title"
    )
    description = models.TextField(
        blank=True,
        help_text="Detailed description of the task"
    )
    
    subject = models.CharField(
        max_length=100,
        help_text="Subject name"
    )
    chapter = models.CharField(
        max_length=100,
        blank=True,
        help_text="Chapter/topic name"
    )

    sub_topic_ids = models.JSONField(
        default=list,
        blank=True,
        help_text="List of sub-topic IDs covered in this task"
    )
    
    estimated_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        help_text="Estimated hours to complete"
    )
    actual_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Actual hours taken to complete"
    )
    
    status = models.CharField(
        max_length=20,
        choices=TaskStatusChoices.choices,
        default=TaskStatusChoices.PENDING
    )
    due_date = models.DateField(
        help_text="Date by which this task should be completed"
    )
    completed_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the task was marked completed"
    )
    
    order = models.IntegerField(
        default=0,
        help_text="Order in which tasks appear"
    )
    
    is_from_original_plan = models.BooleanField(
        default=True,
        help_text="Whether this task came from the original plan"
    )
    is_completed = models.BooleanField(
        default=False,
        help_text="Quick status for completed tasks"
    )
    is_preserved = models.BooleanField(
        default=False,
        help_text="Whether this task was preserved during regeneration"
    )
    
    ai_generated = models.BooleanField(
        default=False,
        help_text="Whether this task was generated by AI"
    )
    ai_recommendation = models.JSONField(
        null=True,
        blank=True,
        help_text="AI recommendations for this task"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_task'
        verbose_name = _('Task')
        verbose_name_plural = _('Tasks')
        ordering = ['order', 'due_date']
        indexes = [
            models.Index(fields=['plan', 'status']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['due_date']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.plan.plan_date}"
    
    def mark_completed(self, actual_hours=None):
        """Mark task as completed and update sub-topic progress"""
        self.status = TaskStatusChoices.COMPLETED
        self.is_completed = True
        self.completed_date = timezone.now()
        if actual_hours:
            self.actual_hours = actual_hours
        self.save()
        self.plan.completed_study_hours = (
            self.plan.completed_study_hours or 0
        ) + (actual_hours or self.estimated_hours)
        self.plan.remaining_study_hours = (
            self.plan.total_study_hours - self.plan.completed_study_hours
        )
        self.plan.save()
        for subtopic_id in self.sub_topic_ids:
            progress, created = UserSubTopicProgress.objects.get_or_create(
                user=self.user.user,
                sub_topic_id=subtopic_id,
                defaults={'status': 'COMPLETED', 'completed_at': timezone.now()}
            )
            if not created:
                progress.status = 'COMPLETED'
                progress.completed_at = timezone.now()
                progress.save()
        
        if self.sub_topic_ids:
            try:
                from django.db import models as db_models
                first_subtopic = ChapterSubTopic.objects.filter(
                    id=self.sub_topic_ids[0]
                ).first()
                if first_subtopic:
                    self._check_chapter_completion(first_subtopic.chapter)
            except Exception as e:
                print(f"Error checking chapter completion: {e}")
        try:
            from users.streak_utils import update_user_streak
            update_user_streak(self.user)
        except ImportError: 
            pass
        except Exception as e:
            print(f"Error updating streak: {e}")



    def _check_chapter_completion(self, chapter):
        """Check if all sub-topics of a chapter are completed"""
        all_subtopics = ChapterSubTopic.objects.filter(chapter=chapter)
        total_count = all_subtopics.count()
        
        if total_count == 0:
            return
        
        completed_count = UserSubTopicProgress.objects.filter(
            user=self.user.user,
            sub_topic__in=all_subtopics,
            status='COMPLETED'
        ).count()
        
        if completed_count == total_count:
            progress, created = UserChapterProgress.objects.get_or_create(
                user=self.user.user,
                chapter=chapter
            )
            progress.status = 'Completed'
            progress.completed_at = timezone.now()
            progress.save()
        elif completed_count > 0:
            progress, created = UserChapterProgress.objects.get_or_create(
                user=self.user.user,
                chapter=chapter
            )
            if progress.status != 'Completed':
                progress.status = 'Partial'
                progress.save()


class Backlog(models.Model):
    
    
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='backlogs'
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='backlog_references',
        help_text="Reference to the task that caused this backlog"
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='backlogs',
        help_text="Plan when this backlog was created"
    )
    
    title = models.CharField(
        max_length=200,
        help_text="Title of the backlog item"
    )
    description = models.TextField(
        blank=True,
        help_text="Detailed description"
    )
    
    subject = models.CharField(
        max_length=100,
        help_text="Subject name"
    )
    chapter = models.CharField(
        max_length=100,
        blank=True,
        help_text="Chapter/topic name"
    )
    
    priority = models.CharField(
        max_length=20,
        choices=BacklogPriorityChoices.choices,
        default=BacklogPriorityChoices.MEDIUM,
        help_text="Priority level"
    )
    status = models.CharField(
        max_length=20,
        choices=BacklogStatusChoices.choices,
        default=BacklogStatusChoices.PENDING
    )
    
    estimated_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        help_text="Estimated hours to resolve"
    )
    actual_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Actual hours taken to resolve"
    )
    
    created_date = models.DateField(auto_now_add=True)
    target_date = models.DateField(
        help_text="Date by which this backlog should be resolved"
    )
    resolved_date = models.DateField(
        null=True,
        blank=True,
        help_text="When this backlog was resolved"
    )
    
    reason = models.TextField(
        blank=True,
        help_text="Why this became a backlog item"
    )
    
    ai_suggestions = models.JSONField(
        null=True,
        blank=True,
        help_text="AI suggestions to resolve this backlog"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_backlog'
        verbose_name = _('Backlog')
        verbose_name_plural = _('Backlogs')
        ordering = ['-priority', 'target_date']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['user', 'priority']),
            models.Index(fields=['target_date']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.user.full_name}"
    
    def mark_resolved(self, actual_hours=None):
        """Mark backlog as resolved"""
        self.status = BacklogStatusChoices.RESOLVED
        self.resolved_date = date.today()
        if actual_hours:
            self.actual_hours = actual_hours
        self.save()


class ChapterRevision(models.Model):
    

    REVISION_OFFSETS = [1, 3, 7, 14, 30]
    REVISION_HOURS_FRACTION = 0.5
    REVISION_HOURS_MIN = 0.3
    REVISION_HOURS_MAX = 2.5

    REVISION_NAMES = {
    1: 'First Revision',
    2: 'Second Revision',
    3: 'Third Revision',
    4: 'Fourth Revision',
    5: 'Mastered',
    }
    HARD_RESET_INTERVAL_DAYS = 1
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='chapter_revisions',
        verbose_name=_('User')
    )
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.CASCADE,
        related_name='revisions',
        verbose_name=_('Chapter')
    )
    revision_number = models.IntegerField(
        verbose_name=_('Revision Number'),
        help_text="1 through 5, corresponding to Day+1/+3/+7/+14/+30"
    )
    scheduled_date = models.DateField(
        verbose_name=_('Scheduled Date'),
        help_text="Date this revision becomes due"
    )
    status = models.CharField(
        max_length=20,
        choices=RevisionStatusChoices.choices,
        default=RevisionStatusChoices.PENDING,
        verbose_name=_('Status')
    )
    estimated_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        verbose_name=_('Estimated Hours'),
        help_text="Flat 50% of the chapter's total estimated hours, clamped to a sane range"
    )
    completed_date = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Completed At')
    )
    difficulty_rating = models.CharField(
        max_length=10,
        choices=[('HARD', 'Hard'), ('MEDIUM', 'Medium'), ('EASY', 'Easy')],
        null=True,
        blank=True,
        verbose_name=_('Difficulty Rating'),
        help_text="User's post-completion recall rating. Drives the interval for the NEXT revision of this chapter."
    )
    rated_at = models.DateTimeField(
        null=True, blank=True,
        verbose_name=_('Rated At'),
        help_text="Timestamp when difficulty_rating was set - independent of updated_at, "
                   "which bumps on unrelated saves (e.g. mark_incomplete). Used by burnout "
                   "Signal 3's 7-day window so it isn't polluted by incidental row touches."
    )

    QUIZ_STATUS_CHOICES = [
        ('NOT_STARTED', 'Not Started'),
        ('GENERATING', 'Generating'),
        ('READY', 'Ready'),
        ('FAILED', 'Failed'),
    ]
    quiz_generation_status = models.CharField(
        max_length=20,
        choices=QUIZ_STATUS_CHOICES,
        default='NOT_STARTED',
        verbose_name=_('Quiz Generation Status'),
        help_text="Background generation status for this revision's 5 MCQ recall-check questions"
    )
    quiz_generation_error = models.TextField(
        blank=True, null=True,
        verbose_name=_('Quiz Generation Error')
    )
    quiz_score = models.IntegerField(
        null=True, blank=True,
        verbose_name=_('Quiz Score'),
        help_text="Correct answers out of 5, filled in once the quiz is submitted"
    )
    quiz_submitted_at = models.DateTimeField(
        null=True, blank=True,
        verbose_name=_('Quiz Submitted At')
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chapter_revision',
        verbose_name=_('Linked Task'),
        help_text="The Task created for this revision once it's included in a daily plan"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users_chapter_revision'
        verbose_name = _('Chapter Revision')
        verbose_name_plural = _('Chapter Revisions')
        unique_together = ['user', 'chapter', 'revision_number']
        ordering = ['scheduled_date', 'revision_number']
        indexes = [
            models.Index(fields=['user', 'status', 'scheduled_date']),
            models.Index(fields=['chapter', 'status']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.chapter.name} - Revision {self.revision_number}/5 ({self.status})"

    @property
    def display_name(self):
        """Human-readable name for revision_number, e.g. 'First Revision'."""
        return self.REVISION_NAMES.get(self.revision_number, f"Revision {self.revision_number}")

    def mark_completed(self):
        """Mark this revision completed and bump the chapter's counter."""
        self.status = RevisionStatusChoices.COMPLETED
        self.completed_date = timezone.now()
        self.save(update_fields=['status', 'completed_date', 'updated_at'])

        progress = UserChapterProgress.objects.filter(
            user=self.user, chapter=self.chapter
        ).first()
        if progress:
            progress.revision_count = min(5, progress.revision_count + 1)
            progress.last_revision_date = timezone.localtime().date()
            progress.save(update_fields=['revision_count', 'last_revision_date', 'updated_at'])

        _schedule_next_revision(self, self.completed_date.date())

    def mark_incomplete(self):
        """Reverse mark_completed() - used when a task gets un-toggled."""
        self.status = RevisionStatusChoices.DUE
        self.completed_date = None
        self.save(update_fields=['status', 'completed_date', 'updated_at'])

        progress = UserChapterProgress.objects.filter(
            user=self.user, chapter=self.chapter
        ).first()
        if progress and progress.revision_count > 0:
            progress.revision_count = max(0, progress.revision_count - 1)
            progress.save(update_fields=['revision_count', 'updated_at'])

        ChapterRevision.objects.filter(
            user=self.user, chapter=self.chapter,
            revision_number=self.revision_number + 1,
            status=RevisionStatusChoices.PENDING,
            task__isnull=True,
            difficulty_rating__isnull=True,
        ).delete()

class RevisionQuizQuestion(models.Model):

    OPTION_CHOICES = [('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')]

    revision = models.ForeignKey(
        ChapterRevision,
        on_delete=models.CASCADE,
        related_name='quiz_questions',
        verbose_name=_('Revision')
    )
    order = models.IntegerField(help_text="1 through 5")

    question_text = models.TextField(verbose_name=_('Question'))
    option_a = models.CharField(max_length=300)
    option_b = models.CharField(max_length=300)
    option_c = models.CharField(max_length=300)
    option_d = models.CharField(max_length=300)
    correct_option = models.CharField(max_length=1, choices=OPTION_CHOICES)
    explanation = models.TextField(
        blank=True,
        help_text="Short explanation shown after submission, right or wrong"
    )

    selected_option = models.CharField(
        max_length=1, choices=OPTION_CHOICES, null=True, blank=True,
        help_text="Filled in when the user submits the quiz"
    )
    is_correct = models.BooleanField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'users_revision_quiz_question'
        verbose_name = _('Revision Quiz Question')
        verbose_name_plural = _('Revision Quiz Questions')
        ordering = ['revision', 'order']
        unique_together = ['revision', 'order']

    def __str__(self):
        return f"Q{self.order} - {self.revision}"

    
class WeeklyLeaderboardCache(models.Model):
    
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='weekly_leaderboard_entries',
        verbose_name=_('User')
    )
    week_start = models.DateField(
        help_text="Start of the week (Sunday)"
    )
    week_end = models.DateField(
        help_text="End of the week (Saturday)"
    )
    
    avg_completion = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Average daily completion percentage"
    )
    weekly_streak = models.IntegerField(
        default=0,
        help_text="Consecutive days studied this week"
    )
    total_tasks = models.IntegerField(
        default=0,
        help_text="Total tasks completed this week"
    )
    total_hours = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=0,
        help_text="Total hours studied this week"
    )
    consistency = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Days studied / Days active this week"
    )
    perfect_days = models.IntegerField(
        default=0,
        help_text="Days with 100% completion"
    )
    
    
    raw_score = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=0,
        help_text="Raw weighted score"
    )
    normalized_score = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=0,
        help_text="Score normalized to 0-100"
    )
    final_score = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Final performance score"
    )
    rank = models.IntegerField(
        default=0,
        help_text="Current rank position"
    )
    
    
    calculated_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this entry was calculated"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this entry is current"
    )
    last_updated = models.DateTimeField(
        auto_now=True,
        help_text="Last time this entry was updated"
    )
    
    class Meta:
        db_table = 'users_weekly_leaderboard_cache'
        verbose_name = _('Weekly Leaderboard Cache')
        verbose_name_plural = _('Weekly Leaderboard Caches')
        ordering = ['rank']
        indexes = [
            models.Index(fields=['week_start', 'rank']),
            models.Index(fields=['week_start', 'final_score']),
            models.Index(fields=['user', 'week_start']),
            models.Index(fields=['is_active']),
        ]
        unique_together = ['user', 'week_start']
    
    def __str__(self):
        return f"{self.user.full_name} - Week {self.week_start} - Rank #{self.rank}"

from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=Task)
def update_leaderboard_on_task_completion(sender, instance, created, **kwargs):
   
    if instance.is_completed:
        try:
            from django.db import transaction
            
            from users.views import (
                get_effective_today,
                get_week_start_for_leaderboard,
                update_leaderboard_for_user
            )
            
            effective_today = get_effective_today()
            week_start = get_week_start_for_leaderboard(effective_today)
            
            with transaction.atomic():
                update_leaderboard_for_user(instance.user, week_start)
        except Exception as e:
            print(f"Leaderboard signal error: {e}")
def _compute_revision_hours(chapter):
    
    chapter_total_hours = ChapterSubTopic.objects.filter(
        chapter=chapter
    ).aggregate(total=models.Sum('estimated_hours'))['total']
    chapter_total_hours = float(chapter_total_hours or 0)

    revision_hours = chapter_total_hours * ChapterRevision.REVISION_HOURS_FRACTION
    revision_hours = max(
        ChapterRevision.REVISION_HOURS_MIN,
        min(ChapterRevision.REVISION_HOURS_MAX, revision_hours)
    )
    return round(revision_hours, 1)

def _find_next_available_revision_slot(user, candidate_date, exclude_dates=None, max_per_day=1):
    
    exclude_dates = exclude_dates or set()
    while (
        candidate_date in exclude_dates
        or ChapterRevision.objects.filter(
            user=user,
            scheduled_date=candidate_date,
            status__in=[RevisionStatusChoices.PENDING, RevisionStatusChoices.DUE],
        ).count() >= max_per_day
    ):
        candidate_date += timedelta(days=1)
    return candidate_date

def _schedule_next_revision(revision, completion_date):
    
    if revision.revision_number >= 5:
        return None

    next_number = revision.revision_number + 1

    already_exists = ChapterRevision.objects.filter(
        user=revision.user, chapter=revision.chapter, revision_number=next_number
    ).exists()
    if already_exists:
        return None

    gap_days = ChapterRevision.REVISION_OFFSETS[revision.revision_number]
    candidate = completion_date + timedelta(days=gap_days)
    candidate = _find_next_available_revision_slot(revision.user, candidate)

    return ChapterRevision.objects.create(
        user=revision.user,
        chapter=revision.chapter,
        revision_number=next_number,
        scheduled_date=candidate,
        estimated_hours=_compute_revision_hours(revision.chapter),
        status=RevisionStatusChoices.PENDING,
    )

def _cascade_adjust_subsequent_revisions(revision, effective_today):
   
    later = ChapterRevision.objects.filter(
        user=revision.user,
        chapter=revision.chapter,
        revision_number__gt=revision.revision_number,
        status=RevisionStatusChoices.PENDING,
    ).order_by('revision_number')

    cursor_date = revision.scheduled_date
    for nxt in later:
        if nxt.scheduled_date <= cursor_date:
            new_date = _find_next_available_revision_slot(
                nxt.user, cursor_date + timedelta(days=1)
            )
            nxt.scheduled_date = new_date
            nxt.save(update_fields=['scheduled_date', 'updated_at'])
            cursor_date = new_date
        else:
            cursor_date = nxt.scheduled_date


def _apply_revision_rating(revision, rating, effective_today):
    
    revision.difficulty_rating = rating
    revision.rated_at = timezone.now()
    revision.save(update_fields=['difficulty_rating', 'rated_at', 'updated_at'])

    next_revision = ChapterRevision.objects.filter(
        user=revision.user,
        chapter=revision.chapter,
        revision_number=revision.revision_number + 1,
        status=RevisionStatusChoices.PENDING,
    ).first()

    if not next_revision:
        return None

    if rating == 'MEDIUM':
        return next_revision

    if rating == 'HARD':
        new_interval = ChapterRevision.HARD_RESET_INTERVAL_DAYS
    else:
        original_interval = (next_revision.scheduled_date - revision.scheduled_date).days
        original_interval = max(original_interval, 1)
        new_interval = original_interval * 2

    candidate_date = effective_today + timedelta(days=new_interval)
    new_date = _find_next_available_revision_slot(revision.user, candidate_date)

    next_revision.scheduled_date = new_date
    next_revision.save(update_fields=['scheduled_date', 'updated_at'])

    _cascade_adjust_subsequent_revisions(next_revision, effective_today)

    return next_revision


def _get_next_upcoming_revision(user, today, exclude_chapter_ids=None):
   
    qs = ChapterRevision.objects.filter(
        user=user,
        status=RevisionStatusChoices.PENDING,
        scheduled_date__gt=today,
    )
    if exclude_chapter_ids:
        qs = qs.exclude(chapter_id__in=exclude_chapter_ids)
    return (
        qs.select_related('chapter', 'chapter__subject')
        .order_by('scheduled_date', 'revision_number')
        .first()
    )


def _get_chapters_revised_today(user, today):
    
    return set(
        ChapterRevision.objects.filter(
            user=user,
            status=RevisionStatusChoices.COMPLETED,
            completed_date__date=today,
        ).values_list('chapter_id', flat=True)
    )

@receiver(post_save, sender=UserChapterProgress)
def manage_chapter_revisions(sender, instance, created, **kwargs):
    try:
        if instance.status == 'Completed':
            already_scheduled = ChapterRevision.objects.filter(
                user=instance.user, chapter=instance.chapter
            ).exists()
            if already_scheduled:
                return

            chapter_total_hours = ChapterSubTopic.objects.filter(
                chapter=instance.chapter
            ).aggregate(total=models.Sum('estimated_hours'))['total']
            chapter_total_hours = float(chapter_total_hours or 0)

            revision_hours = chapter_total_hours * ChapterRevision.REVISION_HOURS_FRACTION
            revision_hours = max(
                ChapterRevision.REVISION_HOURS_MIN,
                min(ChapterRevision.REVISION_HOURS_MAX, revision_hours)
            )
            revision_hours = round(revision_hours, 1)

            completion_date = (
                instance.completed_at.date() if instance.completed_at
                else timezone.localtime().date()
            )

            candidate = completion_date + timedelta(days=ChapterRevision.REVISION_OFFSETS[0])
            candidate = _find_next_available_revision_slot(instance.user, candidate)

            ChapterRevision.objects.create(
                user=instance.user,
                chapter=instance.chapter,
                revision_number=1,
                scheduled_date=candidate,
                estimated_hours=revision_hours,
                status=RevisionStatusChoices.PENDING,
            )
        else:
            ChapterRevision.objects.filter(
                user=instance.user,
                chapter=instance.chapter,
                status__in=[RevisionStatusChoices.PENDING, RevisionStatusChoices.DUE],
            ).update(status=RevisionStatusChoices.CANCELLED)
    except Exception as e:
        print(f"Chapter revision scheduling error: {e}")


class BurnoutSignalSnapshot(models.Model):
    user = models.ForeignKey(
        UserProfile, on_delete=models.CASCADE, related_name='burnout_snapshots'
    )
    date = models.DateField()

    signal_1_drained_streak = models.BooleanField(default=False)
    signal_2_low_completion_streak = models.BooleanField(default=False)
    signal_3_hard_rating_spike = models.BooleanField(default=False)

    drained_streak_days = models.IntegerField(default=0)
    low_completion_streak_days = models.IntegerField(default=0)
    hard_rating_percent_7d = models.DecimalField(
        max_digits=5, decimal_places=1, null=True, blank=True
    )
    hard_rating_sample_size_7d = models.IntegerField(default=0)

    active_signal_count = models.IntegerField(default=0)
    tier = models.IntegerField(default=0, help_text="0=none, 1=Watch, 2=Soft Touch, 3=Recovery Suggested")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'users_burnout_signal_snapshot'
        unique_together = ['user', 'date']
        ordering = ['-date']
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['user', 'tier']),
        ]

    def __str__(self):
        return f"{self.user.full_name} - {self.date} - Tier {self.tier}"


class RecoveryWeekState(models.Model):
   
    STATUS_CHOICES = [
        ('OFFERED', 'Offered'),
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'),
        ('DECLINED', 'Declined'),
    ]
    EXIT_REASON_CHOICES = [
        ('DAYS_COMPLETED', '7 Days Completed'),
        ('STEADY_STREAK', '3 Consecutive Steady Check-ins'),
        ('MANUAL', 'Manually Ended'),
    ]

    user = models.ForeignKey(
        UserProfile, on_delete=models.CASCADE, related_name='recovery_weeks'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OFFERED')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    exit_reason = models.CharField(
        max_length=20, choices=EXIT_REASON_CHOICES, null=True, blank=True
    )
    offered_at = models.DateTimeField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users_recovery_week_state'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
        ]

    def __str__(self):
        return f"{self.user.full_name} - {self.status} ({self.start_date or '-'})"

    CUTOVER_HOUR = 4
    @property
    def day_number(self):
        """1-indexed day count for 'Recovery Week · Day N of 7' UI."""
        if self.status != 'ACTIVE' or not self.start_date:
            return None
        now = timezone.localtime()
        cutover = now.replace(hour=4, minute=0, second=0, microsecond=0)
        today = (now - timedelta(days=1)).date() if now < cutover else now.date()
        return min(7, (today - self.start_date).days + 1)


class TierNotificationLog(models.Model):
    
    RESPONSE_CHOICES = [
        ('ACCEPTED', 'Accepted'),
        ('DISMISSED', 'Dismissed'),
    ]

    user = models.ForeignKey(
        UserProfile, on_delete=models.CASCADE, related_name='tier_notifications'
    )
    tier = models.IntegerField()
    shown_at = models.DateTimeField(auto_now_add=True)
    dismissed_at = models.DateTimeField(null=True, blank=True)
    response = models.CharField(max_length=20, choices=RESPONSE_CHOICES, null=True, blank=True)
    resolved = models.BooleanField(default=False)

    class Meta:
        db_table = 'users_tier_notification_log'
        ordering = ['-shown_at']
        indexes = [
            models.Index(fields=['user', 'resolved']),
        ]

    def __str__(self):
        return f"{self.user.full_name} - Tier {self.tier} - {'resolved' if self.resolved else 'pending'}"