from pygame import Surface, Rect, SRCALPHA
from pygame.draw import line
from pygame.font import SysFont
from collections.abc import Callable

from src.user_interface.element import Element
from src.objects import Camera, Sample


class Ruler(Element):
    
    def __init__(self,
        
        camera: Camera,
        get_current_sample: Callable[[], Sample],
        get_screen_size: Callable[[], tuple[int, int]],
        is_toggled: Callable[[], bool],
        spacing: int = 100
        
    ) -> None:

        super().__init__(is_visible=is_toggled)

        self.spacing = spacing
        self.font = SysFont("consolas", 12)
        
        self.__camera: Camera = camera
        self.__get_current_sample: Callable[[], Sample] = get_current_sample
        self.__get_screen_size: Callable[[], tuple[int, int]] = get_screen_size
        
    def render(self) -> Surface:
        screen_width, screen_height = self.__get_screen_size()
        surface = Surface((screen_width, screen_height), SRCALPHA)
        surface.fill((0, 0, 0, 0))

        zoom = self.__camera.zoom
        offset_x, offset_y = self.__camera.offset

        sample = self.__get_current_sample()
        sample_width, sample_height = sample.image_width, sample.image_height

        # === Vertical ruler on left edge ===
        ruler_x = 35

        world_y_start = max(0, offset_y / zoom)
        world_y_end = min(sample_height, (offset_y + screen_height) / zoom)  # clamp max to sample height

        start_tick = int(world_y_start // self.spacing * self.spacing)
        end_tick = int(world_y_end // self.spacing * self.spacing) + self.spacing

        for y_world in range(start_tick, end_tick, self.spacing):
            screen_y = int(y_world * zoom - offset_y)
            if 0 <= screen_y <= screen_height:
                line(surface, (0, 0, 0), (ruler_x, screen_y), (ruler_x + 10, screen_y), 1)
                mm_value = y_world * 0.0025
                label = f"{int(mm_value) if mm_value.is_integer() else round(mm_value, 1)}"  # 1 decimal
                text_surface = self.font.render(label, True, (0, 0, 0))
                padding = 4
                text_pos_x = ruler_x - text_surface.get_width() - padding
                if text_pos_x < 0:
                    text_pos_x = 0
                surface.blit(text_surface, (text_pos_x, screen_y - 6))

        # === Horizontal ruler on bottom edge ===
        ruler_y = screen_height - 27
        h_spacing = self.spacing * 2

        world_x_start = max(0, offset_x / zoom)
        world_x_end = min(sample_width, (offset_x + screen_width) / zoom)  # clamp max to sample width

        start_tick = int(world_x_start // h_spacing * h_spacing)
        end_tick = int(world_x_end // h_spacing * h_spacing) + h_spacing

        for x_world in range(start_tick, end_tick, h_spacing):
            screen_x = int(x_world * zoom - offset_x)
            if 0 <= screen_x <= screen_width:
                line(surface, (0, 0, 0), (screen_x, ruler_y), (screen_x, ruler_y - 10), 1)
                mm_value = x_world * 0.0025
                label = f"{int(mm_value) if mm_value.is_integer() else round(mm_value, 1)}"  # 1 decimal
                text_surface = self.font.render(label, True, (0, 0, 0))
                text_pos_y = ruler_y + 10
                surface.blit(text_surface, (screen_x - text_surface.get_width() // 2, text_pos_y))

        return surface
