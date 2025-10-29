# PhysiGen-Clone (Persona Generator) — Gemini Image Support

وصف:
مُولِّد شخصيات اصطناعية (personas) يُنتج JSON لكل شخصية، خريطة HTML، وصورة وجه مولَّدة باستخدام Google Gemini (Nano Banana) إن وُفر مفتاح API.

المتطلبات:
- Python 3.10+
- مفتاح API لخدمة Google Gemini (احصل عليه من Console/AI Studio).

إعداد:
1. إنشاء بيئة افتراضية (موصى به):
   python -m venv venv
   source venv/bin/activate   # على لينكس/ماك
   venv\Scripts\activate      # على ويندوز

2. تثبيت الحزم:
   pip install -r requirements.txt

3. انسخ `.env.example` إلى `.env` وضع مفتاحك:
   cp .env.example .env
   # ثم حرر .env وأدخل GEMINI_API_KEY

تشغيل:
- لتوليد شخصية واحدة مع صورة (محاولة استخدام Gemini API):
  python persona_generator.py --with-image

- خيارات:
  --count N         عدد الشخصيات
  --country "X"     تفضيل البلد
  --city "Y"        تفضيل المدينة
  --with-image      حاول توليد صورة عبر Gemini (أو استخدم placeholder عند الفشل)
  --image-path PATH استخدم ملف صورة محلي بدلاً من التوليد

المجلد الناتج:
- generated_personas/
   يحتوي JSON لكل persona, صورة (png), وملف _map.html

تحذيرات:
- راقب التكاليف عند توليد صور بكميات كبيرة.
- التزم بسياسات استخدام Google.
- استخدم فقط مرورًا قانونيًا وأخلاقياً للأداة.