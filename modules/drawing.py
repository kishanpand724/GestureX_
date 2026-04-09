# ============================================================
# drawing.py — Freehand stroke & eraser helpers
# ============================================================
import cv2
import numpy as np


def draw_stroke(canvas, pt1, pt2, color, thickness):
    """
    Draw an anti-aliased line + interpolated circles so fast
    hand movement doesn't leave gaps.
    """
    if pt1 is None or pt2 is None:
        return
    cv2.line(canvas, pt1, pt2, color, thickness, cv2.LINE_AA)
    dist = int(np.hypot(pt2[0] - pt1[0], pt2[1] - pt1[1]))
    steps = max(dist // 3, 1)
    for i in range(steps + 1):
        t = i / steps
        x = int(pt1[0] + t * (pt2[0] - pt1[0]))
        y = int(pt1[1] + t * (pt2[1] - pt1[1]))
        cv2.circle(canvas, (x, y), thickness // 2, color, -1, cv2.LINE_AA)


def erase_at(canvas, center, radius, bg_color=(255, 255, 255)):
    """Paint a filled circle with canvas background color to erase."""
    if center:
        cv2.circle(canvas, center, radius, bg_color, -1)


def clear_canvas(canvas, bg_color=(255, 255, 255)):
    """Fill the entire canvas with background color."""
    canvas[:] = bg_color