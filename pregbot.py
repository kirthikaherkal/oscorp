import google.generativeai as genai
from googletrans import Translator
import os
import speech_recognition as sr
from gtts import gTTS
import pygame

# ------------------- Setup -------------------


translator = Translator()

# 🔑 Your Gemini API key
genai.configure(api_key="AIzaSyCh-8vVqvZdpoAd6xXNL1Ydi_1weetvmow")  # replace with your Gemini API key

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

# ------------------- Language Selection -------------------
print("👩‍⚕️ Welcome to PregBot!")
print("Please choose your preferred language for replies & voice:")
print("1. English\n2. हिंदी (Hindi)\n3. ಕನ್ನಡ (Kannada)")
choice = input("Enter 1, 2, or 3: ")

if choice == "1":
    reply_lang = "en"
    tts_lang = "en"
    asr_code = "en-IN"
    print("\n✅ You chose English.\n")
elif choice == "2":
    reply_lang = "hi"
    tts_lang = "hi"
    asr_code = "hi-IN"
    print("\n✅ आपने हिंदी चुना है।\n")
elif choice == "3":
    reply_lang = "kn"
    tts_lang = "kn"
    asr_code = "kn-IN"
    print("\n✅ ನೀವು ಕನ್ನಡ ಆಯ್ಕೆಮಾಡಿದ್ದೀರಿ.\n")
else:
    reply_lang = "en"
    tts_lang = "en"
    asr_code = "en-IN"
    print("\n⚠️ Invalid choice, defaulting to English.\n")

# ------------------- Voice Input -------------------
def voice_input(asr_code: str) -> str:
    r = sr.Recognizer()
    r.energy_threshold = 400
    r.pause_threshold = 2.5        # wait longer before cutting
    r.phrase_threshold = 0.3
    r.non_speaking_duration = 1.2

    with sr.Microphone() as source:
        print("🎙️ Speak now… (PregBot will wait until you finish)")
        r.adjust_for_ambient_noise(source, duration=1.0)
        try:
            audio = r.listen(source, timeout=None, phrase_time_limit=40)
        except Exception as e:
            print("❌ Listening error:", e)
            return ""

    try:
        text = r.recognize_google(audio, language=asr_code)
        print("You (voice):", text)
        return text
    except sr.UnknownValueError:
        print("❌ Could not understand, please try again.")
        return ""
    except Exception as e:
        print("❌ Voice recognition error:", e)
        return ""

# ------------------- PregBot Reply -------------------
pygame.mixer.init()  # ✅ initialize once at start

def ask_pregbot(user_input, speak=False):
    user_input_en = translator.translate(user_input, dest="en").text
    response = chat.send_message(user_input_en)
    reply_en = response.text.strip()

    if reply_lang != "en":
        reply = translator.translate(reply_en, src="en", dest=reply_lang).text
    else:
        reply = reply_en

    with open(MEMORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"User: {user_input}\nPregBot: {reply}\n\n")

    print("PregBot:", reply)

    if speak:
        tts = gTTS(reply, lang=tts_lang)
        tts.save("reply.mp3")
        pygame.mixer.music.load("reply.mp3")
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)

    return reply

# ------------------- Chat Mode Selection -------------------
print("Choose input mode:")
print("1. Text Chat")
print("2. Voice Chat (continuous)")
mode = input("Enter 1 or 2: ")

print("\n👩‍⚕️ PregBot is ready! (say/type 'exit' to stop)\n")

if mode == "1":  # Text mode
    while True:
        user_q = input("You: ")
        if user_q.lower() in ["exit", "quit", "bye"]:
            print("PregBot: Take care of your health! 👋")
            break
        ask_pregbot(user_q, speak=False)

elif mode == "2":  # Voice mode (continuous loop)
    while True:
        user_q = voice_input(asr_code)
        if not user_q:
            continue
        if user_q.lower() in ["exit", "quit", "bye"]:
            print("PregBot: Take care of your health! 👋")
            break
        ask_pregbot(user_q, speak=True)

else:
    print("⚠️ Invalid mode. Please restart and select 1 or 2.")