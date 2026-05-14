import customtkinter as ctk
from tkinter import messagebox
from utils.config import COLORS

class AuthFrame(ctk.CTkFrame):
    def __init__(self, parent, auth_manager, on_auth_success, **kwargs):
        super().__init__(parent, **kwargs)
        self.auth_manager = auth_manager
        self.on_auth_success = on_auth_success
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Inner container for centering
        self.card = ctk.CTkFrame(self, width=400, height=500, fg_color=("#FFFFFF", COLORS['card_dark']), corner_radius=16)
        self.card.grid(row=0, column=0, padx=20, pady=20)
        self.card.grid_propagate(False) # Constrain size
        
        self.show_login()

    def clear_card(self):
        for child in self.card.winfo_children():
            child.destroy()

    def show_login(self):
        self.clear_card()
        card = self.card
        card.grid_columnconfigure(0, weight=1)
        
        # Logo / Title
        ctk.CTkLabel(
            card, text="✨ SmartSpend AI", 
            font=ctk.CTkFont(family="Helvetica", size=28, weight="bold"),
            text_color=COLORS['primary']
        ).grid(row=0, column=0, pady=(40, 5))
        
        ctk.CTkLabel(
            card, text="Secure AI-Powered Insights", 
            font=ctk.CTkFont(family="Helvetica", size=13),
            text_color="gray"
        ).grid(row=1, column=0, pady=(0, 25))
        
        # Input fields
        self.login_username = ctk.CTkEntry(card, width=280, height=40, placeholder_text="Username")
        self.login_username.grid(row=2, column=0, pady=10)
        
        self.login_password = ctk.CTkEntry(card, width=280, height=40, placeholder_text="Password", show="•")
        self.login_password.grid(row=3, column=0, pady=10)
        
        # Submit Button
        ctk.CTkButton(
            card, text="Log In", 
            width=280, height=42, 
            fg_color=COLORS['primary'],
            hover_color="#4F46E5",
            font=ctk.CTkFont(weight="bold"),
            command=self.handle_login
        ).grid(row=4, column=0, pady=(25, 15))
        
        # Switch to signup link
        toggle_lbl = ctk.CTkLabel(card, text="New here? Create an Account", cursor="hand2", font=ctk.CTkFont(underline=True))
        toggle_lbl.grid(row=5, column=0, pady=5)
        toggle_lbl.bind("<Button-1>", lambda e: self.show_signup())

    def show_signup(self):
        self.clear_card()
        card = self.card
        card.grid_columnconfigure(0, weight=1)
        
        # Title
        ctk.CTkLabel(
            card, text="Create Account", 
            font=ctk.CTkFont(family="Helvetica", size=24, weight="bold"),
            text_color=COLORS['primary']
        ).grid(row=0, column=0, pady=(25, 15))
        
        # Inputs
        self.reg_username = ctk.CTkEntry(card, width=280, height=38, placeholder_text="Choose Username")
        self.reg_username.grid(row=1, column=0, pady=8)
        
        self.reg_email = ctk.CTkEntry(card, width=280, height=38, placeholder_text="Email Address (Optional)")
        self.reg_email.grid(row=2, column=0, pady=8)
        
        self.reg_password = ctk.CTkEntry(card, width=280, height=38, placeholder_text="Password (Min 6 chars)", show="•")
        self.reg_password.grid(row=3, column=0, pady=8)
        
        self.reg_confirm = ctk.CTkEntry(card, width=280, height=38, placeholder_text="Confirm Password", show="•")
        self.reg_confirm.grid(row=4, column=0, pady=8)
        
        # Currency Selector
        curr_frame = ctk.CTkFrame(card, fg_color="transparent")
        curr_frame.grid(row=5, column=0, pady=8)
        
        ctk.CTkLabel(curr_frame, text="Preferred Currency: ").pack(side="left", padx=5)
        self.reg_currency = ctk.CTkOptionMenu(
            curr_frame, values=["₹", "$", "€", "£", "¥"],
            width=80, height=30, fg_color=COLORS['card_dark'], button_color=COLORS['primary']
        )
        self.reg_currency.pack(side="left")
        
        # Submit button
        ctk.CTkButton(
            card, text="Sign Up", 
            width=280, height=42, 
            fg_color=COLORS['secondary'],
            hover_color="#059669",
            font=ctk.CTkFont(weight="bold"),
            command=self.handle_signup
        ).grid(row=6, column=0, pady=(15, 10))
        
        # Switch back to login link
        toggle_lbl = ctk.CTkLabel(card, text="Already have an account? Log In", cursor="hand2", font=ctk.CTkFont(underline=True))
        toggle_lbl.grid(row=7, column=0, pady=5)
        toggle_lbl.bind("<Button-1>", lambda e: self.show_login())

    def handle_login(self):
        u = self.login_username.get()
        p = self.login_password.get()
        
        success, response = self.auth_manager.login(u, p)
        if success:
            self.on_auth_success(response)
        else:
            messagebox.showerror("Authentication Failed", response)

    def handle_signup(self):
        u = self.reg_username.get()
        e = self.reg_email.get()
        p = self.reg_password.get()
        cp = self.reg_confirm.get()
        c = self.reg_currency.get()
        
        success, response = self.auth_manager.signup(u, p, cp, e, c)
        if success:
            messagebox.showinfo("Success", "Registration successful! You can now log in.")
            self.show_login()
            self.login_username.insert(0, u)
        else:
            messagebox.showerror("Registration Failed", response)
