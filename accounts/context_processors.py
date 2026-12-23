from .models import Profile


def user_profile(request):
    """Expose the authenticated user's Profile safely to all templates."""
    if hasattr(request, 'user') and request.user.is_authenticated:
        return {
            'current_profile': Profile.objects.filter(user=request.user).first(),
        }
    return {'current_profile': None}
