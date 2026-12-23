from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib import messages
from .forms import RegistrationForm


def register(request):
    """Register a new student or instructor account and log them in."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f'Welcome, {user.username}! Your account has been created.',
            )
            return redirect('dashboard')
        messages.error(request, 'Please correct the errors below to complete registration.')
    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {
        'form': form,
    })
