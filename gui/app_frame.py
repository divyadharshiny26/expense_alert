import customtkinter as ctk
from utils.config import COLORS, session
from gui.dashboard_view import DashboardFrame
from gui.transactions_view import TransactionsFrame
from gui.analytics_view import AnalyticsFrame
from gui.budget_view import BudgetFrame

class MainApplicationFrame(ctk.CTkFrame):
    def __init__(self, parent, db_manager, on_logout, **kwargs):
        super().__init__(parent, **kwargs)
        self.db = db_manager
        self.on_logout = on_logout
        
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        self.create_sidebar()
        
        # Main Content Container
        self.content_area = ctk.CTkFrame(self, fg_color="transparent")
        self.content_area.grid(row=0, column=1, sticky="nsew")
        self.content_area.grid_columnconfigure(0, weight=1)
        self.content_area.grid_rowconfigure(0, weight=1)
        
        # Initialize and map sub-frames
        self.frames = {}
        self.create_frames()
        
        # Show default dashboard view
        self.switch_frame("dashboard")

    def create_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color=("#F1F5F9", COLORS['card_dark']))
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(6, weight=1) # Spacer weight
        
        # App Title Logo
        ctk.CTkLabel(
            self.sidebar, text="✨ SmartSpend AI", 
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLORS['primary']
        ).grid(row=0, column=0, padx=20, pady=(30, 40))
        
        # Nav Items Configuration
        nav_items = [
            ("📊 Dashboard", "dashboard", 1),
            ("📝 Transactions", "transactions", 2),
            ("📈 Analytics", "analytics", 3),
            ("⚙️ Settings", "budget", 4)
        ]
        
        self.buttons = {}
        for text, name, row in nav_items:
            btn = ctk.CTkButton(
                self.sidebar, text=text, 
                height=45, anchor="w",
                font=ctk.CTkFont(size=13, weight="bold"),
                fg_color="transparent", text_color=("#1F2937", "#94A3B8"),
                hover_color=("#E2E8F0", "#334155"),
                command=lambda n=name: self.switch_frame(n)
            )
            btn.grid(row=row, column=0, sticky="ew", padx=15, pady=5)
            self.buttons[name] = btn

        # Bottom Section (Theme selector & Logout)
        theme_frm = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        theme_frm.grid(row=7, column=0, sticky="ew", padx=15, pady=10)
        
        ctk.CTkLabel(theme_frm, text="Dark Theme: ", font=ctk.CTkFont(size=12)).pack(side="left")
        self.sw_theme = ctk.CTkSwitch(
            theme_frm, text="", onvalue="Dark", offvalue="Light",
            command=self.toggle_theme
        )
        self.sw_theme.pack(side="left")
        # self.sw_theme.select() # Disabled so theme boots to Light Mode by default

        btn_logout = ctk.CTkButton(
            self.sidebar, text="🚪 Log Out", 
            height=40, fg_color="#DC2626", hover_color="#991B1B",
            font=ctk.CTkFont(weight="bold"),
            command=self.on_logout
        )
        btn_logout.grid(row=8, column=0, sticky="ew", padx=15, pady=(5, 25))

    def create_frames(self):
        # Instantiate the 4 page frames
        self.frames["dashboard"] = DashboardFrame(self.content_area, self.db)
        self.frames["transactions"] = TransactionsFrame(self.content_area, self.db)
        self.frames["analytics"] = AnalyticsFrame(self.content_area, self.db)
        self.frames["budget"] = BudgetFrame(self.content_area, self.db)
        
        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")

    def switch_frame(self, name):
        # Style corresponding active navigation button
        for key, btn in self.buttons.items():
            if key == name:
                btn.configure(fg_color=COLORS['primary'], text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=("#1F2937", "#94A3B8"))
                
        # Elevate active frame
        frame = self.frames[name]
        frame.tkraise()
        
        # Invoke custom page refreshes on click to pull fresh DB states
        if hasattr(frame, "refresh_data"):
            frame.refresh_data()
        elif hasattr(frame, "refresh_list"):
            frame.refresh_list()
        elif hasattr(frame, "refresh_charts"):
            frame.refresh_charts()

    def toggle_theme(self):
        mode = self.sw_theme.get()
        ctk.set_appearance_mode(mode)
        session.theme_mode = mode
        
        # Re-trigger chart refresh on active view as theme update shifts matplotlib color scheme
        curr_name = [k for k, v in self.buttons.items() if v.cget("fg_color") == COLORS['primary']]
        if curr_name and curr_name[0] == "analytics":
            self.frames["analytics"].refresh_charts()
