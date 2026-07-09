from django.urls import path
from django.contrib.auth import views as auth_views
from .views import RegisterView
from .views import RegisterView, CustomLoginView, custom_logout

app_name = 'users'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', custom_logout, name='logout'),
]