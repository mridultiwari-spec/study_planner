# users/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from .models import (
    CustomUser, UserProfile, Subject, Chapter, UserChapterProgress,
    ChapterSubTopic, UserSubTopicProgress, DailyHistory,
    Plan, Task, Backlog, MoodChoices, PlanStatusChoices,
    TaskStatusChoices, BacklogPriorityChoices, BacklogStatusChoices
)


# ============================================================
# CUSTOM USER ADMIN
# ============================================================

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """
    Custom User Admin Configuration
    """
    list_display = (
        'email',
        'first_name',
        'last_name',
        'is_active',
        'is_staff',
        'is_email_verified',
        'date_joined',
        'last_login'
    )
    
    list_filter = (
        'is_active',
        'is_staff',
        'is_superuser',
        'is_email_verified',
        'date_joined'
    )
    
    search_fields = (
        'email',
        'first_name',
        'last_name',
        'phone'
    )
    
    ordering = ('-date_joined',)

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Personal Info'), {
            'fields': (
                'first_name',
                'last_name',
                'phone',
                'is_email_verified'
            )
        }),
        (_('Permissions'), {
            'fields': (
                'is_active',
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions'
            ),
        }),
        (_('Important Dates'), {
            'fields': (
                'last_login',
                'date_joined'
            )
        }),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email',
                'password1',
                'password2',
                'first_name',
                'last_name',
                'phone',
                'is_active',
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions'
            ),
        }),
    )
    
    readonly_fields = (
        'date_joined',
        'last_login'
    )


# ============================================================
# USER PROFILE ADMIN
# ============================================================

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """
    User Profile Admin Configuration
    """
    list_display = (
        'id',
        'user',
        'full_name',
        'contact_no',
        'target_examination',
        'academic_status',
        'study_hours',
        'has_coaching',
        'has_profile_image',
        'created_at'
    )
    
    list_filter = (
        'academic_status',
        'target_examination',
        'has_coaching',
        'created_at',
        'updated_at'
    )
    
    search_fields = (
        'user__email',
        'first_name',
        'last_name',
        'contact_no',
        'target_examination',
        'coaching_name'
    )
    
    readonly_fields = (
        'created_at',
        'updated_at'
    )
    
    fieldsets = (
        (_('User Information'), {
            'fields': ('user',)
        }),
        (_('Personal Details'), {
            'fields': (
                'first_name',
                'last_name',
                'contact_no',
                'image'
            )
        }),
        (_('Academic Details'), {
            'fields': (
                'target_examination',
                'academic_status',
                'years_dropped',
                'expected_exam_date'
            )
        }),
        (_('Coaching Details'), {
            'fields': (
                'has_coaching',
                'coaching_name',
                'coaching_batch',
                'coaching_schedule_image'
            )
        }),
        (_('Study Preferences'), {
            'fields': (
                'study_hours',
            )
        }),
        (_('Timestamps'), {
            'fields': (
                'created_at',
                'updated_at'
            )
        }),
    )
    
    def full_name(self, obj):
        """Display full name in admin list"""
        return f"{obj.first_name} {obj.last_name}"
    full_name.short_description = 'Full Name'
    
    def has_profile_image(self, obj):
        """Check if profile has an image"""
        return bool(obj.image)
    has_profile_image.boolean = True
    has_profile_image.short_description = 'Has Image'


# ============================================================
# SUBJECT ADMIN
# ============================================================

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    """
    Subject Admin Configuration
    """
    list_display = ['id', 'name', 'exam_type', 'icon', 'display_order', 'created_at']
    list_filter = ['exam_type']
    search_fields = ['name']
    ordering = ['display_order']
    readonly_fields = ['created_at', 'updated_at']


# ============================================================
# CHAPTER ADMIN
# ============================================================

@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    """
    Chapter Admin Configuration
    """
    list_display = ['id', 'name', 'subject', 'difficulty', 'weightage_percent', 'display_order', 'created_at']
    list_filter = ['subject', 'difficulty']
    search_fields = ['name', 'subject__name']
    ordering = ['subject__display_order', 'display_order']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Chapter Information', {
            'fields': ('subject', 'name', 'display_order')
        }),
        ('Difficulty & Weightage', {
            'fields': ('difficulty', 'weightage_percent')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# ============================================================
# CHAPTER SUB-TOPIC ADMIN
# ============================================================

@admin.register(ChapterSubTopic)
class ChapterSubTopicAdmin(admin.ModelAdmin):
    """
    Chapter Sub-Topic Admin Configuration
    """
    list_display = ['id', 'name', 'chapter', 'order', 'difficulty', 'estimated_hours', 'created_at']
    list_filter = ['chapter__subject', 'difficulty', 'chapter']
    search_fields = ['name', 'chapter__name', 'chapter__subject__name']
    ordering = ['chapter', 'order']
    readonly_fields = ['created_at', 'updated_at']
    filter_horizontal = ['prerequisites']
    
    fieldsets = (
        ('Sub-Topic Information', {
            'fields': ('chapter', 'name', 'description', 'order')
        }),
        ('Difficulty & Time', {
            'fields': ('difficulty', 'estimated_hours')
        }),
        ('Prerequisites', {
            'fields': ('prerequisites',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# ============================================================
# USER CHAPTER PROGRESS ADMIN
# ============================================================

@admin.register(UserChapterProgress)
class UserChapterProgressAdmin(admin.ModelAdmin):
    """
    User Chapter Progress Admin Configuration
    """
    list_display = ['id', 'user', 'chapter', 'status', 'completed_at', 'updated_at']
    list_filter = ['status', 'chapter__subject']
    search_fields = ['user__email', 'chapter__name']
    ordering = ['-updated_at']
    raw_id_fields = ['user', 'chapter']
    readonly_fields = ['created_at', 'updated_at', 'completed_at']
    
    fieldsets = (
        ('User & Chapter', {
            'fields': ('user', 'chapter')
        }),
        ('Progress', {
            'fields': ('status', 'completed_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# ============================================================
# USER SUB-TOPIC PROGRESS ADMIN (FIXED)
# ============================================================

@admin.register(UserSubTopicProgress)
class UserSubTopicProgressAdmin(admin.ModelAdmin):
    """
    User Sub-Topic Progress Admin Configuration
    """
    list_display = ['id', 'user', 'sub_topic', 'status', 'completed_at', 'last_studied_at']
    list_filter = ['status', 'sub_topic__chapter__subject']
    search_fields = ['user__email', 'sub_topic__name', 'sub_topic__chapter__name']
    ordering = ['-last_studied_at']
    raw_id_fields = ['user', 'sub_topic']
    # ✅ FIXED: Only use fields that exist in the model
    readonly_fields = ['completed_at', 'last_studied_at']
    
    fieldsets = (
        ('User & Sub-Topic', {
            'fields': ('user', 'sub_topic')
        }),
        ('Progress', {
            'fields': ('status', 'completed_at', 'notes')
        }),
        ('Timestamps', {
            'fields': ('last_studied_at',),
            'classes': ('collapse',)
        }),
    )


# ============================================================
# DAILY HISTORY ADMIN
# ============================================================

@admin.register(DailyHistory)
class DailyHistoryAdmin(admin.ModelAdmin):
    """
    Daily History Admin Configuration
    """
    list_display = ['id', 'user', 'entry_date', 'mood', 'total_tasks', 'completed_tasks', 
                    'completion_percentage', 'total_hours', 'created_at']
    list_filter = ['entry_date', 'mood']
    search_fields = ['user__user__email', 'user__first_name', 'user__last_name']
    ordering = ['-entry_date']
    readonly_fields = ['created_at', 'updated_at', 'data']
    
    fieldsets = (
        ('User & Date', {
            'fields': ('user', 'entry_date')
        }),
        ('Summary', {
            'fields': ('mood', 'total_tasks', 'completed_tasks', 'completion_percentage', 'total_hours')
        }),
        ('Full Data (JSON)', {
            'fields': ('data',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# ============================================================
# PLAN ADMIN
# ============================================================

@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    """
    Plan Admin Configuration
    """
    list_display = [
        'id', 'user', 'plan_date', 'mood_at_creation', 'energy_level',
        'total_study_hours', 'completion_percentage_display', 'status',
        'regeneration_count', 'ai_generated'
    ]
    list_filter = [
        'status', 'mood_at_creation', 'energy_level', 'plan_date',
        'ai_generated', 'mood_updated'
    ]
    search_fields = [
        'user__user__email', 'user__first_name', 'user__last_name',
        'name', 'mood_at_creation'
    ]
    readonly_fields = [
        'created_at', 'updated_at', 'completed_study_hours',
        'remaining_study_hours'
    ]
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'plan_date')
        }),
        ('Mood Data', {
            'fields': ('mood_at_creation', 'energy_level', 'mood_updated'),
            'classes': ('collapse',)
        }),
        ('Plan Data', {
            'fields': ('name', 'status', 'total_study_hours', 
                      'completed_study_hours', 'remaining_study_hours')
        }),
        ('Regeneration', {
            'fields': ('regeneration_count', 'previous_plan', 'original_plan'),
            'classes': ('collapse',)
        }),
        ('AI Data', {
            'fields': ('ai_generated', 'ai_prompt_used', 'ai_response'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def completion_percentage_display(self, obj):
        percentage = obj.completion_percentage
        color = '#28a745' if percentage >= 70 else '#ffc107' if percentage >= 40 else '#dc3545'
        return format_html(
            '<div style="width:100px;background:#e9ecef;border-radius:10px;overflow:hidden;">'
            '<div style="width:{}%;background:{};border-radius:10px;text-align:center;color:white;font-size:12px;padding:2px 0;">{}%</div>'
            '</div>',
            percentage, color, percentage
        )
    completion_percentage_display.short_description = 'Completion'


# ============================================================
# TASK ADMIN
# ============================================================

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """
    Task Admin Configuration
    """
    list_display = [
        'id', 'title', 'plan', 'subject', 'chapter', 'estimated_hours',
        'status', 'due_date', 'is_completed'
    ]
    list_filter = [
        'status', 'subject', 'is_completed', 'ai_generated',
        'is_from_original_plan', 'plan__plan_date'
    ]
    search_fields = [
        'title', 'description', 'subject', 'chapter'
    ]
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Plan & User', {
            'fields': ('plan', 'user')
        }),
        ('Task Details', {
            'fields': ('title', 'description', 'subject', 'chapter', 'sub_topic_ids')
        }),
        ('Time Tracking', {
            'fields': ('estimated_hours', 'actual_hours')
        }),
        ('Status', {
            'fields': ('status', 'due_date', 'completed_date', 
                      'is_completed', 'order')
        }),
        ('Regeneration', {
            'fields': ('is_from_original_plan', 'is_preserved'),
            'classes': ('collapse',)
        }),
        ('AI Data', {
            'fields': ('ai_generated', 'ai_recommendation'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


# ============================================================
# BACKLOG ADMIN
# ============================================================

@admin.register(Backlog)
class BacklogAdmin(admin.ModelAdmin):
    """
    Backlog Admin Configuration
    """
    list_display = [
        'id', 'title', 'user', 'subject', 'priority',
        'status', 'target_date', 'estimated_hours', 'created_date'
    ]
    list_filter = [
        'priority', 'status', 'subject', 'created_date'
    ]
    search_fields = [
        'title', 'description', 'subject', 'chapter', 'reason'
    ]
    readonly_fields = ['created_at', 'updated_at', 'created_date']
    fieldsets = (
        ('User & References', {
            'fields': ('user', 'task', 'plan')
        }),
        ('Backlog Details', {
            'fields': ('title', 'description', 'subject', 'chapter')
        }),
        ('Priority & Status', {
            'fields': ('priority', 'status')
        }),
        ('Time Tracking', {
            'fields': ('estimated_hours', 'actual_hours')
        }),
        ('Dates', {
            'fields': ('created_date', 'target_date', 'resolved_date')
        }),
        ('Additional', {
            'fields': ('reason', 'ai_suggestions'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


# ============================================================
# CUSTOM ADMIN SITE HEADER & TITLE
# ============================================================

admin.site.site_header = 'MyApp Administration'
admin.site.site_title = 'MyApp Admin Portal'
admin.site.index_title = 'Welcome to MyApp Admin Portal'