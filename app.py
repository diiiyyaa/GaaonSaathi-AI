from flask import Flask, render_template, request
import json
import speech_recognition as sr
from voice.speak import speak

app = Flask(__name__)

def load_data(lang):
    with open(f"data/data_{lang}.json", "r", encoding="utf-8") as f:
        return json.load(f)

from rapidfuzz import fuzz

def clean_text(text):
    return text.lower().strip()

def get_response(query, lang):
    data = load_data(lang)
    query = clean_text(query)

    best_score = 0
    best_answer = None

    for key, answer in data.items():
        score = fuzz.partial_ratio(query, key.lower())

        if score > best_score:
            best_score = score
            best_answer = answer

    if best_score > 60:   # threshold (tweak if needed)
        return best_answer
    else:
        return "Sorry, I could not understand. Please ask about farming, health, or schemes."


def listen_from_mic():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        r.adjust_for_ambient_noise(source)
        audio = r.listen(source)
    try:
        return r.recognize_google(audio)
    except:
        return ""

@app.route("/", methods=["GET", "POST"])
def index():
    response = ""
    spoken_text = ""

    if request.method == "POST":
        lang = request.form["language"]

        if "voice" in request.form:
            spoken_text = listen_from_mic()
            response = get_response(spoken_text, lang)
        else:
            spoken_text = request.form["query"]
            response = get_response(spoken_text, lang)

        speak(response)

    return render_template(
        "index.html",
        response=response,
        spoken_text=spoken_text
    )

if __name__ == "__main__":
    app.run(debug=True)
