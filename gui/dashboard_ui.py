import tkinter as tk
from tkinter import ttk
from backend.dashboard_manager import get_dashboard_data


class DashboardFrame(tk.Frame):
    """
    Dashboard screen displaying summary statistic cards, file type counts,
    recently added/accessed documents, and quick navigation buttons.
    """

    def __init__(self, parent, navigate_callback):
        super().__init__(parent, bg="#F4F6F9")
        self.navigate = navigate_callback

        self.build_ui()
        self.refresh_dashboard()

    def build_ui(self):
        # HEADER + QUICK NAVIGATION BAR
        header_row = tk.Frame(self, bg="#F4F6F9")
        header_row.pack(fill="x", padx=20, pady=(18, 10))

        tk.Label(
            header_row,
            text="Dashboard Overview",
            font=("Arial", 18, "bold"),
            bg="#F4F6F9",
            fg="#263B5A",
        ).pack(side="left")

        btn_bar = tk.Frame(header_row, bg="#F4F6F9")
        btn_bar.pack(side="right")

        tk.Button(
            btn_bar,
            text="+ Manage Documents",
            font=("Arial", 10, "bold"),
            bg="#2E8B57",
            fg="white",
            padx=12,
            pady=5,
            cursor="hand2",
            command=lambda: self.navigate("documents"),
        ).pack(side="left", padx=5)

        tk.Button(
            btn_bar,
            text="Manage Categories",
            font=("Arial", 10, "bold"),
            bg="#2874A6",
            fg="white",
            padx=12,
            pady=5,
            cursor="hand2",
            command=lambda: self.navigate("categories"),
        ).pack(side="left", padx=5)

        tk.Button(
            btn_bar,
            text="Refresh",
            font=("Arial", 10, "bold"),
            bg="#7F8C8D",
            fg="white",
            padx=12,
            pady=5,
            cursor="hand2",
            command=self.refresh_dashboard,
        ).pack(side="left", padx=(5, 0))

        # STATISTIC CARDS ROW
        cards_frame = tk.Frame(self, bg="#F4F6F9")
        cards_frame.pack(fill="x", padx=20, pady=10)
        cards_frame.columnconfigure(0, weight=1)
        cards_frame.columnconfigure(1, weight=1)
        cards_frame.columnconfigure(2, weight=1)

        self.total_docs_var = tk.StringVar(value="0")
        self.total_cats_var = tk.StringVar(value="0")
        self.total_favs_var = tk.StringVar(value="0")

        self._create_stat_card(
            cards_frame,
            col=0,
            title="Total Documents",
            value_var=self.total_docs_var,
            accent_color="#2874A6",
        )
        self._create_stat_card(
            cards_frame,
            col=1,
            title="Total Categories",
            value_var=self.total_cats_var,
            accent_color="#2E8B57",
        )
        self._create_stat_card(
            cards_frame,
            col=2,
            title="Favorite Documents",
            value_var=self.total_favs_var,
            accent_color="#D35400",
        )

        # MIDDLE SECTION: COUNTS BY FILE TYPE + RECENTLY ADDED
        middle_frame = tk.Frame(self, bg="#F4F6F9")
        middle_frame.pack(fill="both", expand=True, padx=20, pady=8)
        middle_frame.columnconfigure(0, weight=1)
        middle_frame.columnconfigure(1, weight=2)
        middle_frame.rowconfigure(0, weight=1)

        # Left Box: Counts by File Type
        type_frame = tk.LabelFrame(
            middle_frame,
            text="Documents by File Type",
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#263B5A",
            padx=10,
            pady=10,
        )
        type_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        self.type_tree = ttk.Treeview(
            type_frame,
            columns=("Type", "Count"),
            show="headings",
            height=7,
        )
        self.type_tree.heading("Type", text="File Type")
        self.type_tree.heading("Count", text="Count")
        self.type_tree.column("Type", width=120, anchor="w")
        self.type_tree.column("Count", width=80, anchor="center")
        self.type_tree.pack(fill="both", expand=True)

        # Right Box: Recently Added Documents
        added_frame = tk.LabelFrame(
            middle_frame,
            text="Recently Added Documents",
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#263B5A",
            padx=10,
            pady=10,
        )
        added_frame.grid(row=0, column=1, sticky="nsew")

        self.added_tree = ttk.Treeview(
            added_frame,
            columns=("File Name", "Type", "Category", "Date Added"),
            show="headings",
            height=7,
        )
        self.added_tree.heading("File Name", text="File Name")
        self.added_tree.heading("Type", text="Type")
        self.added_tree.heading("Category", text="Category")
        self.added_tree.heading("Date Added", text="Date Added")

        self.added_tree.column("File Name", width=180)
        self.added_tree.column("Type", width=70, anchor="center")
        self.added_tree.column("Category", width=110)
        self.added_tree.column("Date Added", width=140)
        self.added_tree.pack(fill="both", expand=True)

        # BOTTOM SECTION: RECENTLY ACCESSED DOCUMENTS
        accessed_frame = tk.LabelFrame(
            self,
            text="Recently Accessed Documents",
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#263B5A",
            padx=10,
            pady=10,
        )
        accessed_frame.pack(fill="both", expand=True, padx=20, pady=(5, 18))

        self.accessed_tree = ttk.Treeview(
            accessed_frame,
            columns=("File Name", "Type", "Category", "Last Accessed"),
            show="headings",
            height=5,
        )
        self.accessed_tree.heading("File Name", text="File Name")
        self.accessed_tree.heading("Type", text="Type")
        self.accessed_tree.heading("Category", text="Category")
        self.accessed_tree.heading("Last Accessed", text="Last Accessed")

        self.accessed_tree.column("File Name", width=240)
        self.accessed_tree.column("Type", width=90, anchor="center")
        self.accessed_tree.column("Category", width=150)
        self.accessed_tree.column("Last Accessed", width=180)
        self.accessed_tree.pack(fill="both", expand=True)

    def _create_stat_card(self, parent, col, title, value_var, accent_color):
        card = tk.Frame(
            parent,
            bg="white",
            bd=1,
            relief="solid",
            padx=18,
            pady=14,
        )
        padx = (0, 10) if col < 2 else (0, 0)
        card.grid(row=0, column=col, sticky="ew", padx=padx)

        tk.Label(
            card,
            text=title,
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#5D6D7E",
        ).pack(anchor="w")

        tk.Label(
            card,
            textvariable=value_var,
            font=("Arial", 22, "bold"),
            bg="white",
            fg=accent_color,
        ).pack(anchor="w", pady=(4, 0))

    def refresh_dashboard(self):
        stats = get_dashboard_data()

        self.total_docs_var.set(str(stats["total_documents"]))
        self.total_cats_var.set(str(stats["total_categories"]))
        self.total_favs_var.set(str(stats["total_favorites"]))

        # Populate File Type table
        for item in self.type_tree.get_children():
            self.type_tree.delete(item)
        for row in stats["by_file_type"]:
            self.type_tree.insert("", tk.END, values=(row["file_type"], row["doc_count"]))

        # Populate Recently Added table
        for item in self.added_tree.get_children():
            self.added_tree.delete(item)
        for doc in stats["recently_added"]:
            self.added_tree.insert(
                "",
                tk.END,
                values=(
                    doc["file_name"],
                    doc["file_type"],
                    doc["category"],
                    doc["date_added"],
                ),
            )

        # Populate Recently Accessed table
        for item in self.accessed_tree.get_children():
            self.accessed_tree.delete(item)
        if not stats["recently_accessed"]:
            self.accessed_tree.insert(
                "",
                tk.END,
                values=("No documents opened yet", "-", "-", "-"),
            )
        else:
            for doc in stats["recently_accessed"]:
                self.accessed_tree.insert(
                    "",
                    tk.END,
                    values=(
                        doc["file_name"],
                        doc["file_type"],
                        doc["category"],
                        doc["last_accessed"],
                    ),
                )