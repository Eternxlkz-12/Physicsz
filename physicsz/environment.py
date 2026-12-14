"""Where the action happens: planets, atmosphere, wind."""

from dataclasses import dataclass
from math import exp
from typing import Tuple


@dataclass(frozen=True)
class Planet:
    """Surface conditions for a world.

    The numbers are rounded, textbook-level values. They're meant to make the
    simulation feel right, not to survive an astronomy exam.
    """

    name: str
    gravity: float           # surface gravity, m/s^2
    radius: float            # mean radius, m (used to weaken gravity with altitude)
    air_density: float       # density at the surface, kg/m^3 (0 = vacuum)
    scale_height: float      # how fast the air thins out with height, m


PLANETS = {
    "earth":   Planet("Earth",   9.80665, 6.371e6, 1.225,  8500.0),
    "moon":    Planet("Moon",    1.62,    1.737e6, 0.0,    1.0),
    "mars":    Planet("Mars",    3.71,    3.390e6, 0.020,  11100.0),
    "venus":   Planet("Venus",   8.87,    6.052e6, 65.0,   15900.0),
    "titan":   Planet("Titan",   1.352,   2.575e6, 5.3,    21000.0),
    "jupiter": Planet("Jupiter", 24.79,   6.991e7, 0.16,   27000.0),
}


@dataclass
class Environment:
    planet: Planet = PLANETS["earth"]
    wind: Tuple[float, float, float] = (0.0, 0.0, 0.0)   # m/s, world frame
    drag: bool = True

    def gravity_at(self, height):
        """Inverse-square falloff. Barely matters on a football pitch, but it's
        correct, and it starts to show if you launch something really high."""
        h = max(height, 0.0)
        return self.planet.gravity * (self.planet.radius / (self.planet.radius + h)) ** 2

    def air_density_at(self, height):
        """Exponential atmosphere: rho = rho0 * exp(-h / H)."""
        if not self.drag or self.planet.air_density <= 0:
            return 0.0
        return self.planet.air_density * exp(-max(height, 0.0) / self.planet.scale_height)
