# ============================================================
# ui.py — On-screen toolbar with ICONS + colour palette
# ============================================================
import cv2
import os
import numpy as np
from config import (COLORS, TOOLS, TOOLBAR_W, COLORBAR_H, BTN_MARGIN,
                    ICON_DIR, ICON_FILES, ICON_SIZE)


def load_icon(filename, size):
    """
    Load a PNG icon, resize it, and handle transparency.
    Returns (icon_bgr, icon_mask) or (None, None) if failed.
    """
    path = os.path.join(ICON_DIR, filename)
    if not os.path.exists(path):
        print(f"[WARNING] Icon not found: {path}")
        return None, None

    # Load with alpha channel
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        print(f"[WARNING] Cannot read icon: {path}")
        return None, None

    # Resize
    img = cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)

    if img.shape[2] == 4:
        # Has alpha channel → split into BGR + mask
        bgr   = img[:, :, :3]
        alpha = img[:, :, 3]
        # Create binary mask from alpha
        _, mask = cv2.threshold(alpha, 128, 255, cv2.THRESH_BINARY)
        return bgr, mask
    else:
        # No alpha → use as-is, mask = non-white pixels
        grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(grey, 240, 255, cv2.THRESH_BINARY_INV)
        return img, mask


def overlay_icon(img, icon_bgr, icon_mask, x, y):
    """
    Paste an icon onto img at position (x, y).
    Uses mask for transparency.
    """
    if icon_bgr is None or icon_mask is None:
        return

    h, w = icon_bgr.shape[:2]
    ih, iw = img.shape[:2]

    # Boundary checks
    if x < 0 or y < 0 or x + w > iw or y + h > ih:
        return

    roi = img[y:y+h, x:x+w]
    mask_inv = cv2.bitwise_not(icon_mask)

    # Background (where icon is transparent)
    bg = cv2.bitwise_and(roi, roi, mask=mask_inv)
    # Foreground (the icon itself)
    fg = cv2.bitwise_and(icon_bgr, icon_bgr, mask=icon_mask)

    img[y:y+h, x:x+w] = cv2.add(bg, fg)


class Button:
    def __init__(self, x, y, w, h, label,
                 bg=(60, 60, 60), fg=(255, 255, 255),
                 active_bg=(0, 180, 0),
                 icon_bgr=None, icon_mask=None):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.label     = label
        self.bg        = bg
        self.fg        = fg
        self.active_bg = active_bg
        self.active    = False
        self.icon_bgr  = icon_bgr
        self.icon_mask = icon_mask

    def draw(self, img):
        col = self.active_bg if self.active else self.bg

        # Button background
        cv2.rectangle(img, (self.x, self.y),
                      (self.x + self.w, self.y + self.h), col, -1)

        # Button border
        border_col = (255, 255, 255) if self.active else (120, 120, 120)
        thickness  = 2 if self.active else 1
        cv2.rectangle(img, (self.x, self.y),
                      (self.x + self.w, self.y + self.h),
                      border_col, thickness)

        # Draw icon if available
        if self.icon_bgr is not None and self.icon_mask is not None:
            icon_h, icon_w = self.icon_bgr.shape[:2]
            ix = self.x + (self.w - icon_w) // 2
            iy = self.y + (self.h - icon_h) // 2
            overlay_icon(img, self.icon_bgr, self.icon_mask, ix, iy)
        elif self.label:
            # Fallback: draw text if no icon
            ts = cv2.getTextSize(self.label,
                                 cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)[0]
            tx = self.x + (self.w - ts[0]) // 2
            ty = self.y + (self.h + ts[1]) // 2
            cv2.putText(img, self.label, (tx, ty),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, self.fg, 1)

    def hit(self, x, y):
        return (self.x <= x <= self.x + self.w and
                self.y <= y <= self.y + self.h)


# ==============================================================
class UI:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.tool       = "Pen"
        self.color_name = "Blue"
        self.color      = COLORS["Blue"]

        # --- Load all icons ---
        self.icons = {}
        print("\n📂 Loading icons...")
        for tool_name, filename in ICON_FILES.items():
            bgr, mask = load_icon(filename, ICON_SIZE)
            if bgr is not None:
                self.icons[tool_name] = (bgr, mask)
                print(f"   ✅ {tool_name} → {filename}")
            else:
                self.icons[tool_name] = (None, None)
                print(f"   ❌ {tool_name} → {filename} (missing, using text)")
        print()

        # --- Build tool buttons (left column) ---
        self.tool_btns = []
        bw = TOOLBAR_W - 2 * BTN_MARGIN
        bh = 52                       # slightly taller for icons
        sy = COLORBAR_H + 15

        for i, t in enumerate(TOOLS):
            bg = (0, 0, 120) if t == "Clear" else (55, 55, 55)
            active_bg = (0, 160, 0)

            icon_bgr, icon_mask = self.icons.get(t, (None, None))

            b = Button(BTN_MARGIN, sy + i * (bh + BTN_MARGIN),
                       bw, bh, t, bg=bg, active_bg=active_bg,
                       icon_bgr=icon_bgr, icon_mask=icon_mask)

            if t == "Pen":
                b.active = True
            self.tool_btns.append(b)

        # --- Build colour swatches (top row) ---
        self.color_btns = []
        cs = 38
        sx = TOOLBAR_W + 15
        for i, (name, col) in enumerate(COLORS.items()):
            b = Button(sx + i * (cs + BTN_MARGIN), BTN_MARGIN + 5,
                       cs, cs, "", bg=col, active_bg=col)
            if name == self.color_name:
                b.active = True
            self.color_btns.append(b)

    # ----------------------------------------------------------
    def render(self, img):
        """Draw toolbar + colour bar onto img (in-place)."""
        # Toolbar background
        cv2.rectangle(img, (0, 0), (TOOLBAR_W, self.H), (40, 40, 40), -1)
        # Color bar background
        cv2.rectangle(img, (TOOLBAR_W, 0), (self.W, COLORBAR_H),
                      (40, 40, 40), -1)

        # Draw tool buttons
        for b in self.tool_btns:
            b.draw(img)

        # Draw tool name below each button (small label)
        for b in self.tool_btns:
            if b.icon_bgr is not None:
                ts = cv2.getTextSize(b.label,
                                     cv2.FONT_HERSHEY_SIMPLEX, 0.28, 1)[0]
                tx = b.x + (b.w - ts[0]) // 2
                ty = b.y + b.h - 3
                cv2.putText(img, b.label, (tx, ty),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.28,
                            (180, 180, 180), 1)

        # Draw colour swatches
        names = list(COLORS.keys())
        for i, b in enumerate(self.color_btns):
            b.draw(img)
            # Highlight selected colour
            if i < len(names) and names[i] == self.color_name:
                cv2.rectangle(img,
                              (b.x - 3, b.y - 3),
                              (b.x + b.w + 3, b.y + b.h + 3),
                              (255, 255, 255), 3)

        # Status bar at bottom
        cv2.rectangle(img, (0, self.H - 35), (self.W, self.H),
                      (40, 40, 40), -1)
        txt = f"Tool: {self.tool}  |  Colour: {self.color_name}"
        cv2.putText(img, txt, (TOOLBAR_W + 8, self.H - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.50, (200, 200, 200), 1)

    # ----------------------------------------------------------
    def check_click(self, x, y):
        """Test if (x,y) hits a button."""
        for b in self.tool_btns:
            if b.hit(x, y):
                for bb in self.tool_btns:
                    bb.active = False
                b.active = True
                self.tool = b.label
                return ("tool", b.label)

        names = list(COLORS.keys())
        for i, b in enumerate(self.color_btns):
            if b.hit(x, y):
                for bb in self.color_btns:
                    bb.active = False
                b.active = True
                self.color_name = names[i]
                self.color      = COLORS[names[i]]
                return ("color", names[i])
        return None

    # ----------------------------------------------------------
    def in_ui(self, x, y):
        """True when the point is over toolbar or colour-bar."""
        return x < TOOLBAR_W or y < COLORBAR_H