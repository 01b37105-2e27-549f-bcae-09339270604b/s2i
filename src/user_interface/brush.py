from pygame import Surface, SRCALPHA
from pygame.mouse import get_pos
from pygame.draw import circle
from collections.abc import Callable

from src.user_interface.element import Element
from src.enums import State


class Brush(Element):
    """
    UI Element that displays a brush around the cursor.
    """
    
    def __init__(self,
        
        get_action_radius: Callable[[], int],
        get_state: Callable[[], State],
    
    ) -> None:
        
        super().__init__(
            position=lambda: (get_pos()[0] - int(get_action_radius()), get_pos()[1] - int(get_action_radius())),
            is_visible=lambda: get_state() not in (State.EDITING, State.MOVING, State.MODIFYING)
        )
        
        self.__get_action_radius: Callable[[], int] = get_action_radius
        self.__get_state: Callable[[], State] = get_state
        
    def render(self) -> Surface:
        
        radius_px: int = self.__get_action_radius()
        surface: Surface = Surface((radius_px * 2, radius_px * 2), SRCALPHA)
        color: tuple[int, int, int, int] = (200, 50, 50, 180) if self.__get_state() == State.ERASING else (200, 200, 200, 150)
        circle(surface, color, (radius_px, radius_px), radius_px, width=3)

        return surface
