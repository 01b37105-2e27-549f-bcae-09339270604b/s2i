from numpy import dtype

# ==============================================================================
# PATHS
# ==============================================================================

# Directory containing raw height map .txt files
DATA_FOLDER = 'data'

# Directory where processed .npy height maps are stored
SAVE_FOLDER = 'storage'


# ==============================================================================
# VISUALIZATION
# ==============================================================================

# Application's background color
BACKGROUND_COLOR = (180, 180, 180)

# Default color palette for profile plotting
PLOT_COLORS = ('orange', 'skyblue', 'green', 'red', 'purple')

# Steepness factor for sigmoid normalization curve (used in shallow impact contrast)
SIGMOID_CONTRAST_STEEPNESS = 10.0


# ==============================================================================
# SURFACE & ANALYSIS
# ==============================================================================

# Total surface area in mm² (3mm × 25mm) for normalization or scale
SURFACE_AREA_MM2 = 3 * 25

# Step between pixels (µm)
PIXEL_STEP = 2.5

# Step between pixels (µm)
PIXEL_STEP = 2.5

# Step size for depth binning (used in histograms or distributions)
BIN_STEP = 7

# Radius of the balls used in the pinning process
BALL_RADIUS = 1000

# Size of the smoothing area
SMOOTH_SIZE = 10

# List of the profiles to smooth (counters the roughness of the material)
PROFILES_TO_SMOOTH = ('Cuivre pc','Inconel')


# ==============================================================================
# IMPACT DETECTION & SELECTION
# ==============================================================================

# Minimum allowed radius (in pixels) for each axis of the elliptical impact selector
MIN_IMPACT_RADIUS = 5

# Default ellipse radii (rx, ry) when creating new impact annotations
DEFAULT_IMPACT_RADII = (40, 40)

# Space between the elliptical impact selector and the rotation handle
ROTATION_HANDLE_OFFSET = 20

# Radius (in pixels) around click to select nearby impacts in UI
IMPACT_SELECTION_RADIUS = 10


# ==============================================================================
# PROFILE MAPPING
# ==============================================================================

# Maps data filenames to user-friendly (material, condition) labels
PROFILES = {
    'IN_25percent_1s_bd.txt':     ('Inconel', '25 pourcents'),
    'CuP_25percent_1s_bande.txt': ('Cuivre pc', '25 pourcents'),
    'IN_50percent_1s_bd.txt':     ('Inconel', '50 pourcents'),
    'CuP_50percent_1s_bande.txt': ('Cuivre pc', '50 pourcents'),
}

IMPACT_DTYPE = dtype([
    
    ('center_x' , 'u4'), ('center_y', 'u4'),
    ('radius_x' , 'u4'), ('radius_y', 'u4'),
    ('thickness', 'u2' ), ('rotation', 'i8'),
    ('trough_x' , 'u4'), ('trough_y', 'u4'),
    ('peak_x'   , 'u4'), ('peak_y'  , 'u4'),
    
    ('trough_depth', 'f8'),
    ('peak_depth'  , 'f8'),
    ('depth'       , 'f8')
    
])
