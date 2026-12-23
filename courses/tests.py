from datetime import timedelta
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from accounts.models import Profile
from classrooms.models import LiveClass
from .models import Course, Enrollment


class CoursesTests(TestCase):
    """Tests for course listing, detail visibility, creation, editing, and enrollment."""

    @classmethod
    def setUpTestData(cls):
        cls.instructor_a = User.objects.create_user(
            username='inst_a', email='insta@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.instructor_a, role='INSTRUCTOR')

        cls.instructor_b = User.objects.create_user(
            username='inst_b', email='instb@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.instructor_b, role='INSTRUCTOR')

        cls.student = User.objects.create_user(
            username='stud_1', email='stud1@example.com', password='Password123!'
        )
        Profile.objects.create(user=cls.student, role='STUDENT')

        cls.published_course = Course.objects.create(
            title='Django Mastery',
            description='Learn Django from scratch.',
            instructor=cls.instructor_a,
            is_published=True,
        )
        cls.draft_course = Course.objects.create(
            title='Secret Draft Course',
            description='Not published yet.',
            instructor=cls.instructor_a,
            is_published=False,
        )

    def test_course_list_shows_only_published_courses_and_descriptions(self):
        response = self.client.get(reverse('course_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Django Mastery')
        self.assertContains(response, 'Learn Django from scratch.')
        self.assertNotContains(response, 'Secret Draft Course')

    def test_unpublished_course_detail_only_visible_to_owner(self):
        url = reverse('course_detail', args=[self.draft_course.id])
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.student)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.instructor_b)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.instructor_a)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Secret Draft Course')

    def test_instructor_can_create_and_edit_own_course(self):
        self.client.force_login(self.instructor_a)
        create_resp = self.client.post(
            reverse('create_course'),
            {
                'title': 'New Draft Course',
                'description': 'Draft description',
                'is_published': False,
            },
        )
        created_course = Course.objects.get(title='New Draft Course')
        self.assertRedirects(create_resp, reverse('course_detail', args=[created_course.id]))

        edit_resp = self.client.post(
            reverse('edit_course', args=[created_course.id]),
            {
                'title': 'Updated Course',
                'description': 'Updated description',
                'is_published': True,
            },
        )
        self.assertRedirects(edit_resp, reverse('course_detail', args=[created_course.id]))
        created_course.refresh_from_db()
        self.assertEqual(created_course.title, 'Updated Course')
        self.assertTrue(created_course.is_published)

    def test_student_cannot_create_course_and_other_instructor_cannot_edit(self):
        self.client.force_login(self.student)
        resp = self.client.post(
            reverse('create_course'),
            {'title': 'Hack Course', 'description': 'Nope', 'is_published': True},
        )
        self.assertRedirects(resp, reverse('course_list'))
        self.assertFalse(Course.objects.filter(title='Hack Course').exists())

        self.client.force_login(self.instructor_b)
        edit_resp = self.client.post(
            reverse('edit_course', args=[self.published_course.id]),
            {'title': 'Hijacked', 'description': 'Nope', 'is_published': True},
        )
        self.assertRedirects(edit_resp, reverse('course_list'))
        self.published_course.refresh_from_db()
        self.assertEqual(self.published_course.title, 'Django Mastery')

    def test_student_enrollment_and_duplicate_prevention(self):
        self.client.force_login(self.student)
        enroll_url = reverse('enroll_course', args=[self.published_course.id])

        resp1 = self.client.post(enroll_url, follow=True)
        self.assertEqual(resp1.status_code, 200)
        self.assertEqual(Enrollment.objects.filter(student=self.student, course=self.published_course).count(), 1)
        self.assertContains(resp1, 'Successfully enrolled')

        resp2 = self.client.post(enroll_url, follow=True)
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(Enrollment.objects.filter(student=self.student, course=self.published_course).count(), 1)
        self.assertContains(resp2, 'already enrolled')

        with self.assertRaises(IntegrityError):
            Enrollment.objects.create(student=self.student, course=self.published_course)

    def test_instructor_and_anonymous_cannot_enroll(self):
        enroll_url = reverse('enroll_course', args=[self.published_course.id])
        anon_resp = self.client.post(enroll_url)
        self.assertRedirects(anon_resp, f"{reverse('login')}?next={enroll_url}")

        self.client.force_login(self.instructor_a)
        inst_resp = self.client.post(enroll_url, follow=True)
        self.assertContains(inst_resp, 'Only students can enroll')
        self.assertFalse(Enrollment.objects.filter(student=self.instructor_a).exists())

    def test_course_detail_hides_live_classes_from_non_enrolled_student(self):
        LiveClass.objects.create(
            title='Members Only Live',
            description='Live Q&A',
            course=self.published_course,
            instructor=self.instructor_a,
            scheduled_at=timezone.now() + timedelta(days=1),
            meeting_link='https://meet.example.com/room-1',
        )
        detail_url = reverse('course_detail', args=[self.published_course.id])

        self.client.force_login(self.student)
        resp_before = self.client.get(detail_url)
        self.assertNotContains(resp_before, 'https://meet.example.com/room-1')

        Enrollment.objects.create(student=self.student, course=self.published_course)
        resp_after = self.client.get(detail_url)
        self.assertContains(resp_after, 'https://meet.example.com/room-1')
        self.assertContains(resp_after, 'rel="noopener noreferrer"')
