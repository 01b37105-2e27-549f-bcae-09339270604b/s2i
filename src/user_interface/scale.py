from pygame import Surface, SRCALPHA, Rect
from pygame.font import Font, SysFont
from pygame.draw import line, rect
from pygame.math import Vector2

from collections.abc import Callable
from matplotlib.cm import get_cmap

from src.user_interface.element import Element
from src.objects import SampleManager


class Scale(Element):
    
    def __init__(self,
        
        samples: SampleManager,
        is_toggled: Callable[[], bool] | None = None,
        is_colored: Callable[[], bool] | None = None,
        position: tuple[int, int] | Callable[[], tuple[int, int]] = (5, 33),
        backgroud_color: tuple[int, int, int, int] = (50, 50, 50, 150),
        text_color: tuple[int, int, int] = (255, 255, 255),
        padding: int = 5,
        font: Font | None = None
    
    ) -> None:
        
        super().__init__(position, is_toggled)
        
        self.__samples: SampleManager = samples
        
        self.is_colored = is_colored if is_colored else lambda: True
        self.backgroud_color: tuple[int, int, int, int] = backgroud_color
        self.text_color: tuple[int, int, int, int] = text_color
        self.padding: int = padding
        self.font: Font = font if font else SysFont("consolas", 12)
        
        self.width: int = 256
        self.height: int = 20
        self.rectangle_width: int = 4
        self.color_scale = self.get_scale('jet')
        self.gray_scale = self.get_scale('binary')
        
        self.cache: dict[tuple[bool, int], Surface] = {}

    def render(self) -> Surface:
        
        colored = self.is_colored()
        state = (colored, self.__samples.current_sample_index)
        
        if state in self.cache:
            
            return self.cache[state]
        
        surface: Surface = Surface((2 * self.padding + self.width, 5 * self.padding + self.height), SRCALPHA)
        surface.fill(self.backgroud_color)
        surface.blits((
            (
                self.color_scale if colored else self.gray_scale,
                Rect(self.padding, self.padding, self.padding + self.width, self.padding + self.height)
            ),
            (
                self.font.render(f"{self.__samples.abs_height_min:.2f} μm <{'-'*15}> {self.__samples.abs_height_max:.2f} μm", True, self.text_color),
                (self.padding, 2 * self.padding + self.height + 2)
            ),
        ))
        
        normalized_min = (self.__samples.height_min - self.__samples.abs_height_min) / (self.__samples.abs_height_max - self.__samples.abs_height_min)
        normalized_max = (self.__samples.height_max - self.__samples.abs_height_min) / (self.__samples.abs_height_max - self.__samples.abs_height_min)
        normalized_zero = -self.__samples.abs_height_min / (self.__samples.abs_height_max - self.__samples.abs_height_min)
        min_x = self.padding + int(normalized_min * (self.width - 1))
        max_x = self.padding + int(normalized_max * (self.width - 1))
        zero_x = self.padding + int(normalized_zero * (self.width - 1))
        line(surface, (0, 0, 0), (min_x, self.padding), (min_x, self.padding + self.height - 1))
        line(surface, (0, 0, 0), (max_x, self.padding), (max_x, self.padding + self.height - 1))
        highlight_rect = Rect(zero_x - self.rectangle_width // 2, self.padding, self.rectangle_width, self.height)
        rect(surface, (0, 0, 0), highlight_rect, 1)
        
        self.cache[state] = surface
        
        return surface

    def handle_click(self, click_position: Vector2) -> bool:
        
        cx, cy = click_position
        sx, sy = self.position
        return (sx <= cx <= sx + self.width) and (sy <= cy <= sy + self.height)

    def get_scale(self, map: str) -> Surface:
        
        surface = Surface((self.width, self.height), SRCALPHA)
        colormap = get_cmap(map)

        abs_min = self.__samples.abs_height_min
        abs_max = self.__samples.abs_height_max

        for x in range(self.width):
            height_value = abs_min + (x / (self.width - 1)) * (abs_max - abs_min)
            norm_value = self.__samples.normalize(height_value)
            color = tuple(int(c * 255) for c in colormap(norm_value)[:3])
            line(surface, color, (x, 0), (x, self.height - 1))

        return surface
