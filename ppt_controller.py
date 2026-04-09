import pyautogui
import time

last_action = 0
delay = 1  # seconds

def next_slide():
    global last_action
    if time.time() - last_action > delay:
        pyautogui.press("right")
        last_action = time.time()

def prev_slide():
    global last_action
    if time.time() - last_action > delay:
        pyautogui.press("left")
        last_action = time.time()