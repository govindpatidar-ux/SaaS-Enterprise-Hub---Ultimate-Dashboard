from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.http import HttpResponseForbidden, HttpResponse
from django.contrib import messages 
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.mail import send_mail
from django.db.models import Count, Q
from django.utils import timezone
from decimal import Decimal
from django.views import View
from django.views.generic import TemplateView, FormView, RedirectView, CreateView, DetailView, DeleteView
from django.contrib.auth.views import LoginView, LogoutView

from .models import (
    CustomUser, Department, EmployeeProfile, Project, Ticket, 
    LeaveRequest, Attendance, TicketComment, TicketAttachment, Sprint, Payroll
)
from .forms import TicketForm, CorporateSignupForm, LeaveRequestForm

# =========================================================================
# SECTION 1: AUTHENTICATION DEPLOYMENT ENGINE
# =========================================================================
class CorporateSignupView(FormView):
    form_class = CorporateSignupForm
    template_name = 'core/signup.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        user = form.save(commit=False)
        role = form.cleaned_data.get('role') or 'DEVELOPER'
        user.is_active = True

        if role == 'HR':
            user.is_hr = True
            user.is_staff = True
        elif role == 'MANAGER':
            user.is_manager = True
            user.is_staff = True
        user.save()

        if role == 'DEVELOPER':
            EmployeeProfile.objects.get_or_create(
                user=user,
                defaults={'designation': 'Core Developer', 'department': None}
            )
        
        messages.success(self.request, f"Account for {user.username} created successfully! Please login below.")
        return redirect(self.success_url)

class CorporateLoginView(LoginView):
    template_name = "core/login.html"
    def get_success_url(self):
        messages.success(self.request, f"Logged in successfully as {self.request.user.username}.")
        return reverse_lazy('role_redirect')

class CorporateLogoutView(LogoutView):
    next_page = reverse_lazy('login')

class RoleRedirectView(LoginRequiredMixin, RedirectView):
    permanent = False
    query_string = True
    pattern_name = 'dashboard'
    def get_redirect_url(self, *args, **kwargs):
        return reverse_lazy('dashboard')

# =========================================================================
# SECTION 2: SINGLE-HIT AGGREGATED SAAS CONTROL HUB
# =========================================================================
class SaasDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "core/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        current_user = self.request.user
        today = timezone.now().date()

        ticket_stats = Ticket.objects.aggregate(
            todo=Count('id', filter=Q(status=Ticket.StatusChoices.TODO)),
            inprogress=Count('id', filter=Q(status=Ticket.StatusChoices.IN_PROGRESS)),
            done=Count('id', filter=Q(status=Ticket.StatusChoices.DONE))
        )

        active_sprint = Sprint.objects.filter(is_active=True).first()
        
        context.update({
            "current_user": current_user,
            "total_emp_count": EmployeeProfile.objects.exclude(user__is_superuser=True).count(),
            "global_todo_count": ticket_stats['todo'],
            "global_progress_count": ticket_stats['inprogress'],
            "global_done_count": ticket_stats['done'],
            "today_date": today,
            "active_sprint": active_sprint,
        })

        user_profile = getattr(current_user, 'profile', None)
        if user_profile:
            context["attendance_today"] = Attendance.objects.filter(employee=user_profile, date=today).first()
            context["current_payroll"] = Payroll.objects.filter(employee=user_profile, month=today.month, year=today.year).first()

        if current_user.is_hr or current_user.is_superuser:
            context["employees"] = EmployeeProfile.objects.select_related("user", "department").filter(user__is_superuser=False, user__is_hr=False)
            context["departments"] = Department.objects.all()
            context["pending_leaves"] = LeaveRequest.objects.select_related("employee__user").all().order_by('-created_at')
            context["all_attendance_logs"] = Attendance.objects.select_related("employee__user").all().order_by('-date')
            context["all_payrolls"] = Payroll.objects.select_related("employee__user").all()

        elif current_user.is_manager:
            context["my_projects"] = Project.objects.filter(manager=current_user).annotate(total_tickets=Count('tickets'))
            if active_sprint:
                context["all_tickets"] = Ticket.objects.filter(sprint=active_sprint).select_related("project", "assigned_to__user")
            else:
                context["all_tickets"] = Ticket.objects.select_related("project", "assigned_to__user").all()
            context["pending_leaves"] = LeaveRequest.objects.select_related("employee__user").all().order_by('-created_at')

        else:
            if not user_profile:
                user_profile, created = EmployeeProfile.objects.get_or_create(user=current_user)
            context["employee_profile"] = user_profile
            
            dev_tickets_query = Ticket.objects.filter(assigned_to=user_profile).select_related("project")
            if active_sprint:
                context["my_tickets"] = dev_tickets_query.filter(sprint=active_sprint)
            else:
                context["my_tickets"] = dev_tickets_query
                
            context["my_leaves"] = LeaveRequest.objects.filter(employee=user_profile).order_by('-created_at')

        return context

# =========================================================================
# SECTION 3: AUTOMATED TIME TRACKER (EMS ENGINE)
# =========================================================================
class ClockInView(LoginRequiredMixin, View):
    def post(self, request):
        if not hasattr(request.user, 'profile'):
            messages.error(request, "Management level users do not record raw factory shifts.")
            return redirect('dashboard')
            
        employee_profile = request.user.profile
        today = timezone.now().date()
        current_time = timezone.now().time()

        attendance, created = Attendance.objects.get_or_create(
            employee=employee_profile,
            date=today,
            defaults={'clock_in': current_time, 'status': 'PRESENT'}
        )
        
        if not created:
            messages.warning(request, "Bhai, tum aaj pehle hi clock-in kar chuke ho!")
        else:
            messages.success(request, f"Shift Active at {current_time.strftime('%I:%M %p')}. ☀️ Happy Coding!")
            
        return redirect('dashboard')

class ClockOutView(LoginRequiredMixin, View):
    def post(self, request):
        if not hasattr(request.user, 'profile'):
            return redirect('dashboard')
            
        employee_profile = request.user.profile
        today = timezone.now().date()

        try:
            attendance = Attendance.objects.get(employee=employee_profile, date=today)
            if attendance.clock_out:
                messages.warning(request, "Bhai, tum toh logout/clock-out bhi kar chuke ho aaj!")
            else:
                attendance.clock_out = timezone.now().time()
                attendance.save()
                messages.success(request, "Shift Ended successfully. Complete data pushed to payroll engine. 🚀")
        except Attendance.DoesNotExist:
            messages.error(request, "Bhai, pehle shift clock-in toh karo!")
            
        return redirect('dashboard')

# =========================================================================
# SECTION 4: WORKFLOW OPERATIONS & JIRA STATE MANAGEMENT
# =========================================================================
class UpdateTicketStatusView(LoginRequiredMixin, View):
    def post(self, request, ticket_id):
        try:
            ticket = Ticket.objects.get(id=ticket_id)
            user = request.user
            
            is_assigned_dev = hasattr(user, 'profile') and ticket.assigned_to == user.profile
            is_management = user.is_manager or user.is_superuser

            if is_assigned_dev or is_management:
                new_status = request.POST.get('status')
                if new_status in Ticket.StatusChoices.values:
                    ticket.status = new_status
                    
                    actual_hours = request.POST.get('actual_hours')
                    if actual_hours and is_assigned_dev:
                        ticket.actual_hours_spent += Decimal(actual_hours)
                        
                    ticket.save()
                    messages.success(request, f"Ticket '{ticket.title}' updated successfully!")
                else:
                    messages.error(request, "Bhai, status galat mila.")
            else:
                messages.error(request, "Bhai, is ticket ka status badalne ka haq tumhe nahi hai!")
                
        except Ticket.DoesNotExist:
            messages.error(request, "Ticket nahi mili!")
            
        return redirect('role_redirect')

# =========================================================================
# SECTION 5: RECURSIVE DISCUSSIONS & MULTIPART FORM HANDLING
# =========================================================================
class AddTicketCommentView(LoginRequiredMixin, View):
    def post(self, request, ticket_id):
        ticket = get_object_or_404(Ticket, id=ticket_id)
        text = request.POST.get("comment_text")
        
        if text:
            TicketComment.objects.create(ticket=ticket, author=request.user, comment_text=text)
            messages.success(request, "Comment saved to thread history.")
        # FIXED: Changed positional routing variable name 'pk' to match URL pattern 'ticket_id'
        return redirect('ticket_detail', pk=ticket.id)

class AddTicketAttachmentView(LoginRequiredMixin, View):
    def post(self, request, ticket_id):
        ticket = get_object_or_404(Ticket, id=ticket_id)
        uploaded_file = request.FILES.get("attachment_file")
        
        if uploaded_file:
            TicketAttachment.objects.create(ticket=ticket, uploaded_by=request.user, file=uploaded_file)
            messages.success(request, "Assets uploaded directly onto task board.")
        # FIXED: Aligned positional router parameter to match configuration path rules
        return redirect('ticket_detail', pk=ticket.id)

# =========================================================================
# SECTION 6: AUXILIARY MANAGEMENT SYSTEMS
# =========================================================================
class EmployeeCreateView(LoginRequiredMixin, View):
    template_name = "core/create_employee.html"
    def dispatch(self, request, *args, **kwargs):
        if not (request.user.is_hr or request.user.is_superuser):
            return HttpResponseForbidden("Bhai, Access denied.")
        return super().dispatch(request, *args, **kwargs)
    def get(self, request):
        return render(request, self.template_name, {"departments": Department.objects.all()})
    def post(self, request):
        u_name = request.POST.get("username")
        u_email = request.POST.get("email")
        u_pass = request.POST.get("password")
        if u_name and u_email and u_pass:
            if CustomUser.objects.filter(username=u_name).exists():
                return HttpResponse("Exists.")
            new_user = CustomUser.objects.create_user(username=u_name, email=u_email, password=u_pass)
            profile, c = EmployeeProfile.objects.get_or_create(user=new_user)
            messages.success(request, f"User {u_name} onboarded.")
            return redirect("role_redirect")
        return HttpResponse("Missing fields.")

class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    fields = ['title', 'description', 'manager']
    template_name = "core/create_project.html"
    success_url = reverse_lazy('role_redirect')

class TicketCreateView(LoginRequiredMixin, CreateView):
    form_class = TicketForm
    template_name = "core/create_ticket.html"
    success_url = reverse_lazy('role_redirect')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        
        ticket = self.object
        if ticket.assigned_to and ticket.assigned_to.user.email:
            try:
                developer_email = ticket.assigned_to.user.email
                subject = f"Naya Ticket Assign Hua Hai: {ticket.title}"
                message = (
                    f"Hi {ticket.assigned_to.user.username},\n\n"
                    f"Aapko ek naya ticket assign kiya gaya hai.\n\n"
                    f"Project: {ticket.project.title}\n"
                    f"Ticket Title: {ticket.title}\n"
                    f"Status: {ticket.status}\n\n"
                    f"Kindly dashboard par jaakar ise check karein."
                )
                from_email = 'admin@yourcorporate.com'
                
                send_mail(
                    subject,
                    message,
                    from_email,
                    [developer_email],
                    fail_silently=True,
                )
            except Exception as e:
                print(f"Email bhejte waqt error aaya: {e}")

        messages.success(self.request, "Ticket initialized and developer notified!")
        return response

class TicketDetailAuditorView(LoginRequiredMixin, DetailView):
    model = Ticket
    template_name = "core/ticket_detail.html"
    context_object_name = "ticket"
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # FIXED: Removed broken execution command order_index_by to use native ORM standard order_by
        context["comments"] = self.object.comments.all().order_by('created_at') if hasattr(self.object, 'comments') else self.object.ticketcomment_set.all().order_by('created_at')
        context["attachments"] = self.object.attachments.all() if hasattr(self.object, 'attachments') else self.object.ticketattachment_set.all()
        return context

class TicketJanitorDeleteView(LoginRequiredMixin, DeleteView):
    model = Ticket
    success_url = reverse_lazy('role_redirect')

class HomeLandingView(TemplateView):
    template_name = "core/home.html"
    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated: return redirect("dashboard")
        return super().get(request, *args, **kwargs)

class ApplyLeaveView(LoginRequiredMixin, CreateView):
    form_class = LeaveRequestForm
    template_name = 'core/apply_leave.html'
    success_url = reverse_lazy('dashboard')
    def form_valid(self, form):
        form.instance.employee = get_object_or_404(EmployeeProfile, user=self.request.user)
        return super().form_valid(form)

class ManageLeaveStatusView(LoginRequiredMixin, View):
    def get(self, request, leave_id, action):
        leave = get_object_or_404(LeaveRequest, id=leave_id)
        if action == 'approve': leave.status = 'APPROVED'
        elif action == 'reject': leave.status = 'REJECTED'
        leave.save()
        return redirect('dashboard')