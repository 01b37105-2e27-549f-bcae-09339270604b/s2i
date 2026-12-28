from enum import Flag, auto


class DragMode(Flag):
    
    NONE   = 0
    LEFT   = auto()
    RIGHT  = auto()
    TOP    = auto()
    BOTTOM = auto()
    ROTATE = auto()
