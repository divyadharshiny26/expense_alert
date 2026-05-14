import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
from tkcalendar import DateEntry
from utils.config import COLORS, session, EXPENSE_CATEGORIES, INCOME_CATEGORIES, ALL_CATEGORIES
from utils.helpers import export_to_csv, generate_pdf_report
import os

class TransactionModal(ctk.CTkToplevel):
    def __init__(self, parent, on_save, transaction_data=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.title("Edit Transaction" if transaction_data else "Add Transaction")
        self.geometry("400x550")
        self.resizable(False, False)
        self.trans_data = transaction_data
        self.on_save = on_save
        
        # Keep window on top
        self.attributes("-topmost", True)
        self.grab_set() # prevent clicking main window while open
        
        self.grid_columnconfigure(0, weight=1)
        self.create_widgets()
        
        if self.trans_data:
            self.fill_form()

    def create_widgets(self):
        # Header Label
        lbl = "Modify Transaction" if self.trans_data else "New Transaction"
        ctk.CTkLabel(self, text=lbl, font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS['primary']).grid(row=0, column=0, pady=20)
        
        form = ctk.CTkFrame(self, fg_color="transparent")
        form.grid(row=1, column=0, padx=30, sticky="ew")
        form.grid_columnconfigure(0, weight=1)
        
        # 1. Type Selector (Income / Expense)
        ctk.CTkLabel(form, text="Transaction Type", font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(10, 2))
        self.type_var = ctk.StringVar(value="Expense")
        self.type_seg = ctk.CTkSegmentedButton(
            form, values=["Income", "Expense"], 
            variable=self.type_var, 
            selected_color=COLORS['primary'],
            command=self.update_category_list
        )
        self.type_seg.pack(fill="x", pady=(0, 10))
        self.type_seg.set("Expense") # Explicitly set default visually
        
        # 2. Category Selector
        ctk.CTkLabel(form, text="Category", font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(10, 2))
        self.cat_dropdown = ctk.CTkOptionMenu(form, values=EXPENSE_CATEGORIES, fg_color=COLORS['card_dark'], button_color=COLORS['primary'])
        self.cat_dropdown.pack(fill="x", pady=(0, 10))
        
        # 3. Amount
        ctk.CTkLabel(form, text="Amount", font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(10, 2))
        self.ent_amount = ctk.CTkEntry(form, placeholder_text="e.g. 500.00")
        self.ent_amount.pack(fill="x", pady=(0, 10))
        
        # 4. Date Picker (Standard Entry fallback or tkcalendar in CTk)
        ctk.CTkLabel(form, text="Date", font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(10, 2))
        
        # Embedded Date picker container to look seamless
        self.date_frame = ctk.CTkFrame(form, fg_color="transparent")
        self.date_frame.pack(fill="x", pady=(0, 10))
        
        self.cal = DateEntry(
            self.date_frame, width=35, background=COLORS['primary'],
            foreground='white', borderwidth=1, year=datetime.now().year,
            date_pattern='yyyy-mm-dd'
        )
        self.cal.pack(fill="x", ipady=3)
        
        # 5. Description
        ctk.CTkLabel(form, text="Description / Note", font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(10, 2))
        self.ent_desc = ctk.CTkEntry(form, placeholder_text="Optional description")
        self.ent_desc.pack(fill="x", pady=(0, 20))
        
        # Actions
        btn_save = ctk.CTkButton(
            self, text="Save Record", fg_color=COLORS['secondary'], 
            hover_color="#059669", font=ctk.CTkFont(weight="bold"),
            command=self.submit
        )
        btn_save.grid(row=2, column=0, pady=(30, 10))

    def update_category_list(self, val):
        """Updates choices in OptionMenu dynamically when user toggles type."""
        cats = INCOME_CATEGORIES if val == "Income" else EXPENSE_CATEGORIES
        self.cat_dropdown.configure(values=cats)
        self.cat_dropdown.set(cats[0])

    def fill_form(self):
        d = dict(self.trans_data)
        self.type_seg.set(d['type'])
        self.update_category_list(d['type'])
        self.cat_dropdown.set(d['category'])
        self.ent_amount.insert(0, str(d['amount']))
        self.ent_desc.insert(0, str(d['description'] or ''))
        
        try:
            self.cal.set_date(datetime.strptime(d['transaction_date'], '%Y-%m-%d').date())
        except:
            pass

    def submit(self):
        t_type = self.type_seg.get()
        cat = self.cat_dropdown.get()
        amt_str = self.ent_amount.get().strip()
        dt = self.cal.get_date().strftime('%Y-%m-%d')
        desc = self.ent_desc.get().strip()
        
        try:
            amount = float(amt_str)
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid positive numeric amount.")
            return
            
        # Call callback and destroy modal
        data = {
            'type': t_type, 'category': cat, 'amount': amount,
            'transaction_date': dt, 'description': desc
        }
        if self.trans_data:
            data['id'] = self.trans_data['id']
            
        self.on_save(data)
        self.grab_release()
        self.destroy()


class TransactionsFrame(ctk.CTkFrame):
    def __init__(self, parent, db_manager, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db_manager
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        
        self.create_topbar()
        self.create_filter_bar()
        self.create_transactions_list()
        
        self.refresh_list()

    def create_topbar(self):
        topbar = ctk.CTkFrame(self, fg_color="transparent")
        topbar.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(topbar, text="Expense Log", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        
        # Add button
        btn_add = ctk.CTkButton(
            topbar, text="+ Add Transaction", 
            fg_color=COLORS['primary'], hover_color="#4F46E5",
            font=ctk.CTkFont(weight="bold"),
            command=self.open_add_modal
        )
        btn_add.pack(side="right", padx=(10, 0))

        # PDF & CSV Export buttons
        btn_export_pdf = ctk.CTkButton(
            topbar, text="📄 Export PDF", 
            fg_color="#475569", hover_color="#334155",
            width=100, command=self.export_pdf_flow
        )
        btn_export_pdf.pack(side="right", padx=5)
        
        btn_export_csv = ctk.CTkButton(
            topbar, text="📊 Export CSV", 
            fg_color="#475569", hover_color="#334155",
            width=100, command=self.export_csv_flow
        )
        btn_export_csv.pack(side="right", padx=5)

    def create_filter_bar(self):
        fbar = ctk.CTkFrame(self, fg_color=("#F1F5F9", COLORS['card_dark']), height=60, corner_radius=8)
        fbar.grid(row=1, column=0, sticky="ew", padx=20, pady=10)
        fbar.pack_propagate(False)
        
        # Type selector
        ctk.CTkLabel(fbar, text="Type:").pack(side="left", padx=(15, 5))
        self.filter_type = ctk.CTkOptionMenu(fbar, values=["All", "Income", "Expense"], width=100, command=self.on_filter_change)
        self.filter_type.pack(side="left", padx=5)
        
        # Category Selector
        ctk.CTkLabel(fbar, text="Category:").pack(side="left", padx=(15, 5))
        self.filter_cat = ctk.CTkOptionMenu(fbar, values=["All"] + ALL_CATEGORIES, width=120, command=self.on_filter_change)
        self.filter_cat.pack(side="left", padx=5)
        
        # Search Field
        ctk.CTkLabel(fbar, text="Search:").pack(side="left", padx=(15, 5))
        self.filter_search = ctk.CTkEntry(fbar, placeholder_text="Description query...", width=180)
        self.filter_search.pack(side="left", padx=5)
        
        # Search query binding
        self.filter_search.bind("<KeyRelease>", lambda e: self.on_filter_change())
        
        # Reset filters
        ctk.CTkButton(fbar, text="Clear", fg_color="#64748B", width=60, command=self.reset_filters).pack(side="right", padx=15)

    def create_transactions_list(self):
        # Header for list columns
        self.list_header = ctk.CTkFrame(self, fg_color="transparent")
        self.list_header.grid(row=2, column=0, sticky="ew", padx=20, pady=(10, 0))
        
        lbl_configs = [
            ("Date", 100, "w"),
            ("Category", 120, "w"),
            ("Description", 220, "w"),
            ("Type", 80, "center"),
            ("Amount", 100, "e"),
            ("Actions", 150, "e")
        ]
        
        for idx, (text, width, anchor) in enumerate(lbl_configs):
            l = ctk.CTkLabel(
                self.list_header, text=text, 
                font=ctk.CTkFont(weight="bold", size=13),
                text_color="gray", width=width, anchor=anchor
            )
            # Explicit packing side left to mimic row cells
            l.pack(side="left", fill="x", expand=True if text=="Description" else False, padx=10)

        # Scrollable container
        self.list_scroll = ctk.CTkScrollableFrame(self, fg_color=("#FFFFFF", COLORS['card_dark']), corner_radius=12)
        self.list_scroll.grid(row=3, column=0, sticky="nsew", padx=20, pady=(5, 20))

    def on_filter_change(self, *args):
        self.refresh_list()

    def reset_filters(self):
        self.filter_type.set("All")
        self.filter_cat.set("All")
        self.filter_search.delete(0, 'end')
        self.refresh_list()

    def refresh_list(self):
        if not session.current_user:
            return
            
        user_id = session.current_user['id']
        currency = session.current_user['currency']
        
        # Fetch values from filters
        ftype = self.filter_type.get()
        fcat = self.filter_cat.get()
        fsearch = self.filter_search.get().strip()
        
        txns = self.db.get_transactions(
            user_id, 
            t_type=ftype, 
            category=fcat, 
            search=fsearch if fsearch else None
        )
        
        # Clear previous entries
        for widget in self.list_scroll.winfo_children():
            widget.destroy()
            
        if not txns:
            ctk.CTkLabel(self.list_scroll, text="No transactions matched current filter.", font=ctk.CTkFont(size=14)).pack(pady=50)
            return
            
        for idx, t in enumerate(txns):
            # Row Wrapper
            row_bg = ("#F8FAFC", "#0F172A") if idx % 2 == 0 else "transparent"
            row = ctk.CTkFrame(self.list_scroll, fg_color=row_bg, height=45, corner_radius=6)
            row.pack(fill="x", pady=2, ipady=2)
            
            # Date Column
            ctk.CTkLabel(row, text=t['transaction_date'], width=100, anchor="w").pack(side="left", padx=10)
            
            # Category Column
            ctk.CTkLabel(row, text=t['category'], width=120, anchor="w", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
            
            # Description Column
            desc = t['description'] or "-"
            if len(desc) > 30: desc = desc[:28] + "..."
            ctk.CTkLabel(row, text=desc, anchor="w").pack(side="left", padx=10, fill="x", expand=True)
            
            # Type Column
            color = COLORS['secondary'] if t['type'] == 'Income' else COLORS['danger']
            ctk.CTkLabel(row, text=t['type'], width=80, text_color=color, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
            
            # Amount Column
            amt_str = f"{currency}{t['amount']:,.2f}"
            ctk.CTkLabel(row, text=amt_str, width=100, anchor="e", text_color=color, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
            
            # Actions Buttons Frame
            act_frm = ctk.CTkFrame(row, fg_color="transparent", width=150)
            act_frm.pack(side="left", padx=10)
            act_frm.pack_propagate(False)
            
            # Inline Edit and Delete
            btn_del = ctk.CTkButton(
                act_frm, text="🗑️", width=30, height=25, fg_color="transparent", 
                hover_color=("#FEE2E2", "#991B1B"), text_color=COLORS['danger'],
                command=lambda tid=t['id']: self.delete_flow(tid)
            )
            btn_del.pack(side="right", padx=2)
            
            btn_edit = ctk.CTkButton(
                act_frm, text="✏️", width=30, height=25, fg_color="transparent",
                hover_color=("#E0F2FE", "#0369A1"), text_color=COLORS['primary'],
                command=lambda t_obj=t: self.open_edit_modal(t_obj)
            )
            btn_edit.pack(side="right", padx=2)

    def open_add_modal(self):
        def handle_add(data):
            self.db.add_transaction(
                session.current_user['id'], data['type'], data['category'],
                data['amount'], data['transaction_date'], data['description']
            )
            self.refresh_list()
            # Trigger update dashboard through root event later if needed
            
        modal = TransactionModal(self.winfo_toplevel(), on_save=handle_add)
        modal.focus()

    def open_edit_modal(self, t):
        def handle_update(data):
            self.db.update_transaction(
                data['id'], data['type'], data['category'],
                data['amount'], data['transaction_date'], data['description']
            )
            self.refresh_list()
            
        modal = TransactionModal(self.winfo_toplevel(), on_save=handle_update, transaction_data=t)
        modal.focus()

    def delete_flow(self, transaction_id):
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to permanently delete this record?"):
            self.db.delete_transaction(transaction_id)
            self.refresh_list()

    def export_csv_flow(self):
        if not session.current_user: return
        txns = self.db.get_transactions(session.current_user['id'])
        
        # Auto-generate filename inside 'reports' folder
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target_file = os.path.join("reports", f"statement_{timestamp}.csv")
        
        success, msg = export_to_csv(txns, target_file)
        if success:
            messagebox.showinfo("CSV Export", f"Data exported successfully!\nSaved as: {target_file}")
        else:
            messagebox.showerror("CSV Export", msg)

    def export_pdf_flow(self):
        if not session.current_user: return
        user_id = session.current_user['id']
        
        txns = self.db.get_transactions(user_id)
        summary = self.db.get_financial_summary(user_id)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target_file = os.path.join("reports", f"statement_{timestamp}.pdf")
        
        success, msg = generate_pdf_report(
            session.current_user['username'],
            session.current_user['currency'],
            summary, txns, target_file
        )
        if success:
            messagebox.showinfo("PDF Export", f"Report generated successfully!\nSaved as: {target_file}")
        else:
            messagebox.showerror("PDF Export", msg)
