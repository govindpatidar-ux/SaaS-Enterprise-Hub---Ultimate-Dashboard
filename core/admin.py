from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    CustomUser, Department, EmployeeProfile, Project, 
    Sprint, Ticket, TicketComment, TicketAttachment, 
    Attendance, LeaveRequest, Payroll
)

# 1. Custom User Admin Setup (Taaki roles UI par sahi se manage hon)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'is_hr', 'is_manager', 'is_team_lead', 'is_staff']
    fieldsets = UserAdmin.fieldsets + (
        ('Enterprise Roles', {'fields': ('phone_number', 'is_hr', 'is_manager', 'is_team_lead')}),
    )

# 2. Ticket Admin Customization (Jira Board Metadata Optimization)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['title', 'project', 'assigned_to', 'status', 'priority', 'sprint']
    list_filter = ['status', 'priority', 'sprint', 'project']
    search_fields = ['title', 'description']

# 3. Attendance Admin Customization (EMS Logs Sync)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['employee', 'date', 'clock_in', 'clock_out', 'status']
    list_filter = ['status', 'date']

# 4. Payroll Admin Customization
class PayrollAdmin(admin.ModelAdmin):
    list_display = ['employee', 'month', 'year', 'base_salary', 'net_payable', 'is_paid']
    list_filter = ['month', 'year', 'is_paid']

# =========================================================================
# CORE MODELS REGISTRATION
# =========================================================================
admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Department)
admin.site.register(EmployeeProfile)
admin.site.register(Project)
admin.site.register(Sprint)
admin.site.register(Ticket, TicketAdmin)
admin.site.register(TicketComment)
admin.site.register(TicketAttachment)
admin.site.register(Attendance, AttendanceAdmin)
admin.site.register(LeaveRequest)
admin.site.register(Payroll, PayrollAdmin)