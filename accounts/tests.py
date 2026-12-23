from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .forms import RegistrationForm
from .models import Profile


class AccountsTests(TestCase):
    """Tests for registration, duplicate email validation, login/logout, and roles."""

    def test_register_page_loads_without_debug_or_broken_links(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'REGISTRATION TEMPLATE LOADED')
        self.assertContains(response, f'href="{reverse("login")}"')

    def test_student_registration_creates_user_and_profile(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'student_test',
                'email': 'StudentTest@Example.com',
                'role': 'STUDENT',
                'phone': '+1 555-123-4567',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            },
        )
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(username='student_test')
        self.assertEqual(user.email, 'studenttest@example.com')
        profile = Profile.objects.get(user=user)
        self.assertEqual(profile.role, 'STUDENT')
        self.assertEqual(profile.phone, '+1 555-123-4567')

    def test_instructor_registration_creates_instructor_profile(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'instructor_test',
                'email': 'instructor@example.com',
                'role': 'INSTRUCTOR',
                'phone': '',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            },
        )
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(username='instructor_test')
        self.assertEqual(user.profile.role, 'INSTRUCTOR')

    def test_duplicate_email_validation_is_case_insensitive(self):
        User.objects.create_user(
            username='existing_user',
            email='dup@example.com',
            password='StrongPass123!',
        )
        response = self.client.post(
            reverse('register'),
            {
                'username': 'new_user',
                'email': 'DUP@example.com',
                'role': 'STUDENT',
                'phone': '',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'An account with this email already exists.')
        self.assertFalse(User.objects.filter(username='new_user').exists())

    def test_registration_form_commit_false_handling(self):
        form = RegistrationForm(
            data={
                'username': 'deferred_user',
                'email': 'deferred@example.com',
                'role': 'INSTRUCTOR',
                'phone': '1234567',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save(commit=False)
        self.assertIsNone(user.pk)
        user.save()
        form.save_m2m()
        self.assertEqual(Profile.objects.get(user=user).role, 'INSTRUCTOR')

    def test_login_and_logout_flow(self):
        user = User.objects.create_user(
            username='login_user',
            email='login@example.com',
            password='StrongPass123!',
        )
        Profile.objects.create(user=user, role='STUDENT')

        login_response = self.client.post(
            reverse('login'),
            {'username': 'login_user', 'password': 'StrongPass123!'},
        )
        self.assertRedirects(login_response, reverse('dashboard'))

        # Authenticated users visiting register/login redirect to dashboard
        self.assertRedirects(self.client.get(reverse('register')), reverse('dashboard'))
        self.assertRedirects(self.client.get(reverse('login')), reverse('dashboard'))

        logout_response = self.client.post(reverse('logout'))
        self.assertRedirects(logout_response, reverse('login'))
