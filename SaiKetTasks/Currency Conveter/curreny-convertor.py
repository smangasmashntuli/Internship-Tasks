import requests
import json
import os
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
import threading

# File paths
CACHE_FILE = "currency_cache.json"
HISTORY_FILE = "conversion_history.json"
FAVORITES_FILE = "favorites.json"
CACHE_TTL_HOURS = 6

# Expanded currencies with 25+ options including ZAR
CURRENCIES = {
    "USD": {"name": "US Dollar", "symbol": "$", "country": "United States"},
    "EUR": {"name": "Euro", "symbol": "€", "country": "Eurozone"},
    "GBP": {"name": "British Pound", "symbol": "£", "country": "United Kingdom"},
    "JPY": {"name": "Japanese Yen", "symbol": "¥", "country": "Japan"},
    "ZAR": {"name": "South African Rand", "symbol": "R", "country": "South Africa"},
    "AUD": {"name": "Australian Dollar", "symbol": "A$", "country": "Australia"},
    "CAD": {"name": "Canadian Dollar", "symbol": "C$", "country": "Canada"},
    "CHF": {"name": "Swiss Franc", "symbol": "Fr", "country": "Switzerland"},
    "CNY": {"name": "Chinese Yuan", "symbol": "¥", "country": "China"},
    "INR": {"name": "Indian Rupee", "symbol": "₹", "country": "India"},
    "BRL": {"name": "Brazilian Real", "symbol": "R$", "country": "Brazil"},
    "MXN": {"name": "Mexican Peso", "symbol": "$", "country": "Mexico"},
    "NGN": {"name": "Nigerian Naira", "symbol": "₦", "country": "Nigeria"},
    "KES": {"name": "Kenyan Shilling", "symbol": "KSh", "country": "Kenya"},
    "EGP": {"name": "Egyptian Pound", "symbol": "E£", "country": "Egypt"},
    "GHS": {"name": "Ghanaian Cedi", "symbol": "₵", "country": "Ghana"},
    "SAR": {"name": "Saudi Riyal", "symbol": "﷼", "country": "Saudi Arabia"},
    "AED": {"name": "UAE Dirham", "symbol": "د.إ", "country": "UAE"},
    "SGD": {"name": "Singapore Dollar", "symbol": "S$", "country": "Singapore"},
    "NZD": {"name": "New Zealand Dollar", "symbol": "NZ$", "country": "New Zealand"},
    "KRW": {"name": "South Korean Won", "symbol": "₩", "country": "South Korea"},
    "RUB": {"name": "Russian Ruble", "symbol": "₽", "country": "Russia"},
    "TRY": {"name": "Turkish Lira", "symbol": "₺", "country": "Turkey"},
    "SEK": {"name": "Swedish Krona", "symbol": "kr", "country": "Sweden"},
    "NOK": {"name": "Norwegian Krone", "symbol": "kr", "country": "Norway"},
    "DKK": {"name": "Danish Krone", "symbol": "kr", "country": "Denmark"},
    "PLN": {"name": "Polish Złoty", "symbol": "zł", "country": "Poland"},
    "THB": {"name": "Thai Baht", "symbol": "฿", "country": "Thailand"},
    "VND": {"name": "Vietnamese Dong", "symbol": "₫", "country": "Vietnam"},
    "MYR": {"name": "Malaysian Ringgit", "symbol": "RM", "country": "Malaysia"},
}

# Fallback rates (USD base) for offline use
FALLBACK_RATES = {
    "USD": 1.0, "EUR": 0.92, "GBP": 0.79, "JPY": 149.5, "ZAR": 18.6,
    "AUD": 1.53, "CAD": 1.36, "CHF": 0.89, "CNY": 7.24, "INR": 83.1,
    "BRL": 4.97, "MXN": 17.2, "NGN": 1550.0, "KES": 131.0, "EGP": 30.9,
    "GHS": 12.4, "SAR": 3.75, "AED": 3.67, "SGD": 1.35, "NZD": 1.64,
    "KRW": 1335.0, "RUB": 91.5, "TRY": 32.4, "SEK": 10.7, "NOK": 10.9,
    "DKK": 6.89, "PLN": 4.02, "THB": 36.5, "VND": 25450, "MYR": 4.73,
}


def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r') as f:
            return json.load(f)
    return {}


def save_cache(data):
    with open(CACHE_FILE, 'w') as f:
        json.dump(data, f, indent=2)


def load_favorites():
    if os.path.exists(FAVORITES_FILE):
        with open(FAVORITES_FILE, 'r') as f:
            return json.load(f)
    return {"pairs": [], "amounts": []}


def save_favorites(favorites):
    with open(FAVORITES_FILE, 'w') as f:
        json.dump(favorites, f, indent=2)


def get_rates(base="USD"):
    """Fetch live rates, using cache if fresh enough."""
    cache = load_cache()
    key = f"rates_{base}"
    now = datetime.now()

    if key in cache:
        cached_time = datetime.fromisoformat(cache[key]["fetched_at"])
        if now - cached_time < timedelta(hours=CACHE_TTL_HOURS):
            return cache[key]["rates"]

    try:
        url = f"https://open.er-api.com/v6/latest/{base}"
        resp = requests.get(url, timeout=8)
        resp.raise_for_status()
        data = resp.json()
        if data.get("result") == "success":
            rates = data["rates"]
            cache[key] = {"rates": rates, "fetched_at": now.isoformat()}
            save_cache(cache)
            return rates
        else:
            return FALLBACK_RATES
    except Exception:
        return FALLBACK_RATES


def convert(amount, from_cur, to_cur, rates):
    """Convert between any two currencies."""
    from_cur = from_cur.upper()
    to_cur = to_cur.upper()

    if from_cur not in rates or to_cur not in rates:
        raise ValueError("Currency not supported")

    usd_amount = amount / rates[from_cur]
    result = usd_amount * rates[to_cur]
    return result


def log_conversion(from_cur, to_cur, amount, result):
    history = []
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r') as f:
            history = json.load(f)

    history.append({
        "from": from_cur, "to": to_cur,
        "amount": amount, "result": round(result, 4),
        "rate": round(result / amount, 6) if amount else None,
        "timestamp": datetime.now().isoformat(),
    })

    # Keep last 100 records
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history[-100:], f, indent=2)


class CurrencyConverterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Professional Currency Converter")
        self.root.geometry("1200x800")
        self.root.configure(bg='#f0f0f0')

        self.rates = get_rates("USD")
        self.favorites = load_favorites()
        self.conversion_history = []

        self.setup_styles()
        self.create_widgets()
        self.load_history()
        self.update_favorites_display()

    def setup_styles(self):
        self.colors = {
            'bg': '#f0f0f0',
            'header': '#2c3e50',
            'accent': '#3498db',
            'success': '#27ae60',
            'danger': '#e74c3c',
            'warning': '#f39c12',
            'info': '#1abc9c',
            'dark': '#2c3e50',
            'light': '#ecf0f1'
        }

    def create_widgets(self):
        # Header
        header_frame = tk.Frame(self.root, bg=self.colors['header'], height=100)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)

        title = tk.Label(header_frame, text="Currency Converter Pro",
                         font=('Arial', 28, 'bold'), bg=self.colors['header'], fg='white')
        title.pack(pady=20)

        subtitle = tk.Label(header_frame, text="Real-time exchange rates | 25+ Currencies | South African Rand Support",
                            font=('Arial', 10), bg=self.colors['header'], fg=self.colors['light'])
        subtitle.pack()

        # Main content
        main_container = tk.Frame(self.root, bg=self.colors['bg'])
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Left Panel - Converter
        left_panel = tk.Frame(main_container, bg=self.colors['bg'])
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        # Converter Frame
        converter_frame = tk.LabelFrame(left_panel, text="Currency Converter",
                                        font=('Arial', 14, 'bold'), bg=self.colors['bg'],
                                        fg=self.colors['dark'], padx=10, pady=10)
        converter_frame.pack(fill=tk.BOTH, expand=True)

        # Amount input
        tk.Label(converter_frame, text="Amount:", font=('Arial', 11),
                 bg=self.colors['bg']).grid(row=0, column=0, sticky=tk.W, pady=10)
        self.amount_entry = tk.Entry(converter_frame, font=('Arial', 14), width=20)
        self.amount_entry.grid(row=0, column=1, pady=10, padx=10)
        self.amount_entry.insert(0, "1")

        # From Currency
        tk.Label(converter_frame, text="From:", font=('Arial', 11),
                 bg=self.colors['bg']).grid(row=1, column=0, sticky=tk.W, pady=10)
        self.from_currency = ttk.Combobox(converter_frame, values=list(CURRENCIES.keys()),
                                          font=('Arial', 11), width=17, state='readonly')
        self.from_currency.grid(row=1, column=1, pady=10, padx=10)
        self.from_currency.set("USD")

        # To Currency
        tk.Label(converter_frame, text="To:", font=('Arial', 11),
                 bg=self.colors['bg']).grid(row=2, column=0, sticky=tk.W, pady=10)
        self.to_currency = ttk.Combobox(converter_frame, values=list(CURRENCIES.keys()),
                                        font=('Arial', 11), width=17, state='readonly')
        self.to_currency.grid(row=2, column=1, pady=10, padx=10)
        self.to_currency.set("ZAR")

        # Convert Button
        self.convert_btn = tk.Button(converter_frame, text="Convert",
                                     command=self.convert_currency,
                                     bg=self.colors['accent'], fg='white',
                                     font=('Arial', 12, 'bold'), padx=30, pady=10,
                                     cursor='hand2')
        self.convert_btn.grid(row=3, column=0, columnspan=2, pady=20)

        # Result Display
        self.result_label = tk.Label(converter_frame, text="",
                                     font=('Arial', 16, 'bold'), bg=self.colors['bg'],
                                     fg=self.colors['success'])
        self.result_label.grid(row=4, column=0, columnspan=2, pady=10)

        self.rate_label = tk.Label(converter_frame, text="",
                                   font=('Arial', 10), bg=self.colors['bg'],
                                   fg=self.colors['dark'])
        self.rate_label.grid(row=5, column=0, columnspan=2, pady=5)

        # Swap Button
        swap_btn = tk.Button(converter_frame, text="[Swap] Currencies",
                             command=self.swap_currencies,
                             bg=self.colors['info'], fg='white',
                             font=('Arial', 10), cursor='hand2')
        swap_btn.grid(row=6, column=0, columnspan=2, pady=10)

        # Multi-Convert Frame
        multi_frame = tk.LabelFrame(left_panel, text="Multi-Currency Converter",
                                    font=('Arial', 12, 'bold'), bg=self.colors['bg'],
                                    fg=self.colors['dark'], padx=10, pady=10)
        multi_frame.pack(fill=tk.X, pady=10)

        tk.Label(multi_frame, text="Convert to multiple currencies:",
                 font=('Arial', 10), bg=self.colors['bg']).pack(anchor=tk.W)

        self.multi_currencies = tk.Listbox(multi_frame, height=6,
                                           selectmode=tk.MULTIPLE,
                                           font=('Arial', 10))
        self.multi_currencies.pack(fill=tk.X, pady=5)

        # Add currency buttons for multi-select
        currency_list_frame = tk.Frame(multi_frame, bg=self.colors['bg'])
        currency_list_frame.pack(fill=tk.X)

        # Populate listbox with currencies
        for code in sorted(CURRENCIES.keys()):
            self.multi_currencies.insert(tk.END, f"{code} - {CURRENCIES[code]['name']}")

        # Select some defaults
        for i in [0, 4, 1, 2]:  # USD, ZAR, EUR, GBP
            self.multi_currencies.selection_set(i)

        self.multi_convert_btn = tk.Button(multi_frame, text="Convert to Selected",
                                           command=self.multi_convert,
                                           bg=self.colors['warning'], fg='white',
                                           font=('Arial', 10, 'bold'), cursor='hand2')
        self.multi_convert_btn.pack(pady=5)

        self.multi_result_text = ScrolledText(multi_frame, height=8, width=40,
                                              font=('Arial', 10))
        self.multi_result_text.pack(fill=tk.BOTH, expand=True, pady=5)

        # Right Panel - History & Favorites
        right_panel = tk.Frame(main_container, bg=self.colors['bg'])
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))

        # Favorites Frame
        fav_frame = tk.LabelFrame(right_panel, text="Favorites",
                                  font=('Arial', 12, 'bold'), bg=self.colors['bg'],
                                  fg=self.colors['dark'], padx=10, pady=10)
        fav_frame.pack(fill=tk.BOTH, expand=True)

        self.favorites_listbox = tk.Listbox(fav_frame, height=8,
                                            font=('Arial', 10))
        self.favorites_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        self.favorites_listbox.bind('<Double-Button-1>', self.load_favorite)

        fav_buttons_frame = tk.Frame(fav_frame, bg=self.colors['bg'])
        fav_buttons_frame.pack(fill=tk.X)

        add_fav_btn = tk.Button(fav_buttons_frame, text="Add Current to Favorites",
                                command=self.add_to_favorites,
                                bg=self.colors['success'], fg='white',
                                font=('Arial', 9), cursor='hand2')
        add_fav_btn.pack(side=tk.LEFT, padx=2)

        remove_fav_btn = tk.Button(fav_buttons_frame, text="Remove Selected",
                                   command=self.remove_from_favorites,
                                   bg=self.colors['danger'], fg='white',
                                   font=('Arial', 9), cursor='hand2')
        remove_fav_btn.pack(side=tk.LEFT, padx=2)

        # History Frame
        history_frame = tk.LabelFrame(right_panel, text="Conversion History",
                                      font=('Arial', 12, 'bold'), bg=self.colors['bg'],
                                      fg=self.colors['dark'], padx=10, pady=10)
        history_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        self.history_text = ScrolledText(history_frame, height=12, width=45,
                                         font=('Arial', 9))
        self.history_text.pack(fill=tk.BOTH, expand=True)

        # Refresh Button
        refresh_btn = tk.Button(history_frame, text="[Refresh] Rates",
                                command=self.refresh_rates,
                                bg=self.colors['info'], fg='white',
                                font=('Arial', 10, 'bold'), cursor='hand2')
        refresh_btn.pack(pady=5)

        # Status Bar
        self.status_bar = tk.Label(self.root, text="Ready", bd=1, relief=tk.SUNKEN,
                                   anchor=tk.W, bg=self.colors['light'],
                                   fg=self.colors['dark'])
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # Bind enter key to convert
        self.amount_entry.bind('<Return>', lambda e: self.convert_currency())

    def convert_currency(self):
        """Perform currency conversion."""
        try:
            amount = float(self.amount_entry.get().replace(',', ''))
            if amount <= 0:
                raise ValueError("Amount must be greater than zero")
            from_cur = self.from_currency.get()
            to_cur = self.to_currency.get()

            result = convert(amount, from_cur, to_cur, self.rates)
            rate = result / amount

            # Display result with currency symbol
            from_symbol = CURRENCIES[from_cur]['symbol']
            to_symbol = CURRENCIES[to_cur]['symbol']

            self.result_label.config(text=f"{to_symbol} {result:,.4f}")
            inverse_rate = (1 / rate) if rate else 0
            self.rate_label.config(text=f"1 {from_cur} = {rate:.6f} {to_cur} | 1 {to_cur} = {inverse_rate:.6f} {from_cur}")

            # Log conversion
            log_conversion(from_cur, to_cur, amount, result)
            self.load_history()

            # Update status
            self.status_bar.config(
                text=f"Converted {from_symbol}{amount:,.2f} {from_cur} to {to_symbol}{result:,.4f} {to_cur}")

        except ValueError as e:
            messagebox.showerror("Error", str(e) or "Please enter a valid amount")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def multi_convert(self):
        """Convert to multiple currencies at once."""
        try:
            amount = float(self.amount_entry.get().replace(',', ''))
            from_cur = self.from_currency.get()

            selected = self.multi_currencies.curselection()
            if not selected:
                messagebox.showwarning("Warning", "Please select at least one currency")
                return

            self.multi_result_text.delete(1.0, tk.END)
            self.multi_result_text.insert(1.0, f"{amount:,.2f} {from_cur} equals:\n\n")

            for idx in selected:
                currency_code = self.multi_currencies.get(idx).split(' - ')[0]
                if currency_code != from_cur:
                    result = convert(amount, from_cur, currency_code, self.rates)
                    symbol = CURRENCIES[currency_code]['symbol']
                    self.multi_result_text.insert(tk.END,
                                                  f"  {symbol} {result:>12,.4f}  {currency_code} - {CURRENCIES[currency_code]['name']}\n")

            self.status_bar.config(text=f"Multi-conversion completed for {len(selected)} currencies")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def swap_currencies(self):
        """Swap from and to currencies."""
        from_cur = self.from_currency.get()
        to_cur = self.to_currency.get()
        self.from_currency.set(to_cur)
        self.to_currency.set(from_cur)
        self.convert_currency()

    def refresh_rates(self):
        """Refresh exchange rates."""

        def refresh():
            self.status_bar.config(text="Refreshing exchange rates...")
            self.rates = get_rates("USD")
            self.root.after(0, self.refresh_complete)

        thread = threading.Thread(target=refresh)
        thread.daemon = True
        thread.start()

    def refresh_complete(self):
        """Called after rates refresh."""
        self.status_bar.config(text="Exchange rates updated successfully!")
        self.convert_currency()
        messagebox.showinfo("Success", "Exchange rates have been updated!")

    def load_history(self):
        """Load conversion history."""
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, 'r') as f:
                history = json.load(f)

            self.history_text.delete(1.0, tk.END)
            self.history_text.insert(1.0, "Recent Conversions:\n" + "=" * 40 + "\n\n")

            for entry in reversed(history[-15:]):
                timestamp = datetime.fromisoformat(entry["timestamp"]).strftime("%Y-%m-%d %H:%M")
                self.history_text.insert(tk.END,
                                         f"{timestamp}\n"
                                         f"  {entry['amount']:,.2f} {entry['from']} → {entry['result']:,.4f} {entry['to']}\n"
                                         f"  Rate: 1 {entry['from']} = {(entry['rate'] if entry['rate'] is not None else 0):.6f} {entry['to']}\n\n")

    def add_to_favorites(self):
        """Add current conversion to favorites."""
        try:
            amount = float(self.amount_entry.get())
            from_cur = self.from_currency.get()
            to_cur = self.to_currency.get()

            favorite = {
                "amount": amount,
                "from": from_cur,
                "to": to_cur,
                "timestamp": datetime.now().isoformat()
            }

            if "pairs" not in self.favorites:
                self.favorites["pairs"] = []

            # Check if already exists
            exists = False
            for fav in self.favorites["pairs"]:
                if fav["from"] == from_cur and fav["to"] == to_cur:
                    exists = True
                    break

            if not exists:
                self.favorites["pairs"].append(favorite)
                save_favorites(self.favorites)
                self.update_favorites_display()
                messagebox.showinfo("Success", "Added to favorites!")
            else:
                messagebox.showwarning("Warning", "This conversion is already in favorites!")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def remove_from_favorites(self):
        """Remove selected favorite."""
        selection = self.favorites_listbox.curselection()
        if selection:
            if messagebox.askyesno("Confirm", "Remove this favorite?"):
                self.favorites["pairs"].pop(selection[0])
                save_favorites(self.favorites)
                self.update_favorites_display()
                self.status_bar.config(text="Favorite removed")

    def update_favorites_display(self):
        """Update favorites listbox."""
        self.favorites_listbox.delete(0, tk.END)

        for fav in self.favorites.get("pairs", []):
            from_symbol = CURRENCIES[fav["from"]]['symbol']
            to_symbol = CURRENCIES[fav["to"]]['symbol']
            display = f"{from_symbol}{fav['amount']:,.2f} {fav['from']} → {fav['to']}"
            self.favorites_listbox.insert(tk.END, display)

    def load_favorite(self, event):
        """Load selected favorite."""
        selection = self.favorites_listbox.curselection()
        if selection:
            fav = self.favorites["pairs"][selection[0]]
            self.amount_entry.delete(0, tk.END)
            self.amount_entry.insert(0, str(fav["amount"]))
            self.from_currency.set(fav["from"])
            self.to_currency.set(fav["to"])
            self.convert_currency()
            self.status_bar.config(text=f"Loaded favorite: {fav['amount']} {fav['from']} → {fav['to']}")


def main():
    root = tk.Tk()
    app = CurrencyConverterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()