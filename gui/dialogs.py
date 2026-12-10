import tkinter as tk
from pathlib import Path
from backend.document_manager import format_file_size


class DocumentDetailsDialog(tk.Toplevel):
    """Modal popup window displaying complete metadata for a selected document."""

    def __init__(self, parent, doc):
        super().__init__(parent)
        self.title(f"Document Details - {doc['file_name']}")
        self.geometry("540x430")
        self.configure(bg="white")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        header = tk.Label(
            self,
            text="Document Information",
            font=("Arial", 15, "bold"),
            bg="#263B5A",
            fg="white",
            pady=12,
        )
        header.pack(fill="x")

        body = tk.Frame(self, bg="white", padx=20, pady=15)
        body.pack(fill="both", expand=True)

        file_exists = Path(doc["file_path"]).is_file()
        status_text = "Available on Disk" if file_exists else "Missing on Disk"

        fields = [
            ("Document ID:", str(doc["document_id"])),
            ("File Name:", doc["file_name"]),
            ("File Type:", doc["file_type"]),
            ("File Size:", f"{format_file_size(doc['file_size'])} ({int(doc['file_size'])} bytes)"),
            ("Category:", doc["category"]),
            ("Tags:", doc.get("tags") or "None"),
            ("Date Added:", str(doc["date_added"])),
            ("Last Accessed:", str(doc["last_accessed"] or "Never")),
            ("File Status:", status_text),
            ("Stored Location:", doc["file_path"]),
        ]

        for idx, (label, val) in enumerate(fields):
            tk.Label(
                body,
                text=label,
                font=("Arial", 10, "bold"),
                bg="white",
                fg="#263B5A",
                anchor="nw",
            ).grid(row=idx, column=0, sticky="nw", pady=3, padx=(0, 10))

            fg_color = "#2E8B57" if (label == "File Status:" and file_exists) else (
                "#C0392B" if label == "File Status:" else "#2C3E50"
            )
            tk.Label(
                body,
                text=val,
                font=("Arial", 10),
                bg="white",
                fg=fg_color,
                wraplength=360,
                justify="left",
                anchor="w",
            ).grid(row=idx, column=1, sticky="w", pady=3)

        row_idx = len(fields)
        tk.Label(
            body,
            text="Description:",
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#263B5A",
            anchor="nw",
        ).grid(row=row_idx, column=0, sticky="nw", pady=4, padx=(0, 10))

        tk.Label(
            body,
            text=doc.get("description") or "No description provided.",
            font=("Arial", 10),
            bg="white",
            fg="#2C3E50",
            wraplength=360,
            justify="left",
            anchor="w",
        ).grid(row=row_idx, column=1, sticky="w", pady=4)

        tk.Button(
            self,
            text="Close",
            width=14,
            font=("Arial", 10, "bold"),
            bg="#263B5A",
            fg="white",
            cursor="hand2",
            command=self.destroy,
        ).pack(pady=(0, 15))