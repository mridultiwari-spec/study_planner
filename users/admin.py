from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from .models import CustomUser, UserProfile, Subject, Chapter, UserChapterProgress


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
        'has_profile_image',
        'created_at'
    )
    
    list_filter = (
        'academic_status',
        'target_examination',
        'created_at',
        'updated_at'
    )
    
    search_fields = (
        'user__email',
        'first_name',
        'last_name',
        'contact_no',
        'target_examination'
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
                'contact_no'
            )
        }),
        (_('Academic Details'), {
            'fields': (
                'target_examination',
                'academic_status',
                'coaching_joined',
                'expected_exam_date'
            )
        }),
        (_('Profile Image'), {
            'fields': ('image',)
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
    list_display = ['id', 'name', 'exam_type', 'icon', 'display_order']
    list_filter = ['exam_type']
    search_fields = ['name']
    ordering = ['display_order']


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'subject', 'difficulty', 'weightage_percent', 'display_order']
    list_filter = ['subject', 'difficulty']
    search_fields = ['name']
    ordering = ['subject__display_order', 'display_order']


@admin.register(UserChapterProgress)
class UserChapterProgressAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'chapter', 'status', 'completed_at', 'updated_at']
    list_filter = ['status', 'chapter__subject']
    search_fields = ['user__email', 'chapter__name']
    ordering = ['-updated_at']
    raw_id_fields = ['user', 'chapter']