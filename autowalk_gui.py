"""
DayZ & Deadside Multi-Tool - Interface Gráfica Moderna (GUI) + In-Game HUD Overlay
Controles Visuais, Teclas de Atalho Customizáveis (Teclado + Mouse), Kill-Switch e Overlay Transparente:
- Auto-Walk (Caminhada Automática - Segura W)
- Auto-Sprint (Corrida Contínua - Segura Shift)
- Auto-Miner com Troca Automática de Ferramentas (Slots 1 ➔ 2 ➔ 3), Auto-Detecção na Tela e Alertas de Anti-Cheat
- Pesca Deadside: Modo 1-Toque (100% Seguro) & Modo Visual (Detecção de Pixel)
- HUD Overlay In-Game Transparente (Multi-Monitor & Click-Through) com Status Detalhado (MINERANDO 1, 2, 3)
- Visao Noturna (calibracao de cores) com tecla configuravel e status no HUD
- Sistema Completo de Salvamento de Configurações (config.json) com Botão Dedicado
- Função de Emergência "PARAR TUDO" (Kill-Switch) com Tecla ou Botão do Mouse Dedicado
- Atualização automática via GitHub Releases (configurável na tela)
"""

import os
import sys
import time
import random
import atexit
import ctypes
import json
import copy
import queue
import threading
import webbrowser
import urllib.request
import urllib.error
import subprocess
import tempfile
import shutil
from tkinter import messagebox
from ctypes import wintypes
from datetime import datetime
import tkinter as tk
from tkinter import ttk
from PIL import ImageGrab
import numpy as np

APP_VERSION = "1.8.9"
# --- Log de depuração (arquivo + janela CMD) ---
import traceback as _tb
def _log_path():
    base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "helper_debug.log")
def debug_log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    try:
        with open(_log_path(), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    try:
        print(line, flush=True)
    except Exception:
        pass
def open_log_console():
    try:
        ctypes.windll.kernel32.AllocConsole()
        sys.stdout = open("CONOUT$", "w", encoding="utf-8", buffering=1)
        sys.stderr = sys.stdout
        ctypes.windll.kernel32.SetConsoleTitleW(f"Helper v{APP_VERSION} - LOG")
    except Exception as e:
        debug_log(f"Falha ao abrir console: {e}")
    debug_log(f"=== LOG ABERTO v{APP_VERSION} | log em {_log_path()} ===")
    try:
        with open(_log_path(), encoding="utf-8") as f:
            print("".join(f.readlines()[-40:]))
    except Exception:
        pass
def _excepthook(exc, val, tb):
    debug_log("ERRO NÃO TRATADO:\n" + "".join(_tb.format_exception(exc, val, tb)))
sys.excepthook = _excepthook

GITHUB_REPO = "Glaycon/DayZ-Deadside-Helper"
UPDATE_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
UPDATE_ASSET_NAME = "DayZ_Deadside_Helper.exe"

# -------------------------------------------------------------
# Constantes do Windows (Virtual Keys e Scan Codes DirectInput)
# -------------------------------------------------------------
VK_LBUTTON    = 0x01  # Botão esquerdo do mouse (LMB - Protegido)
VK_RBUTTON    = 0x02  # Botão direito do mouse (RMB)
VK_MBUTTON    = 0x04  # Botão do meio / scroll (MMB)
VK_XBUTTON1   = 0x05  # Mouse 4 / Botão Lateral 1 (Traseiro/Voltar)
VK_XBUTTON2   = 0x06  # Mouse 5 / Botão Lateral 2 (Frontal/Avançar)

VK_SUBTRACT   = 0x6D  # Tecla '-' do teclado numérico (Numpad)
VK_OEM_MINUS  = 0xBD  # Tecla '-' do teclado normal
VK_DIVIDE     = 0x6F  # Tecla '/' do teclado numérico (Calculadora)
VK_OEM_2      = 0xBF  # Tecla '/' do teclado normal
VK_MULTIPLY   = 0x6A  # Tecla '*' do teclado numérico (Numpad)
VK_ADD        = 0x6B  # Tecla '+' do teclado numérico (Numpad)
VK_DECIMAL    = 0x6E  # Tecla '.' / Del do teclado numérico
VK_OEM_PERIOD = 0xBE  # Tecla '.' do teclado normal
VK_SHIFT      = 0x10  # Shift geral
VK_LSHIFT     = 0xA0  # Left Shift físico
VK_RSHIFT     = 0xA1  # Right Shift físico
VK_F8         = 0x77  # Tecla F8 (Calibração rápida de Slots)

SCAN_W        = 0x11  # ScanCode 'W' (DirectInput)
SCAN_LSHIFT   = 0x2A  # ScanCode 'Left Shift' (DirectInput)
SCAN_1        = 0x02  # ScanCode '1' (Equipar Slot 1)
SCAN_2        = 0x03  # ScanCode '2' (Equipar Slot 2)
SCAN_3        = 0x04  # ScanCode '3' (Equipar Slot 3)

INPUT_MOUSE        = 0
INPUT_KEYBOARD     = 1
KEYEVENTF_KEYUP    = 0x0002
KEYEVENTF_SCANCODE = 0x0008

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP   = 0x0004

# Constantes de Estilo de Janela do Windows (Click-Through)
GWL_EXSTYLE       = -20
WS_EX_LAYERED     = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_NOACTIVATE  = 0x08000000
WS_EX_TOOLWINDOW  = 0x00000080

# -------------------------------------------------------------
# Configuração Padrão e Persistência (config.json)
# -------------------------------------------------------------
DEFAULT_CONFIG = {
    "hotkeys": {
        "walk": {
            "vk": 0x6D,       # VK_SUBTRACT ([-] Numpad)
            "vk_alt": 0xBD,   # VK_OEM_MINUS ([-] teclado normal)
            "name": "[-] Numpad"
        },
        "sprint": {
            "vk": 0x10,       # VK_SHIFT
            "vk_alt": 0xA0,   # VK_LSHIFT
            "name": "Shift"
        },
        "miner": {
            "vk": 0x6F,       # VK_DIVIDE ([/] Calculadora)
            "vk_alt": 0xBF,   # VK_OEM_2 ([/] teclado normal)
            "name": "[/] Calculadora"
        },
        "fishing": {
            "vk": 0x6A,       # VK_MULTIPLY ([*] Numpad)
            "vk_alt": 0x6B,   # VK_ADD ([+] Numpad)
            "name": "[*] ou [+] Numpad"
        },
        "stop_all": {
            "vk": 0x6E,       # VK_DECIMAL ([.] Numpad)
            "vk_alt": 0xBE,   # VK_OEM_PERIOD ([.] teclado normal)
            "name": "[.] Numpad"
        },
        "brightness": {
            "vk": 0x69,       # VK_NUMPAD9 (9 do teclado numerico)
            "vk_alt": 0x39,   # 9 do teclado normal (sem numpad)
            "name": "9 Numpad"
        }
    },
    "miner": {
        "cps": 2.2,                  # Cliques por segundo padrão (~450ms por golpe)
        "hold_ms": 85,                # Duração do clique
        "auto_swap": True,            # Troca automática de ferramentas ativada
        "swap_mode": "1_2_3",         # '1_2_3' (Slots 1, 2, 3) ou '1_2' (Slots 1 e 2)
        "slot1_x": None,              # Posição X da barra de durabilidade do Slot 1
        "slot1_y": None,              # Posição Y da barra de durabilidade do Slot 1
        "slot_spacing": 72,           # Distância entre slots no Deadside
        "slot_positions": None,       # [[x,y],[x,y],[x,y]] dos quadrados arrastáveis (v1.3.0)
        "slot_box_w": 64,             # Largura do quadrado de leitura
        "slot_box_h": 18,             # Altura do quadrado de leitura
        "mode": "click"               # 'click' = clicando | 'hold' = botão pressionado
    },
    "overlay": {
        "enabled": True,
        "position": "Superior Esquerdo",
        "monitor": "Auto (Onde o jogo estiver)",
        "alpha": 0.82,
        "custom_x": None,
        "custom_y": None
    },
    "brightness": {
        "min_pct": 0,                 # Brilho mínimo da Visão Noturna (%)
        "max_pct": 100                # Brilho máximo da Visão Noturna (%)
    },
    "fishing_mode": "semi",
    "updates": {
        "auto_check": True
    }
}

def get_config_path():
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, "config.json")

def load_config():
    config_path = get_config_path()
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                saved = json.load(f)
                cfg = copy.deepcopy(DEFAULT_CONFIG)
                for k, v in saved.items():
                    if k == "hotkeys" and isinstance(v, dict):
                        for hk, hv in v.items():
                            if isinstance(hv, dict):
                                cfg["hotkeys"].setdefault(hk, {}).update(hv)
                    elif isinstance(v, dict) and k in cfg:
                        cfg[k].update(v)
                    else:
                        cfg[k] = v
                return cfg
        except Exception as e:
            print(f"Erro ao carregar config.json: {e}")
    return copy.deepcopy(DEFAULT_CONFIG)

def save_config(cfg):
    config_path = get_config_path()
    try:
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4, ensure_ascii=False)
            f.flush()
            try:
                os.fsync(f.fileno())
            except Exception:
                pass
    except Exception as e:
        print(f"Erro ao salvar config.json: {e}")

config = load_config()

# -------------------------------------------------------------
# Atualização automática (GitHub Releases)
# -------------------------------------------------------------
def _parse_version(v):
    try:
        return tuple(int(x) for x in str(v).strip().lstrip("vV").split(".") if x.isdigit())
    except Exception:
        return (0,)

def check_for_update():
    """Retorna (versao_nova, url_download) ou None se já estiver atualizado/sem rede."""
    try:
        req = urllib.request.Request(UPDATE_API_URL, headers={"User-Agent": f"DayZ-Deadside-Helper/{APP_VERSION}", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        latest = data.get("tag_name", "")
        if _parse_version(latest) <= _parse_version(APP_VERSION):
            return None
        for asset in data.get("assets", []):
            if asset.get("name") == UPDATE_ASSET_NAME:
                return (latest.lstrip("vV"), asset.get("browser_download_url"))
        return None
    except Exception:
        return None

def download_and_apply_update(url):
    """Baixa o novo .exe e agenda a troca via script auxiliar, reiniciando o app."""
    if not getattr(sys, "frozen", False):
        return False, "Atualização automática só funciona no .exe compilado."
    try:
        current_exe = os.path.abspath(sys.executable)
        tmp_dir = tempfile.mkdtemp(prefix="helper_update_")
        new_exe = os.path.join(tmp_dir, UPDATE_ASSET_NAME)
        req = urllib.request.Request(url, headers={"User-Agent": f"DayZ-Deadside-Helper/{APP_VERSION}"})
        with urllib.request.urlopen(req, timeout=120) as resp, open(new_exe, "wb") as f:
            shutil.copyfileobj(resp, f)
        if os.path.getsize(new_exe) < 1000000:
            return False, "Download incompleto, atualização cancelada."
        bat = os.path.join(tmp_dir, "atualizar.bat")
        with open(bat, "w", encoding="utf-8") as f:
            f.write("@echo off\r\n")
            f.write("timeout /t 2 /nobreak >nul\r\n")
            f.write(f'copy /Y "{new_exe}" "{current_exe}" >nul\r\n')
            f.write(f'start "" "{current_exe}"\r\n')
        subprocess.Popen(["cmd", "/c", bat], creationflags=0x08000000)
        return True, "Atualização baixada. O Helper vai reiniciar atualizado."
    except Exception as e:
        return False, f"Falha ao atualizar: {e}"


# -------------------------------------------------------------
# Estruturas da API do Windows (SendInput, Point & Monitor)
# -------------------------------------------------------------
class POINT(ctypes.Structure):
    _fields_ = [('x', wintypes.LONG), ('y', wintypes.LONG)]

class RECT(ctypes.Structure):
    _fields_ = [('left', wintypes.LONG), ('top', wintypes.LONG), ('right', wintypes.LONG), ('bottom', wintypes.LONG)]

class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ('cbSize', wintypes.DWORD),
        ('rcMonitor', RECT),
        ('rcWork', RECT),
        ('dwFlags', wintypes.DWORD)
    ]

MONITORENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(RECT), wintypes.LPARAM)

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ('wVk', wintypes.WORD),
        ('wScan', wintypes.WORD),
        ('dwFlags', wintypes.DWORD),
        ('time', wintypes.DWORD),
        ('dwExtraInfo', ctypes.c_void_p)
    ]

class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ('uMsg', wintypes.DWORD),
        ('wParamL', wintypes.WORD),
        ('wParamH', wintypes.WORD)
    ]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ('dx', wintypes.LONG),
        ('dy', wintypes.LONG),
        ('mouseData', wintypes.DWORD),
        ('dwFlags', wintypes.DWORD),
        ('time', wintypes.DWORD),
        ('dwExtraInfo', ctypes.c_void_p)
    ]

class INPUT_UNION(ctypes.Union):
    _fields_ = [
        ('ki', KEYBDINPUT),
        ('mi', MOUSEINPUT),
        ('hi', HARDWAREINPUT)
    ]

class INPUT(ctypes.Structure):
    _fields_ = [
        ('type', wintypes.DWORD),
        ('union', INPUT_UNION)
    ]

SendInput = ctypes.windll.user32.SendInput
SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
SendInput.restype = wintypes.UINT

user32 = ctypes.windll.user32

# -------------------------------------------------------------
# Tradução de Teclas e Nomes Amigáveis (Teclado & Mouse)
# -------------------------------------------------------------
def vk_to_friendly(vk):
    special = {
        0x01: 'Botão Esquerdo (LMB)',
        0x02: 'Botão Direito (RMB)',
        0x04: 'Botão do Meio (MMB)',
        0x05: 'Mouse 4 (Lateral 1)',
        0x06: 'Mouse 5 (Lateral 2)',
        0x60: '0 Numpad', 0x61: '1 Numpad', 0x62: '2 Numpad', 0x63: '3 Numpad',
        0x64: '4 Numpad', 0x65: '5 Numpad', 0x66: '6 Numpad', 0x67: '7 Numpad',
        0x68: '8 Numpad', 0x69: '9 Numpad', 0x6A: '[*] Numpad', 0x6B: '[+] Numpad',
        0x6C: 'Separador Numpad', 0x6D: '[-] Numpad', 0x6E: '[.] Numpad', 0x6F: '[/] Calculadora',
        0x10: 'Shift', 0xA0: 'Left Shift', 0xA1: 'Right Shift',
        0x11: 'Ctrl', 0xA2: 'Left Ctrl', 0xA3: 'Right Ctrl',
        0x12: 'Alt', 0xA4: 'Left Alt', 0xA5: 'Right Alt',
        0x20: 'Espaço', 0x09: 'Tab', 0x0D: 'Enter', 0x1B: 'Esc',
        0x23: 'End', 0x24: 'Home', 0x25: 'Seta Esquerda', 0x26: 'Seta Cima',
        0x27: 'Seta Direita', 0x28: 'Seta Baixo', 0x2D: 'Insert', 0x2E: 'Delete',
        0x21: 'Page Up', 0x22: 'Page Down', 0x14: 'Caps Lock', 0x90: 'Num Lock', 0x91: 'Scroll Lock',
        0x13: 'Pause/Break',
        0xBD: '[-] Teclado', 0xBF: '[/] Teclado', 0xBB: '[=] Teclado', 0xBE: '[.] Teclado', 0xBC: '[,] Teclado',
        0xC0: r'[`] Aspas/Til', 0xDB: r'[\[ ] Colchete', 0xDD: r'[] ] Colchete', 0xDC: r'[\\] Barra Inv.',
        0xDE: r"['] Aspas"
    }
    if 0x70 <= vk <= 0x87:
        return f'F{vk - 0x70 + 1}'
    if 0x41 <= vk <= 0x5A:
        return chr(vk)
    if 0x30 <= vk <= 0x39:
        return chr(vk)
    if vk in special:
        return special[vk]
    sc = user32.MapVirtualKeyW(vk, 0)
    buf = ctypes.create_unicode_buffer(32)
    lparam = (sc << 16)
    if user32.GetKeyNameTextW(lparam, buf, 32):
        return buf.value
    return f'VK 0x{vk:02X}'

def get_short_key_name(name):
    if not name:
        return "[?]"
    name = str(name).strip()
    if "mouse 4" in name.lower() or "lateral 1" in name.lower():
        return "[M4]"
    if "mouse 5" in name.lower() or "lateral 2" in name.lower():
        return "[M5]"
    if "meio" in name.lower() or "mmb" in name.lower() or "scroll" in name.lower():
        return "[MMB]"
    if "direito" in name.lower() or "rmb" in name.lower():
        return "[RMB]"
    if name.startswith("[-]"):
        return "[-]"
    if name.startswith("[/]"):
        return "[/]"
    if name.startswith("[*]"):
        return "[*]"
    if name.startswith("[+]"):
        return "[+]"
    if name.startswith("[.]"):
        return "[.]"
    if "shift" in name.lower():
        return "[⇧]"
    if "ctrl" in name.lower():
        return "[Ctrl]"
    if "alt" in name.lower():
        return "[Alt]"
    if "espaço" in name.lower():
        return "[Space]"
    if name.startswith("F") and len(name) <= 3 and name[1:].isdigit():
        return f"[{name}]"
    if name.startswith("[") and name.endswith("]"):
        return name[:7]
    return f"[{name[:5]}]"

# -------------------------------------------------------------
# Funções de Envio de Hardware Direto (DirectInput)
# -------------------------------------------------------------
def send_scancode(scancode, is_down):
    inp = INPUT()
    inp.type = INPUT_KEYBOARD
    inp.union.ki.wVk = 0
    inp.union.ki.wScan = scancode
    inp.union.ki.dwFlags = KEYEVENTF_SCANCODE if is_down else (KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP)
    SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

def press_w():
    send_scancode(SCAN_W, True)

def release_w():
    send_scancode(SCAN_W, False)
    try:
        user32.keybd_event(0x57, SCAN_W, KEYEVENTF_KEYUP, 0)
    except Exception:
        pass

def press_shift():
    send_scancode(SCAN_LSHIFT, True)

def release_shift():
    send_scancode(SCAN_LSHIFT, False)
    try:
        user32.keybd_event(VK_SHIFT, SCAN_LSHIFT, KEYEVENTF_KEYUP, 0)
    except Exception:
        pass

def mouse_down():
    inp = INPUT()
    inp.type = INPUT_MOUSE
    inp.union.mi.dwFlags = MOUSEEVENTF_LEFTDOWN
    SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    try:
        user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    except Exception:
        pass

def mouse_up():
    inp = INPUT()
    inp.type = INPUT_MOUSE
    inp.union.mi.dwFlags = MOUSEEVENTF_LEFTUP
    SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    try:
        user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    except Exception:
        pass

def click_lmb(hold_time=0.085):
    mouse_down()
    time.sleep(hold_time)
    mouse_up()

def is_key_down(vk_code):
    if not vk_code:
        return False
    return bool(user32.GetAsyncKeyState(vk_code) & 0x8000)

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False

# -------------------------------------------------------------
# Troca Automática de Slots & Detecção de Durabilidade (Deadside)
# -------------------------------------------------------------
def equip_slot(slot_num):
    """Envia o comando de teclado para equipar o Slot 1, 2 ou 3 no jogo."""
    sc_map = {1: SCAN_1, 2: SCAN_2, 3: SCAN_3}
    if slot_num in sc_map:
        sc = sc_map[slot_num]
        send_scancode(sc, True)
        time.sleep(0.06)
        send_scancode(sc, False)
        try:
            vk = ord(str(slot_num))
            user32.keybd_event(vk, sc, 0, 0)
            time.sleep(0.04)
            user32.keybd_event(vk, sc, KEYEVENTF_KEYUP, 0)
        except Exception:
            pass

def auto_detect_slots_on_screen():
    """Varre a parte inferior da tela procurando as barras dos 3 slots separados por 72px."""
    sw = user32.GetSystemMetrics(0)
    sh = user32.GetSystemMetrics(1)
    top_search = int(sh * 0.65)

    try:
        shot = ImageGrab.grab(bbox=(0, top_search, sw, sh))
        arr = np.array(shot)

        r = arr[:, :, 0]
        g = arr[:, :, 1]
        b = arr[:, :, 2]
        # Pixels saturados com baixo azul (verde, amarelo ou vermelho da barra)
        is_col = ((g > 85) & (b < 75)) | ((r > 110) & (b < 75))

        H, W = arr.shape[:2]
        spacing = 72

        for y in range(H - 2, 5, -2):
            row_m = is_col[y]
            for x in range(10, W - 160, 4):
                s1_cnt = row_m[x:x+30].sum()
                s2_cnt = row_m[x+spacing:x+spacing+30].sum()
                s3_cnt = row_m[x+spacing*2:x+spacing*2+30].sum()

                # Se encontrar alinhamento de barras
                if (s1_cnt > 8 and s2_cnt > 8) or (s1_cnt > 8 and s3_cnt > 8) or (s2_cnt > 8 and s3_cnt > 8):
                    abs_x = x
                    abs_y = top_search + y
                    return abs_x, abs_y
    except Exception:
        pass
    return None, None

def check_slot_durability(slot_num):
    """
    Analisa os pixels da barra de durabilidade do Slot especificado.
    Retorna: (has_tool: bool, bar_pixels: int)
    """
    miner_cfg = config.get("miner", {})
    x1 = miner_cfg.get("slot1_x")
    y1 = miner_cfg.get("slot1_y")
    spacing = int(miner_cfg.get("slot_spacing", 72))

    sw = user32.GetSystemMetrics(0)
    sh = user32.GetSystemMetrics(1)

    # Se não calibrado, tenta auto-detectar
    if (x1 is None or y1 is None) and not miner_cfg.get("slot_positions"):
        # Pré-definição proporcional (todas as telas têm a mesma proporção do HUD)
        miner_cfg["slot_positions"] = preset_slot_positions(sw, sh)
        miner_cfg["slot_box_w"] = max(30, int(SLOT_PRESET_W * sw))
        miner_cfg["slot_box_h"] = max(8, int(SLOT_PRESET_H * sh))
        save_config(config)
    if (x1 is None or y1 is None) and not miner_cfg.get("slot_positions"):
        auto_x, auto_y = auto_detect_slots_on_screen()
        if auto_x is not None and auto_y is not None:
            x1 = auto_x
            y1 = auto_y
            miner_cfg["slot1_x"] = auto_x
            miner_cfg["slot1_y"] = auto_y
            save_config(config)
            ui_queue.put(("LOG", "AUTO_DETECT", f"🎯 Slots auto-detectados em X:{auto_x}, Y:{auto_y}!", "green"))
        else:
            # Não calibrado ainda: retorna True para NUNCA interromper a mineração do usuário
            return True, -1

    # v1.3.0: quadrados arrastáveis — cada slot tem sua própria posição salva
    positions = miner_cfg.get("slot_positions")
    if positions and len(positions) >= slot_num and positions[slot_num - 1]:
        px, py = positions[slot_num - 1]
        bw = int(miner_cfg.get("slot_box_w", 64))
        bh = int(miner_cfg.get("slot_box_h", 18))
        bx1 = max(0, int(px)); by1 = max(0, int(py))
        bx2 = min(sw, int(px + bw)); by2 = min(sh, int(py + bh))
    else:
        offset_x = (slot_num - 1) * spacing
        bx1 = max(0, int(x1 + offset_x))
        by1 = max(0, int(y1 - 3))
        bx2 = min(sw, int(x1 + offset_x + 60))
        by2 = min(sh, int(y1 + 4))

    if bx2 <= bx1 or by2 <= by1:
        return True, -1

    try:
        shot = ImageGrab.grab(bbox=(bx1, by1, bx2, by2))
        arr = np.array(shot)

        r = arr[:, :, 0]
        g = arr[:, :, 1]
        b = arr[:, :, 2]

        # Detecta Verde, Amarelo/Laranja ou Vermelho
        is_colored = ((g > 85) & (b < 75)) | ((r > 110) & (b < 75))
        bar_count = int(np.sum(is_colored))

        has_tool = bar_count >= 6
        return has_tool, bar_count
    except Exception:
        return True, -1

# -------------------------------------------------------------
# Gerenciamento de Monitores (Dual Monitor Support)
# -------------------------------------------------------------
def get_all_monitors():
    monitors = []
    def callback(hMonitor, hdcMonitor, lprcMonitor, dwData):
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(hMonitor, ctypes.byref(mi)):
            r = mi.rcMonitor
            is_primary = bool(mi.dwFlags & 1)
            monitors.append({
                'left': r.left, 'top': r.top, 'right': r.right, 'bottom': r.bottom,
                'width': r.right - r.left, 'height': r.bottom - r.top, 'primary': is_primary
            })
        return True
    user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(callback), 0)
    return monitors

def get_foreground_monitor_rect(gui_hwnd=None):
    hwnd = user32.GetForegroundWindow()
    if hwnd and hwnd != gui_hwnd:
        hMon = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
        if hMon:
            mi = MONITORINFO()
            mi.cbSize = ctypes.sizeof(MONITORINFO)
            if user32.GetMonitorInfoW(hMon, ctypes.byref(mi)):
                r = mi.rcMonitor
                return (r.left, r.top, r.right, r.bottom)
    return (0, 0, user32.GetSystemMetrics(0), user32.GetSystemMetrics(1))

def get_monitor_choices():
    """Detecta todos os monitores conectados e retorna uma lista formatada para seleção."""
    monitors = get_all_monitors()
    choices = ["Auto (Onde o jogo estiver)"]
    for i, m in enumerate(monitors):
        role = "Principal" if m.get('primary') else "Secundário"
        choices.append(f"Monitor {i+1} ({m['width']}x{m['height']} - {role})")
    return choices

def match_monitor_choice(saved_str, choices):
    """Localiza a opção correta da lista de monitores a partir de uma string salva."""
    if not saved_str:
        return choices[0]
    for c in choices:
        if c == saved_str:
            return c
    prefix = saved_str.split("(")[0].strip()
    for c in choices:
        if c.startswith(prefix):
            return c
    return choices[0]

# -------------------------------------------------------------
# Gerenciador de Estado Global e Eventos
# -------------------------------------------------------------
state = {
    "walking": False,
    "sprinting": False,
    "autoclicking": False,
    "fishing_auto": False,
    "fishing_mode": config.get("fishing_mode", "semi"),
    "bobber_pos": None,
    "miner_active_slot": 1,
    "overlay_enabled": config.get("overlay", {}).get("enabled", True),
    "overlay_position": config.get("overlay", {}).get("position", "Superior Esquerdo"),
    "overlay_monitor": config.get("overlay", {}).get("monitor", "Auto (Onde o jogo estiver)"),
    "overlay_alpha": config.get("overlay", {}).get("alpha", 0.82),
    "overlay_custom_x": config.get("overlay", {}).get("custom_x", None),
    "overlay_custom_y": config.get("overlay", {}).get("custom_y", None),
    "overlay_draggable": False,
    "running": True
}

ui_queue = queue.Queue()

def emergency_cleanup():
    """Libera todas as teclas e cliques físicos e interrompe todas as automações ativas."""
    state["fishing_auto"] = False
    state["autoclicking"] = False
    state["sprinting"] = False
    state["walking"] = False
    mouse_up()
    release_shift()
    release_w()

atexit.register(emergency_cleanup)

# -------------------------------------------------------------
# Worker do Auto-Clicker de Mineração (Velocidade & Auto-Swap)
# -------------------------------------------------------------
def miner_worker():
    current_slot = 1
    hit_counter = 0
    was_clicking = False
    empty_confirmation_count = 0

    while state["running"]:
        if state["autoclicking"]:
            miner_cfg = config.get("miner", {})
            auto_swap = miner_cfg.get("auto_swap", True)
            swap_mode = miner_cfg.get("swap_mode", "1_2_3")
            max_slots = 3 if swap_mode == "1_2_3" else 2

            # Quando ligou o minerador agora
            if not was_clicking:
                was_clicking = True
                current_slot = 1
                state["miner_active_slot"] = 1
                hit_counter = 0
                empty_confirmation_count = 0
                if auto_swap:
                    equip_slot(1)
                    ui_queue.put(("LOG", "MINERADOR", "🪓 Auto-Minerador iniciado! Slot 1 equipado.", "purple"))
                    ui_queue.put(("UPDATE_SLOT", 1))
                    time.sleep(0.4)

            # A cada 4 batidas (~1.5s - 2.0s), verifica a durabilidade do slot ativo
            hit_counter += 1
            if auto_swap and (hit_counter % 4 == 0):
                has_tool, bar_cnt = check_slot_durability(current_slot)

                # Se bar_cnt != -1 (slots calibrados e lidos com sucesso)
                if bar_cnt != -1:
                    if not has_tool:
                        empty_confirmation_count += 1
                    else:
                        empty_confirmation_count = 0

                    # Exige 2 confirmações consecutivas para nunca pular por falso positivo
                    if empty_confirmation_count >= 2:
                        empty_confirmation_count = 0
                        ui_queue.put(("LOG", "MINERADOR", f"⚠️ Ferramenta do Slot {current_slot} QUEBROU! (Barra zerada)", "yellow"))

                        if current_slot < max_slots:
                            next_slot = current_slot + 1
                            ui_queue.put(("LOG", "MINERADOR", f"🔄 Trocando automaticamente para o Slot {next_slot} [Tecla {next_slot}]...", "cyan"))
                            current_slot = next_slot
                            state["miner_active_slot"] = current_slot
                            ui_queue.put(("UPDATE_SLOT", current_slot))

                            mouse_up()
                            state["miner_holding"] = False
                            equip_slot(current_slot)
                            time.sleep(1.0)  # Tempo da animação de puxar arma no jogo
                        else:
                            ui_queue.put(("LOG", "MINERADOR", f"⛔ TODAS AS FERRAMENTAS QUEBRARAM (Slots 1 até {max_slots})! Mineração finalizada.", "red"))
                            state["autoclicking"] = False
                            mouse_up()
                            state["miner_active_slot"] = 1
                            ui_queue.put(("UPDATE_STATE", None))
                            ui_queue.put(("UPDATE_SLOT", 1))
                            was_clicking = False
                            time.sleep(0.5)
                            continue

            # Modo pressionado (v1.4.0): segura o botão, só solta p/ trocar de slot
            if miner_cfg.get("mode", "click") == "hold":
                if not state.get("miner_holding"):
                    mouse_down()
                    state["miner_holding"] = True
                time.sleep(0.25)
                continue
            elif state.get("miner_holding"):
                mouse_up()
                state["miner_holding"] = False

            # Ritmo de clique com velocidade customizada
            cps = float(miner_cfg.get("cps", 2.2))
            cps = max(0.5, min(15.0, cps))
            target_cycle = 1.0 / cps

            if cps <= 3.0:
                hold = random.uniform(0.075, 0.095)
            elif cps <= 6.0:
                hold = random.uniform(0.055, 0.075)
            else:
                hold = random.uniform(0.035, 0.055)

            click_lmb(hold)

            # Jitter natural (+-12%)
            rest = max(0.020, target_cycle - hold)
            jitter = rest * random.uniform(-0.12, 0.12)
            sleep_time = max(0.015, rest + jitter)

            time.sleep(sleep_time)
        else:
            if was_clicking:
                was_clicking = False
                mouse_up()
                state["miner_holding"] = False
                state["miner_active_slot"] = 1
                ui_queue.put(("UPDATE_SLOT", 1))
            time.sleep(0.02)

# -------------------------------------------------------------
# Ação 1-Toque: Fisgar e Relançar Automaticamente
# -------------------------------------------------------------
def trigger_semi_auto_fishing():
    def _action():
        ui_queue.put(("LOG", "FISGOU", "Fisgada ativada! Puxando o peixe...", "green"))
        click_lmb(0.09)

        ui_queue.put(("LOG", "PESCA", "Aguardando peixe ir ao inventário (3.5s)...", "gray"))
        time.sleep(3.5)

        if not state["running"]:
            return

        ui_queue.put(("LOG", "PESCA", "Relançando a linha na água automaticamente...", "cyan"))
        click_lmb(0.09)
        fish_key_name = config["hotkeys"]["fishing"]["name"]
        ui_queue.put(("LOG", "PESCA", f"Linha na água! Aperte [{fish_key_name}] quando o peixe morder.", "yellow"))

    threading.Thread(target=_action, daemon=True).start()

# -------------------------------------------------------------
# Worker de Pesca Totalmente Automática (Detecção Visual)
# -------------------------------------------------------------
def visual_fishing_worker():
    while state["running"]:
        if not state["fishing_auto"]:
            time.sleep(0.05)
            continue

        # 1. LANÇAR A LINHA
        ui_queue.put(("LOG", "PESCA_AUTO", "Lançando linha na água...", "cyan"))
        click_lmb(0.09)

        cast_t0 = time.time()
        cancelled = False
        while time.time() - cast_t0 < 2.8:
            if not state["fishing_auto"] or not state["running"]:
                cancelled = True
                break
            time.sleep(0.05)

        if cancelled:
            continue

        # 2. DEFINIR PONTO DE MONITORAMENTO DA BOIA
        screen_w = user32.GetSystemMetrics(0)
        screen_h = user32.GetSystemMetrics(1)

        bx = state["bobber_pos"][0] if state["bobber_pos"] else int(screen_w * 0.45)
        by = state["bobber_pos"][1] if state["bobber_pos"] else int(screen_h * 0.48)

        ui_queue.put(("LOG", "PESCA_AUTO", f"Monitorando boia em ({bx}, {by}). Aguardando afundar...", "gray"))

        baseline_bright = None
        try:
            sample_box = (max(0, bx - 10), max(0, by - 10), min(screen_w, bx + 10), min(screen_h, by + 10))
            shot = ImageGrab.grab(bbox=sample_box)
            pixels = list(shot.getdata())
            brights = sorted([sum(p)/3.0 for p in pixels], reverse=True)[:5]
            baseline_bright = sum(brights) / len(brights)
        except Exception:
            baseline_bright = 150.0

        listen_t0 = time.time()

        while state["fishing_auto"] and state["running"]:
            try:
                sample_box = (max(0, bx - 10), max(0, by - 10), min(screen_w, bx + 10), min(screen_h, by + 10))
                shot = ImageGrab.grab(bbox=sample_box)
                pixels = list(shot.getdata())
                brights = sorted([sum(p)/3.0 for p in pixels], reverse=True)[:5]
                current_bright = sum(brights) / len(brights)

                if current_bright < baseline_bright * 0.65:
                    ui_queue.put(("LOG", "FISGOU", f"BOIA AFUNDOU! (Brilho caiu de {baseline_bright:.0f} para {current_bright:.0f}). Puxando!", "green"))
                    click_lmb(0.09)
                    break
            except Exception:
                pass

            if time.time() - listen_t0 > 35.0:
                ui_queue.put(("LOG", "PESCA_AUTO", "Tempo limite sem peixe (35s). Recolhendo e relançando...", "yellow"))
                click_lmb(0.09)
                break

            time.sleep(0.04)

        if not state["fishing_auto"]:
            continue

        # 3. RECOLHER E PREPARAR
        reel_t0 = time.time()
        while time.time() - reel_t0 < 3.5:
            if not state["fishing_auto"] or not state["running"]:
                break
            time.sleep(0.05)

# -------------------------------------------------------------
# Worker de Escuta de Teclado & Mouse Global e Keep-Alive
# -------------------------------------------------------------
def input_listener_worker():
    last_stop_down = False
    last_toggle_down = False
    last_divide_down = False
    last_fish_down = False
    last_lmb_down = False
    last_shift_down = False

    last_stop_toggle_time = 0.0
    last_walk_toggle_time = 0.0
    last_sprint_toggle_time = 0.0
    last_clicker_toggle_time = 0.0
    last_fish_toggle_time = 0.0
    last_keepalive_time = 0.0

    while state["running"]:
        now = time.time()
        hk = config.get("hotkeys", {})

        # 0. PARAR TUDO (Kill-Switch de Emergência) - Prioridade Máxima
        stop_cfg = hk.get("stop_all", {})
        stop_vk = stop_cfg.get("vk", 0x6E)
        stop_vk_alt = stop_cfg.get("vk_alt")
        stop_down = is_key_down(stop_vk) or (bool(stop_vk_alt) and is_key_down(stop_vk_alt))

        if stop_down and not last_stop_down:
            if now - last_stop_toggle_time >= 0.20:
                last_stop_toggle_time = now
                had_active = state["walking"] or state["sprinting"] or state["autoclicking"] or state["fishing_auto"]
                emergency_cleanup()
                if had_active:
                    ui_queue.put(("LOG", "PARAR TUDO", "⛔ PARAR TUDO ACIONADO! Todas as ações canceladas e teclas liberadas.", "red"))
                else:
                    ui_queue.put(("LOG", "PARAR TUDO", "⛔ PARAR TUDO acionado (nenhuma função estava ativa).", "yellow"))
                ui_queue.put(("UPDATE_STATE", None))
        last_stop_down = stop_down

        # 1. Caminhada Automática
        walk_cfg = hk.get("walk", {})
        walk_vk = walk_cfg.get("vk", 0x6D)
        walk_vk_alt = walk_cfg.get("vk_alt")
        toggle_down = is_key_down(walk_vk) or (bool(walk_vk_alt) and is_key_down(walk_vk_alt))

        if toggle_down and not last_toggle_down:
            if now - last_walk_toggle_time >= 0.25:
                last_walk_toggle_time = now
                state["walking"] = not state["walking"]
                if state["walking"]:
                    state["sprinting"] = False
                    press_w()
                    ui_queue.put(("LOG", "ANDANDO", "Caminhada ATIVADA -> Segurando 'W'", "green"))
                else:
                    state["sprinting"] = False
                    release_shift()
                    release_w()
                    ui_queue.put(("LOG", "PARADO", "Caminhada DESATIVADA -> W solto", "red"))
                ui_queue.put(("UPDATE_STATE", None))
        last_toggle_down = toggle_down

        # 2. Auto-Minerador
        miner_cfg = hk.get("miner", {})
        miner_vk = miner_cfg.get("vk", 0x6F)
        miner_vk_alt = miner_cfg.get("vk_alt")
        divide_down = is_key_down(miner_vk) or (bool(miner_vk_alt) and is_key_down(miner_vk_alt))

        if divide_down and not last_divide_down:
            if now - last_clicker_toggle_time >= 0.25:
                last_clicker_toggle_time = now
                state["autoclicking"] = not state["autoclicking"]
                if state["autoclicking"]:
                    state["fishing_auto"] = False
                    cur_cps = config.get("miner", {}).get("cps", 2.2)
                    ui_queue.put(("LOG", "MINERANDO", f"Auto-Minerador ATIVADO -> Ritmo: {cur_cps:.1f} CPS", "purple"))
                else:
                    mouse_up()
                    ui_queue.put(("LOG", "MINERAÇÃO OFF", "Auto-Minerador DESATIVADO", "gray"))
                ui_queue.put(("UPDATE_STATE", None))
        last_divide_down = divide_down

        # 3. Pesca (1-Toque / Auto Visual)
        fish_cfg = hk.get("fishing", {})
        fish_vk = fish_cfg.get("vk", 0x6A)
        fish_vk_alt = fish_cfg.get("vk_alt")
        fish_down = is_key_down(fish_vk) or (bool(fish_vk_alt) and is_key_down(fish_vk_alt))

        if fish_down and not last_fish_down:
            if now - last_fish_toggle_time >= 0.40:
                last_fish_toggle_time = now
                if state["fishing_mode"] == "semi":
                    trigger_semi_auto_fishing()
                else:
                    state["fishing_auto"] = not state["fishing_auto"]
                    if state["fishing_auto"]:
                        state["autoclicking"] = False
                        ui_queue.put(("LOG", "PESCA", "Pesca Automática Visual ATIVADA!", "cyan"))
                    else:
                        mouse_up()
                        ui_queue.put(("LOG", "PESCA OFF", "Pesca Automática DESATIVADA", "gray"))
                    ui_queue.put(("UPDATE_STATE", None))

        last_fish_down = fish_down

        # 4. Corrida Contínua: Tecla Configurada ou Clique Esquerdo
        sprint_cfg = hk.get("sprint", {})
        sprint_vk = sprint_cfg.get("vk", 0x10)
        sprint_vk_alt = sprint_cfg.get("vk_alt")

        lmb_down = is_key_down(VK_LBUTTON)
        sprint_down = is_key_down(sprint_vk) or (bool(sprint_vk_alt) and is_key_down(sprint_vk_alt))

        lmb_pressed = lmb_down and not last_lmb_down
        sprint_pressed = sprint_down and not last_shift_down

        if state["walking"] and not state["autoclicking"] and not state["fishing_auto"]:
            if lmb_pressed or sprint_pressed:
                if now - last_sprint_toggle_time >= 0.25:
                    last_sprint_toggle_time = now
                    state["sprinting"] = not state["sprinting"]
                    origem = sprint_cfg.get("name", "Shift") if sprint_pressed else "Clique Esquerdo"
                    if state["sprinting"]:
                        press_shift()
                        ui_queue.put(("LOG", "CORRENDO", f"Corrida ATIVADA via {origem} -> Segurando Shift", "yellow"))
                    else:
                        release_shift()
                        ui_queue.put(("LOG", "ANDANDO", f"Corrida DESATIVADA via {origem} -> Shift solto", "cyan"))
                    ui_queue.put(("UPDATE_STATE", None))

        last_lmb_down = lmb_down
        last_shift_down = sprint_down

        # 5. Keep-Alive do DirectInput (~30ms)
        if now - last_keepalive_time >= 0.03:
            last_keepalive_time = now
            if state["walking"]:
                press_w()
                if state["sprinting"]:
                    press_shift()

        time.sleep(0.01)

# -------------------------------------------------------------
# Overlay HUD Transparente Sobre o Jogo (In-Game Overlay)
# -------------------------------------------------------------
class GameOverlay:
    def __init__(self, parent_root):
        self.parent = parent_root
        self.win = tk.Toplevel(parent_root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", state["overlay_alpha"])
        self.win.configure(bg="#0b0d13")

        self.width = 240
        self.height = 164
        self.custom_x = state.get("overlay_custom_x")
        self.custom_y = state.get("overlay_custom_y")
        self.last_monitor_rect = None

        self.is_dragging = False
        self.on_position_changed = None

        self._drag_start_x = 0
        self._drag_start_y = 0

        self.build_ui()
        self.setup_window_styles(enable_clickthrough=True)
        self.reposition(force=True)

    def build_ui(self):
        self.frame = tk.Frame(self.win, bg="#0c0e14", highlightthickness=1, highlightbackground="#252a3a")
        self.frame.pack(fill="both", expand=True)

        # Header
        self.hdr = tk.Frame(self.frame, bg="#0c0e14")
        self.hdr.pack(fill="x", padx=8, pady=(4, 2))

        self.hdr_title = tk.Label(self.hdr, text=f"⚡ HELPER HUD v{APP_VERSION}", font=("Segoe UI", 8, "bold"), fg="#94a3b8", bg="#0c0e14")
        self.hdr_title.pack(side="left")

        self.hdr_dot = tk.Label(self.hdr, text="● ON", font=("Segoe UI", 8, "bold"), fg="#10b981", bg="#0c0e14")
        self.hdr_dot.pack(side="right")

        sep = tk.Frame(self.frame, bg="#1e2330", height=1)
        sep.pack(fill="x", padx=6, pady=(1, 3))

        # Status Rows (5 Ações com Nomes e Teclas Dinâmicas)
        rows_container = tk.Frame(self.frame, bg="#0c0e14")
        rows_container.pack(fill="x", padx=8, pady=(0, 4))

        self.row_walk = self.create_status_row(rows_container, get_short_key_name(config["hotkeys"]["walk"]["name"]), "Andar")
        self.row_sprint = self.create_status_row(rows_container, get_short_key_name(config["hotkeys"]["sprint"]["name"]), "Correr")
        self.row_miner = self.create_status_row(rows_container, get_short_key_name(config["hotkeys"]["miner"]["name"]), "Minerar")
        self.row_fish = self.create_status_row(rows_container, get_short_key_name(config["hotkeys"]["fishing"]["name"]), "Pesca")
        self.row_stop = self.create_status_row(rows_container, get_short_key_name(config["hotkeys"]["stop_all"]["name"]), "Parar Tudo")
        self.row_brilho = self.create_status_row(rows_container, get_short_key_name(config["hotkeys"].get("brightness", {}).get("name", "9 Numpad")), "Visão Noturna")
        self.msg_lbl = tk.Label(self.frame, text="", font=("Segoe UI", 8, "bold"), fg="#10b981", bg="#0c0e14", wraplength=220)
        self.msg_lbl.pack(fill="x", padx=8, pady=(0, 4))
    def show_message(self, text, color="#10b981"):
        self.msg_lbl.config(text=text, fg=color)
        self.win.after(6000, lambda: self.msg_lbl.config(text=""))

    def create_status_row(self, parent, key_txt, name_txt):
        row = tk.Frame(parent, bg="#0c0e14")
        row.pack(fill="x", pady=1)

        key_lbl = tk.Label(row, text=key_txt, font=("Segoe UI", 7, "bold"), fg="#38bdf8", bg="#161f30", padx=4, pady=0)
        key_lbl.pack(side="left")

        name_lbl = tk.Label(row, text=name_txt, font=("Segoe UI", 8), fg="#d1d5db", bg="#0c0e14", padx=4)
        name_lbl.pack(side="left")

        status_lbl = tk.Label(row, text="OFF", font=("Segoe UI", 7, "bold"), fg="#64748b", bg="#171b26", padx=6, pady=0)
        status_lbl.pack(side="right")

        return {"row": row, "status": status_lbl, "key": key_lbl, "name": name_lbl}

    def update_hotkey_labels(self):
        self.row_walk["key"].config(text=get_short_key_name(config["hotkeys"]["walk"]["name"]))
        self.row_sprint["key"].config(text=get_short_key_name(config["hotkeys"]["sprint"]["name"]))
        self.row_miner["key"].config(text=get_short_key_name(config["hotkeys"]["miner"]["name"]))
        self.row_fish["key"].config(text=get_short_key_name(config["hotkeys"]["fishing"]["name"]))
        self.row_stop["key"].config(text=get_short_key_name(config["hotkeys"]["stop_all"]["name"]))
        self.row_brilho["key"].config(text=get_short_key_name(config["hotkeys"].get("brightness", {}).get("name", "9 Numpad")))

    def setup_window_styles(self, enable_clickthrough=True):
        try:
            self.win.update_idletasks()
            hwnd = user32.GetParent(self.win.winfo_id())
            if not hwnd:
                hwnd = self.win.winfo_id()

            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            if enable_clickthrough:
                new_style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
            else:
                new_style = (style | WS_EX_LAYERED | WS_EX_TOOLWINDOW) & ~WS_EX_TRANSPARENT
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
        except Exception:
            pass

    def toggle_drag_mode(self, enable=None):
        if enable is None:
            enable = not self.is_dragging

        if enable:
            if not state["overlay_enabled"]:
                state["overlay_enabled"] = True
                config["overlay"]["enabled"] = True
                self.win.deiconify()

            self.is_dragging = True
            state["overlay_draggable"] = True
            self.setup_window_styles(enable_clickthrough=False)

            self.hdr_title.config(text="✥ ARRASTE COM O MOUSE ✥", fg="#facc15")
            self.hdr_dot.config(text="🔒 Travar", fg="#ffffff", bg="#059669", cursor="hand2")
            self.hdr_dot.bind("<Button-1>", lambda e: self.toggle_drag_mode(False))
            self.frame.config(highlightbackground="#38bdf8", highlightthickness=2)

            self.bind_drag_events(self.frame)
            self.hdr_dot.unbind("<B1-Motion>")
            self.hdr_dot.unbind("<ButtonRelease-1>")

            ui_queue.put(("LOG", "HUD", "🔓 Modo Arrastar ATIVADO! Clique no HUD e arraste para qualquer tela.", "yellow"))
        else:
            self.is_dragging = False
            state["overlay_draggable"] = False
            self.setup_window_styles(enable_clickthrough=True)

            self.hdr_title.config(text=f"⚡ HELPER HUD v{APP_VERSION}", fg="#94a3b8")
            self.hdr_dot.config(text="● ON", fg="#10b981", bg="#0c0e14", cursor="")
            self.hdr_dot.unbind("<Button-1>")
            self.frame.config(highlightbackground="#252a3a", highlightthickness=1)

            self.unbind_drag_events(self.frame)

            self.custom_x = self.win.winfo_x()
            self.custom_y = self.win.winfo_y()
            state["overlay_custom_x"] = self.custom_x
            state["overlay_custom_y"] = self.custom_y
            state["overlay_position"] = "Personalizado"

            if "overlay" not in config:
                config["overlay"] = {}
            config["overlay"]["custom_x"] = self.custom_x
            config["overlay"]["custom_y"] = self.custom_y
            config["overlay"]["position"] = "Personalizado"
            save_config(config)

            ui_queue.put(("LOG", "HUD", f"🔒 HUD travado e salvo na posição X: {self.custom_x}, Y: {self.custom_y}!", "green"))

        if self.on_position_changed:
            self.on_position_changed()

    def bind_drag_events(self, widget):
        try:
            widget.config(cursor="fleur")
        except Exception:
            pass
        widget.bind("<Button-1>", self.start_drag)
        widget.bind("<B1-Motion>", self.do_drag)
        widget.bind("<ButtonRelease-1>", self.on_drag_release)
        for child in widget.winfo_children():
            if child == self.hdr_dot:
                continue
            self.bind_drag_events(child)

    def unbind_drag_events(self, widget):
        try:
            widget.config(cursor="")
        except Exception:
            pass
        widget.unbind("<Button-1>")
        widget.unbind("<B1-Motion>")
        widget.unbind("<ButtonRelease-1>")
        for child in widget.winfo_children():
            self.unbind_drag_events(child)

    def start_drag(self, event):
        self._drag_start_x = event.x_root - self.win.winfo_x()
        self._drag_start_y = event.y_root - self.win.winfo_y()

    def do_drag(self, event):
        new_x = event.x_root - self._drag_start_x
        new_y = event.y_root - self._drag_start_y
        self.custom_x = new_x
        self.custom_y = new_y
        self.win.geometry(f"{self.width}x{self.height}+{new_x}+{new_y}")

    def on_drag_release(self, event):
        self.custom_x = self.win.winfo_x()
        self.custom_y = self.win.winfo_y()
        state["overlay_custom_x"] = self.custom_x
        state["overlay_custom_y"] = self.custom_y
        state["overlay_position"] = "Personalizado"
        if "overlay" not in config:
            config["overlay"] = {}
        config["overlay"]["custom_x"] = self.custom_x
        config["overlay"]["custom_y"] = self.custom_y
        config["overlay"]["position"] = "Personalizado"
        save_config(config)
        if self.on_position_changed:
            self.on_position_changed()

    def reset_to_default(self):
        self.custom_x = None
        self.custom_y = None
        state["overlay_custom_x"] = None
        state["overlay_custom_y"] = None
        state["overlay_position"] = "Superior Esquerdo"
        state["overlay_monitor"] = "Auto (Onde o jogo estiver)"
        if "overlay" not in config:
            config["overlay"] = {}
        config["overlay"]["custom_x"] = None
        config["overlay"]["custom_y"] = None
        config["overlay"]["position"] = "Superior Esquerdo"
        config["overlay"]["monitor"] = "Auto (Onde o jogo estiver)"
        save_config(config)

        if self.is_dragging:
            self.toggle_drag_mode(False)

        self.reposition(force=True)
        if self.on_position_changed:
            self.on_position_changed()
        ui_queue.put(("LOG", "HUD", "🔄 Posição do HUD redefinida para o padrão!", "cyan"))

    def reposition(self, force=False):
        if not state["overlay_enabled"]:
            self.win.withdraw()
            return

        self.win.deiconify()

        if self.is_dragging:
            return

        # Se o usuário arrastou e tem uma posição personalizada salva:
        if self.custom_x is not None and self.custom_y is not None:
            geom = f"{self.width}x{self.height}+{self.custom_x}+{self.custom_y}"
            if force or self.last_monitor_rect != (self.custom_x, self.custom_y):
                self.last_monitor_rect = (self.custom_x, self.custom_y)
                self.win.geometry(geom)
            return

        mon_choice = state.get("overlay_monitor", "Auto (Onde o jogo estiver)")
        monitors = get_all_monitors()
        m_rect = None

        if mon_choice.startswith("Monitor ") and len(monitors) > 0:
            try:
                idx = int(mon_choice.split()[1]) - 1
                if 0 <= idx < len(monitors):
                    m = monitors[idx]
                    m_rect = (m['left'], m['top'], m['right'], m['bottom'])
            except Exception:
                pass

        if m_rect is None:
            gui_hwnd = None
            try:
                gui_hwnd = user32.GetParent(self.parent.winfo_id())
            except Exception:
                pass
            m_rect = get_foreground_monitor_rect(gui_hwnd)

        ml, mt, mr, mb = m_rect
        pos = state.get("overlay_position", "Superior Esquerdo")

        margin = 24
        if pos == "Superior Direito":
            x = mr - self.width - margin
            y = mt + margin
        elif pos == "Inferior Esquerdo":
            x = ml + margin
            y = mb - self.height - margin - 35
        elif pos == "Inferior Direito":
            x = mr - self.width - margin
            y = mb - self.height - margin - 35
        else:  # Superior Esquerdo
            x = ml + margin
            y = mt + margin

        if force or self.last_monitor_rect != (x, y):
            self.last_monitor_rect = (x, y)
            self.win.geometry(f"{self.width}x{self.height}+{x}+{y}")

    def update_status(self):
        # 1. Caminhada
        if state["walking"]:
            self.row_walk["status"].config(text="ANDANDO", fg="#ffffff", bg="#059669")
        else:
            self.row_walk["status"].config(text="OFF", fg="#64748b", bg="#171b26")

        # 2. Corrida
        if state["sprinting"]:
            self.row_sprint["status"].config(text="CORRENDO", fg="#ffffff", bg="#d97706")
        else:
            self.row_sprint["status"].config(text="OFF", fg="#64748b", bg="#171b26")

        # 3. Minerador com Exibição Explícita do Slot Ativo (MINERANDO 1, 2, 3)
        if state["autoclicking"]:
            miner_cfg = config.get("miner", {})
            if miner_cfg.get("auto_swap", True):
                cur_s = state.get("miner_active_slot", 1)
                self.row_miner["status"].config(text=f"MINERANDO {cur_s}", fg="#ffffff", bg="#7c3aed")
            else:
                self.row_miner["status"].config(text="MINERANDO", fg="#ffffff", bg="#7c3aed")
        else:
            self.row_miner["status"].config(text="OFF", fg="#64748b", bg="#171b26")

        # 4. Pesca
        if state["fishing_auto"]:
            self.row_fish["status"].config(text="AUTO", fg="#ffffff", bg="#0284c7")
        elif state["fishing_mode"] == "semi":
            self.row_fish["status"].config(text="1-TOQUE", fg="#38bdf8", bg="#0c4a6e")
        else:
            self.row_fish["status"].config(text="OFF", fg="#64748b", bg="#171b26")

        # 6. Brilho maximo (Numpad 9)
        if globals().get("_brilho_ativo", False):
            self.row_brilho["status"].config(text="ON", fg="#111827", bg="#facc15")
        else:
            self.row_brilho["status"].config(text="OFF", fg="#64748b", bg="#171b26")

        # 5. Parar Tudo (Kill-Switch)
        if state["walking"] or state["sprinting"] or state["autoclicking"] or state["fishing_auto"]:
            self.row_stop["status"].config(text="KILL", fg="#fca5a5", bg="#7f1d1d")
        else:
            self.row_stop["status"].config(text="PRONTO", fg="#64748b", bg="#171b26")

# -------------------------------------------------------------
# Calibração v1.6.0: ajusta no app + sobreposição só pra mostrar
# -------------------------------------------------------------
class SquaresOverlay:
    """3 janelinhas iguais ao HUD (alpha + click-through), uma por slot."""
    COLORS = ["#38bdf8", "#f59e0b", "#a78bfa"]
    def __init__(self, parent):
        debug_log(f"SquaresOverlay: criando 3 janelinhas, parent={parent}")
        self.parent = parent
        self.wins = []
        for i in range(3):
            win = tk.Toplevel(parent)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.attributes("-alpha", 0.92)
            win.configure(bg="#0b0d13")
            frame = tk.Frame(win, bg="#0b0d13", highlightthickness=3, highlightbackground=self.COLORS[i])
            frame.pack(fill="both", expand=True)
            tk.Label(frame, text=f"SLOT {i+1}", font=("Segoe UI", 9, "bold"),
                     fg=self.COLORS[i], bg="#0b0d13").pack(expand=True)
            win.update_idletasks()
            try:
                hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
                style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
                user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                    style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)
            except Exception as e:
                debug_log(f"SquaresOverlay slot {i+1}: erro no estilo click-through: {e}")
            self.wins.append(win)
            debug_log(f"SquaresOverlay slot {i+1}: janela criada id={win.winfo_id()}")
    def show_squares(self, pos, bw, bh):
        sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        debug_log(f"show_squares pos={pos} bw={bw} bh={bh} tela={sw}x{sh}")
        side = int(bw)
        for win, (x, y) in zip(self.wins, pos):
            cx = max(0, min(int(x), sw - side))
            cy = max(0, min(int(y) - side + int(bh), sh - side))
            win.geometry(f"{side}x{side}+{cx}+{cy}")
            win.update_idletasks(); win.update()
            hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
            user32.SetWindowPos(hwnd, -1, cx, cy, side, side, 0x10 | 0x40)
            win.update()
            win.attributes("-topmost", True)
            win.lift()
            win.update_idletasks()
            debug_log(f"  janela em {win.winfo_x()},{win.winfo_y()} {win.winfo_width()}x{win.winfo_height()} visivel={win.winfo_viewable()}")
    def destroy(self):
        for win in self.wins:
            try:
                win.destroy()
            except Exception:
                pass
        self.wins = []

class OverlayCalibrationDialog(tk.Toplevel):
    """Ajusta a posição aqui no app; Testar mostra a sobreposição."""
    def __init__(self, parent, on_save_callback):
        super().__init__(parent)
        self.parent = parent; self.on_save = on_save_callback
        self.title("🎯 Calibração — ajustar e testar")
        self.configure(bg="#0f1117"); self.transient(parent)
        self.geometry("520x400")
        self.sw = user32.GetSystemMetrics(0); self.sh = user32.GetSystemMetrics(1)
        miner_cfg = config.get("miner", {})
        positions = miner_cfg.get("slot_positions")
        valid = positions and len(positions) >= 3 and all(
            0 <= int(x) < self.sw and 0 <= int(y) < self.sh for x, y in positions[:3])
        if valid:
            self.pos = [[int(x), int(y)] for x, y in positions[:3]]
        else:
            debug_log(f"Posição salva inválida/fora da tela {positions}, usando pré-definição")
            self.pos = preset_slot_positions(self.sw, self.sh)
        self.bw = int(miner_cfg.get("slot_box_w", max(30, int(SLOT_PRESET_W * self.sw))))
        self.bh = int(miner_cfg.get("slot_box_h", max(8, int(SLOT_PRESET_H * self.sh))))
        self.overlay = None
        tk.Label(self, text="Ajuste com Ctrl + setas (funciona dentro do jogo,\nmovem os 3 juntos). Testar mostra/esconde os quadrados.",
                 font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#0f1117", justify="center").pack(pady=10)
        pad = tk.Frame(self, bg="#0f1117"); pad.pack(pady=4)
        def btn(txt, dx, dy, r, c):
            tk.Button(pad, text=txt, font=("Segoe UI", 12, "bold"), fg="#ffffff", bg="#202534", bd=0,
                      width=4, height=2, cursor="hand2", command=lambda: self.nudge(dx, dy)).grid(row=r, column=c, padx=3, pady=3)
        btn("⬆", 0, -1, 0, 1); btn("⬅", -1, 0, 1, 0); btn("⬇", 0, 1, 1, 1); btn("➡", 1, 0, 1, 2)
        self.step_var = tk.IntVar(value=5)
        row = tk.Frame(self, bg="#0f1117"); row.pack(pady=4)
        tk.Label(row, text="Passo:", font=("Segoe UI", 8, "bold"), fg="#cbd5e1", bg="#0f1117").pack(side="left")
        for v in (1, 5, 10, 25):
            tk.Radiobutton(row, text=f"{v}px", value=v, variable=self.step_var, font=("Segoe UI", 8),
                           fg="#38bdf8", selectcolor="#0f1117", bg="#0f1117", activebackground="#0f1117").pack(side="left", padx=2)
        self.pos_lbl = tk.Label(self, text="", font=("Segoe UI", 8), fg="#64748b", bg="#0f1117")
        self.pos_lbl.pack(pady=2)
        btns = tk.Frame(self, bg="#0f1117"); btns.pack(pady=8)
        self.test_btn = tk.Button(btns, text="👁️ Testar (mostrar quadrados)", font=("Segoe UI", 9, "bold"),
                                  fg="#ffffff", bg="#2563eb", bd=0, padx=14, pady=6, cursor="hand2", command=self.toggle_overlay)
        self.test_btn.pack(side="left", padx=4)
        tk.Button(btns, text="✨ Ajuste automático", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#059669", bd=0,
                  padx=12, pady=6, cursor="hand2", command=self.auto_adjust).pack(side="left", padx=4)
        tk.Button(btns, text="↺ Pré-definição", font=("Segoe UI", 9), fg="#cbd5e1", bg="#202534", bd=0,
                  padx=12, pady=6, cursor="hand2", command=self.use_preset).pack(side="left", padx=4)
        tk.Button(btns, text="💾 Salvar", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#059669", bd=0,
                  padx=14, pady=6, cursor="hand2", command=self.save).pack(side="left", padx=4)
        tk.Button(self, text="🖥️ Abrir log (CMD)", font=("Segoe UI", 8), fg="#cbd5e1", bg="#202534", bd=0,
                  padx=10, pady=4, cursor="hand2", command=open_log_console).pack(pady=(0, 8))
        self.bind("<Key>", self.on_key)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.update_lbl(); self.focus_force()
    def update_lbl(self):
        self.pos_lbl.config(text=f"Slot 1 em ({self.pos[0][0]}, {self.pos[0][1]}) · quadrado {self.bw}x{self.bh}")
        if self.overlay:
            self.overlay.show_squares(self.pos, self.bw, self.bh)
    def auto_adjust(self):
        """Print da tela, reconhece a barra de itens e encaixa os 3 quadrados."""
        try:
            if self.overlay:
                self.overlay.destroy(); self.overlay = None
            self.update_idletasks()
            import time as _t; _t.sleep(0.35)
            shot = ImageGrab.grab().convert("L")
            w, h = shot.size; px = shot.load()
            y0, y1 = int(h * 0.90), h - 2
            edge = [0] * w
            for x in range(1, w):
                edge[x] = sum(abs(px[x, y] - px[x - 1, y]) for y in range(y0, y1, 2))
            best = None
            for period in range(max(40, int(w * 0.03)), int(w * 0.06)):
                for phase in range(period):
                    score = sum(edge[x] for x in range(phase, w, period) if w * 0.25 < x < w * 0.75)
                    if best is None or score > best[0]:
                        best = (score, period, phase)
            score, period, phase = best
            preset = preset_slot_positions(w, h)
            cols = [x for x in range(phase, w, period)]
            first = min(cols, key=lambda x: abs(x - preset[0][0]))
            slot_w = max(30, period - 8)
            self.bw = slot_w
            self.pos = [[first + i * period, preset[0][1]] for i in range(3)]
            debug_log(f"Ajuste automático: período={period} primeiro={first} pos={self.pos}")
            self.update_lbl()
            self.toggle_overlay()
        except Exception:
            debug_log("ERRO ajuste automático:\n" + _tb.format_exc())
    def _poll_global_keys(self):
        if not self.winfo_exists():
            return
        try:
            ctrl = user32.GetAsyncKeyState(0x11) & 0x8000
            if ctrl:
                for vk, (dx, dy) in ((0x25, (-1, 0)), (0x27, (1, 0)), (0x26, (0, -1)), (0x28, (0, 1))):
                    if user32.GetAsyncKeyState(vk) & 0x0001:
                        self.nudge(dx, dy)
        except Exception:
            pass
        self.after(80, self._poll_global_keys)
    def nudge(self, dx, dy):
        step = self.step_var.get()
        self.pos = [[x + dx * step, y + dy * step] for x, y in self.pos]
        self.update_lbl()
    def on_key(self, e):
        moves = {"Left": (-1, 0), "Right": (1, 0), "Up": (0, -1), "Down": (0, 1)}
        if e.keysym in moves:
            self.nudge(*moves[e.keysym])
        elif e.keysym in ("Return", "KP_Enter"):
            self.save()
        elif e.keysym == "Escape":
            self.close()
    def toggle_overlay(self):
        debug_log(f"toggle_overlay clicado, overlay atual={self.overlay is not None}, pos={self.pos}")
        try:
            self._toggle_overlay()
        except Exception:
            debug_log("ERRO toggle_overlay:\n" + _tb.format_exc())
    def _toggle_overlay(self):
        if self.overlay:
            self.overlay.destroy(); self.overlay = None
            self.test_btn.config(text="👁️ Testar (mostrar quadrados)", bg="#2563eb")
        else:
            self.overlay = SquaresOverlay(self.parent)
            self.overlay.show_squares(self.pos, self.bw, self.bh)
            self.test_btn.config(text="🙈 Esconder quadrados", bg="#b45309")
    def use_preset(self):
        self.pos = preset_slot_positions(self.sw, self.sh)
        self.bw = max(30, int(SLOT_PRESET_W * self.sw)); self.bh = max(8, int(SLOT_PRESET_H * self.sh))
        self.update_lbl()
    def save(self):
        config.setdefault("miner", {})["slot_positions"] = [[int(x), int(y)] for x, y in self.pos]
        config["miner"]["slot_box_w"] = int(self.bw); config["miner"]["slot_box_h"] = int(self.bh)
        config["miner"]["slot1_x"] = int(self.pos[0][0])
        config["miner"]["slot1_y"] = int(self.pos[0][1] + self.bh // 2)
        config["miner"]["slot_spacing"] = int(self.pos[1][0] - self.pos[0][0])
        save_config(config)
        ui_queue.put(("LOG", "CALIBRAÇÃO", f"Quadrados salvos: {config['miner']['slot_positions']}", "green"))
        self.close(); self.on_save()
    def close(self):
        if self.overlay:
            self.overlay.destroy(); self.overlay = None
        self.destroy()

# -------------------------------------------------------------
# Calibração por print v1.5.0: captura a tela e ajusta no app
# -------------------------------------------------------------
# Pré-definição proporcional (medida no print 1600x900 do usuário):
# barras de vida dos Slots 1/2/3 na parte inferior da tela.
SLOT_PRESET = [(0.3406, 0.9844), (0.3844, 0.9844), (0.4281, 0.9844)]
SLOT_PRESET_W = 0.0388
SLOT_PRESET_H = 0.0133

def preset_slot_positions(sw, sh):
    return [[int(x * sw), int(y * sh)] for x, y in SLOT_PRESET]

class PrintCalibrationDialog(tk.Toplevel):
    """Captura um print da tela (jogo) e mostra dentro do app.
    O usuário arrasta os 3 quadrados sobre o print; setas movem os 3 juntos."""
    COLORS = ["#38bdf8", "#f59e0b", "#a78bfa"]

    def __init__(self, parent, on_save_callback):
        super().__init__(parent)
        self.parent = parent
        self.on_save = on_save_callback
        self.title("🎯 Calibração por print — arraste os quadrados")
        self.configure(bg="#0f1117")
        self.transient(parent)
        self.sw = user32.GetSystemMetrics(0); self.sh = user32.GetSystemMetrics(1)
        self.scale = min(1100 / self.sw, 620 / self.sh)
        self.cw, self.ch = int(self.sw * self.scale), int(self.sh * self.scale)
        miner_cfg = config.get("miner", {})
        positions = miner_cfg.get("slot_positions")
        if positions and len(positions) >= 3 and all(positions[:3]):
            self.pos = [[int(x), int(y)] for x, y in positions[:3]]
        else:
            self.pos = preset_slot_positions(self.sw, self.sh)
        self.bw = int(miner_cfg.get("slot_box_w", 64)); self.bh = int(miner_cfg.get("slot_box_h", 18))
        self.selected = 0; self.drag = None; self.photo = None
        top = tk.Frame(self, bg="#161922"); top.pack(fill="x", padx=10, pady=8)
        tk.Label(top, text="Arraste os quadrados até a barra de vida de cada ferramenta. Setas movem os 3 juntos (Shift=10px).",
                 font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#161922").pack(side="left")
        tk.Button(top, text="📸 Novo print do jogo (3s)", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#2563eb", bd=0,
                  padx=10, pady=4, cursor="hand2", command=self.capture_delayed).pack(side="right", padx=4)
        tk.Button(top, text="↺ Pré-definição", font=("Segoe UI", 8), fg="#cbd5e1", bg="#202534", bd=0,
                  padx=10, pady=4, cursor="hand2", command=self.use_preset).pack(side="right", padx=4)
        self.canvas = tk.Canvas(self, width=self.cw, height=self.ch, bg="#000000", highlightthickness=1, highlightbackground="#252a3a")
        self.canvas.pack(padx=10, pady=4)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "drag", None))
        bottom = tk.Frame(self, bg="#0f1117"); bottom.pack(fill="x", padx=10, pady=8)
        self.status_lbl = tk.Label(bottom, text="", font=("Segoe UI", 8), fg="#38bdf8", bg="#0f1117")
        self.status_lbl.pack(side="left")
        tk.Button(bottom, text="💾 Salvar e fechar", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#059669", bd=0,
                  padx=16, pady=5, cursor="hand2", command=self.save).pack(side="right")
        self.bind("<Key>", self.on_key)
        self.photo = None
        self.shot = None
        # Esconde tudo e espera o usuário voltar pro jogo antes de printar
        self.after(100, self.capture_delayed)

    def capture_delayed(self):
        self.status_lbl.config(text="Volte pro jogo... print em 3s")
        try:
            self.parent.withdraw()
        except Exception:
            pass
        self.withdraw()
        self.after(3000, self.capture_now)

    def capture_now(self):
        try:
            shot = ImageGrab.grab()
            self.shot = shot
            small = shot.resize((self.cw, self.ch))
            from PIL import ImageTk
            self.photo = ImageTk.PhotoImage(small)
        except Exception:
            self.photo = None
        try:
            self.parent.deiconify()
        except Exception:
            pass
        self.deiconify(); self.lift(); self.focus_force()
        self.draw(); self.live_test()

    def use_preset(self):
        self.pos = preset_slot_positions(self.sw, self.sh)
        self.bw = max(30, int(SLOT_PRESET_W * self.sw)); self.bh = max(8, int(SLOT_PRESET_H * self.sh))
        self.draw(); self.live_test()

    def draw(self):
        c = self.canvas; c.delete("all")
        if self.photo:
            c.create_image(0, 0, anchor="nw", image=self.photo)
        for i, (x, y) in enumerate(self.pos):
            cx, cy = x * self.scale, y * self.scale
            w, h = max(18, self.bw * self.scale), max(8, self.bh * self.scale)
            c.create_rectangle(cx, cy, cx + w, cy + h, outline=self.COLORS[i], width=3 if i == self.selected else 2)
            c.create_text(cx + w / 2, cy - 10, text=f"SLOT {i+1}", fill=self.COLORS[i], font=("Segoe UI", 9, "bold"))

    def on_press(self, e):
        for i in range(2, -1, -1):
            x, y = self.pos[i][0] * self.scale, self.pos[i][1] * self.scale
            w, h = max(18, self.bw * self.scale), max(8, self.bh * self.scale)
            if x - 6 <= e.x <= x + w + 6 and y - 20 <= e.y <= y + h + 6:
                self.selected = i; self.drag = (e.x - x, e.y - y); self.draw(); return

    def on_drag(self, e):
        if self.drag:
            dx, dy = self.drag
            nx = (e.x - dx) / self.scale; ny = (e.y - dy) / self.scale
            mx, my = nx - self.pos[self.selected][0], ny - self.pos[self.selected][1]
            self.pos = [[x + mx, y + my] for x, y in self.pos]
            self.draw()

    def on_key(self, e):
        step = 10 if (e.state & 0x1) else 1
        moves = {"Left": (-step, 0), "Right": (step, 0), "Up": (0, -step), "Down": (0, step)}
        if e.keysym in moves:
            dx, dy = moves[e.keysym]
            self.pos = [[x + dx, y + dy] for x, y in self.pos]
            self.draw(); self.live_test()
        elif e.keysym in ("Return", "KP_Enter"):
            self.save()
        elif e.keysym == "Escape":
            self.destroy()

    def live_test(self):
        # Testa a leitura no print capturado (sem tocar no jogo)
        try:
            res = []
            for i, (x, y) in enumerate(self.pos, 1):
                box = self.shot.crop((int(x), int(y), int(x + self.bw), int(y + self.bh)))
                arr = np.array(box); r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
                cnt = int(np.sum(((g > 85) & (b < 75)) | ((r > 110) & (b < 75))))
                res.append(f"Slot {i}: {'VIDA OK' if cnt >= 6 else 'sem barra'} ({cnt}px)")
            self.status_lbl.config(text=" | ".join(res))
        except Exception:
            pass

    def save(self):
        config.setdefault("miner", {})["slot_positions"] = [[int(x), int(y)] for x, y in self.pos]
        config["miner"]["slot_box_w"] = int(self.bw); config["miner"]["slot_box_h"] = int(self.bh)
        config["miner"]["slot1_x"] = int(self.pos[0][0])
        config["miner"]["slot1_y"] = int(self.pos[0][1] + self.bh // 2)
        config["miner"]["slot_spacing"] = int(self.pos[1][0] - self.pos[0][0])
        save_config(config)
        ui_queue.put(("LOG", "CALIBRAÇÃO", f"Quadrados salvos pelo print: {config['miner']['slot_positions']}", "green"))
        self.on_save(); self.destroy()

# -------------------------------------------------------------
# Calibração visual v1.3.0: 3 quadrados arrastáveis sobre o jogo
# -------------------------------------------------------------
class DragCalibrationOverlay(tk.Toplevel):
    """Tela transparente por cima do jogo com 3 quadrados (Slots 1, 2, 3).
    O usuário arrasta cada quadrado até ficar em cima da barra de vida da
    ferramenta. Setas do teclado movem o quadrado selecionado de 1 em 1px
    (Shift = 10px). Enter/Salvar grava; Esc cancela sem salvar."""
    COLORS = ["#38bdf8", "#f59e0b", "#a78bfa"]

    def __init__(self, parent, on_save_callback):
        super().__init__(parent)
        self.parent = parent
        self.on_save = on_save_callback
        self.title("Calibração visual — arraste os quadrados")
        sw = user32.GetSystemMetrics(0); sh = user32.GetSystemMetrics(1)
        self.geometry(f"{sw}x{sh}+0+0")
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(bg="#010203")
        try:
            self.attributes("-transparentcolor", "#010203")
        except Exception:
            self.attributes("-alpha", 0.35)
        miner_cfg = config.get("miner", {})
        self.bw = int(miner_cfg.get("slot_box_w", 64))
        self.bh = int(miner_cfg.get("slot_box_h", 18))
        positions = miner_cfg.get("slot_positions")
        if positions and len(positions) >= 3 and all(positions[:3]):
            self.pos = [[int(x), int(y)] for x, y in positions[:3]]
        elif miner_cfg.get("slot1_x") is not None:
            x0 = int(miner_cfg["slot1_x"]); y0 = int(miner_cfg["slot1_y"]) - self.bh // 2
            sp = int(miner_cfg.get("slot_spacing", 72))
            self.pos = [[x0 + i * sp, y0] for i in range(3)]
        else:
            cx, cy = sw // 2, sh - 160
            self.pos = [[cx - 110 + i * 80, cy] for i in range(3)]
        self.selected = 0
        self.drag = None
        self.canvas = tk.Canvas(self, width=sw, height=sh, bg="#010203", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "drag", None))
        self.bind("<Key>", self.on_key)
        self.focus_force()
        self.draw()
        self.after(400, self.live_test)

    def draw(self):
        c = self.canvas
        c.delete("all")
        sw = user32.GetSystemMetrics(0)
        # Painel de instruções (clicável)
        c.create_rectangle(sw // 2 - 340, 18, sw // 2 + 340, 118, fill="#161922", outline="#38bdf8", width=2, tags="panel")
        c.create_text(sw // 2, 38, text="🎯 ARRASTE cada quadrado até a barra de vida da ferramenta (Slots 1, 2 e 3)",
                      fill="#ffffff", font=("Segoe UI", 11, "bold"), tags="panel")
        c.create_text(sw // 2, 60, text="Arrastar ou setas movem os 3 juntos (Shift = 10px). Verde = barra detectada.",
                      fill="#9ca3af", font=("Segoe UI", 9), tags="panel")
        c.create_rectangle(sw // 2 - 190, 76, sw // 2 - 20, 106, fill="#059669", outline="", tags="save")
        c.create_text(sw // 2 - 105, 91, text="💾 SALVAR (Enter)", fill="#ffffff", font=("Segoe UI", 10, "bold"), tags="save")
        c.create_rectangle(sw // 2 + 20, 76, sw // 2 + 190, 106, fill="#7f1d1d", outline="", tags="cancel")
        c.create_text(sw // 2 + 105, 91, text="✖ CANCELAR (Esc)", fill="#ffffff", font=("Segoe UI", 10, "bold"), tags="cancel")
        for i, (x, y) in enumerate(self.pos):
            col = self.COLORS[i]
            width = 4 if i == self.selected else 2
            c.create_rectangle(x, y, x + self.bw, y + self.bh, outline=col, width=width, tags=f"box{i}")
            c.create_text(x + self.bw // 2, y - 12, text=f"SLOT {i+1}", fill=col,
                          font=("Segoe UI", 10, "bold"), tags=f"box{i}")
            st = getattr(self, "status", ["", "", ""])[i]
            if st:
                c.create_text(x + self.bw // 2, y + self.bh + 12, text=st,
                              fill="#10b981" if "OK" in st else "#f59e0b",
                              font=("Segoe UI", 8, "bold"), tags=f"box{i}")

    def on_press(self, e):
        sw = user32.GetSystemMetrics(0)
        if sw // 2 - 190 <= e.x <= sw // 2 - 20 and 76 <= e.y <= 106:
            return self.save()
        if sw // 2 + 20 <= e.x <= sw // 2 + 190 and 76 <= e.y <= 106:
            return self.destroy()
        for i in range(2, -1, -1):
            x, y = self.pos[i]
            if x - 6 <= e.x <= x + self.bw + 6 and y - 22 <= e.y <= y + self.bh + 6:
                self.selected = i
                self.drag = (e.x - x, e.y - y)
                self.draw()
                return

    def on_drag(self, e):
        if self.drag:
            dx, dy = self.drag
            nx, ny = e.x - dx, e.y - dy
            mx = nx - self.pos[self.selected][0]
            my = ny - self.pos[self.selected][1]
            self.pos = [[x + mx, y + my] for x, y in self.pos]
            self.draw()

    def on_key(self, e):
        step = 10 if (e.state & 0x1) else 1
        moves = {"Left": (-step, 0), "Right": (step, 0), "Up": (0, -step), "Down": (0, step)}
        if e.keysym in moves:
            dx, dy = moves[e.keysym]
            self.pos = [[x + dx, y + dy] for x, y in self.pos]
            self.draw()
        elif e.keysym in ("Return", "KP_Enter"):
            self.save()
        elif e.keysym == "Escape":
            self.destroy()
        elif e.keysym in ("1", "2", "3"):
            self.selected = int(e.keysym) - 1
            self.draw()

    def live_test(self):
        if not self.winfo_exists():
            return
        # Limpa os quadrados por um instante (sem esconder a janela, pra não bugar tela cheia)
        self.canvas.delete("all")
        self.update_idletasks()
        time.sleep(0.06)
        old = config.get("miner", {}).get("slot_positions")
        config.setdefault("miner", {})["slot_positions"] = [list(p) for p in self.pos]
        self.status = []
        for s in (1, 2, 3):
            has, cnt = check_slot_durability(s)
            self.status.append(f"VIDA OK ({cnt}px)" if has and cnt > 0 else "sem barra aqui")
        if old is None:
            config["miner"].pop("slot_positions", None)
        else:
            config["miner"]["slot_positions"] = old
        self.draw()
        self.after(1500, self.live_test)

    def save(self):
        if "miner" not in config:
            config["miner"] = {}
        config["miner"]["slot_positions"] = [[int(x), int(y)] for x, y in self.pos]
        config["miner"]["slot1_x"] = int(self.pos[0][0])
        config["miner"]["slot1_y"] = int(self.pos[0][1] + self.bh // 2)
        if len(self.pos) > 1:
            config["miner"]["slot_spacing"] = int(self.pos[1][0] - self.pos[0][0])
        save_config(config)
        ui_queue.put(("LOG", "CALIBRAÇÃO", f"Quadrados salvos: {config['miner']['slot_positions']}", "green"))
        self.on_save()
        self.destroy()

# -------------------------------------------------------------
# Janela Modal de Calibração com Auto-Lock da Barra de Vida
# -------------------------------------------------------------
class SlotCalibrationDialog(tk.Toplevel):
    def __init__(self, parent, on_save_callback):
        super().__init__(parent)
        self.parent = parent
        self.on_save = on_save_callback
        self.title("🎯 Calibração de Slots de Ferramenta (Deadside)")
        self.geometry("560x490")
        self.minsize(540, 460)
        self.configure(bg="#0f1117")
        self.transient(parent)
        self.grab_set()

        self.f8_active = True
        self.countdown_val = 0

        self.build_ui()
        self.center_window()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.poll_f8()

    def center_window(self):
        self.update_idletasks()
        try:
            px = self.parent.winfo_x()
            py = self.parent.winfo_y()
            pw = self.parent.winfo_width()
            ph = self.parent.winfo_height()
            w = 560
            h = 490
            x = px + max(0, (pw - w) // 2)
            y = py + max(0, (ph - h) // 2)
            self.geometry(f"{w}x{h}+{x}+{y}")
        except Exception:
            pass

    def build_ui(self):
        # Header
        header = tk.Frame(self, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        header.pack(fill="x", padx=12, pady=(10, 6))

        h_inner = tk.Frame(header, bg="#161922")
        h_inner.pack(fill="x", padx=12, pady=8)

        t_lbl = tk.Label(h_inner, text="🎯 CALIBRAÇÃO DOS SLOTS DE FERRAMENTA", font=("Segoe UI", 11, "bold"), fg="#ffffff", bg="#161922")
        t_lbl.pack(anchor="w")

        s_lbl = tk.Label(h_inner, text="O bot usa Auto-Lock para travar exatamente na barra de vida do Slot 1, 2 e 3.", font=("Segoe UI", 8), fg="#9ca3af", bg="#161922")
        s_lbl.pack(anchor="w", pady=(2, 0))

        # Painel Central
        body = tk.Frame(self, bg="#0f1117")
        body.pack(fill="both", expand=True, padx=12, pady=4)

        # Card Método 0 (v1.3.0): quadrados arrastáveis sobre o jogo
        c0 = tk.Frame(body, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#059669")
        c0.pack(fill="x", pady=3)
        c0_in = tk.Frame(c0, bg="#161922")
        c0_in.pack(fill="x", padx=10, pady=8)
        tk.Label(c0_in, text="👁️ Método novo: ajustar aqui e testar com quadradinhos (recomendado)", font=("Segoe UI", 9, "bold"), fg="#10b981", bg="#161922").pack(anchor="w")
        tk.Label(c0_in, text="Ajuste com as setas, aperte Testar pra ver os quadrados por cima do jogo/Windows, salve e eles somem.", font=("Segoe UI", 8), fg="#cbd5e1", bg="#161922").pack(anchor="w", pady=(2, 4))
        tk.Button(c0_in, text="👁️ Ajustar e testar", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#059669",
                  activebackground="#047857", activeforeground="#ffffff", bd=0, padx=12, pady=5, cursor="hand2",
                  command=self.open_print_calib).pack(anchor="w")

        # Card Método 1: Tecla F8 com Auto-Lock
        c1 = tk.Frame(body, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        c1.pack(fill="x", pady=3)

        c1_in = tk.Frame(c1, bg="#161922")
        c1_in.pack(fill="x", padx=10, pady=8)

        m1_t = tk.Label(c1_in, text="⚡ Método 1: Mirar no Slot 1 e apertar F8 (Mais Rápido & Preciso)", font=("Segoe UI", 9, "bold"), fg="#38bdf8", bg="#161922")
        m1_t.pack(anchor="w")

        m1_d = tk.Label(c1_in, text="Entre no jogo, coloque o cursor do mouse em cima da barra de vida do SLOT 1 e aperte F8!", font=("Segoe UI", 8), fg="#cbd5e1", bg="#161922")
        m1_d.pack(anchor="w", pady=(2, 0))

        # Card Método 2: Auto-Scan na Tela
        c2 = tk.Frame(body, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        c2.pack(fill="x", pady=3)

        c2_in = tk.Frame(c2, bg="#161922")
        c2_in.pack(fill="x", padx=10, pady=8)

        m2_t = tk.Label(c2_in, text="🔍 Método 2: Detecção Automática na Tela", font=("Segoe UI", 9, "bold"), fg="#f59e0b", bg="#161922")
        m2_t.pack(anchor="w")

        m2_d = tk.Label(c2_in, text="Varre o jogo procurando os 3 slots com barras de durabilidade automaticamente.", font=("Segoe UI", 8), fg="#cbd5e1", bg="#161922")
        m2_d.pack(anchor="w", pady=(2, 4))

        scan_btn = tk.Button(
            c2_in, text="🔍 Volte pro jogo e aperte Scroll Lock", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#2563eb",
            activebackground="#1d4ed8", activeforeground="#ffffff", bd=0, padx=10, pady=4, cursor="hand2", command=self.run_auto_scan
        )
        scan_btn.pack(anchor="w")

        # Coordenadas Atuais e Ajuste Fino
        c3 = tk.Frame(body, bg="#13161e", bd=0, highlightthickness=1, highlightbackground="#1f2330")
        c3.pack(fill="x", pady=4)

        c3_in = tk.Frame(c3, bg="#13161e")
        c3_in.pack(fill="x", padx=10, pady=6)

        miner_cfg = config.get("miner", {})
        cur_x = miner_cfg.get("slot1_x", "Não Calibrado")
        cur_y = miner_cfg.get("slot1_y", "Não Calibrado")

        coord_row = tk.Frame(c3_in, bg="#13161e")
        coord_row.pack(fill="x")

        pos_title = tk.Label(coord_row, text="📍 Posição da Barra do Slot 1:", font=("Segoe UI", 8, "bold"), fg="#9ca3af", bg="#13161e")
        pos_title.pack(side="left")

        self.coord_lbl = tk.Label(coord_row, text=f"X: {cur_x} | Y: {cur_y}", font=("Segoe UI", 8, "bold"), fg="#10b981", bg="#13161e")
        self.coord_lbl.pack(side="left", padx=8)

        test_btn = tk.Button(
            coord_row, text="🔍 Testar Leitura", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#0284c7",
            activebackground="#0369a1", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2", command=self.test_detection
        )
        test_btn.pack(side="right")

        # Botões de Ajuste Fino (Pixels)
        adj_row = tk.Frame(c3_in, bg="#13161e")
        adj_row.pack(fill="x", pady=(4, 0))

        adj_lbl = tk.Label(adj_row, text="Ajuste Fino (+-2px):", font=("Segoe UI", 7), fg="#64748b", bg="#13161e")
        adj_lbl.pack(side="left", padx=(0, 4))

        tk.Button(adj_row, text="▲ Cima", font=("Segoe UI", 7), fg="#cbd5e1", bg="#1e293b", bd=0, padx=4, command=lambda: self.adjust_pos(0, -2)).pack(side="left", padx=1)
        tk.Button(adj_row, text="▼ Baixo", font=("Segoe UI", 7), fg="#cbd5e1", bg="#1e293b", bd=0, padx=4, command=lambda: self.adjust_pos(0, 2)).pack(side="left", padx=1)
        tk.Button(adj_row, text="◄ Esq", font=("Segoe UI", 7), fg="#cbd5e1", bg="#1e293b", bd=0, padx=4, command=lambda: self.adjust_pos(-2, 0)).pack(side="left", padx=1)
        tk.Button(adj_row, text="► Dir", font=("Segoe UI", 7), fg="#cbd5e1", bg="#1e293b", bd=0, padx=4, command=lambda: self.adjust_pos(2, 0)).pack(side="left", padx=1)

        # Status Banner
        self.status_lbl = tk.Label(
            self, text="Aguardando (coloque a seta no Slot 1 e aperte F8)...",
            font=("Segoe UI", 8), fg="#38bdf8", bg="#161922", padx=10, pady=6
        )
        self.status_lbl.pack(fill="x", padx=12, pady=(0, 6))

        # Bottom Bar
        bottom = tk.Frame(self, bg="#0f1117")
        bottom.pack(fill="x", padx=12, pady=(0, 10))

        save_btn = tk.Button(
            bottom, text="💾 Salvar e Fechar", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#059669",
            activebackground="#047857", activeforeground="#ffffff", bd=0, padx=16, pady=4, cursor="hand2", command=self.on_close
        )
        save_btn.pack(side="right")

    def open_print_calib(self):
        debug_log("open_print_calib: liberando grab modal e abrindo ajustar/testar")
        try:
            self.grab_release()
        except Exception:
            pass
        def done():
            try:
                self.grab_set(); self.lift(); self.test_detection()
            except Exception:
                pass
        OverlayCalibrationDialog(self.parent, done)

    def poll_f8(self):
        if not self.f8_active:
            return

        if is_key_down(VK_F8):
            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            self.lock_and_calibrate(pt.x, pt.y)
            time.sleep(0.4)

        self.after(50, self.poll_f8)

    def lock_and_calibrate(self, cx, cy):
        """Usa Auto-Lock ao redor do clique para encontrar exatamente a linha e início da barra de vida."""
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1)

        # Região de captura ao redor do cursor (+-50px X, -35/+45px Y)
        x_min = max(0, cx - 50)
        y_min = max(0, cy - 35)
        x_max = min(sw, cx + 50)
        y_max = min(sh, cy + 45)

        try:
            shot = ImageGrab.grab(bbox=(x_min, y_min, x_max, y_max))
            arr = np.array(shot)

            r = arr[:, :, 0]
            g = arr[:, :, 1]
            b = arr[:, :, 2]
            is_colored = ((g > 85) & (b < 75)) | ((r > 110) & (b < 75))

            best_run = 0
            best_start = -1
            best_rel_y = -1

            # Varre de baixo para cima (a barra de durabilidade fica na parte inferior do slot)
            for rel_y in reversed(range(arr.shape[0])):
                row = is_colored[rel_y]
                cur = 0
                start = -1
                for rel_x in range(arr.shape[1]):
                    if row[rel_x]:
                        if cur == 0:
                            start = rel_x
                        cur += 1
                    else:
                        if cur > best_run:
                            best_run = cur
                            best_start = start
                            best_rel_y = rel_y
                        cur = 0
                if cur > best_run:
                    best_run = cur
                    best_start = start
                    best_rel_y = rel_y
                if best_run >= 18:
                    break

            if best_run >= 8:
                locked_x = x_min + best_start
                locked_y = y_min + best_rel_y
                self.apply_calibration(locked_x, locked_y)
                self.status_lbl.config(text=f"🎯 Auto-Lock travou na barra de vida! (X: {locked_x}, Y: {locked_y} | Linha: {best_run}px)", fg="#10b981")
            else:
                # Se não achou na busca, usa o ponto do cursor
                self.apply_calibration(cx - 20, cy)
                self.status_lbl.config(text=f"📍 Posição aproximada no cursor: (X: {cx - 20}, Y: {cy})", fg="#f59e0b")
        except Exception:
            self.apply_calibration(cx - 20, cy)

        self.test_detection()

    def run_auto_scan(self):
        ax, ay = auto_detect_slots_on_screen()
        if ax is not None and ay is not None:
            self.apply_calibration(ax, ay)
            self.status_lbl.config(text=f"✅ Auto-Detecção encontrou os slots em (X: {ax}, Y: {ay})!", fg="#10b981")
            self.test_detection()
        else:
            self.status_lbl.config(text="⚠️ Auto-detecção não achou os 3 slots. Use o método F8!", fg="#f59e0b")

    def adjust_pos(self, dx, dy):
        miner_cfg = config.get("miner", {})
        cx = miner_cfg.get("slot1_x")
        cy = miner_cfg.get("slot1_y")
        if cx is not None and cy is not None:
            self.apply_calibration(cx + dx, cy + dy)
            self.test_detection()

    def apply_calibration(self, x, y):
        if "miner" not in config:
            config["miner"] = {}
        config["miner"]["slot1_x"] = int(x)
        config["miner"]["slot1_y"] = int(y)
        save_config(config)

        self.coord_lbl.config(text=f"X: {int(x)} | Y: {int(y)}", fg="#10b981")
        ui_queue.put(("LOG", "CALIBRAÇÃO", f"Slots salvos no config.json: Slot 1 em ({int(x)}, {int(y)})", "green"))
        self.on_save()

    def test_detection(self):
        res_texts = []
        for s in [1, 2, 3]:
            has_tool, bar_cnt = check_slot_durability(s)
            if bar_cnt == -1:
                status_txt = "NÃO CALIBRADO"
            elif has_tool:
                status_txt = f"VIDA OK ({bar_cnt}px)"
            else:
                status_txt = f"VAZIO/ZERADO ({bar_cnt}px)"
            res_texts.append(f"Slot {s}: {status_txt}")

        full_res = " | ".join(res_texts)
        self.status_lbl.config(text=full_res, fg="#38bdf8")
        ui_queue.put(("LOG", "TESTE_SLOTS", full_res, "cyan"))

    def on_close(self):
        self.f8_active = False
        self.grab_release()
        self.destroy()

# -------------------------------------------------------------
# Janela Modal de Configuração de Teclas & Mouse (Keybinds)
# -------------------------------------------------------------
class KeyConfigDialog(tk.Toplevel):
    def __init__(self, parent, overlay, on_save_callback):
        super().__init__(parent)
        self.parent = parent
        self.overlay = overlay
        self.on_save = on_save_callback
        self.title("⚙️ Configurações Gerais (HUD Overlay, Telas & Atalhos)")
        self.geometry("580x690")
        self.minsize(560, 640)
        self.configure(bg="#0f1117")
        self.transient(parent)
        self.grab_set()

        self.capturing_action = None
        self.poll_active = False
        self.key_labels = {}
        self.action_btns = {}

        self.build_ui()
        self.bind("<KeyPress>", self.on_key_press)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.center_window()

        if self.overlay:
            self.overlay.on_position_changed = self.on_overlay_pos_updated

    def center_window(self):
        self.update_idletasks()
        try:
            px = self.parent.winfo_x()
            py = self.parent.winfo_y()
            pw = self.parent.winfo_width()
            ph = self.parent.winfo_height()
            w = 580
            h = 690
            x = px + max(0, (pw - w) // 2)
            y = py + max(0, (ph - h) // 2)
            self.geometry(f"{w}x{h}+{x}+{y}")
        except Exception:
            pass

    def build_ui(self):
        # 1. Header
        header = tk.Frame(self, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        header.pack(fill="x", padx=12, pady=(8, 4))

        h_inner = tk.Frame(header, bg="#161922")
        h_inner.pack(fill="x", padx=12, pady=6)

        t_lbl = tk.Label(h_inner, text="⚙️ CONFIGURAÇÕES GERAIS (HUD, TELAS & ATALHOS)", font=("Segoe UI", 11, "bold"), fg="#ffffff", bg="#161922")
        t_lbl.pack(anchor="w")

        s_lbl = tk.Label(h_inner, text="Configure a exibição e telas do HUD Overlay (com arrasto livre) e seus atalhos de teclado e mouse.", font=("Segoe UI", 8), fg="#9ca3af", bg="#161922")
        s_lbl.pack(anchor="w", pady=(2, 0))

        # 2. Card de Configurações do HUD Overlay
        ov_card = tk.Frame(self, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        ov_card.pack(fill="x", padx=12, pady=(0, 4))

        ov_inner = tk.Frame(ov_card, bg="#161922")
        ov_inner.pack(fill="x", padx=10, pady=6)

        ov_line1 = tk.Frame(ov_inner, bg="#161922")
        ov_line1.pack(fill="x")

        tk.Label(ov_line1, text="🖥️ Overlay HUD In-Game", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#161922").pack(side="left")

        self.dlg_ov_enabled_var = tk.BooleanVar(value=state["overlay_enabled"])
        ov_chk = tk.Checkbutton(
            ov_line1, text="Exibir HUD no Jogo", variable=self.dlg_ov_enabled_var, command=self.on_dlg_toggle_overlay,
            font=("Segoe UI", 8, "bold"), fg="#10b981", selectcolor="#161922", activebackground="#161922",
            activeforeground="#ffffff", bg="#161922", bd=0
        )
        ov_chk.pack(side="right")

        self.dlg_btn_drag = tk.Button(
            ov_line1, text="✥ Arrastar HUD", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#0284c7",
            activebackground="#0369a1", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2", command=self.on_dlg_toggle_drag
        )
        self.dlg_btn_drag.pack(side="right", padx=(0, 8))

        dlg_btn_reset = tk.Button(
            ov_line1, text="🔄 Redefinir", font=("Segoe UI", 7), fg="#cbd5e1", bg="#1e293b",
            activebackground="#334155", activeforeground="#ffffff", bd=0, padx=6, pady=2, cursor="hand2", command=self.on_dlg_reset_hud
        )
        dlg_btn_reset.pack(side="right", padx=(0, 6))

        # Linha 2 do HUD: Monitor, Posição e Opacidade
        ov_line2 = tk.Frame(ov_inner, bg="#13161e", bd=0, highlightthickness=1, highlightbackground="#1f2330")
        ov_line2.pack(fill="x", pady=(5, 0))

        tk.Label(ov_line2, text="Tela/Monitor:", font=("Segoe UI", 8), fg="#9ca3af", bg="#13161e").pack(side="left", padx=(6, 2), pady=3)
        mon_choices = get_monitor_choices()
        cur_mon = match_monitor_choice(state["overlay_monitor"], mon_choices)
        self.dlg_mon_var = tk.StringVar(value=cur_mon)
        self.dlg_mon_cb = ttk.Combobox(ov_line2, textvariable=self.dlg_mon_var, values=mon_choices, state="readonly", width=18, font=("Segoe UI", 8))
        self.dlg_mon_cb.pack(side="left", padx=2, pady=3)
        self.dlg_mon_cb.bind("<<ComboboxSelected>>", self.on_dlg_mon_change)

        tk.Label(ov_line2, text="Posição:", font=("Segoe UI", 8), fg="#9ca3af", bg="#13161e").pack(side="left", padx=(8, 2), pady=3)
        pos_values = ["Superior Esquerdo", "Superior Direito", "Inferior Esquerdo", "Inferior Direito", "Personalizado (Arrastado)"]
        cur_pos = state.get("overlay_position", "Superior Esquerdo")
        if state.get("overlay_custom_x") is not None:
            cur_pos = "Personalizado (Arrastado)"
        self.dlg_pos_var = tk.StringVar(value=cur_pos)
        self.dlg_pos_cb = ttk.Combobox(ov_line2, textvariable=self.dlg_pos_var, values=pos_values, state="readonly", width=16, font=("Segoe UI", 8))
        self.dlg_pos_cb.pack(side="left", padx=2, pady=3)
        self.dlg_pos_cb.bind("<<ComboboxSelected>>", self.on_dlg_pos_change)

        tk.Label(ov_line2, text="Opacidade:", font=("Segoe UI", 8), fg="#9ca3af", bg="#13161e").pack(side="left", padx=(8, 2), pady=3)
        self.dlg_alpha_scale = tk.Scale(
            ov_line2, from_=50, to=95, orient="horizontal", showvalue=0, command=self.on_dlg_alpha_change,
            bg="#13161e", fg="#38bdf8", troughcolor="#1f2330", highlightthickness=0, bd=0, length=55, sliderrelief="flat", activebackground="#0284c7"
        )
        self.dlg_alpha_scale.set(int(state["overlay_alpha"] * 100))
        self.dlg_alpha_scale.pack(side="left", padx=(2, 6), pady=3)


        # Card de Atualizações Automáticas
        upd_card = tk.Frame(self, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        upd_card.pack(fill="x", padx=12, pady=(0, 4))
        upd_inner = tk.Frame(upd_card, bg="#161922")
        upd_inner.pack(fill="x", padx=10, pady=6)
        tk.Label(upd_inner, text=f"🔄 Atualizações Automáticas (versão atual v{APP_VERSION})", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#161922").pack(side="left")
        self.dlg_auto_update_var = tk.BooleanVar(value=config.get("updates", {}).get("auto_check", True))
        tk.Checkbutton(upd_inner, text="Verificar ao abrir", variable=self.dlg_auto_update_var, command=self.on_dlg_toggle_auto_update,
            font=("Segoe UI", 8, "bold"), fg="#10b981", selectcolor="#161922", activebackground="#161922",
            activeforeground="#ffffff", bg="#161922", bd=0).pack(side="right")
        tk.Button(upd_inner, text="Verificar agora", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#2563eb",
            activebackground="#1d4ed8", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2",
            command=self.on_dlg_check_update_now).pack(side="right", padx=(0, 8))

        # 3. Barra de Atalhos Rápidos de Mouse
        mouse_box = tk.Frame(self, bg="#13161e", bd=0, highlightthickness=1, highlightbackground="#1f2330")
        mouse_box.pack(fill="x", padx=12, pady=(0, 4))

        m_inner = tk.Frame(mouse_box, bg="#13161e")
        m_inner.pack(fill="x", padx=8, pady=3)

        mb_lbl = tk.Label(m_inner, text="🖱️ Botões Rápidos:", font=("Segoe UI", 8, "bold"), fg="#38bdf8", bg="#13161e")
        mb_lbl.pack(side="left", padx=(0, 4))

        btn_m4 = tk.Button(m_inner, text="Mouse 4 (Lateral 1)", font=("Segoe UI", 7, "bold"), fg="#ffffff", bg="#1e293b",
                           activebackground="#0284c7", activeforeground="#ffffff", bd=0, padx=6, pady=2, cursor="hand2",
                           command=lambda: self.assign_mouse_preset(0x05, "Mouse 4 (Lateral 1)"))
        btn_m4.pack(side="left", padx=2)

        btn_m5 = tk.Button(m_inner, text="Mouse 5 (Lateral 2)", font=("Segoe UI", 7, "bold"), fg="#ffffff", bg="#1e293b",
                           activebackground="#0284c7", activeforeground="#ffffff", bd=0, padx=6, pady=2, cursor="hand2",
                           command=lambda: self.assign_mouse_preset(0x06, "Mouse 5 (Lateral 2)"))
        btn_m5.pack(side="left", padx=2)

        btn_mmb = tk.Button(m_inner, text="Scroll (Meio)", font=("Segoe UI", 7, "bold"), fg="#ffffff", bg="#1e293b",
                            activebackground="#0284c7", activeforeground="#ffffff", bd=0, padx=6, pady=2, cursor="hand2",
                            command=lambda: self.assign_mouse_preset(0x04, "Botão do Meio (MMB)"))
        btn_mmb.pack(side="left", padx=2)

        btn_rmb = tk.Button(m_inner, text="Botão Direito", font=("Segoe UI", 7, "bold"), fg="#ffffff", bg="#1e293b",
                            activebackground="#0284c7", activeforeground="#ffffff", bd=0, padx=6, pady=2, cursor="hand2",
                            command=lambda: self.assign_mouse_preset(0x02, "Botão Direito (RMB)"))
        btn_rmb.pack(side="left", padx=2)

        # Status Banner
        self.status_frame = tk.Frame(self, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        self.status_frame.pack(fill="x", padx=12, pady=(0, 4))

        self.status_lbl = tk.Label(
            self.status_frame, text="💡 Dica: O Botão Esquerdo do Mouse é bloqueado por segurança para evitar acidentes.",
            font=("Segoe UI", 8), fg="#38bdf8", bg="#161922", padx=10, pady=3
        )
        self.status_lbl.pack(anchor="w")

        # Container de Linhas de Ações
        items_frame = tk.Frame(self, bg="#0f1117")
        items_frame.pack(fill="both", expand=True, padx=12, pady=0)

        actions_info = [
            ("walk", "🚶 Caminhada Automática", "Segura 'W' para caminhar continuamente"),
            ("sprint", "🏃 Corrida Contínua", "Segura 'Shift' sem soltar enquanto anda"),
            ("miner", "⛏️ Auto-Minerador", "Batidas automáticas de ferramenta em ritmo humano"),
            ("fishing", "🎣 Pesca (1-Toque / Auto)", "Fisga e relança a vara automaticamente"),
            ("stop_all", "⛔ PARAR TUDO (Kill-Switch)", "Interrompe todas as ações e solta todas as teclas"),
            ("brightness", "🌙 Visão Noturna", "Alterna a visão noturna / padrão (tecla configurável)"),
        ]

        for action_key, title, desc in actions_info:
            row_card = tk.Frame(items_frame, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
            row_card.pack(fill="x", pady=2)

            inner = tk.Frame(row_card, bg="#161922")
            inner.pack(fill="x", padx=10, pady=4)

            left = tk.Frame(inner, bg="#161922")
            left.pack(side="left", fill="x", expand=True)

            t_row = tk.Label(left, text=title, font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#161922")
            t_row.pack(anchor="w")

            d_row = tk.Label(left, text=desc, font=("Segoe UI", 7), fg="#9ca3af", bg="#161922")
            d_row.pack(anchor="w")

            right = tk.Frame(inner, bg="#161922")
            right.pack(side="right")

            cur_name = config["hotkeys"].get(action_key, {}).get("name", "---")
            is_stop = (action_key == "stop_all")
            badge_fg = "#fca5a5" if is_stop else "#38bdf8"
            badge_bg = "#450a0a" if is_stop else "#1e293b"

            k_lbl = tk.Label(right, text=cur_name, font=("Segoe UI", 8, "bold"), fg=badge_fg, bg=badge_bg, padx=8, pady=2, width=18)
            k_lbl.pack(side="left", padx=6)
            self.key_labels[action_key] = k_lbl

            btn = tk.Button(
                right, text="Alterar", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#2563eb",
                activebackground="#1d4ed8", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2",
                command=lambda a=action_key: self.start_capture(a)
            )
            btn.pack(side="left")
            self.action_btns[action_key] = btn

        # Bottom Bar
        bottom = tk.Frame(self, bg="#0f1117")
        bottom.pack(fill="x", padx=12, pady=(6, 8))

        restore_btn = tk.Button(
            bottom, text="🔄 Restaurar Padrões", font=("Segoe UI", 8), fg="#cbd5e1", bg="#202534",
            activebackground="#2a3044", activeforeground="#ffffff", bd=0, padx=10, pady=4, cursor="hand2", command=self.restore_defaults
        )
        restore_btn.pack(side="left")

        close_btn = tk.Button(
            bottom, text="Salvar e Fechar", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#059669",
            activebackground="#047857", activeforeground="#ffffff", bd=0, padx=14, pady=4, cursor="hand2", command=self.on_close
        )
        close_btn.pack(side="right")


    def on_dlg_toggle_auto_update(self):
        config.setdefault("updates", {})["auto_check"] = self.dlg_auto_update_var.get()
        save_config(config)
        self.status_lbl.config(text="🔄 Verificação automática de atualização " + ("ATIVADA." if self.dlg_auto_update_var.get() else "DESATIVADA."), fg="#10b981")

    def on_dlg_check_update_now(self):
        self.status_lbl.config(text="🔄 Verificando atualização no GitHub...", fg="#38bdf8")
        def worker():
            result = check_for_update()
            def done():
                if not result:
                    self.status_lbl.config(text=f"✅ Você já está na versão mais recente (v{APP_VERSION}).", fg="#10b981")
                    return
                version, url = result
                if messagebox.askyesno("Atualização disponível", f"Nova versão v{version} disponível (atual v{APP_VERSION}).\n\nBaixar e atualizar agora? O Helper vai reiniciar.", parent=self):
                    ok, msg = download_and_apply_update(url)
                    messagebox.showinfo("Atualização", msg, parent=self)
                    if ok:
                        self.parent.destroy()
                        sys.exit(0)
            self.after(0, done)
        threading.Thread(target=worker, daemon=True).start()

    def on_dlg_toggle_overlay(self):
        state["overlay_enabled"] = self.dlg_ov_enabled_var.get()
        if "overlay" not in config:
            config["overlay"] = {}
        config["overlay"]["enabled"] = state["overlay_enabled"]
        save_config(config)
        if self.overlay:
            self.overlay.reposition(force=True)
        self.on_save()

    def on_dlg_toggle_drag(self):
        if not self.overlay:
            return
        if not self.overlay.is_dragging:
            try:
                self.grab_release()
            except Exception:
                pass
            self.overlay.toggle_drag_mode(True)
            self.dlg_btn_drag.config(text="🔒 Travar HUD", bg="#d97706")
            self.status_lbl.config(
                text="✥ MODO ARRASTAR: Clique no HUD sobre a tela e arraste para onde quiser. Clique em 'Travar' para fixar.",
                fg="#facc15"
            )
        else:
            self.overlay.toggle_drag_mode(False)
            self.dlg_btn_drag.config(text="✥ Arrastar HUD", bg="#0284c7")
            try:
                self.grab_set()
            except Exception:
                pass
            self.on_overlay_pos_updated()

    def on_dlg_reset_hud(self):
        if self.overlay:
            self.overlay.reset_to_default()
        self.dlg_pos_var.set("Superior Esquerdo")
        self.dlg_mon_var.set(get_monitor_choices()[0])
        self.dlg_btn_drag.config(text="✥ Arrastar HUD", bg="#0284c7")
        try:
            self.grab_set()
        except Exception:
            pass
        self.on_save()

    def on_dlg_mon_change(self, event=None):
        chosen = self.dlg_mon_var.get()
        state["overlay_monitor"] = chosen
        if "overlay" not in config:
            config["overlay"] = {}
        config["overlay"]["monitor"] = chosen
        config["overlay"]["custom_x"] = None
        config["overlay"]["custom_y"] = None
        state["overlay_custom_x"] = None
        state["overlay_custom_y"] = None
        if self.overlay:
            self.overlay.custom_x = None
            self.overlay.custom_y = None
            self.overlay.reposition(force=True)
        save_config(config)
        self.dlg_pos_var.set(state.get("overlay_position", "Superior Esquerdo"))
        self.on_save()

    def on_dlg_pos_change(self, event=None):
        chosen = self.dlg_pos_var.get()
        if chosen != "Personalizado (Arrastado)":
            state["overlay_position"] = chosen
            if "overlay" not in config:
                config["overlay"] = {}
            config["overlay"]["position"] = chosen
            config["overlay"]["custom_x"] = None
            config["overlay"]["custom_y"] = None
            state["overlay_custom_x"] = None
            state["overlay_custom_y"] = None
            if self.overlay:
                self.overlay.custom_x = None
                self.overlay.custom_y = None
                self.overlay.reposition(force=True)
            save_config(config)
            self.on_save()

    def on_dlg_alpha_change(self, val):
        alpha_f = int(val) / 100.0
        state["overlay_alpha"] = alpha_f
        if "overlay" not in config:
            config["overlay"] = {}
        config["overlay"]["alpha"] = alpha_f
        save_config(config)
        if self.overlay and self.overlay.win:
            self.overlay.win.attributes("-alpha", alpha_f)
        self.on_save()

    def on_overlay_pos_updated(self):
        pos_str = state.get("overlay_position", "Personalizado (Arrastado)")
        if state.get("overlay_custom_x") is not None:
            pos_str = "Personalizado (Arrastado)"
        self.dlg_pos_var.set(pos_str)
        if self.overlay and not self.overlay.is_dragging:
            self.dlg_btn_drag.config(text="✥ Arrastar HUD", bg="#0284c7")
            try:
                self.grab_set()
            except Exception:
                pass
        self.on_save()

    def assign_mouse_preset(self, vk, name):
        target = self.capturing_action if self.capturing_action else "stop_all"
        self.capturing_action = target
        self.apply_hotkey(vk, name)

    def start_capture(self, action_key):
        if self.capturing_action and self.capturing_action in self.action_btns:
            self.action_btns[self.capturing_action].config(text="Alterar", bg="#2563eb")

        self.capturing_action = action_key
        btn = self.action_btns[action_key]
        btn.config(text="👉 Pressione...", bg="#d97706")
        self.status_lbl.config(
            text=f"⚠️ Pressione uma TECLA ou CLIQUE COM O MOUSE (Mouse 4, 5, Meio, Direito) para '{action_key}'... (ESC p/ cancelar)",
            fg="#f59e0b"
        )
        self.focus_force()

        if not self.poll_active:
            self.poll_active = True
            self.after(30, self.poll_mouse_capture)

    def poll_mouse_capture(self):
        if not self.capturing_action:
            self.poll_active = False
            return

        if is_key_down(VK_XBUTTON1):
            self.apply_hotkey(VK_XBUTTON1, "Mouse 4 (Lateral 1)")
            self.poll_active = False
            return
        elif is_key_down(VK_XBUTTON2):
            self.apply_hotkey(VK_XBUTTON2, "Mouse 5 (Lateral 2)")
            self.poll_active = False
            return
        elif is_key_down(VK_MBUTTON):
            self.apply_hotkey(VK_MBUTTON, "Botão do Meio (MMB)")
            self.poll_active = False
            return
        elif is_key_down(VK_RBUTTON):
            self.apply_hotkey(VK_RBUTTON, "Botão Direito (RMB)")
            self.poll_active = False
            return

        self.after(30, self.poll_mouse_capture)

    def on_key_press(self, event):
        if not self.capturing_action:
            if event.keysym == "Escape":
                self.on_close()
            return

        if event.keysym == "Escape":
            btn = self.action_btns[self.capturing_action]
            btn.config(text="Alterar", bg="#2563eb")
            self.status_lbl.config(text="Alteração cancelada.", fg="#9ca3af")
            self.capturing_action = None
            return

        vk = event.keycode
        friendly_name = vk_to_friendly(vk)
        self.apply_hotkey(vk, friendly_name)

    def apply_hotkey(self, vk, friendly_name):
        action = self.capturing_action
        if not action:
            return

        if vk == VK_LBUTTON or vk == 1:
            self.status_lbl.config(
                text="⛔ Bloqueado: O Botão Esquerdo (LMB) não pode ser usado como atalho por segurança contra acidentes!",
                fg="#ef4444"
            )
            return

        t0 = time.time()
        while is_key_down(vk) and (time.time() - t0 < 0.6):
            time.sleep(0.01)

        config["hotkeys"][action] = {
            "vk": vk,
            "vk_alt": None,
            "name": friendly_name
        }
        save_config(config)

        if action in self.key_labels:
            self.key_labels[action].config(text=friendly_name)
        if action in self.action_btns:
            self.action_btns[action].config(text="Alterar", bg="#2563eb")

        self.status_lbl.config(
            text=f"✅ Atalho de '{action}' definido para [{friendly_name}] com sucesso!",
            fg="#10b981"
        )

        ui_queue.put(("LOG", "CONFIG", f"Atalho '{action}' alterado para [{friendly_name}]", "green"))
        self.capturing_action = None
        self.on_save()

    def restore_defaults(self):
        config["hotkeys"] = copy.deepcopy(DEFAULT_CONFIG["hotkeys"])
        save_config(config)
        for act, lbl in self.key_labels.items():
            lbl.config(text=config["hotkeys"][act]["name"])
        self.status_lbl.config(text="✅ Todos os atalhos foram restaurados para o padrão de fábrica!", fg="#10b981")
        ui_queue.put(("LOG", "CONFIG", "Atalhos restaurados para o padrão de fábrica.", "cyan"))
        self.on_save()

    def on_close(self):
        if self.overlay and self.overlay.is_dragging:
            self.overlay.toggle_drag_mode(False)
        if self.overlay:
            self.overlay.on_position_changed = None
        if self.capturing_action and self.capturing_action in self.action_btns:
            self.action_btns[self.capturing_action].config(text="Alterar", bg="#2563eb")
            self.capturing_action = None
        self.poll_active = False
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()
        self.on_save()

# -------------------------------------------------------------
# Interface Gráfica Principal (Dashboard de Controle)
# -------------------------------------------------------------
class ModernGUI:
    def __init__(self, root):
        self.root = root
        self.root.title(f"DayZ & Deadside Multi-Tool v{APP_VERSION}")
        self.root.geometry("840x920")
        self.root.minsize(800, 840)
        self.root.configure(bg="#0f1117")

        self.setup_styles()
        self.build_ui()

        # Inicializa o Overlay In-Game
        self.overlay = GameOverlay(self.root)
        self.overlay.on_position_changed = self.refresh_overlay_ui_controls

        # Inicia threads de suporte
        self.miner_t = threading.Thread(target=miner_worker, daemon=True)
        self.miner_t.start()

        self.fishing_t = threading.Thread(target=visual_fishing_worker, daemon=True)
        self.fishing_t.start()

        self.listener_t = threading.Thread(target=input_listener_worker, daemon=True)
        self.listener_t.start()

        self.root.after(30, self.process_queue)
        self.root.after(1000, self.monitor_tracker_loop)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        if config.get("updates", {}).get("auto_check", True):
            threading.Thread(target=self._auto_update_check, daemon=True).start()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure(".", background="#0f1117", foreground="#e5e7eb")

    def build_ui(self):
        # 1. HEADER
        header_frame = tk.Frame(self.root, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        header_frame.pack(fill="x", padx=14, pady=(10, 4))

        header_content = tk.Frame(header_frame, bg="#161922")
        header_content.pack(fill="x", padx=14, pady=8)

        title_box = tk.Frame(header_content, bg="#161922")
        title_box.pack(side="left")

        title_lbl = tk.Label(title_box, text="DAYZ & DEADSIDE HELPER", font=("Segoe UI", 12, "bold"), fg="#ffffff", bg="#161922")
        title_lbl.pack(anchor="w")

        subtitle_lbl = tk.Label(title_box, text=f"v{APP_VERSION}  ·  Walk · Sprint · Miner · Pesca · HUD · Visão Noturna", font=("Segoe UI", 8), fg="#9ca3af", bg="#161922")
        subtitle_lbl.pack(anchor="w")

        right_box = tk.Frame(header_content, bg="#161922")
        right_box.pack(side="right")

        top_btns = tk.Frame(right_box, bg="#161922")
        top_btns.pack(side="top", anchor="e")

        self.status_pill = tk.Label(top_btns, text="● ONLINE", font=("Segoe UI", 8, "bold"), fg="#10b981", bg="#064e3b", padx=8, pady=2)
        self.status_pill.pack(side="left", padx=(0, 4))

        # Botão dedicado de Salvar Configurações
        self.btn_save_config = tk.Button(
            top_btns, text="💾 Salvar Config", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#059669",
            activebackground="#047857", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2", command=self.manual_save_config
        )
        self.btn_save_config.pack(side="left", padx=(0, 4))
        tk.Button(top_btns, text="🐙 GitHub", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#24292f",
                  activebackground="#32383f", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2",
                  command=lambda: webbrowser.open("https://github.com/Glaycon/DayZ-Deadside-Helper")).pack(side="left")

        self.btn_config_header = tk.Button(
            right_box, text="⚙️ Configurações Gerais", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#2563eb",
            activebackground="#1d4ed8", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2", command=self.open_key_config_dialog
        )
        self.btn_config_header.pack(side="bottom", anchor="e", pady=(4, 0))

        self.pin_var = tk.BooleanVar(value=False)
        self.pin_chk = tk.Checkbutton(
            right_box, text="Fixar no Topo", variable=self.pin_var, command=self.toggle_topmost,
            font=("Segoe UI", 7), fg="#9ca3af", selectcolor="#161922", activebackground="#161922", activeforeground="#ffffff", bg="#161922", bd=0
        )
        self.pin_chk.pack(side="bottom", anchor="e", pady=(0, 0))

        # 2. CARDS CONTAINER
        cards_container = tk.Frame(self.root, bg="#0f1117")
        cards_container.pack(fill="x", padx=14, pady=2)

        # CARD 1: Caminhada
        self.card_walk, self.badge_walk, self.btn_walk, self.hotkey_badge_walk = self.create_feature_card(
            cards_container, icon="🚶", title="Caminhada Automática", hotkey=config["hotkeys"]["walk"]["name"],
            desc="Segura 'W' para caminhar continuamente.", toggle_command=self.toggle_walk
        )

        # CARD 2: Corrida (Shift)
        self.card_sprint, self.badge_sprint, self.btn_sprint, self.hotkey_badge_sprint = self.create_feature_card(
            cards_container, icon="🏃", title="Corrida Contínua", hotkey=config["hotkeys"]["sprint"]["name"],
            desc="Segura 'Shift' continuamente sem soltar.", toggle_command=self.toggle_sprint
        )

        # CARD 3: Auto-Minerador com Troca Automática de Slots (1 ➔ 2 ➔ 3)
        self.card_miner, self.badge_miner, self.btn_miner, self.hotkey_badge_miner = self.create_miner_card(cards_container)

        # CARD 4: Pesca Deadside
        self.card_fish, self.badge_fish, self.btn_fish, self.hotkey_badge_fish = self.create_fishing_card(cards_container)

        # CARD 5: Visao Noturna
        self.card_brilho, self.badge_brilho, self.btn_brilho, self.hotkey_badge_brilho = self.create_feature_card(
            cards_container, icon="🌙", title="Visão Noturna", hotkey=config["hotkeys"].get("brightness", {}).get("name", "9 Numpad"),
            desc="Alterna entre o brilho mínimo e o máximo que você regular abaixo.", toggle_command=self.toggle_brilho
        )
        self.create_brightness_sliders(cards_container)

        # 3. OVERLAY SETTINGS CARD (HUD SOBRE O JOGO)
        self.create_overlay_settings_card(cards_container)

        # 4. LOGS CONSOLE SECTION
        logs_frame = tk.Frame(self.root, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        logs_frame.pack(fill="both", expand=True, padx=14, pady=(4, 6))

        logs_header = tk.Frame(logs_frame, bg="#161922")
        logs_header.pack(fill="x", padx=10, pady=(4, 2))

        logs_title = tk.Label(logs_header, text="📋 Histórico de Ações em Tempo Real", font=("Segoe UI", 8, "bold"), fg="#d1d5db", bg="#161922")
        logs_title.pack(side="left")

        clear_btn = tk.Button(
            logs_header, text="Limpar", font=("Segoe UI", 7), fg="#9ca3af", bg="#202534", activebackground="#2a3044",
            activeforeground="#ffffff", bd=0, padx=6, pady=1, cursor="hand2", command=self.clear_logs
        )
        clear_btn.pack(side="right")

        self.log_text = tk.Text(
            logs_frame, bg="#0a0c10", fg="#e5e7eb", font=("Consolas", 8),
            bd=0, highlightthickness=0, padx=6, pady=4, wrap="word"
        )
        self.log_text.pack(fill="both", expand=True, padx=6, pady=(0, 4))

        self.log_text.tag_config("gray", foreground="#6b7280")
        self.log_text.tag_config("white", foreground="#ffffff")
        self.log_text.tag_config("green", foreground="#10b981", font=("Consolas", 8, "bold"))
        self.log_text.tag_config("yellow", foreground="#f59e0b", font=("Consolas", 8, "bold"))
        self.log_text.tag_config("purple", foreground="#a855f7", font=("Consolas", 8, "bold"))
        self.log_text.tag_config("cyan", foreground="#06b6d4", font=("Consolas", 8, "bold"))
        self.log_text.tag_config("red", foreground="#ef4444", font=("Consolas", 8, "bold"))

        # 5. FOOTER BAR
        footer = tk.Frame(self.root, bg="#0f1117")
        footer.pack(fill="x", padx=14, pady=(0, 8))

        admin_txt = "🛡️ Privilégios: Administrador (OK)" if is_admin() else "⚠️ Modo Normal"
        admin_color = "#10b981" if is_admin() else "#f59e0b"
        self.admin_lbl = tk.Label(footer, text=admin_txt, font=("Segoe UI", 8), fg=admin_color, bg="#0f1117")
        self.admin_lbl.pack(side="left")

        footer_right = tk.Frame(footer, bg="#0f1117")
        footer_right.pack(side="right")

        self.btn_config_footer = tk.Button(
            footer_right, text="⚙️ Atalhos", font=("Segoe UI", 8), fg="#94a3b8", bg="#1e2330",
            activebackground="#2d3748", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2", command=self.open_key_config_dialog
        )
        self.btn_config_footer.pack(side="left", padx=(0, 6))
        gh_lbl = tk.Label(footer_right, text="github.com/Glaycon/DayZ-Deadside-Helper", font=("Segoe UI", 8, "underline"),
                          fg="#38bdf8", bg="#0f1117", cursor="hand2")
        gh_lbl.pack(side="left", padx=(0, 10))
        gh_lbl.bind("<Button-1>", lambda e: webbrowser.open("https://github.com/Glaycon/DayZ-Deadside-Helper"))

        stop_name = config["hotkeys"]["stop_all"]["name"]
        self.reset_btn = tk.Button(
            footer_right, text=f"⛔ Parar Tudo [{stop_name}]", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#dc2626",
            activebackground="#b91c1c", activeforeground="#ffffff", bd=0, padx=10, pady=2, cursor="hand2", command=self.reset_all
        )
        self.reset_btn.pack(side="left")

        self.add_log("CONFIG", "Configurações carregadas com sucesso de config.json.", "green")


    def _auto_update_check(self):
        result = check_for_update()
        if not result:
            return
        version, url = result
        def prompt():
            self.add_log("UPDATE", f"🔄 Nova versão v{version} disponível (atual v{APP_VERSION}).", "cyan")
            if messagebox.askyesno("Atualização disponível", f"Nova versão v{version} disponível (atual v{APP_VERSION}).\n\nBaixar e atualizar agora? O Helper vai reiniciar.", parent=self.root):
                self.add_log("UPDATE", "⬇️ Baixando atualização...", "cyan")
                def dl():
                    ok, msg = download_and_apply_update(url)
                    def done():
                        self.add_log("UPDATE", msg, "green" if ok else "red")
                        if ok:
                            self.root.destroy()
                            sys.exit(0)
                    self.root.after(0, done)
                threading.Thread(target=dl, daemon=True).start()
        self.root.after(0, prompt)

    def manual_save_config(self):
        save_config(config)
        self.btn_save_config.config(text="✅ Salvo!", bg="#10b981")
        self.add_log("CONFIG", "💾 Configurações salvas com sucesso em config.json!", "green")
        self.root.after(1800, lambda: self.btn_save_config.config(text="💾 Salvar Config", bg="#059669"))

    def open_key_config_dialog(self):
        KeyConfigDialog(self.root, self.overlay, self.refresh_all_configs)

    def refresh_all_configs(self):
        self.refresh_hotkey_displays()
        self.refresh_overlay_ui_controls()

    def open_slot_calib_dialog(self):
        SlotCalibrationDialog(self.root, self.refresh_slot_display)

    def refresh_hotkey_displays(self):
        self.hotkey_badge_walk.config(text=config["hotkeys"]["walk"]["name"])
        self.hotkey_badge_sprint.config(text=config["hotkeys"]["sprint"]["name"])
        self.hotkey_badge_miner.config(text=config["hotkeys"]["miner"]["name"])
        self.hotkey_badge_fish.config(text=config["hotkeys"]["fishing"]["name"])
        self.hotkey_badge_brilho.config(text=config["hotkeys"].get("brightness", {}).get("name", "9 Numpad"))

        stop_name = config["hotkeys"]["stop_all"]["name"]
        self.reset_btn.config(text=f"⛔ Parar Tudo [{stop_name}]")

        self.overlay.update_hotkey_labels()
        self.overlay.update_status()

    def refresh_slot_display(self):
        miner_cfg = config.get("miner", {})
        x = miner_cfg.get("slot1_x", "Auto")
        y = miner_cfg.get("slot1_y", "Auto")
        self.calib_info_lbl.config(text=f"Slot 1: ({x}, {y})")

    def create_feature_card(self, parent, icon, title, hotkey, desc, toggle_command):
        card = tk.Frame(parent, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        card.pack(fill="x", pady=2)

        inner = tk.Frame(card, bg="#161922")
        inner.pack(fill="x", padx=10, pady=5)

        left = tk.Frame(inner, bg="#161922")
        left.pack(side="left", fill="x", expand=True)

        top_row = tk.Frame(left, bg="#161922")
        top_row.pack(anchor="w")

        icon_lbl = tk.Label(top_row, text=icon, font=("Segoe UI Emoji", 10), bg="#161922")
        icon_lbl.pack(side="left", padx=(0, 4))

        title_lbl = tk.Label(top_row, text=title, font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#161922")
        title_lbl.pack(side="left")

        hotkey_badge = tk.Label(top_row, text=hotkey, font=("Segoe UI", 8, "bold"), fg="#93c5fd", bg="#1e293b", padx=5, pady=0, cursor="hand2")
        hotkey_badge.pack(side="left", padx=5)
        hotkey_badge.bind("<Button-1>", lambda e: self.open_key_config_dialog())

        desc_lbl = tk.Label(left, text=desc, font=("Segoe UI", 8), fg="#9ca3af", bg="#161922")
        desc_lbl.pack(anchor="w", pady=(1, 0))

        right = tk.Frame(inner, bg="#161922")
        right.pack(side="right")

        badge = tk.Label(right, text="DESATIVADO", font=("Segoe UI", 8, "bold"), fg="#9ca3af", bg="#202534", padx=6, pady=2, width=13)
        badge.pack(side="left", padx=4)

        btn = tk.Button(
            right, text="Ligar", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#2563eb",
            activebackground="#1d4ed8", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2", command=toggle_command
        )
        btn.pack(side="left")

        return card, badge, btn, hotkey_badge

    def create_miner_card(self, parent):
        card = tk.Frame(parent, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        card.pack(fill="x", pady=2)

        inner = tk.Frame(card, bg="#161922")
        inner.pack(fill="x", padx=10, pady=5)

        # 1. Linha Superior (Título, Atalho, Badge, Botão)
        top_bar = tk.Frame(inner, bg="#161922")
        top_bar.pack(fill="x")

        left = tk.Frame(top_bar, bg="#161922")
        left.pack(side="left", fill="x", expand=True)

        top_row = tk.Frame(left, bg="#161922")
        top_row.pack(anchor="w")

        icon_lbl = tk.Label(top_row, text="⛏️", font=("Segoe UI Emoji", 10), bg="#161922")
        icon_lbl.pack(side="left", padx=(0, 4))

        title_lbl = tk.Label(top_row, text="Auto-Minerador", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#161922")
        title_lbl.pack(side="left")

        hotkey_badge = tk.Label(top_row, text=config["hotkeys"]["miner"]["name"], font=("Segoe UI", 8, "bold"), fg="#93c5fd", bg="#1e293b", padx=5, pady=0, cursor="hand2")
        hotkey_badge.pack(side="left", padx=5)
        hotkey_badge.bind("<Button-1>", lambda e: self.open_key_config_dialog())

        desc_lbl = tk.Label(left, text="Mineração automática com troca inteligente de machados/facas.", font=("Segoe UI", 8), fg="#9ca3af", bg="#161922")
        desc_lbl.pack(anchor="w", pady=(1, 0))

        right = tk.Frame(top_bar, bg="#161922")
        right.pack(side="right")

        badge = tk.Label(right, text="DESATIVADO", font=("Segoe UI", 8, "bold"), fg="#9ca3af", bg="#202534", padx=6, pady=2, width=13)
        badge.pack(side="left", padx=4)

        btn = tk.Button(
            right, text="Ligar", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#2563eb",
            activebackground="#1d4ed8", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2", command=self.toggle_miner
        )
        btn.pack(side="left")

        # 2. Barra de Velocidade e Alerta
        speed_bar = tk.Frame(inner, bg="#13161e", bd=0, highlightthickness=1, highlightbackground="#1f2330")
        speed_bar.pack(fill="x", pady=(4, 0), padx=2)

        s_line1 = tk.Frame(speed_bar, bg="#13161e")
        s_line1.pack(fill="x", padx=6, pady=(3, 1))

        s_lbl = tk.Label(s_line1, text="⚡ Velocidade:", font=("Segoe UI", 8, "bold"), fg="#cbd5e1", bg="#13161e")
        s_lbl.pack(side="left", padx=(0, 4))

        cur_cps = float(config.get("miner", {}).get("cps", 2.2))
        self.miner_speed_scale = tk.Scale(
            s_line1, from_=1.0, to=12.0, resolution=0.2, orient="horizontal", showvalue=0,
            command=self.on_miner_speed_change, bg="#13161e", fg="#38bdf8", troughcolor="#1f2330", highlightthickness=0,
            bd=0, length=320, sliderrelief="flat", activebackground="#0284c7"
        )
        self.miner_speed_scale.set(cur_cps)
        self.miner_speed_scale.pack(side="left", padx=(2, 6))

        ms_init = int(1000.0 / cur_cps)
        self.miner_speed_val_lbl = tk.Label(s_line1, text=f"{cur_cps:.1f} CPS (~{ms_init}ms)", font=("Segoe UI", 8, "bold"), fg="#38bdf8", bg="#13161e")
        self.miner_speed_val_lbl.pack(side="left", padx=(0, 6))

        self.miner_alert_lbl = tk.Label(speed_bar, text="", font=("Segoe UI", 7, "bold"), padx=6, pady=1, wraplength=740, justify="left", anchor="w")
        self.miner_alert_lbl.pack(fill="x", padx=6, pady=(1, 2))
        self.update_miner_warning(cur_cps)

        # Modo de mineração (v1.4.0): clicando ou pressionado
        mode_row = tk.Frame(speed_bar, bg="#13161e")
        mode_row.pack(fill="x", padx=6, pady=(1, 3))
        tk.Label(mode_row, text="🖱️ Modo:", font=("Segoe UI", 8, "bold"), fg="#cbd5e1", bg="#13161e").pack(side="left", padx=(0, 4))
        self.miner_mode_var = tk.StringVar(value=config.get("miner", {}).get("mode", "click"))
        for val, txt in (("click", "Clicando"), ("hold", "Pressionado")):
            tk.Radiobutton(mode_row, text=txt, value=val, variable=self.miner_mode_var, command=self.on_miner_mode_change,
                           font=("Segoe UI", 8), fg="#38bdf8", selectcolor="#13161e", activebackground="#13161e",
                           activeforeground="#ffffff", bg="#13161e", bd=0).pack(side="left", padx=2)

        # 3. Barra de Troca Automática de Slots (1 ➔ 2 ➔ 3)
        swap_bar = tk.Frame(inner, bg="#11141c", bd=0, highlightthickness=1, highlightbackground="#1f2330")
        swap_bar.pack(fill="x", pady=(3, 0), padx=2)

        sw_line1 = tk.Frame(swap_bar, bg="#11141c")
        sw_line1.pack(fill="x", padx=6, pady=(3, 2))

        self.auto_swap_var = tk.BooleanVar(value=config.get("miner", {}).get("auto_swap", True))
        sw_chk = tk.Checkbutton(
            sw_line1, text="Troca Automática de Slots:", variable=self.auto_swap_var, command=self.on_toggle_auto_swap,
            font=("Segoe UI", 8, "bold"), fg="#38bdf8", selectcolor="#11141c", activebackground="#11141c",
            activeforeground="#ffffff", bg="#11141c", bd=0
        )
        sw_chk.pack(side="left")

        # Pills dos 3 Slots
        self.slot_pill_1 = tk.Label(sw_line1, text="1: ATIVO", font=("Segoe UI", 7, "bold"), fg="#ffffff", bg="#059669", padx=5, pady=1)
        self.slot_pill_1.pack(side="left", padx=(4, 2))

        self.slot_pill_2 = tk.Label(sw_line1, text="2: ESPERA", font=("Segoe UI", 7, "bold"), fg="#94a3b8", bg="#1e293b", padx=5, pady=1)
        self.slot_pill_2.pack(side="left", padx=2)

        self.slot_pill_3 = tk.Label(sw_line1, text="3: ESPERA", font=("Segoe UI", 7, "bold"), fg="#94a3b8", bg="#1e293b", padx=5, pady=1)
        self.slot_pill_3.pack(side="left", padx=2)

        # Botões de Calibração e Teste
        calib_btn = tk.Button(
            sw_line1, text="🎯 Calibrar", font=("Segoe UI", 7, "bold"), fg="#ffffff", bg="#3b82f6",
            activebackground="#2563eb", activeforeground="#ffffff", bd=0, padx=6, pady=1, cursor="hand2", command=self.open_slot_calib_dialog
        )
        calib_btn.pack(side="right", padx=2)

        test_slots_btn = tk.Button(
            sw_line1, text="🔍 Testar", font=("Segoe UI", 7), fg="#cbd5e1", bg="#202534",
            activebackground="#2a3044", activeforeground="#ffffff", bd=0, padx=5, pady=1, cursor="hand2", command=self.test_slots_now
        )
        test_slots_btn.pack(side="right", padx=2)

        # Info de Posição
        x_init = config.get("miner", {}).get("slot1_x", "Auto")
        y_init = config.get("miner", {}).get("slot1_y", "Auto")
        self.calib_info_lbl = tk.Label(sw_line1, text=f"Slot 1: ({x_init}, {y_init})", font=("Segoe UI", 7), fg="#64748b", bg="#11141c")
        self.calib_info_lbl.pack(side="right", padx=(0, 6))

        return card, badge, btn, hotkey_badge

    def on_miner_mode_change(self):
        config.setdefault("miner", {})["mode"] = self.miner_mode_var.get()
        save_config(config)
        self.add_log("MINERADOR", f"Modo de mineração: {'pressionado' if self.miner_mode_var.get()=='hold' else 'clicando'}", "cyan")

    def on_toggle_auto_swap(self):
        if "miner" not in config:
            config["miner"] = {}
        config["miner"]["auto_swap"] = self.auto_swap_var.get()
        save_config(config)

    def test_slots_now(self):
        res = []
        for s in [1, 2, 3]:
            has_tool, cnt = check_slot_durability(s)
            if cnt == -1:
                st = "NÃO CALIBRADO"
            else:
                st = f"VIDA OK ({cnt}px)" if has_tool else f"VAZIO ({cnt}px)"
            res.append(f"Slot {s}: {st}")
        msg = " | ".join(res)
        self.add_log("TESTE_SLOTS", msg, "cyan")

    def on_miner_speed_change(self, val):
        cps = float(val)
        if "miner" not in config:
            config["miner"] = {}
        config["miner"]["cps"] = cps
        save_config(config)

        ms = int(1000.0 / cps) if cps > 0 else 450
        self.miner_speed_val_lbl.config(text=f"{cps:.1f} CPS (~{ms}ms)")
        self.update_miner_warning(cps)

    def update_miner_warning(self, cps):
        if cps <= 3.0:
            self.miner_alert_lbl.config(
                text="🟢 Ritmo Humano Seguro: Ideal para picareta/machado no Deadside & DayZ (respeita tempo da animação).",
                fg="#34d399", bg="#064e3b"
            )
        elif cps <= 6.0:
            self.miner_alert_lbl.config(
                text="🟡 Moderado: Rápido. Ferramentas pesadas podem ignorar golpes extras durante a animação.",
                fg="#fbbf24", bg="#451a03"
            )
        else:
            self.miner_alert_lbl.config(
                text="🔴 ALERTA: Velocidade muito alta! Risco de Anti-Cheat e jogos como DayZ/Deadside não golpeiam mais rápido que a animação.",
                fg="#fca5a5", bg="#450a0a"
            )

    def update_miner_slot_display(self, slot_num):
        is_active = state["autoclicking"]
        pills = [self.slot_pill_1, self.slot_pill_2, self.slot_pill_3]

        for i, pill in enumerate(pills, start=1):
            if not is_active:
                pill.config(text=f"{i}: ESPERA", fg="#94a3b8", bg="#1e293b")
            elif i == slot_num:
                pill.config(text=f"{i}: ATIVO", fg="#ffffff", bg="#059669")
            elif i < slot_num:
                pill.config(text=f"{i}: GASTO", fg="#fca5a5", bg="#450a0a")
            else:
                pill.config(text=f"{i}: ESPERA", fg="#94a3b8", bg="#1e293b")

        self.overlay.update_status()

    def create_fishing_card(self, parent):
        card = tk.Frame(parent, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        card.pack(fill="x", pady=2)

        inner = tk.Frame(card, bg="#161922")
        inner.pack(fill="x", padx=10, pady=5)

        top_bar = tk.Frame(inner, bg="#161922")
        top_bar.pack(fill="x")

        left = tk.Frame(top_bar, bg="#161922")
        left.pack(side="left", fill="x", expand=True)

        top_row = tk.Frame(left, bg="#161922")
        top_row.pack(anchor="w")

        icon_lbl = tk.Label(top_row, text="🎣", font=("Segoe UI Emoji", 10), bg="#161922")
        icon_lbl.pack(side="left", padx=(0, 4))

        title_lbl = tk.Label(top_row, text="Pesca Inteligente (Deadside)", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#161922")
        title_lbl.pack(side="left")

        hotkey_badge = tk.Label(top_row, text=config["hotkeys"]["fishing"]["name"], font=("Segoe UI", 8, "bold"), fg="#93c5fd", bg="#1e293b", padx=5, pady=0, cursor="hand2")
        hotkey_badge.pack(side="left", padx=5)
        hotkey_badge.bind("<Button-1>", lambda e: self.open_key_config_dialog())

        desc_lbl = tk.Label(left, text="Aperte 1 vez quando a boia afundar: ele puxa, espera e relança sozinho!", font=("Segoe UI", 8), fg="#9ca3af", bg="#161922")
        desc_lbl.pack(anchor="w", pady=(1, 0))

        right = tk.Frame(top_bar, bg="#161922")
        right.pack(side="right")

        badge = tk.Label(right, text="1-TOQUE PRONTO", font=("Segoe UI", 8, "bold"), fg="#38bdf8", bg="#0c4a6e", padx=6, pady=2, width=15)
        badge.pack(side="left", padx=4)

        btn = tk.Button(
            right, text="Fisgar Agora", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#0284c7",
            activebackground="#0369a1", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2", command=trigger_semi_auto_fishing
        )
        btn.pack(side="left")

        bottom_bar = tk.Frame(inner, bg="#13161e", bd=0, highlightthickness=1, highlightbackground="#1f2330")
        bottom_bar.pack(fill="x", pady=(4, 0), padx=2)

        self.mode_var = tk.StringVar(value=state["fishing_mode"])

        m1 = tk.Radiobutton(
            bottom_bar, text="Modo 1-Toque (Zero Iscas Perdidas / 100% Seguro)", variable=self.mode_var, value="semi",
            font=("Segoe UI", 8, "bold"), fg="#38bdf8", selectcolor="#13161e", activebackground="#13161e",
            activeforeground="#ffffff", bg="#13161e", command=self.on_mode_change
        )
        m1.pack(side="left", padx=6, pady=2)

        m2 = tk.Radiobutton(
            bottom_bar, text="Modo Visual Auto", variable=self.mode_var, value="visual",
            font=("Segoe UI", 8), fg="#9ca3af", selectcolor="#13161e", activebackground="#13161e",
            activeforeground="#ffffff", bg="#13161e", command=self.on_mode_change
        )
        m2.pack(side="left", padx=6, pady=2)

        return card, badge, btn, hotkey_badge

    def create_overlay_settings_card(self, parent):
        card = tk.Frame(parent, bg="#161922", bd=0, highlightthickness=1, highlightbackground="#252a3a")
        card.pack(fill="x", pady=2)

        inner = tk.Frame(card, bg="#161922")
        inner.pack(fill="x", padx=10, pady=5)

        line1 = tk.Frame(inner, bg="#161922")
        line1.pack(fill="x")

        icon_lbl = tk.Label(line1, text="🖥️", font=("Segoe UI Emoji", 10), bg="#161922")
        icon_lbl.pack(side="left", padx=(0, 4))

        title_lbl = tk.Label(line1, text="Overlay HUD no Jogo (Tela Transparente)", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#161922")
        title_lbl.pack(side="left")

        self.overlay_on_var = tk.BooleanVar(value=state["overlay_enabled"])
        ov_chk = tk.Checkbutton(
            line1, text="Exibir HUD", variable=self.overlay_on_var, command=self.on_toggle_overlay,
            font=("Segoe UI", 8, "bold"), fg="#10b981", selectcolor="#161922", activebackground="#161922",
            activeforeground="#ffffff", bg="#161922", bd=0
        )
        ov_chk.pack(side="right")

        self.btn_main_drag_hud = tk.Button(
            line1, text="✥ Mover HUD", font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#0284c7",
            activebackground="#0369a1", activeforeground="#ffffff", bd=0, padx=8, pady=2, cursor="hand2", command=self.toggle_main_drag_hud
        )
        self.btn_main_drag_hud.pack(side="right", padx=(0, 6))

        btn_main_reset = tk.Button(
            line1, text="🔄 Redefinir", font=("Segoe UI", 7), fg="#cbd5e1", bg="#1e293b",
            activebackground="#334155", activeforeground="#ffffff", bd=0, padx=6, pady=2, cursor="hand2", command=self.reset_main_overlay
        )
        btn_main_reset.pack(side="right", padx=(0, 6))

        line2 = tk.Frame(inner, bg="#13161e", bd=0, highlightthickness=1, highlightbackground="#1f2330")
        line2.pack(fill="x", pady=(4, 0), padx=2)

        pos_lbl = tk.Label(line2, text="Posição:", font=("Segoe UI", 8), fg="#9ca3af", bg="#13161e")
        pos_lbl.pack(side="left", padx=(6, 2), pady=3)

        pos_values = ["Superior Esquerdo", "Superior Direito", "Inferior Esquerdo", "Inferior Direito", "Personalizado (Arrastado)"]
        cur_pos = state.get("overlay_position", "Superior Esquerdo")
        if state.get("overlay_custom_x") is not None:
            cur_pos = "Personalizado (Arrastado)"
        self.pos_var = tk.StringVar(value=cur_pos)
        self.pos_cb = ttk.Combobox(line2, textvariable=self.pos_var, values=pos_values, state="readonly", width=16, font=("Segoe UI", 8))
        self.pos_cb.pack(side="left", padx=2, pady=3)
        self.pos_cb.bind("<<ComboboxSelected>>", self.on_overlay_pos_change)

        mon_lbl = tk.Label(line2, text="Tela/Monitor:", font=("Segoe UI", 8), fg="#9ca3af", bg="#13161e")
        mon_lbl.pack(side="left", padx=(8, 2), pady=3)

        mon_choices = get_monitor_choices()
        cur_mon = match_monitor_choice(state["overlay_monitor"], mon_choices)
        self.mon_var = tk.StringVar(value=cur_mon)
        self.mon_cb = ttk.Combobox(line2, textvariable=self.mon_var, values=mon_choices, state="readonly", width=18, font=("Segoe UI", 8))
        self.mon_cb.pack(side="left", padx=2, pady=3)
        self.mon_cb.bind("<<ComboboxSelected>>", self.on_overlay_mon_change)

        alpha_lbl = tk.Label(line2, text="Opacidade:", font=("Segoe UI", 8), fg="#9ca3af", bg="#13161e")
        alpha_lbl.pack(side="left", padx=(8, 2), pady=3)

        self.alpha_scale = tk.Scale(
            line2, from_=50, to=95, orient="horizontal", showvalue=0, command=self.on_alpha_change,
            bg="#13161e", fg="#38bdf8", troughcolor="#1f2330", highlightthickness=0, bd=0, length=55, sliderrelief="flat", activebackground="#0284c7"
        )
        self.alpha_scale.set(int(state["overlay_alpha"] * 100))
        self.alpha_scale.pack(side="left", padx=(2, 6), pady=3)

    def toggle_main_drag_hud(self):
        self.overlay.toggle_drag_mode()
        if self.overlay.is_dragging:
            self.btn_main_drag_hud.config(text="🔒 Travar HUD", bg="#d97706")
            self.add_log("HUD", "🔓 Modo Arrastar: clique no HUD e mova para qualquer tela.", "yellow")
        else:
            self.btn_main_drag_hud.config(text="✥ Mover HUD", bg="#0284c7")
            self.refresh_overlay_ui_controls()

    def reset_main_overlay(self):
        self.overlay.reset_to_default()
        self.refresh_overlay_ui_controls()
        self.add_log("HUD", "Posição do HUD redefinida para Superior Esquerdo.", "cyan")

    def refresh_overlay_ui_controls(self):
        pos_str = state.get("overlay_position", "Superior Esquerdo")
        if state.get("overlay_custom_x") is not None:
            pos_str = "Personalizado (Arrastado)"
        self.pos_var.set(pos_str)
        mon_choices = get_monitor_choices()
        self.mon_var.set(match_monitor_choice(state["overlay_monitor"], mon_choices))
        self.overlay_on_var.set(state["overlay_enabled"])
        if hasattr(self, "btn_main_drag_hud"):
            if self.overlay.is_dragging:
                self.btn_main_drag_hud.config(text="🔒 Travar HUD", bg="#d97706")
            else:
                self.btn_main_drag_hud.config(text="✥ Mover HUD", bg="#0284c7")

    def on_toggle_overlay(self):
        state["overlay_enabled"] = self.overlay_on_var.get()
        if "overlay" not in config:
            config["overlay"] = {}
        config["overlay"]["enabled"] = state["overlay_enabled"]
        save_config(config)
        self.overlay.reposition(force=True)

    def on_overlay_pos_change(self, event=None):
        chosen = self.pos_var.get()
        if chosen != "Personalizado (Arrastado)":
            state["overlay_position"] = chosen
            if "overlay" not in config:
                config["overlay"] = {}
            config["overlay"]["position"] = chosen
            config["overlay"]["custom_x"] = None
            config["overlay"]["custom_y"] = None
            state["overlay_custom_x"] = None
            state["overlay_custom_y"] = None
            self.overlay.custom_x = None
            self.overlay.custom_y = None
            save_config(config)
            self.overlay.reposition(force=True)

    def on_overlay_mon_change(self, event=None):
        chosen = self.mon_var.get()
        state["overlay_monitor"] = chosen
        if "overlay" not in config:
            config["overlay"] = {}
        config["overlay"]["monitor"] = chosen
        config["overlay"]["custom_x"] = None
        config["overlay"]["custom_y"] = None
        state["overlay_custom_x"] = None
        state["overlay_custom_y"] = None
        self.overlay.custom_x = None
        self.overlay.custom_y = None
        save_config(config)
        self.overlay.reposition(force=True)
        self.pos_var.set(state.get("overlay_position", "Superior Esquerdo"))

    def on_alpha_change(self, val):
        alpha_f = int(val) / 100.0
        state["overlay_alpha"] = alpha_f
        if "overlay" not in config:
            config["overlay"] = {}
        config["overlay"]["alpha"] = alpha_f
        save_config(config)
        self.overlay.win.attributes("-alpha", alpha_f)

    def on_mode_change(self):
        state["fishing_mode"] = self.mode_var.get()
        config["fishing_mode"] = state["fishing_mode"]
        save_config(config)
        fish_key_name = config["hotkeys"]["fishing"]["name"]

        if state["fishing_mode"] == "semi":
            state["fishing_auto"] = False
            self.badge_fish.config(text="1-TOQUE PRONTO", fg="#38bdf8", bg="#0c4a6e")
            self.btn_fish.config(text="Fisgar Agora", bg="#0284c7")
            self.add_log("MODO_PESCA", f"Modo 1-Toque selecionado: ao ver a boia afundar, aperte [{fish_key_name}]!", "cyan")
        else:
            self.badge_fish.config(text="VISUAL OFF", fg="#9ca3af", bg="#202534")
            self.btn_fish.config(text="Iniciar Auto", bg="#2563eb")
            self.add_log("MODO_PESCA", "Modo Visual selecionado: o bot vigia a boia e puxa ao afundar.", "yellow")
        self.overlay.update_status()

    def toggle_topmost(self):
        self.root.attributes("-topmost", self.pin_var.get())

    def create_brightness_sliders(self, parent):
        bar = tk.Frame(parent, bg="#13161e", bd=0, highlightthickness=1, highlightbackground="#1f2330")
        bar.pack(fill="x", pady=(0, 4), padx=2)
        bcfg = config.get("brightness", {})
        self.brilho_min_var = tk.IntVar(value=int(bcfg.get("min_pct", 0)))
        self.brilho_max_var = tk.IntVar(value=int(bcfg.get("max_pct", 100)))
        for label, var, key in (("🌙 Mínimo:", self.brilho_min_var, "min_pct"), ("☀️ Máximo:", self.brilho_max_var, "max_pct")):
            row = tk.Frame(bar, bg="#13161e"); row.pack(fill="x", padx=6, pady=1)
            tk.Label(row, text=label, font=("Segoe UI", 8, "bold"), fg="#cbd5e1", bg="#13161e", width=10, anchor="w").pack(side="left")
            val_lbl = tk.Label(row, text=f"{var.get()}%", font=("Segoe UI", 8, "bold"), fg="#facc15", bg="#13161e", width=5)
            val_lbl.pack(side="right")
            tk.Scale(row, from_=0, to=100, resolution=5, orient="horizontal", showvalue=0, variable=var,
                     command=lambda v, k=key, l=val_lbl: self.on_brilho_pct_change(k, v, l),
                     bg="#13161e", fg="#facc15", troughcolor="#1f2330", highlightthickness=0, bd=0, sliderrelief="flat",
                     activebackground="#a16207").pack(side="left", fill="x", expand=True, padx=4)

    def on_brilho_pct_change(self, key, val, lbl):
        pct = int(float(val))
        config.setdefault("brightness", {})[key] = pct
        save_config(config)
        lbl.config(text=f"{pct}%")
        _aplicar_brilho(globals().get("_brilho_ativo", False))

    def toggle_brilho(self):
        alternar_brilho()
        self.update_badges()

    def toggle_walk(self):
        state["walking"] = not state["walking"]
        if state["walking"]:
            state["sprinting"] = False
            press_w()
            self.add_log("ANDANDO", "Caminhada ATIVADA via Botão -> Segurando 'W'", "green")
        else:
            state["sprinting"] = False
            release_shift()
            release_w()
            self.add_log("PARADO", "Caminhada DESATIVADA via Botão -> W solto", "red")
        self.update_badges()

    def toggle_sprint(self):
        if not state["walking"]:
            self.add_log("AVISO", "Ative a Caminhada primeiro para usar a Corrida!", "yellow")
            return
        state["sprinting"] = not state["sprinting"]
        if state["sprinting"]:
            press_shift()
            self.add_log("CORRENDO", "Corrida ATIVADA via Botão -> Segurando Shift", "yellow")
        else:
            release_shift()
            self.add_log("ANDANDO", "Corrida DESATIVADA via Botão -> Shift solto", "cyan")
        self.update_badges()

    def toggle_miner(self):
        state["autoclicking"] = not state["autoclicking"]
        if state["autoclicking"]:
            state["fishing_auto"] = False
            cur_cps = config.get("miner", {}).get("cps", 2.2)
            self.add_log("MINERANDO", f"Auto-Minerador ATIVADO via Botão ({cur_cps:.1f} CPS)", "purple")
        else:
            mouse_up()
            self.add_log("MINERAÇÃO OFF", "Auto-Minerador DESATIVADO via Botão", "gray")
        self.update_badges()

    def reset_all(self):
        had_active = state["walking"] or state["sprinting"] or state["autoclicking"] or state["fishing_auto"]
        emergency_cleanup()
        if had_active:
            self.add_log("PARAR TUDO", "⛔ PARAR TUDO ACIONADO via Botão! Todas as ações paradas e teclas soltas.", "red")
        else:
            self.add_log("PARAR TUDO", "⛔ PARAR TUDO (Reset) executado.", "yellow")
        self.update_badges()

    def update_badges(self):
        # 1. Caminhada
        if state["walking"]:
            self.badge_walk.config(text="● ANDANDO", fg="#10b981", bg="#064e3b")
            self.btn_walk.config(text="Desligar", bg="#ef4444", activebackground="#dc2626")
            self.card_walk.config(highlightbackground="#10b981")
        else:
            self.badge_walk.config(text="DESATIVADO", fg="#9ca3af", bg="#202534")
            self.btn_walk.config(text="Ligar", bg="#2563eb", activebackground="#1d4ed8")
            self.card_walk.config(highlightbackground="#252a3a")

        # 2. Corrida
        if state["sprinting"]:
            self.badge_sprint.config(text="● CORRENDO", fg="#f59e0b", bg="#451a03")
            self.btn_sprint.config(text="Desligar", bg="#ef4444", activebackground="#dc2626")
            self.card_sprint.config(highlightbackground="#f59e0b")
        else:
            self.badge_sprint.config(text="DESATIVADO", fg="#9ca3af", bg="#202534")
            self.btn_sprint.config(text="Ligar", bg="#2563eb", activebackground="#1d4ed8")
            self.card_sprint.config(highlightbackground="#252a3a")

        # 3. Minerador
        if state["autoclicking"]:
            self.badge_miner.config(text="● MINERANDO", fg="#c084fc", bg="#3b0764")
            self.btn_miner.config(text="Desligar", bg="#ef4444", activebackground="#dc2626")
            self.card_miner.config(highlightbackground="#a855f7")
        else:
            self.badge_miner.config(text="DESATIVADO", fg="#9ca3af", bg="#202534")
            self.btn_miner.config(text="Ligar", bg="#2563eb", activebackground="#1d4ed8")
            self.card_miner.config(highlightbackground="#252a3a")

        # 4. Pesca
        if state["fishing_mode"] == "visual":
            if state["fishing_auto"]:
                self.badge_fish.config(text="● VIGIANDO BOIA", fg="#38bdf8", bg="#0c4a6e")
                self.btn_fish.config(text="Desligar", bg="#ef4444", activebackground="#dc2626")
                self.card_fish.config(highlightbackground="#0284c7")
            else:
                self.badge_fish.config(text="VISUAL OFF", fg="#9ca3af", bg="#202534")
                self.btn_fish.config(text="Iniciar Auto", bg="#2563eb", activebackground="#1d4ed8")
                self.card_fish.config(highlightbackground="#252a3a")
        else:
            self.badge_fish.config(text="1-TOQUE PRONTO", fg="#38bdf8", bg="#0c4a6e")
            self.btn_fish.config(text="Fisgar Agora", bg="#0284c7")
            self.card_fish.config(highlightbackground="#252a3a")

        # 5. Brilho
        if globals().get("_brilho_ativo", False):
            self.badge_brilho.config(text="● ON", fg="#111827", bg="#facc15")
            self.btn_brilho.config(text="Desligar", bg="#ef4444", activebackground="#dc2626")
            self.card_brilho.config(highlightbackground="#facc15")
        else:
            self.badge_brilho.config(text="DESATIVADO", fg="#9ca3af", bg="#202534")
            self.btn_brilho.config(text="Ligar", bg="#2563eb", activebackground="#1d4ed8")
            self.card_brilho.config(highlightbackground="#252a3a")

        # Atualiza simultaneamente o HUD Overlay
        self.overlay.update_status()

    def add_log(self, tag, message, color_tag="white"):
        hora = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{hora}] ", "gray")
        self.log_text.insert("end", f"[{tag}] ", color_tag)
        self.log_text.insert("end", f"{message}\n", "white")
        self.log_text.see("end")

    def clear_logs(self):
        self.log_text.delete("1.0", "end")

    def monitor_tracker_loop(self):
        if (state["overlay_enabled"] and
            not self.overlay.is_dragging and
            (self.overlay.custom_x is None or self.overlay.custom_y is None) and
            state.get("overlay_monitor", "").startswith("Auto")):
            self.overlay.reposition()
        self.root.after(2000, self.monitor_tracker_loop)

    def process_queue(self):
        try:
            while True:
                item = ui_queue.get_nowait()
                msg_type = item[0]
                if msg_type == "LOG":
                    _, tag, message, color_tag = item
                    self.add_log(tag, message, color_tag)
                elif msg_type == "UPDATE_STATE":
                    self.update_badges()
                elif msg_type == "SHOW_SQUARES":
                    ov = SquaresOverlay(self.root)
                    ov.show_squares(item[1], item[2], 18)
                    self.root.after(6000, ov.destroy)
                elif msg_type == "HUD_MSG":
                    self.overlay.show_message(item[1], item[2] if len(item) > 2 else "#10b981")
                elif msg_type == "UPDATE_SLOT":
                    slot_num = item[1]
                    self.update_miner_slot_display(slot_num)
        except queue.Empty:
            pass
        self.root.after(30, self.process_queue)

    def on_close(self):
        state["running"] = False
        emergency_cleanup()
        try:
            self.overlay.win.destroy()
        except Exception:
            pass
        self.root.destroy()
        sys.exit(0)


# -------------------------------------------------------------
# Brilho maximo (calibracao de cores) - alterna com Numpad 9
# -------------------------------------------------------------
VK_NUMPAD9 = 0x69
_brilho_ativo = False
class _GammaRamp(ctypes.Structure):
    _fields_ = [("Red", ctypes.c_ushort*256), ("Green", ctypes.c_ushort*256), ("Blue", ctypes.c_ushort*256)]
def _aplicar_brilho(ativo, pct=None):
    if pct is None:
        bcfg = config.get("brightness", {})
        pct = bcfg.get("max_pct", 100) if ativo else bcfg.get("min_pct", 0)
    expo = 1.0 - 0.60 * (max(0, min(100, float(pct))) / 100.0)
    ramp = _GammaRamp()
    for i in range(256):
        v = (i/255.0)**expo
        x = min(65535, int(v*65535))
        ramp.Red[i]=x; ramp.Green[i]=x; ramp.Blue[i]=x
    dc = ctypes.windll.user32.GetDC(0)
    ctypes.windll.gdi32.SetDeviceGammaRamp(dc, ctypes.byref(ramp))
    ctypes.windll.user32.ReleaseDC(0, dc)
def alternar_brilho():
    global _brilho_ativo
    _brilho_ativo = not _brilho_ativo
    _aplicar_brilho(_brilho_ativo)
    ui_queue.put(("UPDATE_STATE",))
def _brilho_loop():
    anterior=False
    while True:
        hk = config.get("hotkeys", {}).get("brightness", {})
        vks = [hk.get("vk", VK_NUMPAD9), hk.get("vk_alt")]
        atual = any(vk and bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000) for vk in vks)
        if atual and not anterior:
            alternar_brilho()
        anterior=atual
        time.sleep(0.05)
atexit.register(lambda: _aplicar_brilho(False, 0))

def ajuste_automatico_global():
    """Scroll Lock dentro do jogo: printa, reconhece slots, salva e confirma no HUD."""
    try:
        shot = ImageGrab.grab().convert("L")
        w, h = shot.size; px = shot.load()
        y0, y1 = int(h * 0.90), h - 2
        edge = [0] * w
        for x in range(1, w):
            edge[x] = sum(abs(px[x, y] - px[x - 1, y]) for y in range(y0, y1, 2))
        best = None
        for period in range(max(40, int(w * 0.03)), int(w * 0.06)):
            for phase in range(period):
                score = sum(edge[x] for x in range(phase, w, period) if w * 0.25 < x < w * 0.75)
                if best is None or score > best[0]:
                    best = (score, period, phase)
        score, period, phase = best
        preset = preset_slot_positions(w, h)
        cols = [x for x in range(phase, w, period)]
        first = min(cols, key=lambda x: abs(x - preset[0][0]))
        pos = [[first + i * period, preset[0][1]] for i in range(3)]
        config.setdefault("miner", {})["slot_positions"] = pos
        config["miner"]["slot_box_w"] = max(30, period - 8)
        save_config(config)
        debug_log(f"Ajuste automático (Scroll Lock): pos={pos}")
        ui_queue.put(("HUD_MSG", "✅ AJUSTE AUTOMÁTICO: SUCESSO", "#10b981"))
        ui_queue.put(("SHOW_SQUARES", pos, config["miner"].get("slot_box_w", 64)))
        ui_queue.put(("LOG", "CALIBRAÇÃO", f"✅ Ajuste automático: slots em {pos}", "green"))
    except Exception:
        debug_log("ERRO ajuste automático global:\n" + _tb.format_exc())
        ui_queue.put(("HUD_MSG", "❌ AJUSTE AUTOMÁTICO: FALHOU", "#ef4444"))

def _scroll_lock_loop():
    anterior = False
    while True:
        atual = bool(ctypes.windll.user32.GetAsyncKeyState(0x91) & 0x8000)
        if atual and not anterior:
            threading.Thread(target=ajuste_automatico_global, daemon=True).start()
        anterior = atual
        time.sleep(0.05)

# -------------------------------------------------------------
# Ponto de Entrada
# -------------------------------------------------------------
def main():
    debug_log(f"=== Helper v{APP_VERSION} iniciado ===")
    threading.Thread(target=_brilho_loop, daemon=True).start()
    threading.Thread(target=_scroll_lock_loop, daemon=True).start()
    root = tk.Tk()
    app = ModernGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
