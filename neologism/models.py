from django.conf import settings
from django.db import models

class Neologism(models.Model):
    word_cyr = models.CharField(max_length=100)
    word_lat = models.CharField(max_length=100)
    meaning = models.TextField()
    example = models.TextField()
    topic = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='user_neologisms',  
        null=True,
        blank=True
    )

    def __str__(self):
        return self.word_cyr
