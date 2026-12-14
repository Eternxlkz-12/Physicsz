"""The simulation itself: no window, no pygame, just physics.

Keeping this separate from the viewer means we can test it, run it headless,
or hook it up to something else later.
"""

from collections import deque
from dataclasses import dataclass
from math import hypot, sqrt
from typing import Optional

from .body import Body
from .collision import REST_SPEED, apply_rolling_resistance, resolve_ground
from .environment import Environment
from .integrators import step
from .physics import make_derivative

# Horizontal speed (m/s) under which a grounded body counts as stopped.
STOP_SPEED = 0.02


@dataclass
class Stats:
    max_height: float = 0.0
    bounces: int = 0
    landing_time: Optional[float] = None       # first touchdown
    landing_distance: Optional[float] = None   # horizontal distance to first touchdown
    top_speed: float = 0.0


class Simulation:
    def __init__(self, state0, body: Body, env: Environment,
                 method="rk4", dt=1 / 240, trail_length=3000):
        if len(state0) != 6:
            raise ValueError("state needs six numbers: x y z vx vy vz")
        if state0[1] < 0:
            raise ValueError("start height can't be below the ground (y0 >= 0)")

        self.body = body
        self.env = env
        self.method = method
        self.dt = dt
        self._f = make_derivative(body, env)
        self._initial = list(state0)
        self.trail = deque(maxlen=trail_length)
        self.reset()

    # ------------------------------------------------------------------
    def reset(self):
        self.t = 0.0
        self.state = list(self._initial)
        self.stats = Stats(max_height=self.state[1])
        self.trail.clear()
        self.trail.append((self.state[0], self.state[1]))
        self._airborne_once = False
        self._initial_energy = self.mechanical_energy

    # ------------------------------------------------------------------
    @property
    def launch_x(self):
        return self._initial[0]

    @property
    def position(self):
        return self.state[:3]

    @property
    def velocity(self):
        return self.state[3:]

    @property
    def speed(self):
        return sqrt(sum(v * v for v in self.velocity))

    @property
    def grounded(self):
        return self.state[1] <= 0.0 and self.state[4] == 0.0

    @property
    def at_rest(self):
        return self.grounded and hypot(self.state[3], self.state[5]) < STOP_SPEED

    @property
    def kinetic_energy(self):
        return 0.5 * self.body.mass * self.speed ** 2

    @property
    def potential_energy(self):
        # Exact for inverse-square gravity, measured from the ground:
        # m * g0 * R * h / (R + h)
        g0, R = self.env.planet.gravity, self.env.planet.radius
        h = self.state[1]
        return self.body.mass * g0 * R * h / (R + h)

    @property
    def mechanical_energy(self):
        return self.kinetic_energy + self.potential_energy

    @property
    def energy_fraction(self):
        """Mechanical energy left, as a fraction of what we launched with."""
        if self._initial_energy <= 0:
            return 0.0
        return self.mechanical_energy / self._initial_energy

    @property
    def distance_travelled(self):
        """Horizontal distance from the launch point."""
        return hypot(self.state[0] - self._initial[0], self.state[2] - self._initial[2])

    # ------------------------------------------------------------------
    def advance(self, dt=None):
        """Move forward one fixed step. Does nothing once the body has stopped."""
        if self.at_rest:
            return
        dt = self.dt if dt is None else dt

        self.t, state = step(self._f, self.t, self.state, dt, self.method)
        state, impact = resolve_ground(state, self.body, self.env.gravity_at(0.0))

        if state[1] > 0.0:
            self._airborne_once = True
        elif impact > 0.0 and self._airborne_once:
            self._register_impact(state, impact)

        if state[1] <= 0.0 and state[4] == 0.0:
            state = apply_rolling_resistance(state, self.body, self.env.gravity_at(0.0), dt)

        self.state = state
        self._update_stats()
        self.trail.append((state[0], state[1]))

    def run_for(self, seconds):
        for _ in range(int(round(seconds / self.dt))):
            if self.at_rest:
                break
            self.advance()

    def run_until_rest(self, max_time=600.0):
        """Step until the body stops (or we give up). Handy for headless runs."""
        while not self.at_rest and self.t < max_time:
            self.advance()

    # ------------------------------------------------------------------
    def _register_impact(self, state, impact):
        if self.stats.landing_time is None:
            self.stats.landing_time = self.t
            self.stats.landing_distance = hypot(
                state[0] - self._initial[0], state[2] - self._initial[2]
            )
        if impact >= REST_SPEED:
            self.stats.bounces += 1

    def _update_stats(self):
        self.stats.max_height = max(self.stats.max_height, self.state[1])
        self.stats.top_speed = max(self.stats.top_speed, self.speed)
