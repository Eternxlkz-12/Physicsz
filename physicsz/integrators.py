"""Numerical integrators.

Each stepper takes a derivative function ``f(t, state)`` that returns d(state)/dt
as a list, and advances the state by ``h`` seconds.
"""

from .vec import add, scale


def euler_step(f, t, state, h):
    """Forward Euler. Cheap and easy to follow, but drifts: handy as a baseline."""
    deriv = f(t, state)
    return t + h, add(state, scale(deriv, h))


def rk4_step(f, t, state, h):
    """Classic fourth-order Runge-Kutta."""
    k1 = f(t, state)
    k2 = f(t + h / 2, add(state, scale(k1, h / 2)))
    k3 = f(t + h / 2, add(state, scale(k2, h / 2)))
    k4 = f(t + h, add(state, scale(k3, h)))

    # (k1 + 2*k2 + 2*k3 + k4) / 6, folded into the step below
    incr = add(add(k1, scale(k2, 2)), add(scale(k3, 2), k4))
    return t + h, add(state, scale(incr, h / 6))


METHODS = {"euler": euler_step, "rk4": rk4_step}


def step(f, t, state, h, method="rk4"):
    try:
        stepper = METHODS[method]
    except KeyError:
        raise ValueError(
            f"unknown integrator {method!r}, pick one of: {', '.join(METHODS)}"
        ) from None
    return stepper(f, t, state, h)
