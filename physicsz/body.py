"""The thing being thrown."""

from dataclasses import dataclass, replace
from math import pi


@dataclass(frozen=True)
class Body:
    mass: float = 0.43                # kg
    radius: float = 0.11              # m, only used for the drag cross-section
    drag_coefficient: float = 0.25    # dimensionless; a smooth sphere is ~0.1-0.5
    restitution: float = 0.75         # 1 = perfectly bouncy, 0 = dead thud
    friction: float = 0.2             # sliding friction when it hits the ground
    rolling_resistance: float = 0.03  # slows it down once it's rolling

    name: str = "soccer ball"

    def __post_init__(self):
        if self.mass <= 0:
            raise ValueError("mass must be positive")
        if self.radius <= 0:
            raise ValueError("radius must be positive")
        if self.drag_coefficient < 0:
            raise ValueError("drag coefficient can't be negative")
        if not 0 <= self.restitution <= 1:
            raise ValueError("restitution must be between 0 and 1")
        if self.friction < 0 or self.rolling_resistance < 0:
            raise ValueError("friction values can't be negative")

    @property
    def area(self):
        """Frontal cross-section of a sphere, m^2."""
        return pi * self.radius ** 2

    def with_overrides(self, **kwargs):
        """Copy of this body with any non-None keyword replaced."""
        return replace(self, **{k: v for k, v in kwargs.items() if v is not None})


# A few handy presets. Values are ballpark figures for a typical specimen.
BODIES = {
    "soccer":     Body(0.43,   0.110,  0.25, 0.75, 0.20, 0.030, "soccer ball"),
    "baseball":   Body(0.145,  0.0366, 0.40, 0.50, 0.30, 0.040, "baseball"),
    "golf":       Body(0.0459, 0.0214, 0.25, 0.60, 0.25, 0.030, "golf ball"),
    "pingpong":   Body(0.0027, 0.020,  0.50, 0.90, 0.15, 0.020, "ping-pong ball"),
    "basketball": Body(0.62,   0.120,  0.50, 0.80, 0.25, 0.035, "basketball"),
    "cannonball": Body(5.4,    0.0585, 0.47, 0.25, 0.50, 0.150, "cannonball"),
}
