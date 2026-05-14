import customtkinter as ctk
import os
import sys

# Configure environment paths if run externally
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.db_manager import DatabaseManager
from auth.auth_manager import AuthManager
from utils.config import APP_NAME, session, BASE_DIR
from gui.auth_view import AuthFrame
from gui.app_frame import MainApplicationFrame

class SmartSpendApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # App Window Configuration
        self.title(APP_NAME)
        self.geometry("1100x700")
        self.minsize(950, 650)
        
        # Set Default Theme Appearance
        ctk.set_appearance_mode("Light")
        ctk.set_default_color_theme("dark-blue")
        
        # Load dependencies
        self.db_manager = DatabaseManager()
        self.auth_manager = AuthManager(self.db_manager)
        
        # Main Container Grid Layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Display landing screen
        self.current_view = None
        self.show_auth_screen()

    def show_auth_screen(self):
        """Clears window and renders authenticaton view."""
        if self.current_view:
            self.current_view.destroy()
            
        session.current_user = None # clear session
        
        self.current_view = AuthFrame(
            self, 
            auth_manager=self.auth_manager,
            on_auth_success=self.on_login_success,
            fg_color="transparent"
        )
        self.current_view.grid(row=0, column=0, sticky="nsew")

    def on_login_success(self, user_details):
        """Callback handling session saving and viewport transition."""
        session.current_user = user_details
        self.show_main_application()

    def show_main_application(self):
        """Transitions the view from authentication onto functional app dashboard."""
        if self.current_view:
            self.current_view.destroy()
            
        self.current_view = MainApplicationFrame(
            self, 
            db_manager=self.db_manager,
            on_logout=self.show_auth_screen,
            fg_color="transparent"
        )
        self.current_view.grid(row=0, column=0, sticky="nsew")

if __name__ == "__main__":
    # Run CTk loop
    app = SmartSpendApp()
    app.mainloop()
