# ============================================================
# shapes.py — Shape preview (on frame) & commit (on canvas)
# ============================================================
import cv2
import math


def _circle_from_corners(pt1, pt2):
    """Return (center, radius) treating pt1->pt2 as bounding box diagonal."""
    cx = (pt1[0] + pt2[0]) // 2
    cy = (pt1[1] + pt2[1]) // 2
    r = int(math.hypot(pt2[0] - pt1[0], pt2[1] - pt1[1]) / 2)
    return (cx, cy), max(r, 1)


def preview(frame, shape, pt1, pt2, color, thickness=2):
    """Draw shape preview on the FRAME (temporary, not saved)."""
    if pt1 is None or pt2 is None:
        return
    if shape == "Line":
        cv2.line(frame, pt1, pt2, color, thickness, cv2.LINE_AA)
    elif shape == "Rect":
        cv2.rectangle(frame, pt1, pt2, color, thickness)
    elif shape == "Circle":
        c, r = _circle_from_corners(pt1, pt2)
        cv2.circle(frame, c, r, color, thickness)


def commit(canvas, shape, pt1, pt2, color, thickness=2):
    """Draw shape permanently on the CANVAS."""
    if pt1 is None or pt2 is None:
        return
    if shape == "Line":
        cv2.line(canvas, pt1, pt2, color, thickness, cv2.LINE_AA)
    elif shape == "Rect":
        cv2.rectangle(canvas, pt1, pt2, color, thickness)
    elif shape == "Circle":
        c, r = _circle_from_corners(pt1, pt2)
        cv2.circle(canvas, c, r, color, thickness)