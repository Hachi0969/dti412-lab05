from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .models import CustomUser, InternshipRequest

PASSWORD = 'Str0ng-Pass!23'


def make_user(name, group):
    user = CustomUser.objects.create_user(name, password=PASSWORD)
    user.groups.add(Group.objects.get_or_create(name=group)[0])
    return user


class ChallengeTests(TestCase):
    def setUp(self):
        self.student = make_user('stu', 'Student')
        self.lecturer = make_user('lec', 'Lecturer')
        self.admin = make_user('adm', 'Admin')

    def test_profile_requires_login(self):
        response = self.client.get(reverse('profile'))
        self.assertRedirects(response, '/login/?next=/profile/')
        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse('profile')), 'Student')

    def test_register_then_log_in(self):
        data = {'username': 'newbie', 'email': 'n@example.com', 'student_id': 'STD0000009',
                'faculty': 'IT', 'password1': PASSWORD, 'password2': PASSWORD}
        self.assertRedirects(self.client.post(reverse('register'), data), reverse('login'))
        user = CustomUser.objects.get(username='newbie')
        self.assertEqual(list(user.groups.values_list('name', flat=True)), ['Student'])
        self.assertTrue(self.client.login(username='newbie', password=PASSWORD))
        data['username'] = 'other'  # same student ID again
        self.assertContains(self.client.post(reverse('register'), data), 'already registered')

    def test_dashboard_changes_with_role(self):
        for user, shown in ((self.student, 'My Requests'), (self.lecturer, 'Review Queue'),
                            (self.admin, 'User Controls')):
            self.client.force_login(user)
            page = self.client.get(reverse('dashboard'))
            self.assertContains(page, shown)
            if user == self.student:
                self.assertNotContains(page, 'Review Queue')
                self.assertNotContains(page, 'User Controls')

    def test_only_students_create_requests(self):
        data = {'company_name': 'TechCorp', 'position': 'Intern'}
        self.client.force_login(self.lecturer)
        self.assertEqual(self.client.post(reverse('create_request'), data).status_code, 403)
        self.client.force_login(self.student)
        self.client.post(reverse('create_request'), data)
        item = InternshipRequest.objects.get()
        self.assertEqual((item.student, item.status), (self.student, 'PENDING'))

    def test_review_permissions(self):
        item = InternshipRequest.objects.create(student=self.student, company_name='A', position='B')
        url = reverse('review_request', args=[item.pk, 'approve'])
        self.client.force_login(self.student)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertEqual(self.client.get(reverse('lecturer_dashboard')).status_code, 403)
        self.client.force_login(self.lecturer)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        item.refresh_from_db()
        self.assertEqual(item.status, 'APPROVED')
