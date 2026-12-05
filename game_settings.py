"""
Modo batata pela configuração do próprio jogo: funciona em qualquer placa
(NVIDIA, AMD, Intel).

O Rob Run guarda as opções gráficas em JSON em:
  %USERPROFILE%\\AppData\\LocalLow\\Kefir\\ROB RUN\\settings\\settings_steam_*.dat
Mexemos só nesse arquivo de opções (é o mesmo que mudar no menu do jogo),
nunca nos arquivos do jogo. O jogo precisa estar FECHADO, senão ele
sobrescreve o arquivo ao sair.

Uso pela linha de comando:
  python game_settings.py status
  python game_settings.py leve|medio|full|off
"""
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

SETTINGS_DIR = (Path(os.environ.get("USERPROFILE", Path.home()))
                / "AppData" / "LocalLow" / "Kefir" / "ROB RUN" / "settings")
DATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / "BatataRobRun"
ORIGINALS = DATA_DIR / "jogo-valores-originais.json"

TEXTURE_KEY = "global_texture_mipmap_limit"  # Unity: 0 cheia, 1 metade, 2 1/4, 3 1/8

# Cada nível só usa valores que o próprio jogo já grava ("low", "disabled", ...).
_MEDIO = {
    TEXTURE_KEY: 2,
    "cast_shadow_setting": "disabled",
    "settings_grass": "low",
    "grass_vibile_distance_factor_setting": "low",
    "settings_water": "low",
    "anisotropic_filtering": 0,
}
LEVELS = {
    "leve": {TEXTURE_KEY: 1},
    "medio": _MEDIO,
    "full": {
        **_MEDIO,
        TEXTURE_KEY: 3,
        "anti_aliasing_mode_id_setting": "disabled",
        "renderers_culling_preset_id_setting": "low",
        "hdr_setting": False,
        "additional_lights_setting": False,
    },
}
ALL_KEYS = sorted({k for lvl in LEVELS.values() for k in lvl})


class GameRunningError(RuntimeError):
    pass


def settings_files():
    if not SETTINGS_DIR.is_dir():
        return []
    return sorted(SETTINGS_DIR.glob("settings_*.dat"))


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path, data):
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _load_originals():
    if ORIGINALS.exists():
        return json.loads(ORIGINALS.read_text(encoding="utf-8"))
    return {}


def _save_originals(orig):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ORIGINALS.write_text(json.dumps(orig, ensure_ascii=False, indent=2), encoding="utf-8")


def status():
    """Retorna o nível atual detectado ('off', 'leve', 'medio', 'full') ou None se não achou o jogo."""
    files = settings_files()
    if not files:
        return None
    if files[0].name not in _load_originals():
        return "off"  # nunca mexemos (ou já restauramos)
    data = _read(files[0])
    for name in ("full", "medio", "leve"):
        if all(data.get(k) == v for k, v in LEVELS[name].items()):
            return name
    return "off"


def apply(level, check_running=None):
    level = level.lower()
    if check_running and check_running():
        raise GameRunningError("Feche o Rob Run antes: ele regrava as configurações quando fecha.")
    files = settings_files()
    if not files:
        raise FileNotFoundError(
            f"Não achei as configurações do Rob Run em {SETTINGS_DIR}.\n"
            "Abra o jogo uma vez, entre nas configurações e feche, depois tente de novo."
        )

    originals = _load_originals()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for path in files:
        data = _read(path)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        first_backup = DATA_DIR / f"jogo-original-{path.name}"
        if not first_backup.exists():
            shutil.copy2(path, first_backup)

        orig = originals.setdefault(path.name, {})
        if level == "off":
            for k, v in orig.items():
                data[k] = v
            originals.pop(path.name, None)
        else:
            if level not in LEVELS:
                raise ValueError(f"Nível inválido: {level}")
            # guarda o valor original só na primeira vez que mexemos em cada chave
            for k in ALL_KEYS + ["setting_quality"]:
                if k not in orig and k in data:
                    orig[k] = data[k]
            # chaves de níveis mais altos voltam ao original ao descer de nível
            for k in ALL_KEYS:
                if k in orig:
                    data[k] = orig[k]
            data.update(LEVELS[level])
            data["setting_quality"] = "custom"  # senão um preset do jogo sobrescreve

        shutil.copy2(path, DATA_DIR / f"jogo-ultimo-{path.name}")
        _write(path, data)
    _save_originals(originals)


if __name__ == "__main__":
    cmd = sys.argv[1].lower() if len(sys.argv) > 1 else "status"
    if cmd != "status":
        from potato import game_running
        apply(cmd, check_running=game_running)
    print("Config do jogo:", status())
