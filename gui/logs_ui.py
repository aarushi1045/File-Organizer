import tkinter as tk
from tkinter import ttk, messagebox
from backend.activity_logger import get_activity_logs, clear_activity_logs


class ActivityLogsView(tk.Frame):
    """Displays chronological document activity logs with activity-type filtering."""

    def __init__(self, parent):
        super().__init__(parent, bg="#F4F6F9")
        self.build_ui()
        self.load_logs()

    def build_ui(self):
        # PAGE HEADER
        header_row = tk.Frame(self, bg="#F4F6F9")
        header_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            header_row,
            text="Activity Logs",
            font=("Arial", 18, "bold"),
            bg="#F4F6F9",
            fg="#263B5A",
        ).pack(side="left")

        # FILTER & ACTION BAR
        toolbar = tk.Frame(self, bg="white", bd=1, relief="solid", padx=12, pady=10)
        toolbar.pack(fill="x", padx=20, pady=(0, 10))

        tk.Label(
            toolbar,
            text="Filter by Activity Type:",
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#263B5A",
        ).pack(side="left")

        self.type_combo = ttk.Combobox(
            toolbar,
            state="readonly",
            width=16,
            font=("Arial", 10),
            values=["All", "ADDED", "UPDATED", "DELETED", "OPENED", "MOVED"],
        )
        self.type_combo.set("All")
        self.type_combo.pack(side="left", padx=10)
        self.type_combo.bind("<<ComboboxSelected>>", lambda e: self.load_logs())

        tk.Button(
            toolbar,
            text="Refresh",
            bg="#2874A6",
            fg="white",
            font=("Arial", 9, "bold"),
            width=11,
            cursor="hand2",
            command=self.load_logs,
        ).pack(side="left", padx=5)

        self.count_label = tk.Label(
            toolbar,
            text="Total Events: 0",
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#2E8B57",
        )
        self.count_label.pack(side="left", padx=15)

        tk.Button(
            toolbar,
            text="Clear Logs",
            bg="#C0392B",
            fg="white",
            font=("Arial", 9, "bold"),
            width=12,
            cursor="hand2",
            command=self.handle_clear_logs,
        ).pack(side="right")

        # LOGS TABLE
        table_frame = tk.LabelFrame(
            self,
            text="Recent Document Activity History",
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#263B5A",
            padx=10,
            pady=10,
        )
        table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        columns = ("ID", "Date", "Time", "Document Name", "Activity Type", "Details")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")

        col_widths = {
            "ID": 50,
            "Date": 105,
            "Time": 105,
            "Document Name": 220,
            "Activity Type": 115,
            "Details": 285,
        }

        for col in columns:
            self.tree.heading(col, text=col)
            anchor = "center" if col in ("ID", "Date", "Time", "Activity Type") else "w"
            self.tree.column(col, width=col_widths[col], anchor=anchor)

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=y_scroll.set)

        self.tree.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")

    def load_logs(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        selected_type = self.type_combo.get() or "All"
        logs = get_activity_logs(activity_type=selected_type)

        for entry in logs:
            ts = entry["activity_time"]
            if ts:
                date_str = ts.strftime("%Y-%m-%d")
                time_str = ts.strftime("%I:%M:%S %p")
            else:
                date_str, time_str = "-", "-"

            self.tree.insert(
                "",
                tk.END,
                values=(
                    entry["log_id"],
                    date_str,
                    time_str,
                    entry["document_name"],
                    entry["activity_type"],
                    entry.get("details") or "",
                ),
            )

        self.count_label.config(text=f"Total Events: {len(logs)}")

    def handle_clear_logs(self):
        if not messagebox.askyesno(
            "Confirm Clear Logs",
            "Are you sure you want to clear all activity logs?",
        ):
            return

        success, msg = clear_activity_logs()
        if success:
            messagebox.showinfo("Logs Cleared", msg)
            self.load_logs()
        else:
            messagebox.showerror("Error", msg)