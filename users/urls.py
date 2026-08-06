from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # Authentication
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.custom_logout, name='logout'),
    
    # Profile
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_edit_view, name='profile_edit'),
    path('profile/setup/complete/', views.complete_profile_setup, name='complete_profile_setup'),
    
    # Chapters
    path('chapters/', views.chapter_selection, name='chapter_selection'),
    path('chapter/save-all/', views.save_all_chapters, name='save_all_chapters'),
    
    # Progress & Plans
    path('progress/', views.progress_view, name='progress'),
    path('plans/', views.plans_view, name='plans'),
    path('stats/', views.stats_view, name='stats'),
    
    # Plan APIs
    path('plans/save-mood/', views.save_mood_api, name='save_mood'),
    path('plans/calculate-hours/', views.calculate_hours_api, name='calculate_hours'),
    path('plans/generate/', views.generate_plan_api, name='generate_plan'),
    path('plans/regenerate/', views.regenerate_plan_api, name='regenerate_plan'),
    path('plans/toggle-task/', views.toggle_task_api, name='toggle_task'),
    path('plans/date-history/', views.get_date_history_api, name='get_date_history'),
    path('api/future-plan/create/', views.create_future_plan_api, name='create_future_plan'),
    path('api/plan/delete/', views.delete_plan_api, name='delete_plan_api'),
    path('api/plan/edit-data/', views.get_plan_edit_data_api, name='get_plan_edit_data_api'),
    path('api/plan-details/', views.get_plan_details_api, name='get_plan_details'),
    path('api/user-subjects/', views.get_user_subjects_api, name='get_user_subjects_api'),
    
    # Leaderboard
    path('leaderboard/', views.leaderboard_page, name='leaderboard'),
    path('api/leaderboard/', views.leaderboard_api, name='leaderboard_api'),
    path('api/leaderboard/monthly/', views.monthly_leaderboard_api, name='monthly_leaderboard_api'),
    path('api/streak/', views.streak_api, name='streak_api'),
    path('api/leaderboard/update/', views.update_leaderboard_manual, name='update_leaderboard_manual'),
    path('api/plan-generation-status/', views.plan_generation_status_api, name='plan_generation_status_api'),

    path('api/revision/check-extra/', views.check_extra_revision_api, name='check_extra_revision'),
    path('api/revision/add-extra/', views.add_extra_revision_api, name='add_extra_revision'),
]