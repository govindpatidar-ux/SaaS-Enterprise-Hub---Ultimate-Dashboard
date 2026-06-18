from .models import Ticket

def global_ticket_counter(request):
    if request.user.is_authenticated and hasattr(request.user, 'profile'):
        # Fixed: Sync status query parameter with core choices schema limits
        todo_count = Ticket.objects.filter(assigned_to=request.user.profile, status=Ticket.StatusChoices.TODO).count()
        return {'global_todo_tickets_count': todo_count}
    return {'global_todo_tickets_count': 0}