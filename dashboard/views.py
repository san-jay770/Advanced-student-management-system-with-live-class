from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from accounts.models import Profile
from courses.models import Course, Enrollment
from classrooms.models import LiveClass


def home(request):
    """Public landing page showing featured published courses and quick actions."""
    featured_courses = Course.objects.filter(
        is_published=True
    ).select_related('instructor').order_by('-created_at')[:6]
    profile = None
    if request.user.is_authenticated:
        profile = Profile.objects.filter(user=request.user).first()

    return render(request, 'dashboard/home.html', {
        'featured_courses': featured_courses,
        'profile': profile,
        'total_courses': Course.objects.filter(is_published=True).count(),
        'total_live_classes': LiveClass.objects.filter(scheduled_at__gte=timezone.now()).count(),
    })


@login_required
def dashboard(request):
    """Role-based dashboard for students, instructors, and superusers."""
    profile = Profile.objects.filter(user=request.user).first()
    now = timezone.now()

    if profile is None:
        return render(request, 'dashboard/no_profile.html', {
            'is_superuser': request.user.is_superuser,
            'total_courses': Course.objects.count(),
            'total_live_classes': LiveClass.objects.count(),
        })

    if profile.role == 'STUDENT':
        enrollments = Enrollment.objects.filter(
            student=request.user
        ).select_related('course', 'course__instructor').order_by('-enrolled_at')

        upcoming_live_classes = LiveClass.objects.filter(
            course__enrollment__student=request.user,
            course__is_published=True,
            scheduled_at__gte=now,
        ).select_related('course', 'instructor').distinct().order_by('scheduled_at')

        return render(request, 'dashboard/student.html', {
            'profile': profile,
            'enrollments': enrollments,
            'upcoming_live_classes': upcoming_live_classes,
            'now': now,
        })

    if profile.role == 'INSTRUCTOR':
        courses = Course.objects.filter(
            instructor=request.user
        ).order_by('-created_at')

        live_classes = LiveClass.objects.filter(
            instructor=request.user
        ).select_related('course').order_by('scheduled_at')

        upcoming_live_classes = live_classes.filter(scheduled_at__gte=now)

        return render(request, 'dashboard/instructor.html', {
            'profile': profile,
            'courses': courses,
            'live_classes': live_classes,
            'upcoming_live_classes': upcoming_live_classes,
            'now': now,
        })

    return render(request, 'dashboard/no_profile.html', {
        'is_superuser': request.user.is_superuser,
        'invalid_role': profile.role,
        'total_courses': Course.objects.count(),
        'total_live_classes': LiveClass.objects.count(),
    })
