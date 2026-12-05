"""
Lógica do "modo batata" para o Rob Run, via perfil do driver NVIDIA.

O que é alterado no perfil do jogo (nada nos arquivos do jogo):
  * Texture filtering - LOD Bias (DX)        -> positivo (texturas borradas/lisas)
  * Texture filtering - Driver Controlled LOD Bias -> Off (senão o bias manual é ignorado)
  * Texture filtering - Quality              -> High performance

Uso pela linha de comando:
  python potato.py status
  python potato.py leve|medio|full|off
"""
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from nvapi_drs import DrsSession

GAME_EXE = "ROB RUN.exe"
FALLBACK_PROFILE = "Rob Run (Batata)"

LOD_BIAS_DX = 0x00738E8F
DRIVER_CONTROLLED_LOD = 0x00638E8F
TEXTURE_QUALITY = 0x00CE2691

QUALITY_HIGH_PERFORMANCE = 0x14

# LOD bias em passos de 1/8 (0x18 = +3.000)
LEVELS = {
    "leve": 3,
    "medio": 7,
    "full": 15,
}
LEVEL_LABELS = {"off": "Desligado", "leve": "Leve", "medio": "Médio", "full": "Full"}
OUR_SETTINGS = (LOD_BIAS_DX, DRIVER_CONTROLLED_LOD, TEXTURE_QUALITY)

DATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / "BatataRobRun"
ORIGINAL_BACKUP = DATA_DIR / "backup-original.nvdrs"


def _profile_for_game(s, create=False):
    hp = s.find_application(GAME_EXE)
    if hp:
        return hp
    if not create:
        return None
    hp = s.find_profile(FALLBACK_PROFILE) or s.create_profile(FALLBACK_PROFILE)
    s.add_application(hp, GAME_EXE.lower(), "Rob Run")
    return hp


def _bias_to_level(raw):
    if raw is None:
        return "off"
    signed = raw - (1 << 32) if raw & 0x80000000 else raw
    bias = signed / 8
    for name, value in LEVELS.items():
        if abs(bias - value) < 0.01:
            return name
    return f"personalizado ({bias:+.3f})"


def status():
    """Retorna (nivel, nome_do_perfil)."""
    with DrsSession() as s:
        hp = _profile_for_game(s)
        if not hp:
            return "off", None
        name = s.profile_info(hp).profileName
        return _bias_to_level(s.get_dword(hp, LOD_BIAS_DX)), name


def ensure_backup():
    """Salva uma cópia de TODOS os perfis do driver uma única vez (antes da 1ª mudança)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if ORIGINAL_BACKUP.exists():
        return ORIGINAL_BACKUP, False
    with DrsSession() as s:
        s.save_to_file(ORIGINAL_BACKUP)
    return ORIGINAL_BACKUP, True


def apply(level):
    level = level.lower()
    if level == "off":
        with DrsSession() as s:
            hp = _profile_for_game(s)
            if not hp:
                return
            info = s.profile_info(hp)
            if info.profileName == FALLBACK_PROFILE:
                s.delete_profile(hp)
            else:
                for sid in OUR_SETTINGS:
                    s.delete_setting(hp, sid)
            s.save()
        return

    if level not in LEVELS:
        raise ValueError(f"Nível inválido: {level}")
    ensure_backup()
    with DrsSession() as s:
        hp = _profile_for_game(s, create=True)
        s.set_dword(hp, DRIVER_CONTROLLED_LOD, 0)
        s.set_dword(hp, LOD_BIAS_DX, LEVELS[level] * 8)
        s.set_dword(hp, TEXTURE_QUALITY, QUALITY_HIGH_PERFORMANCE)
        s.save()


def restore_backup():
    """Volta TODOS os perfis do driver para como estavam no backup original."""
    if not ORIGINAL_BACKUP.exists():
        raise FileNotFoundError("Nenhum backup encontrado ainda.")
    # backup do estado atual também, por segurança
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    with DrsSession() as s:
        s.save_to_file(DATA_DIR / f"antes-de-restaurar-{stamp}.nvdrs")
        s.load_from_file(ORIGINAL_BACKUP)
        s.save()


def game_running():
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {GAME_EXE}", "/NH"],
            capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
        return GAME_EXE.lower() in out.lower()
    except Exception:
        return False


if __name__ == "__main__":
    cmd = sys.argv[1].lower() if len(sys.argv) > 1 else "status"
    if cmd != "status":
        apply(cmd)
    lvl, prof = status()
    print(f"Perfil: {prof or '(nenhum)'} | Modo batata: {LEVEL_LABELS.get(lvl, lvl)}")
