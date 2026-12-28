from matplotlib.colors import Normalize
import numpy as np

class CenteredSigmoidNormalize(Normalize):
    
    def __init__(self, vmin=None, vmax=None, midpoint=0.0, steepness=10.0, normalized_zero=0.5, clip=False):
        
        super().__init__(vmin=vmin, vmax=vmax, clip=clip)
        self.midpoint = midpoint
        self.steepness = steepness
        self.normalized_zero = normalized_zero

    def __call__(self, value, clip=None):
        
        # Normalize input to 0-1 range first
        normalized = super().__call__(value, clip)
        # Apply centered sigmoid to enhance mid-range contrast
        sigmoid_scaled = 1 / (1 + np.exp(-self.steepness * (normalized - self.normalized_zero)))
        
        return sigmoid_scaled
