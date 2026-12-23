"""Local consent for the separately licensed Microsoft components in the frozen build."""
import hashlib
import os
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk, messagebox

NOTICE = 'Microsoft-Visual-Cpp-V14-Runtime-2025-10-01.txt'
SCOPE = ('These terms apply only to the bundled Microsoft runtime components, not '
         'to Galactic Intelligence or its GPL-3.0-only source code. '
         'Redistributors must satisfy the applicable Microsoft redistribution terms separately. '
         'No information is sent anywhere. You may decline and run the source with '
         'your own independently installed Python instead.')


def consent_digest(terms):
    return hashlib.sha256(terms).hexdigest()


def accepted(path, terms):
    try:
        return path.read_text(encoding='ascii').strip() == consent_digest(terms)
    except (OSError, UnicodeError):
        return False


def record_acceptance(path, terms):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(consent_digest(terms) + '\n', encoding='ascii')


def require_runtime_consent(root, profile):
    if not getattr(sys, 'frozen', False) or sys.platform != 'win32':
        return True
    notice = Path(__file__).resolve().parent / 'notices' / NOTICE
    try:
        terms = notice.read_bytes()
        if not terms.strip():
            raise ValueError('Empty runtime notice')
        readable = terms.decode('utf-8')
    except (OSError, UnicodeError, ValueError):
        messagebox.showerror('Runtime notice missing', 'Extract the complete verified package.', parent=root)
        return False
    marker = Path(profile) / 'microsoft-runtime-acceptance.txt'
    if accepted(marker, terms):
        return True
    root.withdraw()
    window = tk.Toplevel(root)
    window.title('Microsoft runtime components — licence terms')
    window.geometry('780x600')
    window.minsize(480, 380)
    frame = ttk.Frame(window, padding=16)
    frame.pack(fill='both', expand=True)
    ttk.Label(frame, text='Review the Microsoft runtime terms', font=('Segoe UI', 13, 'bold')).pack(anchor='w')
    ttk.Label(frame, text=SCOPE, wraplength=650, justify='left').pack(anchor='w', pady=(8, 12))
    body = ttk.Frame(frame)
    body.pack(fill='both', expand=True)
    box = tk.Text(body, wrap='word', height=12, padx=10, pady=8)
    scroll = ttk.Scrollbar(body, command=box.yview)
    box.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right', fill='y')
    box.pack(side='left', fill='both', expand=True)
    box.insert('1.0', readable)
    box.configure(state='disabled')
    result = [False]

    def agree():
        try:
            record_acceptance(marker, terms)
        except OSError:
            messagebox.showerror('Unable to save acceptance', 'Check the local profile permissions.', parent=window)
            return
        result[0] = True
        window.destroy()

    buttons = ttk.Frame(frame)
    buttons.pack(fill='x', pady=(12, 0))
    ttk.Button(buttons, text='Decline and exit', command=window.destroy).pack(side='right')
    ttk.Button(buttons, text='Accept Microsoft runtime terms', command=agree).pack(side='right', padx=8)
    window.protocol('WM_DELETE_WINDOW', window.destroy)
    window.wait_visibility()
    window.grab_set()
    root.wait_window(window)
    if result[0]:
        root.deiconify()
    return result[0]
