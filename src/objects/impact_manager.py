from numpy import load, save, array, array_equal, einsum, argmin, ndarray
from collections.abc import Iterator
from os.path import join, exists

from pygame.font import Font, SysFont
from pygame.draw import circle, line
from pygame.math import Vector2
from pygame import Surface

from config import SAVE_FOLDER, IMPACT_SELECTION_RADIUS, DEFAULT_IMPACT_RADII, IMPACT_DTYPE, ROTATION_HANDLE_OFFSET
from src.objects.sample_manager import Sample, SampleManager
from src.objects.camera import Camera
from src.objects.impact import Impact
from src.enums import DragMode, Statistic


class ImpactManager:
    
    def __init__(self, camera: Camera, sample_manager: SampleManager) -> None:
        
        self.__camera: Camera = camera
        self.__samples: SampleManager = sample_manager
        
        self.action_radius: int = 25
        self.__selected_impact: int | None = None
        self.font: Font = SysFont("consolas", 12)
        
        self.__impacts: list[list[Impact]] | None = None
        
    def __iter__(self) -> Iterator[ndarray]:
        """
        Iterates over lists of impacts for each sample.
        """
        
        return iter(self.__impacts)
    
    def __getitem__(self, index: int) -> ndarray:
        """
        Returns impacts list for the given sample index.
        """

        if not 0 <= index < len(self.__impacts):
            
            raise IndexError("ImpactManager [Invalid index] : sample index out of range")

        return self.__impacts[index]

    def __load_sample_impacts(self, sample: Sample) -> list[Impact]:
        """
        Loads impacts for a single sample from disk. Returns an empty list if file does not exist.
        """
        
        file: str = join(SAVE_FOLDER, f"{sample.title}-IMPACTS.npy")

        return [] if not exists(file) else [Impact.from_array(line).compute_points_statistics(sample.height_map) for line in load(file)]

    def __in_bound(self, impact: Impact) -> bool:
        """
        Checks if the impact is fully within the heightmap bounds.
        """
        
        impact_x, impact_y = impact.center_position
        radius_x, radius_y = impact.radii
        height, width = self.__samples.current_height_map.shape

        return (
            radius_x <= impact_x < width - radius_x and
            radius_y <= impact_y < height - radius_y
        )

    def __closest_impact(self, mouse_position: Vector2) -> tuple[int, float]:
        """
        Finds the closest impact to the given array-space position.
        Returns a tuple of (index, squared_distance).
        """
        
        if not self.current_sample_impacts:
            
            return -1, float('inf')

        # Convert mouse position once
        array_pos = self.__camera.screen_to_array(mouse_position)

        # Extract all center positions as a NumPy array (shape: N x 2)
        centers = array([impact.center_position for impact in self.current_sample_impacts])

        # Compute vectorized squared distances to array_pos
        deltas = centers - array_pos
        distances_squared = einsum("ij,ij->i", deltas, deltas)

        # Find index of minimum distance
        min_index = argmin(distances_squared)
        min_distance_squared = float(distances_squared[min_index])

        return min_index, min_distance_squared
    
    @property
    def current_sample_impacts(self) -> list[Impact]:
        
        return self.__impacts[self.__samples.all_samples.index(self.__samples.current_sample)]
    
    @property
    def selected_impact(self) -> Impact | None:

        if (
            self.__selected_impact is not None and
            0 <= self.__selected_impact < len(self.current_sample_impacts)
        ):
            
            return self.current_sample_impacts[self.__selected_impact]
            
        return None

    def save_impacts(self) -> None:
        """
        Saves all impact data for each sample to disk.
        """
        
        for sample, impacts in enumerate(self.__impacts):
            
            if impacts:
                
                save(
                    join(SAVE_FOLDER, f"{self.__samples[sample].title}-IMPACTS.npy"),
                    array([array(impact) for impact in impacts], dtype=IMPACT_DTYPE)
                )

    def load_impacts(self) -> None:
        """
        Loads Impact objects from disk and stores them in a list grouped by sample.
        """

        self.__impacts: list[list[Impact]] = [self.__load_sample_impacts(sample) for sample in self.__samples]

    def get_stats(self, sample_name: str) -> ndarray:
        
        sample_index: int = self.__samples.all_samples.index(self.__samples.get_sample_by_name(sample_name))
        
        return array([array(impact) for impact in self.__impacts[sample_index]], dtype=IMPACT_DTYPE)

    def get_depth_stats(self, statistic_type: Statistic) -> float:
        """
        Returns the requested statistic (min, max, mean, std) on depth values for current impacts.
        """
        
        if len(self.current_sample_impacts) == 0:
            
            return 0.0
        
        impact_data: ndarray = array([array(impact) for impact in self.current_sample_impacts], dtype=IMPACT_DTYPE)['depth']
        
        match statistic_type:
            
            case Statistic.MIN: return abs(impact_data.max())
            
            case Statistic.MAX: return abs(impact_data.min())
            
            case Statistic.MEAN: return abs(impact_data.mean())
            
            case Statistic.STD: return abs(impact_data.std())
            
            case _:
                
                raise ValueError(f"ImpactManager [Invalid statistic] : unknown statistic type ({statistic_type})")

    def select_impact(self, mouse_position: Vector2) -> bool:
        """
        Selects the closest impact to the given screen-space mouse position,
        if it's within a small selection radius.
        Returns True if an impact was selected, False otherwise.
        """
        
        if len(self.current_sample_impacts) == 0:
            
            return False

        # Find closest impact
        closest_index, square_distance = self.__closest_impact(mouse_position)
        
        if closest_index == -1:
            
            return False

        # Applies selection threshold
        if square_distance < (IMPACT_SELECTION_RADIUS / self.__camera.zoom) ** 2:
            
            self.__selected_impact = closest_index
            return True

        return False
    
    def deselect_impact(self) -> None:
        """
        Deselects any currently selected impact.
        """
        
        self.__selected_impact = None
    
    def add_impact_at(self, mouse_position: Vector2) -> bool:
        """
        Adds a new impact at the given screen-space mouse position,
        using default radius values.
        """
        
        new_impact: Impact = Impact(self.__camera.screen_to_array(mouse_position), Vector2(DEFAULT_IMPACT_RADII))

        if self.__in_bound(new_impact):
            
            self.current_sample_impacts.append(new_impact.compute_points_statistics(self.__samples.current_height_map))
            return True

        return False
    
    def erase_impacts(self, mouse_position: Vector2) -> None:
        """
        Removes all impacts within the action radius of the given
        screen-space mouse position.
        """
        
        threshold = (self.action_radius / self.__camera.zoom) ** 2
        
        impacts_to_remove = [
            impact for impact in self.current_sample_impacts
            if impact.center_position.distance_squared_to(self.__camera.screen_to_array(mouse_position)) < threshold
        ]

        for impact in impacts_to_remove:
            
            self.current_sample_impacts.remove(impact)
        
    def start_edit(self, mouse_position: Vector2) -> bool:
        """
        Starts editing the selected impact if the mouse is close
        to a draggable zone. Returns True if editing started.
        """
        
        impact = self.selected_impact
        mouse_position = self.__camera.screen_to_array(mouse_position)

        radius_x, radius_y = impact.radii

        # Define offsets from the center
        offset_modes = (
            (impact.center_position + offset.rotate(impact.rotation), mode)
            for offset, mode in (
                (Vector2(0, 0), DragMode.NONE),
                (Vector2(0, -radius_y), DragMode.TOP),
                (Vector2(0, radius_y), DragMode.BOTTOM),
                (Vector2(-radius_x, 0), DragMode.LEFT),
                (Vector2(radius_x, 0), DragMode.RIGHT),
                (Vector2(-radius_x, -radius_y), DragMode.TOP | DragMode.LEFT),
                (Vector2(radius_x, -radius_y), DragMode.TOP | DragMode.RIGHT),
                (Vector2(-radius_x, radius_y), DragMode.BOTTOM | DragMode.LEFT),
                (Vector2(radius_x, radius_y), DragMode.BOTTOM | DragMode.RIGHT),
                (Vector2(0, -radius_y - ROTATION_HANDLE_OFFSET), DragMode.ROTATE),
            )
        )

        # Find closest drag handle to the mouse
        closest_pos, selected_mode = min(
            offset_modes,
            key=lambda item: mouse_position.distance_squared_to(item[0])
        )

        # Check if mouse is close enough
        if mouse_position.distance_squared_to(closest_pos) < (IMPACT_SELECTION_RADIUS / self.__camera.zoom) ** 2:
            impact.start_drag(mouse_position, selected_mode)
            return True

        return False

        return False
        
    def edit(self, mouse_position: tuple[int, int]) -> None:
        """
        Applies drag changes to the selected impact if it's in bounds.
        """
    
        new_state = self.selected_impact.compute_drag(self.__camera.screen_to_array(mouse_position))
        
        if self.__in_bound(new_state):
            
            self.selected_impact.drag_to(new_state)
            self.selected_impact.compute_points_statistics(self.__samples.current_height_map)
    
    def stop_edit(self) -> None:
        """
        Ends the current drag/edit operation on the selected impact.
        """
    
        self.selected_impact.stop_drag()
    
    def draw(self, screen: Surface, show_depth: bool, show_peak: bool) -> None:
        """
        Draws all impacts on the screen, optionally showing depth labels.
        """
        
        for index, impact in enumerate(self.current_sample_impacts):
            
            selected = index == self.__selected_impact
            screen_x, screen_y = self.__camera.array_to_screen(impact.center_position)
            screen_deepest = self.__camera.array_to_screen(impact.trough_position)
            screen_highest = self.__camera.array_to_screen(impact.peak_position)
            point_zoom = self.__camera.zoom / 8

            # Draw impact center as a cross
            cross_half_size = (10 - point_zoom) // 2
            line(
                screen, (0, 0, 0),
                (screen_x - cross_half_size, screen_y),
                (screen_x + cross_half_size, screen_y),
                1
            )
            line(
                screen, (0, 0, 0),
                (screen_x, screen_y - cross_half_size),
                (screen_x, screen_y + cross_half_size),
                1
            )

            # Draw deepest and highest point
            if show_peak:
                
                line(screen, (255, 100, 200, 200), screen_deepest, screen_highest, width=1)
                circle(screen, (255, 200, 255), screen_highest, 6 - point_zoom if selected else 4 - point_zoom)
                
            circle(screen, (255, 0, 255), screen_deepest, 5 - point_zoom if selected else 4 - point_zoom)

            if show_depth:
                
                trough_depth = f"{'+' if impact.trough_depth > 0 else ''}{abs(impact.trough_depth):.2f}"
                depth = f"{'+' if impact.depth > 0 else ''}{abs(impact.depth):.2f}"
                well_placed = impact.depth <= impact.trough_depth <= 0 <= impact.peak_depth
                
                screen.blit(
                    self.font.render(
                        f"{trough_depth} | {depth} μm", True,
                        (0, 0, 0) if well_placed else (200, 30, 30)
                    ),
                    (screen_deepest[0] - 46, screen_deepest[1] - 17)
                )
                
                if show_peak:
                
                    screen.blit(
                        self.font.render(
                            f"{'+' if impact.peak_depth > 0 else ''}{abs(impact.peak_depth):.2f} μm",
                            True, (0, 0, 0) if well_placed else (200, 30, 30)
                        ),
                        (screen_highest[0] - 23, screen_highest[1] - 17)
                    )
    
    def pending_changes(self) -> bool:
        """
        Checks if current impacts differ from saved impacts for any sample,
        indicating pending unsaved changes.
        """
        
        for sample_index, sample in enumerate(self.__samples):
            
            saved_file = join(SAVE_FOLDER, f"{sample.title}-IMPACTS.npy")
            
            if not exists(saved_file):
                
                # No saved file but impacts exist => changes pending
                if len(self.__impacts[sample_index]) > 0:
                    
                    return True
                
                continue
            
            saved_impacts: ndarray = load(saved_file)
            current_impacts: ndarray = array([array(impact) for impact in self.__impacts[sample_index]])
            
            if saved_impacts.shape != current_impacts.shape:
                
                return True
            
            if not array_equal(saved_impacts, current_impacts):
                
                return True
    
        return False
