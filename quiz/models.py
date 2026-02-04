from django.db import models
from django.conf import settings
from wordlab.models import Word

class QuizSession(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,   
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    score = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Quiz by {self.user or 'Anonymous'} — {self.score}/{self.total}"
