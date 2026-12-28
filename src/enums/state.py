from enum import IntEnum


class State(IntEnum):
    
    OBSERVING = 0
    MOVING    = 1
    ERASING   = 2
    EDITING   = 3
    MODIFYING = 4
    ANALYZING = 5
