"""
Install:  pip install customtkinter
Run:      python wsl_ctk.py
"""

import csv
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk



def get_config_path() -> Path:
    """Where wsl_data.json lives.

    - Running the .py file: next to the script.
    - Running the PyInstaller .exe: next to the .exe. (__file__ would point to a
      temporary folder that is deleted when the app closes, so nothing would persist.)
    - If that folder is not writable (e.g. Program Files), fall back to
      %APPDATA%\\\\WSL (or ~/.wsl on other systems).
    """
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent
    if os.access(base, os.W_OK):
        return base / "wsl_data.json"
    root = Path(os.environ.get("APPDATA", Path.home() / ".wsl"))
    folder = root / "WSL" if "APPDATA" in os.environ else root
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "wsl_data.json"


CONFIG_FILE = get_config_path()
DEFAULT_ROWS = 3  
CLI_NAME = "windscribe-cli.exe"
DEFAULT_CLI_FOLDER = r"C:\Program Files\Windscribe"

CLEAN_COMMANDS = [
    ["reg", "delete", r"HKCU\Software\Microsoft\Windows\CurrentVersion\NetControlPort", "/f"],
    ["reg", "delete", r"HKCU\Software\Windscribe\Windscribe2", "/f"],
]

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DETACHED = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)

APP_EXE = "Windscribe.exe"          
SERVICE_NAME = "WindscribeService"  
PROCESS_KEYWORDS = ("windscribe", "wsappcontrol", "wstunnel")

BG = "#0f1117"
CARD = "#1a2e1a"
BORDER = "#2d4a2d"
INPUT = "#152015"
ACCENT = "#22c55e"
ACCENT_HOVER = "#16a34a"
GREEN = "#4ade80"
RED = "#ef4444"
ORANGE = "#f59e0b"
MUTED = "#86efac"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class WSL(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("WSL")
        self.geometry("900x700")
        self.minsize(500, 500)
        self.configure(fg_color=BG)

        self.data = self.load_data()
        self.cli_folder = ctk.StringVar(value=self.data.get("cli_folder", DEFAULT_CLI_FOLDER))
        self.rows = []  

        self.build_ui()

        saved = self.data.get("accounts")
        if saved is None:
            saved = [{} for _ in range(DEFAULT_ROWS)]
        for acc in saved:
            self.add_row(acc, save=False)

        self.refresh_cli_status()
        self.log("Ready. Fields are saved automatically as you type.")


    def load_data(self):
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def save_data(self, *_):
        """Runs on every change (typing, add row, remove row) -> writes to disk."""
        payload = {
            "cli_folder": self.cli_folder.get(),
            "accounts": [
                {"user": r["user"].get(), "password": r["password"].get(),
                 "email": r["email"].get()}
                for r in self.rows
            ],
        }
        try:
            CONFIG_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception as ex:
            self.log(f"Could not save: {ex}", "err")


    def card(self, parent):
        return ctk.CTkFrame(parent, fg_color=CARD, corner_radius=16,
                            border_width=1, border_color=BORDER)

    def build_ui(self):
        self.grid_columnconfigure(0, minsize=220)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=1, sticky="ew", padx=30, pady=(20, 10))
        ctk.CTkLabel(header, text="WSL", font=ctk.CTkFont("Segoe UI", 44, "bold"),
                     text_color="white").pack(side="left")
        ctk.CTkLabel(header, text="Account Manager", text_color=MUTED,
                     font=ctk.CTkFont("Segoe UI", 13)).pack(side="left", padx=14, pady=(18, 0))

        sidebar = ctk.CTkFrame(self, fg_color=CARD, corner_radius=16, border_width=1, border_color=BORDER)
        sidebar.grid(row=0, column=0, rowspan=4, sticky="nsew", padx=(20, 10), pady=20)
        sidebar.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(sidebar, text="Actions", font=ctk.CTkFont("Segoe UI", 16, "bold"), text_color="white").grid(row=0, column=0, pady=(15, 10), padx=15, sticky="w")


        btnStyle = dict(width=180, height=40, font=ctk.CTkFont("Segoe UI", 13, "bold"))
        
        ctk.CTkButton(sidebar, text="Select CLI Folder", fg_color=ACCENT, hover_color=ACCENT_HOVER, **btnStyle, command=self.choose_cli).grid(row=1, column=0, pady=5, padx=15, sticky="ew")
        self.status_dot = ctk.CTkLabel(sidebar, text="", font=ctk.CTkFont(size=16))
        self.status_dot.grid(row=2, column=0, pady=(0, 5), padx=15, sticky="w")
        self.path_label = ctk.CTkLabel(sidebar, textvariable=self.cli_folder, anchor="w", wraplength=180, font=ctk.CTkFont("Consolas", 10), text_color=MUTED)
        self.path_label.grid(row=3, column=0, pady=(0, 10), padx=15, sticky="ew")

        ctk.CTkButton(sidebar, text="Open App", fg_color="#1a3a1a", hover_color="#2d5a2d", text_color=GREEN, **btnStyle, command=self.open_app).grid(row=4, column=0, pady=5, padx=15, sticky="ew")
        ctk.CTkButton(sidebar, text="Clean Registry", fg_color="#3a2a1a", hover_color="#5a3a1a", text_color=ORANGE, **btnStyle, command=self.clean).grid(row=5, column=0, pady=5, padx=15, sticky="ew")
        ctk.CTkButton(sidebar, text="Logout All", fg_color="#3a1a1a", hover_color="#5a2a2a", text_color=RED, **btnStyle, command=self.logout).grid(row=6, column=0, pady=5, padx=15, sticky="ew")

        acc_header = ctk.CTkFrame(self, fg_color="transparent")
        acc_header.grid(row=1, column=1, sticky="ew", padx=34, pady=(8, 0))
        ctk.CTkLabel(acc_header, text="Accounts", font=ctk.CTkFont("Segoe UI", 15, "bold")
                     ).pack(side="left")
        ctk.CTkButton(acc_header, text="＋  Add account", width=140, height=32,
                      fg_color="#22223b", hover_color="#2a2a4e", text_color=GREEN,
                      font=ctk.CTkFont("Segoe UI", 13, "bold"),
                      command=self.add_row).pack(side="right")

        self.accounts = ctk.CTkScrollableFrame(self, fg_color="transparent", height=250)
        self.accounts.grid(row=2, column=1, sticky="nsew", padx=22, pady=(4, 0))
        self.accounts.grid_columnconfigure(0, weight=1)


        out = self.card(self)
        out.grid(row=3, column=1, sticky="nsew", padx=30, pady=(8, 25))
        out.grid_columnconfigure(0, weight=1)
        out.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(out, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 0))
        ctk.CTkLabel(top, text="Output", font=ctk.CTkFont("Segoe UI", 14, "bold")).pack(side="left")
        ctk.CTkButton(top, text="Clear", width=60, height=26, fg_color=BORDER,
                      hover_color="#343949", text_color=MUTED,
                      command=self.clear_log).pack(side="right")

        self.output = ctk.CTkTextbox(out, fg_color="#0b0d12", corner_radius=10, height=120,
                                     font=ctk.CTkFont("Consolas", 12), wrap="word")
        self.output.grid(row=1, column=0, sticky="nsew", padx=18, pady=12)
        self.output.configure(state="disabled")
        for name, color in (("ok", GREEN), ("err", RED), ("cmd", ACCENT), ("info", MUTED),
                            ("out", "#e6e6e6")):
            self.output.tag_config(name, foreground=color)

    def entry(self, parent, var, placeholder, show=""):
        return ctk.CTkEntry(parent, textvariable=var, placeholder_text=placeholder,
                            height=38, corner_radius=10, fg_color=INPUT,
                            border_color=BORDER, show=show, font=ctk.CTkFont("Segoe UI", 13))

    def toggle_pw(self, entry, button):
        hidden = entry.cget("show") == "•"
        entry.configure(show="" if hidden else "•")
        button.configure(text="🙈" if hidden else "👁")


    def add_row(self, acc=None, save=True):
        acc = acc if isinstance(acc, dict) else {}
        row = {
            "user": ctk.StringVar(value=acc.get("user", "")),
            "password": ctk.StringVar(value=acc.get("password", "")),
            "email": ctk.StringVar(value=acc.get("email", "")),
        }
        for key in ("user", "password", "email"):
            row[key].trace_add("write", self.save_data)  

        frame = self.card(self.accounts)
        frame.grid(row=len(self.rows), column=0, sticky="ew", padx=8, pady=6)
        for c in (1, 2, 3):
            frame.grid_columnconfigure(c, weight=1, uniform="fields")
        row["frame"] = frame

        row["num"] = ctk.CTkLabel(frame, text="", width=32, height=32, corner_radius=16,
                                  fg_color=BORDER, font=ctk.CTkFont("Segoe UI", 13, "bold"))
        row["num"].grid(row=0, column=0, padx=(18, 10), pady=20)

        self.entry(frame, row["user"], "User").grid(row=0, column=1, padx=6, sticky="ew")

        pw_wrap = ctk.CTkFrame(frame, fg_color="transparent")
        pw_wrap.grid(row=0, column=2, padx=6, sticky="ew")
        pw_wrap.grid_columnconfigure(0, weight=1)
        pw_entry = self.entry(pw_wrap, row["password"], "Password", show="•")
        pw_entry.grid(row=0, column=0, sticky="ew")
        eye = ctk.CTkButton(pw_wrap, text="👁", width=36, height=38, fg_color=BORDER,
                            hover_color="#343949")
        eye.configure(command=lambda e=pw_entry, b=eye: self.toggle_pw(e, b))
        eye.grid(row=0, column=1, padx=(6, 0))

        self.entry(frame, row["email"], "Email").grid(row=0, column=3, padx=6, sticky="ew")

        ctk.CTkButton(frame, text="Login", width=90, height=38, fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, font=ctk.CTkFont("Segoe UI", 13, "bold"),
                      command=lambda r=row: self.login(r)).grid(row=0, column=4, padx=(10, 6))
        ctk.CTkButton(frame, text="✕", width=38, height=38, fg_color="#3a1a1f",
                      hover_color="#4f2229", text_color=RED,
                      font=ctk.CTkFont("Segoe UI", 14, "bold"),
                      command=lambda r=row: self.remove_row(r)).grid(row=0, column=5, padx=(0, 18))

        self.rows.append(row)
        self.renumber()
        if save:
            self.save_data()
            self.after(50, lambda: self.accounts._parent_canvas.yview_moveto(1.0))

    def remove_row(self, row):
        if row not in self.rows:
            return
        self.rows.remove(row)
        row["frame"].destroy()
        for i, r in enumerate(self.rows):  # close the gap
            r["frame"].grid(row=i, column=0, sticky="ew", padx=8, pady=6)
        self.renumber()
        self.save_data()

    def renumber(self):
        for i, r in enumerate(self.rows, start=1):
            r["num"].configure(text=str(i))


    def log(self, msg, tag="info"):
        stamp = datetime.now().strftime("%H:%M:%S")

        def _write():
            self.output.configure(state="normal")
            self.output.insert("end", f"[{stamp}] {msg}\n", tag)
            self.output.see("end")
            self.output.configure(state="disabled")

        self.after(0, _write)  

    def clear_log(self):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.configure(state="disabled")


    def refresh_cli_status(self):
        ok = (Path(self.cli_folder.get()) / CLI_NAME).exists()
        self.status_dot.configure(text_color=GREEN if ok else RED)
        self.path_label.configure(text_color="white" if ok else RED)

    def cli_exe(self):
        exe = Path(self.cli_folder.get()) / CLI_NAME
        if not exe.exists():
            self.log(f"{CLI_NAME} not found in {self.cli_folder.get()} - pick the folder first.", "err")
            return None
        return str(exe)

    def run(self, args, label=None, stdin_text=None, cwd=None):
        self.log(f"> {label or ' '.join(args)}", "cmd")
        try:
            r = subprocess.run(args, input=stdin_text, capture_output=True, text=True,
                               timeout=60, creationflags=NO_WINDOW, cwd=cwd)
            out = (r.stdout + r.stderr).strip()
            if out:
                self.log(out, "out" if r.returncode == 0 else "err")
            return r.returncode
        except Exception as ex:
            self.log(f"Error: {ex}", "err")
            return -1

    def in_thread(self, fn, *args):
        threading.Thread(target=fn, args=args, daemon=True).start()


    def choose_cli(self):
        current = self.cli_folder.get()
        folder = filedialog.askdirectory(
            title="Select the folder containing windscribe-cli.exe",
            initialdir=current if Path(current).exists() else None,
        )
        if not folder:
            return
        self.cli_folder.set(str(Path(folder)))
        self.save_data()
        self.refresh_cli_status()
        if (Path(folder) / CLI_NAME).exists():
            self.log(f"CLI folder set: {folder}", "ok")
        else:
            self.log(f"{CLI_NAME} was not found in {folder}", "err")


    def windscribe_processes(self):
        """Names of running processes that look Windscribe-related."""
        try:
            r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True,
                               text=True, creationflags=NO_WINDOW, timeout=30)
        except Exception as ex:
            self.log(f"Could not list processes: {ex}", "err")
            return []
        names = set()
        for row in csv.reader(r.stdout.splitlines()):
            if row and any(k in row[0].lower() for k in PROCESS_KEYWORDS):
                names.add(row[0])
        return sorted(names)

    def kill_windscribe(self):
        """Stop the Windscribe service, then force-quit every related process."""
        self.log("Quitting Windscribe...", "info")

        self.run(["sc", "stop", SERVICE_NAME])
        time.sleep(1)

        names = self.windscribe_processes()
        if not names:
            self.log("No Windscribe processes running.", "info")
            return
        for name in names:
            self.run(["taskkill", "/F", "/T", "/IM", name])
        time.sleep(1)

        left = self.windscribe_processes()
        if left:
            self.log("Still running: " + ", ".join(left) +
                     "  (try running WSL as administrator)", "err")
        else:
            self.log("Windscribe fully closed.", "ok")

    def open_app(self):
        self.in_thread(self._open_app)

    def _open_app(self):
        exe = Path(self.cli_folder.get()) / APP_EXE
        if not exe.exists():
            self.log(f"{APP_EXE} not found in {self.cli_folder.get()}", "err")
            return
        if any(n.lower() == APP_EXE.lower() for n in self.windscribe_processes()):
            self.log("Windscribe is already running.", "info")
            return
        self.run(["sc", "start", SERVICE_NAME])  
        time.sleep(1)
        try:
            subprocess.Popen([str(exe)], cwd=str(exe.parent), creationflags=DETACHED,
                             close_fds=True)
            self.log("Windscribe started.", "ok")
        except Exception as ex:
            self.log(f"Could not start Windscribe: {ex}", "err")

    def clean(self):
        self.in_thread(self._clean)

    def _clean(self):
        self.kill_windscribe()
        self.run(CLEAN_COMMANDS[0])
        time.sleep(2)
        self.run(CLEAN_COMMANDS[1])
        self.log("Clean finished.", "ok")

    def logout(self):
        exe = self.cli_exe()
        if exe:
            self.in_thread(self._logout, exe)

    def _logout(self, exe):
        code = self.run([exe, "logout"], cwd=str(Path(exe).parent))
        self.log("Logged out." if code == 0 else "Logout failed.", "ok" if code == 0 else "err")

    def login(self, row):
        exe = self.cli_exe()
        if not exe:
            return
        n = self.rows.index(row) + 1
        user, pw = row["user"].get(), row["password"].get()
        if not user or not pw:
            self.log(f"Account {n}: fill in user and password first.", "err")
            return
        self.in_thread(self._login, n, exe, user, pw)

    def _login(self, n, exe, user, pw):
        cwd = str(Path(exe).parent)

        code = self.run([exe, "login", user, pw], label=f"{exe} login {user} ***", cwd=cwd)
        if code != 0:
            self.log("Retrying with interactive prompts...")
            code = self.run([exe, "login"], stdin_text=f"{user}\n{pw}\n", cwd=cwd)
        if code == 0:
            self.log(f"Account {n}: login OK.", "ok")
        else:
            self.log(f"Account {n}: login failed.", "err")


if __name__ == "__main__":
    WSL().mainloop()
