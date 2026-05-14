import customtkinter as ctk
from tkinter import ttk
from datetime import datetime
from utils.config import COLORS, session
from utils.ai_advisor import AIAdvisor
from gui.transactions_view import TransactionModal

class DashboardFrame(ctk.CTkFrame):
    def __init__(self, parent, db_manager, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db_manager
        self.ai_advisor = AIAdvisor(self.db)
        
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Layout building
        self.create_header()
        self.create_summary_cards()
        self.create_recent_transactions()
        self.create_ai_insights()
        
        # Populate values
        self.refresh_data()

    def create_header(self):
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 10))
        
        # Left Container (Welcome & Date)
        left_info = ctk.CTkFrame(header_frame, fg_color="transparent")
        left_info.pack(side="left")
        
        welcome_msg = f"Hello, {session.current_user['username'] if session.current_user else 'User'}!"
        self.lbl_welcome = ctk.CTkLabel(
            left_info, text=welcome_msg,
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.lbl_welcome.pack(anchor="w")
        
        self.lbl_date = ctk.CTkLabel(
            left_info, text=datetime.today().strftime('%B %d, %Y'),
            font=ctk.CTkFont(size=12), text_color="gray"
        )
        self.lbl_date.pack(anchor="w")
        
        # Right Container Quick Action Buttons for easy data entry
        btn_add_exp = ctk.CTkButton(
            header_frame, text="+ Add Expense", 
            width=120, height=32,
            fg_color=COLORS['danger'], hover_color="#E11D48",
            font=ctk.CTkFont(weight="bold"),
            command=lambda: self.open_quick_add("Expense")
        )
        btn_add_exp.pack(side="right", padx=(10, 0))
        
        btn_add_inc = ctk.CTkButton(
            header_frame, text="+ Add Income", 
            width=120, height=32,
            fg_color=COLORS['secondary'], hover_color="#059669",
            font=ctk.CTkFont(weight="bold"),
            command=lambda: self.open_quick_add("Income")
        )
        btn_add_inc.pack(side="right", padx=5)

    def create_summary_cards(self):
        self.cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.cards_frame.grid(row=1, column=0, columnspan=2, sticky="new", padx=20, pady=10)
        self.cards_frame.grid_columnconfigure((0, 1, 2), weight=1)

        card_kwargs = {"height": 100, "corner_radius": 12}
        
        # Total Income Card
        self.income_card = ctk.CTkFrame(self.cards_frame, fg_color=("#E0F2FE", "#0F172A"), border_width=1, border_color="#0EA5E9", **card_kwargs)
        self.income_card.grid(row=0, column=0, padx=(0, 10), sticky="ew")
        
        # Total Expense Card
        self.expense_card = ctk.CTkFrame(self.cards_frame, fg_color=("#FEE2E2", "#0F172A"), border_width=1, border_color="#F43F5E", **card_kwargs)
        self.expense_card.grid(row=0, column=1, padx=10, sticky="ew")
        
        # Total Balance Card
        self.balance_card = ctk.CTkFrame(self.cards_frame, fg_color=("#ECFDF5", "#0F172A"), border_width=1, border_color="#10B981", **card_kwargs)
        self.balance_card.grid(row=0, column=2, padx=(10, 0), sticky="ew")
        
        # Add labels to cards
        for card, title, name in [
            (self.income_card, "Total Income", "income"),
            (self.expense_card, "Total Expense", "expense"),
            (self.balance_card, "Net Balance", "balance")
        ]:
            card.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=12, weight="bold"), text_color="gray").grid(row=0, column=0, pady=(15, 2))
            
            val_lbl = ctk.CTkLabel(card, text="--", font=ctk.CTkFont(size=22, weight="bold"))
            val_lbl.grid(row=1, column=0, pady=(0, 15))
            setattr(self, f"lbl_{name}_val", val_lbl)

    def create_recent_transactions(self):
        self.txn_container = ctk.CTkFrame(self, fg_color=("#F8FAFC", COLORS['card_dark']), corner_radius=12)
        self.txn_container.grid(row=2, column=0, sticky="nsew", padx=(20, 10), pady=(10, 20))
        
        ctk.CTkLabel(self.txn_container, text="Recent Transactions", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=15, pady=15)
        
        # Scrollable container to place rows dynamically instead of boring Treeview
        self.scrollable_frame = ctk.CTkScrollableFrame(self.txn_container, fg_color="transparent", height=300)
        self.scrollable_frame.pack(fill="both", expand=True, padx=10, pady=(0, 15))

    def create_ai_insights(self):
        self.ai_container = ctk.CTkFrame(self, fg_color=("#F8FAFC", COLORS['card_dark']), corner_radius=12)
        self.ai_container.grid(row=2, column=1, sticky="nsew", padx=(10, 20), pady=(10, 20))
        
        ctk.CTkLabel(self.ai_container, text="💡 AI Financial Assistant", font=ctk.CTkFont(size=16, weight="bold"), text_color=COLORS['primary']).pack(anchor="w", padx=15, pady=15)
        
        self.ai_scroll = ctk.CTkScrollableFrame(self.ai_container, fg_color="transparent")
        self.ai_scroll.pack(fill="both", expand=True, padx=10, pady=(0, 15))

    def refresh_data(self):
        """Fetch new data from db and update the dashboard view."""
        if not session.current_user:
            return
            
        user_id = session.current_user['id']
        currency = session.current_user['currency']
        
        # Update Summary Cards
        summary = self.db.get_financial_summary(user_id)
        self.lbl_income_val.configure(text=f"{currency}{summary['total_income']:,.2f}", text_color="#0EA5E9")
        self.lbl_expense_val.configure(text=f"{currency}{summary['total_expense']:,.2f}", text_color="#F43F5E")
        
        bal_color = "#10B981" if summary['balance'] >= 0 else "#F43F5E"
        self.lbl_balance_val.configure(text=f"{currency}{summary['balance']:,.2f}", text_color=bal_color)
        
        # Populate Recent Transactions
        txns = self.db.get_transactions(user_id) # sorted by date DESC
        
        # Clear existing items
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
        recent = txns[:5] # Show only latest 5
        
        if not recent:
            ctk.CTkLabel(self.scrollable_frame, text="No transactions yet! Add one from Transactions menu.").pack(pady=50)
        else:
            for t in recent:
                row_card = ctk.CTkFrame(self.scrollable_frame, fg_color=("#F1F5F9", "#0F172A"), height=50, corner_radius=8)
                row_card.pack(fill="x", pady=4, ipady=5)
                
                # Category Label & Type Icon (Indicator bar)
                color = "#10B981" if t['type'] == 'Income' else "#EF4444"
                indicator = ctk.CTkFrame(row_card, width=5, fg_color=color)
                indicator.pack(side="left", fill="y")
                
                text_frame = ctk.CTkFrame(row_card, fg_color="transparent")
                text_frame.pack(side="left", padx=10, fill="both", expand=True)
                
                # Top Row: Category + Amount
                ctk.CTkLabel(text_frame, text=t['category'], font=ctk.CTkFont(weight="bold", size=13)).pack(anchor="w")
                desc = t['description'] if t['description'] else ""
                if len(desc) > 30: desc = desc[:28] + "..."
                ctk.CTkLabel(text_frame, text=f"{desc} • {t['transaction_date']}", font=ctk.CTkFont(size=11), text_color="gray").pack(anchor="w")
                
                # Right-hand values
                sign = "+" if t['type'] == 'Income' else "-"
                amt_lbl = ctk.CTkLabel(row_card, text=f"{sign}{currency}{t['amount']:,.2f}", font=ctk.CTkFont(weight="bold"), text_color=color)
                amt_lbl.pack(side="right", padx=15)
        
        # Refresh AI Insights
        for widget in self.ai_scroll.winfo_children():
            widget.destroy()
            
        insights = self.ai_advisor.get_insights(user_id)
        for item in insights:
            bubble = ctk.CTkFrame(self.ai_scroll, fg_color=("#F1F5F9", "#0F172A"), corner_radius=10, border_width=1, border_color="#334155")
            bubble.pack(fill="x", pady=5, ipady=5)
            
            lbl = ctk.CTkLabel(bubble, text=item, wraplength=220, font=ctk.CTkFont(size=12), justify="left")
            lbl.pack(padx=10, pady=8, anchor="w")
            
        # Check budget alert on reload
        self.check_budget_alert(user_id, summary['total_expense'])

    def check_budget_alert(self, user_id, current_expense):
        """Checks for budget violations and offers a warning system."""
        curr_month = datetime.today().strftime('%Y-%m')
        limit = self.db.get_budget(user_id, curr_month)
        if limit and current_expense > limit:
            # Color flash or notification could happen here
            # To avoid repeated annoying popups we'll just make a red border warning or handle via main window alert state.
            pass

    def open_quick_add(self, default_type):
        """Spawns the modal to add a record directly from the dashboard header."""
        def handle_add(data):
            self.db.add_transaction(
                session.current_user['id'], data['type'], data['category'],
                data['amount'], data['transaction_date'], data['description']
            )
            self.refresh_data()
            
        modal = TransactionModal(self.winfo_toplevel(), on_save=handle_add)
        # Pre-toggle selector visually based on button click
        modal.type_seg.set(default_type)
        modal.update_category_list(default_type)
        modal.focus()
