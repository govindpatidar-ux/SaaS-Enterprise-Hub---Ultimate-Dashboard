from django.urls import path
from . import views

urlpatterns = [
    path('', views.HomeLandingView.as_view(), name='home'),
    path('signup/', views.CorporateSignupView.as_view(), name='signup'),
    path('login/', views.CorporateLoginView.as_view(), name='login'),
    path('logout/', views.CorporateLogoutView.as_view(), name='logout'),
    path('redirect/', views.RoleRedirectView.as_view(), name='role_redirect'),
    path('dashboard/', views.SaasDashboardView.as_view(), name='dashboard'),
    
    # Task Management Updates (FIXED: Standardized argument matching patterns)
    path('ticket/create/', views.TicketCreateView.as_view(), name='create_ticket'),
    path('ticket/<int:pk>/', views.TicketDetailAuditorView.as_view(), name='ticket_detail'),
    path('ticket/<int:ticket_id>/status/', views.UpdateTicketStatusView.as_view(), name='update_ticket_status'),
    path('ticket/<int:ticket_id>/comment/', views.AddTicketCommentView.as_view(), name='add_comment'),
    path('ticket/<int:ticket_id>/attach/', views.AddTicketAttachmentView.as_view(), name='add_attachment'),
    
    # HR Engine & Attendance Extensions
    path('employee/onboard/', views.EmployeeCreateView.as_view(), name='create_employee'),
    path('project/create/', views.ProjectCreateView.as_view(), name='create_project'),
    path('attendance/clock-in/', views.ClockInView.as_view(), name='clock_in'),
    path('attendance/clock-out/', views.ClockOutView.as_view(), name='clock_out'),
    path('leave/apply/', views.ApplyLeaveView.as_view(), name='apply_leave'),
    path('leave/<int:leave_id>/<str:action>/', views.ManageLeaveStatusView.as_view(), name='manage_leave'),
    path('ticket/<int:pk>/delete/', views.TicketJanitorDeleteView.as_view(), name='ticket_delete'),
]