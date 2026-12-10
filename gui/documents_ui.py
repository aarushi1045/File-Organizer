import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from backend.document_manager import (
    add_document,
    modify_document,
    remove_document,
    get_category_names,
    get_distinct_file_types,
    get_document_by_id,
    search_documents,
    format_file_size,
)
from backend.file_operations import (
    open_document_file,
    open_containing_folder,
    copy_document_to_folder,
    move_document_to_folder,
    auto_organize_documents,
)
from backend.favorites_manager import toggle_favorite
from backend.database import get_all_documents
from gui.dialogs import DocumentDetailsDialog


class DocumentsView(tk.Frame):
    """Document Management view with CRUD, Search/Filter, File Ops, Favorites & Auto-Organize."""

    def __init__(self, parent):
        super().__init__(parent, bg="#F4F6F9")
        self.selected_document_id = None
        self.create_gui()
        self.refresh_dropdowns()
        self.load_documents()

    def create_gui(self):
        # PAGE HEADER
        header = tk.Label(
            self,
            text="Document Management",
            font=("Arial", 18, "bold"),
            bg="#F4F6F9",
            fg="#263B5A",
            anchor="w",
        )
        header.pack(fill="x", padx=20, pady=(12, 4))

        # 1. INPUT FORM FRAME
        input_frame = tk.LabelFrame(
            self,
            text="Document Details & Metadata",
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#263B5A",
            padx=12,
            pady=8,
        )
        input_frame.pack(fill="x", padx=20, pady=3)
        input_frame.columnconfigure(1, weight=1)
        input_frame.columnconfigure(3, weight=1)

        tk.Label(input_frame, text="File Path:", font=("Arial", 9), bg="white").grid(
            row=0, column=0, sticky="w", pady=3
        )
        self.path_entry = tk.Entry(input_frame, font=("Arial", 9))
        self.path_entry.grid(row=0, column=1, columnspan=2, sticky="ew", padx=8, pady=3)

        tk.Button(
            input_frame,
            text="Browse File",
            command=self.browse_file,
            bg="#DCE6F1",
            font=("Arial", 9, "bold"),
            padx=10,
            cursor="hand2",
        ).grid(row=0, column=3, sticky="w", padx=5, pady=3)

        tk.Label(input_frame, text="Display Name:", font=("Arial", 9), bg="white").grid(
            row=1, column=0, sticky="w", pady=3
        )
        self.name_entry = tk.Entry(input_frame, font=("Arial", 9))
        self.name_entry.grid(row=1, column=1, sticky="ew", padx=8, pady=3)

        tk.Label(input_frame, text="Category:", font=("Arial", 9), bg="white").grid(
            row=1, column=2, sticky="w", padx=(10, 0), pady=3
        )
        self.category_combo = ttk.Combobox(input_frame, state="readonly", font=("Arial", 9))
        self.category_combo.grid(row=1, column=3, sticky="ew", padx=8, pady=3)

        tk.Label(input_frame, text="Description:", font=("Arial", 9), bg="white").grid(
            row=2, column=0, sticky="w", pady=3
        )
        self.desc_entry = tk.Entry(input_frame, font=("Arial", 9))
        self.desc_entry.grid(row=2, column=1, sticky="ew", padx=8, pady=3)

        tk.Label(input_frame, text="Tags (comma-sep):", font=("Arial", 9), bg="white").grid(
            row=2, column=2, sticky="w", padx=(10, 0), pady=3
        )
        self.tags_entry = tk.Entry(input_frame, font=("Arial", 9))
        self.tags_entry.grid(row=2, column=3, sticky="ew", padx=8, pady=3)

        # 2. CRUD & FILE OPERATIONS TOOLBAR
        actions_container = tk.Frame(self, bg="#F4F6F9")
        actions_container.pack(fill="x", padx=20, pady=4)

        crud_row = tk.Frame(actions_container, bg="#F4F6F9")
        crud_row.pack(fill="x", pady=2)

        crud_buttons = [
            ("Add Document", self.add_file, "#2E8B57", 14),
            ("Update Document", self.update_file, "#2874A6", 15),
            ("View Details", self.view_details, "#34495E", 12),
            ("Delete Document", self.delete_file, "#C0392B", 15),
            ("Clear Fields", self.clear_fields, "#7F8C8D", 11),
            ("Refresh", self.refresh_all, "#8E44AD", 9),
        ]
        for text, cmd, color, width in crud_buttons:
            tk.Button(
                crud_row,
                text=text,
                width=width,
                command=cmd,
                bg=color,
                fg="white",
                font=("Arial", 9, "bold"),
                pady=3,
                cursor="hand2",
            ).pack(side="left", padx=(0, 5))

        file_ops_row = tk.Frame(actions_container, bg="#F4F6F9")
        file_ops_row.pack(fill="x", pady=(3, 0))

        tk.Label(
            file_ops_row,
            text="File Operations:",
            font=("Arial", 9, "bold"),
            bg="#F4F6F9",
            fg="#263B5A",
        ).pack(side="left", padx=(0, 8))

        ops_buttons = [
            ("Open File", self.handle_open_file, "#1F618D", 11),
            ("Open Folder", self.handle_open_folder, "#2E4053", 12),
            ("Copy To...", self.handle_copy_to, "#117A65", 11),
            ("Move To...", self.handle_move_to, "#B9770E", 11),
            ("Toggle Favorite", self.handle_toggle_favorite, "#D35400", 14),
        ]
        for text, cmd, color, width in ops_buttons:
            tk.Button(
                file_ops_row,
                text=text,
                width=width,
                command=cmd,
                bg=color,
                fg="white",
                font=("Arial", 9, "bold"),
                pady=2,
                cursor="hand2",
            ).pack(side="left", padx=(0, 5))

        self.auto_org_btn = tk.Button(
            file_ops_row,
            text="Auto-Organize Files by Type",
            command=self.handle_auto_organize,
            bg="#6C3483",
            fg="white",
            font=("Arial", 9, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
        )
        self.auto_org_btn.pack(side="right")

        # 3. SEARCH & FILTER BAR
        search_frame = tk.LabelFrame(
            self,
            text="Search & Filter Documents",
            font=("Arial", 10, "bold"),
            bg="#EBF2F7",
            fg="#263B5A",
            padx=10,
            pady=6,
        )
        search_frame.pack(fill="x", padx=20, pady=4)

        tk.Label(search_frame, text="Keyword:", font=("Arial", 9, "bold"), bg="#EBF2F7").grid(
            row=0, column=0, sticky="w", pady=2
        )
        self.search_kw_entry = tk.Entry(search_frame, width=18, font=("Arial", 9))
        self.search_kw_entry.grid(row=0, column=1, padx=(4, 10), pady=2)
        self.search_kw_entry.bind("<Return>", lambda e: self.apply_filters())

        tk.Label(search_frame, text="Category:", font=("Arial", 9, "bold"), bg="#EBF2F7").grid(
            row=0, column=2, sticky="w", pady=2
        )
        self.filter_cat_combo = ttk.Combobox(search_frame, state="readonly", width=13, font=("Arial", 9))
        self.filter_cat_combo.grid(row=0, column=3, padx=(4, 10), pady=2)
        self.filter_cat_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        tk.Label(search_frame, text="Type:", font=("Arial", 9, "bold"), bg="#EBF2F7").grid(
            row=0, column=4, sticky="w", pady=2
        )
        self.filter_type_combo = ttk.Combobox(search_frame, state="readonly", width=9, font=("Arial", 9))
        self.filter_type_combo.grid(row=0, column=5, padx=(4, 10), pady=2)
        self.filter_type_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        tk.Label(search_frame, text="Tag:", font=("Arial", 9, "bold"), bg="#EBF2F7").grid(
            row=1, column=0, sticky="w", pady=2
        )
        self.filter_tag_entry = tk.Entry(search_frame, width=18, font=("Arial", 9))
        self.filter_tag_entry.grid(row=1, column=1, padx=(4, 10), pady=2)
        self.filter_tag_entry.bind("<Return>", lambda e: self.apply_filters())

        tk.Label(search_frame, text="Date (YYYY-MM-DD):", font=("Arial", 9, "bold"), bg="#EBF2F7").grid(
            row=1, column=2, sticky="w", pady=2
        )
        self.filter_date_entry = tk.Entry(search_frame, width=15, font=("Arial", 9))
        self.filter_date_entry.grid(row=1, column=3, padx=(4, 10), pady=2)
        self.filter_date_entry.bind("<Return>", lambda e: self.apply_filters())

        btn_box = tk.Frame(search_frame, bg="#EBF2F7")
        btn_box.grid(row=1, column=4, columnspan=3, sticky="w", pady=2)

        tk.Button(
            btn_box,
            text="Search",
            bg="#263B5A",
            fg="white",
            font=("Arial", 9, "bold"),
            width=9,
            cursor="hand2",
            command=self.apply_filters,
        ).pack(side="left", padx=(0, 5))

        tk.Button(
            btn_box,
            text="Clear Filters",
            bg="#7F8C8D",
            fg="white",
            font=("Arial", 9, "bold"),
            width=10,
            cursor="hand2",
            command=self.reset_filters,
        ).pack(side="left", padx=(0, 10))

        self.result_count_label = tk.Label(
            btn_box,
            text="Showing 0 document(s)",
            font=("Arial", 9, "bold"),
            bg="#EBF2F7",
            fg="#2E8B57",
        )
        self.result_count_label.pack(side="left")

        # 4. STORED DOCUMENTS TABLE
        table_frame = tk.LabelFrame(
            self,
            text="Stored Documents (Double-click to open file)",
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#263B5A",
            padx=8,
            pady=6,
        )
        table_frame.pack(fill="both", expand=True, padx=20, pady=(2, 12))

        columns = (
            "ID",
            "Fav",
            "File Name",
            "Type",
            "Size",
            "Category",
            "Status",
            "Tags",
            "Date Added",
            "Location",
        )

        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")

        col_widths = {
            "ID": 40,
            "Fav": 42,
            "File Name": 165,
            "Type": 55,
            "Size": 80,
            "Category": 95,
            "Status": 65,
            "Tags": 110,
            "Date Added": 130,
            "Location": 230,
        }

        for column in columns:
            self.tree.heading(column, text=column)
            anchor = "center" if column in ("ID", "Fav", "Type", "Status") else ("e" if column == "Size" else "w")
            self.tree.column(column, width=col_widths[column], anchor=anchor)

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        x_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self.select_document)
        self.tree.bind("<Double-1>", lambda event: self.handle_open_file())

    def refresh_dropdowns(self):
        categories = get_category_names()
        self.category_combo["values"] = categories
        if categories and not self.category_combo.get():
            self.category_combo.set(categories[0])

        current_filter_cat = self.filter_cat_combo.get()
        self.filter_cat_combo["values"] = ["All"] + categories
        self.filter_cat_combo.set(current_filter_cat if current_filter_cat in ["All"] + categories else "All")

        file_types = get_distinct_file_types()
        current_filter_type = self.filter_type_combo.get()
        self.filter_type_combo["values"] = ["All"] + file_types
        self.filter_type_combo.set(current_filter_type if current_filter_type in ["All"] + file_types else "All")

    def refresh_all(self):
        self.refresh_dropdowns()
        self.apply_filters()

    def _populate_table(self, documents):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for doc in documents:
            exists_status = "Exists" if Path(doc["file_path"]).is_file() else "Missing"
            fav_mark = "★" if doc.get("is_favorite") else "-"
            self.tree.insert(
                "",
                tk.END,
                values=(
                    doc["document_id"],
                    fav_mark,
                    doc["file_name"],
                    doc["file_type"],
                    format_file_size(doc["file_size"]),
                    doc["category"],
                    exists_status,
                    doc.get("tags") or "",
                    doc["date_added"],
                    doc["file_path"],
                ),
            )

        self.result_count_label.config(text=f"Showing {len(documents)} document(s)")

    def load_documents(self):
        self._populate_table(get_all_documents())

    def apply_filters(self):
        results, error_msg = search_documents(
            keyword=self.search_kw_entry.get(),
            category=self.filter_cat_combo.get() or "All",
            file_type=self.filter_type_combo.get() or "All",
            tag=self.filter_tag_entry.get(),
            upload_date=self.filter_date_entry.get(),
        )
        if error_msg:
            messagebox.showwarning("Filter Error", error_msg)
            return
        self._populate_table(results)

    def reset_filters(self):
        self.search_kw_entry.delete(0, tk.END)
        self.filter_tag_entry.delete(0, tk.END)
        self.filter_date_entry.delete(0, tk.END)
        self.filter_cat_combo.set("All")
        self.filter_type_combo.set("All")
        self.load_documents()

    def browse_file(self):
        file_path = filedialog.askopenfilename(title="Select Document to Add")
        if file_path:
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, file_path)
            if not self.name_entry.get().strip():
                self.name_entry.insert(0, os.path.basename(file_path))

    def add_file(self):
        file_path = self.path_entry.get().strip()
        category = self.category_combo.get().strip()
        if not file_path or not category:
            messagebox.showwarning("Missing Details", "Please select a file and category.")
            return

        success, msg = add_document(
            source_file_path=file_path,
            category=category,
            description=self.desc_entry.get(),
            tags=self.tags_entry.get(),
            custom_name=self.name_entry.get(),
        )
        if success:
            messagebox.showinfo("Document Added", msg)
            self.clear_fields()
            self.refresh_all()
        else:
            messagebox.showerror("Add Failed", msg)

    def select_document(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.selected_document_id = int(values[0])

        doc = get_document_by_id(self.selected_document_id)
        if not doc:
            return

        self.path_entry.delete(0, tk.END)
        self.path_entry.insert(0, doc["file_path"])
        self.name_entry.delete(0, tk.END)
        self.name_entry.insert(0, doc["file_name"])
        if doc["category"] in list(self.category_combo["values"]):
            self.category_combo.set(doc["category"])
        self.desc_entry.delete(0, tk.END)
        self.desc_entry.insert(0, doc.get("description") or "")
        self.tags_entry.delete(0, tk.END)
        self.tags_entry.insert(0, doc.get("tags") or "")

    def view_details(self):
        if self.selected_document_id is None:
            messagebox.showwarning("Selection Required", "Please select a document first.")
            return
        doc = get_document_by_id(self.selected_document_id)
        if doc:
            DocumentDetailsDialog(self, doc)

    def update_file(self):
        if self.selected_document_id is None:
            messagebox.showwarning("Selection Required", "Please select a document to update.")
            return
        display_name = self.name_entry.get().strip()
        category = self.category_combo.get().strip()
        if not display_name or not category:
            messagebox.showwarning("Missing Details", "Display Name and Category cannot be empty.")
            return

        success, msg = modify_document(
            document_id=self.selected_document_id,
            new_display_name=display_name,
            new_category=category,
            new_description=self.desc_entry.get(),
            new_tags=self.tags_entry.get(),
            manual_file_path=self.path_entry.get(),
        )
        if success:
            messagebox.showinfo("Document Updated", msg)
            self.clear_fields()
            self.refresh_all()
        else:
            messagebox.showerror("Update Failed", msg)

    def delete_file(self):
        if self.selected_document_id is None:
            messagebox.showwarning("Selection Required", "Please select a document to delete.")
            return
        answer = messagebox.askyesnocancel(
            "Safe Delete Options",
            "Do you also want to delete the physical file from your storage folder?\n\n"
            "• YES = Delete BOTH database record AND physical file.\n"
            "• NO = Delete ONLY database record.\n"
            "• CANCEL = Abort.",
        )
        if answer is None:
            return
        success, msg = remove_document(self.selected_document_id, delete_physical_file=answer)
        if success:
            messagebox.showinfo("Deleted", msg)
            self.clear_fields()
            self.refresh_all()
        else:
            messagebox.showerror("Delete Failed", msg)

    # ==================================================
    # FILE OPERATIONS & AUTOMATIC ORGANIZATION
    # ==================================================

    def handle_open_file(self):
        if self.selected_document_id is None:
            messagebox.showwarning("Selection Required", "Please select a document to open.")
            return
        success, msg = open_document_file(self.selected_document_id)
        if not success:
            messagebox.showerror("Open File Error", msg)

    def handle_open_folder(self):
        if self.selected_document_id is None:
            messagebox.showwarning("Selection Required", "Please select a document first.")
            return
        success, msg = open_containing_folder(self.selected_document_id)
        if not success:
            messagebox.showerror("Open Folder Error", msg)

    def handle_copy_to(self):
        if self.selected_document_id is None:
            messagebox.showwarning("Selection Required", "Please select a document to copy.")
            return
        dest_dir = filedialog.askdirectory(title="Select Destination Folder to Copy File")
        if not dest_dir:
            return
        success, msg = copy_document_to_folder(self.selected_document_id, dest_dir)
        if success:
            messagebox.showinfo("File Copied", msg)
        else:
            messagebox.showerror("Copy Failed", msg)

    def handle_move_to(self):
        if self.selected_document_id is None:
            messagebox.showwarning("Selection Required", "Please select a document to move.")
            return
        dest_dir = filedialog.askdirectory(title="Select Destination Folder to Move File")
        if not dest_dir:
            return
        success, msg = move_document_to_folder(self.selected_document_id, dest_dir)
        if success:
            messagebox.showinfo("File Moved", msg)
            self.refresh_all()
        else:
            messagebox.showerror("Move Failed", msg)

    def handle_toggle_favorite(self):
        if self.selected_document_id is None:
            messagebox.showwarning("Selection Required", "Please select a document first.")
            return
        success, _, msg = toggle_favorite(self.selected_document_id)
        if success:
            messagebox.showinfo("Favorites Updated", msg)
            self.refresh_all()
        else:
            messagebox.showerror("Favorite Error", msg)

    def handle_auto_organize(self):
        confirm = messagebox.askyesno(
            "Automatic File Organization",
            "Automatically organize all existing files into type folders\n"
            "(PDF, Word, Excel, Images, Others) and update their paths in MySQL?",
        )
        if not confirm:
            return

        self.auto_org_btn.config(state="disabled", text="Organizing...")

        def worker():
            success, summary = auto_organize_documents()
            self.after(0, lambda: self._on_auto_organize_done(success, summary))

        threading.Thread(target=worker, daemon=True).start()

    def _on_auto_organize_done(self, success, summary):
        self.auto_org_btn.config(state="normal", text="Auto-Organize Files by Type")
        if success:
            messagebox.showinfo("Auto-Organize Complete", summary)
            self.refresh_all()
        else:
            messagebox.showerror("Auto-Organize Failed", summary)

    def clear_fields(self):
        self.path_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)
        self.desc_entry.delete(0, tk.END)
        self.tags_entry.delete(0, tk.END)
        self.selected_document_id = None
        if self.category_combo["values"]:
            self.category_combo.current(0)
        self.tree.selection_remove(self.tree.selection())