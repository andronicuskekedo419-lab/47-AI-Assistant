"""47 desktop dashboard.

Uses Python's standard-library Tkinter UI and the existing 47 assistant,
Ollama client, local memory and Piper voice modules.
"""

import queue
import threading
import tkinter as tk
from tkinter import scrolledtext

from core.assistant import Assistant
from voice.listener import VoiceListener
from voice.speaker import VoiceSpeaker


BG = "#07111d"
PANEL = "#0c1b2b"
PANEL_ALT = "#102438"
CYAN = "#00d4ff"
TEXT = "#e8f5ff"
MUTED = "#8ba6b8"
GREEN = "#36d399"
RED = "#ff6b78"


class Dashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("47 | Personal AI Assistant")
        self.root.geometry("1120x760")
        self.root.minsize(850, 620)
        self.root.configure(bg=BG)

        self.events = queue.Queue()
        self.assistant = None
        self.speaker = None
        self.listener = None
        self.busy = False
        self.speech_enabled = tk.BooleanVar(value=True)

        self._build_interface()
        self._set_status("INITIALISING", MUTED)
        self._append_message("47", "Starting local assistant services. Please wait.")
        threading.Thread(target=self._initialise_services, daemon=True).start()
        self.root.after(100, self._process_events)
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _build_interface(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=24, pady=(20, 12))

        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left")
        tk.Label(
            brand, text="47", bg=BG, fg=CYAN,
            font=("Segoe UI", 30, "bold")
        ).pack(side="left")
        tk.Label(
            brand, text="  PERSONAL AI", bg=BG, fg=TEXT,
            font=("Segoe UI", 13, "bold")
        ).pack(side="left", pady=(10, 0))
        tk.Label(
            header, text="LOCAL • PRIVATE • VOICE ENABLED",
            bg=BG, fg=MUTED, font=("Segoe UI", 9, "bold")
        ).pack(side="right", pady=16)

        statusbar = tk.Frame(self.root, bg=PANEL, highlightbackground="#17364b", highlightthickness=1)
        statusbar.pack(fill="x", padx=24, pady=(0, 16))
        self.status_dot = tk.Label(statusbar, text="●", bg=PANEL, fg=MUTED, font=("Segoe UI", 12))
        self.status_dot.pack(side="left", padx=(14, 7), pady=11)
        self.status_label = tk.Label(statusbar, text="INITIALISING", bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold"))
        self.status_label.pack(side="left", pady=11)
        self.model_label = tk.Label(statusbar, text="OLLAMA  •  qwen3:1.7b", bg=PANEL, fg=MUTED, font=("Segoe UI", 9))
        self.model_label.pack(side="right", padx=14)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        side = tk.Frame(body, bg=PANEL, width=220, highlightbackground="#17364b", highlightthickness=1)
        side.pack(side="left", fill="y", padx=(0, 14))
        side.pack_propagate(False)

        tk.Label(side, text="SYSTEM STATUS", bg=PANEL, fg=CYAN, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(18, 12))
        self.ollama_value = self._side_value(side, "AI ENGINE", "Connecting...")
        self.voice_value = self._side_value(side, "VOICE OUTPUT", "Loading...")
        self.memory_value = self._side_value(side, "LOCAL MEMORY", "Available")
        tk.Frame(side, bg="#1a3549", height=1).pack(fill="x", padx=14, pady=16)
        tk.Label(side, text="CAPABILITIES", bg=PANEL, fg=CYAN, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 10))
        for item in ("Local AI chat", "Conversation context", "Approved memory", "Voice input / output", "Action approval framework"):
            tk.Label(side, text="•  " + item, bg=PANEL, fg=MUTED, font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=16, pady=5)
        tk.Label(side, text="Actions that affect your files or accounts must require your approval.", wraplength=180, justify="left", bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(side="bottom", anchor="w", padx=16, pady=16)

        chat_panel = tk.Frame(body, bg=PANEL, highlightbackground="#17364b", highlightthickness=1)
        chat_panel.pack(side="left", fill="both", expand=True)
        chat_head = tk.Frame(chat_panel, bg=PANEL)
        chat_head.pack(fill="x", padx=18, pady=(16, 10))
        tk.Label(chat_head, text="CONVERSATION", bg=PANEL, fg=TEXT, font=("Segoe UI", 11, "bold")).pack(side="left")
        tk.Checkbutton(chat_head, text="Speak replies", variable=self.speech_enabled, bg=PANEL, fg=MUTED, selectcolor=PANEL_ALT, activebackground=PANEL, activeforeground=TEXT, font=("Segoe UI", 9)).pack(side="right")

        self.chat = scrolledtext.ScrolledText(
            chat_panel, wrap="word", state="disabled",
            bg="#081522", fg=TEXT, insertbackground=CYAN,
            relief="flat", borderwidth=0, padx=16, pady=14,
            font=("Segoe UI", 10), spacing1=4, spacing3=8
        )
        self.chat.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self.chat.tag_config("user", foreground=CYAN, font=("Segoe UI", 10, "bold"))
        self.chat.tag_config("assistant", foreground=GREEN, font=("Segoe UI", 10, "bold"))
        self.chat.tag_config("body", foreground=TEXT)

        composer = tk.Frame(chat_panel, bg=PANEL)
        composer.pack(fill="x", padx=14, pady=(0, 14))
        self.entry = tk.Entry(composer, bg=PANEL_ALT, fg=TEXT, insertbackground=CYAN, relief="flat", font=("Segoe UI", 11))
        self.entry.pack(side="left", fill="x", expand=True, ipady=12, padx=(0, 8))
        self.entry.bind("<Return>", lambda _event: self._send_text())
        self.send_button = tk.Button(composer, text="SEND", command=self._send_text, bg=CYAN, fg="#03111b", activebackground="#64e6ff", relief="flat", font=("Segoe UI", 9, "bold"), padx=18, pady=10, cursor="hand2")
        self.send_button.pack(side="right")
        self.listen_button = tk.Button(chat_panel, text="🎙  LISTEN ONCE", command=self._listen_once, bg=PANEL_ALT, fg=CYAN, activebackground="#17364b", relief="flat", font=("Segoe UI", 9, "bold"), pady=10, cursor="hand2")
        self.listen_button.pack(anchor="e", padx=14, pady=(0, 14))

        footer = tk.Label(self.root, text="47 AI ASSISTANT  •  RUNNING LOCALLY ON THIS COMPUTER", bg=BG, fg="#567184", font=("Segoe UI", 8))
        footer.pack(pady=(0, 12))

    def _side_value(self, parent, label, value):
        block = tk.Frame(parent, bg=PANEL)
        block.pack(fill="x", padx=16, pady=6)
        tk.Label(block, text=label, bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        value_label = tk.Label(block, text=value, bg=PANEL, fg=TEXT, font=("Segoe UI", 9))
        value_label.pack(anchor="w", pady=(3, 0))
        return value_label

    def _set_status(self, label, color):
        self.status_label.config(text=label, fg=color)
        self.status_dot.config(fg=color)

    def _append_message(self, speaker, message):
        self.chat.configure(state="normal")
        tag = "user" if speaker == "YOU" else "assistant"
        self.chat.insert("end", speaker + "\n", tag)
        self.chat.insert("end", str(message).strip() + "\n\n", "body")
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _initialise_services(self):
        try:
            assistant = Assistant()
            connection = assistant.ai.check_connection()
            if not connection.get("connected"):
                self.events.put(("init_error", connection.get("error", "Ollama is not running.")))
                return
            if not connection.get("model_available"):
                self.events.put(("init_error", "The configured Ollama model is not installed."))
                return
            try:
                speaker = VoiceSpeaker()
                voice_status = "Ready"
            except Exception as error:
                speaker = None
                voice_status = "Unavailable: " + str(error)
            self.events.put(("ready", (assistant, speaker, voice_status)))
        except Exception as error:
            self.events.put(("init_error", str(error)))

    def _process_events(self):
        try:
            while True:
                event, payload = self.events.get_nowait()
                if event == "ready":
                    self.assistant, self.speaker, voice_status = payload
                    self._set_status("ONLINE", GREEN)
                    self.ollama_value.config(text="Connected • qwen3:1.7b", fg=GREEN)
                    self.voice_value.config(text=voice_status, fg=GREEN if self.speaker else RED)
                    self.memory_value.config(text=f"{self.assistant.memory.count()} saved items", fg=TEXT)
                    self._append_message("47", "I'm online and ready, Andronicus. You can chat with me or use the microphone button.")
                    self._set_busy(False)
                elif event == "init_error":
                    self._set_status("OFFLINE", RED)
                    self.ollama_value.config(text="Connection failed", fg=RED)
                    self.voice_value.config(text="Not initialised", fg=RED)
                    self._append_message("SYSTEM", payload)
                elif event == "reply":
                    self._append_message("47", payload)
                    self.memory_value.config(text=f"{self.assistant.memory.count()} saved items")
                    self._set_busy(False)
                elif event == "voice_text":
                    self._set_busy(False)
                    self.entry.delete(0, "end")
                    self.entry.insert(0, payload)
                    self._send_text()
                elif event == "voice_error":
                    self._append_message("SYSTEM", payload)
                    self._set_busy(False)
        except queue.Empty:
            pass
        self.root.after(100, self._process_events)

    def _set_busy(self, busy):
        self.busy = busy
        state = "disabled" if busy or self.assistant is None else "normal"
        self.entry.config(state=state)
        self.send_button.config(state=state)
        self.listen_button.config(state=state)
        if busy:
            self._set_status("PROCESSING", CYAN)
        elif self.assistant:
            self._set_status("ONLINE", GREEN)

    def _send_text(self):
        if self.busy or self.assistant is None:
            return
        message = self.entry.get().strip()
        if not message:
            return
        self.entry.delete(0, "end")
        self._append_message("YOU", message)
        self._set_busy(True)
        speak_reply = self.speech_enabled.get()
        threading.Thread(
            target=self._respond,
            args=(message, speak_reply),
            daemon=True
        ).start()

    def _respond(self, message, speak_reply):
        try:
            response = self.assistant.respond(message)
            if speak_reply and self.speaker:
                self.speaker.speak(response)
            self.events.put(("reply", response))
        except Exception as error:
            self.events.put(("reply", "I encountered an error: " + str(error)))

    def _listen_once(self):
        if self.busy or self.assistant is None:
            return
        self._set_busy(True)
        self._append_message("47", "Listening once. Speak your command after the microphone opens.")
        threading.Thread(target=self._capture_voice, daemon=True).start()

    def _capture_voice(self):
        try:
            if self.listener is None:
                self.listener = VoiceListener()
            recognised = self.listener.listen()
            if recognised:
                self.events.put(("voice_text", recognised))
            else:
                self.events.put(("voice_error", "I didn't receive a clear voice command. Please try again or type your message."))
        except Exception as error:
            self.events.put(("voice_error", "Microphone error: " + str(error)))

    def _close(self):
        self.root.destroy()


def launch_dashboard():
    root = tk.Tk()
    Dashboard(root)
    root.mainloop()


if __name__ == "__main__":
    launch_dashboard()
