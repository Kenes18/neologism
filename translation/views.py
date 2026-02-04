import os
from django.shortcuts import render
from openai import OpenAI
from dotenv import load_dotenv
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt


load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

@login_required  
def home(request):
    """
    AI-powered translation page.
    Users can input text and choose a target language.
    The translation is generated via OpenAI API.
    """
    translated_text = None
    original_text = ""
    target_lang = "en"

    if request.method == "POST":
        original_text = request.POST.get("text", "").strip()
        target_lang = request.POST.get("target_lang", "en")

        if original_text:
            try:
                prompt = (
                    f"You are a professional translator AI. "
                    f"Your job is to translate the following text into {target_lang}. "
                    f"If the text contains nonsense, random symbols, profanity, or offensive content — "
                    f"respond with: '⚠️ The text cannot be translated because it is inappropriate or meaningless.' "
                    f"Otherwise, translate it naturally and accurately, keeping the tone and cultural context. "
                    f"Only return the translated text or the warning message.\n\n"
                    f"Text:\n{original_text}"
                )
                response = client.responses.create(
                    model="gpt-4o-mini",
                    input=prompt,
                    temperature=0.3,
                )

                translated_text = response.output[0].content[0].text.strip()

            except Exception as e:
                translated_text = f"⚠️ Translation error: {str(e)}"

    context = {
        "translated_text": translated_text,
        "original_text": original_text,
        "target_lang": target_lang,
    }
    return render(request, "translation/home.html", context)
