import random
import json
import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText

LEADERBOARD_FILE = "leaderboard.json"

DIFFICULTIES = {
    "easy": {"range": (1, 50), "max_attempts": 10, "multiplier": 1.0, "color": "#4CAF50"},
    "medium": {"range": (1, 100), "max_attempts": 7, "multiplier": 1.5, "color": "#FF9800"},
    "hard": {"range": (1, 500), "max_attempts": 8, "multiplier": 2.5, "color": "#F44336"},
    "insane": {"range": (1, 1000), "max_attempts": 8, "multiplier": 4.0, "color": "#9C27B0"},
}


def load_leaderboard():
    if os.path.exists(LEADERBOARD_FILE):
        with open(LEADERBOARD_FILE) as f:
            return json.load(f)
    return []


def save_leaderboard(board):
    with open(LEADERBOARD_FILE, "w") as f:
        json.dump(board, f, indent=2)


def calculate_score(attempts, max_attempts, multiplier, time_seconds):
    base = max(0, (max_attempts - attempts + 1) * 100)
    time_bonus = max(0, 100 - int(time_seconds / 2))
    return int((base + time_bonus) * multiplier)


def get_hint(guess, secret, prev_guess=None):
    diff = abs(guess - secret)
    direction = "Go HIGHER!" if guess < secret else "Go LOWER!"

    if diff == 0:
        return "EXACT HIT!"
    elif diff <= 2:
        hot = "SCORCHING HOT!"
    elif diff <= 5:
        hot = "Very HOT!"
    elif diff <= 10:
        hot = "Hot!"
    elif diff <= 20:
        hot = "Warm..."
    elif diff <= 50:
        hot = "Cold..."
    else:
        hot = "FREEZING!"

    trend = ""
    if prev_guess is not None:
        prev_diff = abs(prev_guess - secret)
        if diff < prev_diff:
            trend = " Getting closer!"
        elif diff > prev_diff:
            trend = " Moving away!"
        else:
            trend = " Same distance."

    return f"{direction}  {hot}{trend}"


class GuessNumberGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Guess The Number Game")
        self.root.geometry("800x700")
        self.root.configure(bg='#2C3E50')

        # Game state
        self.player_name = ""
        self.total_score = 0
        self.streak = 0
        self.current_game = None
        self.game_active = False

        # Setup styles
        self.setup_styles()

        # Create main container
        self.main_container = ttk.Frame(root, style='Main.TFrame')
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Show name input screen
        self.show_name_input()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')

        # Configure custom styles
        style.configure('Main.TFrame', background='#2C3E50')
        style.configure('Title.TLabel', background='#2C3E50', foreground='#ECF0F1',
                        font=('Arial', 24, 'bold'))
        style.configure('Subtitle.TLabel', background='#2C3E50', foreground='#BDC3C7',
                        font=('Arial', 12))
        style.configure('Score.TLabel', background='#2C3E50', foreground='#3498DB',
                        font=('Arial', 14, 'bold'))
        style.configure('Game.TFrame', background='#34495E')
        style.configure('Custom.TButton', font=('Arial', 11, 'bold'), padding=10)
        style.map('Custom.TButton', background=[('active', '#2980B9')])

    def show_name_input(self):
        # Clear main container
        for widget in self.main_container.winfo_children():
            widget.destroy()

        # Title
        title_label = ttk.Label(self.main_container, text="GUESS THE NUMBER",
                                style='Title.TLabel')
        title_label.pack(pady=30)

        subtitle_label = ttk.Label(self.main_container,
                                   text="Test your intuition and luck!",
                                   style='Subtitle.TLabel')
        subtitle_label.pack(pady=10)

        # Name input frame
        name_frame = ttk.Frame(self.main_container, style='Game.TFrame')
        name_frame.pack(pady=50, padx=50, fill=tk.BOTH, expand=True)

        ttk.Label(name_frame, text="Enter Your Name:",
                  font=('Arial', 14), background='#34495E', foreground='#ECF0F1').pack(pady=20)

        self.name_entry = ttk.Entry(name_frame, font=('Arial', 14), width=30)
        self.name_entry.pack(pady=10)
        self.name_entry.bind('<Return>', lambda e: self.start_game())

        start_btn = ttk.Button(name_frame, text="[Start] Play",
                               command=self.start_game, style='Custom.TButton')
        start_btn.pack(pady=20)

        # Show leaderboard button
        leaderboard_btn = ttk.Button(name_frame, text="View Leaderboard",
                                     command=self.show_leaderboard, style='Custom.TButton')
        leaderboard_btn.pack(pady=10)

        # Focus on name entry
        self.name_entry.focus()

    def start_game(self):
        self.player_name = self.name_entry.get().strip()
        if not self.player_name:
            messagebox.showwarning("Name Required", "Please enter your name to continue!")
            return

        self.show_difficulty_selection()

    def show_difficulty_selection(self):
        # Clear main container
        for widget in self.main_container.winfo_children():
            widget.destroy()

        # Header with player info
        header_frame = ttk.Frame(self.main_container)
        header_frame.pack(fill=tk.X, pady=10)

        ttk.Label(header_frame, text=f"Player: {self.player_name}",
                  style='Score.TLabel').pack(side=tk.LEFT, padx=10)
        ttk.Label(header_frame, text=f"Total Score: {self.total_score}",
                  style='Score.TLabel').pack(side=tk.RIGHT, padx=10)

        # Title
        title_label = ttk.Label(self.main_container, text="Select Difficulty",
                                style='Title.TLabel')
        title_label.pack(pady=30)

        # Difficulty buttons frame
        diff_frame = ttk.Frame(self.main_container)
        diff_frame.pack(pady=30)

        difficulties = [
            ("EASY", "easy", "1-50", "10 attempts", "#4CAF50"),
            ("MEDIUM", "medium", "1-100", "7 attempts", "#FF9800"),
            ("HARD", "hard", "1-500", "8 attempts", "#F44336"),
            ("INSANE", "insane", "1-1000", "8 attempts", "#9C27B0")
        ]

        for name, diff, range_text, attempts, color in difficulties:
            btn_frame = ttk.Frame(diff_frame)
            btn_frame.pack(pady=10)

            btn = tk.Button(btn_frame, text=f"{name}\n{range_text}\n{attempts}",
                            font=('Arial', 12, 'bold'), bg=color, fg='white',
                            width=20, height=3, cursor='hand2',
                            command=lambda d=diff: self.start_game_session(d))
            btn.pack()

        # Back button
        back_btn = ttk.Button(self.main_container, text="< Change Name",
                              command=self.show_name_input, style='Custom.TButton')
        back_btn.pack(pady=20)

        # Show leaderboard button
        leaderboard_btn = ttk.Button(self.main_container, text="Leaderboard",
                                     command=self.show_leaderboard, style='Custom.TButton')
        leaderboard_btn.pack(pady=10)

    def start_game_session(self, difficulty):
        self.current_game = GameSession(self.player_name, difficulty, self)
        self.game_active = True
        self.current_game.show_game_ui()

    def end_game_session(self, score_earned):
        if score_earned > 0:
            self.streak += 1
            self.total_score += score_earned
            message = f"Great job! You earned {score_earned} points!\nStreak: {self.streak}"
            messagebox.showinfo("Game Complete!", message)
        else:
            self.streak = 0
            messagebox.showinfo("Game Over", "Better luck next time! Keep practicing!")

        self.show_difficulty_selection()

    def show_leaderboard(self):
        board = load_leaderboard()
        if not board:
            messagebox.showinfo("Leaderboard", "No scores yet. Be the first!")
            return

        board_sorted = sorted(board, key=lambda x: -x["score"])

        # Create leaderboard window
        leaderboard_window = tk.Toplevel(self.root)
        leaderboard_window.title("Leaderboard")
        leaderboard_window.geometry("500x400")
        leaderboard_window.configure(bg='#2C3E50')

        # Title
        title_label = tk.Label(leaderboard_window, text="TOP PLAYERS",
                               font=('Arial', 18, 'bold'), bg='#2C3E50', fg='#ECF0F1')
        title_label.pack(pady=20)

        # Create treeview for leaderboard
        tree_frame = ttk.Frame(leaderboard_window)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        tree = ttk.Treeview(tree_frame, columns=("Rank", "Name", "Score", "Difficulty", "Date"),
                            show="headings", height=15)

        tree.heading("Rank", text="Rank")
        tree.heading("Name", text="Name")
        tree.heading("Score", text="Score")
        tree.heading("Difficulty", text="Difficulty")
        tree.heading("Date", text="Date")

        tree.column("Rank", width=50)
        tree.column("Name", width=120)
        tree.column("Score", width=80)
        tree.column("Difficulty", width=80)
        tree.column("Date", width=100)

        # Add scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Add data
        for i, entry in enumerate(board_sorted[:20], 1):
            tree.insert("", tk.END, values=(
                i, entry['name'], entry['score'],
                entry['difficulty'].capitalize(), entry['date']
            ))

        # Close button
        close_btn = ttk.Button(leaderboard_window, text="Close",
                               command=leaderboard_window.destroy, style='Custom.TButton')
        close_btn.pack(pady=20)


class GameSession:
    def __init__(self, player_name, difficulty, parent_gui):
        self.player_name = player_name
        self.difficulty = difficulty
        self.parent_gui = parent_gui
        self.cfg = DIFFICULTIES[difficulty]
        self.secret = random.randint(self.cfg["range"][0], self.cfg["range"][1])
        self.attempts = 0
        self.max_attempts = self.cfg["max_attempts"]
        self.prev_guess = None
        self.history = []
        self.start_time = datetime.now()
        self.game_window = None

    def show_game_ui(self):
        # Create game window
        self.game_window = tk.Toplevel(self.parent_gui.root)
        self.game_window.title(f"Guess The Number - {self.difficulty.upper()}")
        self.game_window.geometry("600x500")
        self.game_window.configure(bg='#34495E')
        self.game_window.protocol("WM_DELETE_WINDOW", self.exit_game)

        # Game info frame
        info_frame = ttk.Frame(self.game_window)
        info_frame.pack(fill=tk.X, padx=20, pady=10)

        ttk.Label(info_frame, text=f"Player: {self.player_name}",
                  font=('Arial', 12), background='#34495E', foreground='#ECF0F1').pack(side=tk.LEFT)
        ttk.Label(info_frame, text=f"Difficulty: {self.difficulty.upper()}",
                  font=('Arial', 12, 'bold'), background='#34495E',
                  foreground=self.cfg["color"]).pack(side=tk.RIGHT)

        # Range frame
        range_frame = ttk.Frame(self.game_window, style='Game.TFrame')
        range_frame.pack(fill=tk.X, padx=20, pady=10)

        lo, hi = self.cfg["range"]
        range_label = tk.Label(range_frame,
                               text=f"Guess the number between {lo} and {hi}",
                               font=('Arial', 14, 'bold'), bg='#34495E', fg='#ECF0F1')
        range_label.pack(pady=10)

        # Attempts remaining
        self.attempts_label = tk.Label(range_frame,
                                       text=f"Attempts remaining: {self.max_attempts}",
                                       font=('Arial', 12), bg='#34495E', fg='#FF9800')
        self.attempts_label.pack()

        # Game display frame
        game_frame = ttk.Frame(self.game_window, style='Game.TFrame')
        game_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Guess input
        input_frame = ttk.Frame(game_frame)
        input_frame.pack(pady=20)

        self.guess_entry = ttk.Entry(input_frame, font=('Arial', 16), width=15, justify='center')
        self.guess_entry.pack(side=tk.LEFT, padx=10)
        self.guess_entry.bind('<Return>', lambda e: self.make_guess())

        guess_btn = tk.Button(input_frame, text="GUESS!", font=('Arial', 12, 'bold'),
                              bg='#3498DB', fg='white', command=self.make_guess,
                              width=10, cursor='hand2')
        guess_btn.pack(side=tk.LEFT, padx=10)

        # Hint display
        self.hint_text = ScrolledText(game_frame, height=6, width=50,
                                      font=('Arial', 11), bg='#2C3E50', fg='#ECF0F1',
                                      wrap=tk.WORD, relief=tk.FLAT)
        self.hint_text.pack(pady=20, fill=tk.BOTH, expand=True)

        # History display
        history_label = tk.Label(game_frame, text="Guess History:",
                                 font=('Arial', 12, 'bold'), bg='#34495E', fg='#ECF0F1')
        history_label.pack()

        self.history_text = ScrolledText(game_frame, height=5, width=50,
                                         font=('Arial', 10), bg='#2C3E50', fg='#BDC3C7',
                                         wrap=tk.WORD, relief=tk.FLAT)
        self.history_text.pack(pady=10, fill=tk.BOTH, expand=True)

        # Action buttons frame
        action_frame = ttk.Frame(self.game_window)
        action_frame.pack(fill=tk.X, padx=20, pady=10)

        hint_btn = ttk.Button(action_frame, text="Get Hint (Odd/Even)",
                              command=self.give_hint, style='Custom.TButton')
        hint_btn.pack(side=tk.LEFT, padx=5)

        quit_btn = ttk.Button(action_frame, text="Quit Game",
                              command=self.exit_game, style='Custom.TButton')
        quit_btn.pack(side=tk.RIGHT, padx=5)

        self.guess_entry.focus()

        # Display initial hint
        self.update_hint_display("Enter your first guess to start the game!\nGood luck!")

    def make_guess(self):
        if not self.guess_entry.get():
            return

        try:
            guess = int(self.guess_entry.get())
            lo, hi = self.cfg["range"]

            if not (lo <= guess <= hi):
                self.update_hint_display(f"Out of range! Please guess between {lo} and {hi}.")
                self.guess_entry.delete(0, tk.END)
                return

            self.attempts += 1
            self.history.append(guess)
            remaining = self.max_attempts - self.attempts

            # Update attempts display
            self.attempts_label.config(text=f"Attempts remaining: {remaining}")
            if remaining <= 2:
                self.attempts_label.config(fg='#F44336')
            elif remaining <= 4:
                self.attempts_label.config(fg='#FF9800')
            else:
                self.attempts_label.config(fg='#4CAF50')

            # Add to history display
            self.history_text.insert(tk.END, f"Attempt {self.attempts}: {guess}\n")
            self.history_text.see(tk.END)

            if guess == self.secret:
                elapsed = (datetime.now() - self.start_time).seconds
                score = calculate_score(self.attempts, self.max_attempts,
                                        self.cfg["multiplier"], elapsed)

                # Calculate efficiency
                efficiency = (self.max_attempts - self.attempts) / self.max_attempts * 100

                result_msg = f"""
CORRECT! The number was {self.secret}!
Attempts: {self.attempts}/{self.max_attempts}
Time: {elapsed} seconds
Score: {score} points
Efficiency: {efficiency:.0f}%
"""
                messagebox.showinfo("You Won!", result_msg)

                # Save to leaderboard
                board = load_leaderboard()
                board.append({
                    "name": self.player_name,
                    "score": score,
                    "difficulty": self.difficulty,
                    "attempts": self.attempts,
                    "date": datetime.now().strftime("%Y-%m-%d"),
                })
                save_leaderboard(board)

                self.game_window.destroy()
                self.parent_gui.end_game_session(score)
                return

            # Get hint for wrong guess
            hint = get_hint(guess, self.secret, self.prev_guess)
            self.update_hint_display(hint)
            self.prev_guess = guess

            # Check if out of attempts
            if self.attempts >= self.max_attempts:
                elapsed = (datetime.now() - self.start_time).seconds
                messagebox.showinfo("Game Over",
                                    f"Out of attempts! The number was {self.secret}.\n"
                                    f"You made {self.attempts} attempts in {elapsed} seconds.")
                self.game_window.destroy()
                self.parent_gui.end_game_session(0)
                return

            self.guess_entry.delete(0, tk.END)
            self.guess_entry.focus()

        except ValueError:
            self.update_hint_display("[WARN] Please enter a valid number.")
            self.guess_entry.delete(0, tk.END)

    def give_hint(self):
        if len(self.history) > 0:
            parity = "even" if self.secret % 2 == 0 else "odd"
            self.update_hint_display(f"Hint: The number is {parity}.")
        else:
            self.update_hint_display("Make a guess first to get more detailed hints!")

    def update_hint_display(self, text):
        self.hint_text.delete(1.0, tk.END)
        self.hint_text.insert(1.0, text)

    def exit_game(self):
        if messagebox.askyesno("Quit Game", "Are you sure you want to quit this game?"):
            self.game_window.destroy()
            self.parent_gui.show_difficulty_selection()


def main():
    root = tk.Tk()
    app = GuessNumberGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()