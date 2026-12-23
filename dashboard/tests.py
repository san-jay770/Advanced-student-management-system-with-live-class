from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from accounts.models import Profile
from classrooms.models import LiveClass
from courses.models import Course, Enrollment


class DashboardTests(TestCase):
    """Tests for home page, role-based dashboards, and missing-profile safety."""

    @classmethod
    def setUpTestData(cls):
        cls.instructor = User.objects.create_user(
            username='dash_inst', email='dash_inst@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.instructor, role='INSTRUCTOR')

        cls.other_instructor = User.objects.create_user(
            username='dash_other_inst', email='dash_other@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.other_instructor, role='INSTRUCTOR')

        cls.student = User.objects.create_user(
            username='dash_stud', email='dash_stud@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.student, role='STUDENT')

        cls.superuser = User.objects.create_superuser(
            username='dash_admin', email='admin@example.com', password='Password123!'
        )

        cls.course_enrolled = Course.objects.create(
            title='Enrolled Course',
            description='Student is enrolled here.',
            instructor=cls.instructor,
            is_published=True,
        )
        cls.course_other = Course.objects.create(
            title='Other Course',
            description='Not enrolled.',
            instructor=cls.other_instructor,
            is_published=True,
        )
        Enrollment.objects.create(student=cls.student, course=cls.course_enrolled)

        cls.upcoming_enrolled_lc = LiveClass.objects.create(
            title='Upcoming Enrolled Live',
            description='Upcoming session.',
            course=cls.course_enrolled,
            instructor=cls.instructor,
            scheduled_at=timezone.now() + timedelta(days=1),
            meeting_link='https://meet.example.com/enrolled',
        )
        cls.past_enrolled_lc = LiveClass.objects.create(
            title='Past Enrolled Live',
            description='Past session.',
            course=cls.course_enrolled,
            instructor=cls.instructor,
            scheduled_at=timezone.now() - timedelta(days=1),
            meeting_link='https://meet.example.com/past',
        )
        cls.other_lc = LiveClass.objects.create(
            title='Other Instructor Live',
            description='Not enrolled.',
            course=cls.course_other,
            instructor=cls.other_instructor,
            scheduled_at=timezone.now() + timedelta(days=1),
            meeting_link='https://meet.example.com/other',
        )

    def test_home_page_loads_successfully(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Enrolled Course')

    def test_student_dashboard_shows_enrolled_courses_and_upcoming_live_classes(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Student Dashboard')
        self.assertContains(response, 'Enrolled Course')
        self.assertContains(response, 'Upcoming Enrolled Live')
        self.assertNotContains(response, 'Past Enrolled Live')
        self.assertNotContains(response, 'Other Instructor Live')

    def test_instructor_dashboard_shows_owned_courses_and_live_classes(self):
        self.client.force_login(self.instructor)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Instructor Dashboard')
        self.assertContains(response, 'Enrolled Course')
        self.assertContains(response, 'Upcoming Enrolled Live')
        self.assertNotContains(response, 'Other Course')
        self.assertNotContains(response, 'Other Instructor Live')

    def test_superuser_without_profile_does_not_500(self):
        self.client.force_login(self.superuser)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Administrator Account')

    def test_user_with_invalid_role_does_not_render_instructor_dashboard(self):
        weird_user = User.objects.create_user(
            username='weird_role', email='weird@example.com', password='Password123!'
        )
        Profile.objects.create(user=weird_user, role='UNKNOWN')
        self.client.force_login(weird_user)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Profile Setup Incomplete')
        self.assertNotContains(response, 'Instructor Dashboard')
