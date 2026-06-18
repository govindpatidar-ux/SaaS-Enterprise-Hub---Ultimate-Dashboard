from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import CustomUser, EmployeeProfile, Project, Ticket, Attendance

class EnterpriseHubTestCase(TestCase):
    
    def setUp(self):
        """
        CONCEPT: Atomic Safe Fixture (get_or_create)
        Kyu? OneToOne relation mein Unique Constraint violate na ho, 
        isliye hum existing instance ko fetch karte hain agar wo pehle se register ho.
        """
        self.client = Client()
        
        # 1. Users Create Karte Hain
        self.manager_user = CustomUser.objects.create_user(
            username='vikram_mgr', email='mgr@firm.com', password='password123', is_manager=True
        )
        self.dev_user = CustomUser.objects.create_user(
            username='amit_dev', email='dev@firm.com', password='password123'
        )
        
        # 2. FIXED: create() ki jagah safe look-up engine use kar rahe hain
        self.dev_profile, created = EmployeeProfile.objects.get_or_create(
            user=self.dev_user,
            defaults={'designation': 'Core Engineer'}
        )
        
        # Agar profile views/signals se pehle hi ban gayi thi toh uska designation update kar dete hain testing ke liye
        if not created:
            self.dev_profile.designation = 'Core Engineer'
            self.dev_profile.save()
        
        # 3. Project aur Ticket Seed Karte Hain
        self.project = Project.objects.create(
            title='E-Commerce Module', description='Backend Development', manager=self.manager_user
        )
        self.ticket = Ticket.objects.create(
            title='Fix Auth Bug', description='Session timeout issue',
            project=self.project, assigned_to=self.dev_profile, status=Ticket.StatusChoices.TODO
        )

    def test_developer_clock_in_lifecycle(self):
        """Kyu? Check karna hai ki Developer successfully clock-in kar paa raha hai ya nahi"""
        # Amit Dev se login karo
        self.client.login(username='amit_dev', password='password123')
        
        # Clock-In endpoint par hit karo
        response = self.client.post(reverse('clock_in'))
        
        # Redirect status 302 hona chahiye dashboard par
        self.assertEqual(response.status_code, 302)
        
        # Check karo database mein record bana ya nahi
        today = timezone.now().date()
        attendance_exists = Attendance.objects.filter(employee=self.dev_profile, date=today).exists()
        self.assertTrue(attendance_exists)

    def test_ticket_status_transition_by_owner(self):
        """Kyu? Check karna hai ki assigned dev ticket ka status change kar sakta hai"""
        self.client.login(username='amit_dev', password='password123')
        
        # Ticket status update url par hit karo
        url = reverse('update_ticket_status', kwargs={'ticket_id': self.ticket.id})
        response = self.client.post(url, {'status': 'IN_PROGRESS'})
        
        # Check database update
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.StatusChoices.IN_PROGRESS)

    def test_unauthorized_user_cannot_change_ticket_status(self):
        """
        Kyu? Agar koi dusra user bina assignment ke ticket chhedne ki koshish kare,
        toh status change NAHI hona chahiye (Security Lock).
        """
        # Ek naya unauthorized hacker user banao
        CustomUser.objects.create_user(
            username='hacker_dev', email='hacker@firm.com', password='password123'
        )
        self.client.login(username='hacker_dev', password='password123')
        
        # Yeh hacker Amit ki ticket update karne ki koshish karega
        url = reverse('update_ticket_status', kwargs={'ticket_id': self.ticket.id})
        self.client.post(url, {'status': 'DONE'})
        
        # Database check: Status TODO hi rehna chahiye, change nahi hona chahiye
        self.ticket.refresh_from_db()
        self.assertNotEqual(self.ticket.status, Ticket.StatusChoices.DONE)