
from django.db import models
from django.contrib.auth.models import User
from courses.models import Course


class LiveClass(models.Model):

    title = models.CharField(max_length=200)

    description = models.TextField()

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='live_classes'
    )

    instructor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_live_classes'
    )

    scheduled_at = models.DateTimeField()

    meeting_link = models.URLField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
