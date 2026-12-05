"""Janela do Batata Rob Run: gráfico batata via driver NVIDIA ou config do jogo (qualquer placa)."""
import ctypes
import sys
import tkinter as tk
from tkinter import messagebox

import game_settings
import potato

BG = "#14161a"
CARD = "#1e2127"
FG = "#e8e8e8"
MUTED = "#8a8f98"
ACCENT = "#76b900"
SELECTED_FG = "#0b0d10"
VERSION = "1.0.0"
LEVEL_ORDER = ["off", "leve", "medio", "full"]
LABELS = potato.LEVEL_LABELS

NVIDIA_DESC = {
    "off": "Driver normal. Remove tudo que o app colocou no perfil do jogo.",
    "leve": "Texturas um pouco mais lisas. Quase não muda o visual.",
    "medio": "Paredes, chão e placas bem mais lisos.",
    "full": "Batata total: texturas quase sem detalhe.",
}
GAME_DESC = {
    "off": "Volta as opções do jogo exatamente como estavam.",
    "leve": "Texturas na metade da resolução.",
    "medio": "Texturas em 1/4, sem sombras, grama e água no baixo.",
    "full": "Texturas em 1/8, sem sombras, sem HDR, sem luzes extras.",
}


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


class LevelSection(tk.Frame):
    def __init__(self, master, title, subtitle, descriptions, get_status, apply_fn,
                 unavailable_msg, success_hint, on_error):
        super().__init__(master, bg=CARD, padx=16, pady=12)
        self.descriptions = descriptions
        self.get_status = get_status
        self.apply_fn = apply_fn
        self.unavailable_msg = unavailable_msg
        self.success_hint = success_hint
        self.on_error = on_error
        self.current = None
        self.buttons = {}

        tk.Label(self, text=title, bg=CARD, fg=FG, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(self, text=subtitle, bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")

        row = tk.Frame(self, bg=CARD)
        row.pack(pady=(10, 6), anchor="w")
        for i, key in enumerate(LEVEL_ORDER):
            b = tk.Button(row, text=LABELS[key], width=10, height=2, font=("Segoe UI", 10, "bold"),
                          relief="flat", bd=0, cursor="hand2", bg=BG, fg=FG,
                          activebackground=ACCENT, activeforeground=SELECTED_FG,
                          command=lambda k=key: self.select(k))
            b.grid(row=0, column=i, padx=(0, 6))
            b.bind("<Enter>", lambda e, k=key: self.desc.config(text=self.descriptions[k]))
            b.bind("<Leave>", lambda e: self.show_desc())
            self.buttons[key] = b

        self.desc = tk.Label(self, text="", bg=CARD, fg=FG, font=("Segoe UI", 9))
        self.desc.pack(anchor="w")
        self.status = tk.Label(self, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 8),
                               justify="left", wraplength=440)
        self.status.pack(anchor="w", pady=(4, 0))

    def show_desc(self):
        self.desc.config(text=self.descriptions.get(self.current, ""))

    def refresh(self):
        try:
            level, info = self.get_status()
        except Exception as e:
            level, info = None, f"{self.unavailable_msg}\n({e})"
        if level is None:
            for b in self.buttons.values():
                b.config(state="disabled", bg=BG, fg=MUTED, cursor="arrow")
            self.desc.config(text="")
            self.status.config(text=info or self.unavailable_msg)
            return
        self.current = level if level in self.buttons else None
        for key, b in self.buttons.items():
            on = key == self.current
            b.config(state="normal", bg=ACCENT if on else BG, fg=SELECTED_FG if on else FG)
        self.show_desc()
        self.status.config(text=f"{info}   •   Atual: {LABELS.get(level, level)}")

    def select(self, key):
        if key == self.current:
            return
        try:
            self.apply_fn(key)
        except Exception as e:
            self.on_error(e)
            return
        self.refresh()
        msg = "Voltou ao normal." if key == "off" else f"'{LABELS[key]}' ativado."
        messagebox.showinfo("Pronto", f"{msg}\n{self.success_hint}")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Batata Rob Run v{VERSION}")
        self.configure(bg=BG)
        self.resizable(False, False)

        tk.Label(self, text="🥔 Batata Rob Run", bg=BG, fg=FG,
                 font=("Segoe UI", 18, "bold")).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(self, text="Pode usar só um ou os dois juntos. Nenhum arquivo do jogo é alterado.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(padx=20, anchor="w")

        self.nvidia = LevelSection(
            self, "Driver NVIDIA", "Perfil do jogo no driver (igual ao NVIDIA Profile Inspector)",
            NVIDIA_DESC, self.nvidia_status, potato.apply,
            "Placa NVIDIA não encontrada. Use a opção 'Config do jogo' abaixo.",
            "Se o Rob Run estiver aberto, feche e abra de novo.", self.on_error)
        self.nvidia.pack(padx=20, pady=(14, 8), fill="x")

        self.game = LevelSection(
            self, "Config do jogo — qualquer placa (NVIDIA, AMD, Intel)",
            "Muda as opções gráficas salvas do Rob Run. O jogo precisa estar fechado.",
            GAME_DESC, self.game_status,
            lambda k: game_settings.apply(k, check_running=potato.game_running),
            "Configurações do Rob Run não encontradas. Abra o jogo uma vez e feche.",
            "Pode abrir o Rob Run.", self.on_error)
        self.game.pack(padx=20, pady=(0, 8), fill="x")

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(padx=20, pady=(2, 16), fill="x")
        self.restore_btn = tk.Button(
            bottom, text="Restaurar backup do driver NVIDIA", relief="flat", bd=0, bg=BG, fg=MUTED,
            activebackground=BG, activeforeground=FG, cursor="hand2",
            font=("Segoe UI", 9, "underline"), command=self.on_restore)
        self.restore_btn.pack(side="left")

        self.nvidia.refresh()
        self.game.refresh()
        if self.nvidia.current is None:
            self.restore_btn.pack_forget()

    @staticmethod
    def nvidia_status():
        level, profile = potato.status()
        return level, f"Perfil: {profile or '(será criado ao ativar)'}"

    @staticmethod
    def game_status():
        level = game_settings.status()
        n = len(game_settings.settings_files())
        return level, (f"{n} arquivo(s) de configuração encontrado(s)" if level else None)

    def on_error(self, e):
        if isinstance(e, game_settings.GameRunningError):
            messagebox.showwarning("Feche o jogo", str(e))
            return
        if isinstance(e, (OSError, RuntimeError)) and not is_admin() and "nvapi" in type(e).__module__:
            if messagebox.askyesno("Precisa de administrador",
                                   f"Não consegui gravar:\n{e}\n\nAbrir o app como administrador?"):
                relaunch_as_admin()
            return
        messagebox.showerror("Erro", str(e))

    def on_restore(self):
        if not potato.ORIGINAL_BACKUP.exists():
            messagebox.showinfo("Backup", "Ainda não há backup. Ele é criado na primeira vez que "
                                          "você ativa o modo batata do driver.")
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
        self.nvidia.refresh()
        messagebox.showinfo("Pronto", "Perfis do driver restaurados do backup.")


if __name__ == "__main__":
    App().mainloop()
