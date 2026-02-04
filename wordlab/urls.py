from django.urls import path
from . import views

app_name = "wordlab"

urlpatterns = [
    path("", views.WordListView.as_view(), name="word_list"),
    path("<int:pk>/", views.word_detail, name="word_detail"),
    path("<int:pk>/comment/", views.add_comment, name="add_comment"),
    path("share/", views.share_word, name="share_word"),
    path("<int:pk>/react/", views.react, name="react"),
    path("<int:pk>/delete_comment/", views.delete_comment, name="delete_comment"),
    path("<int:pk>/delete/", views.delete_word, name="delete_word"),
]
