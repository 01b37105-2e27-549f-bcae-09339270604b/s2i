from matplotlib.cm import get_cmap
from matplotlib.colors import Normalize

from pygame.surfarray import make_surface
from numpy import uint8, ndarray


class Sample:
    
    def __init__(self, title: str, height_map: ndarray, profile: tuple[str]) -> None:
        
        self.title: str = title
        self.height_map: ndarray = height_map
        self.profile: tuple[str] = profile

    def set_norm(self, normalize: Normalize) -> None:
        
        self.colorized_image = self.__get_surface('jet', normalize)
        self.binary_image = self.__get_surface('binary', normalize)
        self.image_width, self.image_height = self.colorized_image.get_size()

    def __get_surface(self, color_map: str, norm: Normalize):
        
        colormap = get_cmap(color_map)
        
        colored_img = colormap(norm(self.height_map))[:, :, :3]
        image_rgb = (colored_img * 255).astype(uint8)
        
        return make_surface(image_rgb.swapaxes(0,1))
