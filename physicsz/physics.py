"""The equations of motion.

State layout is ``[x, y, z, vx, vy, vz]`` with +y pointing up. Mass lives on
the Body, not in the state, because it never changes.

Forces included:
  * gravity, weakening with altitude
  * quadratic air drag measured against the wind, in an air column that thins
    out with height
"""

from math import sqrt

from .body import Body
from .environment import Environment


def make_derivative(body: Body, env: Environment):
    """Build the ``f(t, state)`` the integrators want, with body and
    environment baked in."""
    wx, wy, wz = env.wind
    inv_mass = 1.0 / body.mass
    cd_area = body.drag_coefficient * body.area

    def f(t, state):
        x, y, z, vx, vy, vz = state

        ax, ay, az = 0.0, -env.gravity_at(y), 0.0

        rho = env.air_density_at(y)
        if rho > 0.0:
            # Drag depends on how fast we're moving through the *air*, so a
            # tailwind helps and a headwind hurts.
            rx, ry, rz = vx - wx, vy - wy, vz - wz
            speed = sqrt(rx * rx + ry * ry + rz * rz)
            k = 0.5 * rho * cd_area * speed * inv_mass
            ax -= k * rx
            ay -= k * ry
            az -= k * rz

        return [vx, vy, vz, ax, ay, az]

    return f


def terminal_velocity(body: Body, env: Environment):
    """Speed at which drag balances gravity for a straight fall at the surface.
    Returns ``inf`` where there's no air to push against."""
    rho = env.air_density_at(0.0)
    if rho <= 0 or body.drag_coefficient <= 0:
        return float("inf")
    return sqrt(2 * body.mass * env.gravity_at(0.0) / (rho * body.drag_coefficient * body.area))
