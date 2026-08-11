from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from .models import (
    CustomUser, UserProfile, Subject, Chapter, UserChapterProgress,
    ChapterSubTopic, UserSubTopicProgress, DailyHistory,
    Plan, Task, Backlog, WeeklyLeaderboardCache, ChapterRevision,
    RevisionQuizQuestion, BurnoutSignalSnapshot, RecoveryWeekState,
    TierNotificationLog,
    MoodChoices, PlanStatusChoices, TaskStatusChoices,
    BacklogPriorityChoices, BacklogStatusChoices, RevisionStatusChoices
)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """
    Custom User Admin Configuration - All fields visible
    """
    list_display = (
        'email',
        'first_name',
        'last_name',
        'phone',
        'is_active',
        'is_staff',
        'is_superuser',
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
                'date_joined',
                'created_at',
                'updated_at'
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
        'last_login',
        'created_at',
        'updated_at'
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """
    User Profile Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'user',
        'full_name',
        'contact_no',
        'academic_status',
        'target_examination',
        'expected_exam_date',
        'study_hours',
        'weekday_study_hours',
        'weekend_study_hours',
        'same_target_everyday',
        'preferred_morning',
        'preferred_midday',
        'preferred_evening',
        'preferred_night',
        'has_coaching',
        'coaching_name',
        'coaching_batch',
        'current_streak',
        'longest_streak',
        'last_study_date',
        'has_profile_image',
        'created_at'
    )
    
    list_filter = (
        'academic_status',
        'target_examination',
        'has_coaching',
        'same_target_everyday',
        'preferred_morning',
        'preferred_midday',
        'preferred_evening',
        'preferred_night',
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
        'updated_at',
        'streak_updated_at'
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
                'academic_status',
                'years_dropped',
                'target_examination',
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
                'weekday_study_hours',
                'weekend_study_hours',
                'same_target_everyday',
                'preferred_morning',
                'preferred_midday',
                'preferred_evening',
                'preferred_night'
            )
        }),
        (_('Streak Information'), {
            'fields': (
                'current_streak',
                'longest_streak',
                'last_study_date',
                'streak_updated_at'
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


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    """
    Subject Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'name',
        'exam_type',
        'icon',
        'display_order',
        'created_at',
        'updated_at'
    )
    list_filter = ('exam_type',)
    search_fields = ('name',)
    ordering = ('display_order',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Subject Information', {
            'fields': ('name', 'exam_type', 'icon', 'display_order')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    """
    Chapter Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'name',
        'subject',
        'difficulty',
        'weightage_percent',
        'display_order',
        'created_at',
        'updated_at'
    )
    list_filter = ('subject', 'difficulty')
    search_fields = ('name', 'subject__name')
    ordering = ('subject__display_order', 'display_order')
    readonly_fields = ('created_at', 'updated_at')
    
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


@admin.register(ChapterSubTopic)
class ChapterSubTopicAdmin(admin.ModelAdmin):
    """
    Chapter Sub-Topic Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'name',
        'chapter',
        'order',
        'difficulty',
        'estimated_hours',
        'prerequisite_count',
        'created_at',
        'updated_at'
    )
    list_filter = ('chapter__subject', 'difficulty', 'chapter')
    search_fields = ('name', 'chapter__name', 'chapter__subject__name')
    ordering = ('chapter', 'order')
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('prerequisites',)
    
    fieldsets = (
        ('Sub-Topic Information', {
            'fields': ('chapter', 'name', 'description', 'order')
        }),
        ('Difficulty & Time', {
            'fields': ('difficulty', 'estimated_hours')
        }),
        ('Prerequisites', {
            'fields': ('prerequisites',),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def prerequisite_count(self, obj):
        """Count prerequisites"""
        return obj.prerequisites.count()
    prerequisite_count.short_description = 'Prerequisites'


@admin.register(UserChapterProgress)
class UserChapterProgressAdmin(admin.ModelAdmin):
    
    list_display = (
        'id',
        'user',
        'chapter',
        'status',
        'completed_at',
        'revision_count',
        'last_revision_date',
        'created_at',
        'updated_at'
    )
    list_filter = ('status', 'chapter__subject')
    search_fields = ('user__email', 'chapter__name')
    ordering = ('-updated_at',)
    raw_id_fields = ('user', 'chapter')
    readonly_fields = ('created_at', 'updated_at', 'completed_at')
    
    fieldsets = (
        ('User & Chapter', {
            'fields': ('user', 'chapter')
        }),
        ('Progress', {
            'fields': ('status', 'completed_at')
        }),
        ('Spaced-Repetition Revision Tracking', {
            'fields': ('revision_count', 'last_revision_date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(UserSubTopicProgress)
class UserSubTopicProgressAdmin(admin.ModelAdmin):
    """
    User Sub-Topic Progress Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'user',
        'sub_topic',
        'status',
        'completed_at',
        'last_studied_at',
        'notes_preview'
    )
    list_filter = ('status', 'sub_topic__chapter__subject')
    search_fields = ('user__email', 'sub_topic__name', 'sub_topic__chapter__name')
    ordering = ('-last_studied_at',)
    raw_id_fields = ('user', 'sub_topic')
    readonly_fields = ('completed_at', 'last_studied_at')
    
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
    
    def notes_preview(self, obj):
        """Preview notes"""
        return obj.notes[:50] + '...' if obj.notes and len(obj.notes) > 50 else obj.notes
    notes_preview.short_description = 'Notes Preview'


@admin.register(DailyHistory)
class DailyHistoryAdmin(admin.ModelAdmin):
    """
    Daily History Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'user',
        'entry_date',
        'mood',
        'total_tasks',
        'completed_tasks',
        'completion_percentage',
        'total_hours',
        'created_at',
        'updated_at'
    )
    list_filter = ('entry_date', 'mood')
    search_fields = ('user__user__email', 'user__first_name', 'user__last_name')
    ordering = ('-entry_date',)
    readonly_fields = ('created_at', 'updated_at', 'data')
    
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


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    """
    Plan Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'user',
        'plan_date',
        'plan_type',
        'mood_at_creation',
        'energy_level',
        'mood_updated',
        'name',
        'total_study_hours',
        'completed_study_hours',
        'remaining_study_hours',
        'completion_percentage_display',
        'status',
        'regeneration_count',
        'ai_generated',
        'generation_status',
        'notified',
        'created_at'
    )
    
    list_filter = (
        'status',
        'mood_at_creation',
        'energy_level',
        'plan_date',
        'ai_generated',
        'mood_updated',
        'plan_type',
        'generation_status'
    )
    
    search_fields = (
        'user__user__email',
        'user__first_name',
        'user__last_name',
        'name',
        'mood_at_creation',
        'non_study_reason',
        'mock_test_subject',
        'custom_title'
    )
    
    readonly_fields = (
        'created_at',
        'updated_at',
        'generation_started_at',
        'generation_completed_at'
    )
    
    raw_id_fields = ('previous_plan', 'original_plan')
    
    fieldsets = (
        ('User & Date', {
            'fields': ('user', 'plan_date')
        }),
        ('Plan Type', {
            'fields': ('plan_type',)
        }),
        ('Plan Type Specific Details', {
            'fields': (
                'non_study_reason',
                'mock_test_subject',
                'mock_test_duration',
                'mock_test_score',
                'custom_title',
                'custom_description'
            ),
            'classes': ('collapse',)
        }),
        ('Mood Data', {
            'fields': ('mood_at_creation', 'energy_level', 'mood_updated')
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
        ('Generation Status', {
            'fields': (
                'generation_status',
                'generation_started_at',
                'generation_completed_at',
                'generation_error',
                'notified'
            ),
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


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """
    Task Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'title',
        'plan',
        'user',
        'subject',
        'chapter',
        'sub_topic_ids_preview',
        'estimated_hours',
        'actual_hours',
        'status',
        'due_date',
        'completed_date',
        'is_completed',
        'order',
        'is_from_original_plan',
        'is_preserved',
        'ai_generated',
        'created_at'
    )
    
    list_filter = (
        'status',
        'subject',
        'is_completed',
        'ai_generated',
        'is_from_original_plan',
        'is_preserved',
        'plan__plan_date'
    )
    
    search_fields = (
        'title',
        'description',
        'subject',
        'chapter'
    )
    
    readonly_fields = ('created_at', 'updated_at')
    raw_id_fields = ('plan', 'user')
    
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
    
    def sub_topic_ids_preview(self, obj):
        """Preview sub-topic IDs"""
        if obj.sub_topic_ids:
            return ', '.join(str(id) for id in obj.sub_topic_ids[:5])
        return '-'
    sub_topic_ids_preview.short_description = 'Sub-Topics'


@admin.register(Backlog)
class BacklogAdmin(admin.ModelAdmin):
    """
    Backlog Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'title',
        'user',
        'task',
        'plan',
        'subject',
        'chapter',
        'priority',
        'status',
        'estimated_hours',
        'actual_hours',
        'created_date',
        'target_date',
        'resolved_date',
        'reason_preview',
        'created_at'
    )
    
    list_filter = (
        'priority',
        'status',
        'subject',
        'created_date'
    )
    
    search_fields = (
        'title',
        'description',
        'subject',
        'chapter',
        'reason'
    )
    
    readonly_fields = ('created_at', 'updated_at', 'created_date')
    raw_id_fields = ('user', 'task', 'plan')
    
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
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def reason_preview(self, obj):
        """Preview reason"""
        return obj.reason[:50] + '...' if obj.reason and len(obj.reason) > 50 else obj.reason
    reason_preview.short_description = 'Reason Preview'


@admin.register(ChapterRevision)
class ChapterRevisionAdmin(admin.ModelAdmin):
    """
    Chapter Revision Admin Configuration - ALL fields visible

    Tracks the 5 spaced-repetition checkpoints (Day+1/+3/+7/+14/+30)
    created automatically once a chapter is marked Completed. This
    model previously had no admin registration at all.
    """
    list_display = (
        'id',
        'user',
        'chapter',
        'revision_number',
        'scheduled_date',
        'status',
        'estimated_hours',
        'completed_date',
        'task',
        'created_at',
        'updated_at'
    )

    list_filter = (
        'status',
        'revision_number',
        'chapter__subject',
        'scheduled_date',
    )

    search_fields = (
        'user__email',
        'chapter__name',
        'chapter__subject__name',
    )

    ordering = ('scheduled_date', 'revision_number')
    raw_id_fields = ('user', 'chapter', 'task')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('User & Chapter', {
            'fields': ('user', 'chapter')
        }),
        ('Revision Schedule', {
            'fields': ('revision_number', 'scheduled_date', 'estimated_hours')
        }),
        ('Status', {
            'fields': ('status', 'completed_date', 'task')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(RevisionQuizQuestion)
class RevisionQuizQuestionAdmin(admin.ModelAdmin):
    """
    Revision Quiz Question Admin Configuration - ALL fields visible

    The 5 MCQ recall-check questions generated per ChapterRevision.
    This model previously had no admin registration at all.
    """
    list_display = (
        'id',
        'revision',
        'order',
        'question_preview',
        'correct_option',
        'selected_option',
        'is_correct',
        'created_at',
    )

    list_filter = (
        'is_correct',
        'correct_option',
        'order',
    )

    search_fields = (
        'question_text',
        'revision__user__email',
        'revision__chapter__name',
    )

    ordering = ('revision', 'order')
    raw_id_fields = ('revision',)
    readonly_fields = ('created_at',)

    fieldsets = (
        ('Revision & Order', {
            'fields': ('revision', 'order')
        }),
        ('Question', {
            'fields': ('question_text', 'option_a', 'option_b', 'option_c', 'option_d')
        }),
        ('Answer Key', {
            'fields': ('correct_option', 'explanation')
        }),
        ('User Response', {
            'fields': ('selected_option', 'is_correct')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

    def question_preview(self, obj):
        """Preview question text"""
        return obj.question_text[:60] + '...' if len(obj.question_text) > 60 else obj.question_text
    question_preview.short_description = 'Question'


@admin.register(WeeklyLeaderboardCache)
class WeeklyLeaderboardCacheAdmin(admin.ModelAdmin):
    """
    Weekly Leaderboard Cache Admin Configuration - ALL fields visible
    """
    list_display = (
        'id',
        'user',
        'week_start',
        'week_end',
        'avg_completion',
        'weekly_streak',
        'total_tasks',
        'total_hours',
        'consistency',
        'perfect_days',
        'raw_score',
        'normalized_score',
        'final_score',
        'rank',
        'is_active',
        'calculated_at',
        'last_updated'
    )
    
    list_filter = (
        'week_start',
        'is_active',
        'calculated_at'
    )
    
    search_fields = (
        'user__user__email',
        'user__first_name',
        'user__last_name'
    )
    
    readonly_fields = (
        'calculated_at',
        'last_updated'
    )
    
    fieldsets = (
        ('User & Week', {
            'fields': ('user', 'week_start', 'week_end')
        }),
        ('Metrics', {
            'fields': (
                'avg_completion',
                'weekly_streak',
                'total_tasks',
                'total_hours',
                'consistency',
                'perfect_days'
            )
        }),
        ('Scores', {
            'fields': (
                'raw_score',
                'normalized_score',
                'final_score',
                'rank'
            )
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('calculated_at', 'last_updated'),
            'classes': ('collapse',)
        })
    )

@admin.register(BurnoutSignalSnapshot)
class BurnoutSignalSnapshotAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'date', 'tier', 'active_signal_count',
        'signal_1_drained_streak', 'signal_2_low_completion_streak',
        'signal_3_hard_rating_spike', 'drained_streak_days',
        'low_completion_streak_days', 'hard_rating_percent_7d',
        'hard_rating_sample_size_7d', 'created_at',
    )
    list_filter = ('tier', 'date')
    search_fields = ('user__user__email',)
    ordering = ('-date',)
    raw_id_fields = ('user',)
    readonly_fields = ('created_at',)


@admin.register(RecoveryWeekState)
class RecoveryWeekStateAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'status', 'start_date', 'end_date',
        'exit_reason', 'offered_at', 'responded_at', 'created_at',
    )
    list_filter = ('status', 'exit_reason')
    search_fields = ('user__user__email',)
    ordering = ('-created_at',)
    raw_id_fields = ('user',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(TierNotificationLog)
class TierNotificationLogAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'tier', 'shown_at', 'dismissed_at',
        'response', 'resolved',
    )
    list_filter = ('tier', 'resolved', 'response')
    search_fields = ('user__user__email',)
    ordering = ('-shown_at',)
    raw_id_fields = ('user',)
    readonly_fields = ('shown_at',)


admin.site.site_header = 'MyApp Administration'
admin.site.site_title = 'MyApp Admin Portal'
admin.site.index_title = 'Welcome to MyApp Admin Portal'