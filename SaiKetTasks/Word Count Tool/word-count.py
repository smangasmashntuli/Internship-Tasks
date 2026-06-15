"""
Task 6: Word Count Tool - GUI Version with Scrollpanes
Features: Word/line/char counts, word frequency, top-N analysis,
          stop-word filtering, readability score, sentence analysis,
          export to JSON/CSV, support for PDF, DOCX, PPTX files.
"""

import re
import json
import csv
import os
from collections import Counter
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText

# Try to import document readers
try:
    import PyPDF2

    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

try:
    from docx import Document

    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False

try:
    from pptx import Presentation

    PPTX_SUPPORT = True
except ImportError:
    PPTX_SUPPORT = False

# Common English stop words
STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "that", "this", "these",
    "those", "it", "its", "he", "she", "they", "we", "i", "you", "my",
    "your", "his", "her", "our", "their", "not", "no", "so", "if", "as",
    "up", "out", "about", "into", "than", "then", "there", "here", "just",
    "also", "more", "all", "any", "each", "much", "such", "only", "very",
}


def read_pdf(filepath):
    """Extract text from PDF file."""
    if not PDF_SUPPORT:
        raise ImportError("PyPDF2 not installed. Run: pip install PyPDF2")

    text = ""
    with open(filepath, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        for page in pdf_reader.pages:
            text += page.extract_text()
            text += "\n"
    return text


def read_docx(filepath):
    """Extract text from DOCX file."""
    if not DOCX_SUPPORT:
        raise ImportError("python-docx not installed. Run: pip install python-docx")

    doc = Document(filepath)
    text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
    return text


def read_pptx(filepath):
    """Extract text from PPTX file."""
    if not PPTX_SUPPORT:
        raise ImportError("python-pptx not installed. Run: pip install python-pptx")

    prs = Presentation(filepath)
    text = ""
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text += shape.text + "\n"
    return text


def read_file(filepath):
    """Read a file and return its content. Supports TXT, PDF, DOCX, PPTX."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: '{filepath}'")

    file_ext = os.path.splitext(filepath)[1].lower()

    if file_ext == '.pdf':
        return read_pdf(filepath)
    elif file_ext == '.docx':
        return read_docx(filepath)
    elif file_ext == '.pptx':
        return read_pptx(filepath)
    else:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            return f.read()


def tokenize(text):
    """Extract clean words from text."""
    return re.findall(r"\b[a-zA-Z']+\b", text.lower())


def count_sentences(text):
    """Rough sentence count using punctuation heuristics."""
    sentences = re.split(r'[.!?]+', text)
    return len([s for s in sentences if s.strip()])


def avg_word_length(words):
    if not words:
        return 0
    return sum(len(w) for w in words) / len(words)


def flesch_kincaid_grade(text, words, sentences):
    """Estimate reading grade level (Flesch-Kincaid)."""
    if not words or not sentences:
        return None

    def count_syllables(word):
        word = word.lower().rstrip("e")
        return max(1, len(re.findall(r'[aeiou]+', word)))

    total_syllables = sum(count_syllables(w) for w in words)
    n_words = len(words)
    n_sentences = sentences

    grade = (0.39 * (n_words / n_sentences) +
             11.8 * (total_syllables / n_words) - 15.59)
    return round(grade, 1)


def word_frequency(words_raw, top_n=20, exclude_stopwords=False):
    """Return top-N word frequencies."""
    words = words_raw
    if exclude_stopwords:
        words = [w for w in words if w not in STOP_WORDS and len(w) > 2]
    counter = Counter(words)
    return counter.most_common(top_n)


class WordCountGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Professional Word Count Analyzer")
        self.root.geometry("1400x900")
        self.root.configure(bg='#f5f5f5')

        self.current_text = None
        self.current_filepath = None
        self.stats = None

        self.setup_styles()
        self.create_widgets()
        self.check_libraries()

    def setup_styles(self):
        self.colors = {
            'bg': '#f5f5f5',
            'header': '#2c3e50',
            'accent': '#3498db',
            'success': '#27ae60',
            'danger': '#e74c3c',
            'warning': '#f39c12',
            'info': '#1abc9c',
            'dark': '#2c3e50',
            'light': '#ecf0f1',
            'purple': '#9b59b6'
        }

    def check_libraries(self):
        """Check and display available document support."""
        support_msg = "Supported formats: TXT"
        if PDF_SUPPORT:
            support_msg += ", PDF"
        if DOCX_SUPPORT:
            support_msg += ", DOCX"
        if PPTX_SUPPORT:
            support_msg += ", PPTX"

        if not PDF_SUPPORT or not DOCX_SUPPORT or not PPTX_SUPPORT:
            self.status_bar.config(text=f"{support_msg} | Missing some libraries. Install with pip")
        else:
            self.status_bar.config(text=f"{support_msg} | Ready")

    def create_widgets(self):
        # Header
        header_frame = tk.Frame(self.root, bg=self.colors['header'], height=100)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)

        title = tk.Label(header_frame, text="Professional Word Count Analyzer",
                         font=('Arial', 24, 'bold'), bg=self.colors['header'], fg='white')
        title.pack(pady=(15, 5))

        subtitle = tk.Label(header_frame, text="Advanced Text Analysis | Document Support | Export Capabilities",
                            font=('Arial', 10), bg=self.colors['header'], fg=self.colors['light'])
        subtitle.pack()

        # Create main paned window for resizable panels
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 5))

        # Left Panel - File and Statistics (with scrollpane)
        left_container = ttk.Frame(main_paned)
        main_paned.add(left_container, weight=1)

        # Create canvas and scrollbar for left panel
        left_canvas = tk.Canvas(left_container, highlightthickness=0, bg=self.colors['bg'])
        left_scrollbar = tk.Scrollbar(left_container, orient=tk.VERTICAL, command=left_canvas.yview)
        left_scrollable_frame = tk.Frame(left_canvas, bg=self.colors['bg'])

        left_scrollable_frame.bind(
            "<Configure>",
            lambda e: left_canvas.configure(scrollregion=left_canvas.bbox("all"))
        )

        left_canvas.create_window((0, 0), window=left_scrollable_frame, anchor="nw", width=left_canvas.winfo_width())
        left_canvas.configure(yscrollcommand=left_scrollbar.set)

        # Bind canvas resize
        def _configure_left_canvas(event):
            left_canvas.itemconfig(1, width=event.width)

        left_canvas.bind('<Configure>', _configure_left_canvas)

        # Pack left scrollable components
        left_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        left_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # File Controls (inside scrollable frame)
        file_frame = tk.LabelFrame(left_scrollable_frame, text="File Controls",
                                   font=('Arial', 12, 'bold'), bg=self.colors['bg'],
                                   fg=self.colors['dark'], padx=10, pady=10)
        file_frame.pack(fill=tk.X, pady=5, padx=5)

        btn_frame = tk.Frame(file_frame, bg=self.colors['bg'])
        btn_frame.pack()

        open_btn = tk.Button(btn_frame, text="[Open File]", command=self.open_file,
                             bg=self.colors['accent'], fg='white', font=('Arial', 10, 'bold'),
                             padx=15, pady=5, cursor='hand2')
        open_btn.pack(side=tk.LEFT, padx=5)

        self.file_label = tk.Label(file_frame, text="No file loaded",
                                   font=('Arial', 9), bg=self.colors['bg'], fg=self.colors['dark'])
        self.file_label.pack(pady=5)

        # Statistics Display (with internal scroll)
        stats_frame = tk.LabelFrame(left_scrollable_frame, text="Statistics",
                                    font=('Arial', 12, 'bold'), bg=self.colors['bg'],
                                    fg=self.colors['dark'], padx=10, pady=10)
        stats_frame.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)

        self.stats_text = ScrolledText(stats_frame, height=20, width=45,
                                       font=('Courier', 10), bg='white', wrap=tk.WORD)
        self.stats_text.pack(fill=tk.BOTH, expand=True)

        # Export Buttons
        export_frame = tk.LabelFrame(left_scrollable_frame, text="Export",
                                     font=('Arial', 12, 'bold'), bg=self.colors['bg'],
                                     fg=self.colors['dark'], padx=10, pady=10)
        export_frame.pack(fill=tk.X, pady=5, padx=5)

        export_btn_frame = tk.Frame(export_frame, bg=self.colors['bg'])
        export_btn_frame.pack()

        export_json_btn = tk.Button(export_btn_frame, text="Export JSON", command=self.export_json,
                                    bg=self.colors['purple'], fg='white', font=('Arial', 10),
                                    padx=10, pady=3, cursor='hand2')
        export_json_btn.pack(side=tk.LEFT, padx=5)

        export_csv_btn = tk.Button(export_btn_frame, text="Export CSV", command=self.export_csv,
                                   bg=self.colors['info'], fg='white', font=('Arial', 10),
                                   padx=10, pady=3, cursor='hand2')
        export_csv_btn.pack(side=tk.LEFT, padx=5)

        export_report_btn = tk.Button(export_btn_frame, text="Export Report", command=self.export_report,
                                      bg=self.colors['warning'], fg='white', font=('Arial', 10),
                                      padx=10, pady=3, cursor='hand2')
        export_report_btn.pack(side=tk.LEFT, padx=5)

        # Right Panel - Analysis (with scrollpane)
        right_container = ttk.Frame(main_paned)
        main_paned.add(right_container, weight=2)

        # Create canvas and scrollbar for right panel
        right_canvas = tk.Canvas(right_container, highlightthickness=0, bg=self.colors['bg'])
        right_scrollbar = tk.Scrollbar(right_container, orient=tk.VERTICAL, command=right_canvas.yview)
        right_scrollable_frame = tk.Frame(right_canvas, bg=self.colors['bg'])

        right_scrollable_frame.bind(
            "<Configure>",
            lambda e: right_canvas.configure(scrollregion=right_canvas.bbox("all"))
        )

        right_canvas.create_window((0, 0), window=right_scrollable_frame, anchor="nw", width=right_canvas.winfo_width())
        right_canvas.configure(yscrollcommand=right_scrollbar.set)

        # Bind canvas resize
        def _configure_right_canvas(event):
            right_canvas.itemconfig(1, width=event.width)

        right_canvas.bind('<Configure>', _configure_right_canvas)

        # Pack right scrollable components
        right_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        right_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Text Preview (inside scrollable frame)
        preview_frame = tk.LabelFrame(right_scrollable_frame, text="Text Preview",
                                      font=('Arial', 12, 'bold'), bg=self.colors['bg'],
                                      fg=self.colors['dark'], padx=10, pady=10)
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)

        self.preview_text = ScrolledText(preview_frame, height=10, width=60,
                                         font=('Consolas', 10), wrap=tk.WORD)
        self.preview_text.pack(fill=tk.BOTH, expand=True)

        # Word Frequency Analysis
        freq_frame = tk.LabelFrame(right_scrollable_frame, text="Word Frequency Analysis",
                                   font=('Arial', 12, 'bold'), bg=self.colors['bg'],
                                   fg=self.colors['dark'], padx=10, pady=10)
        freq_frame.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)

        # Controls for frequency
        freq_control_frame = tk.Frame(freq_frame, bg=self.colors['bg'])
        freq_control_frame.pack(fill=tk.X, pady=5)

        tk.Label(freq_control_frame, text="Top N:", bg=self.colors['bg']).pack(side=tk.LEFT, padx=5)
        self.top_n_var = tk.StringVar(value="20")
        top_n_entry = tk.Entry(freq_control_frame, textvariable=self.top_n_var, width=5)
        top_n_entry.pack(side=tk.LEFT, padx=5)

        self.exclude_stopwords_var = tk.BooleanVar()
        stopword_cb = tk.Checkbutton(freq_control_frame, text="Exclude Stop Words",
                                     variable=self.exclude_stopwords_var,
                                     bg=self.colors['bg'], command=self.update_frequency)
        stopword_cb.pack(side=tk.LEFT, padx=10)

        refresh_btn = tk.Button(freq_control_frame, text="Refresh", command=self.update_frequency,
                                bg=self.colors['accent'], fg='white', font=('Arial', 9),
                                cursor='hand2')
        refresh_btn.pack(side=tk.LEFT, padx=5)

        # Frequency display
        self.freq_text = ScrolledText(freq_frame, height=12, width=60,
                                      font=('Courier', 10))
        self.freq_text.pack(fill=tk.BOTH, expand=True, pady=5)

        # Readability Analysis
        readability_frame = tk.LabelFrame(right_scrollable_frame, text="Readability Analysis",
                                          font=('Arial', 12, 'bold'), bg=self.colors['bg'],
                                          fg=self.colors['dark'], padx=10, pady=10)
        readability_frame.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)

        self.readability_text = ScrolledText(readability_frame, height=8, width=60,
                                             font=('Arial', 10), bg='white', wrap=tk.WORD)
        self.readability_text.pack(fill=tk.BOTH, expand=True)

        # Add mousewheel scrolling for both canvases
        def _on_mousewheel_left(event):
            left_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _on_mousewheel_right(event):
            right_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        left_canvas.bind("<MouseWheel>", _on_mousewheel_left)
        right_canvas.bind("<MouseWheel>", _on_mousewheel_right)

        # Status Bar
        self.status_bar = tk.Label(self.root, text="Ready", bd=1, relief=tk.SUNKEN,
                                   anchor=tk.W, bg=self.colors['light'], fg=self.colors['dark'])
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # Add some padding at the bottom of scrollable frames
        tk.Frame(left_scrollable_frame, height=10, bg=self.colors['bg']).pack()
        tk.Frame(right_scrollable_frame, height=10, bg=self.colors['bg']).pack()

    def open_file(self):
        """Open and analyze a file."""
        filetypes = [
            ("All Supported Files", "*.txt *.pdf *.docx *.pptx"),
            ("Text Files", "*.txt"),
            ("PDF Files", "*.pdf"),
            ("Word Documents", "*.docx"),
            ("PowerPoint Files", "*.pptx"),
            ("All Files", "*.*")
        ]

        filepath = filedialog.askopenfilename(title="Select a file", filetypes=filetypes)
        if not filepath:
            return

        try:
            self.status_bar.config(text=f"Loading {os.path.basename(filepath)}...")
            self.root.update()

            # Read file
            text = read_file(filepath)
            self.current_text = text
            self.current_filepath = filepath

            # Update preview
            self.preview_text.delete(1.0, tk.END)
            preview = text[:1000] + ("..." if len(text) > 1000 else "")
            self.preview_text.insert(1.0, preview)

            # Update file label
            self.file_label.config(text=f"Loaded: {os.path.basename(filepath)}")

            # Analyze
            self.analyze_text()

            self.status_bar.config(text=f"Successfully loaded and analyzed {os.path.basename(filepath)}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {str(e)}")
            self.status_bar.config(text="Error loading file")

    def analyze_text(self):
        """Analyze the loaded text."""
        if not self.current_text:
            return

        # Calculate statistics
        lines = self.current_text.splitlines()
        words_raw = tokenize(self.current_text)
        sentences = count_sentences(self.current_text)
        chars = len(self.current_text)
        chars_no_spaces = len(self.current_text.replace(" ", "").replace("\n", ""))
        paragraphs = [p.strip() for p in self.current_text.split("\n\n") if p.strip()]
        unique_words = set(words_raw)
        avg_wl = avg_word_length(words_raw)
        grade = flesch_kincaid_grade(self.current_text, words_raw, sentences)
        avg_sentence_len = len(words_raw) / sentences if sentences > 0 else 0

        # Store stats
        self.stats = {
            "filename": os.path.basename(self.current_filepath) if self.current_filepath else "Text Input",
            "lines": len(lines),
            "blank_lines": sum(1 for l in lines if not l.strip()),
            "paragraphs": len(paragraphs),
            "sentences": sentences,
            "words": len(words_raw),
            "unique_words": len(unique_words),
            "characters": chars,
            "characters_no_spaces": chars_no_spaces,
            "avg_word_length": round(avg_wl, 2),
            "avg_sentence_length": round(avg_sentence_len, 1),
            "fk_grade": grade,
            "words_raw": words_raw
        }

        # Display statistics
        self.display_statistics()

        # Update frequency
        self.update_frequency()

        # Update readability
        self.display_readability()

    def display_statistics(self):
        """Display statistics in the stats text area."""
        self.stats_text.delete(1.0, tk.END)
        vocab_richness = (self.stats['unique_words'] / self.stats['words'] * 100) if self.stats['words'] else 0

        stats_display = f"""
BASIC STATISTICS
{'=' * 40}

File: {self.stats['filename']}
{'-' * 40}

Lines:                    {self.stats['lines']:>10,}
Blank Lines:              {self.stats['blank_lines']:>10,}
Paragraphs:               {self.stats['paragraphs']:>10,}
Sentences:                {self.stats['sentences']:>10,}

Words (Total):            {self.stats['words']:>10,}
Words (Unique):           {self.stats['unique_words']:>10,}
Characters:               {self.stats['characters']:>10,}
Characters (No Spaces):   {self.stats['characters_no_spaces']:>10,}

{'-' * 40}
Average Word Length:      {self.stats['avg_word_length']:>10.2f} chars
Average Sentence Length:  {self.stats['avg_sentence_length']:>10.1f} words

Vocabulary Richness:      {vocab_richness:>9.1f}%
{'-' * 40}
"""

        if self.stats['fk_grade'] is not None:
            grade = self.stats['fk_grade']
            if grade <= 5:
                level = "Elementary School"
            elif grade <= 8:
                level = "Middle School"
            elif grade <= 12:
                level = "High School"
            else:
                level = "College Level"

            stats_display += f"""
READABILITY (Flesch-Kincaid)
Grade Level:              {grade:>10.1f}
Reading Level:            {level:>20}
{'=' * 40}
"""

        self.stats_text.insert(1.0, stats_display)

    def update_frequency(self):
        """Update word frequency display."""
        if not self.stats:
            return

        try:
            n = int(self.top_n_var.get())
            exclude = self.exclude_stopwords_var.get()

            freq = word_frequency(self.stats['words_raw'], n, exclude)

            self.freq_text.delete(1.0, tk.END)

            if not freq:
                self.freq_text.insert(1.0, "No words found.")
                return

            # Calculate max count for bar chart
            max_count = freq[0][1]
            bar_max = 40

            # Create bar chart
            title = f"Top {n} Words"
            if exclude:
                title += " (Stop Words Excluded)"

            self.freq_text.insert(1.0, f"{title}\n{'-' * 60}\n\n")

            for word, count in freq:
                bar_len = int((count / max_count) * bar_max)
                bar = "#" * bar_len
                self.freq_text.insert(tk.END, f"{word:>20}  {count:>5}  {bar}\n")

            self.freq_text.insert(tk.END, f"\n{'-' * 60}\n")

        except ValueError:
            messagebox.showwarning("Invalid Input", "Please enter a valid number for N")

    def display_readability(self):
        """Display readability analysis."""
        if not self.stats:
            return

        self.readability_text.delete(1.0, tk.END)

        if self.stats['fk_grade'] is not None:
            grade = self.stats['fk_grade']
            vocab_richness = (self.stats['unique_words'] / self.stats['words'] * 100) if self.stats['words'] else 0

            if grade <= 5:
                level = "Very Easy (Elementary School)"
                description = "Simple language, suitable for young readers"
            elif grade <= 8:
                level = "Easy (Middle School)"
                description = "Clear and straightforward content"
            elif grade <= 12:
                level = "Average (High School)"
                description = "Moderate complexity, general audience"
            else:
                level = "Advanced (College Level)"
                description = "Complex vocabulary and sentence structure"

            readability_text = f"""
READABILITY ASSESSMENT

Flesch-Kincaid Grade Level: {grade}

Reading Level: {level}
Description: {description}

RECOMMENDATIONS:
- {'Good for general audience' if grade <= 12 else 'May be challenging for some readers'}
- {'Consider simplifying for broader reach' if grade > 10 else 'Well-optimized for readability'}
- Sentence length: {self.stats['avg_sentence_length']} words (average)
- Word length: {self.stats['avg_word_length']} characters (average)

VOCABULARY INSIGHTS
- Total Unique Words: {self.stats['unique_words']:,}
- Vocabulary Richness: {vocab_richness:.1f}%
- {'Good vocabulary variety' if vocab_richness > 20 else 'Limited vocabulary variety'}
"""
        else:
            readability_text = "Unable to calculate readability. Please ensure text has sufficient content."

        self.readability_text.insert(1.0, readability_text)

    def export_json(self):
        """Export statistics to JSON."""
        if not self.stats:
            messagebox.showwarning("No Data", "Please load a file first")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            initialfile=f"wordcount_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

        if filename:
            export_data = {k: v for k, v in self.stats.items() if k != "words_raw"}
            export_data["top_words"] = [{"word": w, "count": c} for w, c in
                                        word_frequency(self.stats['words_raw'], 50, False)]

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2)

            messagebox.showinfo("Success", f"Exported to {filename}")
            self.status_bar.config(text=f"Exported to {os.path.basename(filename)}")

    def export_csv(self):
        """Export word frequency to CSV."""
        if not self.stats:
            messagebox.showwarning("No Data", "Please load a file first")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"wordfreq_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )

        if filename:
            freq = word_frequency(self.stats['words_raw'], 100, False)

            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Rank", "Word", "Count", "Percentage"])
                total_words = self.stats['words']

                for i, (word, count) in enumerate(freq, 1):
                    percentage = (count / total_words) * 100
                    writer.writerow([i, word, count, f"{percentage:.2f}%"])

            messagebox.showinfo("Success", f"Exported to {filename}")
            self.status_bar.config(text=f"Exported to {os.path.basename(filename)}")

    def export_report(self):
        """Export a complete report in text format."""
        if not self.stats:
            messagebox.showwarning("No Data", "Please load a file first")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
            initialfile=f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )

        if filename:
            with open(filename, 'w', encoding='utf-8') as f:
                # Write header
                f.write("=" * 70 + "\n")
                f.write("WORD COUNT ANALYSIS REPORT\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 70 + "\n\n")

                # Write basic statistics
                f.write("BASIC STATISTICS\n")
                f.write("-" * 40 + "\n")
                for key, value in self.stats.items():
                    if key not in ["words_raw", "filename"]:
                        f.write(f"{key.replace('_', ' ').title():<25}: {value}\n")
                f.write("\n")

                # Write top words
                f.write("TOP 20 WORDS\n")
                f.write("-" * 40 + "\n")
                freq = word_frequency(self.stats['words_raw'], 20, False)
                for word, count in freq:
                    f.write(f"{word:<20} {count:>5}\n")
                f.write("\n")

                # Write readability analysis
                f.write("READABILITY ANALYSIS\n")
                f.write("-" * 40 + "\n")
                if self.stats['fk_grade']:
                    f.write(f"Flesch-Kincaid Grade Level: {self.stats['fk_grade']}\n")
                    f.write(f"Average Sentence Length: {self.stats['avg_sentence_length']} words\n")
                    f.write(f"Average Word Length: {self.stats['avg_word_length']} characters\n")
                f.write("\n")

                f.write("=" * 70 + "\n")
                f.write("End of Report\n")

            messagebox.showinfo("Success", f"Report saved to {filename}")
            self.status_bar.config(text=f"Report saved to {os.path.basename(filename)}")


def main():
    root = tk.Tk()
    app = WordCountGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()