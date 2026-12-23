from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile


class RegistrationForm(UserCreationForm):
    """User registration form with role selection and contact validation."""

    email = forms.EmailField(required=True)
    role = forms.ChoiceField(
        choices=[
            ('STUDENT', 'Student'),
            ('INSTRUCTOR', 'Instructor'),
        ]
    )
    phone = forms.CharField(
        max_length=15,
        required=False,
        help_text='Optional contact number (digits, +, -, or spaces).',
    )

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password1',
            'password2',
        ]

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if not email:
            raise forms.ValidationError('Email address is required.')
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if not phone:
            return ''
        allowed_chars = set('0123456789+-() ')
        if any(ch not in allowed_chars for ch in phone):
            raise forms.ValidationError('Enter a valid phone number.')
        digits = [ch for ch in phone if ch.isdigit()]
        if len(digits) < 7:
            raise forms.ValidationError('Phone number must contain at least 7 digits.')
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        role = self.cleaned_data['role']
        phone = self.cleaned_data['phone']

        if commit:
            user.save()
            Profile.objects.get_or_create(
                user=user,
                defaults={'role': role, 'phone': phone},
            )
        else:
            existing_save_m2m = getattr(self, 'save_m2m', None)

            def save_m2m_with_profile():
                if existing_save_m2m:
                    existing_save_m2m()
                if user.pk:
                    Profile.objects.get_or_create(
                        user=user,
                        defaults={'role': role, 'phone': phone},
                    )

            self.save_m2m = save_m2m_with_profile

        return user
