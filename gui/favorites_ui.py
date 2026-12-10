import tkinter as tk
from tkinter import ttk, messagebox

from backend.favorites_manager import (
    toggle_favorite,
    get_favorite_documents,
    get_recently_accessed_documents,
    clear_recent_history,
)
from backend.file_operations import open_document_file, open_containing_folder
from backend.document_manager import format_file_size


class FavoritesRecentView(tk.Frame):
    """Dedicated screen displaying Favorite Documents and Recently Accessed Documents."""

    def __init__(self, parent):
        super().__init__(parent, bg="#F4F6F9")
        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        # PAGE HEADER
        header_row = tk.Frame(self, bg="#F4F6F9")
        header_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            header_row,
            text="Favorites & Recently Accessed",
            font=("Arial", 18, "bold"),
            bg="#F4F6F9",
            fg="#263B5A",
        ).pack(side="left")

        tk.Button(
            header_row,
            text="Refresh Lists",
            font=("Arial", 10, "bold"),
            bg="#8E44AD",
            fg="white",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self.refresh_all,
        ).pack(side="right")

        # ==================================================
        # TOP SECTION: FAVORITE DOCUMENTS
        # ==================================================
        fav_frame = tk.LabelFrame(
            self,
            text="★ Favorite Documents (Double-click to open file)",
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#D35400",
            padx=10,
            pady=8,
        )
        fav_frame.pack(fill="both", expand=True, padx=20, pady=(4, 8))

        fav_btn_bar = tk.Frame(fav_frame, bg="white")
        fav_btn_bar.pack(fill="x", pady=(0, 6))

        tk.Button(
            fav_btn_bar,
            text="Open File",
            bg="#1F618D",
            fg="white",
            font=("Arial", 9, "bold"),
            width=12,
            cursor="hand2",
            command=lambda: self._open_selected(self.fav_tree),
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            fav_btn_bar,
            text="Open Folder",
            bg="#2E4053",
            fg="white",
            font=("Arial", 9, "bold"),
            width=12,
            cursor="hand2",
            command=lambda: self._open_folder_selected(self.fav_tree),
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            fav_btn_bar,
            text="Remove from Favorites",
            bg="#C0392B",
            fg="white",
            font=("Arial", 9, "bold"),
            width=20,
            cursor="hand2",
            command=self.handle_unfavorite,
        ).pack(side="left")

        fav_table_box = tk.Frame(fav_frame, bg="white")
        fav_table_box.pack(fill="both", expand=True)

        fav_cols = ("ID", "File Name", "Type", "Size", "Category", "Location")
        self.fav_tree = ttk.Treeview(fav_table_box, columns=fav_cols, show="headings", height=6)

        fav_widths = {
            "ID": 45,
            "File Name": 200,
            "Type": 65,
            "Size": 85,
            "Category": 115,
            "Location": 310,
        }
        for col in fav_cols:
            self.fav_tree.heading(col, text=col)
            anchor = "center" if col in ("ID", "Type") else ("e" if col == "Size" else "w")
            self.fav_tree.column(col, width=fav_widths[col], anchor=anchor)

        fav_scroll = ttk.Scrollbar(fav_table_box, orient="vertical", command=self.fav_tree.yview)
        self.fav_tree.configure(yscrollcommand=fav_scroll.set)
        self.fav_tree.pack(side="left", fill="both", expand=True)
        fav_scroll.pack(side="right", fill="y")

        self.fav_tree.bind("<Double-1>", lambda e: self._open_selected(self.fav_tree))

        # ==================================================
        # BOTTOM SECTION: RECENTLY ACCESSED DOCUMENTS
        # ==================================================
        recent_frame = tk.LabelFrame(
            self,
            text="Recently Accessed Documents (Double-click to open file)",
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#263B5A",
            padx=10,
            pady=8,
        )
        recent_frame.pack(fill="both", expand=True, padx=20, pady=(4, 16))

        rec_btn_bar = tk.Frame(recent_frame, bg="white")
        rec_btn_bar.pack(fill="x", pady=(0, 6))

        tk.Button(
            rec_btn_bar,
            text="Open File",
            bg="#1F618D",
            fg="white",
            font=("Arial", 9, "bold"),
            width=12,
            cursor="hand2",
            command=lambda: self._open_selected(self.recent_tree),
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            rec_btn_bar,
            text="Toggle Favorite",
            bg="#D35400",
            fg="white",
            font=("Arial", 9, "bold"),
            width=15,
            cursor="hand2",
            command=self.handle_toggle_from_recent,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            rec_btn_bar,
            text="Clear Recent History",
            bg="#7F8C8D",
            fg="white",
            font=("Arial", 9, "bold"),
            width=18,
            cursor="hand2",
            command=self.handle_clear_recent,
        ).pack(side="right")

        rec_table_box = tk.Frame(recent_frame, bg="white")
        rec_table_box.pack(fill="both", expand=True)

        rec_cols = ("ID", "Fav", "File Name", "Type", "Category", "Last Accessed", "Location")
        self.recent_tree = ttk.Treeview(rec_table_box, columns=rec_cols, show="headings", height=6)

        rec_widths = {
            "ID": 45,
            "Fav": 45,
            "File Name": 190,
            "Type": 60,
            "Category": 110,
            "Last Accessed": 145,
            "Location": 265,
        }
        for col in rec_cols:
            self.recent_tree.heading(col, text=col)
            anchor = "center" if col in ("ID", "Fav", "Type") else "w"
            self.recent_tree.column(col, width=rec_widths[col], anchor=anchor)

        rec_scroll = ttk.Scrollbar(rec_table_box, orient="vertical", command=self.recent_tree.yview)
        self.recent_tree.configure(yscrollcommand=rec_scroll.set)
        self.recent_tree.pack(side="left", fill="both", expand=True)
        rec_scroll.pack(side="right", fill="y")

        self.recent_tree.bind("<Double-1>", lambda e: self._open_selected(self.recent_tree))

    def refresh_all(self):
        # Load Favorites
        for item in self.fav_tree.get_children():
            self.fav_tree.delete(item)

        for doc in get_favorite_documents():
            self.fav_tree.insert(
                "",
                tk.END,
                values=(
                    doc["document_id"],
                    doc["file_name"],
                    doc["file_type"],
                    format_file_size(doc["file_size"]),
                    doc["category"],
                    doc["file_path"],
                ),
            )

        # Load Recently Accessed
        for item in self.recent_tree.get_children():
            self.recent_tree.delete(item)

        for doc in get_recently_accessed_documents():
            fav_mark = "★" if doc["is_favorite"] else "-"
            self.recent_tree.insert(
                "",
                tk.END,
                values=(
                    doc["document_id"],
                    fav_mark,
                    doc["file_name"],
                    doc["file_type"],
                    doc["category"],
                    doc["last_accessed"],
                    doc["file_path"],
                ),
            )

    def _get_selected_doc_id(self, tree_widget):
        selected = tree_widget.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Please select a document first.")
            return None
        values = tree_widget.item(selected[0], "values")
        return int(values[0])

    def _open_selected(self, tree_widget):
        doc_id = self._get_selected_doc_id(tree_widget)
        if doc_id is None:
            return
        success, msg = open_document_file(doc_id)
        if success:
            self.refresh_all()
        else:
            messagebox.showerror("Open File Error", msg)

    def _open_folder_selected(self, tree_widget):
        doc_id = self._get_selected_doc_id(tree_widget)
        if doc_id is None:
            return
        success, msg = open_containing_folder(doc_id)
        if not success:
            messagebox.showerror("Open Folder Error", msg)

    def handle_unfavorite(self):
        doc_id = self._get_selected_doc_id(self.fav_tree)
        if doc_id is None:
            return
        success, _, msg = toggle_favorite(doc_id)
        if success:
            messagebox.showinfo("Favorites Updated", msg)
            self.refresh_all()
        else:
            messagebox.showerror("Error", msg)

    def handle_toggle_from_recent(self):
        doc_id = self._get_selected_doc_id(self.recent_tree)
        if doc_id is None:
            return
        success, _, msg = toggle_favorite(doc_id)
        if success:
            messagebox.showinfo("Favorites Updated", msg)
            self.refresh_all()
        else:
            messagebox.showerror("Error", msg)

    def handle_clear_recent(self):
        if not messagebox.askyesno(
            "Confirm Clear",
            "Clear the Recently Accessed history list?\n(Your actual documents will NOT be deleted.)",
        ):
            return
        success, msg = clear_recent_history()
        if success:
            messagebox.showinfo("Cleared", msg)
            self.refresh_all()
        else:
            messagebox.showerror("Error", msg)