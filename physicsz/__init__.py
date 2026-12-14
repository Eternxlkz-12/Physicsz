"""Physicsz: a small projectile-physics sandbox."""

from .body import BODIES, Body
from .environment import PLANETS, Environment, Planet
from .simulation import Simulation

__version__ = "1.0.0"
__all__ = ["BODIES", "Body", "PLANETS", "Environment", "Planet", "Simulation"]
