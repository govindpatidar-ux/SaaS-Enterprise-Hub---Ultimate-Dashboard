from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import CustomUser, EmployeeProfile, Ticket, Project

@receiver(post_save, sender=CustomUser)
def manage_user_profile_and_welcome_ticket(sender, instance, created, **kwargs):
    if created:
        # 1. Auto Profile Creation on Registration
        profile, _ = EmployeeProfile.objects.get_or_create(user=instance)
        
        # 2. Automatically assign a welcome ticket to new employees
        default_project = Project.objects.first()
        if default_project:
            Ticket.objects.create(
                project=default_project,
                title=f"Welcome onboard {instance.username}! Setup Workspace",
                description="Welcome to the SaaS platform. Please set up your local development space.",
                assigned_to=profile,
                priority='LOW',
                status='todo',
                created_by=instance
            )