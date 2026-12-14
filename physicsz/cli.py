"""Command-line entry point."""

import argparse
import sys

from .body import BODIES
from .environment import PLANETS, Environment
from .integrators import METHODS
from .simulation import Simulation


def vec3(text):
    """Parse 'x,y,z' into three floats."""
    try:
        parts = [float(p) for p in text.split(",")]
    except ValueError:
        raise argparse.ArgumentTypeError(f"couldn't read {text!r} as numbers") from None
    if len(parts) != 3:
        raise argparse.ArgumentTypeError(f"expected three values like 1,2,3, got {text!r}")
    return tuple(parts)


_VECTOR_FLAGS = {"--pos", "--vel", "--wind"}


def _glue_vector_args(argv):
    """argparse mistakes a value like -8,0,0 for a flag. Turn '--wind -8,0,0'
    into '--wind=-8,0,0' so negative components just work."""
    out, i = [], 0
    while i < len(argv):
        if argv[i] in _VECTOR_FLAGS and i + 1 < len(argv):
            out.append(f"{argv[i]}={argv[i + 1]}")
            i += 2
        else:
            out.append(argv[i])
            i += 1
    return out


def build_parser():
    p = argparse.ArgumentParser(
        prog="physicsz",
        description="Throw something and watch what physics does to it.",
        epilog="Example: physicsz --planet mars --object golf --vel 30,25,0 --wind -4,0,0",
    )

    launch = p.add_argument_group("launch")
    launch.add_argument("--pos", type=vec3, default=(0, 0, 0), metavar="X,Y,Z",
                        help="start position in metres, y is up (default: 0,0,0)")
    launch.add_argument("--vel", type=vec3, default=(20, 20, 0), metavar="VX,VY,VZ",
                        help="start velocity in m/s (default: 20,20,0)")

    thing = p.add_argument_group("the object")
    thing.add_argument("--object", choices=sorted(BODIES), default="soccer",
                       help="starting preset (default: soccer)")
    thing.add_argument("--mass", type=float, help="mass in kg")
    thing.add_argument("--radius", type=float, help="radius in m (sets the drag cross-section)")
    thing.add_argument("--cd", type=float, dest="drag_coefficient", help="drag coefficient")
    thing.add_argument("--restitution", type=float, help="bounciness, 0 to 1")
    thing.add_argument("--friction", type=float, help="ground friction on impact")
    thing.add_argument("--rolling", type=float, dest="rolling_resistance",
                       help="rolling resistance once it's on the ground")

    world = p.add_argument_group("the world")
    world.add_argument("--planet", choices=sorted(PLANETS), default="earth",
                       help="gravity and atmosphere preset (default: earth)")
    world.add_argument("--wind", type=vec3, default=(0, 0, 0), metavar="WX,WY,WZ",
                       help="constant wind in m/s (default: still air)")
    world.add_argument("--no-drag", action="store_true", help="ignore air resistance entirely")

    misc = p.add_argument_group("other")
    misc.add_argument("--method", choices=sorted(METHODS), default="rk4",
                      help="integrator (default: rk4)")
    misc.add_argument("--headless", action="store_true",
                      help="skip the window and print a summary of the flight")
    misc.add_argument("-i", "--interactive", action="store_true",
                      help="be asked for the launch numbers instead of using flags")
    return p


def _ask(label, default):
    reply = input(f"{label} [{default}]: ").strip()
    return float(reply) if reply else default


def _prompt_launch(args):
    print("Launch setup (press enter to keep the default)")
    args.pos = tuple(_ask(f"  {a}0", d) for a, d in zip("xyz", args.pos))
    args.vel = tuple(_ask(f"  v{a}0", d) for a, d in zip("xyz", args.vel))
    args.mass = _ask("  mass (kg)", args.mass if args.mass else BODIES[args.object].mass)


def print_summary(sim):
    s = sim.stats
    print(f"\n{sim.body.name} on {sim.env.planet.name}")
    print(f"  peak height        {s.max_height:10.2f} m")
    if s.landing_time is not None:
        print(f"  first landing      {s.landing_distance:10.2f} m away, after {s.landing_time:.2f} s")
    else:
        print("  first landing      never touched down")
    print(f"  bounces            {s.bounces:10d}")
    print(f"  top speed          {s.top_speed:10.2f} m/s")
    print(f"  came to rest at    {sim.distance_travelled:10.2f} m after {sim.t:.1f} s")
    print(f"  energy left        {sim.energy_fraction * 100:9.1f} %")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    args = build_parser().parse_args(_glue_vector_args(argv))

    if args.interactive:
        try:
            _prompt_launch(args)
        except (ValueError, EOFError) as exc:
            print(f"That didn't work: {exc}", file=sys.stderr)
            return 2

    try:
        body = BODIES[args.object].with_overrides(
            mass=args.mass,
            radius=args.radius,
            drag_coefficient=args.drag_coefficient,
            restitution=args.restitution,
            friction=args.friction,
            rolling_resistance=args.rolling_resistance,
        )
        env = Environment(PLANETS[args.planet], wind=args.wind, drag=not args.no_drag)
        sim = Simulation([*args.pos, *args.vel], body, env, method=args.method)
    except ValueError as exc:
        print(f"Invalid setup: {exc}", file=sys.stderr)
        return 2

    if args.headless:
        sim.run_until_rest()
        print_summary(sim)
        return 0

    try:
        from .viewer import Viewer
    except ImportError:
        print("The window needs pygame: pip install pygame\n"
              "(or add --headless for a text-only run)", file=sys.stderr)
        return 1

    Viewer(sim).run()
    return 0
