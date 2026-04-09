import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import time
import subprocess
import os
import threading
from collections import deque
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import screen_brightness_control as sbc

try:
    from modules.gesture import (get_gesture as canvas_get_gesture,
                                  finger_tip as canvas_finger_tip,
                                  fingers_up as canvas_fingers_up,
                                  distance as canvas_distance)
    from modules.drawing import draw_stroke, erase_at, clear_canvas
    from modules.shapes import preview as shape_preview, commit as shape_commit
    from ui import UI
    from config import (CANVAS_WIDTH, CANVAS_HEIGHT, CANVAS_BG,
                        PREVIEW_WIDTH, PREVIEW_HEIGHT, PREVIEW_MARGIN,
                        TOOLBAR_W, COLORBAR_H,
                        DRAW_THICKNESS, ERASE_RADIUS, GESTURE_FRAMES,
                        HAND_REFERENCE_CM)
    CANVAS_AVAILABLE = True
except ImportError as e:
    CANVAS_AVAILABLE = False
    CANVAS_WIDTH, CANVAS_HEIGHT = 1280, 720
    CANVAS_BG = (255, 255, 255)

try:
    from ppt_gesture import get_gesture as ppt_get_gesture
    import ppt_controller as pc
    PPT_AVAILABLE = True
except ImportError as e:
    PPT_AVAILABLE = False

DETECTION_CONF = 0.7
TRACKING_CONF = 0.7
DISPLAY_W, DISPLAY_H = CANVAS_WIDTH, CANVAS_HEIGHT
CANVAS_SMOOTH_K = 0.45
ZOOM_MIN_DISTANCE = 80
ZOOM_CHANGE_THRESHOLD = 35
ZOOM_COOLDOWN = 0.25
ZOOM_SMOOTHING = 3
CROSS_HANDS_DISTANCE = 250
PEACE_OPEN_DISTANCE = 70
MODE_HOLD_TIME = 1.0
BOTH_FIST_EXIT_TIME = 1.5
CALC_HOLD_TIME = 2.5
NOTEPAD_HOLD_TIME = 2.5
CHROME_HOLD_TIME = 3.0
POWERPOINT_HOLD_TIME = 3.5
WINDOW_CLOSE_HOLD = 1.2
APP_CLOSE_HOLD = 1.2
APP_LAUNCH_COOLDOWN = 5.0
GESTURE_STABILITY_FRAMES_APP = 15
PPT_HOLD_TIME = 1.0
APP_CLOSE_STABLE_NEED = 8
PPT_CROSS_STABLE_NEED = 3
MOUSE_SMOOTH_FACTOR = 4
MOUSE_BUFFER_SIZE = 5
MOUSE_JITTER = 3
CLICK_DISTANCE = 35
MOUSE_X_MIN = 250
MOUSE_X_MAX = DISPLAY_W - 250   # 1030
MOUSE_Y_MIN = 200
MOUSE_Y_MAX = DISPLAY_H - 200
CLICK_COOLDOWN = 0.4
RIGHT_CLICK_COOLDOWN = 0.8
DOUBLE_CLICK_COOLDOWN = 0.8
PPT_SMOOTH_FACTOR = 4
PPT_BUFFER_SIZE = 5
PPT_JITTER = 3
SCROLL_DEAD_ZONE = 15
SCROLL_SPEED = 3
MODE_NONE = 0
MODE_MOUSE = 1
MODE_MEDIA = 2
MODE_APPS = 3
MODE_CANVAS = 4
MODE_PPT = 5
current_mode = MODE_NONE
mode_locked = False


def open_chrome():
    try:
        paths = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]
        for p in paths:
            if os.path.exists(p):
                subprocess.Popen([p])
                return True
        os.system('start chrome')
        return True
    except:
        return False


def open_powerpoint():
    try:
        paths = [r"C:\Program Files\Microsoft Office\root\Office16\POWERPNT.EXE",
                 r"C:\Program Files (x86)\Microsoft Office\root\Office16\POWERPNT.EXE",
                 r"C:\Program Files\Microsoft Office\Office16\POWERPNT.EXE"]
        for p in paths:
            if os.path.exists(p):
                subprocess.Popen([p])
                return True
        os.system('start POWERPNT')
        return True
    except:
        return False


def open_notepad():
    try:
        subprocess.Popen(['notepad.exe'])
        return True
    except:
        return False


def open_calculator():
    try:
        subprocess.Popen(['calc.exe'])
        return True
    except:
        return False


def kill_process_background(cmds):
    def _run():
        for cmd in cmds:
            try:
                if isinstance(cmd, str):
                    subprocess.run(cmd, shell=True, capture_output=True, timeout=8)
                else:
                    subprocess.run(cmd, capture_output=True, timeout=8)
            except:
                pass
    t = threading.Thread(target=_run, daemon=True)
    t.start()


def close_app(app_name):
    if app_name == 'chrome':
        kill_process_background([
            'taskkill /F /IM chrome.exe /T',
            'timeout /t 1 /nobreak >nul',
            'taskkill /F /IM chrome.exe /T',
            ['powershell', '-Command', 'Stop-Process -Name chrome -Force -ErrorAction SilentlyContinue'],
            ['powershell', '-Command', 'Stop-Process -Name "chrome" -Force -ErrorAction SilentlyContinue'],
            ['powershell', '-Command',
             'Get-Process | Where-Object {$_.ProcessName -match "chrome"} | Stop-Process -Force -ErrorAction SilentlyContinue'],
        ])
        return True
    elif app_name == 'calc':
        kill_process_background([
            'taskkill /F /IM Calculator.exe /T',
            'taskkill /F /IM CalculatorApp.exe /T',
            'taskkill /F /IM calc.exe /T',
            ['powershell', '-Command',
             'Get-Process | Where-Object {$_.ProcessName -match "Calc"} | Stop-Process -Force -ErrorAction SilentlyContinue'],
        ])
        return True
    elif app_name == 'notepad':
        kill_process_background([
            'taskkill /F /IM notepad.exe /T',
            ['powershell', '-Command', 'Stop-Process -Name notepad -Force -ErrorAction SilentlyContinue'],
        ])
        return True
    elif app_name == 'powerpoint':
        kill_process_background([
            'taskkill /F /IM POWERPNT.EXE /T',
            ['powershell', '-Command', 'Stop-Process -Name POWERPNT -Force -ErrorAction SilentlyContinue'],
        ])
        return True
    return False


def close_window():
    try:
        pyautogui.hotkey('alt', 'f4')
        return True
    except:
        return False


try:
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = cast(interface, POINTER(IAudioEndpointVolume))
    vol_range = volume.GetVolumeRange()
    min_volume, max_volume = vol_range[0], vol_range[1]
    VOLUME_AVAILABLE = True
except:
    VOLUME_AVAILABLE = False

try:
    sbc.get_brightness()
    BRIGHTNESS_AVAILABLE = True
except:
    BRIGHTNESS_AVAILABLE = False

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0
screen_w, screen_h = pyautogui.size()
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
hands_detector = mp_hands.Hands(static_image_mode=False, max_num_hands=2,
                                min_detection_confidence=DETECTION_CONF,
                                min_tracking_confidence=TRACKING_CONF)
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_FPS, 30)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)


class SmoothCursor:
    def __init__(self, buf_size):
        self.buffer = deque(maxlen=buf_size)
        self.sx = screen_w // 2
        self.sy = screen_h // 2

    def update(self, rx, ry, sf, jt):
        self.buffer.append((rx, ry))
        ax = sum(x for x, y in self.buffer) / len(self.buffer)
        ay = sum(y for x, y in self.buffer) / len(self.buffer)
        nx = self.sx + (ax - self.sx) / sf
        ny = self.sy + (ay - self.sy) / sf
        if abs(nx - self.sx) < jt:
            nx = self.sx
        if abs(ny - self.sy) < jt:
            ny = self.sy
        self.sx, self.sy = nx, ny
        return int(nx), int(ny)

    def reset(self):
        self.buffer.clear()


class ActionTracker:
    def __init__(self):
        self.start_time = 0

    def check(self, now, hold_time):
        if self.start_time == 0:
            self.start_time = now
        d = now - self.start_time
        if d >= hold_time:
            self.reset()
            return True, 0
        return False, hold_time - d

    def reset(self):
        self.start_time = 0


class PerfectZoomDetector:
    def __init__(self):
        self.distance_buffer = deque(maxlen=ZOOM_SMOOTHING)
        self.baseline_distance = None
        self.last_zoom_time = 0
        self.stable_count = 0

    def detect(self, h1, h2, now):
        cd = dist(h1, h2)
        self.distance_buffer.append(cd)
        sd = sum(self.distance_buffer) / len(self.distance_buffer) if len(self.distance_buffer) >= 2 else cd
        if sd < ZOOM_MIN_DISTANCE:
            self.baseline_distance = None
            self.stable_count = 0
            return None, int(sd)
        if self.baseline_distance is None:
            self.baseline_distance = sd
            self.stable_count = 0
            return None, int(sd)
        if now - self.last_zoom_time < ZOOM_COOLDOWN:
            return None, int(sd)
        delta = sd - self.baseline_distance
        if abs(delta) > ZOOM_CHANGE_THRESHOLD:
            self.stable_count += 1
            if self.stable_count >= 1:
                self.last_zoom_time = now
                self.baseline_distance = sd
                self.stable_count = 0
                return ("in" if delta > 0 else "out"), int(sd)
        else:
            self.stable_count = 0
        return None, int(sd)

    def reset(self):
        self.baseline_distance = None
        self.distance_buffer.clear()
        self.stable_count = 0


class ImprovedAppManager:
    def __init__(self):
        self.trackers = {k: {'start': 0, 'launched': 0,
                             'gesture_buffer': deque(maxlen=GESTURE_STABILITY_FRAMES_APP)}
                         for k in ['chrome', 'calc', 'notepad', 'powerpoint']}

    def check(self, app, match, now, hold):
        self.trackers[app]['gesture_buffer'].append(match)
        buf = self.trackers[app]['gesture_buffer']
        stable = len(buf) >= GESTURE_STABILITY_FRAMES_APP and all(buf)
        if stable:
            if self.trackers[app]['start'] == 0:
                self.trackers[app]['start'] = now
            d = now - self.trackers[app]['start']
            sl = now - self.trackers[app]['launched']
            if d >= hold and sl >= APP_LAUNCH_COOLDOWN:
                self.trackers[app]['launched'] = now
                self.trackers[app]['start'] = 0
                buf.clear()
                return True, 0
            elif d < hold:
                return False, hold - d
            else:
                return False, -1
        else:
            self.trackers[app]['start'] = 0
            return False, hold

    def reset(self, app):
        self.trackers[app]['start'] = 0
        self.trackers[app]['gesture_buffer'].clear()

    def reset_all(self):
        for a in self.trackers:
            self.reset(a)


mouse_cursor = SmoothCursor(MOUSE_BUFFER_SIZE)
ppt_cursor = SmoothCursor(PPT_BUFFER_SIZE)
ppt_display_cursor = SmoothCursor(PPT_BUFFER_SIZE)
zoom_detector = PerfectZoomDetector()
mode_tracker = {'mouse': 0, 'media': 0, 'apps': 0, 'canvas': 0, 'ppt': 0}
both_fist_tracker = ActionTracker()
window_close_tracker = ActionTracker()
app_manager = ImprovedAppManager()
pending_app_close_tracker = ActionTracker()
ppt_window_close_tracker = ActionTracker()
gesture_name = "Ready"
pending_app_close = None
app_close_stable_count = 0
scroll_ref_y = None
scroll_active = False
last_click_time = 0
last_right_click_time = 0
last_double_click_time = 0
click_state = False
ppt_hold_start = None
ppt_current_gesture = None
ppt_cross_stable_count = 0
APP_TOGGLE = {"chrome": "open", "calc": "open", "notepad": "open", "powerpoint": "open"}

if CANVAS_AVAILABLE:
    canvas = np.full((CANVAS_HEIGHT, CANVAS_WIDTH, 3), CANVAS_BG, dtype=np.uint8)
    canvas_ui = UI(CANVAS_WIDTH, CANVAS_HEIGHT)
else:
    canvas = None
    canvas_ui = None

c_prev_pt = None
c_smooth_pt = None
c_shape_pt = None
c_shaping = False
c_last_click = -30
c_frame_no = 0
c_g_buf = "NONE"
c_g_count = 0


def get_lm(lm_list, idx):
    lm = lm_list[idx]
    return int(lm.x * DISPLAY_W), int(lm.y * DISPLAY_H)


def dist(p1, p2):
    return np.hypot(p1[0] - p2[0], p1[1] - p2[1])


def fingers_up(lm_list):
    tips = [4, 8, 12, 16, 20]
    base = [2, 6, 10, 14, 18]
    f = [1 if lm_list[tips[0]].x < lm_list[base[0]].x else 0]
    for i in range(1, 5):
        f.append(1 if lm_list[tips[i]].y < lm_list[base[i]].y else 0)
    return f


def is_open_palm(lm_list):
    f = fingers_up(lm_list)
    if sum(f) < 4:
        return False
    wrist = get_lm(lm_list, 0)
    mid_base = get_lm(lm_list, 9)
    palm_len = dist(wrist, mid_base)
    idx_tip = get_lm(lm_list, 8)
    pinky_tip = get_lm(lm_list, 20)
    spread = dist(idx_tip, pinky_tip)
    return spread >= palm_len * 0.5


def check_two_hand_cross(lm1, lm2):
    f1 = fingers_up(lm1)
    f2 = fingers_up(lm2)
    ok1 = f1[1] == 1 and f1[2] == 1 and f1[3] == 0 and f1[4] == 0
    ok2 = f2[1] == 1 and f2[2] == 1 and f2[3] == 0 and f2[4] == 0
    if not (ok1 and ok2):
        return False
    h1_center_x = (get_lm(lm1, 8)[0] + get_lm(lm1, 12)[0]) // 2
    h1_center_y = (get_lm(lm1, 8)[1] + get_lm(lm1, 12)[1]) // 2
    h2_center_x = (get_lm(lm2, 8)[0] + get_lm(lm2, 12)[0]) // 2
    h2_center_y = (get_lm(lm2, 8)[1] + get_lm(lm2, 12)[1]) // 2
    center_d = dist((h1_center_x, h1_center_y), (h2_center_x, h2_center_y))
    return center_d < CROSS_HANDS_DISTANCE


def check_two_hand_zoom(lm1, lm2):
    f1, f2 = fingers_up(lm1), fingers_up(lm2)
    valid = [[0, 1, 0, 0, 0], [1, 1, 0, 0, 0]]
    if f1 in valid and f2 in valid:
        if get_lm(lm1, 8)[1] < get_lm(lm1, 5)[1] - 20 and get_lm(lm2, 8)[1] < get_lm(lm2, 5)[1] - 20:
            return True
    return False


def check_both_fists(result):
    if result.multi_hand_landmarks and len(result.multi_hand_landmarks) >= 2:
        f1 = fingers_up(result.multi_hand_landmarks[0].landmark)
        f2 = fingers_up(result.multi_hand_landmarks[1].landmark)
        return sum(f1) <= 1 and sum(f2) <= 1
    return False


def detect_app_close_two_hands(lm1, lm2):
    palm1 = is_open_palm(lm1)
    palm2 = is_open_palm(lm2)
    if not palm1 and not palm2:
        return None
    if palm1 and palm2:
        return None
    other_f = fingers_up(lm2) if palm1 else fingers_up(lm1)
    if other_f == [0, 1, 0, 0, 0]:
        return 'calc'
    elif other_f == [0, 1, 1, 0, 0]:
        return 'notepad'
    elif other_f == [0, 1, 1, 1, 0]:
        return 'powerpoint'
    elif other_f == [0, 1, 1, 1, 1]:
        return 'chrome'
    return None


def set_volume(level):
    if VOLUME_AVAILABLE:
        try:
            level = max(0, min(100, level))
            volume.SetMasterVolumeLevel(min_volume + (level / 100.0) * (max_volume - min_volume), None)
        except:
            pass
    return int(level)


def get_volume():
    if VOLUME_AVAILABLE:
        try:
            db = volume.GetMasterVolumeLevel()
            return int(((db - min_volume) / (max_volume - min_volume)) * 100)
        except:
            return 50
    return 50


def set_brightness(level):
    if BRIGHTNESS_AVAILABLE:
        try:
            sbc.set_brightness(max(0, min(100, int(level))))
        except:
            pass
    return level


def get_brightness():
    if BRIGHTNESS_AVAILABLE:
        try:
            r = sbc.get_brightness()
            return int(r[0]) if isinstance(r, list) else int(r)
        except:
            return 50
    return 50


def lm_to_canvas_fmt(lm_list, label, fw, fh):
    lm = []
    for i in range(21):
        lm.append((i, int(lm_list[i].x * fw), int(lm_list[i].y * fh)))
    return {"lm": lm, "raw_label": label}


def canvas_smooth(prev, curr, k=CANVAS_SMOOTH_K):
    if prev is None:
        return curr
    return (int(prev[0] * k + curr[0] * (1 - k)), int(prev[1] * k + curr[1] * (1 - k)))


def embed_webcam(display, frame, x, y, w, h):
    small = cv2.resize(frame, (w, h))
    y1, y2 = max(y, 0), min(y + h, display.shape[0])
    x1, x2 = max(x, 0), min(x + w, display.shape[1])
    sh, sw = y2 - y1, x2 - x1
    if sh > 0 and sw > 0:
        display[y1:y2, x1:x2] = small[:sh, :sw]
        cv2.rectangle(display, (x1 - 2, y1 - 2), (x2 + 2, y2 + 2), (50, 50, 50), 2)


def ppt_fingers(lmList):
    if not lmList or len(lmList) < 21:
        return [0, 0, 0, 0, 0]
    f = [1 if lmList[4][0] > lmList[3][0] else 0]
    for tip in [8, 12, 16, 20]:
        f.append(1 if lmList[tip][1] < lmList[tip - 2][1] else 0)
    return f


def draw_progress_bar(img, x, y, w, h, progress, color, label=""):
    cv2.rectangle(img, (x, y), (x + w, y + h), (60, 60, 60), -1)
    fill_w = int(w * min(progress, 1.0))
    if fill_w > 0:
        for col in range(fill_w):
            t = col / max(fill_w, 1)
            c = tuple(int(color[j] * (0.5 + 0.5 * t)) for j in range(3))
            cv2.line(img, (x + col, y + 1), (x + col, y + h - 1), c, 1)
    cv2.rectangle(img, (x, y), (x + w, y + h), (200, 200, 200), 1)
    if label:
        ts = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
        cv2.putText(img, label, (x + (w - ts[0]) // 2, y + (h + ts[1]) // 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)


def draw_both_fist_exit(display, rem, total):
    h, w = display.shape[:2]
    overlay = display.copy()
    cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.6, display, 0.4, 0, display)
    bw, bh = 420, 100
    bx, by = (w - bw) // 2, (h - bh) // 2
    cv2.rectangle(display, (bx, by), (bx + bw, by + bh), (40, 40, 40), -1)
    cv2.rectangle(display, (bx, by), (bx + bw, by + bh), (0, 200, 255), 2)
    progress = (total - rem) / total
    cv2.putText(display, "RETURNING TO MODE SELECT", (bx + 40, by + 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
    draw_progress_bar(display, bx + 20, by + 45, bw - 40, 20, progress, (0, 255, 0),
                      f"{progress * 100:.0f}%")
    cv2.putText(display, "Hold both fists steady", (bx + 110, by + 90),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150, 150, 150), 1)


def draw_mode_header(display, mode, fps):
    h, w = display.shape[:2]
    colors = {0: (120, 120, 120), 1: (0, 230, 118), 2: (255, 170, 0), 3: (230, 0, 230),
              4: (0, 230, 230), 5: (50, 180, 255)}
    names = {0: "SELECT MODE", 1: "MOUSE CONTROL", 2: "MEDIA CONTROL",
             3: "APP LAUNCHER", 4: "AIR CANVAS", 5: "PPT CONTROL"}
    icons = {0: "[ ]", 1: "[M]", 2: "[~]", 3: "[A]", 4: "[C]", 5: "[P]"}
    mc = colors.get(mode, (120, 120, 120))
    cv2.rectangle(display, (0, 0), (w, 52), (20, 20, 25), -1)
    cv2.line(display, (0, 52), (w, 52), mc, 3)
    cv2.putText(display, icons[mode], (12, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.7, mc, 2)
    cv2.putText(display, names[mode], (65, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.85, mc, 2)
    ts = cv2.getTextSize(f"FPS {fps}", cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)[0]
    fx = w - ts[0] - 15
    cv2.putText(display, f"FPS {fps}", (fx, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
    dot_col = (0, 255, 0) if mode_locked else (0, 0, 255)
    cv2.circle(display, (fx - 15, 30), 6, dot_col, -1)


def draw_gesture_bar(display, gesture, mode):
    h, w = display.shape[:2]
    colors = {0: (120, 120, 120), 1: (0, 230, 118), 2: (255, 170, 0), 3: (230, 0, 230),
              4: (0, 230, 230), 5: (50, 180, 255)}
    mc = colors.get(mode, (120, 120, 120))
    bar_y = h - 75
    cv2.rectangle(display, (8, bar_y), (w - 8, bar_y + 38), (25, 25, 30), -1)
    cv2.rectangle(display, (8, bar_y), (w - 8, bar_y + 38), mc, 2)
    cv2.circle(display, (28, bar_y + 19), 8, mc, -1)
    cv2.putText(display, ">", (23, bar_y + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2)
    cv2.putText(display, gesture, (45, bar_y + 27), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)


def draw_bottom_bar(display, mode):
    h, w = display.shape[:2]
    cv2.rectangle(display, (0, h - 32), (w, h), (15, 15, 20), -1)
    cv2.line(display, (0, h - 32), (w, h - 32), (50, 50, 50), 1)
    ins = {
        0: "1F=Mouse | 2F=Media | 3F=Apps | 4F=Canvas | 5F=PPT | Q=Quit",
        1: "Point=Move | Peace=Click | 3F=Right | 4F=Double | 5F=Scroll | Cross=CloseWin | BothFists=Back",
        2: "1F=Volume | 2F=Brightness | BothFists=Back",
        3: "1F=Calc | 2F=Note | 3F=PPT | 4F=Chrome | Palm+Other=Close | Cross=CloseWin | BothFists=Back",
        4: "RightHand=Draw/Erase | LeftHand=Select | BothFists=Back",
        5: "Victory=Next | Fist=Prev | Index=Pointer | Cross=CloseWin | BothFists=Back"
    }
    cv2.putText(display, ins.get(mode, ""), (12, h - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.32, (160, 220, 160), 1)


def draw_gradient_bar(img, x, y, w, h, fill_pct, color_top, color_bot, label="", val_text=""):
    cv2.rectangle(img, (x - 1, y - 1), (x + w + 1, y + h + 1), (60, 60, 60), 1)
    cv2.rectangle(img, (x, y), (x + w, y + h), (35, 35, 35), -1)
    fill_h = int(h * fill_pct / 100)
    for row in range(fill_h):
        t = row / max(fill_h, 1)
        c = tuple(int(color_bot[j] * (1 - t) + color_top[j] * t) for j in range(3))
        cv2.line(img, (x + 1, y + h - row), (x + w - 1, y + h - row), c, 1)
    if label:
        cv2.putText(img, label, (x - 2, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.38, color_top, 1)
    if val_text:
        cv2.putText(img, val_text, (x - 5, y + h + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color_top, 1)


def draw_app_close_progress(display, app_name, rem, total):
    h, w = display.shape[:2]
    bw, bh = 350, 80
    bx, by = (w - bw) // 2, (h - bh) // 2 - 40
    cv2.rectangle(display, (bx, by), (bx + bw, by + bh), (30, 30, 40), -1)
    cv2.rectangle(display, (bx, by), (bx + bw, by + bh), (0, 0, 255), 2)
    cv2.putText(display, f"CLOSING {app_name.upper()}", (bx + 60, by + 28),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (100, 100, 255), 2)
    draw_progress_bar(display, bx + 15, by + 40, bw - 30, 18, (total - rem) / total,
                      (0, 0, 255), f"{rem:.1f}s")


def draw_window_close_progress(display, rem, total):
    h, w = display.shape[:2]
    bw = 320
    bx, by = (w - bw) // 2, h // 2 - 30
    cv2.rectangle(display, (bx - 5, by - 35), (bx + bw + 5, by + 35), (30, 30, 40), -1)
    cv2.rectangle(display, (bx - 5, by - 35), (bx + bw + 5, by + 35), (0, 100, 255), 2)
    cv2.putText(display, "CLOSE WINDOW (Alt+F4)", (bx + 20, by - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 150, 255), 2)
    draw_progress_bar(display, bx + 10, by + 2, bw - 20, 18, (total - rem) / total,
                      (0, 100, 255), f"{rem:.1f}s")


fps_time = time.time()
fps = 0
frame_count = 0

while True:
    ret, raw_frame = cap.read()
    if not ret:
        break
    raw_frame = cv2.flip(raw_frame, 1)
    frame_count += 1
    if time.time() - fps_time >= 1:
        fps = frame_count
        frame_count = 0
        fps_time = time.time()
    now = time.time()
    c_frame_no += 1
    frame = cv2.resize(raw_frame, (DISPLAY_W, DISPLAY_H))
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands_detector.process(rgb)
    current_vol = get_volume()
    current_bright = get_brightness()

    if current_mode in [MODE_NONE, MODE_MOUSE, MODE_MEDIA, MODE_APPS]:
        display = np.full((DISPLAY_H, DISPLAY_W, 3), (18, 18, 22), dtype=np.uint8)
        webcam_area = frame.copy()
        if result.multi_hand_landmarks:
            for hlm in result.multi_hand_landmarks:
                mp_draw.draw_landmarks(webcam_area, hlm, mp_hands.HAND_CONNECTIONS)
        cam_w, cam_h = 640, 420
        cam_x = (DISPLAY_W - cam_w) // 2
        cam_y = 65
        small_cam = cv2.resize(webcam_area, (cam_w, cam_h))
        cy1, cy2 = cam_y, min(cam_y + cam_h, DISPLAY_H - 85)
        cx1, cx2 = cam_x, min(cam_x + cam_w, DISPLAY_W)
        sh, sw = cy2 - cy1, cx2 - cx1
        if sh > 0 and sw > 0:
            display[cy1:cy2, cx1:cx2] = small_cam[:sh, :sw]
        mc = {0: (120, 120, 120), 1: (0, 230, 118), 2: (255, 170, 0), 3: (230, 0, 230)}.get(current_mode, (120, 120, 120))
        cv2.rectangle(display, (cx1 - 3, cy1 - 3), (cx2 + 3, cy2 + 3), mc, 2)
        if current_mode == MODE_MEDIA:
            draw_gradient_bar(display, cx2 + 25, cy1 + 10, 22, cam_h - 40,
                              current_vol, (0, 255, 0), (0, 150, 0), "VOL", f"{current_vol}%")
            draw_gradient_bar(display, cx1 - 55, cy1 + 10, 22, cam_h - 40,
                              current_bright, (255, 255, 0), (150, 150, 0), "BRT", f"{current_bright}%")
        draw_mode_header(display, current_mode, fps)

        if result.multi_hand_landmarks:
            num_hands = len(result.multi_hand_landmarks)
            both_fist = check_both_fists(result)
            if both_fist and mode_locked:
                pending_app_close = None
                pending_app_close_tracker.reset()
                app_close_stable_count = 0
                window_close_tracker.reset()
                scroll_ref_y = None
                scroll_active = False
                ok, rem = both_fist_tracker.check(now, BOTH_FIST_EXIT_TIME)
                if ok:
                    current_mode = MODE_NONE
                    mode_locked = False
                    mode_tracker = {k: 0 for k in mode_tracker}
                    app_manager.reset_all()
                    APP_TOGGLE = {k: "open" for k in APP_TOGGLE}
                    gesture_name = "EXITED"
                    draw_both_fist_exit(display, 0, BOTH_FIST_EXIT_TIME)
                    draw_bottom_bar(display, current_mode)
                    cv2.imshow("Gesture Control", display)
                    cv2.waitKey(400)
                    continue
                else:
                    draw_both_fist_exit(display, rem, BOTH_FIST_EXIT_TIME)
                    gesture_name = f"Returning... {rem:.1f}s"
                    draw_gesture_bar(display, gesture_name, current_mode)
                    draw_bottom_bar(display, current_mode)
                    cv2.imshow("Gesture Control", display)
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q') or key == 27:
                        break
                    continue
            else:
                both_fist_tracker.reset()

            if num_hands == 2 and not both_fist:
                lm1 = result.multi_hand_landmarks[0].landmark
                lm2 = result.multi_hand_landmarks[1].landmark
                is_cross = check_two_hand_cross(lm1, lm2)
                if current_mode == MODE_MOUSE and mode_locked and check_two_hand_zoom(lm1, lm2):
                    h1i, h2i = get_lm(lm1, 8), get_lm(lm2, 8)
                    zr, cd = zoom_detector.detect(h1i, h2i, now)
                    if zr == "in":
                        pyautogui.hotkey('ctrl', '=')
                        gesture_name = "ZOOM IN"
                    elif zr == "out":
                        pyautogui.hotkey('ctrl', '-')
                        gesture_name = "ZOOM OUT"
                    else:
                        gesture_name = f"Zoom Ready ({cd}px)"
                    pending_app_close = None
                    pending_app_close_tracker.reset()
                    app_close_stable_count = 0
                    window_close_tracker.reset()
                elif mode_locked and is_cross and current_mode in [MODE_MOUSE, MODE_APPS]:
                    zoom_detector.reset()
                    pending_app_close = None
                    pending_app_close_tracker.reset()
                    app_close_stable_count = 0
                    ok, rem = window_close_tracker.check(now, WINDOW_CLOSE_HOLD)
                    if ok:
                        close_window()
                        gesture_name = "WINDOW CLOSED"
                        time.sleep(0.4)
                    else:
                        gesture_name = f"Close Window {rem:.1f}s"
                        draw_window_close_progress(display, rem, WINDOW_CLOSE_HOLD)
                elif current_mode == MODE_APPS and mode_locked and not is_cross:
                    window_close_tracker.reset()
                    zoom_detector.reset()
                    detected_close = detect_app_close_two_hands(lm1, lm2)
                    if detected_close:
                        if pending_app_close == detected_close:
                            app_close_stable_count += 1
                        else:
                            pending_app_close = detected_close
                            app_close_stable_count = 1
                            pending_app_close_tracker.reset()
                        if app_close_stable_count >= APP_CLOSE_STABLE_NEED:
                            ok, rem = pending_app_close_tracker.check(now, APP_CLOSE_HOLD)
                            if ok:
                                close_app(pending_app_close)
                                gesture_name = f"{pending_app_close.upper()} CLOSED"
                                pending_app_close = None
                                pending_app_close_tracker.reset()
                                app_close_stable_count = 0
                                time.sleep(0.5)
                            else:
                                gesture_name = f"Closing {pending_app_close}..."
                                draw_app_close_progress(display, pending_app_close, rem, APP_CLOSE_HOLD)
                        else:
                            gesture_name = f"Hold steady... ({app_close_stable_count}/{APP_CLOSE_STABLE_NEED})"
                    else:
                        pending_app_close = None
                        pending_app_close_tracker.reset()
                        app_close_stable_count = 0
                else:
                    window_close_tracker.reset()
                    zoom_detector.reset()
                    pending_app_close = None
                    pending_app_close_tracker.reset()
                    app_close_stable_count = 0

            elif num_hands == 1:
                lm_list = result.multi_hand_landmarks[0].landmark
                f = fingers_up(lm_list)
                idx_pt = get_lm(lm_list, 8)
                mid_pt = get_lm(lm_list, 12)
                zoom_detector.reset()
                window_close_tracker.reset()
                pending_app_close = None
                pending_app_close_tracker.reset()
                app_close_stable_count = 0

                if not mode_locked:
                    if f == [0, 1, 0, 0, 0]:
                        if mode_tracker['mouse'] == 0:
                            mode_tracker['mouse'] = now
                        if now - mode_tracker['mouse'] >= MODE_HOLD_TIME:
                            current_mode = MODE_MOUSE
                            mode_locked = True
                            gesture_name = "MOUSE ACTIVATED"
                            mode_tracker = {k: 0 for k in mode_tracker}
                        else:
                            gesture_name = f"Activating Mouse... {MODE_HOLD_TIME - (now - mode_tracker['mouse']):.1f}s"
                    elif f == [0, 1, 1, 0, 0]:
                        if mode_tracker['media'] == 0:
                            mode_tracker['media'] = now
                        if now - mode_tracker['media'] >= MODE_HOLD_TIME:
                            current_mode = MODE_MEDIA
                            mode_locked = True
                            gesture_name = "MEDIA ACTIVATED"
                            mode_tracker = {k: 0 for k in mode_tracker}
                        else:
                            gesture_name = f"Activating Media... {MODE_HOLD_TIME - (now - mode_tracker['media']):.1f}s"
                    elif f == [0, 1, 1, 1, 0]:
                        if mode_tracker['apps'] == 0:
                            mode_tracker['apps'] = now
                        if now - mode_tracker['apps'] >= MODE_HOLD_TIME:
                            current_mode = MODE_APPS
                            mode_locked = True
                            gesture_name = "APPS ACTIVATED"
                            mode_tracker = {k: 0 for k in mode_tracker}
                        else:
                            gesture_name = f"Activating Apps... {MODE_HOLD_TIME - (now - mode_tracker['apps']):.1f}s"
                    elif f == [0, 1, 1, 1, 1] and CANVAS_AVAILABLE:
                        if mode_tracker['canvas'] == 0:
                            mode_tracker['canvas'] = now
                        if now - mode_tracker['canvas'] >= MODE_HOLD_TIME:
                            current_mode = MODE_CANVAS
                            mode_locked = True
                            gesture_name = "CANVAS ACTIVATED"
                            c_prev_pt = None
                            c_smooth_pt = None
                            c_shape_pt = None
                            c_shaping = False
                            mode_tracker = {k: 0 for k in mode_tracker}
                        else:
                            gesture_name = f"Activating Canvas... {MODE_HOLD_TIME - (now - mode_tracker['canvas']):.1f}s"
                    elif f == [1, 1, 1, 1, 1] and PPT_AVAILABLE:
                        if mode_tracker['ppt'] == 0:
                            mode_tracker['ppt'] = now
                        if now - mode_tracker['ppt'] >= MODE_HOLD_TIME:
                            current_mode = MODE_PPT
                            mode_locked = True
                            gesture_name = "PPT ACTIVATED"
                            ppt_hold_start = None
                            ppt_current_gesture = None
                            ppt_cursor.reset()
                            ppt_display_cursor.reset()
                            mode_tracker = {k: 0 for k in mode_tracker}
                        else:
                            gesture_name = f"Activating PPT... {MODE_HOLD_TIME - (now - mode_tracker['ppt']):.1f}s"
                    else:
                        mode_tracker = {k: 0 for k in mode_tracker}
                        gesture_name = "Show 1-5 fingers to select mode"

                elif mode_locked:
                    if current_mode == MODE_MOUSE:
                        if f == [0, 1, 0, 0, 0]:
                            # Map a small hand zone to full screen
                            mx = np.interp(idx_pt[0], [MOUSE_X_MIN, MOUSE_X_MAX], [0, screen_w])
                            my = np.interp(idx_pt[1], [MOUSE_Y_MIN, MOUSE_Y_MAX], [0, screen_h])

                            # Clamp to screen bounds BEFORE smoothing
                            mx = max(0, min(screen_w, mx))
                            my = max(0, min(screen_h, my))

                            fx, fy = mouse_cursor.update(mx, my, MOUSE_SMOOTH_FACTOR, MOUSE_JITTER)
                            fx = max(0, min(screen_w - 1, fx))
                            fy = max(0, min(screen_h - 1, fy))
                            pyautogui.moveTo(fx, fy, _pause=False)
                            gesture_name = "Moving Cursor"
                            click_state = False
                            scroll_ref_y = None
                            scroll_active = False
                        elif f == [0, 1, 1, 0, 0]:
                            d = dist(idx_pt, mid_pt)
                            if d < CLICK_DISTANCE:
                                if not click_state and now - last_click_time > CLICK_COOLDOWN:
                                    pyautogui.click()
                                    last_click_time = now
                                    gesture_name = "CLICKED"
                                    click_state = True
                                else:
                                    gesture_name = "Click Hold"
                            else:
                                click_state = False
                                gesture_name = f"Click Ready ({int(d)})"
                            scroll_ref_y = None
                            scroll_active = False
                        elif f == [0, 1, 1, 1, 0]:
                            if now - last_right_click_time > RIGHT_CLICK_COOLDOWN:
                                pyautogui.rightClick()
                                last_right_click_time = now
                                gesture_name = "Right Click"
                            scroll_ref_y = None
                            scroll_active = False
                        elif f == [0, 1, 1, 1, 1]:
                            if now - last_double_click_time > DOUBLE_CLICK_COOLDOWN:
                                pyautogui.doubleClick()
                                last_double_click_time = now
                                gesture_name = "Double Click"
                            scroll_ref_y = None
                            scroll_active = False
                        elif f == [1, 1, 1, 1, 1]:
                            wrist_y = get_lm(lm_list, 0)[1]
                            if not scroll_active:
                                scroll_ref_y = wrist_y
                                scroll_active = True
                                gesture_name = "Scroll Ready"
                            else:
                                diff = wrist_y - scroll_ref_y
                                if abs(diff) > SCROLL_DEAD_ZONE:
                                    scroll_amount = int((diff - (SCROLL_DEAD_ZONE if diff > 0 else -SCROLL_DEAD_ZONE)) / SCROLL_SPEED)
                                    if scroll_amount != 0:
                                        pyautogui.scroll(-scroll_amount)
                                        gesture_name = f"Scrolling {'Down' if scroll_amount > 0 else 'Up'}"
                                else:
                                    gesture_name = "Scroll Ready"
                        else:
                            scroll_ref_y = None
                            scroll_active = False
                            click_state = False

                    elif current_mode == MODE_MEDIA:
                        if f == [0, 1, 0, 0, 0]:
                            v = int(np.interp(idx_pt[1], [80, DISPLAY_H - 80], [100, 0]))
                            set_volume(v)
                            gesture_name = f"Volume {v}%"
                        elif f == [0, 1, 1, 0, 0]:
                            b = int(np.interp(idx_pt[1], [80, DISPLAY_H - 80], [100, 0]))
                            set_brightness(b)
                            gesture_name = f"Brightness {b}%"

                    elif current_mode == MODE_APPS:
                        # --- Chrome (4 fingers) ---
                        if f == [0, 1, 1, 1, 1]:
                            ok, rem = app_manager.check('chrome', True, now, CHROME_HOLD_TIME)
                            if ok:
                                if APP_TOGGLE["chrome"] == "open":
                                    open_chrome()
                                    APP_TOGGLE["chrome"] = "close"
                                    gesture_name = "Chrome Launched"
                                else:
                                    close_app("chrome")
                                    APP_TOGGLE["chrome"] = "open"
                                    gesture_name = "Chrome Closed"
                                time.sleep(0.5)
                            elif rem > 0:
                                action = "Launch" if APP_TOGGLE["chrome"] == "open" else "Close"
                                gesture_name = f"{action} Chrome... {rem:.1f}s"
                        else:
                            app_manager.check('chrome', False, now, CHROME_HOLD_TIME)

                        # --- Calculator (1 finger) ---
                        if f == [0, 1, 0, 0, 0]:
                            ok, rem = app_manager.check('calc', True, now, CALC_HOLD_TIME)
                            if ok:
                                if APP_TOGGLE["calc"] == "open":
                                    open_calculator()
                                    APP_TOGGLE["calc"] = "close"
                                    gesture_name = "Calculator Launched"
                                else:
                                    close_app("calc")
                                    APP_TOGGLE["calc"] = "open"
                                    gesture_name = "Calculator Closed"
                                time.sleep(0.5)
                            elif rem > 0:
                                action = "Launch" if APP_TOGGLE["calc"] == "open" else "Close"
                                gesture_name = f"{action} Calculator... {rem:.1f}s"
                        else:
                            app_manager.check('calc', False, now, CALC_HOLD_TIME)

                        # --- Notepad (2 fingers spread) ---
                        if f == [0, 1, 1, 0, 0]:
                            d = dist(idx_pt, mid_pt)
                            if d > PEACE_OPEN_DISTANCE:
                                ok, rem = app_manager.check('notepad', True, now, NOTEPAD_HOLD_TIME)
                                if ok:
                                    if APP_TOGGLE["notepad"] == "open":
                                        open_notepad()
                                        APP_TOGGLE["notepad"] = "close"
                                        gesture_name = "Notepad Launched"
                                    else:
                                        close_app("notepad")
                                        APP_TOGGLE["notepad"] = "open"
                                        gesture_name = "Notepad Closed"
                                    time.sleep(0.5)
                                elif rem > 0:
                                    action = "Launch" if APP_TOGGLE["notepad"] == "open" else "Close"
                                    gesture_name = f"{action} Notepad... {rem:.1f}s"
                            else:
                                app_manager.check('notepad', False, now, NOTEPAD_HOLD_TIME)
                        else:
                            app_manager.check('notepad', False, now, NOTEPAD_HOLD_TIME)

                        # --- PowerPoint (3 fingers) ---
                        if f == [0, 1, 1, 1, 0]:
                            ok, rem = app_manager.check('powerpoint', True, now, POWERPOINT_HOLD_TIME)
                            if ok:
                                if APP_TOGGLE["powerpoint"] == "open":
                                    open_powerpoint()
                                    APP_TOGGLE["powerpoint"] = "close"
                                    gesture_name = "PowerPoint Launched"
                                else:
                                    close_app("powerpoint")
                                    APP_TOGGLE["powerpoint"] = "open"
                                    gesture_name = "PowerPoint Closed"
                                time.sleep(0.5)
                            elif rem > 0:
                                action = "Launch" if APP_TOGGLE["powerpoint"] == "open" else "Close"
                                gesture_name = f"{action} PowerPoint... {rem:.1f}s"
                        else:
                            app_manager.check('powerpoint', False, now, POWERPOINT_HOLD_TIME)

        else:
            if not mode_locked:
                gesture_name = "Show your hand"
                APP_TOGGLE = {k: "open" for k in APP_TOGGLE}
            mouse_cursor.reset()
            click_state = False
            scroll_ref_y = None
            scroll_active = False
            zoom_detector.reset()
            if not mode_locked:
                mode_tracker = {k: 0 for k in mode_tracker}
            both_fist_tracker.reset()
            window_close_tracker.reset()
            app_manager.reset_all()
            pending_app_close = None
            pending_app_close_tracker.reset()
            app_close_stable_count = 0

        draw_gesture_bar(display, gesture_name, current_mode)
        draw_bottom_bar(display, current_mode)
        cv2.imshow("Gesture Control", display)

    elif current_mode == MODE_CANVAS and CANVAS_AVAILABLE:
        frame_drawn = frame.copy()
        if result.multi_hand_landmarks:
            for hlm in result.multi_hand_landmarks:
                mp_draw.draw_landmarks(frame_drawn, hlm, mp_hands.HAND_CONNECTIONS)
        display = canvas.copy()
        right_hand = None
        left_hand = None
        if result.multi_hand_landmarks and result.multi_handedness:
            for i, hlm in enumerate(result.multi_hand_landmarks):
                if i < len(result.multi_handedness):
                    label = result.multi_handedness[i].classification[0].label
                    hd = lm_to_canvas_fmt(hlm.landmark, label, CANVAS_WIDTH, CANVAS_HEIGHT)
                    if label == "Left":
                        right_hand = hd
                    elif label == "Right":
                        left_hand = hd
        both_fist = check_both_fists(result)
        if both_fist:
            ok, rem = both_fist_tracker.check(now, BOTH_FIST_EXIT_TIME)
            if ok:
                current_mode = MODE_NONE
                mode_locked = False
                mode_tracker = {k: 0 for k in mode_tracker}
                c_prev_pt = None
                c_smooth_pt = None
                c_shape_pt = None
                c_shaping = False
                continue
            else:
                draw_both_fist_exit(display, rem, BOTH_FIST_EXIT_TIME)
        else:
            both_fist_tracker.reset()
            if right_hand:
                lm = right_hand["lm"]
                label = right_hand["raw_label"]
                raw_g = canvas_get_gesture(lm, label)
                if raw_g == c_g_buf:
                    c_g_count += 1
                else:
                    c_g_buf = raw_g
                    c_g_count = 1
                gesture = raw_g if c_g_count >= GESTURE_FRAMES else "NONE"
                tip = canvas_finger_tip(lm, 8)
                if tip:
                    c_smooth_pt = canvas_smooth(c_smooth_pt, tip)
                    cx, cy = c_smooth_pt
                    cv2.circle(display, (cx, cy), 7, canvas_ui.color, -1)
                    cv2.circle(display, (cx, cy), 10, canvas_ui.color, 2)
                    if gesture == "DRAW":
                        if not canvas_ui.in_ui(cx, cy):
                            if canvas_ui.tool == "Pen":
                                if c_prev_pt is not None:
                                    draw_stroke(canvas, c_prev_pt, (cx, cy), canvas_ui.color, DRAW_THICKNESS)
                                c_prev_pt = (cx, cy)
                            elif canvas_ui.tool == "Eraser":
                                erase_at(canvas, (cx, cy), ERASE_RADIUS, bg_color=CANVAS_BG)
                                cv2.circle(display, (cx, cy), ERASE_RADIUS, (180, 180, 180), 2)
                            elif canvas_ui.tool in ("Line", "Rect", "Circle"):
                                if not c_shaping:
                                    c_shape_pt = (cx, cy)
                                    c_shaping = True
                        else:
                            c_prev_pt = None
                    elif gesture == "ERASE":
                        c_prev_pt = None
                        if c_shaping:
                            c_shape_pt = None
                            c_shaping = False
                        if not canvas_ui.in_ui(cx, cy):
                            erase_at(canvas, (cx, cy), ERASE_RADIUS, bg_color=CANVAS_BG)
                            cv2.circle(display, (cx, cy), ERASE_RADIUS, (100, 100, 255), 2)
                    elif gesture == "IDLE":
                        if c_shaping and c_shape_pt:
                            shape_commit(canvas, canvas_ui.tool, c_shape_pt,
                                         (cx, cy), canvas_ui.color, DRAW_THICKNESS)
                            c_shape_pt = None
                            c_shaping = False
                        c_prev_pt = None
                    else:
                        c_prev_pt = None
                    if c_shaping and c_shape_pt:
                        shape_preview(display, canvas_ui.tool, c_shape_pt,
                                      (cx, cy), canvas_ui.color, 2)
                else:
                    c_prev_pt = None
            else:
                c_prev_pt = None
                c_smooth_pt = None
            if left_hand:
                lm_l = left_hand["lm"]
                f_l = canvas_fingers_up(lm_l, left_hand["raw_label"])
                left_g = canvas_get_gesture(lm_l, left_hand["raw_label"])
                if left_g == "SELECT":
                    lt = canvas_finger_tip(lm_l, 8)
                    if lt:
                        lx, ly = lt
                        cv2.circle(display, (lx, ly), 14, (0, 255, 255), 2)
                        cv2.circle(display, (lx, ly), 4, (0, 255, 255), -1)
                        if c_frame_no - c_last_click > 15:
                            result_click = canvas_ui.check_click(lx, ly)
                            if result_click:
                                c_last_click = c_frame_no
                                kind, name = result_click
                                if kind == "tool" and name == "Clear":
                                    clear_canvas(canvas, bg_color=CANVAS_BG)
                                    for b in canvas_ui.tool_btns:
                                        b.active = (b.label == "Pen")
                                    canvas_ui.tool = "Pen"
                if f_l[1] and not f_l[2] and not f_l[3] and not f_l[4]:
                    t_tip = (lm_l[4][1], lm_l[4][2])
                    i_tip = (lm_l[8][1], lm_l[8][2])
                    d_check = canvas_distance(t_tip, i_tip)
                    if d_check > 30:
                        wrist_l = (lm_l[0][1], lm_l[0][2])
                        mid_mcp = (lm_l[9][1], lm_l[9][2])
                        ref_px = canvas_distance(wrist_l, mid_mcp)
                        ppcm = ref_px / HAND_REFERENCE_CM if ref_px > 10 else 38.0
                        d_cm = d_check / ppcm
                        cv2.line(display, t_tip, i_tip, (0, 200, 0), 3)
                        cv2.circle(display, t_tip, 6, (0, 200, 0), -1)
                        cv2.circle(display, i_tip, 6, (0, 200, 0), -1)
                        mx_r = (t_tip[0] + i_tip[0]) // 2
                        my_r = (t_tip[1] + i_tip[1]) // 2
                        txt = f"{d_cm:.1f} cm"
                        font = cv2.FONT_HERSHEY_SIMPLEX
                        ts = cv2.getTextSize(txt, font, 0.8, 2)[0]
                        cv2.rectangle(display, (mx_r - 5, my_r - ts[1] - 15),
                                      (mx_r + ts[0] + 5, my_r + 5), (0, 0, 0), -1)
                        cv2.putText(display, txt, (mx_r, my_r - 2), font, 0.8, (0, 255, 0), 2)
                        cv2.putText(display, f"({int(d_check)} px)",
                                    (mx_r, my_r + 20), font, 0.45, (150, 150, 150), 1)
        canvas_ui.render(display)
        embed_webcam(display, frame_drawn, CANVAS_WIDTH - PREVIEW_WIDTH - PREVIEW_MARGIN,
                     COLORBAR_H + PREVIEW_MARGIN, PREVIEW_WIDTH, PREVIEW_HEIGHT)
        cv2.rectangle(display, (0, CANVAS_HEIGHT - 35), (CANVAS_WIDTH, CANVAS_HEIGHT), (25, 25, 30), -1)
        cv2.line(display, (0, CANVAS_HEIGHT - 35), (CANVAS_WIDTH, CANVAS_HEIGHT - 35), (60, 60, 60), 1)
        cv2.putText(display, "AIR CANVAS | Both Fists = Exit",
                    (TOOLBAR_W + 8, CANVAS_HEIGHT - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150, 150, 150), 1)
        if right_hand:
            cv2.putText(display, f"R: {canvas_get_gesture(right_hand['lm'], right_hand['raw_label'])}",
                        (CANVAS_WIDTH - 210, CANVAS_HEIGHT - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 200, 0), 1)
        if left_hand:
            cv2.putText(display, f"L: {canvas_get_gesture(left_hand['lm'], left_hand['raw_label'])}",
                        (CANVAS_WIDTH - 100, CANVAS_HEIGHT - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 150, 0), 1)
        cv2.imshow("Gesture Control", display)

    elif current_mode == MODE_PPT and PPT_AVAILABLE:
        frame_drawn = frame.copy()
        if result.multi_hand_landmarks:
            for hlm in result.multi_hand_landmarks:
                mp_draw.draw_landmarks(frame_drawn, hlm, mp_hands.HAND_CONNECTIONS)
        display = np.full((DISPLAY_H, DISPLAY_W, 3), (18, 18, 22), dtype=np.uint8)
        ppt_cam_w, ppt_cam_h = 800, 500
        ppt_cam_x = (DISPLAY_W - ppt_cam_w) // 2
        ppt_cam_y = 65
        small_ppt = cv2.resize(frame_drawn, (ppt_cam_w, ppt_cam_h))
        py1, py2 = ppt_cam_y, min(ppt_cam_y + ppt_cam_h, DISPLAY_H - 85)
        px1, px2 = ppt_cam_x, min(ppt_cam_x + ppt_cam_w, DISPLAY_W)
        psh, psw = py2 - py1, px2 - px1
        if psh > 0 and psw > 0:
            display[py1:py2, px1:px2] = small_ppt[:psh, :psw]
        cv2.rectangle(display, (px1 - 3, py1 - 3), (px2 + 3, py2 + 3), (50, 180, 255), 2)
        draw_mode_header(display, MODE_PPT, fps)
        both_fist = check_both_fists(result)

        if both_fist:
            ppt_window_close_tracker.reset()
            ppt_cross_stable_count = 0
            ppt_cursor.reset()
            ppt_display_cursor.reset()
            ok, rem = both_fist_tracker.check(now, BOTH_FIST_EXIT_TIME)
            if ok:
                current_mode = MODE_NONE
                mode_locked = False
                mode_tracker = {k: 0 for k in mode_tracker}
                ppt_hold_start = None
                ppt_current_gesture = None
                continue
            else:
                draw_both_fist_exit(display, rem, BOTH_FIST_EXIT_TIME)
                gesture_name = f"Returning... {rem:.1f}s"
        else:
            both_fist_tracker.reset()
            cross_detected = False

            if result.multi_hand_landmarks and len(result.multi_hand_landmarks) == 2:
                lm1 = result.multi_hand_landmarks[0].landmark
                lm2 = result.multi_hand_landmarks[1].landmark
                f1 = fingers_up(lm1)
                f2 = fingers_up(lm2)
                f1_peace = f1[1] == 1 and f1[2] == 1 and f1[3] == 0 and f1[4] == 0
                f2_peace = f2[1] == 1 and f2[2] == 1 and f2[3] == 0 and f2[4] == 0
                if f1_peace and f2_peace:
                    h1cx = (get_lm(lm1, 8)[0] + get_lm(lm1, 12)[0]) // 2
                    h1cy = (get_lm(lm1, 8)[1] + get_lm(lm1, 12)[1]) // 2
                    h2cx = (get_lm(lm2, 8)[0] + get_lm(lm2, 12)[0]) // 2
                    h2cy = (get_lm(lm2, 8)[1] + get_lm(lm2, 12)[1]) // 2
                    cd = dist((h1cx, h1cy), (h2cx, h2cy))
                    if cd < CROSS_HANDS_DISTANCE:
                        ppt_cross_stable_count += 1
                    else:
                        ppt_cross_stable_count = max(0, ppt_cross_stable_count - 1)
                else:
                    ppt_cross_stable_count = max(0, ppt_cross_stable_count - 1)

                if ppt_cross_stable_count >= PPT_CROSS_STABLE_NEED:
                    cross_detected = True
                    ok, rem = ppt_window_close_tracker.check(now, WINDOW_CLOSE_HOLD)
                    if ok:
                        close_window()
                        gesture_name = "WINDOW CLOSED"
                        ppt_cross_stable_count = 0
                        time.sleep(0.4)
                    else:
                        gesture_name = f"Close Window {rem:.1f}s"
                        draw_window_close_progress(display, rem, WINDOW_CLOSE_HOLD)
            else:
                ppt_cross_stable_count = max(0, ppt_cross_stable_count - 1)
                if ppt_cross_stable_count < PPT_CROSS_STABLE_NEED:
                    ppt_window_close_tracker.reset()

            if not cross_detected:
                ppt_hands = []
                if result.multi_hand_landmarks:
                    for hlm in result.multi_hand_landmarks:
                        lm_xy = []
                        for lm in hlm.landmark:
                            lm_xy.append((int(lm.x * DISPLAY_W), int(lm.y * DISPLAY_H)))
                        ppt_hands.append(lm_xy)
                if ppt_hands:
                    lmList = ppt_hands[0]
                    ppt_f = ppt_fingers(lmList)
                    ppt_g = ppt_get_gesture(ppt_f)
                    if ppt_g in ["next", "prev"]:
                        ppt_cursor.reset()
                        ppt_display_cursor.reset()
                        if ppt_current_gesture != ppt_g:
                            ppt_hold_start = time.time()
                            ppt_current_gesture = ppt_g
                        elapsed = time.time() - ppt_hold_start
                        action = "NEXT SLIDE" if ppt_g == "next" else "PREV SLIDE"
                        bar_col = (0, 255, 0) if ppt_g == "next" else (0, 100, 255)
                        bar_x = px1 + 15
                        bar_y_pos = py2 - 50
                        cv2.rectangle(display, (bar_x - 5, bar_y_pos - 30),
                                      (bar_x + 275, bar_y_pos + 28), (20, 20, 25), -1)
                        cv2.putText(display, f"{action}  {elapsed:.1f}s",
                                    (bar_x, bar_y_pos - 8), cv2.FONT_HERSHEY_SIMPLEX,
                                    0.6, (255, 255, 255), 2)
                        draw_progress_bar(display, bar_x, bar_y_pos, 260, 18,
                                          min(elapsed / PPT_HOLD_TIME, 1.0), bar_col, "")
                        if elapsed > PPT_HOLD_TIME:
                            if ppt_g == "next":
                                pc.next_slide()
                            else:
                                pc.prev_slide()
                            ppt_hold_start = None
                            ppt_current_gesture = None
                    else:
                        ppt_hold_start = None
                        ppt_current_gesture = None
                    if ppt_g == "pointer":
                        raw_x, raw_y = lmList[8]
                        sx = np.interp(raw_x, [100, DISPLAY_W - 100], [0, screen_w])
                        sy = np.interp(raw_y, [100, DISPLAY_H - 100], [0, screen_h])
                        fx, fy = ppt_cursor.update(sx, sy, PPT_SMOOTH_FACTOR, PPT_JITTER)
                        fx = max(0, min(screen_w - 1, fx))
                        fy = max(0, min(screen_h - 1, fy))
                        pyautogui.moveTo(fx, fy, _pause=False)
                        dx, dy = ppt_display_cursor.update(float(raw_x), float(raw_y), PPT_SMOOTH_FACTOR, 2)
                        cv2.circle(display, (dx, dy), 8, (0, 255, 0), cv2.FILLED)
                        cv2.circle(display, (dx, dy), 12, (0, 255, 0), 2)
                        cv2.circle(display, (dx, dy), 18, (0, 200, 0), 1)
                    else:
                        ppt_cursor.reset()
                        ppt_display_cursor.reset()
                    gesture_name = f"Gesture: {ppt_g}"
                else:
                    gesture_name = "Show hand"
                    ppt_cursor.reset()
                    ppt_display_cursor.reset()

        draw_gesture_bar(display, gesture_name, MODE_PPT)
        draw_bottom_bar(display, MODE_PPT)
        cv2.imshow("Gesture Control", display)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q') or key == 27:
        break
    elif key == ord('c') and current_mode == MODE_CANVAS and CANVAS_AVAILABLE:
        clear_canvas(canvas, bg_color=CANVAS_BG)
    elif key == ord('s') and current_mode == MODE_CANVAS and CANVAS_AVAILABLE:
        cv2.imwrite("canvas_output.png", canvas)

cap.release()
cv2.destroyAllWindows()