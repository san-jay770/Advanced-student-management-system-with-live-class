from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from accounts.models import Profile
from courses.models import Course
from .models import LiveClass
from .forms import LiveClassForm


@login_required
def live_class_list(request):
    """List live classes scoped by the user's role."""
    profile = Profile.objects.filter(user=request.user).first()

    if profile and profile.role == 'INSTRUCTOR':
        live_classes = LiveClass.objects.filter(
            instructor=request.user
        ).select_related('course', 'instructor').order_by('scheduled_at')
    elif profile and profile.role == 'STUDENT':
        live_classes = LiveClass.objects.filter(
            course__enrollment__student=request.user,
            course__is_published=True,
        ).select_related('course', 'instructor').distinct().order_by('scheduled_at')
    elif request.user.is_superuser:
        live_classes = LiveClass.objects.all().select_related(
            'course', 'instructor'
        ).order_by('scheduled_at')
    else:
        live_classes = LiveClass.objects.none()
        messages.info(request, 'No student or instructor profile is assigned to your account.')

    return render(request, 'classrooms/live_class_list.html', {
        'live_classes': live_classes,
        'profile': profile,
        'now': timezone.now(),
    })


@login_required
def create_live_class(request):
    """Allow instructors to schedule a live class for one of their own courses."""
    profile = Profile.objects.filter(user=request.user).first()

    if not profile or profile.role != 'INSTRUCTOR':
        messages.error(request, 'Only instructors can create live classes.')
        return redirect('live_class_list')

    has_courses = Course.objects.filter(instructor=request.user).exists()

    if request.method == 'POST':
        form = LiveClassForm(request.POST, instructor=request.user)

        if form.is_valid():
            live_class = form.save(commit=False)
            if live_class.course.instructor != request.user:
                messages.error(request, 'You can only create live classes for your own courses.')
                return redirect('create_live_class')

            live_class.instructor = request.user
            live_class.save()

            messages.success(request, f'Live class "{live_class.title}" created successfully!')
            return redirect('live_class_list')

        messages.error(request, 'Please correct the errors below.')
    else:
        form = LiveClassForm(instructor=request.user)

    return render(request, 'classrooms/create_live_class.html', {
        'form': form,
        'has_courses': has_courses,
    })
