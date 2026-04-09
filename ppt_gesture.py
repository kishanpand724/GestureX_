def get_gesture(fingers):
    # fingers = [thumb, index, middle, ring, pinky]

    if fingers == [0,1,1,0,0]:
        return "next"      # two fingers

    elif fingers == [0,0,0,0,0]:
        return "prev"      # fist

    elif fingers == [0,1,0,0,0]:
        return "pointer"   # index finger

    else:
        return "none"