from pygame.math import Vector2
from src.enums import Zoom


class Camera:
    """
    Handles coordinate transformations to support dragging and zooming in a 2D space.
    """

    def __init__(self, min_zoom: float = 0.01, max_zoom: float = 4.5) -> None:
        
        self.min_zoom: float = min_zoom
        self.max_zoom: float = max_zoom
        self.zoom: float = 0.7

        self.dragging: bool = False
        self.drag_start_pos: Vector2 = Vector2(0, 0)
        self.offset: Vector2 = Vector2(0, 0)
        self.offset_start: Vector2 = Vector2(0, 0)

    @property
    def negative_offset(self) -> Vector2:
        
        return -self.offset

    def start_drag(self, mouse_position: Vector2) -> None:
        
        self.dragging = True
        self.drag_start_pos = mouse_position
        self.offset_start = self.offset.copy()

    def drag(self, mouse_position: Vector2) -> None:
        
        if self.dragging:
            
            self.offset = self.offset_start - mouse_position + self.drag_start_pos

    def stop_drag(self) -> None:
        
        self.dragging = False

    def zoom_at(self, mouse_position: Vector2, zoom_direction: Zoom, zoom_step: float = 1.05) -> None:
        
        old_zoom = self.zoom

        match zoom_direction:
            
            case Zoom.IN:
                
                self.zoom = min(self.max_zoom, self.zoom * zoom_step)
                
            case Zoom.OUT:
                
                self.zoom = max(self.min_zoom, self.zoom / zoom_step)

        scale = self.zoom / old_zoom
        
        self.offset = (mouse_position + self.offset) * scale - mouse_position

    def array_to_screen(self, array_position: Vector2) -> Vector2:
        
        screen_position = array_position * self.zoom - self.offset
        return Vector2(round(screen_position.x), round(screen_position.y))

    def screen_to_array(self, screen_position: Vector2) -> Vector2:
        
        array_position = (screen_position + self.offset) / self.zoom
        return Vector2(round(array_position.x), round(array_position.y))
