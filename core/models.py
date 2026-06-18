from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from decimal import Decimal

# =========================================================================
# CONCEPT 1: CUSTOM IDENTITY ENGINE (AbstractUser Inheritance)
# KYU? Real enterprise systems ke liye authentication aur custom user roles.
# =========================================================================
class CustomUser(AbstractUser):
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    is_hr = models.BooleanField(default=False)
    is_manager = models.BooleanField(default=False)
    is_team_lead = models.BooleanField(default=False)

    def __str__(self):
        role = "Employee"
        if self.is_hr:
            role = "HR Admin"
        elif self.is_manager:
            role = "Project Manager"
        elif self.is_team_lead:
            role = "Team Lead"
        return f"{self.username} ({role})"


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name


class EmployeeProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name="profile")
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="employees")
    designation = models.CharField(max_length=100, blank=True, null=True)
    joining_date = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.designation or 'No Designation'}"


class Project(models.Model):
    title = models.CharField(max_length=200, unique=True)
    description = models.TextField()
    manager = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name="managed_projects")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


# =========================================================================
# NEW: SPRINT MODEL (Jira Style Backlog Management)
# KYU? Dashboard par bheed kam karne aur tasks ko iterative chunks mein baantne ke liye.
# =========================================================================
class Sprint(models.Model):
    name = models.CharField(max_length=100)  # e.g., "Sprint 1: Core Auth"
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({'Active' if self.is_active else 'Inactive'})"


# =========================================================================
# CONCEPT 2: STATE MACHINE PIPELINE & JIRA UPDATES (Merged Correctly)
# KYU? Status choices, priority, sprint link, aur time logging data layer.
# =========================================================================
class Ticket(models.Model):
    class StatusChoices(models.TextChoices):
        TODO = "TODO", "To Do"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        DONE = "DONE", "Done"

    class PriorityChoices(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    title = models.CharField(max_length=200)
    description = models.TextField()
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="tickets")
    assigned_to = models.ForeignKey(EmployeeProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name="tickets")
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name="created_tickets")
    
    # Core States
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.TODO)
    priority = models.CharField(max_length=20, choices=PriorityChoices.choices, default=PriorityChoices.MEDIUM)
    
    # Jira Advanced Integrations
    sprint = models.ForeignKey(Sprint, on_delete=models.SET_NULL, null=True, blank=True, related_name='tickets')
    estimated_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    actual_hours_spent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"[{self.project.title}] {self.title} - {self.status}"


# CONCEPT 3: AUDITING DISCUSSION THREAD
class TicketComment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    comment_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.author.username} on {self.ticket.title}"


# CONCEPT 4: POLYMORPHIC FILE STORAGE PIPELINE
class TicketAttachment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="attachments")
    uploaded_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    file = models.FileField(upload_to='ticket_attachments/')
    uploaded_at = models.DateTimeField(auto_now_add=True)


# =========================================================================
# CONCEPT 5: BIOMETRIC LOCK / TIMESTAMPS ATTENDANCE ENGINE
# =========================================================================
class Attendance(models.Model):
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name="attendance_records")
    date = models.DateField(auto_now_add=True)
    clock_in = models.TimeField(null=True, blank=True)
    clock_out = models.TimeField(null=True, blank=True)
    
    status = models.CharField(
        max_length=15, 
        choices=[('PRESENT', '🟢 Present'), ('ABSENT', '🔴 Absent'), ('LATE', '🟡 Late')], 
        default='PRESENT'
    )

    class Meta:
        unique_together = ('employee', 'date')

    def __str__(self):
        return f"{self.employee.user.username} - {self.date} -> Status: {self.status}"


class LeaveRequest(models.Model):
    STATUS_CHOICES = [
        ('PENDING', '⏳ Pending Approval'),
        ('APPROVED', '✅ Approved'),
        ('REJECTED', '❌ Rejected'),
    ]
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name='leaves')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(max_length=500)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.employee.user.username} - {self.start_date} to {self.end_date}"


# =========================================================================
# CONCEPT 6: PAYROLL / SALARY ENGINE (EMS System)
# =========================================================================
class Payroll(models.Model):
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name="payrolls")
    month = models.IntegerField()  # e.g., 6 for June
    year = models.IntegerField()   # e.g., 2026
    base_salary = models.DecimalField(max_digits=10, decimal_places=2, default=50000.00)
    deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    net_payable = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    is_paid = models.BooleanField(default=False)

    def calculate_salary(self, total_absents):
        """Deduction logic based on daily tracking metrics"""
        per_day = self.base_salary / Decimal('30')
        self.deductions = per_day * Decimal(total_absents)
        self.net_payable = self.base_salary - self.deductions
        self.save()

    def __str__(self):
        return f"Payroll {self.month}/{self.year} - {self.employee.user.username} (Paid: {self.is_paid})"
    
    