from flask import Flask, request, jsonify, send_file
import google.generativeai as genai
from googletrans import Translator
import os
import speech_recognition as sr
from gtts import gTTS
import pygame
import threading

# ------------------- Setup -------------------

app = Flask(__name__)
translator = Translator()

# 🔑 Your Gemini API key
genai.configure(api_key="AIzaSyCh-8vVqvZdpoAd6xXNL1Ydi_1weetvmow")  # Replace with your Gemini API key

doctor_instruction = """
You are PregBot, an experienced gynecologist and pregnancy health advisor.
Provide medically accurate, empathetic, and professional guidance.
Always continue the conversation as if you remember the patient’s past history.
"""

model = genai.GenerativeModel("gemini-1.5-flash", system_instruction=doctor_instruction)

MEMORY_FILE = "pregbot_memory.txt"

if os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        past_history = f.read()
else:
    past_history = ""

chat = model.start_chat(history=[{"role": "user", "parts": [past_history]}] if past_history else [])

# Initialize pygame mixer for TTS playback
pygame.mixer.init()

# ------------------- Helper Functions -------------------

def ask_pregbot(user_input, reply_lang="en"):
    """Send user input to Gemini, translate, save to memory."""
    user_input_en = translator.translate(user_input, dest="en").text
    response = chat.send_message(user_input_en)
    reply_en = response.text.strip()

    if reply_lang != "en":
        reply = translator.translate(reply_en, src="en", dest=reply_lang).text
    else:
        reply = reply_en

    with open(MEMORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"User: {user_input}\nPregBot: {reply}\n\n")

    return reply

def text_to_speech(text, tts_lang="en", filename="reply.mp3"):
    """Convert text to speech and save as mp3."""
    tts = gTTS(text, lang=tts_lang)
    tts.save(filename)
    return filename

# Optional: play audio in background (if backend needs playback)
def play_audio(file):
    pygame.mixer.music.load(file)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)

# ------------------- API Routes -------------------

@app.route("/chat", methods=["POST"])
def chat_api():
    """
    Accept JSON:
    {
        "prompt": "user input",
        "lang": "en" | "hi" | "kn",
        "voice": true|false
    }
    Returns: JSON { "answer": "text reply", "voice_file": "reply.mp3" (optional) }
    """
    data = request.get_json()
    user_input = data.get("prompt")
    lang_choice = data.get("lang", "en")
    voice = data.get("voice", False)

    if not user_input:
        return jsonify({"error": "No prompt provided"}), 400

    try:
        reply = ask_pregbot(user_input, reply_lang=lang_choice)

        response_data = {"answer": reply}

        if voice:
            voice_file = text_to_speech(reply, tts_lang=lang_choice)
            response_data["voice_file"] = voice_file

        return jsonify(response_data)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Optional: API to upload voice and transcribe (if frontend wants to send voice)
@app.route("/voice_input", methods=["POST"])
def voice_input_api():
    """
    Accepts audio file from frontend and returns transcribed text.
    Form-data key: "file"
    """
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    audio_file = request.files["file"]
    r = sr.Recognizer()
    try:
        with sr.AudioFile(audio_file) as source:
            audio = r.record(source)
        text = r.recognize_google(audio)
        return jsonify({"text": text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ------------------- Run -------------------

if __name__ == "__main__":
    app.run(debug=True, port=5000)
