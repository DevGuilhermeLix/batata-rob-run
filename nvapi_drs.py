"""
Acesso mínimo ao NVAPI DRS (Driver Settings) via ctypes.

Usa a nvapi64.dll que já vem instalada com o driver NVIDIA — nada é baixado.
É o mesmo mecanismo que o NVIDIA Profile Inspector usa para editar os perfis
de jogos do driver.
"""
import ctypes
from ctypes import c_int, c_uint32, c_void_p, c_wchar, c_char, POINTER, byref, sizeof

# ---------------------------------------------------------------------------
# IDs de função (nvapi_interface.h)
# ---------------------------------------------------------------------------
_IDS = {
    "Initialize": 0x0150E828,
    "Unload": 0xD22BDD7E,
    "GetErrorMessage": 0x6C2D048C,
    "DRS_CreateSession": 0x0694D52E,
    "DRS_DestroySession": 0xDAD9CFF8,
    "DRS_LoadSettings": 0x375DBD6B,
    "DRS_SaveSettings": 0xFCBC7E14,
    "DRS_LoadSettingsFromFile": 0xD3EDE889,
    "DRS_SaveSettingsToFile": 0x2BE25DF8,
    "DRS_CreateProfile": 0xCC176068,
    "DRS_DeleteProfile": 0x17093206,
    "DRS_FindProfileByName": 0x7E4A9A0B,
    "DRS_GetProfileInfo": 0x61CD6FD6,
    "DRS_CreateApplication": 0x4347A9DE,
    "DRS_FindApplicationByName": 0xEEE566B2,
    "DRS_SetSetting": 0x577DD202,
    "DRS_GetSetting": 0x73BF8338,
    "DRS_DeleteProfileSetting": 0xE4A26362,
}

NVAPI_OK = 0
NVAPI_SETTING_NOT_FOUND = -160
NVAPI_PROFILE_NOT_FOUND = -163
NVAPI_EXECUTABLE_NOT_FOUND = -166

UNICODE_LEN = 2048          # NvAPI_UnicodeString = NvU16[2048]
BINARY_LEN = 4096


def _ver(struct, v):
    return sizeof(struct) | (v << 16)


UnicodeString = c_wchar * UNICODE_LEN


class NVDRS_PROFILE(ctypes.Structure):
    _fields_ = [
        ("version", c_uint32),
        ("profileName", UnicodeString),
        ("gpuSupport", c_uint32),
        ("isPredefined", c_uint32),
        ("numOfApps", c_uint32),
        ("numOfSettings", c_uint32),
    ]


class NVDRS_APPLICATION_V1(ctypes.Structure):
    _fields_ = [
        ("version", c_uint32),
        ("isPredefined", c_uint32),
        ("appName", UnicodeString),
        ("userFriendlyName", UnicodeString),
        ("launcher", UnicodeString),
    ]


class NVDRS_BINARY_SETTING(ctypes.Structure):
    _fields_ = [("valueLength", c_uint32), ("valueData", ctypes.c_uint8 * BINARY_LEN)]


class _SettingValue(ctypes.Union):
    _fields_ = [
        ("u32", c_uint32),
        ("binary", NVDRS_BINARY_SETTING),
        ("wsz", UnicodeString),
    ]


class NVDRS_SETTING(ctypes.Structure):
    _fields_ = [
        ("version", c_uint32),
        ("settingName", UnicodeString),
        ("settingId", c_uint32),
        ("settingType", c_uint32),
        ("settingLocation", c_uint32),
        ("isCurrentPredefined", c_uint32),
        ("isPredefinedValid", c_uint32),
        ("predefined", _SettingValue),
        ("current", _SettingValue),
    ]


NVDRS_PROFILE_VER = _ver(NVDRS_PROFILE, 1)
NVDRS_APPLICATION_VER_V1 = _ver(NVDRS_APPLICATION_V1, 1)
NVDRS_SETTING_VER = _ver(NVDRS_SETTING, 1)
NVDRS_DWORD_TYPE = 0


class NvapiError(RuntimeError):
    def __init__(self, func, status, message):
        super().__init__(f"{func} falhou ({status}): {message}")
        self.status = status


class Nvapi:
    def __init__(self):
        try:
            self._dll = ctypes.CDLL("nvapi64.dll")
        except OSError as e:
            raise RuntimeError(
                "nvapi64.dll não encontrada. Esse programa precisa de uma placa NVIDIA "
                "com o driver instalado."
            ) from e
        qi = self._dll.nvapi_QueryInterface
        qi.restype = c_void_p
        qi.argtypes = [c_uint32]
        self._qi = qi
        self._fn = {}
        self._call("Initialize")

    def _get(self, name, argtypes):
        if name not in self._fn:
            addr = self._qi(_IDS[name])
            if not addr:
                raise RuntimeError(f"Função NVAPI {name} não disponível neste driver.")
            proto = ctypes.CFUNCTYPE(c_int, *argtypes)
            self._fn[name] = proto(addr)
        return self._fn[name]

    _ARGS = {
        "Initialize": [],
        "Unload": [],
        "DRS_CreateSession": [POINTER(c_void_p)],
        "DRS_DestroySession": [c_void_p],
        "DRS_LoadSettings": [c_void_p],
        "DRS_SaveSettings": [c_void_p],
        "DRS_LoadSettingsFromFile": [c_void_p, POINTER(UnicodeString)],
        "DRS_SaveSettingsToFile": [c_void_p, POINTER(UnicodeString)],
        "DRS_CreateProfile": [c_void_p, POINTER(NVDRS_PROFILE), POINTER(c_void_p)],
        "DRS_DeleteProfile": [c_void_p, c_void_p],
        "DRS_FindProfileByName": [c_void_p, POINTER(UnicodeString), POINTER(c_void_p)],
        "DRS_GetProfileInfo": [c_void_p, c_void_p, POINTER(NVDRS_PROFILE)],
        "DRS_CreateApplication": [c_void_p, c_void_p, POINTER(NVDRS_APPLICATION_V1)],
        "DRS_FindApplicationByName": [
            c_void_p, POINTER(UnicodeString), POINTER(c_void_p), POINTER(NVDRS_APPLICATION_V1)
        ],
        "DRS_SetSetting": [c_void_p, c_void_p, POINTER(NVDRS_SETTING)],
        "DRS_GetSetting": [c_void_p, c_void_p, c_uint32, POINTER(NVDRS_SETTING)],
        "DRS_DeleteProfileSetting": [c_void_p, c_void_p, c_uint32],
    }

    def error_message(self, status):
        try:
            fn = self._get("GetErrorMessage", [c_int, POINTER(c_char * 64)])
            buf = (c_char * 64)()
            fn(status, byref(buf))
            return buf.value.decode(errors="replace")
        except Exception:
            return "erro desconhecido"

    def _call_raw(self, name, *args):
        return self._get(name, self._ARGS[name])(*args)

    def _call(self, name, *args, ok=(NVAPI_OK,)):
        status = self._call_raw(name, *args)
        if status not in ok:
            raise NvapiError(name, status, self.error_message(status))
        return status


def _ustr(text):
    buf = UnicodeString()
    buf.value = text
    return buf


class DrsSession:
    """Sessão DRS: carrega as configurações do driver; use save() para gravar."""

    def __init__(self, api=None):
        self.api = api or Nvapi()
        self.h = c_void_p()
        self.api._call("DRS_CreateSession", byref(self.h))
        self.api._call("DRS_LoadSettings", self.h)

    def close(self):
        if self.h:
            self.api._call_raw("DRS_DestroySession", self.h)
            self.h = c_void_p()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # -- perfis -------------------------------------------------------------
    def find_profile(self, name):
        hp = c_void_p()
        st = self.api._call("DRS_FindProfileByName", self.h, byref(_ustr(name)), byref(hp),
                            ok=(NVAPI_OK, NVAPI_PROFILE_NOT_FOUND))
        return hp if st == NVAPI_OK else None

    def profile_info(self, hp):
        info = NVDRS_PROFILE(version=NVDRS_PROFILE_VER)
        self.api._call("DRS_GetProfileInfo", self.h, hp, byref(info))
        return info

    def create_profile(self, name):
        info = NVDRS_PROFILE(version=NVDRS_PROFILE_VER)
        info.profileName = name
        info.gpuSupport = 1  # GeForce
        hp = c_void_p()
        self.api._call("DRS_CreateProfile", self.h, byref(info), byref(hp))
        return hp

    def delete_profile(self, hp):
        self.api._call("DRS_DeleteProfile", self.h, hp)

    # -- aplicativos (exe) --------------------------------------------------
    def find_application(self, exe):
        """Retorna o handle do perfil que contém esse exe, ou None."""
        hp = c_void_p()
        app = NVDRS_APPLICATION_V1(version=NVDRS_APPLICATION_VER_V1)
        st = self.api._call("DRS_FindApplicationByName", self.h, byref(_ustr(exe)), byref(hp),
                            byref(app), ok=(NVAPI_OK, NVAPI_EXECUTABLE_NOT_FOUND))
        return hp if st == NVAPI_OK else None

    def add_application(self, hp, exe, friendly=""):
        app = NVDRS_APPLICATION_V1(version=NVDRS_APPLICATION_VER_V1)
        app.appName = exe
        app.userFriendlyName = friendly
        self.api._call("DRS_CreateApplication", self.h, hp, byref(app))

    # -- configurações -------------------------------------------------------
    def get_dword(self, hp, setting_id):
        s = NVDRS_SETTING(version=NVDRS_SETTING_VER)
        st = self.api._call("DRS_GetSetting", self.h, hp, setting_id, byref(s),
                            ok=(NVAPI_OK, NVAPI_SETTING_NOT_FOUND))
        return s.current.u32 if st == NVAPI_OK else None

    def set_dword(self, hp, setting_id, value):
        s = NVDRS_SETTING(version=NVDRS_SETTING_VER)
        s.settingId = setting_id
        s.settingType = NVDRS_DWORD_TYPE
        s.current.u32 = value & 0xFFFFFFFF
        self.api._call("DRS_SetSetting", self.h, hp, byref(s))

    def delete_setting(self, hp, setting_id):
        self.api._call("DRS_DeleteProfileSetting", self.h, hp, setting_id,
                       ok=(NVAPI_OK, NVAPI_SETTING_NOT_FOUND))

    # -- gravar / backup -------------------------------------------------------
    def save(self):
        self.api._call("DRS_SaveSettings", self.h)

    def save_to_file(self, path):
        self.api._call("DRS_SaveSettingsToFile", self.h, byref(_ustr(str(path))))

    def load_from_file(self, path):
        self.api._call("DRS_LoadSettingsFromFile", self.h, byref(_ustr(str(path))))
