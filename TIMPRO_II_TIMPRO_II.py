import json
import os
import queue
import shutil
import subprocess
import threading
import time
import urllib.request
import urllib.error
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

APP_DIR = Path(sys_exe_dir := os.path.dirname(os.path.abspath(__file__)))
MODEL = APP_DIR / "models" / "Qwen3-4B-Q4_K_M.gguf"
SERVER_PORT = 8080
SERVER_URL = f"http://127.0.0.1:{SERVER_PORT}"
SYSTEM_PROMPT = "Ты TIMPRO II — полезный локальный ИИ-помощник. Отвечай ясно, точно и преимущественно на русском языке."

class TimproApp:
    def __init__(self, root):
        self.root = root
        self.root.title("TIMPRO II")
        self.root.geometry("900x650")
        self.root.minsize(680, 500)
        self.root.configure(bg="#101827")
        self.server = None
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.busy = False
        self.events = queue.Queue()
        self._style()
        self._build()
        self.root.after(150, self._poll_events)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._start_server()

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 10), padding=8)
        style.configure("TEntry", padding=8)

    def _build(self):
        header = tk.Frame(self.root, bg="#17243a", padx=20, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="TIMPRO II", bg="#17243a", fg="white",
                 font=("Segoe UI", 20, "bold")).pack(side="left")
        tk.Label(header, text="LOCAL AI  •  QWEN3", bg="#17243a", fg="#9fb4d0",
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=16, pady=(8, 0))
        self.status = tk.Label(header, text="Запуск модели…", bg="#17243a",
                               fg="#f2c879", font=("Segoe UI", 9))
        self.status.pack(side="right", pady=(8, 0))

        self.chat = tk.Text(self.root, bg="#111c2c", fg="#e7edf7",
                            insertbackground="white", wrap="word", relief="flat",
                            padx=18, pady=18, font=("Segoe UI", 11), state="disabled")
        self.chat.pack(fill="both", expand=True, padx=16, pady=(16, 8))
        self.chat.tag_configure("user", foreground="#8cc8ff", font=("Segoe UI", 10, "bold"))
        self.chat.tag_configure("ai", foreground="#a7e3b1", font=("Segoe UI", 10, "bold"))
        self.chat.tag_configure("body", foreground="#e7edf7", spacing3=12)

        bottom = tk.Frame(self.root, bg="#101827", padx=16, pady=12)
        bottom.pack(fill="x")
        self.entry = tk.Text(bottom, height=3, bg="#1a2940", fg="white",
                             insertbackground="white", wrap="word", relief="flat",
                             padx=12, pady=10, font=("Segoe UI", 11))
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry.bind("<Control-Return>", lambda e: self.send())
        self.send_btn = ttk.Button(bottom, text="Отправить", command=self.send)
        self.send_btn.pack(side="right", fill="y")
        tk.Label(self.root, text="Работает локально на этом компьютере • Ctrl + Enter — отправить",
                 bg="#101827", fg="#72839b", font=("Segoe UI", 8)).pack(pady=(0, 8))
        self._append("TIMPRO II", "Привет! Я готовлю локальную модель. Это может занять некоторое время при первом запуске.")

    def _append(self, who, text):
        self.chat.configure(state="normal")
        self.chat.insert("end", who + "\n", "user" if who == "Вы" else "ai")
        self.chat.insert("end", text.strip() + "\n\n", "body")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _set_status(self, text, color="#f2c879"):
        self.status.configure(text=text, fg=color)

    def _start_server(self):
        def worker():
            exe = shutil.which("llama-server") or shutil.which("llama-server.exe")
            if not exe:
                self.events.put(("status", "Не найден llama-server"))
                self.events.put(("append", ("TIMPRO II", "Не найден движок llama.cpp. Запусти SETUP.bat из папки программы, затем открой TIMPRO II снова.")))
                return
            if not MODEL.exists():
                self.events.put(("status", "Нет файла модели"))
                self.events.put(("append", ("TIMPRO II", "Файл модели не найден. Запусти SETUP.bat, чтобы скачать Qwen3.")))
                return
            try:
                self.server = subprocess.Popen(
                    [exe, "-m", str(MODEL), "--host", "127.0.0.1",
                     "--port", str(SERVER_PORT), "-c", "4096", "-t", str(max(2, (os.cpu_count() or 4) - 2)),
                     "--jinja"],
                    cwd=str(APP_DIR), stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
                )
                for _ in range(240):
                    if self.server.poll() is not None:
                        break
                    try:
                        urllib.request.urlopen(SERVER_URL + "/health", timeout=1)
                        self.events.put(("ready", None))
                        return
                    except Exception:
                        time.sleep(1)
                self.events.put(("status", "Модель не запустилась"))
                self.events.put(("append", ("TIMPRO II", "Не удалось запустить локальный сервер. Проверь свободную память и наличие llama-server.exe.")))
            except Exception as e:
                self.events.put(("append", ("TIMPRO II", f"Ошибка запуска: {e}")))

        threading.Thread(target=worker, daemon=True).start()

    def send(self):
        if self.busy:
            return
        prompt = self.entry.get("1.0", "end").strip()
        if not prompt:
            return
        self.entry.delete("1.0", "end")
        self._append("Вы", prompt)
        self.messages.append({"role": "user", "content": prompt})
        self.busy = True
        self.send_btn.configure(state="disabled")
        self._set_status("Думаю…", "#f2c879")

        def worker():
            try:
                payload = json.dumps({
                    "model": "TIMPRO-II",
                    "messages": self.messages,
                    "temperature": 0.6,
                    "top_p": 0.9,
                    "max_tokens": 1024,
                    "stream": False
                }).encode("utf-8")
                req = urllib.request.Request(
                    SERVER_URL + "/v1/chat/completions", data=payload,
                    headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=600) as response:
                    data = json.loads(response.read().decode("utf-8"))
                answer = data["choices"][0]["message"]["content"].strip()
                self.messages.append({"role": "assistant", "content": answer})
                self.events.put(("answer", answer))
            except Exception as e:
                self.events.put(("answer", "Не получилось получить ответ от модели: " + str(e)))
            finally:
                self.events.put(("done", None))

        threading.Thread(target=worker, daemon=True).start()

    def _poll_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "status":
                    self._set_status(value, "#f2c879")
                elif kind == "ready":
                    self._set_status("Модель готова • офлайн", "#8fe0a4")
                    self._append("TIMPRO II", "Модель Qwen3 загружена. Можешь задавать вопросы — интернет для общения не нужен.")
                elif kind == "append":
                    self._append(*value)
                elif kind == "answer":
                    self._append("TIMPRO II", value)
                elif kind == "done":
                    self.busy = False
                    self.send_btn.configure(state="normal")
                    if self.server and self.server.poll() is None:
                        self._set_status("Готов • офлайн", "#8fe0a4")
        except queue.Empty:
            pass
        self.root.after(150, self._poll_events)

    def close(self):
        if self.server and self.server.poll() is None:
            self.server.terminate()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = TimproApp(root)
    root.mainloop()
