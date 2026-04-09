import cv2
import time
import numpy as np
from hand_tracker import HandTracker
from ppt_gesture import get_gesture
import ppt_controller as pc

cap = cv2.VideoCapture(0)
tracker = HandTracker()

hold_start = None
hold_time = 1  # seconds
current_gesture = None

screen_w, screen_h = 1920, 1080  # adjust if needed

while True:
    success, frame = cap.read()
    frame = cv2.flip(frame, 1)

    hands, frame = tracker.findHands(frame)

    if hands:
        lmList = hands[0]
        fingers = tracker.fingersUp(lmList)
        gesture = get_gesture(fingers)

        # -------- HOLD DETECTION --------
        if gesture in ["next", "prev"]:
            if current_gesture != gesture:
                hold_start = time.time()
                current_gesture = gesture

            elapsed = time.time() - hold_start

            # Show counter
            cv2.putText(frame, f"HOLD: {round(elapsed,1)}s",
                        (10,100), cv2.FONT_HERSHEY_SIMPLEX,
                        1, (0,255,255), 2)

            if elapsed > hold_time:
                if gesture == "next":
                    pc.next_slide()
                elif gesture == "prev":
                    pc.prev_slide()

                hold_start = None
                current_gesture = None

        else:
            hold_start = None
            current_gesture = None

            # -------- LASER POINTER --------
            if gesture == "pointer":
                x, y = lmList[8]  # index finger tip

                screen_x = np.interp(x, [0,640], [0,screen_w])
                screen_y = np.interp(y, [0,480], [0,screen_h])

                import pyautogui
                pyautogui.moveTo(screen_x, screen_y)

                # Laser effect
                cv2.circle(frame, (x, y), 15, (0,0,255), cv2.FILLED)
                cv2.circle(frame, (x, y), 25, (0,0,255), 2)

    # -------- UI --------
    cv2.putText(frame, "PPT CONTROL MODE",
                (10,50), cv2.FONT_HERSHEY_SIMPLEX,
                1, (0,255,0), 2)

    cv2.imshow("PPT Control", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()