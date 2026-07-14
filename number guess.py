import random
import json
import os
import customtkinter as ctk
from datetime import datetime

BG = "#161a30"
CARD = "#1f2444"
FIELD = "#2b3159"
ACCENT = "#3ddad7"
ACCENT_DARK = "#28b8b5"
TEXT = "#f2f4ff"
SUBTEXT = "#9aa1c9"

SUCCESS = "#3ddad7"      
ERROR = "#ff6b6b"        
WARNING = "#ffd166"      

FONT_FAMILY = "Segoe UI"

ctk.set_appearance_mode("dark")

SCORES_FILE = "best_scores.json"

DIFFICULTIES = {
    "Easy":   {"range": (1, 50),  "hints": 3},
    "Medium": {"range": (1, 100), "hints": 2},
    "Hard":   {"range": (1, 500), "hints": 2},
}


def load_scores():
    if os.path.exists(SCORES_FILE):
        try:
            with open(SCORES_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {level: None for level in DIFFICULTIES}


def save_scores(scores):
    with open(SCORES_FILE, "w") as f:
        json.dump(scores, f, indent=2)


class CustomDropdown(ctk.CTkFrame):
    def __init__(self, parent, values, command=None):
        super().__init__(parent, width=180, height=40, fg_color=FIELD,
                          corner_radius=15, cursor="hand2")

        self.menu = None
        self.values = values
        self.command = command
        self.current_value = values[0]

        self.text = ctk.CTkLabel(self, text=self.current_value, font=(FONT_FAMILY, 12),
                                  text_color=TEXT, fg_color=FIELD, cursor="hand2")
        self.text.place(relx=0.08, rely=0.5, anchor="w")

        self.arrow = ctk.CTkLabel(self, text="˅", font=(FONT_FAMILY, 16, "bold"),
                                   text_color=ACCENT, fg_color=FIELD, cursor="hand2")
        self.arrow.place(relx=0.9, rely=0.5, anchor="center")

        self.bind("<Button-1>", self.toggle_menu)
        self.text.bind("<Button-1>", self.toggle_menu)
        self.arrow.bind("<Button-1>", self.toggle_menu)
        self.arrow.bind("<Enter>", lambda e: self.arrow.configure(text_color=ACCENT_DARK))
        self.arrow.bind("<Leave>", lambda e: self.arrow.configure(text_color=ACCENT))

    def toggle_menu(self, event=None):
        self.close_menu() if self.menu is not None else self.open_menu()

    def open_menu(self):
        item_height = 36
        self.menu = ctk.CTkToplevel(self)
        self.menu.geometry(
            f"180x{len(self.values) * item_height}"
            f"+{self.winfo_rootx()}+{self.winfo_rooty() + 45}"
        )
        self.menu.overrideredirect(True)
        self.menu.configure(fg_color=CARD)

        for item in self.values:
            option = ctk.CTkLabel(self.menu, text=item, height=item_height,
                                   font=(FONT_FAMILY, 12), text_color=TEXT,
                                   fg_color=CARD, cursor="hand2")
            option.pack(fill="x")
            option.bind("<Button-1>", lambda e, x=item: self.select(x))
            option.bind("<Enter>", lambda e, o=option: o.configure(fg_color=FIELD))
            option.bind("<Leave>", lambda e, o=option: o.configure(fg_color=CARD))

    def close_menu(self):
        if self.menu is not None:
            self.menu.destroy()
            self.menu = None

    def select(self, value):
        self.current_value = value
        self.text.configure(text=value)
        self.close_menu()
        if self.command:
            self.command(value)

    def get(self):
        return self.current_value

    def set(self, value):
        self.current_value = value
        self.text.configure(text=value)



class GuessingGameApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Number Guessing Game")
        self.geometry("980x640")
        self.minsize(880, 600)
        self.configure(fg_color=BG)

        self.scores = load_scores()
        self.difficulty = "Medium"
        self.secret_number = None
        self.attempts = 0
        self.min_range = 0
        self.max_range = 0
        self.hints_left = 0
        self.game_over = False

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.build_sidebar()
        self.build_main_panel()
        self.new_game()

   
    def build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=CARD)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(sidebar, text="⚙  Settings", font=(FONT_FAMILY, 18, "bold"),
                     text_color=TEXT).pack(pady=(28, 15), padx=22, anchor="w")

        ctk.CTkLabel(sidebar, text="Difficulty", font=(FONT_FAMILY, 12),
                     text_color=SUBTEXT).pack(padx=22, anchor="w")
        self.difficulty_menu = CustomDropdown(sidebar, list(DIFFICULTIES.keys()),
                                               command=self.change_difficulty)
        self.difficulty_menu.set(self.difficulty)
        self.difficulty_menu.pack(padx=22, pady=(6, 25), anchor="w")

        ctk.CTkFrame(sidebar, height=1, fg_color=FIELD).pack(fill="x", padx=22, pady=5)

        ctk.CTkLabel(sidebar, text="🏆 Best Scores", font=(FONT_FAMILY, 15, "bold"),
                     text_color=TEXT).pack(pady=(20, 10), padx=22, anchor="w")

        self.score_labels = {}
        for level in DIFFICULTIES:
            row = ctk.CTkFrame(sidebar, fg_color=FIELD, corner_radius=12)
            row.pack(fill="x", padx=22, pady=4, ipady=6)
            ctk.CTkLabel(row, text=level, font=(FONT_FAMILY, 12), text_color=SUBTEXT
                         ).pack(side="left", padx=12)
            lbl = ctk.CTkLabel(row, text="—", font=(FONT_FAMILY, 12, "bold"),
                                text_color=ACCENT)
            lbl.pack(side="right", padx=12)
            self.score_labels[level] = lbl
        self.refresh_scoreboard()

        ctk.CTkFrame(sidebar, height=1, fg_color=FIELD).pack(fill="x", padx=22, pady=18)

        ctk.CTkLabel(sidebar, text="How it works", font=(FONT_FAMILY, 12, "bold"),
                     text_color=TEXT).pack(padx=22, anchor="w")
        ctk.CTkLabel(
            sidebar,
            text="Guess the number! The game will\ntell you if the secret number is\nhigher or lower than your guess.",
            font=(FONT_FAMILY, 11), text_color=SUBTEXT, justify="left"
        ).pack(padx=22, pady=(5, 0), anchor="w")

        ctk.CTkButton(
            sidebar, text="Reset Scores", fg_color="transparent", border_width=1,
            border_color=ERROR, text_color=ERROR, hover_color=FIELD,
            command=self.reset_scores, width=190, corner_radius=15
        ).pack(side="bottom", pady=25, padx=22)

    def refresh_scoreboard(self):
        for level, lbl in self.score_labels.items():
            best = self.scores.get(level)
            lbl.configure(text=f"{best} tries" if best else "—")

    def reset_scores(self):
        self.scores = {level: None for level in DIFFICULTIES}
        save_scores(self.scores)
        self.refresh_scoreboard()

    def change_difficulty(self, value):
        self.difficulty = value
        self.new_game()

    
    def build_main_panel(self):
        outer = ctk.CTkFrame(self, corner_radius=0, fg_color=BG)
        outer.grid(row=0, column=1, sticky="nsew", padx=30, pady=25)
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(0, weight=1)

        card = ctk.CTkFrame(outer, corner_radius=25, fg_color=CARD)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        main = ctk.CTkFrame(card, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=35, pady=30)
        main.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(main, text="🎯 Guess the Number", font=(FONT_FAMILY, 26, "bold"),
                     text_color=TEXT).grid(row=0, column=0, sticky="w", pady=(0, 4))

        self.range_label = ctk.CTkLabel(main, text="", font=(FONT_FAMILY, 13),
                                         text_color=SUBTEXT)
        self.range_label.grid(row=1, column=0, sticky="w", pady=(0, 18))

        self.feedback_label = ctk.CTkLabel(main, text="", font=(FONT_FAMILY, 18, "bold"),
                                            text_color=ACCENT)
        self.feedback_label.grid(row=2, column=0, sticky="w", pady=(0, 18))

        
        input_row = ctk.CTkFrame(main, fg_color="transparent")
        input_row.grid(row=3, column=0, sticky="w", pady=(0, 6))

        self.guess_entry = ctk.CTkEntry(
            input_row, placeholder_text="Enter guess...", width=190, height=42,
            font=(FONT_FAMILY, 15), justify="center", corner_radius=14,
            fg_color=FIELD, text_color=TEXT, border_color=FIELD, border_width=2
        )
        self.guess_entry.pack(side="left", padx=(0, 10))
        self.guess_entry.bind("<Return>", lambda e: self.check_guess())
        self.guess_entry.bind("<Escape>", lambda e: self.clear_entry())
        self.guess_entry.bind("<KeyRelease>", self.validate_input_live)

        self.submit_btn = ctk.CTkButton(
            input_row, text="Submit", width=90, height=42, corner_radius=14,
            font=(FONT_FAMILY, 14, "bold"), fg_color=ACCENT, text_color="#0f1330",
            hover_color=ACCENT_DARK, command=self.check_guess
        )
        self.submit_btn.pack(side="left")

        self.hint_btn = ctk.CTkButton(
            input_row, text="💡 Hint", width=90, height=42, corner_radius=14,
            fg_color=FIELD, text_color=WARNING, hover_color="#3a4170",
            command=self.give_hint
        )
        self.hint_btn.pack(side="left", padx=(10, 0))

        self.giveup_btn = ctk.CTkButton(
            input_row, text="🏳 Give Up", width=100, height=42, corner_radius=14,
            fg_color="transparent", border_width=1, border_color=ERROR,
            text_color=ERROR, hover_color=FIELD, command=self.give_up
        )
        self.giveup_btn.pack(side="left", padx=(10, 0))

        self.validation_label = ctk.CTkLabel(main, text="", font=(FONT_FAMILY, 11),
                                              text_color=SUBTEXT)
        self.validation_label.grid(row=4, column=0, sticky="w")

        status_row = ctk.CTkFrame(main, fg_color="transparent")
        status_row.grid(row=5, column=0, sticky="w", pady=(16, 6))
        self.attempts_label = ctk.CTkLabel(status_row, text="", font=(FONT_FAMILY, 13),
                                            text_color=TEXT)
        self.attempts_label.pack(side="left")
        self.hints_label = ctk.CTkLabel(status_row, text="", font=(FONT_FAMILY, 13),
                                         text_color=WARNING)
        self.hints_label.pack(side="left", padx=(20, 0))

        self.new_game_btn = ctk.CTkButton(
            main, text="🔄 New Game", width=150, height=38, corner_radius=14,
            fg_color=FIELD, text_color=ACCENT, hover_color="#3a4170",
            command=self.new_game
        )
        self.new_game_btn.grid(row=6, column=0, sticky="w", pady=(8, 16))

        ctk.CTkLabel(main, text="Guess History", font=(FONT_FAMILY, 15, "bold"),
                     text_color=TEXT).grid(row=7, column=0, sticky="w", pady=(4, 6))

        self.history_frame = ctk.CTkScrollableFrame(main, height=180, fg_color=FIELD,
                                                      corner_radius=14)
        self.history_frame.grid(row=8, column=0, sticky="ew")

  
    def validate_input_live(self, event=None):
        text = self.guess_entry.get().strip()
        low, high = DIFFICULTIES[self.difficulty]["range"]

        if text == "":
            self.guess_entry.configure(border_color=FIELD)
            self.validation_label.configure(text="")
            self.submit_btn.configure(state="normal" if not self.game_over else "disabled")
            return

        if not text.isdigit():
            self.guess_entry.configure(border_color=ERROR)
            self.validation_label.configure(text="Numbers only", text_color=ERROR)
            self.submit_btn.configure(state="disabled")
            return

        value = int(text)
        if value < low or value > high:
            self.guess_entry.configure(border_color=ERROR)
            self.validation_label.configure(text=f"Must be between {low} and {high}",
                                             text_color=ERROR)
            self.submit_btn.configure(state="disabled")
            return

        self.guess_entry.configure(border_color=ACCENT)
        self.validation_label.configure(text="Looks good — press Enter", text_color=ACCENT)
        if not self.game_over:
            self.submit_btn.configure(state="normal")

    def clear_entry(self):
        self.guess_entry.delete(0, "end")
        self.validate_input_live()

   
    def new_game(self):
        low, high = DIFFICULTIES[self.difficulty]["range"]
        self.hints_left = DIFFICULTIES[self.difficulty]["hints"]
        self.secret_number = random.randint(low, high)
        self.min_range, self.max_range = low, high
        self.attempts = 0
        self.game_over = False

        self.range_label.configure(
            text=f"Range: {low}–{high}"
        )
        self.feedback_label.configure(text="Make your first guess!", text_color=ACCENT)
        self.attempts_label.configure(text="Attempts: 0")
        self.hints_label.configure(text=f"💡 Hints left: {self.hints_left}")
        self.validation_label.configure(text="")
        self.guess_entry.configure(state="normal", border_color=FIELD)
        self.submit_btn.configure(state="normal")
        self.hint_btn.configure(state="normal" if self.hints_left > 0 else "disabled")
        self.giveup_btn.configure(state="normal")
        self.guess_entry.delete(0, "end")
        self.guess_entry.focus()

        for widget in self.history_frame.winfo_children():
            widget.destroy()

    def add_history_entry(self, guess, result_text, color):
        row = ctk.CTkFrame(self.history_frame, fg_color="transparent")
        row.pack(fill="x", pady=3, padx=8)
        timestamp = datetime.now().strftime("%H:%M:%S")
        ctk.CTkLabel(row, text=f"#{self.attempts}", width=35, font=(FONT_FAMILY, 12),
                     text_color=SUBTEXT).pack(side="left")
        ctk.CTkLabel(row, text=f"Guessed {guess}", width=110, font=(FONT_FAMILY, 12),
                     text_color=TEXT).pack(side="left")
        ctk.CTkLabel(row, text=result_text, text_color=color,
                     font=(FONT_FAMILY, 12, "bold")).pack(side="left")
        ctk.CTkLabel(row, text=timestamp, text_color=SUBTEXT, width=70,
                     font=(FONT_FAMILY, 11)).pack(side="right")

    def flash_entry_border(self, color, times=3, delay=120):
        def pulse(n):
            if n <= 0:
                self.guess_entry.configure(border_color=FIELD)
                return
            current = color if n % 2 == 0 else FIELD
            self.guess_entry.configure(border_color=current)
            self.after(delay, lambda: pulse(n - 1))
        pulse(times * 2)

    def give_hint(self):
        if self.game_over or self.hints_left <= 0:
            return
        self.hints_left -= 1
        self.hints_label.configure(text=f"💡 Hints left: {self.hints_left}")
        if self.hints_left <= 0:
            self.hint_btn.configure(state="disabled")

        parity = "even" if self.secret_number % 2 == 0 else "odd"
        low, high = self.min_range, self.max_range
        mid = (low + high) // 2
        half = "lower half" if self.secret_number <= mid else "upper half"
        hint_text = f"💡 It's an {parity} number, in the {half} of {low}-{high}."
        self.feedback_label.configure(text=hint_text, text_color=WARNING)
        self.add_history_entry("—", "Used a hint", WARNING)

    def give_up(self):
        if self.game_over:
            return
        self.feedback_label.configure(
            text=f"🏳 You gave up. The number was {self.secret_number}",
            text_color=ERROR
        )
        self.add_history_entry("—", "Gave up", ERROR)
        self.end_game(won=False)

    def check_guess(self):
        if self.game_over:
            return

        guess_text = self.guess_entry.get().strip()
        low, high = DIFFICULTIES[self.difficulty]["range"]

        if not guess_text.isdigit() or not (low <= int(guess_text) <= high):
            self.flash_entry_border(ERROR)
            self.validation_label.configure(text=f"Must be a number between {low} and {high}",
                                             text_color=ERROR)
            return

        guess = int(guess_text)
        self.attempts += 1
        self.guess_entry.delete(0, "end")

        if guess < self.secret_number:
            self.feedback_label.configure(text="📉 Too Low!", text_color=ERROR)
            self.min_range = max(self.min_range, guess + 1)
            self.add_history_entry(guess, "Too Low", ERROR)
            self.flash_entry_border(ERROR, times=1)
        elif guess > self.secret_number:
            self.feedback_label.configure(text="📈 Too High!", text_color=ERROR)
            self.max_range = min(self.max_range, guess - 1)
            self.add_history_entry(guess, "Too High", ERROR)
            self.flash_entry_border(ERROR, times=1)
        else:
            self.feedback_label.configure(
                text=f"🎉 Correct! The number was {self.secret_number}",
                text_color=SUCCESS
            )
            self.add_history_entry(guess, "Correct!", SUCCESS)
            self.flash_entry_border(SUCCESS, times=2)
            self.end_game(won=True)
            return

        self.attempts_label.configure(text=f"Attempts: {self.attempts}")

    def end_game(self, won):
        self.game_over = True
        self.guess_entry.configure(state="disabled")
        self.submit_btn.configure(state="disabled")
        self.hint_btn.configure(state="disabled")
        self.giveup_btn.configure(state="disabled")

        if won:
            best = self.scores.get(self.difficulty)
            if best is None or self.attempts < best:
                self.scores[self.difficulty] = self.attempts
                save_scores(self.scores)
                self.refresh_scoreboard()


if __name__ == "__main__":
    app = GuessingGameApp()
    app.mainloop()
