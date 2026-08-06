from django.urls import path
from . import views
from users import views as user_views
app_name = 'myapp'

urlpatterns = [
    path('', views.LandingView.as_view(), name='landing'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('task/<int:task_id>/', views.TaskView.as_view(), name='task'),
    path('set-paused-task/', views.SetPausedTaskView.as_view(), name='set_paused_task'),
    path('remove-paused-task/', views.RemovePausedTaskView.as_view(), name='remove_paused_task'),
    path('api/task/<int:task_id>/subtopics/', views.get_task_subtopics_api, name='task_subtopics'),
    path('api/task/backlog/', views.create_backlog_from_subtopics_api, name='task_backlog'),
    path('api/revision/check-extra/', user_views.check_extra_revision_api, name='check_extra_revision'),
    path('api/revision/add-extra/', user_views.add_extra_revision_api, name='add_extra_revision'),
    path('api/practice/check/', views.check_practice_mode_api, name='check_practice_mode'),
    path('api/practice/start/', views.practice_mode_api, name='start_practice'),
]