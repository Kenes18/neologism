from django.shortcuts import render

# Create your views here.
from django.shortcuts import render

def home(request):
    return render(request, "core/home.html")

def about(request):
    return render(request, "core/about.html")

def page_not_found_view(request, exception):
    return render(request, "errors/404.html", status=404)

def server_error_view(request):
    return render(request, "errors/500.html", status=500)