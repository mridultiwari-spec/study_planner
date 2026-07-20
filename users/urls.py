from django.urls import path
from django.contrib.auth import views as auth_views
from .views import RegisterView
from .views import (RegisterView, CustomLoginView, custom_logout, profile_view, 
profile_edit_view, complete_profile_setup, chapter_selection, save_all_chapters, progress_view,)
from . import views

app_name = 'users'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', custom_logout, name='logout'),
    path('profile/', profile_view, name='profile'),
    path('profile/edit/', profile_edit_view, name='profile_edit'),
    path('profile/setup/complete/', complete_profile_setup, name='complete_profile_setup'),
    path('chapters/', chapter_selection, name='chapter_selection'),
    path('chapter/save-all/', save_all_chapters, name='save_all_chapters'),
    path('progress/', progress_view, name='progress'),
    path('plans/', views.plans_view, name='plans'),
    path('plans/save-mood/', views.save_mood_api, name='save_mood'),
    path('plans/calculate-hours/', views.calculate_hours_api, name='calculate_hours'),  # NEW
    path('plans/save-mood/', views.save_mood_api, name='save_mood'),
    path('plans/generate/', views.generate_plan_api, name='generate_plan')
    # path('plans/generate/', views.generate_plan_api, name='generate_plan'),
    # path('plans/regenerate/', views.regenerate_plan_api, name='regenerate_plan'),
    # path('plans/toggle-task/', views.toggle_task_api, name='toggle_task'),
]