"""At the helm: steer the Midway home through the channel buoys toward
San Diego, on a nautical chart. A carrier is heavy: rudder and engine orders
take time to have an effect.
"""
import math
import random

import pygame

from settings import *
from util import V, text, alpha_rect, point_in_poly, rot, heading, chevron_trail
from world import DECK_POLY, SHIP_CENTER

WATER = (172, 206, 228)
WATER_DEEP = (150, 190, 218)
SHALLOW = (196, 224, 236)
LAND = (234, 222, 186)
LAND_EDGE = (150, 128, 88)
INK = (40, 60, 90)

POINT_LOMA = [(2200, -700), (2380, -700), (2390, 300), (2370, 700), (2330, 1050), (2280, 1130),
              (2235, 1060), (2205, 700), (2190, 300)]
MAINLAND = [(2700, -700), (3900, -700), (3900, 1100), (2950, 1100), (2800, 950), (2730, 700), (2700, 400),
            (2690, 100)]
CORONADO = [(2470, 1260), (2550, 1160), (2700, 1130), (2950, 1100), (3900, 1100), (3900, 3200),
            (2650, 3200), (2580, 1900), (2500, 1500)]
LANDS = [POINT_LOMA, MAINLAND, CORONADO]
ROCKS = [(1500, 1700, 90, "Coronado Islands"), (1660, 1810, 60, ""), (1880, 760, 60, "Shoal"),
         (1320, 1135, 45, "Rocks")]
GATES = [V(1100, 1000), V(1550, 1150), V(1950, 1300), V(2300, 1240)]
GATE_HALF = 90
ORDERS = ["STOP", "1/3", "2/3", "STD", "FULL"]
SPEEDS = [0, 24, 42, 60, 78]
KNOTS = [0, 8, 15, 22, 30]
SHIP_PTS = [((x - SHIP_CENTER.x) * 0.028, (y - SHIP_CENTER.y) * 0.028) for x, y in DECK_POLY]

SONAR = {
    2: "Sonar: Bridge, sonar. Faint contact, deep. Probably a whale.",
    3: "Sonar: Contact is getting LARGER. Much larger than a whale...",
}


class Traffic:
    def __init__(self, kind, a, b, speed, r):
        self.kind = kind
        self.a, self.b = V(a), V(b)
        self.pos = V(a)
        self.speed = speed
        self.r = r
        self.dir = 1
        self.head = heading(self.b - self.a)

    def update(self, dt):
        dest = self.b if self.dir > 0 else self.a
        d = dest - self.pos
        if d.length() < 4:
            if self.kind == "freighter":  # one-way, wraps around
                self.pos = V(self.a)
            else:
                self.dir *= -1
            return
        self.head = heading(d)
        self.pos += d.normalize() * self.speed * dt

    def draw(self, surf, cam):
        p = self.pos - cam
        if self.kind == "freighter":
            pts = rot([(0, -40), (12, -26), (12, 36), (-12, 36), (-12, -26)], self.head, p)
            pygame.draw.polygon(surf, (150, 60, 50), pts)
            for k in range(4):
                c = rot([(0, -14 + k * 12)], self.head, p)[0]
                pygame.draw.rect(surf, ((60, 120, 180), (230, 170, 50), (90, 160, 90), (200, 80, 60))[k],
                                 (c[0] - 7, c[1] - 5, 14, 10))
        elif self.kind == "sailboat":
            pts = rot([(0, -14), (6, 4), (0, 12), (-6, 4)], self.head, p)
            pygame.draw.polygon(surf, (250, 250, 250), pts)
            pygame.draw.polygon(surf, (90, 90, 90), pts, 1)
            pygame.draw.line(surf, (200, 60, 60), *rot([(0, -6), (8, 6)], self.head, p), 3)
        else:
            pts = rot([(0, -14), (7, -4), (7, 12), (-7, 12), (-7, -4)], self.head, p)
            pygame.draw.polygon(surf, (90, 130, 90), pts)
            pygame.draw.polygon(surf, (40, 60, 40), pts, 1)


OV_ORIGIN = V(0, 250)
OV_SCALE = 0.075


def build_overview():
    w, h = int(3200 * OV_SCALE), int(1750 * OV_SCALE)
    ov = pygame.Surface((w, h))
    ov.fill(WATER)

    def m(p):
        return ((p[0] - OV_ORIGIN.x) * OV_SCALE, (p[1] - OV_ORIGIN.y) * OV_SCALE)

    for land in LANDS:
        pygame.draw.polygon(ov, LAND, [m(p) for p in land])
        pygame.draw.polygon(ov, LAND_EDGE, [m(p) for p in land], 1)
    for x, y, r, _ in ROCKS:
        pygame.draw.circle(ov, (120, 110, 96), m((x, y)), max(2, r * OV_SCALE))
    pygame.draw.lines(ov, (90, 140, 200), False, [m((300, 1000))] + [m(g) for g in GATES], 1)
    pygame.draw.rect(ov, INK, ov.get_rect(), 2)
    return ov


class Helm:
    def __init__(self, game):
        self.overview = build_overview()
        self.reset()

    def reset(self):
        self.pos = V(300, 1000)
        self.head = 90.0
        self.speed = 0.0
        self.order = 0
        self.rudder = 0.0
        self.gate = 0
        self.t = 0.0
        self.bumps = 0
        self.trail = []
        self.trail_t = 0.0
        self.toast = None
        self.msg = "Captain: Helm, all ahead one-third (press W). Steer for the first buoy."
        self.msg_t = 5.0
        self.done_t = None
        self.cam = self.pos - V(WIDTH / 2, HEIGHT / 2)
        self.traffic = [Traffic("sailboat", (1760, 940), (1760, 1420), 34, 12),
                        Traffic("freighter", (2150, 1520), (200, 1520), 32, 30),
                        Traffic("fishing", (1250, 860), (900, 860), 26, 14)]

    def fwd(self):
        r = math.radians(self.head)
        return V(math.sin(r), -math.cos(r))

    def say(self, s, dur=4.0):
        self.msg, self.msg_t = s, dur

    def hits_something(self):
        f = self.fwd()
        for p in (self.pos + f * 34, self.pos - f * 32, self.pos):
            for land in LANDS:
                if point_in_poly(p.x, p.y, land):
                    return "Shoal water! The ship nearly ran aground."
            for x, y, r, _ in ROCKS:
                if p.distance_to((x, y)) < r:
                    return "Rocks! The ship scraped bottom."
            for tr in self.traffic:
                if p.distance_to(tr.pos) < tr.r + 8:
                    return f"Collision alarm! Watch out for the {tr.kind}!"
        return None

    def update(self, dt, game):
        self.t += dt
        self.msg_t -= dt
        if self.toast:
            self.toast[1] -= dt
            if self.toast[1] <= 0:
                self.toast = None
        if self.done_t is not None:
            self.done_t -= dt
            self.speed *= max(0.0, 1 - dt * 0.5)
            if self.done_t <= 0:
                game.end_mini({"bumps": self.bumps})
                return
        k = pygame.key.get_pressed()
        steer = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
        if steer:
            self.rudder = max(-1.0, min(1.0, self.rudder + steer * 1.1 * dt))
        else:
            self.rudder *= max(0.0, 1 - 1.2 * dt)
        target = SPEEDS[self.order]
        self.speed += max(-7 * dt, min(5 * dt, target - self.speed))
        self.head = (self.head + self.rudder * 11 * min(1.0, self.speed / 40) * dt) % 360
        self.pos += self.fwd() * self.speed * dt
        for tr in self.traffic:
            tr.update(dt)
        hit = self.hits_something()
        if hit:
            self.pos -= self.fwd() * 30
            self.speed = 0
            self.order = 0
            self.bumps += 1
            game.add_shake(8)
            self.toast = [hit + " All stop!", 3.0]
        self.trail_t -= dt
        if self.trail_t <= 0:
            self.trail_t = 0.4
            self.trail.append(V(self.pos))
            self.trail = self.trail[-120:]
        if self.gate < len(GATES) and self.pos.distance_to(GATES[self.gate]) < GATE_HALF:
            self.gate += 1
            if self.gate < len(GATES):
                self.say(SONAR.get(self.gate, f"Navigator: Buoy {self.gate} abeam. Steer for the next one."))
            else:
                self.say("Sonar: CONTACT SURFACING! Right under us! Captain to the bridge!", 9)
                self.done_t = 3.5
                game.add_shake(14)
        self.cam += (self.pos + self.fwd() * 140 - V(WIDTH / 2, HEIGHT / 2) - self.cam) * min(1.0, dt * 3)

    def handle_event(self, ev, game):
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_w, pygame.K_UP):
            self.order = min(len(ORDERS) - 1, self.order + 1)
        elif ev.key in (pygame.K_s, pygame.K_DOWN):
            self.order = max(0, self.order - 1)
        elif ev.key == pygame.K_TAB and self.done_t is None:
            self.gate = len(GATES)
            self.say("Sonar: CONTACT SURFACING! Right under us!", 9)
            self.done_t = 2.0

    # --- draw ------------------------------------------------------------------------
    def draw(self, surf, game):
        cam = self.cam + V(random.uniform(-1, 1), random.uniform(-1, 1)) * game.shake_amt
        surf.fill(WATER)
        g0x, g0y = int(cam.x // 200), int(cam.y // 200)
        for gx in range(g0x, g0x + WIDTH // 200 + 2):
            x = gx * 200 - cam.x
            pygame.draw.line(surf, WATER_DEEP, (x, 0), (x, HEIGHT), 1)
        for gy in range(g0y, g0y + HEIGHT // 200 + 2):
            y = gy * 200 - cam.y
            pygame.draw.line(surf, WATER_DEEP, (0, y), (WIDTH, y), 1)
        for land in LANDS:
            pts = [(x - cam.x, y - cam.y) for x, y in land]
            pygame.draw.polygon(surf, SHALLOW, pts, 40)
        for land in LANDS:
            pts = [(x - cam.x, y - cam.y) for x, y in land]
            pygame.draw.polygon(surf, LAND, pts)
            pygame.draw.polygon(surf, LAND_EDGE, pts, 2)
        for x, y, r, name in ROCKS:
            c = V(x, y) - cam
            pygame.draw.circle(surf, SHALLOW, c, r + 22)
            pygame.draw.circle(surf, (120, 110, 96), c, r)
            pygame.draw.circle(surf, LAND_EDGE, c, r, 2)
            if name:
                text(surf, name, 16, INK, c + V(0, r + 14), "center", bold=True, shadow=False)
        for s, p in (("POINT LOMA", (2290, 400)), ("SAN DIEGO", (3100, 400)), ("CORONADO", (2900, 1500)),
                     ("SAN DIEGO BAY", (2540, 200)), ("PACIFIC OCEAN", (900, 700))):
            text(surf, s, 22, INK, V(p) - cam, "center", bold=True, shadow=False)
        pygame.draw.rect(surf, (120, 100, 80), (2650 - cam.x, 220 - cam.y, 46, 60))
        text(surf, "Navy Pier", 14, INK, V(2620, 300) - cam, "midright", shadow=False)
        prev = V(300, 1000)
        for i, g in enumerate(GATES):
            d = g - prev
            prev = g
            right = V(-d.y, d.x).normalize()
            red, green = g + right * GATE_HALF, g - right * GATE_HALF
            done = i < self.gate
            cur = i == self.gate
            if cur:
                pygame.draw.line(surf, (60, 140, 220), green - cam, red - cam, 2)
            pygame.draw.circle(surf, (200, 50, 50) if not done else (200, 150, 150), red - cam, 9)
            pygame.draw.circle(surf, (40, 150, 70) if not done else (150, 200, 160), green - cam, 9)
            text(surf, str(i + 1), 16, INK, g - cam + V(0, -14), "center", bold=True, shadow=False)
        for i, p in enumerate(self.trail):
            pygame.draw.circle(surf, (235, 245, 250), p - cam, 2)
        for tr in self.traffic:
            tr.draw(surf, cam)
        sp = self.pos - cam
        hr = math.radians(self.head)
        pts = rot(SHIP_PTS, hr, sp)
        pygame.draw.polygon(surf, (90, 94, 100), pts)
        pygame.draw.polygon(surf, (30, 30, 34), pts, 2)
        pygame.draw.line(surf, (255, 255, 255), sp, sp + self.fwd() * (60 + self.speed), 1)
        if self.gate < len(GATES):
            g = GATES[self.gate] - cam
            if not surf.get_rect().inflate(-80, -80).collidepoint(g):
                d = (GATES[self.gate] - self.pos).normalize()
                chevron_trail(surf, sp + d * 130, d, 26, (40, 120, 210), self.t)
        self.draw_hud(surf)

    def draw_overview(self, surf):
        ov = self.overview
        x0, y0 = WIDTH - ov.get_width() - 16, 16
        surf.blit(ov, (x0, y0))

        def m(p):
            return V(x0 + (p.x - OV_ORIGIN.x) * OV_SCALE, y0 + (p.y - OV_ORIGIN.y) * OV_SCALE)

        for i, g in enumerate(GATES):
            col = (150, 170, 190) if i < self.gate else ((60, 140, 220) if i == self.gate else INK)
            pygame.draw.circle(surf, col, m(g), 4 if i == self.gate else 3)
        sp = m(self.pos)
        pygame.draw.circle(surf, (230, 60, 50), sp, 4)
        pygame.draw.line(surf, (230, 60, 50), sp, sp + self.fwd() * 10, 2)
        text(surf, "CHART", 13, INK, (x0 + 6, y0 + ov.get_height() + 4), shadow=False, bold=True)

    def draw_hud(self, surf):
        self.draw_overview(surf)
        text(surf, "CHAPTER 4: AT THE HELM", 22, (20, 40, 80), (24, 18), bold=True, shadow=False)
        text(surf, f"Steer through the channel buoys: {min(self.gate, len(GATES))}/{len(GATES)}", 18,
             (20, 40, 80), (24, 46), shadow=False)
        panel = pygame.Rect(20, HEIGHT - 150, 760, 130)
        alpha_rect(surf, HUD_BG, 225, panel, 10)
        # Engine order telegraph
        text(surf, "ENGINE ORDER (W/S)", 14, (200, 200, 200), (40, panel.y + 12), bold=True)
        for i, name in enumerate(ORDERS):
            r = pygame.Rect(40 + i * 58, panel.y + 34, 52, 34)
            pygame.draw.rect(surf, YELLOW if i == self.order else (50, 54, 62), r, border_radius=6)
            text(surf, name, 16, (20, 20, 20) if i == self.order else WHITE, r.center, "center", bold=True,
                 shadow=False)
        text(surf, f"SPEED {self.speed / SPEEDS[-1] * KNOTS[-1]:4.1f} kts", 18, WHITE, (40, panel.y + 84), bold=True)
        # Rudder
        cx = 470
        text(surf, "RUDDER (A/D)", 14, (200, 200, 200), (cx, panel.y + 12), "midtop", bold=True)
        bar = pygame.Rect(cx - 120, panel.y + 44, 240, 14)
        pygame.draw.rect(surf, (50, 54, 62), bar, border_radius=6)
        pygame.draw.rect(surf, (200, 60, 60), (bar.x, bar.y, bar.w / 2, bar.h), 1, border_radius=6)
        pygame.draw.rect(surf, (60, 180, 90), (bar.centerx, bar.y, bar.w / 2, bar.h), 1, border_radius=6)
        rx = bar.centerx + self.rudder * 116
        pygame.draw.polygon(surf, YELLOW, [(rx, bar.top - 4), (rx - 8, bar.bottom + 10), (rx + 8, bar.bottom + 10)])
        side = "LEFT" if self.rudder < -0.05 else ("RIGHT" if self.rudder > 0.05 else "AMIDSHIPS")
        text(surf, f"{abs(self.rudder) * 30:2.0f}° {side}", 16, WHITE, (cx, panel.y + 92), "center", bold=True)
        # Compass
        cc = V(690, panel.y + 66)
        pygame.draw.circle(surf, (30, 34, 40), cc, 48)
        pygame.draw.circle(surf, (200, 200, 200), cc, 48, 2)
        for d, s in ((0, "N"), (90, "E"), (180, "S"), (270, "W")):
            a = math.radians(d - 90)
            text(surf, s, 13, (200, 200, 200), cc + V(math.cos(a), math.sin(a)) * 37, "center", shadow=False)
        a = math.radians(self.head - 90)
        pygame.draw.line(surf, (255, 90, 60), cc, cc + V(math.cos(a), math.sin(a)) * 30, 3)
        text(surf, f"{int(self.head):03d}°", 14, WHITE, cc + V(0, 14), "center", bold=True, shadow=False)
        text(surf, "Esc: leave helm   Tab: skip", 13, (90, 100, 120), (WIDTH - 20, HEIGHT - 16), "midright",
             shadow=False)
        if self.msg and self.msg_t > 0:
            alpha_rect(surf, HUD_BG, 215, (WIDTH / 2 - 380, 160, 760, 44), 8)
            text(surf, self.msg, 18, (170, 230, 255), (WIDTH / 2, 182), "center", bold=True)
        if self.toast:
            text(surf, self.toast[0], 22, (200, 40, 30), (WIDTH / 2, HEIGHT / 2 - 120), "center", bold=True)
