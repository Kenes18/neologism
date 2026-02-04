from django.conf import settings
from django.db import models
from django.utils import timezone


User = settings.AUTH_USER_MODEL


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    offense_count = models.IntegerField(default=0)
    muted_until = models.DateTimeField(null=True, blank=True)

    @property
    def is_muted(self) -> bool:
        """Аккаунт заблокирован до указанного времени."""
        return bool(self.muted_until and self.muted_until > timezone.now())

    def __str__(self):
        return f"{self.user.username} ({'Muted' if self.is_muted else 'Active'})"

class Word(models.Model):
    term_kk = models.CharField(max_length=120)
    term_lat = models.CharField(max_length=120, blank=True)
    meaning = models.TextField()
    example = models.TextField(blank=True)
    author = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    likes = models.IntegerField(default=0)
    dislikes = models.IntegerField(default=0)

    class Meta:
        ordering = ['-created_at']

class Reaction(models.Model):
    LIKE, DISLIKE = 1, -1
    VALUE_CHOICES = [(LIKE, 'like'), (DISLIKE, 'dislike')]
    word = models.ForeignKey(Word, related_name='reactions', on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    value = models.SmallIntegerField(choices=VALUE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('word','user')  

class Comment(models.Model):
    word = models.ForeignKey(Word, related_name='comments', on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    is_shadowed = models.BooleanField(default=False)  
    created_at = models.DateTimeField(auto_now_add=True)
