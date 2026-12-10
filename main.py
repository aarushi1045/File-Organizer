import tkinter as tk
from tkinter import messagebox

from backend.database import setup_database
from gui.dashboard_ui import DashboardFrame
from gui.documents_ui import DocumentsView
from gui.categories_ui import CategoriesView
from gui.favorites_ui import FavoritesRecentView
from gui.logs_ui import ActivityLogsView
from config import APP_NAME


class FileOrganizerApp:
    """Main Application Shell with Top Banner, Left Sidebar, and Content Area."""

    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1120x700")
        self.root.configure(bg="#F4F6F9")

        self.active_page = None
        self.nav_buttons = {}

        self.build_shell()
        self.navigate_to("dashboard")

    def build_shell(self):
        top_bar = tk.Frame(self.root, bg="#1F3047", height=58)
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)

        tk.Label(
            top_bar,
            text="FILE ORGANIZER & DOCUMENT MANAGEMENT SYSTEM",
            font=("Arial", 15, "bold"),
            bg="#1F3047",
            fg="white",
            padx=20,
        ).pack(side="left", pady=14)

        body = tk.Frame(self.root, bg="#F4F6F9")
        body.pack(fill="both", expand=True)

        sidebar = tk.Frame(body, bg="#263B5A", width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="NAVIGATION",
            font=("Arial", 9, "bold"),
            bg="#263B5A",
            fg="#95A5A6",
            anchor="w",
            padx=18,
            pady=14,
        ).pack(fill="x")

        nav_items = [
            ("dashboard", "Dashboard"),
            ("documents", "Documents"),
            ("categories", "Categories"),
            ("favorites", "Favorites & Recent"),
            ("logs", "Activity Logs"),
        ]

        for key, label in nav_items:
            btn = tk.Button(
                sidebar,
                text=f"  {label}",
                font=("Arial", 11, "bold"),
                bg="#263B5A",
                fg="white",
                activebackground="#34495E",
                activeforeground="white",
                bd=0,
                anchor="w",
                padx=18,
                pady=11,
                cursor="hand2",
                command=lambda k=key: self.navigate_to(k),
            )
            btn.pack(fill="x", pady=1)
            self.nav_buttons[key] = btn

        self.content_area = tk.Frame(body, bg="#F4F6F9")
        self.content_area.pack(side="left", fill="both", expand=True)

        self.status_bar = tk.Label(
            self.root,
            text="Ready",
            anchor="w",
            bg="#1F3047",
            fg="#DCE6F1",
            font=("Arial", 9),
            padx=15,
            pady=6,
        )
        self.status_bar.pack(fill="x")

    def navigate_to(self, page_key):
        for key, btn in self.nav_buttons.items():
            if key == page_key:
                btn.configure(bg="#2E8B57")
            else:
                btn.configure(bg="#263B5A")

        if self.active_page is not None:
            self.active_page.destroy()

        if page_key == "dashboard":
            self.active_page = DashboardFrame(
                self.content_area,
                navigate_callback=self.navigate_to,
            )
        elif page_key == "documents":
            self.active_page = DocumentsView(self.content_area)
        elif page_key == "categories":
            self.active_page = CategoriesView(self.content_area)
        elif page_key == "favorites":
            self.active_page = FavoritesRecentView(self.content_area)
        elif page_key == "logs":
            self.active_page = ActivityLogsView(self.content_area)

        self.active_page.pack(fill="both", expand=True)
        self.status_bar.config(text=f"Current View: {page_key.capitalize()}")


if __name__ == "__main__":
    if not setup_database():
        messagebox.showerror(
            "Database Error",
            "Could not connect to MySQL. Check config.py / FO_DB_PASSWORD and ensure MySQL is running.",
        )
    else:
        root = tk.Tk()
        app = FileOrganizerApp(root)
        root.mainloop()