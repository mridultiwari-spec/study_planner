from django.urls import path
from django.contrib.auth import views as auth_views
from .views import RegisterView
from .views import RegisterView, CustomLoginView, custom_logout, profile_view, profile_edit_view

app_name = 'users'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', custom_logout, name='logout'),
    path('profile/', profile_view, name='profile'),
    path('profile/edit/', profile_edit_view, name='profile_edit'),
]