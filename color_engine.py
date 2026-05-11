import numpy as np
from scipy.spatial import KDTree
import webcolors

class ColorEngine:
    def __init__(self):
        # 1. Retrieve the standard CSS3 color dictionary
        # CSS3_HEX_TO_NAMES returns hex codes like '#f0f8ff' and names like 'aliceblue'
        css3_map = webcolors.CSS3_HEX_TO_NAMES       
        # 2. Build our internal structures for the KD-Tree
        self.colors_dict = {}
        for hex_code, name in css3_map.items():
            # Convert hex (e.g. #FF0000) to RGB tuple (255, 0, 0)
            rgb = webcolors.hex_to_rgb(hex_code)
            # Use Capitalized name (e.g., 'Aliceblue')
            self.colors_dict[name.capitalize()] = (rgb.red, rgb.green, rgb.blue)
        
        self.keys_list = list(self.colors_dict.keys())
        self.values_list = np.array(list(self.colors_dict.values()))
        
        # 3. Build the search structure (KDTree)
        self.color_tree = KDTree(self.values_list)

    def get_closest_color(self, target_rgb):
        """Uses spatial math to find the nearest match from 140+ CSS3 colors."""
        dist, index = self.color_tree.query(target_rgb)
        return self.keys_list[index]

    def simulate_colorblindness(self, img_pil, mode):
        """Applies color blindness simulation matrices to a PIL image."""
        if mode == "Normal":
            return img_pil
            
        # Standard simulation matrices (Linear approximations)
        matrices = {
            "Protanopia": (0.56667, 0.43333, 0, 0.55833, 0.44167, 0, 0, 0.24167, 0.75833),
            "Deuteranopia": (0.625, 0.375, 0, 0.7, 0.3, 0, 0, 0.3, 0.7),
            "Tritanopia": (0.95, 0.05, 0, 0, 0.43333, 0.56667, 0, 0.475, 0.525),
            "Protanomaly": (0.81667, 0.18333, 0, 0.33333, 0.66667, 0, 0, 0.125, 0.875),
            "Deuteranomaly": (0.8, 0.2, 0, 0.25833, 0.74167, 0, 0, 0.14167, 0.85833),
            "Tritanomaly": (0.96667, 0.03333, 0, 0, 0.73333, 0.26667, 0, 0.18333, 0.81667)
        }
        
        m = matrices.get(mode)
        if not m: return img_pil          
        # Convert 3x3 matrix to 3x4 12-tuple required by PIL.convert("RGB", matrix)
        conv_matrix = (m[0], m[1], m[2], 0, m[3], m[4], m[5], 0, m[6], m[7], m[8], 0)
        return img_pil.convert("RGB", conv_matrix)
    @staticmethod
    def rgb_to_cmyk(r, g, b):
        """Converts RGB to professional printing CMYK values."""
        if (r, g, b) == (0, 0, 0):
            return 0, 0, 0, 100
            
        rf, gf, bf = r / 255, g / 255, b / 255
        k = 1 - max(rf, gf, bf) 
        c = (1 - rf - k) / (1 - k) if (1 - k) != 0 else 0
        m = (1 - gf - k) / (1 - k) if (1 - k) != 0 else 0
        y = (1 - bf - k) / (1 - k) if (1 - k) != 0 else 0
        return int(c * 100), int(m * 100), int(y * 100), int(k * 100)
