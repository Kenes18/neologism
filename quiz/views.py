import json
import random
import re
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from wordlab.models import Word


def clean_text(s):
    r"""Очищает строку от \uXXXX, не трогая обычные символы."""
    if not isinstance(s, str):
        return s
    return re.sub(
        r'\\u([0-9A-Fa-f]{4})',
        lambda m: chr(int(m.group(1), 16)),
        s
    )

@login_required
def quiz_home(request):
    """
    Генерирует 5 случайных вопросов для квиза.
    Оптимизировано под продакшен: быстрый выбор слов и чистый JSON.
    """
    total = Word.objects.count()
    if total < 5:
        return render(request, "quiz/quiz_home.html", {"not_enough": True})

    all_words = list(Word.objects.values("id", "term_kk", "meaning"))

    questions = []
    for w in random.sample(all_words, 5):
        wrong_candidates = [x for x in all_words if x["id"] != w["id"]]
        wrong_options = random.sample(wrong_candidates, k=min(3, len(wrong_candidates)))

        options = [clean_text(w["meaning"])] + [clean_text(x["meaning"]) for x in wrong_options]
        options = list(dict.fromkeys(options)) 
        random.shuffle(options)

        questions.append({
            "id": w["id"],
            "word": clean_text(w["term_kk"]),
            "options": options,
        })

    questions_json = json.dumps(questions, ensure_ascii=False)
    return render(request, "quiz/quiz_home.html", {"questions_json": questions_json})


@require_POST
@login_required
def quiz_check(request):
    """
    Проверяет выбранный ответ (устойчиво к пробелам, разным вариантам юникода и регистру).
    """
    import unicodedata
    import difflib

    def normalize_text(s: str) -> str:
        """Нормализует юникод и убирает лишние пробелы."""
        return unicodedata.normalize("NFKC", s or "").strip().lower().replace("\n", " ").replace("\r", " ")

    try:
        data = json.loads(request.body)
        word_id = int(data.get("word_id"))
        selected = data.get("selected", "")
    except Exception:
        return HttpResponseBadRequest("Invalid data")

    word = get_object_or_404(Word, id=word_id)
    correct = word.meaning or ""

    sel_norm = normalize_text(selected)
    corr_norm = normalize_text(correct)

    similarity = difflib.SequenceMatcher(None, sel_norm, corr_norm).ratio()
    is_correct = similarity > 0.85

    return JsonResponse({
        "correct": is_correct,
        "correct_answer": correct if not is_correct else None,
        "similarity": round(similarity, 2)
    })

