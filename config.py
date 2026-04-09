# ============================================================
# config.py — All constants and settings in one place
# ============================================================
import os

# --- Paths ---
BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
ICON_DIR  = os.path.join(BASE_DIR, "assets", "icons")

# --- Window / Camera ---
CANVAS_WIDTH  = 1280
CANVAS_HEIGHT = 720
CAM_WIDTH     = 1280
CAM_HEIGHT    = 720

# --- Webcam Preview (top-right corner) ---
PREVIEW_WIDTH  = 320
PREVIEW_HEIGHT = 180
PREVIEW_MARGIN = 10

# --- Canvas Background ---
CANVAS_BG = (255, 255, 255)

# --- Drawing ---
DRAW_THICKNESS  = 4
ERASE_RADIUS    = 30
SMOOTHING       = 0.45

# --- Colours (BGR for OpenCV) ---
COLORS = {
    "Red"     : (0,   0,   255),
    "Green"   : (0,   255, 0),
    "Blue"    : (255, 0,   0),
    "Yellow"  : (0,   255, 255),
    "Cyan"    : (255, 255, 0),
    "Magenta" : (255, 0,   255),
    "Orange"  : (0,   165, 255),
    "Black"   : (0,   0,   0),
}
DEFAULT_COLOR = "Blue"

# --- UI layout ---
TOOLBAR_W       = 90
COLORBAR_H      = 60
BTN_MARGIN      = 8

# --- Tools ---
TOOLS = ["Pen", "Eraser", "Line", "Rect", "Circle", "Clear"]

# --- Icon filenames ---
ICON_FILES = {
    "Pen"    : "pen.png",
    "Eraser" : "eraser.png",
    "Line"   : "line.png",
    "Rect"   : "rect.png",
    "Circle" : "circle.png",
    "Clear"  : "clear.png",
}
ICON_SIZE = 36

# --- Gesture tuning ---
CLICK_COOLDOWN  = 15
GESTURE_FRAMES  = 3

# --- Landmark visualization ---
SHOW_LANDMARKS  = True
LANDMARK_RADIUS = 4
LANDMARK_COLOR  = (0, 255, 0)
CONNECTION_COLOR = (200, 100, 0)

# --- Measurement Calibration ---
# Measure YOUR hand: wrist bone to middle knuckle (cm)
# Average adult hand ≈ 10 cm
# Smaller hand ≈ 8-9 cm | Larger hand ≈ 11-12 cm
HAND_REFERENCE_CM = 10.0

# ============================================================
# MODE SETTINGS
# ============================================================
MODES = {
    4: "Air Canvas",
    5: "PPT Control",
}
MODE_ORDER    = [4, 5]
START_MODE    = 4
SWITCH_HOLD   = 1.5       # seconds both fists to switch

# --- Add these to the BOTTOM of your existing config.py ---
MODES = {0: "SELECT", 1: "MOUSE", 2: "MEDIA", 3: "APPS", 4: "CANVAS", 5: "PPT"}
MODE_ORDER = [0, 1, 2, 3, 4, 5]