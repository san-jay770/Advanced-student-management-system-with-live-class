from django.contrib import admin
from .models import Course, Enrollment


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'instructor',
        'created_at',
        'is_published'
    )

    list_filter = ('is_published', 'created_at')

    search_fields = ('title', 'description')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'course',
        'enrolled_at'
    )

    list_filter = ('enrolled_at',)

    search_fields = (
        'student__username',
        'course__title'
    )