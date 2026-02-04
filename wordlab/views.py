from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import transaction
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.generic import ListView
from datetime import timedelta
from django.contrib import messages
from django.utils.text import normalize_newlines
import unicodedata

from .models import Word, Reaction, Comment, UserProfile
from .services.moderation import AIModerator
AI = AIModerator()
MUTE_HOURS = 24
COMMENT_RATE_LIMIT_SECONDS = 1  


def ensure_profile(user):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def _is_rate_limited(user_id: int) -> bool:
    key = f"wordlab:cmt:rl:{user_id}"
    if cache.get(key):
        return True
    cache.set(key, 1, timeout=COMMENT_RATE_LIMIT_SECONDS)
    return False


def _normalize_comment_text(s: str) -> str:
    s = (s or "").strip()
    s = normalize_newlines(s)
    s = unicodedata.normalize("NFKC", s)
    confusables = str.maketrans({
        "a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "y": "у", "x": "х",
        "k": "к", "m": "м", "t": "т", "h": "н", "b": "в",
        "A": "А", "E": "Е", "O": "О", "P": "Р", "C": "С", "Y": "У", "X": "Х",
        "K": "К", "M": "М", "T": "Т", "H": "Н", "B": "В",
    })
    return s.translate(confusables).strip()



class WordListView(ListView):
    model = Word
    template_name = 'wordlab/word_list.html'
    context_object_name = 'words'
    paginate_by = 9

    def get_queryset(self):
        qs = Word.objects.all().order_by('-created_at')
        sort = self.request.GET.get('sort', 'new')
        if sort == 'liked':
            qs = qs.order_by('-likes')
        elif sort == 'disliked':
            qs = qs.order_by('-dislikes')
        elif sort == 'my' and self.request.user.is_authenticated:
            qs = qs.filter(author=self.request.user).order_by('-created_at')
        return qs


def word_detail(request, pk):
    word = get_object_or_404(Word, pk=pk)
    qs = word.comments.select_related("user").order_by('-created_at')
    comments = list(qs)
    print("📋 COMMENTS COUNT =", len(comments))
    for c in comments:
        print("→", c.user.username, "|", c.text[:50], "|", c.is_shadowed)

    return render(request, 'wordlab/word_detail.html', {
        'word': word,
        'comments': comments,
    })


@login_required
def share_word(request):
    """Создаёт новое слово в WordLab"""
    if request.method != "POST":
        return HttpResponseBadRequest("POST only")

    term_kk = (request.POST.get("term_kk") or "").strip()
    meaning = (request.POST.get("meaning") or "").strip()
    example = (request.POST.get("example") or "").strip()
    term_lat = (request.POST.get("term_lat") or "").strip()

    if not term_kk or not meaning:
        messages.error(request, "Барлық міндетті өрістерді толтырыңыз.")
        return redirect("wordlab:word_list")

    Word.objects.create(
        term_kk=term_kk,
        term_lat=term_lat,
        meaning=meaning,
        example=example,
        author=request.user,
    )
    messages.success(request, "Жаңа сөз сәтті қосылды ✅")
    return redirect("wordlab:word_list")


@login_required
def add_comment(request, pk):
    word = get_object_or_404(Word, pk=pk)
    text = (request.POST.get("text") or "").strip()

    if not text:
        messages.warning(request, "Пікір бос болмауы тиіс.")
        return redirect("wordlab:word_detail", pk=pk)

    profile = ensure_profile(request.user)


    if _is_rate_limited(request.user.id):
        messages.warning(request, "Пікір қалдыруға шектеу бар. 10 минуттан кейін қайталап көріңіз.")
        return redirect("wordlab:word_detail", pk=pk)

    verdict = "approve"
    meta = {}
    try:
        verdict, meta = AI.moderate_comment(text, f"{word.term_kk} / {word.term_lat}\n{word.meaning}")
        print(f"[MODERATION] verdict={verdict} reason={meta}")
    except Exception as e:
        print("⚠️ moderation error:", e)
        verdict = "approve"

    if verdict == "mute":
        profile.offense_count += 1
        profile.muted_until = timezone.now() + timedelta(hours=MUTE_HOURS)
        profile.save(update_fields=["offense_count", "muted_until"])
        messages.error(request, "Пікір қабылданбады. Аккаунт 24 сағатқа бұғатталды.")
        return redirect("wordlab:word_detail", pk=pk)

    is_shadowed = verdict == "shadow"
    c = Comment.objects.create(word=word, user=request.user, text=text, is_shadowed=is_shadowed)
    print("💾 Saved comment id=", c.id, "shadowed=", is_shadowed)
    messages.success(request, "Пікір сәтті жарияланды ✅")
    return redirect("wordlab:word_detail", pk=pk)


@login_required
@transaction.atomic
def react(request, pk):
    if request.method != "POST":
        return HttpResponseBadRequest("POST only")

    word = get_object_or_404(Word, pk=pk)
    val = request.POST.get("value")
    if val not in ("like", "dislike"):
        return HttpResponseBadRequest("bad value")

    value = Reaction.LIKE if val == "like" else Reaction.DISLIKE
    r, created = Reaction.objects.get_or_create(word=word, user=request.user, defaults={"value": value})
    if not created:
        if r.value == value:
            r.delete()
        else:
            r.value = value
            r.save(update_fields=["value"])

    word.likes = word.reactions.filter(value=Reaction.LIKE).count()
    word.dislikes = word.reactions.filter(value=Reaction.DISLIKE).count()
    word.save(update_fields=["likes", "dislikes"])
    return JsonResponse({"likes": word.likes, "dislikes": word.dislikes})


@login_required
def delete_comment(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if comment.user != request.user:
        return JsonResponse({"error": "Сіз бұл пікірді өшіре алмайсыз."}, status=403)
    if request.method == "POST":
        word_id = comment.word.id
        comment.delete()
        messages.success(request, "Пікір сәтті өшірілді ✅")
        return redirect("wordlab:word_detail", pk=word_id)
    return render(request, "wordlab/confirm_delete_comment.html", {"comment": comment})


@login_required
def delete_word(request, pk):
    """Удаляет слово, если автор — текущий пользователь."""
    word = get_object_or_404(Word, pk=pk)

    if word.author != request.user:
        return JsonResponse({"error": "Сіз бұл жазбаны өшіре алмайсыз."}, status=403)

    if request.method == "POST":
        word.delete()
        messages.success(request, "Сіздің сөзіңіз сәтті өшірілді ✅")
        return redirect("wordlab:word_list")

    return render(request, "wordlab/confirm_delete.html", {"word": word})
