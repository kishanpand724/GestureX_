import cv2
import mediapipe as mp

class HandTracker:
    def __init__(self):
        self.mpHands = mp.solutions.hands
        self.hands = self.mpHands.Hands(max_num_hands=1)
        self.mpDraw = mp.solutions.drawing_utils

    def findHands(self, img):
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        results = self.hands.process(imgRGB)

        hands = []

        if results.multi_hand_landmarks:
            for handLms in results.multi_hand_landmarks:
                lmList = []
                for id, lm in enumerate(handLms.landmark):
                    h, w, _ = img.shape
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    lmList.append((cx, cy))

                hands.append(lmList)
                self.mpDraw.draw_landmarks(img, handLms, self.mpHands.HAND_CONNECTIONS)

        return hands, img

    def fingersUp(self, lmList):
        fingers = []

        # Thumb
        fingers.append(1 if lmList[4][0] > lmList[3][0] else 0)

        # Fingers
        tips = [8,12,16,20]
        for tip in tips:
            fingers.append(1 if lmList[tip][1] < lmList[tip-2][1] else 0)

        return fingers