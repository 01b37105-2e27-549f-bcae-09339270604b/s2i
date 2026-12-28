from collections.abc import Callable
from pygame.surface import Surface
from pygame.math import Vector2


class Element:
    """
    UI Element for PyGame
    """
    
    def __init__(self,
        
        position: Vector2 | Callable[[], Vector2] = Vector2(0, 0),
        is_visible: Callable[[], bool] | None = None,
    
    ) -> None:
        
        self.__position: Vector2 | Callable[[], Vector2] = position
        self.__is_visible: Callable[[], bool] = is_visible if is_visible else lambda: True
    
    @property
    def visible(self) -> bool:
        
        return self.__is_visible()

    @property
    def position(self) -> Vector2:
        
        return self.__position if isinstance(self.__position, (Vector2, tuple)) else self.__position()

    def render(self) -> Surface:
        
        return None

    def handle_click(self, click_position: Vector2) -> bool:
        
        return False
