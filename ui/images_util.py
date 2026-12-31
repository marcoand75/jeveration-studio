"""PIL image -> the uint8 [512, 512, 3] array the engines read."""
import numpy as np
from PIL import Image


def pil_to_engine_source(pil, size=512):
    from jeveration.images import load_square
    if not isinstance(pil, Image.Image):
        pil = Image.fromarray(np.asarray(pil))
    return load_square(pil, size)
