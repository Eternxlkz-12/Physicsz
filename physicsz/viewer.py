"""Side-on pygame viewer for a Simulation."""

from math import ceil, floor, log10

import pygame

from .physics import terminal_velocity
from .simulation import Simulation

BG = (14, 17, 24)
GROUND = (88, 66, 44)
GRID = (60, 66, 80)
TRAIL = (0, 150, 160)
BALL = (0, 235, 245)
TEXT = (225, 230, 240)
DIM = (130, 138, 155)
ACCENT = (255, 190, 80)

PHYSICS_DT = 1 / 240        # physics step, independent of the frame rate
MAX_STEPS_PER_FRAME = 400   # safety valve for very high time scales
TIME_SCALES = [0.1, 0.25, 0.5, 1, 2, 4, 8]


def _nice_step(raw):
    """Round a raw spacing up to 1, 2 or 5 times a power of ten."""
    power = 10 ** floor(log10(raw))
    for m in (1, 2, 5, 10):
        if raw <= m * power:
            return m * power


def _fmt_distance(m):
    return f"{m / 1000:g} km" if abs(m) >= 1000 else f"{m:g} m"


class Viewer:
    def __init__(self, sim: Simulation, width=1000, height=620):
        self.sim = sim
        self.width = width
        self.height = height
        self.ground_y = height - 80
        self.scale = 10.0          # pixels per metre, adjusted as the ball climbs
        self.cam_x = sim.state[0]
        self.time_scale = 1
        self.paused = False

    # ------------------------------------------------------------------
    def run(self):
        pygame.init()
        pygame.display.set_caption("Physicsz")
        screen = pygame.display.set_mode((self.width, self.height))
        clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("menlo,consolas,dejavusansmono,monospace", 15)
        self.small = pygame.font.SysFont("menlo,consolas,dejavusansmono,monospace", 13)

        accumulator = 0.0
        running = True
        while running:
            frame_dt = clock.tick(60) / 1000
            running = self._handle_events()

            if not self.paused:
                accumulator += frame_dt * self.time_scale
                steps = min(int(accumulator / PHYSICS_DT), MAX_STEPS_PER_FRAME)
                accumulator -= steps * PHYSICS_DT
                accumulator = min(accumulator, PHYSICS_DT * 4)
                for _ in range(steps):
                    self.sim.advance(PHYSICS_DT)

            self._update_camera()
            self.draw(screen)
            pygame.display.flip()

        pygame.quit()

    # ------------------------------------------------------------------
    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type != pygame.KEYDOWN:
                continue
            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                return False
            if event.key == pygame.K_SPACE:
                self.paused = not self.paused
            elif event.key == pygame.K_r:
                self.sim.reset()
                self.cam_x = self.sim.state[0]
                self.scale = 10.0
            elif event.key in (pygame.K_UP, pygame.K_EQUALS, pygame.K_PLUS):
                self._change_speed(+1)
            elif event.key in (pygame.K_DOWN, pygame.K_MINUS):
                self._change_speed(-1)
        return True

    def _change_speed(self, direction):
        i = TIME_SCALES.index(self.time_scale)
        self.time_scale = TIME_SCALES[max(0, min(len(TIME_SCALES) - 1, i + direction))]

    # ------------------------------------------------------------------
    def _update_camera(self):
        """Follow the ball sideways and zoom out so the whole arc stays visible.

        A ball with no horizontal drag drifts sideways forever, so a camera
        that tried to fit *everything* would keep zooming out until the arc
        looked like a flat line. Following the ball horizontally and sizing
        only for height avoids that.
        """
        sim = self.sim
        y, vy = sim.state[1], sim.state[4]
        g = sim.env.gravity_at(y)

        # Where it will top out if drag didn't exist: a decent, cheap guess.
        expected_peak = y + (vy * vy / (2 * g) if vy > 0 else 0.0)
        peak = max(sim.stats.max_height, expected_peak, 5.0)

        usable = self.ground_y - 90
        target = min(10.0, usable / peak)
        # Ease towards the target so the zoom feels smooth, not jumpy.
        self.scale += (target - self.scale) * 0.08
        self.cam_x += (sim.state[0] - self.cam_x) * 0.15

    def _to_px(self, wx, wy):
        return (
            int(self.width / 2 + (wx - self.cam_x) * self.scale),
            int(self.ground_y - wy * self.scale),
        )

    # ------------------------------------------------------------------
    def draw(self, screen):
        screen.fill(BG)
        self._draw_ground(screen)
        self._draw_trail_and_ball(screen)
        self._draw_wind(screen)
        self._draw_hud(screen)

    def _draw_ground(self, screen):
        pygame.draw.rect(
            screen, GROUND, (0, self.ground_y, self.width, self.height - self.ground_y)
        )

        # Distance markers, spaced roughly 110 px apart whatever the zoom.
        spacing = _nice_step(110 / self.scale)
        left = self.cam_x - self.width / 2 / self.scale
        right = self.cam_x + self.width / 2 / self.scale
        origin = self.sim.launch_x
        first = ceil((left - origin) / spacing)
        last = floor((right - origin) / spacing)
        for i in range(first, last + 1):
            wx = origin + i * spacing
            px, _ = self._to_px(wx, 0)
            pygame.draw.line(screen, GRID, (px, 0), (px, self.ground_y), 1)
            label = self.small.render(_fmt_distance(i * spacing), True, TEXT)
            screen.blit(label, (px - label.get_width() // 2, self.ground_y + 8))

    def _draw_trail_and_ball(self, screen):
        pts = [self._to_px(x, y) for x, y in self.sim.trail]
        if len(pts) > 1:
            pygame.draw.lines(screen, TRAIL, False, pts, 2)
        pygame.draw.circle(screen, BALL, pts[-1], 7)

    def _draw_wind(self, screen):
        wx, _, wz = self.sim.env.wind
        if wx == 0 and wz == 0:
            return
        cx, cy = self.width - 110, 40
        length = max(-70, min(70, wx * 5))
        pygame.draw.line(screen, ACCENT, (cx - length / 2, cy), (cx + length / 2, cy), 3)
        if wx != 0:
            tip = cx + length / 2
            d = 1 if wx > 0 else -1
            pygame.draw.polygon(
                screen, ACCENT, [(tip, cy), (tip - 10 * d, cy - 6), (tip - 10 * d, cy + 6)]
            )
        label = self.small.render(f"wind {wx:g} m/s", True, ACCENT)
        screen.blit(label, (cx - label.get_width() // 2, cy + 14))

    def _draw_hud(self, screen):
        sim, env, body = self.sim, self.sim.env, self.sim.body
        x, y, z = sim.position
        vt = terminal_velocity(body, env)
        vt_text = "none (no air)" if vt == float("inf") else f"{vt:.1f} m/s"

        if sim.at_rest:
            status = "at rest"
        elif self.paused:
            status = "paused"
        else:
            status = f"{self.time_scale:g}x"

        lines = [
            (f"{body.name} on {env.planet.name}  [{status}]", ACCENT),
            (f"t        {sim.t:8.2f} s", TEXT),
            (f"pos      {x:8.1f}  {y:8.1f}  {z:8.1f} m", TEXT),
            (f"speed    {sim.speed:8.1f} m/s", TEXT),
            (f"peak     {sim.stats.max_height:8.1f} m", TEXT),
            (f"bounces  {sim.stats.bounces:8d}", TEXT),
            (f"energy   {sim.energy_fraction * 100:7.1f} % of launch", TEXT),
            (f"v_term   {vt_text}", DIM),
        ]
        if sim.stats.landing_distance is not None:
            lines.insert(5, (f"range    {sim.stats.landing_distance:8.1f} m (first landing)", TEXT))

        # A soft backing panel so the grid lines don't run through the text.
        panel = pygame.Surface((330, 24 + len(lines) * 20), pygame.SRCALPHA)
        panel.fill((14, 17, 24, 200))
        screen.blit(panel, (4, 4))

        for i, (text, colour) in enumerate(lines):
            screen.blit(self.font.render(text, True, colour), (14, 12 + i * 20))

        hint = "space pause   r restart   up/down speed   esc quit"
        screen.blit(self.small.render(hint, True, DIM), (14, self.height - 24))
