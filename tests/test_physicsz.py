from math import isclose

import pytest

from physicsz import BODIES, PLANETS, Body, Environment, Simulation
from physicsz.cli import main, vec3
from physicsz.integrators import euler_step, rk4_step, step
from physicsz.physics import terminal_velocity
from physicsz.vec import add, dot, magnitude, scale, subtract

VACUUM_EARTH = Environment(PLANETS["earth"], drag=False)


def launch(vel, body=None, env=None, pos=(0, 0, 0), **kw):
    body = body or BODIES["soccer"]
    env = env or VACUUM_EARTH
    return Simulation([*pos, *vel], body, env, **kw)


# ---------------------------------------------------------------- vectors
def test_vector_helpers():
    assert add([1, 2], [3, 4]) == [4, 6]
    assert subtract([5, 5], [1, 2]) == [4, 3]
    assert scale([1, 2], 3) == [3, 6]
    assert dot([1, 2, 3], [4, 5, 6]) == 32
    assert magnitude([3, 4]) == 5


def test_vector_size_mismatch():
    with pytest.raises(ValueError):
        add([1], [1, 2])


# ------------------------------------------------------------- integrators
def test_rk4_beats_euler_on_exponential_decay():
    f = lambda t, s: [-s[0]]
    h, n = 0.1, 10
    te = tr = 0.0
    se = sr = [1.0]
    for _ in range(n):
        te, se = euler_step(f, te, se, h)
        tr, sr = rk4_step(f, tr, sr, h)
    exact = 2.718281828459045 ** -1
    assert abs(sr[0] - exact) < abs(se[0] - exact) / 100


def test_unknown_integrator():
    with pytest.raises(ValueError):
        step(lambda t, s: s, 0, [1], 0.1, method="nope")


# ------------------------------------------------- vacuum matches textbook
def test_vacuum_range_and_peak_match_formulas():
    vx, vy, g = 20.0, 20.0, PLANETS["earth"].gravity
    sim = launch((vx, vy, 0))
    sim.run_until_rest()
    # Gravity falls off a hair with altitude, so allow a small tolerance.
    assert isclose(sim.stats.landing_distance, 2 * vx * vy / g, rel_tol=2e-3)
    assert isclose(sim.stats.max_height, vy ** 2 / (2 * g), rel_tol=2e-3)
    assert isclose(sim.stats.landing_time, 2 * vy / g, rel_tol=2e-3)


def test_energy_conserved_in_flight_without_drag():
    sim = launch((15, 25, 3))
    start = sim.mechanical_energy
    while True:
        sim.advance()
        if sim.stats.landing_time:   # the bounce itself is allowed to lose energy
            break
        assert isclose(sim.mechanical_energy, start, rel_tol=1e-4)


def test_moon_throws_further_than_earth():
    earth = launch((20, 20, 0))
    moon = launch((20, 20, 0), env=Environment(PLANETS["moon"]))
    for s in (earth, moon):
        s.run_until_rest()
    assert moon.stats.landing_distance > 5 * earth.stats.landing_distance


# --------------------------------------------------------------------- drag
def test_drag_shortens_the_throw():
    vac = launch((30, 30, 0))
    air = launch((30, 30, 0), env=Environment(PLANETS["earth"]))
    vac.run_until_rest()
    air.run_until_rest()
    assert air.stats.landing_distance < vac.stats.landing_distance
    assert air.stats.max_height < vac.stats.max_height


def test_terminal_velocity_is_reached_in_a_long_fall():
    env = Environment(PLANETS["earth"])
    body = BODIES["pingpong"]
    sim = Simulation([0, 2000, 0, 0, 0, 0], body, env)
    sim.run_for(120)
    # Air thins with height, so "terminal" here is the surface value we expect
    # to be approached from above near the ground.
    vt = terminal_velocity(body, env)
    assert sim.speed == pytest.approx(vt, rel=0.1)


def test_no_air_on_the_moon():
    assert terminal_velocity(BODIES["soccer"], Environment(PLANETS["moon"])) == float("inf")


def test_heavier_object_is_less_affected_by_drag():
    env = Environment(PLANETS["earth"])
    light = Simulation([0, 0, 0, 30, 30, 0], BODIES["pingpong"], env)
    heavy = Simulation([0, 0, 0, 30, 30, 0], BODIES["cannonball"], env)
    light.run_until_rest()
    heavy.run_until_rest()
    assert heavy.stats.landing_distance > light.stats.landing_distance


# --------------------------------------------------------------------- wind
def test_tailwind_helps_headwind_hurts():
    def distance(wx):
        env = Environment(PLANETS["earth"], wind=(wx, 0, 0))
        s = Simulation([0, 0, 0, 25, 25, 0], BODIES["soccer"], env)
        s.run_until_rest()
        return s.stats.landing_distance

    assert distance(+8) > distance(0) > distance(-8)


def test_crosswind_pushes_sideways():
    env = Environment(PLANETS["earth"], wind=(0, 0, 10))
    sim = Simulation([0, 0, 0, 20, 20, 0], BODIES["soccer"], env)
    sim.run_until_rest()
    assert sim.state[2] > 1.0


# ---------------------------------------------------------------- collisions
def test_bounce_height_follows_restitution():
    body = Body(restitution=0.5, friction=0.0)
    sim = Simulation([0, 10, 0, 0, 0, 0], body, VACUUM_EARTH)
    sim.run_until_rest(max_time=30)
    # First bounce reaches e^2 of the drop height.
    first_peak = 0.0
    sim.reset()
    while sim.stats.bounces == 0:
        sim.advance()
    while sim.state[4] > 0:
        sim.advance()
        first_peak = max(first_peak, sim.state[1])
    assert first_peak == pytest.approx(10 * 0.25, rel=0.02)


def test_ball_eventually_stops_bouncing():
    sim = launch((10, 10, 0))
    sim.run_until_rest()
    assert sim.at_rest
    assert sim.state[1] == 0.0


def test_friction_never_reverses_direction():
    body = Body(friction=5.0)
    sim = Simulation([0, 5, 0, 10, 0, 0], body, VACUUM_EARTH)
    sim.run_until_rest()
    assert sim.state[0] >= 0


def test_rolling_resistance_stops_a_sliding_ball():
    body = Body(rolling_resistance=0.1)
    sim = Simulation([0, 0, 0, 5, 0, 0], body, VACUUM_EARTH)
    sim.run_until_rest()
    # v^2 / (2 * mu * g)
    expected = 25 / (2 * 0.1 * PLANETS["earth"].gravity)
    assert sim.distance_travelled == pytest.approx(expected, rel=0.02)


def test_no_endless_micro_bouncing():
    body = BODIES["pingpong"]  # very bouncy, the classic offender
    sim = Simulation([0, 3, 0, 0, 0, 0], body, Environment(PLANETS["earth"]))
    sim.run_until_rest(max_time=60)
    assert sim.at_rest
    assert sim.stats.bounces < 100


# ------------------------------------------------------------ input checks
def test_rejects_start_below_ground():
    with pytest.raises(ValueError):
        launch((1, 1, 1), pos=(0, -1, 0))


@pytest.mark.parametrize("kw", [{"mass": 0}, {"radius": -1}, {"restitution": 1.5},
                                {"drag_coefficient": -0.1}, {"friction": -1}])
def test_rejects_bad_body_values(kw):
    with pytest.raises(ValueError):
        Body(**kw)


def test_reset_restores_launch_state():
    sim = launch((10, 10, 0))
    sim.run_for(1.0)
    sim.reset()
    assert sim.t == 0 and sim.state == [0, 0, 0, 10, 10, 0]
    assert sim.stats.bounces == 0


# --------------------------------------------------------------------- CLI
def test_vec3_parsing():
    assert vec3("1,2.5,-3") == (1, 2.5, -3)
    with pytest.raises(Exception):
        vec3("1,2")


def test_cli_headless_with_negative_wind(capsys):
    assert main(["--headless", "--wind", "-5,0,0", "--planet", "mars"]) == 0
    out = capsys.readouterr().out
    assert "Mars" in out and "first landing" in out


def test_cli_reports_bad_setup(capsys):
    assert main(["--headless", "--pos", "0,-3,0"]) == 2
    assert "Invalid setup" in capsys.readouterr().err
