from pygame import Surface, SRCALPHA

from pygame.math import Vector2
from pygame.font import SysFont
from pygame.display import flip as display_flip
from pygame.display import set_caption as set_display_caption

from tkinter import Tk, PhotoImage, Label, Frame, Button, LEFT
from collections.abc import Callable

from src.user_interface.element import Element


class UserInterface:
    """
    Wrapper class for managing and delegating interactions between multiple UI elements.
    """
    
    def __init__(self, save_impacts: Callable[[], []]) -> None:
        
        self.elements: tuple[Element] | None = None
        self.save_impacts: Callable[[], []] = save_impacts
        
        # List of UI toggles
        self.toggles = {
            'scale': False,
            'depth': False,
            'peek': False,
            'data': False,
            'ruler': False,
            'color': True
        }
    
    def load(self, *args: Element) -> None:
        """
        Sets the elements of the UI.
        """
        
        self.elements = args

    def render(self, screen: Surface) -> None:
        """
        Renders and blits visible UI elements on a given surface.
        """
        
        for element in self.elements:
            
            if element.visible:
            
                screen.blit(element.render(), element.position)
    
    def handle_click(self, click_position: tuple[int, int]) -> bool:
        """
        Checks whether any UI element has been clicked and triggers its corresponding response.
        Returns True if a UI element handled the click, False otherwise.
        """
        
        return any([element.handle_click(Vector2(click_position)) for element in self.elements])

    def toggle(self, toggle: str) -> None:
        """
        Toggles a given UI toggle.
        """
        
        if toggle in self.toggles:
            
            self.toggles[toggle] = not self.toggles[toggle]

    def loading_screen(self, screen: Surface, title: str, text: str) -> None:
        """
        Displays a semi-transparent loading overlay with a centered message on a given surface.
        """
        
        set_display_caption(f"Surface Impact Identification - {title}")
        
        loading_screen = Surface(screen.get_size(), SRCALPHA)
        message = SysFont("consolas", 30).render(text, True, (255,255,255))
        loading_screen.fill((0, 0, 0, 170))
        loading_screen.blit(message, message.get_rect(center=loading_screen.get_rect().center))
        screen.blit(loading_screen, (0, 0))
        
        display_flip()

    def confirm_quit(self) -> bool:
        
        result = {"value": "cancel"}

        def on_quit():
            result["value"] = "quit"
            dialog.destroy()
        
        def on_savequit():
            result["value"] = "savequit"
            self.save_impacts()
            dialog.destroy()

        dialog = Tk()
        
        window_width = 420
        window_height = 120
        screen_width = dialog.winfo_screenwidth()
        screen_height = dialog.winfo_screenheight()
        x = (screen_width // 2) - (window_width // 2)
        y = (screen_height // 2) - (window_height // 2)
        dialog.geometry(f"{window_width}x{window_height}+{x}+{y}")
        dialog.title("Quitter sans sauvegarder ?")
        dialog.iconphoto(False, PhotoImage(file='favicon.png'))
        dialog.resizable(False, False)
        
        Label(dialog, text="Des modifications non sauvegardées existent.\nVoulez-vous vraiment quitter ?").pack(pady=10)
        
        btn_frame = Frame(dialog)
        btn_frame.pack(pady=5)
        
        Button(btn_frame, text="Quitter", width=7, command=on_quit).pack(side=LEFT, padx=5)
        Button(btn_frame, text="Sauvegarder et quiter", width=16, command=on_savequit).pack(side=LEFT, padx=5)
        Button(btn_frame, text="Annuler", width=10, command=dialog.destroy).pack(side=LEFT, padx=5)
        
        dialog.mainloop()
        
        return result["value"] == "cancel"
