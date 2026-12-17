"""Ventana de ft_otp (bonus: "creation of a graphic interface").

Es un cliente del mismo módulo que usa la línea de comandos: aquí no se calcula
ningún OTP, se llama a ``hotp.totp()`` y se pinta.  Eso es a propósito —si la
GUI tuviera su propia copia del algoritmo, tendríamos dos programas que mantener
y dos formas de equivocarse— y además permite que ``-g`` y ``-k`` sigan
funcionando en un servidor sin pantalla.

tkinter viene con Python, así que la ventana no añade dependencias.
"""

import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import hotp as otp
from . import qr, vault

TICK_MS = 200
FONT_CODE = ("Consolas", 34, "bold")
FONT_SMALL = ("TkDefaultFont", 9)


class OtpWindow(tk.Tk):
    def __init__(self, key_path=None, passphrase_file=None):
        super().__init__()
        self.title("ft_otp")
        self.resizable(False, False)
        self.seed = None
        self.key_path = None
        self.passphrase_file = passphrase_file
        self._code = None
        self._job = None

        self._build()
        if key_path and os.path.isfile(key_path):
            self.after(TICK_MS, lambda: self.open_key(key_path))

    # -- interfaz ----------------------------------------------------------

    def _build(self):
        frame = tk.Frame(self, padx=18, pady=14)
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="one-time password", font=FONT_SMALL,
                 fg="#666666").pack()
        self.code_label = tk.Label(frame, text="--- ---", font=FONT_CODE)
        self.code_label.pack(pady=(2, 8))

        self.progress = ttk.Progressbar(frame, length=240, maximum=otp.STEP)
        self.progress.pack()
        self.remaining = tk.Label(frame, text="no key loaded", font=FONT_SMALL,
                                  fg="#666666")
        self.remaining.pack(pady=(2, 10))

        buttons = tk.Frame(frame)
        buttons.pack()
        tk.Button(buttons, text="Open key...", width=13,
                  command=self.choose_key).pack(side="left", padx=3)
        tk.Button(buttons, text="Show QR", width=9,
                  command=self.show_qr).pack(side="left", padx=3)
        tk.Button(buttons, text="Save QR", width=11,
                  command=self.save_qr).pack(side="left", padx=3)

        self.status = tk.Label(frame, text="", font=FONT_SMALL, fg="#8a2b2b")
        self.status.pack(pady=(10, 0))

    # -- acciones ----------------------------------------------------------

    def choose_key(self):
        path = filedialog.askopenfilename(
            parent=self, title="Open ft_otp.key",
            filetypes=[("ft_otp key", "*.key"), ("All files", "*")])
        if path:
            self.open_key(path)

    def open_key(self, path):
        passphrase = self._ask_passphrase()
        if passphrase is None:
            return
        try:
            self.seed = vault.decrypt(vault.read(path), passphrase)
        except (vault.VaultError, OSError) as exc:
            self.status.config(text=str(exc))
            return
        self.key_path = path
        self.status.config(text="")
        self._code = None
        self._schedule()

    def _ask_passphrase(self):
        if self.passphrase_file:
            try:
                with open(self.passphrase_file, "r", encoding="utf-8") as handle:
                    return handle.read().rstrip("\r\n")
            except OSError as exc:
                messagebox.showerror("ft_otp", str(exc), parent=self)
                return None
        from_env = os.environ.get("FT_OTP_PASSPHRASE")
        if from_env:
            return from_env
        return simpledialog.askstring("ft_otp", "Passphrase for ft_otp.key:",
                                      show="*", parent=self)

    def show_qr(self):
        if self.seed is None:
            return
        uri = otp.provisioning_uri(self.seed)
        window = tk.Toplevel(self)
        window.title("QR")
        image = tk.PhotoImage(data=qr.png_data_uri(uri, scale=6))
        label = tk.Label(window, image=image)
        label.image = image                     # que no lo recoja el GC
        label.pack(padx=10, pady=10)

    def save_qr(self):
        if self.seed is None:
            return
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".png",
            filetypes=[("PNG", "*.png")], initialfile="ft_otp.png")
        if not path:
            return
        try:
            qr.write_png(path, otp.provisioning_uri(self.seed))
        except OSError as exc:
            messagebox.showerror("ft_otp", str(exc), parent=self)

    # -- reloj -------------------------------------------------------------

    def _schedule(self):
        if self._job is not None:
            self.after_cancel(self._job)
        self._tick()

    def _tick(self):
        if self.seed is None:
            return
        now = time.time()
        code = otp.totp(self.seed, at=now)
        if code != self._code:
            self._code = code
            self.code_label.config(text=" ".join((code[:3], code[3:])))
        left = otp.seconds_left(at=now)
        self.progress["value"] = left
        self.remaining.config(text="%d s left" % left)
        self._job = self.after(TICK_MS, self._tick)

    def destroy(self):
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        super().destroy()


def run(key_path, passphrase_file=None):
    """Abre la ventana. Devuelve 0 al cerrarla, 1 si no hay pantalla."""
    try:
        window = OtpWindow(key_path, passphrase_file)
    except tk.TclError as exc:
        print("ft_otp: error: cannot open a window (%s)" % exc)
        return 1
    window.mainloop()
    return 0
