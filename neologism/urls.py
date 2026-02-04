from django.urls import path
from . import views

app_name = "neologism"

urlpatterns = [
    path("", views.neologism_home, name="neologism_home"),
]
