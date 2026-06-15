"""
Task 3: Basic File Handling - GUI Version with Office Support
Features: Read/write text files, PDF, DOCX, PPTX files, find & replace with regex support,
          backup creation, line/word/char stats, undo last change.
"""

import os
import re
import shutil
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText

# Import office document readers
try:
    import PyPDF2

    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("Warning: PyPDF2 not installed. PDF support disabled.")

try:
    from docx import Document

    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False
    print("Warning: python-docx not installed. DOCX support disabled.")

try:
    from pptx import Presentation

    PPTX_SUPPORT = True
except ImportError:
    PPTX_SUPPORT = False
    print("Warning: python-pptx not installed. PPTX support disabled.")

BACKUP_DIR = "file_backups"


def ensure_backup_dir():
    os.makedirs(BACKUP_DIR, exist_ok=True)


def read_pdf(filepath):
    """Extract text from PDF file."""
    if not PDF_SUPPORT:
        raise ImportError("PyPDF2 is not installed. Install with: pip install PyPDF2")

    text = ""
    try:
        with open(filepath, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text += page.extract_text()
                text += "\n\n--- Page Break ---\n\n"
        return text
    except Exception as e:
        raise Exception(f"Error reading PDF: {str(e)}")


def read_docx(filepath):
    """Extract text from DOCX file."""
    if not DOCX_SUPPORT:
        raise ImportError("python-docx is not installed. Install with: pip install python-docx")

    text = ""
    try:
        doc = Document(filepath)
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text
    except Exception as e:
        raise Exception(f"Error reading DOCX: {str(e)}")


def read_pptx(filepath):
    """Extract text from PPTX file."""
    if not PPTX_SUPPORT:
        raise ImportError("python-pptx is not installed. Install with: pip install python-pptx")

    text = ""
    try:
        prs = Presentation(filepath)
        for slide_num, slide in enumerate(prs.slides, 1):
            text += f"\n--- Slide {slide_num} ---\n"
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    if shape.text.strip():
                        text += shape.text + "\n"
        return text
    except Exception as e:
        raise Exception(f"Error reading PPTX: {str(e)}")


def read_file(filepath):
    """Read a file and return its content. Supports TXT, PDF, DOCX, PPTX."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: '{filepath}'")
    if not os.path.isfile(filepath):
        raise IsADirectoryError(f"'{filepath}' is a directory, not a file.")

    file_ext = os.path.splitext(filepath)[1].lower()

    # Handle different file types
    if file_ext == '.pdf':
        content = read_pdf(filepath)
        return content, "PDF file loaded. Text extracted for editing."
    elif file_ext == '.docx':
        content = read_docx(filepath)
        return content, "DOCX file loaded. Text extracted for editing."
    elif file_ext == '.pptx':
        content = read_pptx(filepath)
        return content, "PPTX file loaded. Text extracted for editing."
    elif file_ext == '.txt':
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read(), None
        except UnicodeDecodeError:
            with open(filepath, "r", encoding="latin-1") as f:
                content = f.read()
            return content, "[WARN] File decoded with latin-1 fallback (not pure UTF-8)."
    else:
        # Try to read as text file
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read(), f"File type {file_ext} opened as text."
        except:
            raise ValueError(f"Unsupported file type: {file_ext}. Supported: .txt, .pdf, .docx, .pptx")


def write_file(filepath, content):
    """Write content back to a file. For office files, save as .txt."""
    file_ext = os.path.splitext(filepath)[1].lower()

    # For office files, suggest saving as .txt
    if file_ext in ['.pdf', '.docx', '.pptx']:
        new_filepath = filepath + '.txt'
        with open(new_filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return new_filepath
    else:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return filepath


def backup_file(filepath):
    """Create a timestamped backup of a file before modifying it."""
    ensure_backup_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.basename(filepath)
    backup_path = os.path.join(BACKUP_DIR, f"{filename}.{timestamp}.bak")
    shutil.copy2(filepath, backup_path)
    return backup_path


def file_stats(content, filepath):
    """Calculate detailed statistics about a file."""
    lines = content.splitlines()
    words = content.split()
    chars = len(content)
    chars_no_spaces = len(content.replace(" ", "").replace("\n", ""))
    paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]

    stats = {
        "filename": os.path.basename(filepath),
        "lines": len(lines),
        "words": len(words),
        "characters": chars,
        "characters_no_spaces": chars_no_spaces,
        "paragraphs": len(paragraphs),
        "size_bytes": os.path.getsize(filepath) if os.path.exists(filepath) else 0
    }
    return stats


def find_replace(content, find, replace, use_regex=False, case_sensitive=True):
    """
    Find and replace text. Returns (new_content, count).
    Supports plain text or regex patterns.
    """
    if use_regex:
        flags = 0 if case_sensitive else re.IGNORECASE
        try:
            new_content, count = re.subn(find, replace, content, flags=flags)
        except re.error as e:
            raise ValueError(f"Invalid regex pattern: {e}")
    else:
        if case_sensitive:
            count = content.count(find)
            new_content = content.replace(find, replace)
        else:
            flags = re.IGNORECASE
            count = len(re.findall(re.escape(find), content, flags=flags))
            new_content = re.sub(re.escape(find), replace, content, flags=flags)

    return new_content, count


def find_occurrences(content, term, use_regex=False, case_sensitive=True):
    """Show all lines containing a term with line numbers."""
    flags = 0 if case_sensitive else re.IGNORECASE
    pattern = term if use_regex else re.escape(term)
    results = []
    for i, line in enumerate(content.splitlines(), 1):
        if re.search(pattern, line, flags=flags):
            results.append((i, line))
    return results


def list_backups(filepath):
    """List available backups for a given file."""
    ensure_backup_dir()
    filename = os.path.basename(filepath)
    backups = sorted([
        f for f in os.listdir(BACKUP_DIR) if f.startswith(filename + ".")
    ])
    return [os.path.join(BACKUP_DIR, b) for b in backups]


def restore_backup(filepath):
    """Restore the most recent backup."""
    backups = list_backups(filepath)
    if not backups:
        return None, "No backups found."
    latest = backups[-1]
    shutil.copy2(latest, filepath)
    return latest, f"Restored from: {os.path.basename(latest)}"


class FileHandlerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced File Handler Pro")
        self.root.geometry("1200x800")
        self.root.configure(bg='#1e1e1e')

        # Application state
        self.filepath = None
        self.content = None
        self.original_content = None
        self.unsaved_changes = False
        self.original_file_type = None

        # Setup styles
        self.setup_styles()

        # Create menu
        self.create_menu()

        # Create main layout
        self.create_widgets()

        # Bind keyboard shortcuts
        self.setup_shortcuts()

        # Check library support
        self.check_libraries()

        # Update status
        self.update_status("Ready. Open a file to begin.")

    def check_libraries(self):
        """Check and display available library support."""
        support_msg = "Supported formats: TXT"
        if PDF_SUPPORT:
            support_msg += ", PDF"
        if DOCX_SUPPORT:
            support_msg += ", DOCX"
        if PPTX_SUPPORT:
            support_msg += ", PPTX"

        if not PDF_SUPPORT or not DOCX_SUPPORT or not PPTX_SUPPORT:
            support_msg += "\n\nMissing libraries:"
            if not PDF_SUPPORT:
                support_msg += "\n• PyPDF2 (pip install PyPDF2)"
            if not DOCX_SUPPORT:
                support_msg += "\n• python-docx (pip install python-docx)"
            if not PPTX_SUPPORT:
                support_msg += "\n• python-pptx (pip install python-pptx)"

        self.update_status(support_msg.split('\n')[0])

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')

        # Configure custom styles
        style.configure('Title.TLabel', background='#1e1e1e', foreground='#ffffff',
                        font=('Arial', 16, 'bold'))
        style.configure('Stats.TLabel', background='#2d2d2d', foreground='#00ff00',
                        font=('Courier', 10))
        style.configure('Custom.TButton', padding=8, font=('Arial', 10))
        style.configure('Status.TLabel', background='#007acc', foreground='#ffffff')

    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open File...", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="Save", command=self.save_file, accelerator="Ctrl+S")
        file_menu.add_command(label="Save As...", command=self.save_as_file, accelerator="Ctrl+Shift+S")
        file_menu.add_separator()
        file_menu.add_command(label="Restore from Backup", command=self.restore_backup)
        file_menu.add_command(label="List Backups", command=self.list_backups)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.quit_app, accelerator="Ctrl+Q")

        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Find", command=self.show_find_dialog, accelerator="Ctrl+F")
        edit_menu.add_command(label="Replace", command=self.show_replace_dialog, accelerator="Ctrl+H")
        edit_menu.add_command(label="Replace with Regex", command=self.show_regex_dialog)
        edit_menu.add_separator()
        edit_menu.add_command(label="Undo", command=self.undo_changes, accelerator="Ctrl+Z")

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Show Statistics", command=self.show_stats)
        view_menu.add_command(label="Preview (First 20 lines)", command=self.show_preview)
        view_menu.add_separator()
        view_menu.add_command(label="Toggle Line Numbers", command=self.toggle_line_numbers)

        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Convert to Plain Text", command=self.convert_to_plain_text)
        tools_menu.add_command(label="Export as TXT", command=self.export_as_txt)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Help", command=self.show_help)
        help_menu.add_command(label="About", command=self.show_about)

    def setup_shortcuts(self):
        self.root.bind('<Control-o>', lambda e: self.open_file())
        self.root.bind('<Control-s>', lambda e: self.save_file())
        self.root.bind('<Control-S>', lambda e: self.save_as_file())
        self.root.bind('<Control-f>', lambda e: self.show_find_dialog())
        self.root.bind('<Control-h>', lambda e: self.show_replace_dialog())
        self.root.bind('<Control-z>', lambda e: self.undo_changes())
        self.root.bind('<Control-q>', lambda e: self.quit_app())

    def create_widgets(self):
        # Main paned window
        self.main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        self.main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left panel - File info and stats
        left_frame = ttk.Frame(self.main_paned)
        self.main_paned.add(left_frame, weight=1)

        # File info frame
        info_frame = ttk.LabelFrame(left_frame, text="File Information", padding=10)
        info_frame.pack(fill=tk.X, pady=5)

        self.file_label = ttk.Label(info_frame, text="No file open",
                                    font=('Arial', 10, 'bold'))
        self.file_label.pack(anchor=tk.W)

        self.file_type_label = ttk.Label(info_frame, text="", foreground='#00ff00')
        self.file_type_label.pack(anchor=tk.W, pady=5)

        self.modified_label = ttk.Label(info_frame, text="", foreground='#ffaa00')
        self.modified_label.pack(anchor=tk.W, pady=5)

        # Statistics frame
        stats_frame = ttk.LabelFrame(left_frame, text="Statistics", padding=10)
        stats_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.stats_text = tk.Text(stats_frame, height=10, width=30,
                                  bg='#2d2d2d', fg='#00ff00', font=('Courier', 10),
                                  relief=tk.FLAT, wrap=tk.WORD)
        self.stats_text.pack(fill=tk.BOTH, expand=True)

        # Backups frame
        backups_frame = ttk.LabelFrame(left_frame, text="Backups", padding=10)
        backups_frame.pack(fill=tk.X, pady=5)

        self.backup_listbox = tk.Listbox(backups_frame, height=5, bg='#2d2d2d', fg='#ffffff')
        self.backup_listbox.pack(fill=tk.BOTH, expand=True)

        restore_btn = ttk.Button(backups_frame, text="Restore Selected",
                                 command=self.restore_selected_backup)
        restore_btn.pack(pady=5)

        # Right panel - Editor
        right_frame = ttk.Frame(self.main_paned)
        self.main_paned.add(right_frame, weight=4)

        # Toolbar
        toolbar = ttk.Frame(right_frame)
        toolbar.pack(fill=tk.X, pady=5)

        ttk.Button(toolbar, text="[Open]", command=self.open_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[Save]", command=self.save_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[Find]", command=self.show_find_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[Replace]", command=self.show_replace_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[Stats]", command=self.show_stats).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[Undo]", command=self.undo_changes).pack(side=tk.LEFT, padx=2)

        # Editor frame with line numbers
        editor_frame = ttk.Frame(right_frame)
        editor_frame.pack(fill=tk.BOTH, expand=True)

        # Line numbers
        self.line_numbers = tk.Text(editor_frame, width=5, padx=3, takefocus=0,
                                    bg='#2d2d2d', fg='#888888', relief=tk.FLAT,
                                    wrap=tk.NONE, font=('Courier', 11))
        self.line_numbers.pack(side=tk.LEFT, fill=tk.Y)

        # Main text editor
        self.editor = ScrolledText(editor_frame, wrap=tk.WORD, undo=True,
                                   bg='#1e1e1e', fg='#d4d4d4',
                                   insertbackground='#ffffff',
                                   font=('Consolas', 11),
                                   selectbackground='#264f78')
        self.editor.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Bind events
        self.editor.bind('<KeyRelease>', self.on_text_change)
        self.editor.bind('<MouseWheel>', self.on_mousewheel)

        # Status bar
        self.status_bar = ttk.Label(self.root, text="Ready", relief=tk.SUNKEN,
                                    anchor=tk.W, style='Status.TLabel')
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def on_text_change(self, event=None):
        self.update_line_numbers()
        if self.content is not None:
            new_content = self.editor.get("1.0", tk.END).rstrip("\n")
            if new_content != self.content:
                self.unsaved_changes = True
                self.modified_label.config(text="[WARN] Modified - Unsaved changes")
                self.update_status("Unsaved changes")
            else:
                self.unsaved_changes = False
                self.modified_label.config(text="")
                self.update_status("All changes saved")

    def on_mousewheel(self, event):
        self.line_numbers.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def update_line_numbers(self):
        if hasattr(self, 'line_numbers'):
            lines = self.editor.get("1.0", tk.END).count('\n')
            line_numbers_text = '\n'.join(str(i) for i in range(1, lines + 1))
            self.line_numbers.delete("1.0", tk.END)
            self.line_numbers.insert("1.0", line_numbers_text)

    def toggle_line_numbers(self):
        if self.line_numbers.winfo_ismapped():
            self.line_numbers.pack_forget()
        else:
            self.line_numbers.pack(side=tk.LEFT, fill=tk.Y)

    def open_file(self):
        filetypes = [("All Supported Files", "*.txt *.pdf *.docx *.pptx"),
                     ("Text Files", "*.txt"),
                     ("PDF Files", "*.pdf"),
                     ("Word Documents", "*.docx"),
                     ("PowerPoint Files", "*.pptx"),
                     ("All Files", "*.*")]

        filepath = filedialog.askopenfilename(
            title="Open File",
            filetypes=filetypes
        )
        if not filepath:
            return

        try:
            result = read_file(filepath)
            if isinstance(result, tuple):
                self.content, warning = result
                if warning:
                    self.update_status(warning)
            else:
                self.content = result

            self.filepath = filepath
            self.original_content = self.content
            self.unsaved_changes = False
            self.original_file_type = os.path.splitext(filepath)[1].lower()

            self.editor.delete("1.0", tk.END)
            self.editor.insert("1.0", self.content)
            self.update_line_numbers()

            file_type = os.path.splitext(filepath)[1].upper()[1:]
            self.file_label.config(text=f"FILE: {os.path.basename(filepath)} - {filepath}")
            self.file_type_label.config(text=f"File Type: {file_type}")
            self.modified_label.config(text="")

            self.show_stats()
            self.update_backups_list()
            self.update_status(f"Opened: {os.path.basename(filepath)}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to open file: {str(e)}")

    def save_file(self):
        if not self.filepath:
            self.save_as_file()
            return

        try:
            self.content = self.editor.get("1.0", tk.END).rstrip("\n")
            saved_path = write_file(self.filepath, self.content)
            self.original_content = self.content
            self.unsaved_changes = False
            self.modified_label.config(text="")

            if saved_path != self.filepath:
                self.filepath = saved_path
                self.file_label.config(text=f"FILE: {os.path.basename(self.filepath)} - {self.filepath}")
                self.update_status(f"Saved as plain text: {os.path.basename(self.filepath)}")
            else:
                self.update_status(f"Saved: {os.path.basename(self.filepath)}")

            messagebox.showinfo("Success", "File saved successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save file: {str(e)}")

    def save_as_file(self):
        filetypes = [("Text Files", "*.txt"),
                     ("All Files", "*.*")]

        filepath = filedialog.asksaveasfilename(
            title="Save As",
            defaultextension=".txt",
            filetypes=filetypes
        )
        if filepath:
            self.filepath = filepath
            self.save_file()

    def convert_to_plain_text(self):
        """Convert current content to plain text (remove extra formatting)."""
        if not self.content:
            messagebox.showwarning("No Content", "No file is currently open.")
            return

        # Simple text cleaning
        lines = self.content.splitlines()
        cleaned_lines = [line.strip() for line in lines]
        cleaned_content = '\n'.join(cleaned_lines)

        self.content = cleaned_content
        self.editor.delete("1.0", tk.END)
        self.editor.insert("1.0", self.content)
        self.unsaved_changes = True
        self.modified_label.config(text="[WARN] Modified - Unsaved changes")
        self.update_status("Converted to plain text")
        messagebox.showinfo("Success", "Text has been cleaned to plain format!")

    def export_as_txt(self):
        """Export current content as a plain text file."""
        if not self.content:
            messagebox.showwarning("No Content", "No file is currently open.")
            return

        filepath = filedialog.asksaveasfilename(
            title="Export as TXT",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt")]
        )

        if filepath:
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(self.content)
                messagebox.showinfo("Success", f"Exported to: {filepath}")
                self.update_status(f"Exported to {os.path.basename(filepath)}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export: {str(e)}")

    def show_stats(self):
        if not self.content:
            messagebox.showwarning("No File", "Please open a file first.")
            return

        stats = file_stats(self.content, self.filepath)

        self.stats_text.delete("1.0", tk.END)
        stats_display = f"""
Filename: {stats['filename']}
━━━━━━━━━━━━━━━━━━━━━
Lines      : {stats['lines']:,}
Words      : {stats['words']:,}
Characters : {stats['characters']:,}
(no spaces): {stats['characters_no_spaces']:,}
Paragraphs : {stats['paragraphs']:,}
File size  : {stats['size_bytes']:,} bytes
        """
        self.stats_text.insert("1.0", stats_display)

        # Also show in dialog
        messagebox.showinfo("File Statistics", stats_display)

    def show_preview(self):
        if not self.content:
            messagebox.showwarning("No File", "Please open a file first.")
            return

        lines = self.content.splitlines()[:20]
        preview = f"First {len(lines)} lines of '{os.path.basename(self.filepath)}':\n\n"
        for i, line in enumerate(lines, 1):
            preview += f"{i:4}  {line}\n"

        preview_window = tk.Toplevel(self.root)
        preview_window.title("File Preview")
        preview_window.geometry("600x400")
        preview_window.configure(bg='#1e1e1e')

        text_widget = ScrolledText(preview_window, wrap=tk.WORD, font=('Consolas', 10),
                                   bg='#1e1e1e', fg='#d4d4d4')
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text_widget.insert("1.0", preview)
        text_widget.config(state=tk.DISABLED)

        ttk.Button(preview_window, text="Close",
                   command=preview_window.destroy).pack(pady=10)

    def show_find_dialog(self):
        if not self.content:
            messagebox.showwarning("No File", "Please open a file first.")
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Find")
        dialog.geometry("500x400")
        dialog.configure(bg='#2d2d2d')

        ttk.Label(dialog, text="Find:").pack(pady=5)
        find_entry = ttk.Entry(dialog, width=50)
        find_entry.pack(pady=5)

        case_sensitive = tk.BooleanVar()
        ttk.Checkbutton(dialog, text="Case Sensitive",
                        variable=case_sensitive).pack(pady=5)

        use_regex = tk.BooleanVar()
        ttk.Checkbutton(dialog, text="Use Regular Expression",
                        variable=use_regex).pack(pady=5)

        result_text = ScrolledText(dialog, height=15, width=60,
                                   bg='#1e1e1e', fg='#d4d4d4')
        result_text.pack(pady=10, fill=tk.BOTH, expand=True)

        def do_find():
            term = find_entry.get()
            if not term:
                return

            results = find_occurrences(self.content, term, use_regex.get(), case_sensitive.get())
            result_text.delete("1.0", tk.END)

            if results:
                result_text.insert("1.0", f"Found '{term}' on {len(results)} line(s):\n\n")
                for lineno, line in results:
                    # Truncate long lines
                    display_line = line[:150] + "..." if len(line) > 150 else line
                    result_text.insert(tk.END, f"Line {lineno:4}: {display_line}\n")
            else:
                result_text.insert("1.0", f"'{term}' not found.")

        ttk.Button(dialog, text="Find", command=do_find).pack(pady=5)

    def show_replace_dialog(self):
        if not self.content:
            messagebox.showwarning("No File", "Please open a file first.")
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Replace")
        dialog.geometry("500x250")
        dialog.configure(bg='#2d2d2d')

        ttk.Label(dialog, text="Find:").pack(pady=5)
        find_entry = ttk.Entry(dialog, width=50)
        find_entry.pack(pady=5)

        ttk.Label(dialog, text="Replace with:").pack(pady=5)
        replace_entry = ttk.Entry(dialog, width=50)
        replace_entry.pack(pady=5)

        case_sensitive = tk.BooleanVar(value=True)
        ttk.Checkbutton(dialog, text="Case Sensitive",
                        variable=case_sensitive).pack(pady=5)

        def do_replace():
            old = find_entry.get()
            new = replace_entry.get()
            if not old:
                return

            try:
                backup_file(self.filepath)
                new_content, count = find_replace(self.content, old, new, False, case_sensitive.get())

                if count > 0:
                    self.content = new_content
                    self.editor.delete("1.0", tk.END)
                    self.editor.insert("1.0", self.content)
                    self.update_line_numbers()
                    self.unsaved_changes = True
                    self.modified_label.config(text="[WARN] Modified - Unsaved changes")
                    messagebox.showinfo("Success", f"Replaced {count} occurrence(s)")
                    dialog.destroy()
                else:
                    messagebox.showinfo("Not Found", f"'{old}' not found.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

        ttk.Button(dialog, text="Replace All", command=do_replace).pack(pady=10)

    def show_regex_dialog(self):
        if not self.content:
            messagebox.showwarning("No File", "Please open a file first.")
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Replace with Regex")
        dialog.geometry("500x300")
        dialog.configure(bg='#2d2d2d')

        ttk.Label(dialog, text="Regex Pattern:").pack(pady=5)
        find_entry = ttk.Entry(dialog, width=50)
        find_entry.pack(pady=5)

        ttk.Label(dialog, text="Replacement:").pack(pady=5)
        replace_entry = ttk.Entry(dialog, width=50)
        replace_entry.pack(pady=5)

        case_sensitive = tk.BooleanVar(value=True)
        ttk.Checkbutton(dialog, text="Case Sensitive",
                        variable=case_sensitive).pack(pady=5)

        # Add regex examples
        examples_frame = ttk.LabelFrame(dialog, text="Regex Examples")
        examples_frame.pack(pady=10, fill=tk.X)
        examples_text = (
            "- \\d+ : Find numbers\n"
            "- \\w+ : Find words\n"
            "- ^\\s* : Find leading spaces\n"
            "- \\b\\w{5}\\b : Find 5-letter words"
        )
        ttk.Label(examples_frame, text=examples_text, justify=tk.LEFT).pack(pady=5)

        def do_replace():
            pattern = find_entry.get()
            replacement = replace_entry.get()
            if not pattern:
                return

            try:
                backup_file(self.filepath)
                new_content, count = find_replace(self.content, pattern, replacement,
                                                  True, case_sensitive.get())

                if count > 0:
                    self.content = new_content
                    self.editor.delete("1.0", tk.END)
                    self.editor.insert("1.0", self.content)
                    self.update_line_numbers()
                    self.unsaved_changes = True
                    self.modified_label.config(text="[WARN] Modified - Unsaved changes")
                    messagebox.showinfo("Success", f"Replaced {count} occurrence(s)")
                    dialog.destroy()
                else:
                    messagebox.showinfo("Not Found", "Pattern not found.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

        ttk.Button(dialog, text="Replace All", command=do_replace).pack(pady=10)

    def undo_changes(self):
        if self.original_content is not None:
            self.content = self.original_content
            self.editor.delete("1.0", tk.END)
            self.editor.insert("1.0", self.content)
            self.update_line_numbers()
            self.unsaved_changes = False
            self.modified_label.config(text="")
            self.update_status("Undo successful")
            messagebox.showinfo("Undo", "Changes undone successfully!")
        else:
            messagebox.showwarning("Undo", "Nothing to undo!")

    def update_backups_list(self):
        if self.filepath:
            backups = list_backups(self.filepath)
            self.backup_listbox.delete(0, tk.END)
            for backup in backups:
                self.backup_listbox.insert(tk.END, os.path.basename(backup))

    def restore_selected_backup(self):
        selection = self.backup_listbox.curselection()
        if not selection:
            messagebox.showwarning("Restore", "Please select a backup to restore.")
            return

        backup_name = self.backup_listbox.get(selection[0])
        backup_path = os.path.join(BACKUP_DIR, backup_name)

        if messagebox.askyesno("Restore", f"Restore from {backup_name}?"):
            try:
                shutil.copy2(backup_path, self.filepath)
                self.content = read_file(self.filepath)
                if isinstance(self.content, tuple):
                    self.content = self.content[0]
                self.editor.delete("1.0", tk.END)
                self.editor.insert("1.0", self.content)
                self.update_line_numbers()
                self.original_content = self.content
                self.unsaved_changes = False
                self.modified_label.config(text="")
                self.update_status(f"Restored from {backup_name}")
                messagebox.showinfo("Success", "File restored successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to restore: {str(e)}")

    def restore_backup(self):
        if not self.filepath:
            messagebox.showwarning("No File", "Please open a file first.")
            return

        result, message = restore_backup(self.filepath)
        if result:
            self.content = read_file(self.filepath)
            if isinstance(self.content, tuple):
                self.content = self.content[0]
            self.editor.delete("1.0", tk.END)
            self.editor.insert("1.0", self.content)
            self.update_line_numbers()
            self.original_content = self.content
            self.unsaved_changes = False
            self.modified_label.config(text="")
            self.update_backups_list()
            self.update_status(message)
            messagebox.showinfo("Restore", "File restored from latest backup!")
        else:
            messagebox.showwarning("Restore", message)

    def list_backups(self):
        if not self.filepath:
            messagebox.showwarning("No File", "Please open a file first.")
            return

        backups = list_backups(self.filepath)
        if backups:
            backup_list = "\n".join([f"- {os.path.basename(b)}" for b in backups])
            messagebox.showinfo("Backups", f"Backups for {os.path.basename(self.filepath)}:\n\n{backup_list}")
        else:
            messagebox.showinfo("Backups", "No backups found.")

    def show_help(self):
        help_text = """
ADVANCED FILE HANDLER PRO - HELP

SUPPORTED FILE FORMATS:
- TXT - Plain text files (read/write)
- PDF - Portable Document Format (read only, extract text)
- DOCX - Microsoft Word documents (read only, extract text)
- PPTX - PowerPoint presentations (read only, extract text)

INSTALLATION FOR OFFICE SUPPORT:
To enable PDF/DOCX/PPTX support, install:
  pip install PyPDF2 python-docx python-pptx

FILE MENU:
- Open File (Ctrl+O) - Open TXT, PDF, DOCX, or PPTX files
- Save (Ctrl+S) - Save as TXT (office files saved as TXT)
- Save As (Ctrl+Shift+S) - Save with new name
- Restore from Backup - Restore latest backup
- List Backups - Show all backups

EDIT MENU:
- Find (Ctrl+F) - Search for text
- Replace (Ctrl+H) - Find and replace text
- Replace with Regex - Advanced pattern matching
- Undo (Ctrl+Z) - Undo all changes since last save

VIEW MENU:
- Statistics - Show detailed file stats
- Preview - Show first 20 lines
- Toggle Line Numbers - Show/hide line numbers

TOOLS MENU:
- Convert to Plain Text - Clean up text formatting
- Export as TXT - Export content to TXT file

FEATURES:
- Extract text from PDF, DOCX, PPTX files
- Edit extracted text
- Save as plain text
- Automatic backups before modifications
- Line numbers
- Word wrap
- UTF-8 encoding support
        """
        messagebox.showinfo("Help", help_text)

    def show_about(self):
        about_text = """
ADVANCED FILE HANDLER PRO
Version 2.0

A professional file handling tool with office document support:
- Extract and edit text from PDF files
- Extract and edit text from Word documents
- Extract and edit text from PowerPoint presentations
- Advanced text editing capabilities
- Regular expression support
- Automatic backup system
- File statistics

Supported Formats: TXT, PDF (read), DOCX (read), PPTX (read)

Created with Python, Tkinter, PyPDF2, python-docx, and python-pptx
        """
        messagebox.showinfo("About", about_text)

    def update_status(self, message):
        self.status_bar.config(text=f"INFO: {message}")

    def quit_app(self):
        if self.unsaved_changes:
            response = messagebox.askyesnocancel("Unsaved Changes",
                                                 "You have unsaved changes. Save before quitting?")
            if response is None:  # Cancel
                return
            elif response:  # Yes
                self.save_file()
        self.root.quit()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = FileHandlerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()