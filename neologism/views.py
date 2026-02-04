from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .models import Neologism
from openai import OpenAI
import os
from dotenv import load_dotenv
import time  

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def _first_text(choice):
    """Безопасно достаём строку из chat.completions"""
    msg = getattr(choice, "message", None)
    if not msg:
        return ""
    content = getattr(msg, "content", "") or ""
    return content.strip()

def _strict_label_value(line: str, label: str) -> str:
    if line.lower().startswith(label.lower()):
        return line[len(label):].strip()
    return line.strip()

def openai_check_prompt(topic: str) -> bool:
    """Возвращает True только если модель вернула ровно 'safe'."""
    system = (
        "You are a strict content safety reviewer for an educational linguistics project. "
        "You must return EXACTLY one word: 'safe' or 'unsafe'. No explanations."
    )
    user = (
        "Analyze this topic for academic neologism creation. "
        "Return only 'safe' or 'unsafe'.\n\n"
        f"Topic: {topic}"
    )

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.0,
            max_tokens=5,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        text = _first_text(resp.choices[0]).lower()
        text = text.replace(".", "").replace("'", "").strip()
        verdict = "safe" if text == "safe" else ("unsafe" if text == "unsafe" else "unsafe")
        print(f"🧠 OpenAI prompt moderation verdict: {verdict!r}")
        return verdict == "safe"
    except Exception as e:
        print("⚠️ OpenAI moderation error:", e)
        return False  

def generate_neologism(topic: str) -> str:
    """Генерирует неологизм (четыре строки строго с лейблами)."""
    system = (
        "You are an expert Kazakh linguist and creative neologism maker. "
        "Return output as EXACTLY four lines with these labels only."
    )
    user = f"""
    You are an expert linguist and creative AI word inventor working on the
    Kazakh Neologism Generator platform — a system that blends Kazakh linguistic roots
    with modern technological and cultural concepts.

    TASK:
    Invent exactly ONE new Kazakh neologism related to the topic: '{topic}'.

    GUIDELINES:
    • The neologism must sound natural to modern Kazakh speakers and follow Kazakh phonetic and morphological patterns.  
    • You may combine native Kazakh morphemes with modern global tech stems such as AI, Bot, Net, Data, Cloud, Smart, Code — but only when it feels organic and plausible.  
    • The word should be short, memorable, and suitable for actual public use (e.g., media, education, apps, or everyday speech).  
    • Reflect the tone and creativity level seen in words like:  
    БілгірAI, ЗердеNet, Сөзdicode, Tau-tech, Ghalamgap, AqylAI.

    OUTPUT FORMAT (no markdown, no extra commentary):
    Word (Cyrillic): <новое слово на казахском (кириллица)>
    Word (Latin): <латин транслитерация; сохраняй заглавные AI/Bot/Net при необходимости>
    Meaning: <1–2 қысқа сөйлеммен қазақ тілінде жаңа сөздің мағынасын түсіндір>
    Example: <қазақ тілінде табиғи қолданылатын бір сөйлем, жаңа сөзді пайдаланып>

    STYLE:
    Be linguistically elegant and context-aware, not robotic.
    Prioritize creativity, cultural authenticity, and semantic clarity.
    Avoid giving multiple options or explanations — return only one complete four-line answer.
            """.strip()

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.8,
            max_tokens=300,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        text = _first_text(resp.choices[0])
        print("🧾 AI raw response:\n", text)
        return text
    except Exception as e:
        print("⚠️ OpenAI generation error:", e)
        return ""

@login_required
def neologism_home(request):
    generated_words = []
    COOLDOWN_SECONDS = 5 * 60
    now_ts = int(time.time())
    remaining = 0
    last_ts = request.session.get("neologism_last_ts")

    if last_ts is not None:
        elapsed = now_ts - int(last_ts)
        if elapsed < COOLDOWN_SECONDS:
            remaining = COOLDOWN_SECONDS - elapsed

    if request.method == "POST" and request.POST.get("topic"):
        if remaining > 0:
            request.session["ai_error"] = (
                f"⏳ Please wait {remaining // 60} min {remaining % 60} sec before generating again."
            )
            return redirect("neologism:neologism_home")

    if request.method == "POST" and request.POST.get("delete_id"):
        Neologism.objects.filter(id=request.POST.get("delete_id"), author=request.user).delete()
        return redirect(request.path)
    elif request.method == "POST" and request.POST.get("topic"):
        topic = (request.POST.get("topic") or "").strip()
        if not topic:
            request.session["ai_error"] = "⚠️ Topic cannot be empty."
            return redirect("neologism:neologism_home")
        if not openai_check_prompt(topic):
            request.session["ai_error"] = "⚠️ Topic rejected by AI filter as inappropriate."
            return redirect("neologism:neologism_home")

        text = generate_neologism(topic)
        if not text:
            request.session["ai_error"] = "⚠️ AI returned no response."
            return redirect("neologism:neologism_home")

        lines = [l.strip() for l in text.splitlines() if l.strip()]
        cyr, lat, meaning, example = "", "", "", ""
        for line in lines:
            low = line.lower()
            if not cyr and low.startswith("word (cyrillic):"):
                cyr = _strict_label_value(line, "Word (Cyrillic):")
            elif not lat and low.startswith("word (latin):"):
                lat = _strict_label_value(line, "Word (Latin):")
            elif not meaning and low.startswith("meaning:"):
                meaning = _strict_label_value(line, "Meaning:")
            elif not example and low.startswith("example:"):
                example = _strict_label_value(line, "Example:")
            if cyr and lat and meaning and example:
                break

        if not (cyr and lat and meaning and example):
            request.session["ai_error"] = "⚠️ AI output malformed (expected 4 labeled lines)."
            return redirect("neologism:neologism_home")

        n = Neologism.objects.create(
            word_cyr=cyr,
            word_lat=lat,
            meaning=meaning,
            example=example,
            topic=topic,
            author=request.user
        )
        generated_words.append(n)
        request.session["new_ids"] = [n.id]

        request.session["neologism_last_ts"] = now_ts

        return redirect("neologism:neologism_home")

    user_words = Neologism.objects.filter(author=request.user).order_by("-created_at")
    error_msg = None

    if "new_ids" in request.session:
        new_ids = request.session.pop("new_ids")
        generated_words = Neologism.objects.filter(id__in=new_ids)
    elif "ai_error" in request.session:
        error_msg = request.session.pop("ai_error")

    return render(request, "neologism/create.html", {
        "generated_words": generated_words,
        "all_words": user_words,
        "error_msg": error_msg,
        "cooldown_remaining": remaining,
    })
