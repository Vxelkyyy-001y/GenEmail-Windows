import base64
import hashlib
import json
import os
import random
import re
import sqlite3
import string
import webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

import customtkinter as ctk
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

APP_NAME = "MailGen Manager"
APP_DIR = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "MailGenManager"
DB_PATH = APP_DIR / "mailgen.db"
CONFIG_PATH = APP_DIR / "vault.json"
GOOGLE_SIGNUP_URL = "https://accounts.google.com/signup"

FIRST_NAMES = [
    "Doni", "Rian", "Arif", "Bima", "Adit", "Rizky", "Fajar", "Dimas",
    "Raka", "Bagas", "Nanda", "Rafi", "Ilham", "Farhan", "Rendi", "Yoga",
    "Aldi", "Rizal", "Hendra", "Bayu", "Kevin", "Reza", "Tio", "Galih",
    "Niko", "Andi", "Ayu", "Nadia", "Putri", "Salsa", "Dina", "Mira",
    "Citra", "Rani", "Intan", "Nisa", "Lia", "Vina", "Tasya", "Anisa",
]


def derive_key(password: str, salt: bytes) -> bytes:
    """Derive a Fernet key from the user's vault master password."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=600_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))


def load_or_create_vault(root: tk.Tk) -> Fernet | None:
    APP_DIR.mkdir(parents=True, exist_ok=True)

    if not CONFIG_PATH.exists():
        while True:
            password = simpledialog.askstring(
                "Buat Master Password",
                "Buat master password untuk mengunci data aplikasi ini:\n\n"
                "Gunakan password yang kuat dan jangan sampai lupa.",
                show="*",
                parent=root,
            )
            if password is None:
                return None
            if len(password) < 10:
                messagebox.showwarning("Terlalu pendek", "Master password minimal 10 karakter.", parent=root)
                continue
            confirm = simpledialog.askstring(
                "Konfirmasi Master Password",
                "Masukkan ulang master password:",
                show="*",
                parent=root,
            )
            if confirm is None:
                return None
            if password != confirm:
                messagebox.showerror("Tidak cocok", "Master password tidak sama.", parent=root)
                continue

            salt = os.urandom(16)
            key = derive_key(password, salt)
            verifier = hashlib.sha256(key).hexdigest()
            CONFIG_PATH.write_text(
                json.dumps({"salt": base64.b64encode(salt).decode(), "verifier": verifier}, indent=2),
                encoding="utf-8",
            )
            return Fernet(key)

    try:
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        salt = base64.b64decode(config["salt"])
        expected_verifier = config["verifier"]
    except Exception:
        messagebox.showerror(
            "Vault rusak",
            "File pengaturan keamanan tidak dapat dibaca. Data tidak dihapus.\n"
            f"Lokasi: {CONFIG_PATH}",
            parent=root,
        )
        return None

    for attempt in range(3):
        password = simpledialog.askstring(
            "Buka MailGen Manager",
            f"Masukkan master password vault (percobaan {attempt + 1}/3):",
            show="*",
            parent=root,
        )
        if password is None:
            return None
        key = derive_key(password, salt)
        if hashlib.sha256(key).hexdigest() == expected_verifier:
            return Fernet(key)
        messagebox.showerror("Password salah", "Master password tidak benar.", parent=root)

    return None


def init_database() -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                birth_date TEXT DEFAULT '',
                password_token TEXT NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )
        conn.commit()


def random_name() -> str:
    return random.choice(FIRST_NAMES)


def make_email(name: str) -> str:
    base = re.sub(r"[^a-z0-9]", "", name.lower()) or random_name().lower()
    return f"{base}{random.randint(10, 9999)}@gmail.com"


def make_password(name: str) -> str:
    base = re.sub(r"[^A-Za-z]", "", name.title()) or "User"
    number = random.randint(100, 9999)
    tail = "".join(random.SystemRandom().choices(string.ascii_letters + string.digits, k=4))
    return f"{base}#{number}!{tail}"


class MailGenApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.cancelled = False
        self.title(APP_NAME)
        self.geometry("1180x760")
        self.minsize(960, 640)
        self.configure(fg_color="#F5F8FC")

        self.withdraw()
        self.vault = load_or_create_vault(self)
        if self.vault is None:
            self.cancelled = True
            self.destroy()
            return
        init_database()
        self.deiconify()

        self.current_page = "Dashboard"
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color="#FFFFFF", border_width=1, border_color="#E6ECF4")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color="#F5F8FC")
        self.content.pack(side="right", fill="both", expand=True)

        self.build_sidebar()
        self.show_page("Dashboard")

    def db(self):
        return sqlite3.connect(DB_PATH)

    def get_records(self):
        with self.db() as conn:
            conn.row_factory = sqlite3.Row
            return conn.execute("SELECT * FROM accounts ORDER BY id DESC").fetchall()

    def decrypt_password(self, token: str) -> str:
        return self.vault.decrypt(token.encode("ascii")).decode("utf-8")

    def build_sidebar(self):
        ctk.CTkLabel(
            self.sidebar, text="MailGen", font=ctk.CTkFont(size=25, weight="bold"), text_color="#172B4D"
        ).pack(anchor="w", padx=22, pady=(28, 2))
        ctk.CTkLabel(
            self.sidebar, text="MANAGER", font=ctk.CTkFont(size=11, weight="bold"), text_color="#7C8BA1"
        ).pack(anchor="w", padx=24, pady=(0, 30))

        self.nav_buttons = {}
        for label in ["Dashboard", "Generator", "Email Manager", "Notes", "Settings"]:
            button = ctk.CTkButton(
                self.sidebar,
                text=label,
                anchor="w",
                height=43,
                corner_radius=10,
                fg_color="transparent",
                hover_color="#EAF2FF",
                text_color="#40516B",
                font=ctk.CTkFont(size=14, weight="bold" if label == "Dashboard" else "normal"),
                command=lambda page=label: self.show_page(page),
            )
            button.pack(fill="x", padx=13, pady=4)
            self.nav_buttons[label] = button

        ctk.CTkFrame(self.sidebar, fg_color="transparent").pack(expand=True, fill="both")
        ctk.CTkLabel(
            self.sidebar, text="Local encrypted vault", font=ctk.CTkFont(size=11), text_color="#8A98AB"
        ).pack(anchor="w", padx=20, pady=(0, 5))
        ctk.CTkLabel(
            self.sidebar, text="Version 1.0", font=ctk.CTkFont(size=11), text_color="#A0AABA"
        ).pack(anchor="w", padx=20, pady=(0, 20))

    def clear_content(self):
        for child in self.content.winfo_children():
            child.destroy()

    def page_header(self, title: str, subtitle: str):
        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(28, 18))
        ctk.CTkLabel(header, text=title, font=ctk.CTkFont(size=27, weight="bold"), text_color="#172B4D").pack(anchor="w")
        ctk.CTkLabel(header, text=subtitle, font=ctk.CTkFont(size=13), text_color="#718096").pack(anchor="w", pady=(5, 0))

    def show_page(self, page: str):
        self.current_page = page
        for label, button in self.nav_buttons.items():
            active = label == page
            button.configure(fg_color="#EAF2FF" if active else "transparent", text_color="#2563EB" if active else "#40516B")
        self.clear_content()
        {
            "Dashboard": self.page_dashboard,
            "Generator": self.page_generator,
            "Email Manager": self.page_manager,
            "Notes": self.page_notes,
            "Settings": self.page_settings,
        }[page]()

    def stat_card(self, parent, title, value, note):
        card = ctk.CTkFrame(parent, fg_color="#FFFFFF", corner_radius=14, border_width=1, border_color="#E7EDF5")
        card.pack(side="left", fill="both", expand=True, padx=7)
        ctk.CTkLabel(card, text=title, text_color="#718096", font=ctk.CTkFont(size=13)).pack(anchor="w", padx=18, pady=(17, 3))
        ctk.CTkLabel(card, text=str(value), text_color="#172B4D", font=ctk.CTkFont(size=29, weight="bold")).pack(anchor="w", padx=18)
        ctk.CTkLabel(card, text=note, text_color="#98A4B5", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=18, pady=(2, 16))

    def page_dashboard(self):
        self.page_header("Dashboard", "Ringkasan data generator dan catatan lokal kamu.")
        records = self.get_records()
        row = ctk.CTkFrame(self.content, fg_color="transparent")
        row.pack(fill="x", padx=23)
        self.stat_card(row, "Total data tersimpan", len(records), "Catatan di perangkat ini")
        self.stat_card(row, "Kandidat Gmail", sum(1 for r in records if r["email"].endswith("@gmail.com")), "Alamat belum tentu tersedia")
        self.stat_card(row, "Vault", "Aktif", "Password dienkripsi")

        panel = ctk.CTkFrame(self.content, fg_color="#FFFFFF", corner_radius=16, border_width=1, border_color="#E7EDF5")
        panel.pack(fill="x", padx=30, pady=22)
        ctk.CTkLabel(panel, text="Mulai dari sini", font=ctk.CTkFont(size=19, weight="bold"), text_color="#172B4D").pack(anchor="w", padx=22, pady=(20, 6))
        ctk.CTkLabel(panel, text="Buat nama, kandidat alamat email, dan password untuk dicatat.", text_color="#718096").pack(anchor="w", padx=22, pady=(0, 16))
        ctk.CTkButton(panel, text="Buka Generator", height=42, width=180, command=lambda: self.show_page("Generator")).pack(anchor="w", padx=22, pady=(0, 22))

        notice = ctk.CTkFrame(self.content, fg_color="#FFF9E8", corner_radius=12)
        notice.pack(fill="x", padx=30)
        ctk.CTkLabel(
            notice,
            text="Penting: alamat @gmail.com yang dibuat aplikasi ini hanya kandidat. Aplikasi tidak mengecek ketersediaan atau membuat akun Google otomatis. Selesaikan pendaftaran dan verifikasi langsung di Google dengan data yang benar.",
            text_color="#805B12", justify="left", wraplength=850, font=ctk.CTkFont(size=12),
        ).pack(anchor="w", padx=17, pady=14)

    def field(self, parent, label, variable=None, placeholder="", show=None):
        ctk.CTkLabel(parent, text=label, text_color="#43536B", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", pady=(9, 5))
        entry = ctk.CTkEntry(parent, height=40, corner_radius=9, placeholder_text=placeholder, textvariable=variable, show=show)
        entry.pack(fill="x")
        return entry

    def page_generator(self):
        self.page_header("Generator", "Buat data kandidat secara lokal, lalu simpan ke vault terenkripsi.")
        body = ctk.CTkFrame(self.content, fg_color="#FFFFFF", corner_radius=16, border_width=1, border_color="#E7EDF5")
        body.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        inner = ctk.CTkFrame(body, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=24, pady=18)

        self.name_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.birth_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self.name_entry = self.field(inner, "Nama", self.name_var, "Contoh: Doni")
        ctk.CTkButton(inner, text="Buat Nama", width=125, height=34, command=self.generate_name).pack(anchor="e", pady=(6, 0))
        self.email_entry = self.field(inner, "Kandidat Email", self.email_var, "contoh123@gmail.com")
        ctk.CTkButton(inner, text="Buat Email", width=125, height=34, command=self.generate_email).pack(anchor="e", pady=(6, 0))
        self.birth_entry = self.field(inner, "TTL / Tanggal lahir", self.birth_var, "DD-MM-YYYY (isi sesuai data sebenarnya)")
        ctk.CTkLabel(inner, text="Tanggal lahir tidak dibuat secara acak untuk menghindari data usia palsu saat pendaftaran layanan.", text_color="#8A98AB", font=ctk.CTkFont(size=11)).pack(anchor="w", pady=(4, 0))
        self.password_entry = self.field(inner, "Password", self.password_var, "Password yang dibuat aplikasi", show="")
        ctk.CTkButton(inner, text="Buat Password", width=125, height=34, command=self.generate_password).pack(anchor="e", pady=(6, 0))

        buttons = ctk.CTkFrame(inner, fg_color="transparent")
        buttons.pack(fill="x", pady=(20, 0))
        ctk.CTkButton(buttons, text="Simpan ke Notes", height=43, command=self.save_record).pack(side="left")
        ctk.CTkButton(buttons, text="Buka Pendaftaran Google", height=43, fg_color="#FFFFFF", text_color="#2563EB", border_width=1, border_color="#C9D9F4", hover_color="#F0F5FF", command=lambda: webbrowser.open(GOOGLE_SIGNUP_URL)).pack(side="left", padx=10)

    def generate_name(self):
        self.name_var.set(random_name())
        self.email_var.set("")
        self.password_var.set("")

    def generate_email(self):
        name = self.name_var.get().strip()
        if not name:
            name = random_name()
            self.name_var.set(name)
        self.email_var.set(make_email(name))

    def generate_password(self):
        name = self.name_var.get().strip()
        if not name:
            name = random_name()
            self.name_var.set(name)
        self.password_var.set(make_password(name))

    def save_record(self):
        name = self.name_var.get().strip()
        email = self.email_var.get().strip().lower()
        birth = self.birth_var.get().strip()
        password = self.password_var.get()
        if not name or not email or not password:
            messagebox.showwarning("Data belum lengkap", "Isi nama, kandidat email, dan password terlebih dahulu.", parent=self)
            return
        if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email):
            messagebox.showwarning("Format email", "Format alamat email belum valid.", parent=self)
            return
        if birth and not re.fullmatch(r"\d{2}-\d{2}-\d{4}", birth):
            messagebox.showwarning("Format tanggal", "Gunakan format DD-MM-YYYY atau kosongkan.", parent=self)
            return
        token = self.vault.encrypt(password.encode("utf-8")).decode("ascii")
        with self.db() as conn:
            conn.execute(
                "INSERT INTO accounts(name, email, birth_date, password_token, created_at) VALUES (?, ?, ?, ?, ?)",
                (name, email, birth, token, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
        messagebox.showinfo("Tersimpan", "Data berhasil disimpan ke vault lokal yang terenkripsi.", parent=self)
        self.show_page("Email Manager")

    def page_manager(self):
        self.page_header("Email Manager", "Lihat, salin, dan hapus data yang tersimpan.")
        records = self.get_records()
        scroll = ctk.CTkScrollableFrame(self.content, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=23, pady=(0, 20))
        if not records:
            ctk.CTkLabel(scroll, text="Belum ada data. Buka Generator untuk membuat catatan pertama.", text_color="#718096").pack(pady=40)
            return
        for record in records:
            card = ctk.CTkFrame(scroll, fg_color="#FFFFFF", corner_radius=12, border_width=1, border_color="#E7EDF5")
            card.pack(fill="x", padx=7, pady=6)
            info = ctk.CTkFrame(card, fg_color="transparent")
            info.pack(side="left", fill="both", expand=True, padx=16, pady=13)
            ctk.CTkLabel(info, text=record["email"], font=ctk.CTkFont(size=14, weight="bold"), text_color="#172B4D").pack(anchor="w")
            ctk.CTkLabel(info, text=f"Nama: {record['name']}    •    Tanggal: {record['created_at']}", font=ctk.CTkFont(size=11), text_color="#8190A5").pack(anchor="w", pady=(4, 0))
            actions = ctk.CTkFrame(card, fg_color="transparent")
            actions.pack(side="right", padx=12)
            ctk.CTkButton(actions, text="Copy Email", width=90, height=32, command=lambda e=record["email"]: self.copy_text(e, "Email")).pack(side="left", padx=3)
            ctk.CTkButton(actions, text="Copy Password", width=112, height=32, fg_color="#EEF4FF", hover_color="#DDE9FF", text_color="#2563EB", command=lambda r=record: self.copy_password(r)).pack(side="left", padx=3)
            ctk.CTkButton(actions, text="Hapus", width=65, height=32, fg_color="#FFF0F0", hover_color="#FFE0E0", text_color="#C43D3D", command=lambda rid=record["id"]: self.delete_record(rid)).pack(side="left", padx=3)

    def copy_text(self, value: str, label: str):
        self.clipboard_clear()
        self.clipboard_append(value)
        messagebox.showinfo("Disalin", f"{label} berhasil disalin.", parent=self)

    def copy_password(self, record):
        try:
            password = self.decrypt_password(record["password_token"])
            self.copy_text(password, "Password")
        except InvalidToken:
            messagebox.showerror("Gagal membuka", "Password tidak dapat didekripsi.", parent=self)

    def delete_record(self, record_id: int):
        if not messagebox.askyesno("Hapus data", "Hapus catatan ini secara permanen?", parent=self):
            return
        with self.db() as conn:
            conn.execute("DELETE FROM accounts WHERE id = ?", (record_id,))
            conn.commit()
        self.show_page("Email Manager")

    def build_notes_text(self) -> str:
        records = list(reversed(self.get_records()))
        lines = []
        for index, record in enumerate(records, start=1):
            password = self.decrypt_password(record["password_token"])
            lines.append(f"{index}.\nEmail : {record['email']}\nPassword : {password}\n")
        return "\n".join(lines) if lines else "Belum ada catatan."

    def export_txt(self):
        records = self.get_records()
        if not records:
            messagebox.showinfo("Belum ada data", "Belum ada catatan untuk diekspor.", parent=self)
            return
        if not messagebox.askyesno(
            "Ekspor data sensitif",
            "File TXT akan berisi password dalam bentuk teks biasa. Simpan di tempat pribadi dan jangan bagikan. Lanjutkan?",
            parent=self,
        ):
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Simpan catatan email",
            defaultextension=".txt",
            filetypes=[("Text file", "*.txt")],
            initialfile="MailGen_Notes.txt",
        )
        if not path:
            return
        try:
            Path(path).write_text(self.build_notes_text(), encoding="utf-8")
            messagebox.showinfo("Berhasil", f"Catatan berhasil diekspor ke:\n{path}", parent=self)
        except Exception as exc:
            messagebox.showerror("Gagal ekspor", str(exc), parent=self)

    def page_notes(self):
        self.page_header("Notes", "Format catatan sesuai urutan data disimpan; password hanya dibuka setelah vault terbuka.")
        panel = ctk.CTkFrame(self.content, fg_color="#FFFFFF", corner_radius=14, border_width=1, border_color="#E7EDF5")
        panel.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        box = ctk.CTkTextbox(panel, corner_radius=10, fg_color="#FBFCFE", text_color="#26364D", font=ctk.CTkFont(family="Consolas", size=13))
        box.pack(fill="both", expand=True, padx=16, pady=16)
        box.insert("1.0", self.build_notes_text())
        box.configure(state="disabled")
        ctk.CTkButton(panel, text="Download Notes (.txt)", height=42, command=self.export_txt).pack(anchor="e", padx=16, pady=(0, 16))

    def page_settings(self):
        self.page_header("Settings", "Informasi aplikasi dan lokasi penyimpanan lokal.")
        panel = ctk.CTkFrame(self.content, fg_color="#FFFFFF", corner_radius=14, border_width=1, border_color="#E7EDF5")
        panel.pack(fill="x", padx=30, pady=(0, 18))
        ctk.CTkLabel(panel, text="Keamanan vault", font=ctk.CTkFont(size=17, weight="bold"), text_color="#172B4D").pack(anchor="w", padx=20, pady=(18, 8))
        ctk.CTkLabel(panel, text="Password disimpan dalam bentuk terenkripsi dan vault dikunci dengan master password.", text_color="#66768D", wraplength=800, justify="left").pack(anchor="w", padx=20, pady=(0, 12))
        ctk.CTkLabel(panel, text="Lokasi data aplikasi:", font=ctk.CTkFont(weight="bold"), text_color="#43536B").pack(anchor="w", padx=20)
        ctk.CTkLabel(panel, text=str(APP_DIR), text_color="#718096", wraplength=850, justify="left").pack(anchor="w", padx=20, pady=(4, 18))

        warning = ctk.CTkFrame(self.content, fg_color="#FFF9E8", corner_radius=12)
        warning.pack(fill="x", padx=30)
        ctk.CTkLabel(
            warning,
            text="Penting: jangan lupa master password. Aplikasi tidak memiliki fitur pemulihan master password. Ekspor TXT berisi password tanpa enkripsi, jadi simpan file dengan aman.",
            text_color="#805B12", wraplength=850, justify="left",
        ).pack(anchor="w", padx=17, pady=14)


def main():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    app = MailGenApp()
    if not app.cancelled:
        app.mainloop()


if __name__ == "__main__":
    main()
