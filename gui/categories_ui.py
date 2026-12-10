import os
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

from backend.category_manager import (
    get_all_categories,
    create_category,
    rename_category,
    delete_category,
    get_documents_by_category,
    move_document_to_category,
)


class CategoriesView(tk.Frame):
    """
    Category & Folder Management screen:
    - Left side: Create, rename, delete categories & open category folders
    - Right side: View documents in selected category & move documents between categories
    """

    def __init__(self, parent):
        super().__init__(parent, bg="#F4F6F9")
        self.selected_category_id = None
        self.selected_category_name = None
        self.selected_category_path = None
        self.all_category_names = []

        self.build_ui()
        self.load_categories()

    def build_ui(self):
        # PAGE HEADER
        header = tk.Label(
            self,
            text="Category & Folder Management",
            font=("Arial", 18, "bold"),
            bg="#F4F6F9",
            fg="#263B5A",
            anchor="w",
        )
        header.pack(fill="x", padx=20, pady=(18, 10))

        # SPLIT CONTAINER
        main_split = tk.Frame(self, bg="#F4F6F9")
        main_split.pack(fill="both", expand=True, padx=20, pady=(0, 18))
        main_split.columnconfigure(0, weight=1)
        main_split.columnconfigure(1, weight=2)
        main_split.rowconfigure(0, weight=1)

        # ==================================================
        # LEFT PANEL: CATEGORIES LIST & CONTROLS
        # ==================================================
        left_panel = tk.LabelFrame(
            main_split,
            text="Categories",
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#263B5A",
            padx=12,
            pady=12,
        )
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        # Category Name Input
        form_row = tk.Frame(left_panel, bg="white")
        form_row.pack(fill="x", pady=(0, 8))

        tk.Label(
            form_row,
            text="Category Name:",
            font=("Arial", 10, "bold"),
            bg="white",
        ).pack(anchor="w")

        self.cat_name_entry = tk.Entry(form_row, font=("Arial", 10))
        self.cat_name_entry.pack(fill="x", pady=(4, 0))

        # CRUD Buttons
        btn_row = tk.Frame(left_panel, bg="white")
        btn_row.pack(fill="x", pady=(4, 10))

        tk.Button(
            btn_row,
            text="Create",
            bg="#2E8B57",
            fg="white",
            font=("Arial", 9, "bold"),
            width=9,
            cursor="hand2",
            command=self.handle_create,
        ).pack(side="left", padx=(0, 5))

        tk.Button(
            btn_row,
            text="Rename",
            bg="#2874A6",
            fg="white",
            font=("Arial", 9, "bold"),
            width=9,
            cursor="hand2",
            command=self.handle_rename,
        ).pack(side="left", padx=5)

        tk.Button(
            btn_row,
            text="Delete",
            bg="#C0392B",
            fg="white",
            font=("Arial", 9, "bold"),
            width=9,
            cursor="hand2",
            command=self.handle_delete,
        ).pack(side="left", padx=(5, 0))

        # Categories Treeview
        cat_table_frame = tk.Frame(left_panel, bg="white")
        cat_table_frame.pack(fill="both", expand=True)

        self.cat_tree = ttk.Treeview(
            cat_table_frame,
            columns=("ID", "Category", "Docs"),
            show="headings",
            height=12,
        )
        self.cat_tree.heading("ID", text="ID")
        self.cat_tree.heading("Category", text="Category Name")
        self.cat_tree.heading("Docs", text="Docs")

        self.cat_tree.column("ID", width=40, anchor="center")
        self.cat_tree.column("Category", width=155, anchor="w")
        self.cat_tree.column("Docs", width=55, anchor="center")

        cat_scroll = ttk.Scrollbar(
            cat_table_frame,
            orient="vertical",
            command=self.cat_tree.yview,
        )
        self.cat_tree.configure(yscrollcommand=cat_scroll.set)

        self.cat_tree.pack(side="left", fill="both", expand=True)
        cat_scroll.pack(side="right", fill="y")

        self.cat_tree.bind("<<TreeviewSelect>>", self.on_category_select)

        # Open Folder Button
        tk.Button(
            left_panel,
            text="Open Category Folder in Explorer",
            bg="#34495E",
            fg="white",
            font=("Arial", 10, "bold"),
            pady=6,
            cursor="hand2",
            command=self.open_selected_folder,
        ).pack(fill="x", pady=(10, 0))

        # ==================================================
        # RIGHT PANEL: DOCUMENTS IN SELECTED CATEGORY
        # ==================================================
        right_panel = tk.LabelFrame(
            main_split,
            text="Category Documents & Reassignment",
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#263B5A",
            padx=12,
            pady=12,
        )
        right_panel.grid(row=0, column=1, sticky="nsew")

        self.selected_info_label = tk.Label(
            right_panel,
            text="Select a category on the left to view its documents.",
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#5D6D7E",
            anchor="w",
        )
        self.selected_info_label.pack(fill="x", pady=(0, 8))

        # Move Document Bar
        move_bar = tk.Frame(right_panel, bg="#EBF2F7", padx=10, pady=8)
        move_bar.pack(fill="x", pady=(0, 10))

        tk.Label(
            move_bar,
            text="Move Selected Document To:",
            font=("Arial", 10, "bold"),
            bg="#EBF2F7",
            fg="#263B5A",
        ).pack(side="left")

        self.target_cat_combo = ttk.Combobox(
            move_bar,
            state="readonly",
            width=22,
            font=("Arial", 10),
        )
        self.target_cat_combo.pack(side="left", padx=10)

        tk.Button(
            move_bar,
            text="Move Document",
            bg="#2E8B57",
            fg="white",
            font=("Arial", 9, "bold"),
            padx=12,
            cursor="hand2",
            command=self.handle_move_document,
        ).pack(side="left")

        # Documents Treeview
        doc_table_frame = tk.Frame(right_panel, bg="white")
        doc_table_frame.pack(fill="both", expand=True)

        self.doc_tree = ttk.Treeview(
            doc_table_frame,
            columns=("ID", "File Name", "Type", "Size", "Date Added"),
            show="headings",
        )
        self.doc_tree.heading("ID", text="ID")
        self.doc_tree.heading("File Name", text="File Name")
        self.doc_tree.heading("Type", text="Type")
        self.doc_tree.heading("Size", text="Size (Bytes)")
        self.doc_tree.heading("Date Added", text="Date Added")

        self.doc_tree.column("ID", width=45, anchor="center")
        self.doc_tree.column("File Name", width=210, anchor="w")
        self.doc_tree.column("Type", width=65, anchor="center")
        self.doc_tree.column("Size", width=95, anchor="e")
        self.doc_tree.column("Date Added", width=135, anchor="center")

        doc_scroll = ttk.Scrollbar(
            doc_table_frame,
            orient="vertical",
            command=self.doc_tree.yview,
        )
        self.doc_tree.configure(yscrollcommand=doc_scroll.set)

        self.doc_tree.pack(side="left", fill="both", expand=True)
        doc_scroll.pack(side="right", fill="y")

    def load_categories(self):
        for item in self.cat_tree.get_children():
            self.cat_tree.delete(item)

        categories = get_all_categories()
        self.category_map = {}
        self.all_category_names = []

        for cat in categories:
            cid = cat["category_id"]
            cname = cat["category_name"]
            self.category_map[cid] = cat
            self.all_category_names.append(cname)

            self.cat_tree.insert(
                "",
                tk.END,
                values=(cid, cname, cat["doc_count"]),
            )

        self.target_cat_combo["values"] = self.all_category_names
        if self.all_category_names:
            self.target_cat_combo.current(0)

    def on_category_select(self, event):
        selected = self.cat_tree.selection()
        if not selected:
            return

        values = self.cat_tree.item(selected[0], "values")
        cid = int(values[0])
        cat = self.category_map.get(cid)
        if not cat:
            return

        self.selected_category_id = cid
        self.selected_category_name = cat["category_name"]
        self.selected_category_path = cat["folder_path"]

        self.cat_name_entry.delete(0, tk.END)
        self.cat_name_entry.insert(0, self.selected_category_name)

        self.selected_info_label.config(
            text=f"Category: {self.selected_category_name}   |   Folder: {self.selected_category_path}"
        )

        self.load_category_documents(self.selected_category_name)

    def load_category_documents(self, category_name):
        for item in self.doc_tree.get_children():
            self.doc_tree.delete(item)

        docs = get_documents_by_category(category_name)
        for doc in docs:
            self.doc_tree.insert(
                "",
                tk.END,
                values=(
                    doc["document_id"],
                    doc["file_name"],
                    doc["file_type"],
                    doc["file_size"],
                    doc["date_added"],
                ),
            )

    def handle_create(self):
        name = self.cat_name_entry.get().strip()
        success, msg = create_category(name)
        if success:
            messagebox.showinfo("Category Created", msg)
            self.cat_name_entry.delete(0, tk.END)
            self.load_categories()
        else:
            messagebox.showwarning("Create Category", msg)

    def handle_rename(self):
        if self.selected_category_id is None:
            messagebox.showwarning("Selection Required", "Please select a category to rename.")
            return

        new_name = self.cat_name_entry.get().strip()
        success, msg = rename_category(self.selected_category_id, new_name)
        if success:
            messagebox.showinfo("Category Renamed", msg)
            self.selected_category_id = None
            self.load_categories()
        else:
            messagebox.showwarning("Rename Category", msg)

    def handle_delete(self):
        if self.selected_category_id is None:
            messagebox.showwarning("Selection Required", "Please select a category to delete.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Delete category '{self.selected_category_name}'?\n"
            "Any documents inside it will be moved to 'Others'.",
        )
        if not confirm:
            return

        success, msg = delete_category(self.selected_category_id)
        if success:
            messagebox.showinfo("Category Deleted", msg)
            self.selected_category_id = None
            self.cat_name_entry.delete(0, tk.END)
            self.load_categories()
            for item in self.doc_tree.get_children():
                self.doc_tree.delete(item)
        else:
            messagebox.showwarning("Delete Category", msg)

    def open_selected_folder(self):
        if not self.selected_category_path:
            messagebox.showwarning("Selection Required", "Please select a category first.")
            return

        folder = Path(self.selected_category_path)
        folder.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(folder))
        except OSError as e:
            messagebox.showerror("Folder Error", f"Could not open folder: {e}")

    def handle_move_document(self):
        selected_doc = self.doc_tree.selection()
        if not selected_doc:
            messagebox.showwarning(
                "Selection Required",
                "Please select a document from the table on the right to move.",
            )
            return

        target_cat = self.target_cat_combo.get().strip()
        if not target_cat:
            messagebox.showwarning("Target Required", "Please choose a target category.")
            return

        doc_values = self.doc_tree.item(selected_doc[0], "values")
        doc_id = int(doc_values[0])

        success, msg = move_document_to_category(doc_id, target_cat)
        if success:
            messagebox.showinfo("Document Moved", msg)
            self.load_categories()
            if self.selected_category_name:
                self.load_category_documents(self.selected_category_name)
        else:
            messagebox.showwarning("Move Failed", msg)