import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
from utils.config import COLORS, session

class BudgetFrame(ctk.CTkFrame):
    def __init__(self, parent, db_manager, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db_manager
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        
        self.create_header()
        self.create_budget_card()
        self.create_settings_card()
        
        self.refresh_data()

    def create_header(self):
        topbar = ctk.CTkFrame(self, fg_color="transparent")
        topbar.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(topbar, text="Budgets & Settings", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")

    def create_budget_card(self):
        self.budget_card = ctk.CTkFrame(self, fg_color=("#FFFFFF", COLORS['card_dark']), corner_radius=12)
        self.budget_card.grid(row=1, column=0, sticky="ew", padx=20, pady=10)
        self.budget_card.grid_columnconfigure(0, weight=2)
        self.budget_card.grid_columnconfigure(1, weight=1)
        
        # Left Area: Current Month Stats & Progress
        left_side = ctk.CTkFrame(self.budget_card, fg_color="transparent")
        left_side.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        
        ctk.CTkLabel(
            left_side, text=f"Budget Goal for {datetime.today().strftime('%B %Y')}", 
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", pady=(0, 10))
        
        # Status textual indicators
        self.lbl_status = ctk.CTkLabel(left_side, text="--", font=ctk.CTkFont(size=14))
        self.lbl_status.pack(anchor="w", pady=5)
        
        # Progress bar
        self.pb_budget = ctk.CTkProgressBar(left_side, height=12, corner_radius=6)
        self.pb_budget.pack(fill="x", pady=10)
        self.pb_budget.set(0)
        
        self.lbl_percent = ctk.CTkLabel(left_side, text="0% utilized", font=ctk.CTkFont(size=12), text_color="gray")
        self.lbl_percent.pack(anchor="e")
        
        # Right Area: Inputs to Change limit
        right_side = ctk.CTkFrame(self.budget_card, fg_color=("#F1F5F9", "#0F172A"), corner_radius=10)
        right_side.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        
        ctk.CTkLabel(right_side, text="Adjust Monthly Limit", font=ctk.CTkFont(weight="bold")).pack(pady=(15, 5))
        self.ent_budget = ctk.CTkEntry(right_side, placeholder_text="Enter limit (e.g., 20000)")
        self.ent_budget.pack(padx=20, pady=10, fill="x")
        
        btn_save = ctk.CTkButton(
            right_side, text="Update Limit", fg_color=COLORS['primary'],
            command=self.save_budget
        )
        btn_save.pack(padx=20, pady=(5, 15))

    def create_settings_card(self):
        self.settings_card = ctk.CTkFrame(self, fg_color=("#FFFFFF", COLORS['card_dark']), corner_radius=12)
        self.settings_card.grid(row=2, column=0, sticky="nsew", padx=20, pady=(10, 20))
        
        ctk.CTkLabel(self.settings_card, text="User Preferences", font=ctk.CTkFont(size=18, weight="bold")).pack(anchor="w", padx=20, pady=(20, 15))
        
        # Form body
        form = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=20)
        
        # 1. Currency Toggle
        curr_frm = ctk.CTkFrame(form, fg_color="transparent")
        curr_frm.pack(fill="x", pady=10)
        
        ctk.CTkLabel(curr_frm, text="Global Display Currency:", font=ctk.CTkFont(size=14)).pack(side="left")
        self.opt_curr = ctk.CTkOptionMenu(
            curr_frm, values=["₹", "$", "€", "£", "¥"], width=100,
            command=self.save_currency
        )
        self.opt_curr.pack(side="left", padx=20)
        
        # 2. Email settings (Visual toggle placeholder)
        email_frm = ctk.CTkFrame(form, fg_color="transparent")
        email_frm.pack(fill="x", pady=10)
        
        ctk.CTkLabel(email_frm, text="Email Spending Alerts:", font=ctk.CTkFont(size=14)).pack(side="left")
        self.sw_email = ctk.CTkSwitch(email_frm, text="Enabled", onvalue=True, offvalue=False)
        self.sw_email.pack(side="left", padx=20)
        self.sw_email.select() # Selects by default

        # Visual Divider
        ctk.CTkLabel(form, text="-"*80, text_color="gray").pack(pady=15)
        
        # 3. User info display
        self.lbl_uname = ctk.CTkLabel(form, text="Username: ", font=ctk.CTkFont(size=13), text_color="gray")
        self.lbl_uname.pack(anchor="w")
        self.lbl_uemail = ctk.CTkLabel(form, text="Email: ", font=ctk.CTkFont(size=13), text_color="gray")
        self.lbl_uemail.pack(anchor="w")

    def refresh_data(self):
        if not session.current_user:
            return
            
        user_id = session.current_user['id']
        currency = session.current_user['currency']
        
        # Update Settings visuals
        self.opt_curr.set(currency)
        self.lbl_uname.configure(text=f"Username: {session.current_user['username']}")
        self.lbl_uemail.configure(text=f"Linked Email: {session.current_user['email'] or 'None linked'}")
        
        # Get current month info
        curr_month = datetime.today().strftime('%Y-%m')
        
        # Fetch current expenses
        summary = self.db.get_financial_summary(user_id, month_year=curr_month)
        spent = summary['total_expense']
        
        # Fetch limit
        limit = self.db.get_budget(user_id, curr_month)
        
        if limit is None or limit == 0:
            self.lbl_status.configure(text="Budget not set for this month.", text_color="gray")
            self.pb_budget.set(0)
            self.pb_budget.configure(progress_color=COLORS['primary'])
            self.lbl_percent.configure(text="Set your limit on the right panel.")
            self.ent_budget.delete(0, 'end')
        else:
            self.ent_budget.delete(0, 'end')
            self.ent_budget.insert(0, str(limit))
            
            percent = (spent / limit)
            
            txt = f"Spent: {currency}{spent:,.2f} of {currency}{limit:,.2f}"
            
            # Color Coding
            if percent >= 1.0:
                p_color = COLORS['danger']
                lbl_txt = f"🚨 OVER BUDGET! {txt}"
                c_txt = f"{(percent*100):.1f}% Utilized (Overspent!)"
            elif percent >= 0.85:
                p_color = COLORS['warning']
                lbl_txt = f"⚠️ Near Limit: {txt}"
                c_txt = f"{(percent*100):.1f}% Utilized (Caution)"
            else:
                p_color = COLORS['secondary']
                lbl_txt = f"✅ Safe: {txt}"
                c_txt = f"{(percent*100):.1f}% Utilized"
                
            self.lbl_status.configure(text=lbl_txt, text_color=p_color)
            self.pb_budget.set(min(percent, 1.0))
            self.pb_budget.configure(progress_color=p_color)
            self.lbl_percent.configure(text=c_txt)

    def save_budget(self):
        amt_str = self.ent_budget.get().strip()
        try:
            amount = float(amt_str)
            if amount <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Value", "Please enter a valid positive number for the budget limit.")
            return
            
        curr_month = datetime.today().strftime('%Y-%m')
        user_id = session.current_user['id']
        
        self.db.set_budget(user_id, curr_month, amount)
        messagebox.showinfo("Budget Set", f"Monthly limit successfully updated to {session.current_user['currency']}{amount:,.2f}")
        self.refresh_data()

    def save_currency(self, currency):
        user_id = session.current_user['id']
        self.db.update_user_currency(user_id, currency)
        
        # Update active session variable!
        session.current_user['currency'] = currency
        
        messagebox.showinfo("Settings Saved", f"Global currency set to '{currency}'. Dashboard elements will update on refresh.")
        self.refresh_data()
