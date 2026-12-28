from numpy import ndarray, array, arange, meshgrid, stack, argmin, argmax, full, floor, ceil, radians, cos, sin, nan
from dataclasses import dataclass, field
from pygame.math import Vector2

from config import IMPACT_DTYPE, MIN_IMPACT_RADIUS
from src.enums import DragMode


@dataclass
class Impact:
    center_position: Vector2
    radii: Vector2
    thickness: int = 1
    rotation: float = 0.0

    trough_position: Vector2 = None
    peak_position: Vector2 = None
    trough_depth: float = None
    peak_depth: float = None
    depth: float = None

    __drag_state: tuple[Vector2, Vector2, Vector2, float] = field(default=None, init=False, repr=False, compare=False)
    __drag_mode: DragMode = field(default=DragMode.NONE, init=False, repr=False, compare=False)

    def __array__(self) -> ndarray:
        return array(
            (
                *self.center_position,
                *self.radii,
                self.thickness,
                self.rotation,
                *self.trough_position,
                *self.peak_position,
                self.trough_depth,
                self.peak_depth,
                self.depth,
            ),
            dtype=IMPACT_DTYPE
        )

    @staticmethod
    def from_array(array: ndarray) -> "Impact":
        
        return Impact(
            Vector2(array['center_x'], array['center_y']),
            Vector2(array['radius_x'], array['radius_y']),
            array['thickness'],
            array['rotation'],
            Vector2(array['trough_x'], array['trough_y']),
            Vector2(array['peak_x'], array['peak_y']),
            array['trough_depth'],
            array['peak_depth'],
            array['depth']
        )

    @staticmethod
    def __adjust_radius_and_center(delta: float, radius: float, min_radius: float) -> tuple[float, float]:
        
        proposed = radius + delta
        clipped = max(proposed, min_radius)
        offset = delta - (clipped - radius)
        return clipped, offset
    
    def get_impact_height_map(self, height_map: ndarray) -> tuple[ndarray, ndarray]:
        """
        Returns the height map filtered by the impact's elliptic shape for analysis.
        """
        
        center = array(self.center_position)
        radii = array(self.radii)
        angle_rad = radians(-self.rotation)

        height, width = height_map.shape

        cos_a = cos(angle_rad)
        sin_a = sin(angle_rad)

        # Calculate rotated bounding box half-width and half-height
        W = abs(radii[0] * cos_a) + abs(radii[1] * sin_a)
        H = abs(radii[0] * sin_a) + abs(radii[1] * cos_a)

        min_x = max(int(floor(center[0] - W)), 0)
        max_x = min(int(ceil(center[0] + W)), width - 1)
        min_y = max(int(floor(center[1] - H)), 0)
        max_y = min(int(ceil(center[1] + H)), height - 1)

        # Create grid of points
        grid_x, grid_y = meshgrid(
            arange(min_x, max_x + 1),
            arange(min_y, max_y + 1)
        )
        points = stack((grid_x.ravel(), grid_y.ravel()), axis=1)

        # Shift origin to center
        deltas = points - center

        # Apply rotation
        cos_a = cos(angle_rad)
        sin_a = sin(angle_rad)
        rot_matrix = array([[cos_a, -sin_a], [sin_a, cos_a]])
        rotated = deltas @ rot_matrix.T

        # Elliptical mask
        norm = (rotated[:, 0] / radii[0]) ** 2 + (rotated[:, 1] / radii[1]) ** 2
        inside_mask = norm <= 1.0

        # Prepare output shape and initialize with NaNs
        h_map_shape = (max_y - min_y + 1, max_x - min_x + 1)
        masked_height_map = full(h_map_shape, nan, dtype=height_map.dtype)

        # Map inside points to local output indices
        local_xs = points[inside_mask][:, 0] - min_x
        local_ys = points[inside_mask][:, 1] - min_y

        # Extract original map values
        global_xs = points[inside_mask][:, 0]
        global_ys = points[inside_mask][:, 1]
        masked_height_map[local_ys, local_xs] = height_map[global_ys, global_xs]

        # Localize impact coordinates
        local_center = center - array([min_x, min_y])
        local_trough = None if self.trough_position is None else array(self.trough_position) - array([min_x, min_y])
        local_peak = None if self.peak_position is None else array(self.peak_position) - array([min_x, min_y])

        local_impact = Impact(
            center_position=Vector2(*local_center),
            radii=self.radii,
            thickness=self.thickness,
            rotation=self.rotation,
            trough_position=None if local_trough is None else Vector2(*local_trough),
            peak_position=None if local_peak is None else Vector2(*local_peak),
            trough_depth=self.trough_depth,
            peak_depth=self.peak_depth,
            depth=self.depth
        )

        return masked_height_map, array(local_impact)

    def start_drag(self, mouse_pos: Vector2, drag_mode: DragMode) -> None:
        
        self.__drag_state = (mouse_pos, self.center_position, self.radii, self.rotation)
        self.__drag_mode = drag_mode

    def stop_drag(self) -> None:
        
        self.__drag_state = None
        self.__drag_mode = DragMode.NONE

    def compute_drag(self, current_mouse_position: Vector2) -> "Impact":
        
        if not self.__drag_state:
            
            raise ValueError(f"{self.__class__.__name__}: Drag state not initialized.")

        if self.__drag_mode == DragMode.NONE:
            
            return Impact(current_mouse_position, self.radii, self.thickness, self.rotation)

        start_mouse_position, initial_center, initial_radii, initial_rotation = self.__drag_state
        center_to_start_mouse = start_mouse_position - initial_center
        center_to_current_mouse = current_mouse_position - initial_center

        if DragMode.ROTATE in self.__drag_mode:
            
            new_rotation = center_to_start_mouse.angle_to(center_to_current_mouse) % 360
            return Impact(self.center_position, self.radii, self.thickness, initial_rotation + new_rotation)

        # Convert mouse movement to ellipse's local space
        start_local = (start_mouse_position - initial_center).rotate(-initial_rotation)
        current_local = (current_mouse_position - initial_center).rotate(-initial_rotation)
        delta = current_local - start_local
        half_dx, half_dy = delta.x // 2, delta.y // 2
        new_radius_x, new_radius_y = initial_radii
        new_center_x, new_center_y = initial_center

        if DragMode.LEFT in self.__drag_mode:
            
            new_radius_x, offset = self.__adjust_radius_and_center(-half_dx, new_radius_x, MIN_IMPACT_RADIUS)
            new_center_x += half_dx + offset

        if DragMode.RIGHT in self.__drag_mode:
            
            new_radius_x, offset = self.__adjust_radius_and_center(half_dx, new_radius_x, MIN_IMPACT_RADIUS)
            new_center_x += half_dx - offset

        if DragMode.TOP in self.__drag_mode:
            
            new_radius_y, offset = self.__adjust_radius_and_center(-half_dy, new_radius_y, MIN_IMPACT_RADIUS)
            new_center_y += half_dy + offset

        if DragMode.BOTTOM in self.__drag_mode:
            
            new_radius_y, offset = self.__adjust_radius_and_center(half_dy, new_radius_y, MIN_IMPACT_RADIUS)
            new_center_y += half_dy - offset

        rotated_center = (Vector2(new_center_x, new_center_y) - initial_center).rotate(self.rotation) + initial_center

        return Impact(rotated_center, Vector2(new_radius_x, new_radius_y), self.thickness, self.rotation)

    def drag_to(self, impact: "Impact") -> None:
        
        self.center_position = impact.center_position
        self.radii = impact.radii
        self.thickness = impact.thickness
        self.rotation = impact.rotation

    def compute_points_statistics(self, height_map: ndarray) -> "Impact":
        """
        Computes and caches deepest point on the ellipse boundary.
        """
        
        center = array(self.center_position)
        radii = array(self.radii)
        angle_rad = radians(-self.rotation)

        height, width = height_map.shape

        # Bounding box
        min_x = max(int(center[0] - radii[0]), 0)
        max_x = min(int(center[0] + radii[0]), width - 1)
        min_y = max(int(center[1] - radii[1]), 0)
        max_y = min(int(center[1] + radii[1]), height - 1)

        # Create grid of points in bounding box
        grid_x, grid_y = meshgrid(
            arange(min_x, max_x + 1),
            arange(min_y, max_y + 1)
        )
        points = stack((grid_x.ravel(), grid_y.ravel()), axis=1)

        # Shift origin to center
        deltas = points - center

        # Rotation matrix
        cos_a = cos(angle_rad)
        sin_a = sin(angle_rad)
        rot_matrix = array([[cos_a, -sin_a], [sin_a, cos_a]])

        # Rotate deltas
        rotated = deltas @ rot_matrix.T

        # Ellipse mask (point inside rotated ellipse)
        norm = (rotated[:, 0] / radii[0]) ** 2 + (rotated[:, 1] / radii[1]) ** 2
        inside_mask = norm <= 1.0

        inside_points = points[inside_mask]
        if inside_points.shape[0] == 0:
            # No valid points inside ellipse, fallback
            self.trough_depth = 0.0
            self.peak_depth = 0.0
            self.trough_position = self.center_position
            self.peak_position = self.center_position
            self.depth = 0.0
            return self

        # Get depths at inside points
        ys, xs = inside_points[:, 1], inside_points[:, 0]
        depths = height_map[ys, xs]

        # Find min and max
        min_idx = argmin(depths)
        max_idx = argmax(depths)

        self.trough_depth = float(depths[min_idx])
        self.trough_position = Vector2(*inside_points[min_idx])
        self.peak_depth = float(depths[max_idx])
        self.peak_position = Vector2(*inside_points[max_idx])
        self.depth = self.trough_depth - self.peak_depth

        return self
