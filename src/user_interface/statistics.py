from typing import NamedTuple
from collections.abc import Callable
from pygame.font import SysFont, Font
from pygame import Surface, SRCALPHA

from src.user_interface.element import Element


class Statistic(NamedTuple):
    
    text: str = ""
    compute: Callable | None = None


class StatisticsPannel(Element):
    
    def __init__(self,
                 
        statistics: tuple[Statistic, ...],
        is_toggled: Callable | None = None,
        position: tuple[int, int] = (5, 33),
        backgroud_color: tuple[int, int, int, int] = (50, 50, 50, 150),
        text_color: tuple[int, int, int] = (255, 255, 255),
        padding: int = 5,
        font: Font | None = None
        
    ) -> None:
        
        super().__init__(position, is_toggled)
        
        self.statistics: tuple[Statistic] = statistics
        self.backgroud_color: tuple[int, int, int, int] = backgroud_color
        self.text_color: tuple[int, int, int, int] = text_color
        self.padding: int = padding
        self.font: Font = font if font else SysFont("consolas", 18)
        
        self.height: int = len(statistics) * (self.font.get_height() + padding) + padding
        self.width: int = 0
    
    def render(self) -> Surface:
        
        statistic_surfaces: tuple[Surface] = self.__render_statistics()
        self.width = 2 * self.padding + max([surface.get_width() for surface in statistic_surfaces])
        
        surface: Surface = Surface((self.width, self.height), SRCALPHA)
        surface.fill(self.backgroud_color)
        
        for index, statistic in enumerate(statistic_surfaces):
            
            position = (self.padding, index * (self.font.get_height() + self.padding) + self.padding)
            surface.blit(statistic, position)
        
        return surface

    def handle_click(self, click_position: tuple[int, int]) -> bool:
        
        cx, cy = click_position
        sx, sy = self.position
        return (sx <= cx <= sx + self.width) and (sy <= cy <= sy + self.height)
    
    def __render_statistics(self) -> tuple[Surface]:
        
        return tuple(
            self.font.render(statistic.text.format(statistic.compute()), True, self.text_color)
            for statistic in self.statistics
        )
