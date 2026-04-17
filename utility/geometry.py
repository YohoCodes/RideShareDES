"""
geometry.py

Geometry and sampling helpers used across the simulation.

This module is used by:
- Simulation.py for spawn locations and distance calculations.
- matching.py for finding the closest driver/rider by Euclidean distance.

"""

import math
import random
from dataclasses import dataclass


@dataclass
class XY:
    """
    Point (x,y)
    """
    x: float
    y: float

def _as_tuple(p):
    '''
    Convert a point to a tuple (x, y) of floats.

    Args:
        p: XY instance or tuple/list with at least two elements.

    Returns:
        tuple[float, float]: (x, y).
    '''
    if isinstance(p, XY):
        return (p.x, p.y)
    return (float(p[0]), float(p[1]))

def euclidean_distance(p1, p2):
    """
    Euclidean distance between two points in 2D.

    Args:
        p1: XY or (x, y).
        p2: XY or (x, y).

    Returns:
        float: Distance in the same units as the coordinates.
    """
    x1, y1 = _as_tuple(p1)
    x2, y2 = _as_tuple(p2)
    return math.hypot(x2 - x1, y2 - y1)

def random_point(width, height, rng):
    """
    Uniform random point in the rectangle [0, width] x [0, height].

    Args:
        width (float): Region width.
        height (float): Region height.
        rng: RandomState or None (uses default Random).

    Returns:
        tuple[float, float]: (x, y).
    """
    rng = rng or random.Random()
    return (rng.uniform(0, width), rng.uniform(0, height))
