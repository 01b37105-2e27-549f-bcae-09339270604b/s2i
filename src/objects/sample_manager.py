from numpy import load, save, loadtxt, array, vstack, ones_like, meshgrid, arange, histogram, argmax
from numpy.linalg import lstsq
from numpy import ndarray

from os.path import isfile, join, exists
from os import listdir

from pygame.transform import smoothscale
from pygame import Surface, Rect
from pygame.math import Vector2

from collections.abc import Callable, Iterator
from scipy.ndimage import uniform_filter
from queue import Queue
import threading

from config import DATA_FOLDER, SAVE_FOLDER, PROFILES, SIGMOID_CONTRAST_STEEPNESS, PROFILES_TO_SMOOTH, SMOOTH_SIZE
from src.objects.centered_sigmoid_normalize import CenteredSigmoidNormalize
from src.objects.camera import Camera
from src.objects.sample import Sample


class SampleManager:
    
    def __init__(self, camera: Camera) -> None:
        
        self.__camera: Camera = camera
        
        self.all_samples: list[Sample] = []
        self.current_sample_index: int = 0
        self.profile: str = 'Tous'

        self.load_queue: Queue = Queue()
        self.loading_thread: threading.Thread | None = None
    
    def __iter__(self) -> Iterator[Sample]:
        
        return iter(self.all_samples)
    
    def __getitem__(self, index: int) -> Sample:
    
        if not (0 <= index < len(self.all_samples)):
            
            raise IndexError("SampleManager [Invalid index] : sample index out of range")
    
        return self.all_samples[index]
    
    @property
    def height_min(self) -> float:
        
        return self.current_height_map.min()
    
    @property
    def abs_height_min(self) -> float:
        
        return min(sample.height_map.min() for sample in self.all_samples)
    
    @property
    def height_max(self) -> float:
        
        return self.current_height_map.max()
    
    @property
    def abs_height_max(self) -> float:
        
        return max(sample.height_map.max() for sample in self.all_samples)
    
    @property
    def samples(self) -> list[Sample]:
        
        return [sample for sample in self.all_samples if self.profile in sample.profile]
    
    @property
    def current_sample(self) -> Sample:
        
        return self.samples[self.current_sample_index]
    
    @property
    def current_height_map(self) -> ndarray:
        
        return self.current_sample.height_map
    
    @staticmethod
    def __adjust_surface_curvature(height_map: ndarray) -> ndarray:
        """
        Corrects the curvature of a surface represented by a height map by fitting a quadratic
        surface to the data and then subtracting this surface from the original values.
        """
        
        X, Y = meshgrid(arange(height_map.shape[1]), arange(height_map.shape[0]))
        X_flat, Y_flat, Z_flat = X.flatten(), Y.flatten(), height_map.flatten()
        A = vstack([X_flat**2, Y_flat**2, X_flat, Y_flat, ones_like(X_flat)]).T
        a, b, c, d, e = lstsq(A, Z_flat, rcond=None)[0]
        correction_surface = a * X**2 + b * Y**2 + c * X + d * Y + e

        return height_map - correction_surface

    def get_sample_by_name(self, sample_name: str) -> Sample | None:
        
        for sample in self.all_samples:
            
            if sample.title == sample_name:
            
                return sample
        
        return None

    def draw(self, screen: Surface, show_color: bool = False) -> None:
        """
        Draws the active sample on the provided surface.
        """
        
        base_image = self.current_sample.colorized_image if show_color else self.current_sample.binary_image
        
        screen_size = Vector2(screen.get_size())
        offset = self.__camera.offset
        zoom = self.__camera.zoom
        inverse_zoom = 1 / zoom

        # Calculate visible image area in image (array) coordinates
        top_left = offset * inverse_zoom
        bottom_right = screen_size * inverse_zoom
        visible_rect = Rect(
            max(0, int(top_left.x)),
            max(0, int(top_left.y)),
            int(bottom_right.x),
            int(bottom_right.y),
        )

        # Clips the visible_rect to the image boundaries.
        visible_rect = visible_rect.clip(base_image.get_rect())

        # Draws nothing if the image is not visible.
        if visible_rect.width == 0 or visible_rect.height == 0:
            return

        # Scales the visible part to the zoomed size.
        scaled_visible = smoothscale(
            base_image.subsurface(visible_rect),
            (int(visible_rect.width * zoom), int(visible_rect.height * zoom))
        )

        # Calculate destination position on screen
        draw_pos = Vector2(visible_rect.topleft) * zoom - offset
        
        screen.blit(scaled_visible, draw_pos)
        
    def next(self) -> None:
        
        self.current_sample_index = (self.current_sample_index + 1) % len(self.samples)
        
    def previous(self) -> None:
        
        self.current_sample_index = (self.current_sample_index - 1) % len(self.samples)
    
    def load_samples(self) -> None:
        
        for file in listdir(DATA_FOLDER):
            
            if file.lower().endswith('.txt') and isfile(join(DATA_FOLDER, file)):
                
                save_file = join(SAVE_FOLDER, f"{file}.npy")
                
                height_map = load(save_file) if exists(save_file) else self.__load_height_map(file, save_file)

                # Flattens the map if needed (see config.py)
                if any([profile in PROFILES[file] for profile in PROFILES_TO_SMOOTH]):
                    
                    height_map = array(uniform_filter(height_map, size=SMOOTH_SIZE))
                
                self.all_samples.append(Sample(file, height_map, ('Tous', *PROFILES[file])))
        
        self.normalize = CenteredSigmoidNormalize(
            vmin=self.abs_height_min,
            vmax=self.abs_height_max,
            midpoint=0.0,
            steepness=SIGMOID_CONTRAST_STEEPNESS,
            normalized_zero=-self.abs_height_min / (self.abs_height_max - self.abs_height_min)
        )
        
        for sample in self.samples:
            
            sample.set_norm(self.normalize)

    def get_profiles(self) -> dict[str, Callable]:
        
        return {
            profile: lambda p=profile: (setattr(self, "current_sample_index", 0), setattr(self, "profile", p))
            for profile in {'Tous'} | {profile for sample in self.all_samples for profile in sample.profile}
        }
    
    def get_sample_by_name(self, sample_name: str) -> Sample | None:
        
        for sample in self.all_samples:
            
            if sample.title == sample_name:
            
                return sample
        
        return None

    def __load_height_map(self, file_name: str, saving_path: str) -> ndarray:
        
        # Loads sample
        raw_map = loadtxt(join(DATA_FOLDER, file_name))
        
        # Remove abnormal points
        raw_map[raw_map < -100] = 0
        
        # Get the surface straight
        adjusted_map = self.__adjust_surface_curvature(raw_map)
        
        # Compute from how much the ground is different from 0
        counts, bin_edges = histogram(adjusted_map.flatten(), bins=500)
        max_idx = argmax(counts)
        most_probable = 0.5 * (bin_edges[max_idx] + bin_edges[max_idx + 1])
        
        # Removes this to all the points to make the ground to roughly 0
        adjusted_map -= most_probable
        
        height_map = array(adjusted_map)
        save(saving_path, height_map)
        
        return height_map
