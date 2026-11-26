"""Carrier landing: fly the glideslope, keep the 'meatball' centered, line up,
and catch an arresting wire."""
import math
import random

import pygame

from settings import *
from util import V, text, alpha_rect
import art
from world import LANE_START, LANE_DIR, LANE_PERP, LANE_HEADING, WIRES, ROLLOUT_S
from entities import Particle

GLIDE_LEN = 2840.0   # ground distance from 1.0 altitude to touchdown
AIM_S = 240.0        # ideal touchdown point (the 3-wire)

RADIO_OPEN = [
    "Tower: Greyhound 41, Midway Tower. Cleared to land. Winds light.",
    "You: Roger, Midway. Hook down, commencing approach.",
]


class Landing:
    def __init__(self, game):
        self.attempt = 0
        self.passes = 0
        self.reset()
        self.radio = list(RADIO_OPEN)
        self.call = None
        self.call_t = 0.0
        self.next_radio()

    def reset(self):
        self.s = -2600.0
        self.speed = 290.0
        self.alt = self.ideal(self.s) + random.uniform(-0.06, 0.08)
        self.ctrl = 0.0
        self.lat = random.choice((-1, 1)) * random.uniform(50, 100)
        self.lat_v = 0.0
        self.phase = "approach"
        self.timer = 0.0
        self.t = 0.0
        self.spin = 0.0
        self.msg = None
        self.call_cd = 3.5
        self.s0 = 0.0
        self.wind_ph = random.uniform(0, 6.28)

    @staticmethod
    def ideal(s):
        return max(0.0, (AIM_S - s) / GLIDE_LEN)

    def lat_tol(self):
        return 70 + 15 * self.attempt

    def next_radio(self):
        if self.radio:
            self.say(self.radio.pop(0), 2.6)

    def say(self, s, dur=1.6):
        self.call = s
        self.call_t = dur

    def plane_pos(self):
        return LANE_START + LANE_DIR * self.s + LANE_PERP * self.lat

    # --- update ---------------------------------------------------------------------
    def update(self, dt, game):
        self.t += dt
        self.spin += dt * 30
        self.call_t -= dt
        if self.call_t <= 0 and self.radio:
            self.next_radio()
        keys = pygame.key.get_pressed()
        if self.phase == "approach":
            up = keys[pygame.K_w] or keys[pygame.K_UP]
            dn = keys[pygame.K_s] or keys[pygame.K_DOWN]
            target = (1 if dn else 0) - (1 if up else 0)
            self.ctrl += (target - self.ctrl) * min(1.0, dt * 3)
            gust = 0.028 * math.sin(self.t * 0.9 + self.wind_ph) + 0.016 * math.sin(self.t * 2.3)
            sink = self.speed / GLIDE_LEN + gust + self.ctrl * 0.09
            self.alt = max(0.0, self.alt - sink * dt)
            lt = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
            self.lat_v += (lt * 95 - self.lat_v) * min(1.0, dt * 2.5)
            self.lat += (self.lat_v + 16 * math.sin(self.t * 0.5 + self.wind_ph)) * dt
            self.s += self.speed * dt
            self.lso(dt)
            if self.alt <= 0:
                self.touchdown(game)
            elif self.s < 40 and self.alt < 0.018:
                self.fail("WAVE OFF!", "Way too low: you'd hit the back of the ship. Try again.")
            elif self.s > 430:
                self.fail("BOLTER!", "Too high, you flew past all the wires. Go around!")
        elif self.phase == "rollout":
            rem = max(0.0, ROLLOUT_S - self.s)
            v = self.speed * math.sqrt(rem / max(1.0, ROLLOUT_S - self.s0))
            self.s += v * dt
            self.lat *= max(0.0, 1 - dt * 1.5)
            if random.random() < 0.3:
                game.particles.append(Particle(self.plane_pos() - LANE_DIR * 50, -LANE_DIR * 30, 0.6,
                                               (200, 200, 200), 6, kind="smoke", grow=10))
            if v < 15:
                self.s = ROLLOUT_S
                self.phase = "stopped"
                self.timer = 2.4
        elif self.phase == "stopped":
            self.timer -= dt
            if self.timer <= 0:
                game.end_mini({"pos": self.plane_pos(), "ang": LANE_HEADING, "passes": self.passes})
                return
        elif self.phase == "fail":
            self.s += self.speed * dt
            self.alt += 0.1 * dt
            self.timer -= dt
            if self.timer <= 0:
                self.reset()
        target = self.plane_pos() + LANE_DIR * 170 - V(WIDTH / 2, HEIGHT / 2)
        game.cam += (target - game.cam) * min(1.0, dt * 5)
        game.update_effects(dt)

    def lso(self, dt):
        self.call_cd -= dt
        if self.call_cd > 0 or self.radio:
            return
        e = self.alt - self.ideal(self.s)
        if self.s < -2250:
            s = "Paddles: Call the ball."
        elif e < -0.045:
            s = "Paddles: Power! You're low. (W)"
        elif e > 0.055:
            s = "Paddles: You're high. Ease it down. (S)"
        elif self.lat > 30:
            s = "Paddles: Come left for lineup. (A)"
        elif self.lat < -30:
            s = "Paddles: Right for lineup. (D)"
        else:
            s = random.choice(("Paddles: Looking good.", "Paddles: On glideslope, keep it coming."))
        self.say(s, 1.5)
        self.call_cd = 1.7

    def touchdown(self, game):
        self.passes += 1
        if abs(self.lat) > self.lat_tol():
            self.fail("WAVE OFF!", "Not lined up with the landing area centerline.")
            return
        if self.s < 120:
            self.fail("WAVE OFF!", "Too low and short of the wires. Try again.")
            return
        if self.s > 360:
            self.fail("BOLTER!", "Touched down past the wires. Go around!")
            return
        wire = min(range(4), key=lambda i: abs(WIRES[i] - self.s)) + 1
        grade = {3: "OK 3-wire. Perfect pass!", 2: "Caught the 2-wire. Nice!",
                 4: "Caught the 4-wire. A bit long, but safe!", 1: "1-wire. A little low, but you're aboard!"}[wire]
        self.msg = ("TRAP!", grade)
        self.phase = "rollout"
        self.s0 = self.s
        game.add_shake(8)
        p = self.plane_pos()
        for _ in range(12):
            game.particles.append(Particle(p + V(random.uniform(-30, 30), random.uniform(-10, 30)),
                                           V(random.uniform(-30, 30), random.uniform(10, 60)), 1.0,
                                           (180, 180, 184), 10, drag=1.5, kind="smoke", grow=20))
        self.say("Paddles: Welcome aboard!", 2.5)

    def fail(self, title, sub):
        self.phase = "fail"
        self.msg = (title, sub)
        self.timer = 3.0
        self.attempt += 1
        self.say("Paddles: Wave off, wave off! Power!", 2.0)

    def handle_event(self, ev, game):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_TAB and self.phase == "approach":
            # Shortcut for players who just want to see the story.
            self.alt, self.lat, self.s = 0.0, 0.0, AIM_S
            self.touchdown(game)

    # --- draw -----------------------------------------------------------------------------
    def draw(self, surf, game):
        cam = game.draw_level(surf, show_player=False, show_plane=False)
        alt = self.alt
        pos = self.plane_pos() - cam
        bank = LANE_HEADING + self.lat_v * 0.0025
        scale = 1 + alt * 0.9
        spin = self.spin if self.phase != "stopped" or self.timer > 1.0 else None
        game.shadow.fill((0, 0, 0, 0))
        art.draw_c2(surf, pos, bank, scale, spin, game.shadow, (14 + alt * 150, 16 + alt * 120))
        surf.blit(game.shadow, (0, 0))
        art.draw_c2(surf, pos, bank, scale, spin)
        for p in game.particles:
            p.draw(surf, cam)
        self.draw_hud(surf)

    def draw_hud(self, surf):
        text(surf, "CHAPTER 1: LAND ON THE MIDWAY", 22, YELLOW, (24, 20), bold=True)
        text(surf, "W / S  nose up / down     A / D  line up     (Tab: auto-land)", 16,
             (220, 220, 220), (24, 48))
        # Meatball (Fresnel lens): the ball shows whether you're high or low.
        e = self.alt - self.ideal(self.s)
        panel = pygame.Rect(WIDTH - 120, 170, 76, 300)
        alpha_rect(surf, HUD_BG, 200, panel.inflate(60, 50), 8)
        pygame.draw.rect(surf, (30, 30, 34), panel, border_radius=6)
        cy = panel.centery
        for side in (-1, 1):
            for i in range(4):
                x = panel.centerx + side * (50 + i * 14)
                pygame.draw.circle(surf, (60, 230, 90), (x, cy), 6)
        k = max(-1.0, min(1.0, e / 0.1))
        ball_y = cy - k * 125
        col = (255, 60, 50) if e < -0.07 else (255, 180, 40)
        pygame.draw.circle(surf, col, (panel.centerx, ball_y), 15)
        pygame.draw.circle(surf, (255, 240, 200), (panel.centerx - 4, ball_y - 4), 4)
        text(surf, "MEATBALL", 14, WHITE, (panel.centerx, panel.bottom + 16), "center", bold=True)
        text(surf, "high", 12, (200, 200, 200), (panel.centerx, panel.top - 12), "center")
        text(surf, "low", 12, (200, 200, 200), (panel.centerx, panel.bottom + 32), "center")
        # Lineup
        bar = pygame.Rect(WIDTH / 2 - 160, HEIGHT - 70, 320, 14)
        alpha_rect(surf, HUD_BG, 200, bar.inflate(40, 44), 8)
        pygame.draw.rect(surf, (40, 40, 46), bar, border_radius=6)
        pygame.draw.line(surf, WHITE, (bar.centerx, bar.top - 6), (bar.centerx, bar.bottom + 6), 2)
        lx = bar.centerx + max(-1.0, min(1.0, self.lat / self.lat_tol())) * 150
        lc = GREEN if abs(self.lat) < 30 else (YELLOW if abs(self.lat) < self.lat_tol() else RED)
        pygame.draw.polygon(surf, lc, [(lx, bar.top - 2), (lx - 9, bar.bottom + 8), (lx + 9, bar.bottom + 8)])
        text(surf, "LINEUP", 13, WHITE, (bar.centerx, bar.top - 16), "center", bold=True)
        if self.phase == "approach":
            text(surf, f"ALT {int(self.alt * 600):4d} ft", 20, WHITE, (24, HEIGHT - 90), bold=True)
            text(surf, f"RANGE {max(0, int((AIM_S - self.s) / 3)):4d} yd", 20, WHITE, (24, HEIGHT - 62), bold=True)
        if self.call and self.call_t > 0:
            alpha_rect(surf, HUD_BG, 210, (WIDTH / 2 - 330, 92, 660, 44), 8)
            text(surf, self.call, 20, (170, 230, 255), (WIDTH / 2, 114), "center", bold=True)
        if self.msg and self.phase in ("fail", "rollout", "stopped"):
            title, sub = self.msg
            color = GREEN if title == "TRAP!" else (255, 120, 90)
            text(surf, title, 64, color, (WIDTH / 2, HEIGHT * 0.36), "center", bold=True)
            text(surf, sub, 26, WHITE, (WIDTH / 2, HEIGHT * 0.36 + 52), "center")
