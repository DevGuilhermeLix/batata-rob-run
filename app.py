"""Janela do Batata Rob Run: gráfico batata pelo perfil do driver NVIDIA.

Não mexe em nenhum arquivo do jogo (nem na pasta do jogo, nem nas opções salvas).
"""
import ctypes
import sys
import tkinter as tk
from tkinter import messagebox

import potato

BG = "#14161a"
CARD = "#1e2127"
FG = "#e8e8e8"
MUTED = "#8a8f98"
ACCENT = "#76b900"
SELECTED_FG = "#0b0d10"
VERSION = "1.1.0"
LEVEL_ORDER = ["off", "leve", "medio", "full"]
LABELS = potato.LEVEL_LABELS

NVIDIA_DESC = {
    "off": "Driver normal. Remove tudo que o app colocou no perfil do jogo.",
    "leve": "Texturas um pouco mais lisas. Quase não muda o visual.",
    "medio": "Paredes, chão e placas bem mais lisos.",
    "full": "Batata total: texturas quase sem detalhe.",
}

NO_NVIDIA_MSG = (
    "Placa NVIDIA não encontrada. O modo batata deste app só funciona em placas NVIDIA.\n\n"
    "Placa AMD: abra o AMD Software (Adrenalin) → Jogos → Rob Run e coloque "
    "\"Qualidade da filtragem de textura\" em Desempenho. Mudando dentro do perfil do "
    "Rob Run, vale só para esse jogo."
)


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    args = sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv
    params = " ".join(f'"{a}"' for a in args)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
    sys.exit(0)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Batata Rob Run v{VERSION}")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.current = None
        self.buttons = {}

        tk.Label(self, text="🥔 Batata Rob Run", bg=BG, fg=FG,
                 font=("Segoe UI", 18, "bold")).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(self, text="Gráfico batata pelo driver NVIDIA. Nenhum arquivo do jogo é alterado.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(padx=20, anchor="w")

        card = tk.Frame(self, bg=CARD, padx=16, pady=12)
        card.pack(padx=20, pady=(14, 8), fill="x")
        tk.Label(card, text="Driver NVIDIA", bg=CARD, fg=FG,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(card, text="Perfil do Rob Run no driver (igual ao NVIDIA Profile Inspector). "
                            "Só afeta o Rob Run.",
                 bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")

        row = tk.Frame(card, bg=CARD)
        row.pack(pady=(10, 6), anchor="w")
        for i, key in enumerate(LEVEL_ORDER):
            b = tk.Button(row, text=LABELS[key], width=10, height=2, font=("Segoe UI", 10, "bold"),
                          relief="flat", bd=0, cursor="hand2", bg=BG, fg=FG,
                          activebackground=ACCENT, activeforeground=SELECTED_FG,
                          command=lambda k=key: self.select(k))
            b.grid(row=0, column=i, padx=(0, 6))
            b.bind("<Enter>", lambda e, k=key: self.desc.config(text=NVIDIA_DESC[k]))
            b.bind("<Leave>", lambda e: self.show_desc())
            self.buttons[key] = b

        self.desc = tk.Label(card, text="", bg=CARD, fg=FG, font=("Segoe UI", 9))
        self.desc.pack(anchor="w")
        self.status = tk.Label(card, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 9),
                               justify="left", wraplength=440)
        self.status.pack(anchor="w", pady=(4, 0))

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(padx=20, pady=(2, 16), fill="x")
        self.restore_btn = tk.Button(
            bottom, text="Restaurar backup do driver NVIDIA", relief="flat", bd=0, bg=BG, fg=MUTED,
            activebackground=BG, activeforeground=FG, cursor="hand2",
            font=("Segoe UI", 9, "underline"), command=self.on_restore)
        self.restore_btn.pack(side="left")

        self.refresh()

    # ------------------------------------------------------------------
    def show_desc(self):
        self.desc.config(text=NVIDIA_DESC.get(self.current, ""))

    def refresh(self):
        try:
            level, profile = potato.status()
        except Exception:
            for b in self.buttons.values():
                b.config(state="disabled", bg=BG, fg=MUTED, cursor="arrow")
            self.desc.config(text="")
            self.status.config(text=NO_NVIDIA_MSG, fg=FG)
            self.restore_btn.pack_forget()
            return
        self.current = level if level in self.buttons else None
        for key, b in self.buttons.items():
            on = key == self.current
            b.config(state="normal", bg=ACCENT if on else BG, fg=SELECTED_FG if on else FG)
        self.show_desc()
        self.status.config(
            text=f"Perfil: {profile or '(será criado ao ativar)'}   •   "
                 f"Atual: {LABELS.get(level, level)}", fg=MUTED)

    def select(self, key):
        if key == self.current:
            return
        try:
            potato.apply(key)
        except Exception as e:
            self.on_error(e)
            return
        self.refresh()
        msg = "Voltou ao normal." if key == "off" else f"'{LABELS[key]}' ativado."
        if potato.game_running():
            msg += "\nO Rob Run está aberto: feche e abra de novo para valer."
        else:
            msg += "\nPode abrir o Rob Run."
        messagebox.showinfo("Pronto", msg)

    def on_error(self, e):
        if not is_admin():
            if messagebox.askyesno("Precisa de administrador",
                                   f"Não consegui gravar no driver:\n{e}\n\n"
                                   "Abrir o app como administrador?"):
                relaunch_as_admin()
            return
        messagebox.showerror("Erro", str(e))

    def on_restore(self):
        if not potato.ORIGINAL_BACKUP.exists():
            messagebox.showinfo("Backup", "Ainda não há backup. Ele é criado na primeira vez que "
                                          "você ativa o modo batata.")
            return
        if not messagebox.askyesno(
            "Restaurar backup",
            "Isso volta TODOS os perfis do driver NVIDIA (de todos os jogos) para como estavam "
            "antes da primeira vez que você usou este app.\n\nContinuar?"):
            return
        try:
            potato.restore_backup()
        except Exception as e:
            self.on_error(e)
            return
        self.refresh()
        messagebox.showinfo("Pronto", "Perfis do driver restaurados do backup.")


if __name__ == "__main__":
    App().mainloop()
