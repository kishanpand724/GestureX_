# ============================================================
# hand_tracker.py — MediaPipe hand detection wrapper
# ============================================================
import cv2
import mediapipe as mp


class HandTracker:
    """Wraps MediaPipe Hands for easy landmark access."""

    def __init__(self, max_hands=2, det_con=0.75, track_con=0.75):
        self._mp_hands = mp.solutions.hands
        self._hands = self._mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=det_con,
            min_tracking_confidence=track_con,
        )
        self._mp_draw = mp.solutions.drawing_utils
        self._results = None

    # ----------------------------------------------------------
    def process(self, frame):
        """Run detection. Call once per frame BEFORE get_hands()."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        self._results = self._hands.process(rgb)

    # ----------------------------------------------------------
    def get_hands(self, frame, draw_landmarks=False):
        """
        Return a list of dicts:
            { "lm": [(id, x, y), ...],   # 21 landmarks in px
              "raw_label": str }          # MediaPipe label (pre-flip swap)
        """
        hands = []
        if not self._results or not self._results.multi_hand_landmarks:
            return hands

        h, w, _ = frame.shape
        for idx, hand_lm in enumerate(self._results.multi_hand_landmarks):
            lm_list = []
            for lm_id, lm in enumerate(hand_lm.landmark):
                px, py = int(lm.x * w), int(lm.y * h)
                lm_list.append((lm_id, px, py))

            label = "Unknown"
            if self._results.multi_handedness:
                label = self._results.multi_handedness[idx].classification[0].label

            hands.append({"lm": lm_list, "raw_label": label})

            if draw_landmarks:
                self._mp_draw.draw_landmarks(
                    frame, hand_lm, self._mp_hands.HAND_CONNECTIONS
                )
        return hands

    # ----------------------------------------------------------
    def draw_landmarks_manual(self, frame, color=(0, 255, 0), 
                              connection_color=(200, 100, 0),
                              radius=4):
        """
        Manually draw all 21 hand landmarks + connections.
        Useful for custom styling.
        """
        if not self._results or not self._results.multi_hand_landmarks:
            return

        # Hand skeleton connections (MediaPipe standard)
        HAND_CONNECTIONS = [
            (0, 1), (1, 2), (2, 3), (3, 4),           # Thumb
            (5, 6), (6, 7), (7, 8),                   # Index
            (9, 10), (10, 11), (11, 12),              # Middle
            (13, 14), (14, 15), (15, 16),             # Ring
            (17, 18), (18, 19), (19, 20),             # Pinky
            (0, 5), (5, 9), (9, 13), (13, 17), (0, 17)  # Palm
        ]

        h, w, _ = frame.shape
        for hand_lm in self._results.multi_hand_landmarks:
            landmarks = []
            for lm in hand_lm.landmark:
                px, py = int(lm.x * w), int(lm.y * h)
                landmarks.append((px, py))

            # Draw connections (lines)
            for start_idx, end_idx in HAND_CONNECTIONS:
                if start_idx < len(landmarks) and end_idx < len(landmarks):
                    pt1 = landmarks[start_idx]
                    pt2 = landmarks[end_idx]
                    cv2.line(frame, pt1, pt2, connection_color, 2)

            # Draw landmarks (circles)
            for i, pt in enumerate(landmarks):
                cv2.circle(frame, pt, radius, color, -1)
                # Optional: Draw landmark ID
                cv2.putText(frame, str(i), (pt[0] + 5, pt[1] - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.35, color, 1)