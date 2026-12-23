from urllib.parse import urlparse
from django import forms
from django.utils import timezone
from courses.models import Course
from .models import LiveClass


class LiveClassForm(forms.ModelForm):
    """Form for instructors to schedule live classes for their own courses."""

    def __init__(self, *args, instructor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.instructor = instructor
        if instructor is not None:
            self.fields['course'].queryset = Course.objects.filter(
                instructor=instructor
            ).order_by('title')
        self.fields['scheduled_at'].input_formats = [
            '%Y-%m-%dT%H:%M',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
        ]

    class Meta:
        model = LiveClass
        fields = [
            'title',
            'description',
            'course',
            'scheduled_at',
            'meeting_link',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Django Live Session 02'}),
            'description': forms.Textarea(
                attrs={'rows': 4, 'placeholder': 'Agenda and topics covered in this live session...'}
            ),
            'scheduled_at': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'meeting_link': forms.URLInput(
                attrs={'placeholder': 'https://meet.google.com/... or https://zoom.us/...'}
            ),
        }

    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()
        if not title:
            raise forms.ValidationError('Live class title cannot be empty.')
        return title

    def clean_description(self):
        description = self.cleaned_data.get('description', '').strip()
        if not description:
            raise forms.ValidationError('Description cannot be empty.')
        return description

    def clean_course(self):
        course = self.cleaned_data.get('course')
        if course is not None and self.instructor is not None and course.instructor != self.instructor:
            raise forms.ValidationError('You can only schedule live classes for your own courses.')
        return course

    def clean_scheduled_at(self):
        scheduled_at = self.cleaned_data.get('scheduled_at')
        if scheduled_at is None:
            return scheduled_at
        if timezone.is_naive(scheduled_at):
            scheduled_at = timezone.make_aware(scheduled_at, timezone.get_current_timezone())
        if scheduled_at <= timezone.now():
            raise forms.ValidationError('Scheduled date and time must be in the future.')
        return scheduled_at

    def clean_meeting_link(self):
        meeting_link = self.cleaned_data.get('meeting_link', '').strip()
        parsed = urlparse(meeting_link)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc:
            raise forms.ValidationError('Meeting link must be a valid http:// or https:// URL.')
        return meeting_link


    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()
        if not title:
            raise forms.ValidationError('Live class title cannot be empty.')
        return title

    def clean_description(self):
        description = self.cleaned_data.get('description', '').strip()
        if not description:
            raise forms.ValidationError('Description cannot be empty.')
        return description

    def clean_course(self):
        course = self.cleaned_data.get('course')
        if course is not None and self.instructor is not None and course.instructor != self.instructor:
            raise forms.ValidationError('You can only schedule live classes for your own courses.')
        return course

    def clean_scheduled_at(self):
        scheduled_at = self.cleaned_data.get('scheduled_at')
        if scheduled_at is None:
            return scheduled_at
        if timezone.is_naive(scheduled_at):
            scheduled_at = timezone.make_aware(scheduled_at, timezone.get_current_timezone())
        if scheduled_at <= timezone.now():
            raise forms.ValidationError('Scheduled date and time must be in the future.')
        return scheduled_at

    def clean_meeting_link(self):
        meeting_link = self.cleaned_data.get('meeting_link', '').strip()
        parsed = urlparse(meeting_link)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc:
            raise forms.ValidationError('Meeting link must be a valid http:// or https:// URL.')
        return meeting_link