import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog

DATA_FILE = Path(__file__).parent / "tasks.json"


class TodoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("To-Do List")
        self.root.geometry("420x480")
        self.root.minsize(360, 400)

        self.tasks = []  # each task: {"text": str, "done": bool}

        self._build_ui()
        self._load_tasks()
        self._refresh_list()

    def _build_ui(self):
        entry_frame = tk.Frame(self.root, padx=10, pady=10)
        entry_frame.pack(fill=tk.X)

        self.entry = tk.Entry(entry_frame, font=("Segoe UI", 11))
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.entry.bind("<Return>", lambda event: self._add_task())

        add_btn = tk.Button(entry_frame, text="Add", width=8, command=self._add_task)
        add_btn.pack(side=tk.LEFT, padx=(8, 0))

        list_frame = tk.Frame(self.root, padx=10)
        list_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(
            list_frame,
            font=("Segoe UI", 11),
            selectmode=tk.SINGLE,
            activestyle="none",
            yscrollcommand=scrollbar.set,
        )
        self.listbox.pack(fill=tk.BOTH, expand=True)
        self.listbox.bind("<Double-Button-1>", lambda event: self._toggle_done())
        scrollbar.config(command=self.listbox.yview)

        button_frame = tk.Frame(self.root, padx=10, pady=10)
        button_frame.pack(fill=tk.X)

        tk.Button(button_frame, text="Mark Done", command=self._toggle_done).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 4)
        )
        tk.Button(button_frame, text="Edit", command=self._edit_task).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=4
        )
        tk.Button(button_frame, text="Delete", command=self._delete_task).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(4, 0)
        )

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _add_task(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.tasks.append({"text": text, "done": False})
        self.entry.delete(0, tk.END)
        self._refresh_list()
        self._save_tasks()

    def _selected_index(self):
        selection = self.listbox.curselection()
        if not selection:
            return None
        return selection[0]

    def _toggle_done(self):
        index = self._selected_index()
        if index is None:
            return
        self.tasks[index]["done"] = not self.tasks[index]["done"]
        self._refresh_list()
        self._save_tasks()

    def _edit_task(self):
        index = self._selected_index()
        if index is None:
            return
        current_text = self.tasks[index]["text"]
        new_text = simpledialog.askstring(
            "Edit Task", "Update task:", initialvalue=current_text, parent=self.root
        )
        if new_text is not None and new_text.strip():
            self.tasks[index]["text"] = new_text.strip()
            self._refresh_list()
            self._save_tasks()

    def _delete_task(self):
        index = self._selected_index()
        if index is None:
            return
        task_text = self.tasks[index]["text"]
        if messagebox.askyesno("Delete Task", f"Delete '{task_text}'?"):
            del self.tasks[index]
            self._refresh_list()
            self._save_tasks()

    def _refresh_list(self):
        self.listbox.delete(0, tk.END)
        for task in self.tasks:
            prefix = "[x] " if task["done"] else "[ ] "
            self.listbox.insert(tk.END, prefix + task["text"])
            if task["done"]:
                self.listbox.itemconfig(tk.END, fg="gray")

    def _load_tasks(self):
        if DATA_FILE.exists():
            try:
                self.tasks = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self.tasks = []

    def _save_tasks(self):
        DATA_FILE.write_text(json.dumps(self.tasks, indent=2), encoding="utf-8")

    def _on_close(self):
        self._save_tasks()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = TodoApp(root)
    root.mainloop()
