import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from charts.chart_generator import ChartGenerator
from utils.config import session, COLORS

class AnalyticsFrame(ctk.CTkFrame):
    def __init__(self, parent, db_manager, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db_manager
        
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        self.create_topbar()
        self.create_chart_layout()
        self.refresh_charts()

    def create_topbar(self):
        topbar = ctk.CTkFrame(self, fg_color="transparent")
        topbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(topbar, text="Financial Analytics", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        
        btn_refresh = ctk.CTkButton(
            topbar, text="🔄 Refresh Analysis", 
            width=130, fg_color=COLORS['primary'],
            command=self.refresh_charts
        )
        btn_refresh.pack(side="right")

    def create_chart_layout(self):
        # Master container that splits into sub containers
        self.scroll_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_container.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=20, pady=(10, 20))
        self.scroll_container.grid_columnconfigure((0, 1), weight=1)
        
        # Chart Card 1: Monthly Comparison (Bar)
        self.card_bar = ctk.CTkFrame(self.scroll_container, fg_color=("#FFFFFF", COLORS['card_dark']), corner_radius=12)
        self.card_bar.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.card_bar.grid_columnconfigure(0, weight=1)
        
        # Chart Card 2: Category breakdown (Pie)
        self.card_pie = ctk.CTkFrame(self.scroll_container, fg_color=("#FFFFFF", COLORS['card_dark']), corner_radius=12)
        self.card_pie.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        self.card_pie.grid_columnconfigure(0, weight=1)
        
        # Chart Card 3: Spending Trend (Line)
        self.card_line = ctk.CTkFrame(self.scroll_container, fg_color=("#FFFFFF", COLORS['card_dark']), corner_radius=12)
        self.card_line.grid(row=1, column=0, columnspan=2, padx=10, pady=10, sticky="nsew")
        self.card_line.grid_columnconfigure(0, weight=1)

    def refresh_charts(self):
        if not session.current_user:
            return
            
        user_id = session.current_user['id']
        txns = self.db.get_transactions(user_id)
        
        is_dark = True # Configurable if we hook into system setting switcher later

        # --- 1. Render Bar Chart ---
        for child in self.card_bar.winfo_children():
            child.destroy()
            
        fig_bar = ChartGenerator.generate_monthly_comparison(txns, is_dark)
        canvas_bar = FigureCanvasTkAgg(fig_bar, master=self.card_bar)
        canvas_bar.draw()
        canvas_bar.get_tk_widget().pack(fill="both", expand=True, padx=15, pady=15)
        
        # --- 2. Render Pie Chart ---
        for child in self.card_pie.winfo_children():
            child.destroy()
            
        fig_pie = ChartGenerator.generate_category_pie(txns, is_dark)
        canvas_pie = FigureCanvasTkAgg(fig_pie, master=self.card_pie)
        canvas_pie.draw()
        canvas_pie.get_tk_widget().pack(fill="both", expand=True, padx=15, pady=15)
        
        # --- 3. Render Line Chart ---
        for child in self.card_line.winfo_children():
            child.destroy()
            
        fig_line = ChartGenerator.generate_spending_trend(txns, is_dark)
        canvas_line = FigureCanvasTkAgg(fig_line, master=self.card_line)
        canvas_line.draw()
        canvas_line.get_tk_widget().pack(fill="both", expand=True, padx=15, pady=15)
