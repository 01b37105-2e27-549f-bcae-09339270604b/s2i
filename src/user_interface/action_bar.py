from pygame import Surface, Rect, SRCALPHA
from collections.abc import Callable
from pygame.math import Vector2

from src.user_interface.button import Button, ButtonSettings
from src.user_interface.element import Element


class ActionBar(Element):
    """
    UI Element to display an action bar containing customisable Buttons.
    """
    
    def __init__(self,
        
        button_settings: ButtonSettings | None = None,
        buttons: tuple[Button, ...] | None = None,
        get_screen_width: Callable[[], int] | None = None,
        backgroud_color: tuple[int, int, int, int] = (243, 243, 243, 255),
        padding: int = 5
        
    ) -> None:
        
        super().__init__()
        
        self.backgroud_color: int = backgroud_color
        self.__get_screen_width: Callable[[], int] = get_screen_width if get_screen_width else lambda: 0
        buttons: tuple[Button] = buttons if buttons else tuple()
        
        self.height: int = 2 * padding + button_settings.height
        self.buttons_data: tuple[tuple[Button, Vector2]] = tuple(
            (
                # Button with settings set
                button.set_settings(button_settings if button_settings else ButtonSettings()),
                # Button position
                Vector2(sum(previous.width for previous in buttons[:index]) + padding * (index + 1), padding)
            )
            for index, button in enumerate(buttons)
        )
        self.technical_height: int = 2 * padding + max(button.max_height for button, _ in self.buttons_data)
    
    def render(self) -> Surface:
        
        current_width: int = self.__get_screen_width()
        surface: Surface = Surface((current_width, self.technical_height), SRCALPHA)
        surface.fill(self.backgroud_color, Rect(0, 0, current_width, self.height))
        
        for button, position in self.buttons_data:
            
            if button.visible:
            
                surface.blit(button.render(), position)
        
        return surface

    def handle_click(self, click_position: Vector2) -> bool:
        
        return any([
            button.handle_click(position, click_position)
            for button, position in self.buttons_data
            if button.visible
        ]) or (click_position.y <= self.height)
