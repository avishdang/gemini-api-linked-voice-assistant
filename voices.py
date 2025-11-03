import pyttsx3

engine = pyttsx3.init()
voices = engine.getProperty('voices')

print("Available voices on your system:\n")
for voice in voices:
    print(f"ID: {voice.id}")
    print(f"Name: {voice.name}")
    print(f"Language: {voice.languages}")
    print(f"Gender: {voice.gender}")
    print("-" * 40)
