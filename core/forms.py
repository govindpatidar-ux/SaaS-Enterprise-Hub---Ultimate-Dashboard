from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Ticket, CustomUser, LeaveRequest, EmployeeProfile

# =========================================================================
# 1. SENIOR ENGINE: STANDARDIZED SIGNUP FORM WITH PAYLOAD VALIDATION
# =========================================================================
class CorporateSignupForm(UserCreationForm):
    ROLE_CHOICES = [
        ('DEVELOPER', 'Regular Employee / Developer'),
        ('HR', 'HR Specialist'),
        ('MANAGER', 'Project Manager'),
    ]
    role = forms.ChoiceField(choices=ROLE_CHOICES, required=False)

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ("username", "email") 

    def clean_role(self):
        role = self.cleaned_data.get('role')
        if not role or role not in ['DEVELOPER', 'HR', 'MANAGER']:
            return 'DEVELOPER'
        return role

# =========================================================================
# 2. WORKFLOW ENGINE: AGILE KANBAN TICKET DISPATCHER (UPDATED FOR SPRINT)
# =========================================================================
class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        # FIXED: Added 'sprint' and 'estimated_hours' to fields to match view architecture
        fields = ['project', 'sprint', 'title', 'description', 'assigned_to', 'priority', 'status', 'estimated_hours']

    def __init__(self, *args, **kwargs):
        super(TicketForm, self).__init__(*args, **kwargs)
        if 'assigned_to' in self.fields:
            self.fields['assigned_to'].queryset = self.fields['assigned_to'].queryset.filter(
                user__is_manager=False,
                user__is_superuser=False
            )

    def clean_title(self):
        title = self.cleaned_data.get('title')
        if title and "test" in title.lower():
            raise forms.ValidationError("Bhai, professional system hai! Title mein 'test' likhna mana hai.")
        if title and len(title) < 5:
            raise forms.ValidationError("Ticket ka title kam se kam 5 characters ka hona chahiye!")
        return title

    def clean(self):
        cleaned_data = super().clean()
        priority = cleaned_data.get('priority')
        description = cleaned_data.get('description')

        if priority == 'HIGH' and (not description or len(description) < 20):
            raise forms.ValidationError({
                'description': "Bhai, HIGH priority ticket hai! Description thoda bada dalo (kam se kam 20 characters)."
            })
        return cleaned_data

# =========================================================================
# 3. GOVERNANCE ENGINE: TIME-OFF MANAGEMENT SYSTEM
# =========================================================================
class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ['start_date', 'end_date', 'reason']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date', 'class': 'status-select'}),
            'end_date': forms.DateInput(attrs={'type': 'date', 'class': 'status-select'}),
            'reason': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Bhai, kyun chutti chahiye?'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("Bhai, chutti shuru hone ki tarikh khatam hone ki tarikh ke baad nahi ho sakti!")
        return cleaned_data