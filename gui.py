import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry
from datetime import date
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from db import DatabaseManager


class TodoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("To-Do List Application")
        self.root.geometry("1000x600")

        self.db = DatabaseManager()

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(pady=10, padx=10, fill="both", expand=True)

        self.create_dashboard_tab()
        self.create_add_task_tab()
        self.create_overview_tab()

        self.notebook.select(self.add_task_frame)
        self.refresh_all_tabs()

    def create_dashboard_tab(self):
        self.dashboard_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.dashboard_frame, text="Dashboard")

        stats_frame = ttk.Frame(self.dashboard_frame)
        stats_frame.pack(fill='x', pady=5)

        self.stat_vars = {}
        stat_titles = ["Total Tasks", "Completed", "Overdue", "Due Today"]
        for title in stat_titles:
            card = ttk.Frame(stats_frame, relief="raised", borderwidth=2)
            card.pack(side="left", expand=True, fill="x", padx=5)

            self.stat_vars[title] = tk.StringVar(value="0")

            ttk.Label(card, textvariable=self.stat_vars[title], font=("Helvetica", 24, "bold")).pack(pady=(10, 0))
            ttk.Label(card, text=title, font=("Helvetica", 10)).pack(pady=(0, 10))

        charts_frame = ttk.Frame(self.dashboard_frame)
        charts_frame.pack(fill='both', expand=True, pady=10)

        self.dashboard_fig = plt.Figure(figsize=(10, 6), dpi=100)
        self.dashboard_canvas = FigureCanvasTkAgg(self.dashboard_fig, master=charts_frame)
        self.dashboard_canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

    def create_add_task_tab(self):
        self.add_task_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.add_task_frame, text="Add Task")

        input_frame = ttk.LabelFrame(self.add_task_frame, text="New Task Details")
        input_frame.pack(fill='x', padx=10, pady=10)

        ttk.Label(input_frame, text="Task Name:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.task_name_entry = ttk.Entry(input_frame, width=40)
        self.task_name_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(input_frame, text="Due Date:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        self.due_date_entry = DateEntry(input_frame, width=12, date_pattern='y-mm-dd')
        self.due_date_entry.set_date(date.today())
        self.due_date_entry.grid(row=1, column=1, padx=5, pady=5, sticky='w')

        ttk.Label(input_frame, text="Priority:").grid(row=2, column=0, padx=5, pady=5, sticky='w')
        priority_frame = ttk.Frame(input_frame)
        priority_frame.grid(row=2, column=1, padx=5, pady=5, sticky='w')

        self.priority_var = tk.StringVar(value="Moderate")
        for p in ["URGENT", "High", "Moderate", "Low"]:
            ttk.Radiobutton(priority_frame, text=p, value=p, variable=self.priority_var).pack(side='left', padx=5)

        ttk.Button(self.add_task_frame, text="Add Task", command=self._add_task).pack(pady=10)

    # ----------------- Overview -----------------
    def create_overview_tab(self):
        self.overview_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.overview_frame, text="Overview & Search")

        search_frame = ttk.LabelFrame(self.overview_frame, text="Search and Filter")
        search_frame.pack(fill='x', padx=10, pady=10)

        ttk.Label(search_frame, text="Search by Text:").grid(row=0, column=0, padx=5, pady=5)
        self.search_text_entry = ttk.Entry(search_frame, width=30)
        self.search_text_entry.grid(row=0, column=1, padx=5, pady=5)

        search_button = ttk.Button(search_frame, text="Search", command=self._search_tasks)
        search_button.grid(row=0, column=2, padx=10, pady=5)
        clear_button = ttk.Button(search_frame, text="Clear", command=self._clear_search)
        clear_button.grid(row=0, column=3, padx=5, pady=5)

        tree_frame = ttk.Frame(self.overview_frame)
        tree_frame.pack(fill='both', expand=True, padx=10, pady=10)

        cols = ('ID', 'Task', 'Due Date', 'Priority', 'Status')
        self.overview_tree = ttk.Treeview(tree_frame, columns=cols, show='headings')
        for col in cols:
            self.overview_tree.heading(col, text=col)
        self.overview_tree.column('ID', width=50, anchor='center')
        self.overview_tree.column('Status', width=80, anchor='center')
        self.overview_tree.pack(side='left', fill='both', expand=True)

        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.overview_tree.yview)
        self.overview_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')

        action_frame = ttk.Frame(self.overview_frame)
        action_frame.pack(pady=5)

        ttk.Button(action_frame, text="Mark as Complete", command=lambda: self._update_status("Done")).pack(side='left', padx=5)
        ttk.Button(action_frame, text="Mark as To-Do", command=lambda: self._update_status("To-Do")).pack(side='left', padx=5)
        ttk.Button(action_frame, text="Delete Selected Task", command=self._delete_task).pack(side='left', padx=5)

    # ----------------- Methods -----------------
    def _add_task(self):
        name = self.task_name_entry.get()
        if not name:
            messagebox.showwarning("Input Error", "Task name cannot be empty.")
            return
        due_date = self.due_date_entry.get_date().isoformat()
        priority = self.priority_var.get()
        self.db.add_task(name, due_date, priority)
        messagebox.showinfo("Success", "Task added successfully!")
        self.task_name_entry.delete(0, 'end')
        self.refresh_all_tabs()

    def _update_status(self, new_status):
        selected_item = self.overview_tree.selection()
        if not selected_item:
            messagebox.showwarning("Selection Error", "Please select a task to update.")
            return
        task_id = self.overview_tree.item(selected_item[0])['values'][0]
        self.db.update_task_status(task_id, new_status)
        self.refresh_all_tabs()

    def _delete_task(self):
        selected_item = self.overview_tree.selection()
        if not selected_item:
            messagebox.showwarning("Selection Error", "Please select a task to delete.")
            return
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this task?"):
            task_id = self.overview_tree.item(selected_item[0])['values'][0]
            self.db.delete_task(task_id)
            self.refresh_all_tabs()
            messagebox.showinfo("Success", "Task deleted.")

    def _search_tasks(self):
        search_term = self.search_text_entry.get()
        tasks = self.db.search_tasks(search_term)
        self.populate_treeview(self.overview_tree, tasks)

    def _clear_search(self):
        self.search_text_entry.delete(0, 'end')
        self.refresh_overview_tab()

    def populate_treeview(self, tree, tasks):
        for item in tree.get_children():
            tree.delete(item)
        for task in tasks:
            tree.insert('', 'end', values=task)

    def refresh_dashboard_tab(self):
        stats = self.db.get_stats()
        self.stat_vars["Total Tasks"].set(stats["total"])
        self.stat_vars["Completed"].set(stats["completed"])
        self.stat_vars["Overdue"].set(stats["overdue"])
        self.stat_vars["Due Today"].set(stats["due_today"])

        self.dashboard_fig.clear()

        ax1 = self.dashboard_fig.add_subplot(121)
        ax2 = self.dashboard_fig.add_subplot(122)

        if stats["total"] > 0:
            completion_pct = stats["completed"] / stats["total"]
            remaining_pct = 1 - completion_pct
            ax1.pie([completion_pct, remaining_pct],
                    labels=['Completed', 'To-Do'],
                    colors=['#4CAF50', '#E0E0E0'],
                    startangle=90,
                    autopct='%1.1f%%',
                    wedgeprops=dict(width=0.4))
            ax1.text(0, 0, f'{completion_pct:.1%}', ha='center', va='center', fontsize=20, fontweight='bold')
        else:
            ax1.text(0.5, 0.5, "No Tasks", ha='center', va='center', fontsize=12)
            ax1.axis('off')
        ax1.set_title("Overall Progress", fontsize=14, fontweight='bold')
        ax1.axis('equal')

        priority_data = self.db.get_priority_distribution()
        if priority_data:
            labels = priority_data.keys()
            sizes = priority_data.values()
            colors = {'URGENT': '#FF4136', 'High': '#FF851B', 'Moderate': '#FFDC00', 'Low': '#0074D9'}
            pie_colors = [colors.get(label, 'gray') for label in labels]
            ax2.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90, colors=pie_colors)
            ax2.set_title("Active Task Priorities", fontsize=14, fontweight='bold')
        else:
            ax2.text(0.5, 0.5, "No Active Tasks", ha='center', va='center', fontsize=12)
            ax2.axis('off')

        self.dashboard_fig.tight_layout(pad=3.0)
        self.dashboard_canvas.draw()

    def refresh_overview_tab(self):
        tasks = self.db.get_all_tasks()
        self.populate_treeview(self.overview_tree, tasks)

    def refresh_all_tabs(self):
        self.refresh_dashboard_tab()
        self.refresh_overview_tab()
