def get_gesture(fingers):
    # fingers = [thumb, index, middle, ring, pinky]

    if fingers == [0,1,1,0,0]:
        return "next"     

    elif fingers == [0,0,0,0,0]:
        return "prev"     

    elif fingers == [0,1,0,0,0]:
        return "pointer"   

    else:
        return "none"
