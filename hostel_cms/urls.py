from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from core import views

urlpatterns = [
    # Administration & Auth
    path('admin/', admin.site.urls),
    path('', views.welcome, name='welcome'),
    path('register/', views.register_student, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('change-password/', views.change_password, name='change_password'),
    
    # Complaint Management Flow
    path('complaint/new/', views.create_complaint, name='create_complaint'),
    path('complaint/<str:complaint_id>/', views.complaint_detail, name='complaint_detail'),
    path('complaint/<str:complaint_id>/reopen/', views.reopen_complaint, name='reopen_complaint'),
    path('complaint/<str:complaint_id>/assign/', views.assign_technician, name='assign_technician'),
    path('complaint/<str:complaint_id>/status/<str:status>/', views.update_status, name='update_status'),
    path('complaint/<str:complaint_id>/work-report/', views.submit_work_report, name='submit_work_report'),
    path('complaint/<str:complaint_id>/verify/', views.verify_complaint, name='verify_complaint'),
    path('complaint/<str:complaint_id>/accept/', views.accept_task, name='accept_task'),
    path('complaint/<str:complaint_id>/reject/', views.reject_task, name='reject_task'),
    path('complaint/<str:complaint_id>/feedback/', views.submit_feedback, name='submit_feedback'),
    
    # Leave Request System
    path('leave/apply/', views.apply_leave, name='apply_leave'),
    path('leave/list/', views.leave_list, name='leave_list'),
    path('leave/<str:leave_id>/update/<str:status>/', views.update_leave_status, name='update_leave_status'),
    path('analytics/', views.analytics_dashboard, name='analytics'),
path('leave/<str:leave_id>/pass/', views.leave_detail, name='leave_detail'),
path('leave/<str:leave_id>/parent-approve/', views.parent_approve_leave, name='parent_approve_leave'),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)