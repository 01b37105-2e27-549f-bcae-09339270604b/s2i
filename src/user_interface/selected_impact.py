from pygame import Surface, SRCALPHA, Rect
from pygame.draw import ellipse, rect, line
from pygame.transform import rotate
from pygame.math import Vector2

from collections.abc import Callable

from src.user_interface.element import Element
from src.objects import Impact
from config import ROTATION_HANDLE_OFFSET


class SelectedImpact(Element):
    """
    UI element that visually represents the currently selected Impact as an ellipse on the screen.
    """

    def __init__(self,
                 
        get_selected_impact: Callable[[], Impact | None],
        camera_to_screen: Callable[[Vector2], Vector2],
        get_zoom: Callable[[], float]
        
    ) -> None:

        self.get_selected_impact: Callable[[], Impact | None] = get_selected_impact
        self.camera_to_screen: Callable[[Vector2], Vector2] = camera_to_screen
        self.get_zoom: Callable[[], float] = get_zoom
        
        self.handle_size: int = 6
        self.rotation_handle_distance: int = ROTATION_HANDLE_OFFSET
        self.last_render: Surface = None
        
        super().__init__(
            is_visible=lambda: self.get_selected_impact() is not None
        )
    
    @property
    def position(self) -> Vector2:

        impact = self.get_selected_impact()
                
        if not impact:
            
            return Vector2(0, 0)

        zoom: float = self.get_zoom()
        
        offset: Vector2 = Vector2(
            round((impact.radii.x + self.handle_size // 2) * zoom),
            round((impact.radii.y + self.rotation_handle_distance + self.handle_size // 2) * zoom)
        )

        return self.camera_to_screen(impact.center_position) - self.last_render.get_rect().center

    def render(self) -> Surface:
        """
        Renders the selected impact as a rotated ellipse on a transparent surface,
        with surrounding resizing handles and a rotation handle.
        """
        
        impact: Impact = self.get_selected_impact()
        zoom: float = self.get_zoom()
        
        rotation_offset: int = round(self.rotation_handle_distance * zoom)
        handle_size: int = round(self.handle_size * zoom - zoom ** 2 / 2)
        half_handle_size: int = handle_size // 2
        ellipse_thickness: int = max(1, round(impact.thickness * zoom))
        
        size: Vector2 = impact.radii * 2 * zoom + Vector2(handle_size, handle_size + 2 * rotation_offset)

        final_surface: Surface = Surface(size, SRCALPHA)

        impact_rect: Rect = Rect(
            half_handle_size,
            rotation_offset + half_handle_size,
            size.x - handle_size,
            size.y - 2 * rotation_offset - handle_size)
        
        # Draws Impact delimitations
        ellipse(final_surface, (0, 0, 0, 100), impact_rect, ellipse_thickness)
        rect(final_surface, (255, 255, 255, 150), impact_rect, 2)

        handle_positions = (
            Rect(
                x - half_handle_size,
                y - half_handle_size,
                handle_size,
                handle_size
            )
            for x, y in (
                # Corners
                impact_rect.topleft, impact_rect.topright,
                impact_rect.bottomleft, impact_rect.bottomright,
                # Sides
                (impact_rect.centerx, impact_rect.top),
                (impact_rect.centerx, impact_rect.bottom),
                (impact_rect.left, impact_rect.centery),
                (impact_rect.right, impact_rect.centery),
            )
        )

        # Draws resize handles
        for position in handle_positions:
            
            ellipse(final_surface, (255, 255, 255), position)

        # Draws rotation handle
        top_middle: Vector2 = Vector2(impact_rect.centerx, impact_rect.top)
        rotation_handle_pos = top_middle - Vector2(0, rotation_offset)

        # Line from top-middle of ellipse to rotation handle
        line(final_surface, (255, 255, 255), top_middle, rotation_handle_pos, 2)

        # Draw circular rotation handle
        ellipse(
            final_surface,
            (255, 255, 255),
            Rect(
                rotation_handle_pos.x - half_handle_size,
                rotation_handle_pos.y - half_handle_size,
                handle_size,
                handle_size
            )
        )

        # Rotate the full surface around the center of the ellipse
        self.last_render = rotate(final_surface, -impact.rotation)
        
        return self.last_render
