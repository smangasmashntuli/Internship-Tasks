"""
Task 4: Basic Web Scraper - GUI Version
Features: Scrape news from multiple sources (BBC, Hacker News, Reuters),
          filter by keyword, save results to JSON/CSV, display with formatting.
"""

import requests
from bs4 import BeautifulSoup
import json
import csv
import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading

SOURCES = {
    "hackernews": {
        "url": "https://news.ycombinator.com/",
        "name": "Hacker News",
    },
    "bbc": {
        "url": "https://www.bbc.com/news",
        "name": "BBC News",
    },
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}


def fetch_html(url, timeout=10):
    """Fetch HTML content from a URL with error handling."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout)
        response.raise_for_status()
        return response.text
    except requests.exceptions.ConnectionError:
        raise ConnectionError(f"Cannot connect to {url}. Check your internet connection.")
    except requests.exceptions.Timeout:
        raise TimeoutError(f"Request to {url} timed out after {timeout}s.")
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"HTTP Error {e.response.status_code} from {url}")


def scrape_hackernews(html):
    """Scrape headlines from Hacker News."""
    soup = BeautifulSoup(html, "html.parser")
    articles = []

    for row in soup.select("tr.athing"):
        title_tag = row.select_one("span.titleline a")
        if not title_tag:
            continue
        title = title_tag.get_text(strip=True)
        link = title_tag.get("href", "")
        if link.startswith("item?"):
            link = "https://news.ycombinator.com/" + link

        score_row = row.find_next_sibling("tr")
        score_tag = score_row.select_one("span.score") if score_row else None
        score = score_tag.get_text(strip=True) if score_tag else "N/A"

        articles.append({
            "title": title,
            "url": link,
            "score": score,
            "source": "Hacker News",
            "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })

    return articles


def scrape_bbc(html):
    """Scrape headlines from BBC News."""
    soup = BeautifulSoup(html, "html.parser")
    articles = []
    seen = set()

    selectors = [
        "h3[data-testid] a",
        "a[data-testid='internal-link'] h3",
        ".gs-c-promo-heading a",
        "h3 a",
    ]

    for selector in selectors:
        for tag in soup.select(selector):
            title = tag.get_text(strip=True)
            href = tag.get("href", "")
            if not title or len(title) < 10 or title in seen:
                continue
            if not href.startswith("http"):
                href = "https://www.bbc.com" + href
            seen.add(title)
            articles.append({
                "title": title,
                "url": href,
                "score": "N/A",
                "source": "BBC News",
                "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            })
        if articles:
            break

    return articles[:25]


def filter_articles(articles, keyword):
    """Filter articles by keyword in title (case-insensitive)."""
    if not keyword:
        return articles
    kw = keyword.lower()
    return [a for a in articles if kw in a["title"].lower()]


def save_to_json(articles, filename):
    """Save articles to JSON file."""
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)
    return filename


def save_to_csv(articles, filename):
    """Save articles to CSV file."""
    if not articles:
        return None
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=articles[0].keys())
        writer.writeheader()
        writer.writerows(articles)
    return filename


class WebScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Web News Scraper")
        self.root.geometry("1000x700")
        self.root.configure(bg='#f0f0f0')

        self.current_articles = []

        # Setup styles
        self.setup_styles()

        # Create GUI elements
        self.create_widgets()

        # Set icon (optional - if you have an icon file)
        try:
            self.root.iconbitmap('icon.ico')
        except:
            pass

    def setup_styles(self):
        """Configure custom styles for the GUI."""
        style = ttk.Style()
        style.theme_use('clam')

        # Configure colors
        self.bg_color = '#f0f0f0'
        self.header_bg = '#2c3e50'
        self.accent_color = '#3498db'
        self.success_color = '#27ae60'
        self.error_color = '#e74c3c'

    def create_widgets(self):
        """Create all GUI widgets."""
        # Header Frame
        header_frame = tk.Frame(self.root, bg=self.header_bg, height=80)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)

        # Title
        title_label = tk.Label(header_frame, text="Web News Scraper",
                               font=('Arial', 24, 'bold'),
                               bg=self.header_bg, fg='white')
        title_label.pack(pady=20)

        # Main Content Frame
        main_frame = tk.Frame(self.root, bg=self.bg_color)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Control Panel
        control_frame = tk.LabelFrame(main_frame, text="Control Panel",
                                      font=('Arial', 12, 'bold'),
                                      bg=self.bg_color, fg=self.header_bg)
        control_frame.pack(fill=tk.X, pady=10)

        # Source Selection
        source_frame = tk.Frame(control_frame, bg=self.bg_color)
        source_frame.pack(pady=10, padx=10)

        tk.Label(source_frame, text="Select News Source:",
                 font=('Arial', 11), bg=self.bg_color).pack(side=tk.LEFT, padx=5)

        self.source_var = tk.StringVar(value="hackernews")
        source_combo = ttk.Combobox(source_frame, textvariable=self.source_var,
                                    values=["hackernews", "bbc"],
                                    width=15, state="readonly")
        source_combo.pack(side=tk.LEFT, padx=5)

        # Scrape Button
        self.scrape_btn = tk.Button(source_frame, text="[Scrape] News",
                                    command=self.scrape_news,
                                    bg=self.accent_color, fg='white',
                                    font=('Arial', 10, 'bold'),
                                    padx=20, pady=5, cursor='hand2')
        self.scrape_btn.pack(side=tk.LEFT, padx=20)

        # Filter Frame
        filter_frame = tk.Frame(control_frame, bg=self.bg_color)
        filter_frame.pack(pady=10, padx=10)

        tk.Label(filter_frame, text="Filter by Keyword:",
                 font=('Arial', 11), bg=self.bg_color).pack(side=tk.LEFT, padx=5)

        self.filter_entry = tk.Entry(filter_frame, width=30, font=('Arial', 10))
        self.filter_entry.pack(side=tk.LEFT, padx=5)
        self.filter_entry.bind('<KeyRelease>', self.filter_articles)

        self.filter_btn = tk.Button(filter_frame, text="[Filter]",
                                    command=self.filter_articles,
                                    bg=self.success_color, fg='white',
                                    font=('Arial', 10, 'bold'),
                                    padx=15, pady=3, cursor='hand2')
        self.filter_btn.pack(side=tk.LEFT, padx=5)

        self.clear_filter_btn = tk.Button(filter_frame, text="Clear Filter",
                                          command=self.clear_filter,
                                          bg='#95a5a6', fg='white',
                                          font=('Arial', 10, 'bold'),
                                          padx=15, pady=3, cursor='hand2')
        self.clear_filter_btn.pack(side=tk.LEFT, padx=5)

        # Progress Bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(control_frame, variable=self.progress_var,
                                            maximum=100, length=400)
        self.progress_bar.pack(pady=5)

        self.status_label = tk.Label(control_frame, text="Ready",
                                     font=('Arial', 9), bg=self.bg_color, fg='#7f8c8d')
        self.status_label.pack(pady=5)

        # Results Display
        results_frame = tk.LabelFrame(main_frame, text="Results",
                                      font=('Arial', 12, 'bold'),
                                      bg=self.bg_color, fg=self.header_bg)
        results_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Create Treeview for displaying articles
        tree_frame = tk.Frame(results_frame, bg=self.bg_color)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Scrollbars
        tree_scroll_y = tk.Scrollbar(tree_frame)
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        tree_scroll_x = tk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

        # Treeview
        self.tree = ttk.Treeview(tree_frame,
                                 columns=("#", "Title", "Score", "Source", "Date", "URL"),
                                 show="headings",
                                 yscrollcommand=tree_scroll_y.set,
                                 xscrollcommand=tree_scroll_x.set)

        # Define headings
        self.tree.heading("#", text="#")
        self.tree.heading("Title", text="Title")
        self.tree.heading("Score", text="Score")
        self.tree.heading("Source", text="Source")
        self.tree.heading("Date", text="Date")
        self.tree.heading("URL", text="URL")

        # Define column widths
        self.tree.column("#", width=40, anchor="center")
        self.tree.column("Title", width=400)
        self.tree.column("Score", width=80, anchor="center")
        self.tree.column("Source", width=100, anchor="center")
        self.tree.column("Date", width=120, anchor="center")
        self.tree.column("URL", width=250)

        self.tree.pack(fill=tk.BOTH, expand=True)

        # Configure scrollbars
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)

        # Double-click to open URL
        self.tree.bind('<Double-Button-1>', self.open_url)

        # Export Frame
        export_frame = tk.Frame(main_frame, bg=self.bg_color)
        export_frame.pack(fill=tk.X, pady=10)

        self.save_json_btn = tk.Button(export_frame, text="[Save] JSON",
                                       command=lambda: self.save_articles('json'),
                                       bg='#9b59b6', fg='white',
                                       font=('Arial', 10, 'bold'),
                                       padx=15, pady=5, cursor='hand2',
                                       state='disabled')
        self.save_json_btn.pack(side=tk.LEFT, padx=5)

        self.save_csv_btn = tk.Button(export_frame, text="[Save] CSV",
                                      command=lambda: self.save_articles('csv'),
                                      bg='#e67e22', fg='white',
                                      font=('Arial', 10, 'bold'),
                                      padx=15, pady=5, cursor='hand2',
                                      state='disabled')
        self.save_csv_btn.pack(side=tk.LEFT, padx=5)

        self.clear_btn = tk.Button(export_frame, text="[Clear] Results",
                                   command=self.clear_results,
                                   bg='#e74c3c', fg='white',
                                   font=('Arial', 10, 'bold'),
                                   padx=15, pady=5, cursor='hand2')
        self.clear_btn.pack(side=tk.RIGHT, padx=5)

        # Status bar
        self.status_bar = tk.Label(self.root, text="Ready",
                                   bd=1, relief=tk.SUNKEN, anchor=tk.W,
                                   bg='#ecf0f1', fg='#2c3e50')
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def scrape_news(self):
        """Scrape news in a separate thread to prevent GUI freezing."""
        source = self.source_var.get()

        # Disable buttons during scraping
        self.scrape_btn.config(state='disabled')
        self.save_json_btn.config(state='disabled')
        self.save_csv_btn.config(state='disabled')

        # Clear previous results
        self.clear_tree()

        # Update status
        self.status_label.config(text=f"Scraping {SOURCES[source]['name']}...")
        self.status_bar.config(text=f"Scraping {SOURCES[source]['name']}...")
        self.progress_var.set(50)

        # Run scraping in thread
        thread = threading.Thread(target=self._scrape_thread, args=(source,))
        thread.daemon = True
        thread.start()

    def _scrape_thread(self, source):
        """Thread function for scraping."""
        try:
            src = SOURCES[source]
            html = fetch_html(src["url"])

            if source == "hackernews":
                articles = scrape_hackernews(html)
            elif source == "bbc":
                articles = scrape_bbc(html)
            else:
                articles = []

            self.current_articles = articles

            # Update GUI in main thread
            self.root.after(0, self._update_results, articles, source)

        except Exception as e:
            self.root.after(0, self._show_error, str(e))

    def _update_results(self, articles, source):
        """Update GUI with scraped results."""
        self._render_articles(articles)

        if articles:
            self.status_label.config(text=f"Found {len(articles)} articles from {SOURCES[source]['name']}")
            self.status_bar.config(text=f"Scraped {len(articles)} articles successfully")
            self.progress_var.set(100)

            # Enable save buttons
            self.save_json_btn.config(state='normal')
            self.save_csv_btn.config(state='normal')

            # Show success message
            messagebox.showinfo("Success", f"Successfully scraped {len(articles)} articles!")
        else:
            self.status_label.config(text="No articles found")
            self.status_bar.config(text="No articles found")
            messagebox.showwarning("No Results", "No articles were found. Try another source.")

        # Re-enable scrape button
        self.scrape_btn.config(state='normal')

        # Reset progress after 2 seconds
        self.root.after(2000, lambda: self.progress_var.set(0))

    def _show_error(self, error_message):
        """Show error message."""
        self.status_label.config(text=f"Error: {error_message}")
        self.status_bar.config(text=f"Error: {error_message}")
        self.progress_var.set(0)
        self.scrape_btn.config(state='normal')
        messagebox.showerror("Error", error_message)

    def _render_articles(self, articles):
        """Render article rows without side effects like popups."""
        self.clear_tree()
        for i, article in enumerate(articles, 1):
            self.tree.insert("", tk.END, values=(
                i,
                article['title'],
                article['score'],
                article['source'],
                article['scraped_at'],
                article['url']
            ))

    def filter_articles(self, event=None):
        """Filter articles based on keyword."""
        keyword = self.filter_entry.get().strip()

        if not keyword:
            self._render_articles(self.current_articles)
            self.status_label.config(text=f"Showing all {len(self.current_articles)} articles")
            self.status_bar.config(text="Filter cleared")
            return

        filtered = filter_articles(self.current_articles, keyword)

        # Clear and display filtered results
        self._render_articles(filtered)

        if filtered:
            self.status_label.config(
                text=f"Filtered: {len(filtered)} of {len(self.current_articles)} articles matching '{keyword}'")
            self.status_bar.config(text=f"Showing {len(filtered)} filtered results")
        else:
            self.status_label.config(text=f"No articles found matching '{keyword}'")
            self.status_bar.config(text="No matching articles")

    def clear_filter(self):
        """Clear the filter and show all articles."""
        self.filter_entry.delete(0, tk.END)
        self._render_articles(self.current_articles)
        self.status_label.config(text=f"Showing all {len(self.current_articles)} articles")
        self.status_bar.config(text="Filter cleared")

    def save_articles(self, format_type):
        """Save articles to file."""
        if not self.current_articles:
            messagebox.showwarning("No Data", "No articles to save. Please scrape some news first.")
            return

        # Ask for file location
        if format_type == 'json':
            filetypes = [("JSON files", "*.json"), ("All files", "*.*")]
            default_ext = ".json"
        else:
            filetypes = [("CSV files", "*.csv"), ("All files", "*.*")]
            default_ext = ".csv"

        filename = filedialog.asksaveasfilename(
            defaultextension=default_ext,
            filetypes=filetypes,
            initialfile=f"news_{datetime.now().strftime('%Y%m%d_%H%M%S')}{default_ext}"
        )

        if filename:
            try:
                if format_type == 'json':
                    save_to_json(self.current_articles, filename)
                else:
                    save_to_csv(self.current_articles, filename)

                self.status_bar.config(text=f"Saved to {os.path.basename(filename)}")
                messagebox.showinfo("Success", f"Articles saved to {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {str(e)}")

    def open_url(self, event):
        """Open the selected article URL in default browser."""
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            url = item['values'][5]  # URL is the 6th column (index 5)
            if url and url != "N/A":
                import webbrowser
                webbrowser.open(url)

    def clear_results(self):
        """Clear all results from the display."""
        self.current_articles = []
        self.clear_tree()
        self.filter_entry.delete(0, tk.END)
        self.status_label.config(text="Ready")
        self.status_bar.config(text="Results cleared")
        self.save_json_btn.config(state='disabled')
        self.save_csv_btn.config(state='disabled')
        self.progress_var.set(0)

    def clear_tree(self):
        """Clear all items from the treeview."""
        for item in self.tree.get_children():
            self.tree.delete(item)


def main():
    root = tk.Tk()
    app = WebScraperGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()