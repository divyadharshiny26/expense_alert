import os

APP_NAME = "SmartSpend AI"
VERSION = "1.0.0"

# Categories and Theme config
EXPENSE_CATEGORIES = ['Food', 'Travel', 'Shopping', 'Bills', 'Entertainment', 'Health', 'Others']
INCOME_CATEGORIES = ['Salary', 'Business', 'Investments', 'Gifts', 'Others']
ALL_CATEGORIES = sorted(list(set(EXPENSE_CATEGORIES + INCOME_CATEGORIES)))

CURRENCIES = {
    'INR (₹)': '₹',
    'USD ($)': '$',
    'EUR (€)': '€',
    'GBP (£)': '£',
    'JPY (¥)': '¥'
}

# Styling Palette for GUI & Analytics (Updated to Modern Slate/Cyan aesthetic)
COLORS = {
    'primary': '#06B6D4',     # Vibrant Cyan
    'secondary': '#10B981',   # Emerald Green
    'danger': '#F43F5E',      # Rose Pink / Red
    'warning': '#F59E0B',     # Amber Gold
    'background_dark': '#0F172A', # Slate-900 Deep Blue/Grey
    'card_dark': '#1E293B',   # Slate-800 Deep Blue Card
    'text_dark': '#F8FAFC',   # Slate-50 Text
    
    # Chart Color Theme (Tailwind Vibrant Palette)
    'chart': [
        '#06B6D4', # Cyan
        '#10B981', # Emerald
        '#3B82F6', # Blue
        '#EC4899', # Rose Pink
        '#F59E0B', # Amber
        '#8B5CF6', # Purple
        '#F43F5E', # Light Coral
        '#14B8A6', # Teal
    ]
}

class AppSession:
    """Maintains current active user session throughout app execution."""
    def __init__(self):
        self.current_user = None # Dict with id, username, email, currency
        self.theme_mode = "Light"  # "Light" or "Dark"

session = AppSession()

# Directories configuration
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
CHARTS_DIR = os.path.join(BASE_DIR, "charts")

# Ensure needed folders exist
for folder in [ASSETS_DIR, REPORTS_DIR, CHARTS_DIR]:
    os.makedirs(folder, exist_ok=True)
