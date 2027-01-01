import sys
import math
import random
import threading
import time
import tkinter as tk

# Hotkeys and keyboard listener
try:
    from pynput import keyboard
except ImportError:
    keyboard = None

# Offline Text-to-Speech Engine
try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False

# HTTP requests for API
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

# ================= CONFIGURATION =================
# Paste your NewsAPI key here:
NEWS_API_KEY = "ab2d242dd92648fc8df6e84f2cd124ff"
NEWS_INTERVAL_SECONDS = 360  # 6 minutes = 360 seconds
# =================================================


def speak_async(text):
    """Speaks text in a background thread so the panda animation never freezes."""
    if not TTS_AVAILABLE:
        return

    def _worker():
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 180)
            engine.setProperty('volume', 0.9)

            voices = engine.getProperty('voices')
            for v in voices:
                if "zira" in v.name.lower() or "female" in v.name.lower():
                    engine.setProperty('voice', v.id)
                    break

            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass

    threading.Thread(target=_worker, daemon=True).start()


def fetch_latest_ai_news(api_key):
    """Fetches the latest AI news headline."""
    if not REQUESTS_AVAILABLE or not api_key or api_key == "YOUR_NEWS_API_KEY_HERE":
        return "I need a valid news API key to check the latest AI updates!"

    url = (
        f"https://newsapi.org/v2/everything?"
        f"q=artificial+intelligence+OR+LLM+OR+OpenAI+OR+Gemini"
        f"&sortBy=publishedAt"
        f"&language=en"
        f"&pageSize=5"
        f"&apiKey={api_key}"
    )

    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get("status") == "ok" and data.get("articles"):
            articles = [a for a in data["articles"] if a.get("title") and "[Removed]" not in a["title"]]
            if articles:
                chosen = random.choice(articles)
                # Clean up source suffix if present (e.g. "Headline - TechCrunch")
                title = chosen["title"].split(" - ")[0]
                return f"Here is an AI update: {title}"
        return "No fresh AI updates right now, but researchers are cooking something up!"
    except Exception as e:
        return "Oops, I couldn't reach the news server right now!"


class PetitePandaPet:
    def __init__(self, root):
        self.root = root
        self.root.title("Petite Corner Panda")

        self.size = 64
        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()

        margin = 15
        bottom_margin = 60
        self.corners = [
            (margin, margin),
            (self.screen_w - self.size - margin, margin),
            (self.screen_w - self.size - margin, self.screen_h - self.size - bottom_margin),
            (margin, self.screen_h - self.size - bottom_margin)
        ]

        self.current_corner = 2
        self.target_corner = 2
        self.x = float(self.corners[self.current_corner][0])
        self.y = float(self.corners[self.current_corner][1])

        self.state = "sleep"
        self.state_timer = 0
        self.frame = 0
        self.jump_offset = 0.0
        self.is_hidden = False

        self.walk_speed = 3.0
        self.run_speed = 6.0

        # Window settings
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)

        self.trans_color = "#000001"
        self.root.configure(bg=self.trans_color)
        self.root.wm_attributes("-transparentcolor", self.trans_color)
        self.root.geometry(f"{self.size}x{self.size}+{int(self.x)}+{int(self.y)}")

        self.canvas = tk.Canvas(
            self.root,
            width=self.size,
            height=self.size,
            bg=self.trans_color,
            highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<ButtonPress-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.do_drag)
        self.canvas.bind("<Double-Button-1>", lambda e: self.quit_app())
        self.root.bind("<Escape>", lambda e: self.quit_app())

        self.init_listeners()

        # Startup Greeting
        self.root.after(1000, lambda: speak_async("Hello! How are you today?"))

        # Start 6-minute news timer loop
        self.schedule_next_news_report()

        self.loop()

    def schedule_next_news_report(self):
        """Triggers every 6 minutes to broadcast AI news."""
        def _job():
            headline = fetch_latest_ai_news(NEWS_API_KEY)
            # Wake panda up to share news
            self.root.after(0, self.trigger_jump)
            speak_async(headline)
            # Re-schedule after 6 minutes (360,000 ms)
            self.root.after(NEWS_INTERVAL_SECONDS * 1000, self.schedule_next_news_report)

        # Trigger in background so it doesn't stutter UI
        threading.Thread(target=_job, daemon=True).start()

    def init_listeners(self):
        if keyboard:
            try:
                hotkeys = {
                    '<ctrl>+<alt>+w': lambda: self.root.after(0, self.wake_to_walk),
                    '<ctrl>+<alt>+j': lambda: self.root.after(0, self.trigger_jump),
                    '<ctrl>+<alt>+r': lambda: self.root.after(0, self.trigger_run),
                    '<ctrl>+<alt>+s': lambda: self.root.after(0, self.trigger_sleep),
                    '<ctrl>+<alt>+b': lambda: self.root.after(0, self.trigger_eat),
                    '<ctrl>+<alt>+n': lambda: self.tell_news_now(),  # Manual news trigger!
                    '<ctrl>+<alt>+h': lambda: self.root.after(0, self.toggle_visibility),
                }
                self.hotkey_listener = keyboard.GlobalHotKeys(hotkeys)
                self.hotkey_listener.daemon = True
                self.hotkey_listener.start()

                self.typing_listener = keyboard.Listener(on_press=self.on_any_key)
                self.typing_listener.daemon = True
                self.typing_listener.start()
            except Exception as e:
                print(f"Hotkeys warning: {e}")

    def tell_news_now(self):
        """Allows instant news fetching with Ctrl + Alt + N."""
        def _fetch_and_say():
            headline = fetch_latest_ai_news(NEWS_API_KEY)
            self.root.after(0, self.trigger_jump)
            speak_async(headline)

        threading.Thread(target=_fetch_and_say, daemon=True).start()

    def on_any_key(self, key):
        if self.state in ("sleep", "eat"):
            self.root.after(0, self.wake_up)

    def wake_up(self):
        greetings = [
            "I'm awake! Happy coding!",
            "Hello! Let's get to work!",
            "Yay! You're typing!",
            "I'm up, I'm up!"
        ]
        speak_async(random.choice(greetings))
        action = random.choice(["jump", "run", "walk"])
        getattr(self, f"trigger_{action}", self.wake_to_walk)()

    def wake_to_walk(self):
        self.target_corner = (self.current_corner + 1) % len(self.corners)
        self.state = "walk"
        self.state_timer = 0

    def trigger_jump(self):
        speak_async("Wheee!")
        self.state = "jump"
        self.state_timer = 0

    def trigger_run(self):
        speak_async("Zoom zoom!")
        self.target_corner = (self.current_corner + 1) % len(self.corners)
        self.state = "run"
        self.state_timer = 0

    def trigger_sleep(self):
        speak_async("Nighty night...")
        self.state = "sleep"
        self.state_timer = 0

    def trigger_eat(self):
        speak_async("Yummy bamboo!")
        self.state = "eat"
        self.state_timer = 0

    def toggle_visibility(self):
        if self.is_hidden:
            self.root.deiconify()
            self.is_hidden = False
            speak_async("I'm back!")
        else:
            speak_async("Peek a boo!")
            self.root.withdraw()
            self.is_hidden = True

    def start_drag(self, event):
        self.drag_x = event.x
        self.drag_y = event.y
        speak_async("Woah, where are we going?")

    def do_drag(self, event):
        self.x = float(self.root.winfo_x() + (event.x - self.drag_x))
        self.y = float(self.root.winfo_y() + (event.y - self.drag_y))
        self.root.geometry(f"+{int(self.x)}+{int(self.y)}")

    def draw_panda(self):
        self.canvas.delete("all")
        cx = self.size // 2
        cy = self.size // 2 + 2
        f = self.frame

        tx, _ = self.corners[self.target_corner]
        dir_sign = 1 if tx >= self.x else -1

        # ---------------- SLEEPING ----------------
        if self.state == "sleep":
            cy += 4
            self.canvas.create_oval(cx - 16, cy - 8, cx + 16, cy + 16, fill="#ffffff", outline="#dcdde1")
            self.canvas.create_arc(cx - 16, cy - 8, cx + 16, cy + 16, start=20, extent=140, fill="#181825", outline="")
            self.canvas.create_oval(cx - 14, cy + 6, cx - 4, cy + 16, fill="#181825", outline="")
            self.canvas.create_oval(cx + 4, cy + 6, cx + 14, cy + 16, fill="#181825", outline="")
            self.canvas.create_oval(cx - 16, cy - 18, cx - 8, cy - 10, fill="#181825", outline="")
            self.canvas.create_oval(cx + 8, cy - 18, cx + 16, cy - 10, fill="#181825", outline="")
            self.canvas.create_oval(cx - 14, cy - 15, cx + 14, cy + 8, fill="#ffffff", outline="#dcdde1")
            self.canvas.create_line(cx - 10, cy - 3, cx - 4, cy - 3, fill="#181825", width=2)
            self.canvas.create_line(cx + 4, cy - 3, cx + 10, cy - 3, fill="#181825", width=2)
            self.canvas.create_oval(cx - 2, cy + 1, cx + 2, cy + 4, fill="#181825", outline="")
            z_off = (f % 4) * 2
            self.canvas.create_text(cx + 17, cy - 12 - z_off, text="z", fill="#b4befe", font=("Segoe UI", 7, "bold"))
            self.canvas.create_text(cx + 22, cy - 18 - z_off, text="Z", fill="#89b4fa", font=("Segoe UI", 9, "bold"))

        # ---------------- EATING ----------------
        elif self.state == "eat":
            chew = (f % 2 == 0)
            self.canvas.create_oval(cx - 16, cy - 6, cx + 16, cy + 17, fill="#ffffff", outline="#dcdde1")
            self.canvas.create_arc(cx - 16, cy - 6, cx + 16, cy + 17, start=20, extent=140, fill="#181825", outline="")
            self.canvas.create_oval(cx - 18, cy + 7, cx - 8, cy + 17, fill="#181825", outline="")
            self.canvas.create_oval(cx + 8, cy + 7, cx + 18, cy + 17, fill="#181825", outline="")
            self.canvas.create_oval(cx - 17, cy - 20, cx - 8, cy - 11, fill="#181825", outline="")
            self.canvas.create_oval(cx + 8, cy - 20, cx + 17, cy - 11, fill="#181825", outline="")
            self.canvas.create_oval(cx - 15, cy - 16, cx + 15, cy + 7, fill="#ffffff", outline="#dcdde1")
            b_bob = -1 if chew else 1
            self.canvas.create_rectangle(cx + 1, cy - 13 + b_bob, cx + 5, cy + 12 + b_bob, fill="#a6e3a1", outline="#40a02b")
            self.canvas.create_polygon(cx + 4, cy - 11 + b_bob, cx + 12, cy - 15 + b_bob, cx + 7, cy - 9 + b_bob, fill="#a6e3a1")
            self.canvas.create_oval(cx - 2, cy - 1 + b_bob, cx + 7, cy + 7 + b_bob, fill="#181825", outline="")
            self.canvas.create_arc(cx - 11, cy - 6, cx - 3, cy + 1, start=0, extent=180, style=tk.ARC, outline="#181825", width=2)
            self.canvas.create_arc(cx + 3, cy - 6, cx + 11, cy + 1, start=0, extent=180, style=tk.ARC, outline="#181825", width=2)
            self.canvas.create_oval(cx - 13, cy + 1, cx - 8, cy + 5, fill="#f38ba8", outline="")
            self.canvas.create_oval(cx + 8, cy + 1, cx + 13, cy + 5, fill="#f38ba8", outline="")
            if chew:
                self.canvas.create_oval(cx + 9, cy - 1, cx + 11, cy + 1, fill="#a6e3a1", outline="")

        # ---------------- JUMPING ----------------
        elif self.state == "jump":
            cy -= int(self.jump_offset)
            self.canvas.create_oval(cx - 15, cy - 8, cx + 15, cy + 14, fill="#ffffff", outline="#dcdde1")
            self.canvas.create_arc(cx - 15, cy - 8, cx + 15, cy + 14, start=20, extent=140, fill="#181825", outline="")
            self.canvas.create_oval(cx - 14, cy + 10, cx - 6, cy + 16, fill="#181825", outline="")
            self.canvas.create_oval(cx + 6, cy + 10, cx + 14, cy + 16, fill="#181825", outline="")
            self.canvas.create_oval(cx - 18, cy - 24, cx - 9, cy - 14, fill="#181825", outline="")
            self.canvas.create_oval(cx + 9, cy - 24, cx + 18, cy - 14, fill="#181825", outline="")
            self.canvas.create_oval(cx - 15, cy - 18, cx + 15, cy + 6, fill="#ffffff", outline="#dcdde1")
            self.canvas.create_text(cx - 7, cy - 5, text="★", fill="#fab387", font=("Segoe UI", 7, "bold"))
            self.canvas.create_text(cx + 7, cy - 5, text="★", fill="#fab387", font=("Segoe UI", 7, "bold"))
            self.canvas.create_oval(cx - 2, cy - 1, cx + 2, cy + 2, fill="#181825", outline="")

        # ---------------- WALKING & RUNNING ----------------
        else:
            is_run = (self.state == "run")
            step = f % 4
            bounce = -3 if step in (1, 3) else 0
            if is_run:
                bounce *= 1.5
            cy += int(bounce)

            if is_run and f % 2 == 0:
                trail_x = cx - (18 * dir_sign)
                self.canvas.create_line(trail_x, cy - 2, trail_x - (8 * dir_sign), cy - 2, fill="#89dceb", width=1)
                self.canvas.create_line(trail_x + 2, cy + 4, trail_x - (6 * dir_sign), cy + 4, fill="#89dceb", width=1)

            tail_x = cx - (14 * dir_sign)
            self.canvas.create_oval(tail_x - 3, cy + 6, tail_x + 3, cy + 12, fill="#181825", outline="")
            leg_front = 4 if step in (0, 1) else -4
            leg_back = -leg_front
            self.canvas.create_oval(cx - 11 + leg_front, cy + 12, cx - 3 + leg_front, cy + 20, fill="#181825", outline="")
            self.canvas.create_oval(cx + 3 + leg_back, cy + 12, cx + 11 + leg_back, cy + 20, fill="#181825", outline="")
            self.canvas.create_oval(cx - 15, cy - 7, cx + 15, cy + 15, fill="#ffffff", outline="#dcdde1")
            self.canvas.create_arc(cx - 15, cy - 7, cx + 15, cy + 15, start=25, extent=130, fill="#181825", outline="")

            ear_twitch = -1 if step % 2 == 0 else 1
            self.canvas.create_oval(cx - 17, cy - 20 + ear_twitch, cx - 8, cy - 11 + ear_twitch, fill="#181825", outline="")
            self.canvas.create_oval(cx + 8, cy - 20 - ear_twitch, cx + 17, cy - 11 - ear_twitch, fill="#181825", outline="")
            self.canvas.create_oval(cx - 15, cy - 16, cx + 15, cy + 7, fill="#ffffff", outline="#dcdde1")

            look = 2 * dir_sign
            self.canvas.create_oval(cx - 11 + look, cy - 8, cx - 3 + look, cy + 1, fill="#181825", outline="")
            self.canvas.create_oval(cx + 3 + look, cy - 8, cx + 11 + look, cy + 1, fill="#181825", outline="")
            self.canvas.create_oval(cx - 9 + look, cy - 6, cx - 6 + look, cy - 3, fill="#ffffff", outline="")
            self.canvas.create_oval(cx + 5 + look, cy - 6, cx + 8 + look, cy - 3, fill="#ffffff", outline="")
            self.canvas.create_oval(cx - 2 + look, cy + 1, cx + 2 + look, cy + 4, fill="#181825", outline="")

    def loop(self):
        self.frame += 1
        self.state_timer += 1

        if self.state == "sleep":
            if self.state_timer > 60:
                self.state = random.choice(["eat", "walk"])
                self.state_timer = 0
                if self.state == "walk":
                    self.target_corner = (self.current_corner + 1) % len(self.corners)

        elif self.state == "eat":
            if self.state_timer > 38:
                self.state = random.choice(["walk", "sleep"])
                self.state_timer = 0
                if self.state == "walk":
                    self.target_corner = (self.current_corner + 1) % len(self.corners)

        elif self.state == "jump":
            jump_progress = (self.state_timer / 14.0) * math.pi
            self.jump_offset = math.sin(jump_progress) * 16.0
            if self.state_timer >= 14:
                self.jump_offset = 0.0
                self.state = "walk"
                self.target_corner = (self.current_corner + 1) % len(self.corners)
                self.state_timer = 0

        elif self.state in ("walk", "run"):
            speed = self.run_speed if self.state == "run" else self.walk_speed
            tx, ty = self.corners[self.target_corner]
            dx = tx - self.x
            dy = ty - self.y
            dist = math.hypot(dx, dy)

            if dist <= speed:
                self.x = tx
                self.y = ty
                self.current_corner = self.target_corner
                self.state = random.choice(["eat", "sleep", "jump"])
                self.state_timer = 0
            else:
                self.x += (dx / dist) * speed
                self.y += (dy / dist) * speed

            self.root.geometry(f"+{int(self.x)}+{int(self.y)}")

        self.draw_panda()
        self.root.after(130, self.loop)

    def quit_app(self):
        speak_async("Bye bye!")
        self.root.after(800, lambda: (self.root.destroy(), sys.exit(0)))


if __name__ == "__main__":
    root = tk.Tk()
    app = PetitePandaPet(root)
    root.mainloop()