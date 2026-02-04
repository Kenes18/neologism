from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, authenticate, get_user_model
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.core.mail import send_mail
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from django.contrib.auth import logout
from django.views.decorators.http import require_POST



from .forms import UserRegisterForm, EmailLoginForm

User = get_user_model()


def register(request):
    """
    Регистрация через email + пароль.
    """
    if request.method == "POST":
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data["email"].lower()
            if settings.EMAIL_CONFIRMATION_REQUIRED:
                user.is_active = False
            user.save()

            if settings.EMAIL_CONFIRMATION_REQUIRED:
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                confirm_url = request.build_absolute_uri(
                    reverse("accounts:confirm", kwargs={"uidb64": uid, "token": token})
                )
                send_mail(
                    subject="Подтвердите ваш e-mail",
                    message=f"Здравствуйте!\nПерейдите по ссылке, чтобы подтвердить email:\n{confirm_url}",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                )
                messages.success(request, "Проверьте почту: мы отправили ссылку для подтверждения.")
                return redirect("accounts:login")
            else:
                login(request, user)
                messages.success(request, "Добро пожаловать!")
                return redirect(settings.LOGIN_REDIRECT_URL)
    else:
        form = UserRegisterForm()
    return render(request, "account/signup.html", {"form": form})



def login_view(request):
    """
    Вход по E-MAIL + пароль, при этом используем CustomUser.
    """
    if request.method == "POST":
        form = EmailLoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].lower()
            password = form.cleaned_data["password"]

            try:
                user = User.objects.get(email__iexact=email)
            except User.DoesNotExist:
                user = None

            if user is not None:
                if not user.is_active:
                    messages.error(request, "Аккаунт не активирован. Проверьте e-mail.")
                else:
                    auth_user = authenticate(request, username=user.username, password=password)
                    if auth_user is not None:
                        login(request, auth_user)
                        messages.success(request, "Вы вошли в систему.")
                        return redirect(settings.LOGIN_REDIRECT_URL)
                    messages.error(request, "Неверный пароль.")
            else:
                messages.error(request, "Пользователь с таким e-mail не найден.")
    else:
        form = EmailLoginForm()
    return render(request, "account/login.html", {"form": form})


@login_required
def profile(request):
    return render(request, "account/profile.html")


@require_POST
@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect(settings.LOGOUT_REDIRECT_URL)

