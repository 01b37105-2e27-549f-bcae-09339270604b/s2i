from pygame import Surface, Rect, SRCALPHA
from pygame.math import Vector2
from pygame.font import Font

from collections.abc import Callable
from typing import NamedTuple

from src.user_interface.element import Element


class ButtonSettings(NamedTuple):
    """
    Named Tuple containing settings to apply to a Button or group of Button.
    """
    
    font: Font
    height: int = 20
    background_color: tuple[int, int, int, int] = (220, 220, 220, 255)
    text_color: tuple[int, int, int] = (10, 10, 10)


class Button(Element):
    """
    UI Element to display a button with callback on click.
    """
    
    def __init__(self, title: str = "", on_click: Callable | None = None) -> None:
        
        super().__init__()
        
        self.title: str = title
        self.on_click: Callable = on_click
        self.settings: ButtonSettings | None = None
        self.width: int = 9 * len(title)
        
    @property
    def max_height(self) -> int:
        
        return self.settings.height
    
    def set_settings(self, settings: ButtonSettings) -> "Button":
        
        self.settings = settings
        return self
    
    def set_visibility(self, is_visible: Callable[[], bool]) -> "Button":
        
        self._Element__is_visible = is_visible
        
        return self

    def render(self) -> Surface:
        
        if not self.settings: raise ValueError(f"BUTTON-{self.title}: ButtonSettings not set")

        surface = Surface((self.width, self.settings.height), SRCALPHA)
        surface.fill(self.settings.background_color)

        text_surface = self.settings.font.render(self.title, True, self.settings.text_color)
        text_rect = text_surface.get_rect(center=(self.width // 2, self.settings.height // 2))

        surface.blit(text_surface, text_rect)
        return surface
    
    def handle_click(self, origin: Vector2, click_position: Vector2) -> bool:
        
        if not self.settings: return False
        
        if Rect(origin, (self.width, self.settings.height)).collidepoint(click_position):
            
            if self.on_click: self.on_click()
            return True

        return False


class ButtonList(Button):
    """
    A Button that can expand to show a list of sub-buttons.
    """
    
    def __init__(self, title: str, buttons: dict[str, Callable], sub_menu_gap: int = 2) -> None:
        
        super().__init__(title)
        
        self.width: int = 9 * len(self.title + " ▾")
        self.padding: int = sub_menu_gap
        self.expanded: bool = False
        self.sub_buttons: tuple[Button] = tuple(
            Button(sub_title, callback) for sub_title, callback in buttons.items()
        )
        self.max_width: int = max(self.width, *(9 * len(button.title) for button in self.sub_buttons))
        
        for button in self.sub_buttons:
            
            button.width = self.max_width

    @property
    def max_height(self) -> int:
        
        return self.padding + (self.settings.height + self.padding) * (1 + len(self.sub_buttons))

    def set_settings(self, settings: ButtonSettings) -> "ButtonList":
        
        self.settings = settings
        
        for button in self.sub_buttons:
            
            button.set_settings(settings)
            
        return self

    def render(self) -> Surface:
        
        if not self.settings: raise ValueError(f"BUTTONLIST-{self.title}: ButtonSettings not set")

        total_height = (self.settings.height + self.padding) * (1 + (len(self.sub_buttons) if self.expanded else 0))
        surface = Surface((self.max_width, total_height), SRCALPHA)
        surface.fill(self.settings.background_color, Rect(0, 0, self.width, self.settings.height))
        surface.fill(self.settings.background_color, Rect(0, self.settings.height + self.padding, self.max_width, total_height))

        label = f"{self.title} {'▴' if self.expanded else '▾'}"
        text_surface = self.settings.font.render(label, True, self.settings.text_color)
        text_rect = text_surface.get_rect(center=(self.width // 2, self.settings.height // 2))
        surface.blit(text_surface, text_rect)

        if self.expanded:
            
            for index, button in enumerate(self.sub_buttons):
                
                button_y = self.padding + (self.settings.height + self.padding) * (index + 1)
                button_surface = button.render()

                if index not in (0, len(self.sub_buttons)):
                    separator_y = button_y - self.padding
                    surface.fill((180, 180, 180), Rect(0, separator_y, self.max_width, 1))

                surface.blit(button_surface, (0, button_y))

        return surface

    def handle_click(self, origin: Vector2, click_position: Vector2) -> bool:
        
        if not self.settings: return False

        if Rect(origin, (self.width, self.settings.height)).collidepoint(click_position):
            
            self.expanded = not self.expanded
            return True

        if self.expanded:
            
            for index, button in enumerate(self.sub_buttons):
                
                sub_origin = Vector2(origin.x, origin.y + (self.settings.height + self.padding) * (index + 1))
                
                if button.handle_click(sub_origin, click_position):
                    
                    return True

            self.expanded = False
        
        return False
