import json
import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText

TASKS_FILE = "tasks.json"


class create_Task:
    def __init__(self, description, priority="medium", category="general"):
        self.id = None
        self.description = description
        self.completed = False
        self.priority = priority
        self.category = category
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.completed_at = None

    def completed_Task(self):
        self.completed = True
        self.completed_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    def to_dict(self):
        return self.__dict__

    @classmethod
    def from_dict(cls, data):
        task = cls.__new__(cls)
        task.__dict__.update(data)
        return task

    def __str__(self):
        status = "✓" if self.completed else "○"
        priority_icon = {"high": "[H]", "medium": "[M]", "low": "[L]"}.get(self.priority, "")
        return (f"[{status}] #{self.id} {priority_icon} [{self.category.upper()}] "
                f"{self.description}")


class task_manage:
    def __init__(self):
        self.tasks = []
        self.next_id = 1
        self.load()

    def load(self):
        if os.path.exists(TASKS_FILE):
            with open(TASKS_FILE) as f:
                data = json.load(f)
                self.tasks = [create_Task.from_dict(t) for t in data.get("tasks", [])]
                self.next_id = data.get("next_id", 1)

    def save(self):
        with open(TASKS_FILE, "w") as f:
            json.dump({
                "tasks": [t.to_dict() for t in self.tasks],
                "next_id": self.next_id
            }, f, indent=2)

    def add(self, description, priority="medium", category="general"):
        task = create_Task(description, priority, category)
        task.id = self.next_id
        self.next_id += 1
        self.tasks.append(task)
        self.save()
        return task

    def complete(self, task_id):
        task = self._get(task_id)
        if task:
            if task.completed:
                return False, f"Task #{task.id} is already completed."
            else:
                task.completed_Task()
                self.save()
                return True, f"Task #{task.id} completed successfully."
        return False, f"Task #{task_id} not found."

    def delete(self, task_id):
        task = self._get(task_id)
        if task:
            self.tasks.remove(task)
            self.save()
            return True, f"Task #{task.id} deleted successfully."
        return False, f"Task #{task_id} not found."

    def list_tasks(self, filter_by="all", sort_by="id"):
        filtered = self.tasks
        if filter_by == "pending":
            filtered = [p for p in self.tasks if not p.completed]
        elif filter_by == "completed":
            filtered = [p for p in self.tasks if p.completed]
        elif filter_by not in ("all",):
            filtered = [p for p in self.tasks if p.category == filter_by]

        order = {"high": 0, "medium": 1, "low": 2}
        if sort_by == "priority":
            filtered = sorted(filtered, key=lambda p: order.get(p.priority, 3))
        elif sort_by == "category":
            filtered = sorted(filtered, key=lambda p: p.category)
        elif sort_by == "id":
            filtered = sorted(filtered, key=lambda p: p.id)

        return filtered

    def get_stats(self):
        total = len(self.tasks)
        done = sum(1 for p in self.tasks if p.completed)
        pending = total - done
        categories = {}
        for p in self.tasks:
            categories[p.category] = categories.get(p.category, 0) + 1
        return total, done, pending, categories

    def _get(self, task_id):
        for p in self.tasks:
            if p.id == task_id:
                return p
        return None


class TodoGUI:
    def __init__(self, root):
        self.root = root
        self.manager = task_manage()
        self.root.title("To-Do List Manager")
        self.root.geometry("900x600")

        # Set style
        style = ttk.Style()
        style.theme_use('clam')

        # Create main container
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configure grid weights
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)

        # Title
        title_label = ttk.Label(main_frame, text="To-Do List Manager",
                                font=('Arial', 20, 'bold'))
        title_label.grid(row=0, column=0, pady=10)

        # Add Task Frame
        add_frame = ttk.LabelFrame(main_frame, text="Add New Task", padding="10")
        add_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)
        add_frame.columnconfigure(1, weight=1)

        ttk.Label(add_frame, text="Description:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.desc_entry = ttk.Entry(add_frame, width=40)
        self.desc_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        self.desc_entry.bind('<Return>', lambda e: self.add_task())

        ttk.Label(add_frame, text="Priority:").grid(row=0, column=2, sticky=tk.W, padx=5)
        self.priority_var = tk.StringVar(value="medium")
        priority_combo = ttk.Combobox(add_frame, textvariable=self.priority_var,
                                      values=["high", "medium", "low"], width=10)
        priority_combo.grid(row=0, column=3, padx=5)

        ttk.Label(add_frame, text="Category:").grid(row=0, column=4, sticky=tk.W, padx=5)
        self.category_var = tk.StringVar(value="general")
        category_entry = ttk.Entry(add_frame, textvariable=self.category_var, width=12)
        category_entry.grid(row=0, column=5, padx=5)

        add_btn = ttk.Button(add_frame, text="Add Task", command=self.add_task)
        add_btn.grid(row=0, column=6, padx=10)

        # Filter and Sort Frame
        filter_frame = ttk.Frame(main_frame)
        filter_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=5)

        ttk.Label(filter_frame, text="Filter:").pack(side=tk.LEFT, padx=5)
        self.filter_var = tk.StringVar(value="all")
        self.filter_combo = ttk.Combobox(filter_frame, textvariable=self.filter_var,
                                         values=["all", "pending", "completed", "general"],
                                         width=14, state="readonly")
        self.filter_combo.pack(side=tk.LEFT, padx=5)
        self.filter_combo.bind('<<ComboboxSelected>>', lambda e: self.refresh_list())

        ttk.Label(filter_frame, text="Sort by:").pack(side=tk.LEFT, padx=5)
        self.sort_var = tk.StringVar(value="id")
        sort_combo = ttk.Combobox(filter_frame, textvariable=self.sort_var,
                                  values=["id", "priority", "category"],
                                  width=12, state="readonly")
        sort_combo.pack(side=tk.LEFT, padx=5)
        sort_combo.bind('<<ComboboxSelected>>', lambda e: self.refresh_list())

        refresh_btn = ttk.Button(filter_frame, text="Refresh", command=self.refresh_list)
        refresh_btn.pack(side=tk.LEFT, padx=10)

        # Tasks Treeview
        tree_frame = ttk.Frame(main_frame)
        tree_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)

        # Create scrollbars
        tree_scroll_y = ttk.Scrollbar(tree_frame)
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

        self.tree = ttk.Treeview(tree_frame, columns=("ID", "Status", "Priority", "Category", "Description", "Created"),
                                 show="headings", yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set)

        # Define columns
        self.tree.heading("ID", text="ID")
        self.tree.heading("Status", text="Status")
        self.tree.heading("Priority", text="Priority")
        self.tree.heading("Category", text="Category")
        self.tree.heading("Description", text="Description")
        self.tree.heading("Created", text="Created")

        self.tree.column("ID", width=50)
        self.tree.column("Status", width=80)
        self.tree.column("Priority", width=80)
        self.tree.column("Category", width=100)
        self.tree.column("Description", width=350)
        self.tree.column("Created", width=150)

        self.tree.pack(fill=tk.BOTH, expand=True)
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)

        # Action Buttons Frame
        action_frame = ttk.Frame(main_frame)
        action_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=10)

        complete_btn = ttk.Button(action_frame, text="[Complete] Task", command=self.complete_task)
        complete_btn.pack(side=tk.LEFT, padx=5)

        delete_btn = ttk.Button(action_frame, text="[Delete] Task", command=self.delete_task)
        delete_btn.pack(side=tk.LEFT, padx=5)

        edit_btn = ttk.Button(action_frame, text="[Edit] Task", command=self.edit_task)
        edit_btn.pack(side=tk.LEFT, padx=5)

        stats_btn = ttk.Button(action_frame, text="Show Statistics", command=self.show_stats)
        stats_btn.pack(side=tk.LEFT, padx=5)

        # Status Bar
        self.status_bar = ttk.Label(main_frame, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.grid(row=5, column=0, sticky=(tk.W, tk.E), pady=5)

        # Statistics Frame
        self.stats_frame = ttk.LabelFrame(main_frame, text="Statistics", padding="5")
        self.stats_frame.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=5)
        self.stats_label = ttk.Label(self.stats_frame, text="")
        self.stats_label.pack()

        # Initial refresh
        self.refresh_list()

        # Bind double-click to complete task
        self.tree.bind('<Double-Button-1>', lambda e: self.complete_task())

    def add_task(self):
        description = self.desc_entry.get().strip()
        if not description:
            messagebox.showwarning("Input Error", "Please enter a task description.")
            return

        priority = self.priority_var.get()
        category = self.category_var.get().strip() or "general"

        task = self.manager.add(description, priority, category)
        self.desc_entry.delete(0, tk.END)
        self.priority_var.set("medium")
        self.category_var.set("general")
        self.refresh_list()
        self.update_status(f"Task added successfully: #{task.id}")

    def complete_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection Error", "Please select a task to complete.")
            return

        task_id = self.tree.item(selected[0])['values'][0]
        success, message = self.manager.complete(task_id)
        if success:
            self.refresh_list()
        self.update_status(message)
        if not success:
            messagebox.showwarning("Error", message)

    def delete_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection Error", "Please select a task to delete.")
            return

        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this task?"):
            task_id = self.tree.item(selected[0])['values'][0]
            success, message = self.manager.delete(task_id)
            if success:
                self.refresh_list()
            self.update_status(message)
            if not success:
                messagebox.showwarning("Error", message)

    def edit_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection Error", "Please select a task to edit.")
            return

        task_id = self.tree.item(selected[0])['values'][0]
        task = self.manager._get(task_id)
        if task:
            # Create edit dialog
            dialog = tk.Toplevel(self.root)
            dialog.title(f"Edit Task #{task_id}")
            dialog.geometry("400x250")
            dialog.transient(self.root)
            dialog.grab_set()

            ttk.Label(dialog, text="Description:").pack(pady=5)
            desc_entry = ttk.Entry(dialog, width=40)
            desc_entry.insert(0, task.description)
            desc_entry.pack(pady=5)

            ttk.Label(dialog, text="Priority:").pack(pady=5)
            priority_var = tk.StringVar(value=task.priority)
            priority_combo = ttk.Combobox(dialog, textvariable=priority_var,
                                          values=["high", "medium", "low"])
            priority_combo.pack(pady=5)

            ttk.Label(dialog, text="Category:").pack(pady=5)
            category_entry = ttk.Entry(dialog, width=30)
            category_entry.insert(0, task.category)
            category_entry.pack(pady=5)

            def save_changes():
                new_description = desc_entry.get().strip()
                if not new_description:
                    messagebox.showwarning("Input Error", "Task description cannot be empty.")
                    return
                task.description = new_description
                task.priority = priority_var.get()
                task.category = category_entry.get().strip() or "general"
                self.manager.save()
                self.refresh_list()
                self.update_status(f"Task #{task_id} updated successfully")
                dialog.destroy()

            ttk.Button(dialog, text="Save Changes", command=save_changes).pack(pady=10)
            ttk.Button(dialog, text="Cancel", command=dialog.destroy).pack()

    def refresh_list(self):
        self.update_filter_options()
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Get filtered and sorted tasks
        filter_by = self.filter_var.get()
        sort_by = self.sort_var.get()
        tasks = self.manager.list_tasks(filter_by, sort_by)

        # Add tasks to treeview
        for task in tasks:
            status = "Complete" if task.completed else "Pending"
            priority_display = f"{'HIGH' if task.priority == 'high' else 'MEDIUM' if task.priority == 'medium' else 'LOW'}"
            self.tree.insert("", tk.END, values=(
                task.id,
                status,
                priority_display,
                task.category,
                task.description,
                task.created_at
            ))

        # Update statistics
        self.update_statistics()

        # Update status
        self.update_status(f"Showing {len(tasks)} tasks (Filter: {filter_by}, Sort: {sort_by})")

    def update_filter_options(self):
        categories = sorted({task.category for task in self.manager.tasks if task.category})
        values = ["all", "pending", "completed"] + categories
        self.filter_combo['values'] = values
        if self.filter_var.get() not in values:
            self.filter_var.set("all")

    def update_statistics(self):
        total, done, pending, categories = self.manager.get_stats()
        percentage = int(done / total * 100) if total > 0 else 0

        stats_text = f"Total: {total} | Completed: {done} | Pending: {pending} | Progress: {percentage}%"
        if categories:
            cat_text = " | Categories: " + ", ".join(f"{k}({v})" for k, v in categories.items())
            stats_text += cat_text

        self.stats_label.config(text=stats_text)

    def show_stats(self):
        total, done, pending, categories = self.manager.get_stats()
        percentage = int(done / total * 100) if total > 0 else 0

        stats_window = tk.Toplevel(self.root)
        stats_window.title("Task Statistics")
        stats_window.geometry("400x300")
        stats_window.transient(self.root)

        # Create text widget for statistics
        text_widget = ScrolledText(stats_window, wrap=tk.WORD, width=50, height=15)
        text_widget.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        stats_text = f"""
==========================================
              TASK STATISTICS
==========================================

Overall Progress:
   - Total Tasks: {total}
   - Completed: {done}
   - Pending: {pending}
   - Completion Rate: {percentage}%

Categories Breakdown:
"""
        for category, count in categories.items():
            stats_text += f"   - {category.capitalize()}: {count} task(s)\n"

        stats_text += f"""
Priority Distribution:
   - High Priority: {len([t for t in self.manager.tasks if t.priority == 'high'])}
   - Medium Priority: {len([t for t in self.manager.tasks if t.priority == 'medium'])}
   - Low Priority: {len([t for t in self.manager.tasks if t.priority == 'low'])}

Created Today: {len([t for t in self.manager.tasks if t.created_at.startswith(datetime.now().strftime("%Y-%m-%d"))])}
"""
        text_widget.insert(tk.END, stats_text)
        text_widget.config(state=tk.DISABLED)

        ttk.Button(stats_window, text="Close", command=stats_window.destroy).pack(pady=10)

    def update_status(self, message):
        self.status_bar.config(text=f"{message}")
        # Clear status after 3 seconds
        self.root.after(3000, lambda: self.status_bar.config(text="Ready"))


def main():
    root = tk.Tk()
    app = TodoGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()