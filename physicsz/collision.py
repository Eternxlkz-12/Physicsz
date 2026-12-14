"""Ground contact: bounce, friction, and coming to rest."""

from math import hypot, sqrt

from .body import Body

# Below this vertical impact speed (m/s) we stop bouncing and let the body
# settle. Without it you get an endless, jittery micro-bounce.
REST_SPEED = 0.1


def resolve_ground(state, body: Body, gravity=9.81):
    """Handle the body hitting the ground plane at y = 0.

    Returns ``(new_state, impact_speed)``. ``impact_speed`` is 0 when there was
    no contact this step.

    The body is treated as a point mass, so the ground is simply y = 0. We snap
    back to the surface rather than rewinding to the exact moment of impact.
    The one thing we do correct for is the speed picked up while "inside" the
    ground during the overshoot: left alone, that extra speed gets handed to
    every bounce and a lively ball never quite settles.
    """
    x, y, z, vx, vy, vz = state
    if y >= 0.0:
        return state, 0.0

    # Speed at the moment of crossing y = 0, not at the end of the step.
    depth = -y
    impact = sqrt(max(vy * vy - 2.0 * gravity * depth, 0.0)) if vy < 0 else 0.0
    y = 0.0

    # Normal direction: bounce, or settle if it's barely moving.
    vy = 0.0 if impact < REST_SPEED else body.restitution * impact

    # Tangential direction: Coulomb-style friction. The friction impulse is
    # capped by mu * (normal impulse), which is proportional to (1 + e) * impact.
    # It can slow the ball down but never reverse it.
    vt = hypot(vx, vz)
    if vt > 0.0 and impact > 0.0:
        slowed = max(0.0, vt - body.friction * (1.0 + body.restitution) * impact)
        factor = slowed / vt
        vx *= factor
        vz *= factor

    return [x, y, z, vx, vy, vz], impact


def apply_rolling_resistance(state, body: Body, gravity, dt):
    """Gently bleed off horizontal speed while the body rolls along the ground."""
    x, y, z, vx, vy, vz = state
    vt = hypot(vx, vz)
    if vt == 0.0:
        return state
    slowed = max(0.0, vt - body.rolling_resistance * gravity * dt)
    factor = slowed / vt
    return [x, y, z, vx * factor, vy, vz * factor]
