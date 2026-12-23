from django import forms
from .models import Course


class CourseForm(forms.ModelForm):
    """Form for instructors to create and edit courses."""

    class Meta:
        model = Course
        fields = [
            'title',
            'description',
            'is_published',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Python Full Stack Development'}),
            'description': forms.Textarea(
                attrs={'rows': 4, 'placeholder': 'Describe what students will learn in this course...'}
            ),
        }

    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()
        if not title:
            raise forms.ValidationError('Course title cannot be empty.')
        return title

    def clean_description(self):
        description = self.cleaned_data.get('description', '').strip()
        if not description:
            raise forms.ValidationError('Course description cannot be empty.')
        return description
