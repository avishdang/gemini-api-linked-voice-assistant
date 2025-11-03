# voice_assistant_gradient_text.py
# Single-window Voice Assistant with animated gradient background + text input
# Requires: customtkinter, speechrecognition, pyttsx3, pillow
# Install: pip install customtkinter speechrecognition pyttsx3 pillow

import threading
import queue
import datetime
import webbrowser
import os
import time
import math
import customtkinter as ctk
import speech_recognition as sr
import pyttsx3

# ---------------- Config ----------------
APP_TITLE = "Avish — Gradient Flow Assistant"
WAKE_WORD = "hey avish"

# Shared
cmd_queue = queue.Queue()
listening_active = False
engine = pyttsx3.init()
recognizer = sr.Recognizer()

# ---------------- Helpers ----------------
def speak(text):
    """Non-blocking TTS"""
    def _t():
        try:
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            print("TTS error:", e)
    threading.Thread(target=_t, daemon=True).start()

def now_ts():
    return datetime.datetime.now().strftime("%H:%M:%S")

# ---------------- Command processing ----------------
def process_command(command, app=None):
    """Handle recognized or typed text commands."""
    global listening_active
    if not command:
        return
    cmd = command.lower().strip()
    if app:
        app.log(f"Recognized: {cmd}")
    print("[CMD]", cmd)

    if "stop listening" in cmd:
        listening_active = False
        if app: app.set_listening(False)
        speak("Listening paused")
        return

    if "start listening" in cmd:
        listening_active = True
        if app: app.set_listening(True)
        speak("Listening resumed")
        return

    if WAKE_WORD in cmd:
        cmd = cmd.replace(WAKE_WORD, "").strip()
        if not cmd:
            speak("Yes Avish?")
            return

    if cmd.startswith("play ") or "play song" in cmd:
        song = cmd.replace("play song", "").replace("play", "").strip()
        if not song:
            speak("Which song do you want to play?")
            return
        speak(f"Playing {song} on YouTube")
        query = song.replace(" ", "+")
        webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
        if app: app.log(f"Action: Play → {song}")
        return

    if "open youtube" in cmd:
        speak("Opening YouTube")
        webbrowser.open("https://youtube.com")
        return

    if "open google" in cmd:
        speak("Opening Google")
        webbrowser.open("https://google.com")
        return

    if "open notepad" in cmd or "notepad" in cmd:
        speak("Opening Notepad")
        try:
            os.system("notepad")
        except Exception as e:
            if app: app.log(f"Notepad error: {e}")
        return

    if "what time" in cmd or "time is it" in cmd:
        now = datetime.datetime.now().strftime("%H:%M")
        speak(f"The time is {now}")
        if app: app.log(f"Time → {now}")
        return

    if cmd in ("exit", "stop", "quit"):
        speak("Goodbye Avish")
        if app: app.stop_app()
        return
        # ---- System Control ----
    if "shutdown" in cmd:
        speak("Shutting down your computer in five seconds. Please save your work.")
        if app: app.log("System command → Shutdown")
        time.sleep(5)
        os.system("shutdown /s /t 1")
        return

    if "restart" in cmd or "reboot" in cmd:
        speak("Restarting your computer now.")
        if app: app.log("System command → Restart")
        time.sleep(2)
        os.system("shutdown /r /t 1")
        return
    if "log off" in cmd or "sign out" in cmd:
        speak("Logging off your account.")
        if app: app.log("System command → Log off")
        time.sleep(2)
        os.system("shutdown /l")
        return

    speak("Sorry, I didn't understand that command.")
    if app:
        app.log("Unknown command.")

# ---------------- Recognition ----------------
def recognition_loop(app_ref):
    global listening_active
    mic = sr.Microphone()
    try:
        with mic as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.6)
    except Exception as e:
        app_ref.log(f"Microphone init error: {e}")
        return

    app_ref.log("Recognition started (mic ON).")
    while app_ref.running and listening_active:
        try:
            with sr.Microphone() as source:
                audio = recognizer.listen(source, timeout=4, phrase_time_limit=6)
            try:
                text = recognizer.recognize_google(audio, language="en-in")
                if text:
                    cmd_queue.put((text, app_ref))
            except sr.UnknownValueError:
                pass
            except sr.RequestError as e:
                app_ref.log(f"Speech service error: {e}")
                time.sleep(0.5)
        except sr.WaitTimeoutError:
            continue
        except Exception as e:
            app_ref.log(f"Recognition error: {e}")
            time.sleep(0.5)
    app_ref.log("Recognition stopped (mic OFF).")

# ---------------- Command processor ----------------
def command_processor_loop(app_ref):
    while app_ref.running:
        try:
            text, app = cmd_queue.get(timeout=0.2)
            if not getattr(app, "running", True):
                break
            process_command(text, app=app)
        except queue.Empty:
            continue
        except Exception as e:
            print("Processor error:", e)

# ---------------- GUI ----------------
class GradientFlowApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.title(APP_TITLE)
        self.geometry("900x600")
        self.resizable(False, False)
        self.running = True

        self.bg_canvas = ctk.CTkCanvas(self, width=900, height=600, highlightthickness=0)
        self.bg_canvas.pack(fill="both", expand=True)

        self.panel = ctk.CTkFrame(self.bg_canvas, width=720, height=480, fg_color="#081226")
        self.panel.place(relx=0.5, rely=0.5, anchor="center")

        self.title_lbl = ctk.CTkLabel(self.panel, text="Avish's — Voice Assistant",
                                      font=ctk.CTkFont(size=20, weight="bold"))
        self.title_lbl.pack(pady=(12, 4))
        self.status_label = ctk.CTkLabel(self.panel, text="Listening: OFF", text_color="#ff6b6b")
        self.status_label.pack()

        self.mic_canvas = ctk.CTkCanvas(self.panel, width=160, height=120, highlightthickness=0, bg="#081226")
        self.mic_canvas.pack(pady=12)
        self.mic_circle = self.mic_canvas.create_oval(30, 10, 130, 110, outline="#64f2e9", width=3)

        self.mic_button = ctk.CTkButton(self.panel, text="🎙 Start Listening", width=180, height=40,
                                        corner_radius=18, command=self.on_mic_toggle)
        self.mic_button.pack(pady=(8, 6))

        ctrl = ctk.CTkFrame(self.panel, fg_color="transparent")
        ctrl.pack(pady=(6, 6))
        ctk.CTkButton(ctrl, text="YouTube", width=100, command=lambda: self.quick_open("https://youtube.com")).grid(row=0, column=0, padx=6)
        ctk.CTkButton(ctrl, text="Google", width=100, command=lambda: self.quick_open("https://google.com")).grid(row=0, column=1, padx=6)
        ctk.CTkButton(ctrl, text="Push-to-Talk", width=120, command=self.push_to_talk).grid(row=0, column=2, padx=6)

        # History / logs
        self.history = ctk.CTkTextbox(self.panel, width=660, height=140, fg_color="#021018", text_color="#dff6f0")
        self.history.pack(pady=(8, 4))
        self.history.configure(state="disabled")

        # Text command entry box
        entry_frame = ctk.CTkFrame(self.panel, fg_color="transparent")
        entry_frame.pack(pady=(6, 10))
        self.command_entry = ctk.CTkEntry(entry_frame, width=520, placeholder_text="Type a command here...")
        self.command_entry.grid(row=0, column=0, padx=(0, 10))
        send_btn = ctk.CTkButton(entry_frame, text="Send", width=100, command=self.send_text_command)
        send_btn.grid(row=0, column=1)

        # Animation
        self._t = 0.0
        self._colors = [(6, 18, 40), (18, 12, 60), (8, 80, 110)]
        self._anim_step = 0.012

        self.listening_state = False
        self._recognition_thread = None

        threading.Thread(target=command_processor_loop, args=(self,), daemon=True).start()
        self.after(30, self._animate_background)
        self.after(30, self._animate_mic_pulse)

    def log(self, txt):
        ts = now_ts()
        try:
            self.history.configure(state="normal")
            self.history.insert("end", f"[{ts}] {txt}\n")
            self.history.see("end")
            self.history.configure(state="disabled")
        except Exception:
            print(txt)

    def send_text_command(self):
        """Triggered when user clicks Send or presses Enter."""
        cmd = self.command_entry.get().strip()
        if cmd:
            self.log(f"You typed: {cmd}")
            cmd_queue.put((cmd, self))
            self.command_entry.delete(0, "end")

    def set_listening(self, state: bool):
        global listening_active
        listening_active = state
        self.listening_state = state
        self.mic_button.configure(text="🛑 Stop Listening" if state else "🎙 Start Listening")
        color = "#7fe7c6" if state else "#ff6b6b"
        self.status_label.configure(text=f"Listening: {'ON' if state else 'OFF'}", text_color=color)
        self.log(f"Listening {'ON' if state else 'OFF'}")

    def on_mic_toggle(self):
        global listening_active
        new = not self.listening_state
        self.set_listening(new)
        if new:
            if self._recognition_thread is None or not self._recognition_thread.is_alive():
                self._recognition_thread = threading.Thread(target=recognition_loop, args=(self,), daemon=True)
                self._recognition_thread.start()
            speak("Listening resumed")
        else:
            speak("Listening paused")

    def quick_open(self, url):
        speak("Opening")
        webbrowser.open(url)

    def push_to_talk(self):
        def _ptt():
            try:
                with sr.Microphone() as source:
                    recognizer.energy_threshold = 300
                    recognizer.pause_threshold = 0.5
                    audio = recognizer.listen(source, timeout=5, phrase_time_limit=7)
                text = recognizer.recognize_google(audio, language="en-in")
                if text:
                    self.log(f"PTT: {text}")
                    cmd_queue.put((text, self))
            except sr.UnknownValueError:
                self.log("PTT: Could not understand.")
            except sr.RequestError:
                self.log("PTT: Network error.")
            except Exception as e:
                self.log(f"PTT error: {e}")
        threading.Thread(target=_ptt, daemon=True).start()

    def stop_app(self):
        self.log("Stopping assistant...")
        self.running = False
        global listening_active
        listening_active = False
        time.sleep(0.12)
        speak("Assistant stopped")
        self.after(200, self.destroy)

    def _animate_background(self):
        w, h = 900, 600
        t = self._t
        a = (1 + math.sin(t * 0.6)) / 2
        b = (1 + math.sin(t * 0.45 + 1.1)) / 2
        c1, c2, c3 = self._colors
        r = int(c1[0] * (1 - a) + c2[0] * a)
        g = int(c1[1] * (1 - b) + c3[1] * b)
        bcol = int(c1[2] * (1 - a) + c3[2] * b)
        hexcol = f'#{r:02x}{g:02x}{bcol:02x}'
        self.bg_canvas.configure(bg=hexcol)
        self.bg_canvas.delete("flow")
        for i in range(6):
            offset = (t * (0.03 + i * 0.005) + i * 0.4) % 1.0
            x = int(offset * w)
            self.bg_canvas.create_line(x, 0, x - 120, h, fill="#0f2a36", width=2, tags="flow")
            self.bg_canvas.create_line(x + 60, 0, x - 60, h, fill="#0a1e28", width=1, tags="flow")
        self._t += self._anim_step
        if self.running:
            self.after(45, self._animate_background)

    def _animate_mic_pulse(self):
        ph = time.time() * 3
        pulse = (1 + math.sin(ph)) / 2
        scale = 1 + (0.28 * pulse if self.listening_state else 0.05 * pulse)
        x0, y0, x1, y1 = 30, 10, 130, 110
        w = (x1 - x0) * scale
        h = (y1 - y0) * scale
        ox = (160 - w) / 2
        oy = (120 - h) / 2
        outline = "#64f2e9" if self.listening_state else "#9aa6b0"
        try:
            self.mic_canvas.coords(self.mic_circle, ox, oy, ox + w, oy + h)
            self.mic_canvas.itemconfig(self.mic_circle, outline=outline)
        except Exception:
            pass
        if self.running:
            self.after(30, self._animate_mic_pulse)

# ---------------- Main ----------------
if __name__ == "__main__":
    app = GradientFlowApp()
    threading.Thread(target=command_processor_loop, args=(app,), daemon=True).start()
    speak("Hello Avish. Click the mic to start listening or type below.")
    try:
        app.mainloop()
    except KeyboardInterrupt:
        pass
