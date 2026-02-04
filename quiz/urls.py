from django.urls import path
from . import views

app_name = "quiz"

urlpatterns = [
    path("", views.quiz_home, name="quiz_home"),
    path("check/", views.quiz_check, name="quiz_check"),
]
