import os
import django
from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from wordlab.models import Word


def run():
    """Добавляет 5 неологизмов в базу данных."""
    words_data = [
        {
            "term_kk": "БілгірAI",
            "term_lat": "BilgirAI",
            "meaning": "БілгірAI – білім алушыларға тапсырмаларды жоспарлауға және материалды тиімді меңгеруге көмектесетін жасанды интеллект негізіндегі көмекші.",
            "example": "Студенттер БілгірAI арқылы өз оқу кестесін оңай құра алады."
        },
        {
            "term_kk": "ЗердеNet",
            "term_lat": "ZerdeNet",
            "meaning": "ЗердеNet – білім беру мен аналитика саласында деректерді талдап, нәтижелерді автоматты түрде шығаратын ақылды жүйе.",
            "example": "ЗердеNet студенттердің бағаларын автоматты түрде талдап, есеп береді."
        },
        {
            "term_kk": "ОқуBot",
            "term_lat": "OquBot",
            "meaning": "ОқуBot – күнделікті оқу тапсырмаларын еске салып, материалдарды қайталауға көмектесетін виртуалды бот.",
            "example": "ОқуBot маған бүгінгі тапсырмаларды орындауды еске салды."
        },
        {
            "term_kk": "ҰстазBot",
            "term_lat": "UstazBot",
            "meaning": "ҰстазBot – жазбаша жұмыстардағы қателерді анықтап, түзетуге көмектесетін виртуалды мұғалім.",
            "example": "ҰстазBot менің диктанттағы қателерімді түзетіп берді."
        },
        {
            "term_kk": "СабақAI",
            "term_lat": "SabakAI",
            "meaning": "СабақAI – жаңа тақырыптарды бейне және мәтін форматында түсіндіретін интерактивті білім беру құралы.",
            "example": "СабақAI жаңа тақырыпты қысқа бейне арқылы түсіндіріп берді."
        },
    ]

    for w in words_data:
        obj, created = Word.objects.get_or_create(
            term_kk=w["term_kk"],
            defaults={
                "term_lat": w["term_lat"],
                "meaning": w["meaning"],
                "example": w["example"],
            },
        )
        print(f"{'✅ Қосылды' if created else '⚠️ Бар екен'}: {obj.term_kk}")

    print("\n✅ Барлық неологизмдер сәтті енгізілді!")


if __name__ == "__main__":
    print("🚀 Базаны толтыру басталды...")
    run()
    print("✅ Деректер сәтті енгізілді!")
