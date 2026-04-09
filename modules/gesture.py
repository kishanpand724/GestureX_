# ============================================================
# gesture.py — Finger state & gesture classification
# ============================================================
import math


def fingers_up(lm, raw_label="Left"):
    """
    Return [thumb, index, middle, ring, pinky]  (True = up).

    raw_label is the MediaPipe label *before* we swap for the flip.
    After cv2.flip the mapping is:
        MediaPipe "Left"  → user's RIGHT hand  → thumb tip.x < ip.x
        MediaPipe "Right" → user's LEFT hand   → thumb tip.x > ip.x
    """
    if len(lm) < 21:
        return [False] * 5

    fingers = []

    # --- Thumb ---
    if raw_label == "Left":                    # user's RIGHT hand
        fingers.append(lm[4][1] < lm[3][1])   # tip left of IP
    else:
        fingers.append(lm[4][1] > lm[3][1])   # tip right of IP

    # --- Index  (tip 8 vs PIP 6) ---
    fingers.append(lm[8][2] < lm[6][2])
    # --- Middle (tip 12 vs PIP 10) ---
    fingers.append(lm[12][2] < lm[10][2])
    # --- Ring   (tip 16 vs PIP 14) ---
    fingers.append(lm[16][2] < lm[14][2])
    # --- Pinky  (tip 20 vs PIP 18) ---
    fingers.append(lm[20][2] < lm[18][2])

    return fingers


def get_gesture(lm, raw_label="Left"):
    """
    Classify current hand pose into a gesture string.

    Returns one of:
        "DRAW"    – index only          → freehand / shape drag
        "SELECT"  – index + middle      → hover & click UI
        "ERASE"   – fist (0-1 fingers)  → erase on canvas
        "IDLE"    – open palm (≥4)      → do nothing
        "NONE"    – unrecognised
    """
    if not lm or len(lm) < 21:
        return "NONE"

    f = fingers_up(lm, raw_label)
    up = sum(f)

    # --- priority order ---
    if f[1] and not f[2] and not f[3] and not f[4]:
        return "DRAW"

    if f[1] and f[2] and not f[3] and not f[4]:
        return "SELECT"

    if up >= 4:
        return "IDLE"

    if up <= 1:
        return "ERASE"

    return "NONE"


# ---- Helpers ------------------------------------------------
def finger_tip(lm, tip_id=8):
    """Return (x, y) of a fingertip landmark."""
    if lm and len(lm) > tip_id:
        return (lm[tip_id][1], lm[tip_id][2])
    return None


def distance(p1, p2):
    """Euclidean distance between two (x,y) tuples."""
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])