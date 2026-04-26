from flask import Flask, render_template, request
import json
import os
import uuid
import sounddevice as sd
import scipy.io.wavfile as wav
from faster_whisper import WhisperModel
from rapidfuzz import fuzz
from voice.speak import speak

print("🚀 APP STARTING...")

model = WhisperModel("base", compute_type="int8")

app = Flask(__name__)

# -------------------------
# Load JSON data per language
# -------------------------
def load_data(lang):
    try:
        base_dir = os.path.dirname(__file__)
        file_path = os.path.join(base_dir, "data", f"data_{lang}.json")

        print("📂 Loading file:", file_path)

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        print("✅ Data loaded:", list(data.keys())[:5])
        return data

    except Exception as e:
        print("❌ ERROR loading file:", e)
        return {}

# -------------------------
# Clean text
# -------------------------
def clean_text(text):
    return text.lower().strip()

# -------------------------
# Category Detection (FIXED)
# -------------------------
def detect_category(query, lang):
    query = query.lower()

    category_map = {
        "en": {
            "agri": "🌾 Agriculture",
            "health": "🩺 Health",
            "scheme": "🏛 Government Scheme",
            "edu": "📚 Education",
            "general": "🔍 General"
        },
        "hi": {
            "agri": "🌾 कृषि",
            "health": "🩺 स्वास्थ्य",
            "scheme": "🏛 सरकारी योजना",
            "edu": "📚 शिक्षा",
            "general": "🔍 सामान्य"
        },
        "mr": {
            "agri": "🌾 शेती",
            "health": "🩺 आरोग्य",
            "scheme": "🏛 योजना",
            "edu": "📚 शिक्षण",
            "general": "🔍 सामान्य"
        },
        "bn": {
            "agri": "🌾 কৃষি",
            "health": "🩺 স্বাস্থ্য",
            "scheme": "🏛 সরকারি প্রকল্প",
            "edu": "📚 শিক্ষা",
            "general": "🔍 সাধারণ"
        },
        "ta": {
            "agri": "🌾 விவசாயம்",
            "health": "🩺 சுகாதாரம்",
            "scheme": "🏛 அரசு திட்டம்",
            "edu": "📚 கல்வி",
            "general": "🔍 பொதுவான"
        },
        "gu": {
            "agri": "🌾 ખેતી",
            "health": "🩺 આરોગ્ય",
            "scheme": "🏛 યોજના",
            "edu": "📚 શિક્ષણ",
            "general": "🔍 સામાન્ય"
        }
    }

    lang_map = category_map.get(lang, category_map["en"])

    if any(word in query for word in ["wheat", "rice", "crop"]):
        return lang_map["agri"]

    elif any(word in query for word in ["fever", "doctor", "pain"]):
        return lang_map["health"]

    elif any(word in query for word in ["scheme", "kisan", "loan"]):
        return lang_map["scheme"]

    elif any(word in query for word in ["school", "study", "exam"]):
        return lang_map["edu"]

    else:
        return lang_map["general"]

# -------------------------
# Smart response
# -------------------------
def get_response(query, lang):
    data = load_data(lang)
    query = clean_text(query)

    print("🧠 Query:", query)

    # Direct match
    if query in data:
        return data[query]

    best_score = 0
    best_answer = None

    for key, answer in data.items():
        key_clean = clean_text(key)

        score = max(
            fuzz.token_set_ratio(query, key_clean),
            fuzz.partial_ratio(query, key_clean)
        )

        if key_clean in query:
            score += 20

        if score > best_score:
            best_score = score
            best_answer = answer

    print("📊 Best Score:", best_score)

    if best_score >= 50 and best_answer:
        return best_answer

    # Multilingual fallback
    fallback_messages = {
        "en": "Sorry, I could not understand. Please ask about farming, health, or schemes.",
        "hi": "माफ़ कीजिए, मैं समझ नहीं पाया/पाई। कृपया खेती, स्वास्थ्य या योजनाओं के बारे में पूछें।",
        "mr": "माफ करा, मला समजले नाही. कृपया शेती, आरोग्य किंवा योजनांबद्दल विचारा.",
        "bn": "দুঃখিত, আমি বুঝতে পারিনি। কৃষি, স্বাস্থ্য বা প্রকল্প সম্পর্কে জিজ্ঞাসা করুন।",
        "ta": "மன்னிக்கவும், எனக்கு புரியவில்லை. விவசாயம் அல்லது ஆரோக்கியம் பற்றி கேளுங்கள்.",
        "gu": "માફ કરશો, હું સમજી શક્યો નથી. કૃપા કરીને ખેતી અથવા આરોગ્ય વિશે પૂછો."
    }

    return fallback_messages.get(lang, fallback_messages["en"])

# -------------------------
# Voice input
# -------------------------
def listen_from_mic(lang):
    filename = f"temp_{uuid.uuid4().hex}.wav"
    duration = 5

    print("🎤 Recording...")

    recording = sd.rec(int(duration * 16000), samplerate=16000, channels=1)
    sd.wait()

    wav.write(filename, 16000, recording)

    segments, _ = model.transcribe(filename, language=lang)

    text = ""
    for segment in segments:
        text += segment.text

    os.remove(filename)

    print("🗣️ Speech detected:", text)
    return text.strip()

# -------------------------
# Main Route (FIXED)
# -------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    response = ""
    spoken_text = ""
    audio_file = None
    category = ""
    lang = "en"   # ✅ ADD THIS (default language)

    if request.method == "POST":

        lang = request.form.get("language") or "en"
        print("🌐 Selected language:", lang)

        if request.form.get("voice"):
            spoken_text = listen_from_mic(lang)
        else:
            spoken_text = request.form.get("query", "")

        print("📝 User Input:", spoken_text)

        response = get_response(spoken_text, lang)
        category = detect_category(spoken_text, lang)
        audio_file = speak(response, lang)

    return render_template(
        "index.html",
        response=response,
        spoken_text=spoken_text,
        audio_file=audio_file,
        category=category,
        selected_lang=lang   
    )


# -------------------------
# Run App
# -------------------------
if __name__ == "__main__":
    print("🔥 RUNNING FLASK SERVER...")
    app.run(debug=True)