from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from accounts.models import Profile
from courses.models import Course, Enrollment
from .forms import LiveClassForm
from .models import LiveClass


class LiveClassTests(TestCase):
    """Tests for live class security, validation, and role-scoped visibility."""

    @classmethod
    def setUpTestData(cls):
        cls.instructor_a = User.objects.create_user(
            username='lc_inst_a', email='lc_insta@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.instructor_a, role='INSTRUCTOR')

        cls.instructor_b = User.objects.create_user(
            username='lc_inst_b', email='lc_instb@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.instructor_b, role='INSTRUCTOR')

        cls.student_enrolled = User.objects.create_user(
            username='lc_stud_1', email='lc_stud1@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.student_enrolled, role='STUDENT')

        cls.student_other = User.objects.create_user(
            username='lc_stud_2', email='lc_stud2@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.student_other, role='STUDENT')

        cls.course_a = Course.objects.create(
            title='Course A',
            description='Course A description',
            instructor=cls.instructor_a,
            is_published=True,
        )
        cls.course_b = Course.objects.create(
            title='Course B',
            description='Course B description',
            instructor=cls.instructor_b,
            is_published=True,
        )
        Enrollment.objects.create(student=cls.student_enrolled, course=cls.course_a)

    def test_student_cannot_create_live_class(self):
        self.client.force_login(self.student_enrolled)
        resp = self.client.get(reverse('create_live_class'), follow=True)
        self.assertRedirects(resp, reverse('live_class_list'))
        self.assertContains(resp, 'Only instructors can create live classes.')

        post_resp = self.client.post(
            reverse('create_live_class'),
            {
                'title': 'Unauthorized Live',
                'description': 'Test',
                'course': self.course_a.id,
                'scheduled_at': (timezone.now() + timedelta(days=2)).strftime('%Y-%m-%dT%H:%M'),
                'meeting_link': 'https://meet.example.com/unauth',
            },
        )
        self.assertRedirects(post_resp, reverse('live_class_list'))
        self.assertFalse(LiveClass.objects.filter(title='Unauthorized Live').exists())

    def test_instructor_cannot_create_live_class_for_another_instructors_course(self):
        form = LiveClassForm(instructor=self.instructor_a)
        self.assertEqual(list(form.fields['course'].queryset), [self.course_a])

        self.client.force_login(self.instructor_a)
        resp = self.client.post(
            reverse('create_live_class'),
            {
                'title': 'Cross Instructor Class',
                'description': 'Should fail',
                'course': self.course_b.id,
                'scheduled_at': (timezone.now() + timedelta(days=2)).strftime('%Y-%m-%dT%H:%M'),
                'meeting_link': 'https://meet.example.com/cross',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(LiveClass.objects.filter(title='Cross Instructor Class').exists())

    def test_instructor_can_create_valid_live_class(self):
        self.client.force_login(self.instructor_a)
        future_dt = (timezone.now() + timedelta(days=3)).strftime('%Y-%m-%dT%H:%M')
        resp = self.client.post(
            reverse('create_live_class'),
            {
                'title': 'Django Live Workshop',
                'description': 'Deep dive into views and forms.',
                'course': self.course_a.id,
                'scheduled_at': future_dt,
                'meeting_link': 'https://meet.google.com/abc-defg-hij',
            },
            follow=True,
        )
        self.assertRedirects(resp, reverse('live_class_list'))
        self.assertContains(resp, 'created successfully')
        self.assertContains(resp, 'Django Live Workshop')
        self.assertContains(resp, 'rel="noopener noreferrer"')

    def test_future_date_and_http_url_validation(self):
        past_dt = (timezone.now() - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        form_past = LiveClassForm(
            data={
                'title': 'Past Class',
                'description': 'Desc',
                'course': self.course_a.id,
                'scheduled_at': past_dt,
                'meeting_link': 'https://meet.example.com/ok',
            },
            instructor=self.instructor_a,
        )
        self.assertFalse(form_past.is_valid())
        self.assertIn('scheduled_at', form_past.errors)

        future_dt = (timezone.now() + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        form_bad_url = LiveClassForm(
            data={
                'title': 'Bad URL Class',
                'description': 'Desc',
                'course': self.course_a.id,
                'scheduled_at': future_dt,
                'meeting_link': 'ftp://files.example.com/session',
            },
            instructor=self.instructor_a,
        )
        self.assertFalse(form_bad_url.is_valid())
        self.assertIn('meeting_link', form_bad_url.errors)

    def test_live_class_list_is_scoped_by_enrollment_and_ownership(self):
        future = timezone.now() + timedelta(days=2)
        lc_a = LiveClass.objects.create(
            title='Course A Session',
            description='For Course A',
            course=self.course_a,
            instructor=self.instructor_a,
            scheduled_at=future,
            meeting_link='https://meet.example.com/a',
        )
        lc_b = LiveClass.objects.create(
            title='Course B Session',
            description='For Course B',
            course=self.course_b,
            instructor=self.instructor_b,
            scheduled_at=future,
            meeting_link='https://meet.example.com/b',
        )

        # Enrolled student sees only Course A session
        self.client.force_login(self.student_enrolled)
        resp_s1 = self.client.get(reverse('live_class_list'))
        self.assertContains(resp_s1, lc_a.title)
        self.assertNotContains(resp_s1, lc_b.title)

        # Non-enrolled student sees neither
        self.client.force_login(self.student_other)
        resp_s2 = self.client.get(reverse('live_class_list'))
        self.assertNotContains(resp_s2, lc_a.title)
        self.assertNotContains(resp_s2, lc_b.title)

        # Instructor A sees only their own live class
        self.client.force_login(self.instructor_a)
        resp_i1 = self.client.get(reverse('live_class_list'))
        self.assertContains(resp_i1, lc_a.title)
        self.assertNotContains(resp_i1, lc_b.title)
