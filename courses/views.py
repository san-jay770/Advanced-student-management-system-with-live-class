from django.http import Http404
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from accounts.models import Profile
from courses.forms import CourseForm
from .models import Course, Enrollment


def course_list(request):
    """List all published courses."""
    courses = Course.objects.filter(is_published=True).select_related('instructor').order_by('-created_at')
    profile = None
    enrolled_course_ids = set()

    if request.user.is_authenticated:
        profile = Profile.objects.filter(user=request.user).first()
        enrolled_course_ids = set(
            Enrollment.objects.filter(student=request.user).values_list('course_id', flat=True)
        )

    return render(request, 'courses/course_list.html', {
        'courses': courses,
        'profile': profile,
        'enrolled_course_ids': enrolled_course_ids,
    })


def course_detail(request, course_id):
    """Display course details and authorized live classes."""
    course = get_object_or_404(Course.objects.select_related('instructor'), id=course_id)
    is_owner = request.user.is_authenticated and course.instructor == request.user
    is_admin = request.user.is_authenticated and request.user.is_superuser

    if not course.is_published and not (is_owner or is_admin):
        raise Http404('Course not found.')

    profile = None
    is_enrolled = False
    can_view_live_classes = False
    live_classes = []

    if request.user.is_authenticated:
        profile = Profile.objects.filter(user=request.user).first()
        is_enrolled = Enrollment.objects.filter(
            student=request.user,
            course=course,
        ).exists()
        can_view_live_classes = is_owner or is_admin or (
            profile is not None and profile.role == 'STUDENT' and is_enrolled
        )
        if can_view_live_classes:
            live_classes = course.live_classes.select_related('instructor').order_by('scheduled_at')

    return render(request, 'courses/course_detail.html', {
        'course': course,
        'profile': profile,
        'is_enrolled': is_enrolled,
        'is_owner': is_owner,
        'can_view_live_classes': can_view_live_classes,
        'live_classes': live_classes,
        'now': timezone.now(),
    })


@login_required
def enroll_course(request, course_id):
    """Enroll an authenticated student into a published course."""
    if request.method != 'POST':
        return redirect('course_detail', course_id=course_id)

    course = get_object_or_404(
        Course,
        id=course_id,
        is_published=True,
    )

    profile = Profile.objects.filter(user=request.user).first()

    if not profile or profile.role != 'STUDENT':
        messages.error(request, 'Only students can enroll in courses.')
        return redirect('course_detail', course_id=course.id)

    enrollment, created = Enrollment.objects.get_or_create(
        student=request.user,
        course=course,
    )

    if created:
        messages.success(request, f'Successfully enrolled in "{course.title}"!')
    else:
        messages.info(request, f'You are already enrolled in "{course.title}".')

    return redirect('course_detail', course_id=course.id)


@login_required
def create_course(request):
    """Allow instructors to create a new course."""
    profile = Profile.objects.filter(user=request.user).first()

    if not profile or profile.role != 'INSTRUCTOR':
        messages.error(request, 'Only instructors can create courses.')
        return redirect('course_list')

    if request.method == 'POST':
        form = CourseForm(request.POST)

        if form.is_valid():
            course = form.save(commit=False)
            course.instructor = request.user
            course.save()

            messages.success(request, f'Course "{course.title}" created successfully!')
            return redirect('course_detail', course_id=course.id)
        messages.error(request, 'Please correct the errors below.')
    else:
        form = CourseForm()

    return render(
        request,
        'courses/create_course.html',
        {'form': form, 'is_edit': False},
    )


@login_required
def edit_course(request, course_id):
    """Allow an instructor to edit their own course."""
    course = get_object_or_404(Course, id=course_id)
    profile = Profile.objects.filter(user=request.user).first()

    if not profile or profile.role != 'INSTRUCTOR' or course.instructor != request.user:
        messages.error(request, 'You do not have permission to edit this course.')
        return redirect('course_list')

    if request.method == 'POST':
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, f'Course "{course.title}" updated successfully!')
            return redirect('course_detail', course_id=course.id)
        messages.error(request, 'Please correct the errors below.')
    else:
        form = CourseForm(instance=course)

    return render(
        request,
        'courses/create_course.html',
        {'form': form, 'course': course, 'is_edit': True},
    )
