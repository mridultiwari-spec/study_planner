from django.urls import path
from . import views

app_name = 'myapp'

urlpatterns = [
    path('', views.LandingView.as_view(), name='landing'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('task/<int:task_id>/', views.TaskView.as_view(), name='task'),
    path('set-paused-task/', views.SetPausedTaskView.as_view(), name='set_paused_task'),
    path('remove-paused-task/', views.RemovePausedTaskView.as_view(), name='remove_paused_task'),
]