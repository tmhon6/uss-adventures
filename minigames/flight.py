"""Scouting flight: catapult launch off the bow, fly out and photograph three
pirate boats, dodge storm clouds, and fly back to the approach point behind
the Midway with enough fuel.
"""
import math
import random

import pygame

from settings import *
from util import V, text, alpha_rect, alpha_circle, heading, chevron_trail, font
from entities import Particle
import art
import world
from world import SHIP_CENTER, LANE_START, LANE_DIR

CARRIER = V(3000, 3000)      # where the ship sits on the flight map
CSCALE = 0.2                 # deck art scale on the flight map
PSCALE = 0.42                # plane scale on the flight map
TARGETS = [V(1500, 1650), V(4550, 1900), V(4150, 4450)]
APPROACH = CARRIER + (LANE_START + LANE_DIR * -1500 - SHIP_CENTER) * CSCALE
PHOTO_RANGE = 210


def to_map(p):
    return CARRIER + (V(p) - SHIP_CENTER) * CSCALE


class Flight:
    def __init__(self, game):
        self.deck_small = pygame.transform.rotozoom(game.levels["deck"].surface, 0, CSCALE)
        self.phase = "launch"
        self.lpos = V(436, 380)
        self.lv = 0.0
        self.t = 0.0
        self.spin = 0.0
        self.cam = V()
        self.reset_flight()

    def reset_flight(self):
        self.pos = to_map((436, 60))
        self.head = 0.0
        self.speed = 230.0
        self.fuel = 100.0
        self.photos = []
        self.flash = 0.0
        self.toast = None
        self.storm_t = 0.0
        self.shake = 0.0
        self.fail = None
        self.done_t = None
        self.boats = [{"c": V(c), "a": random.uniform(0, 6.28), "pos": V(c), "fleeing": False, "head": 0.0}
                      for c in TARGETS]
        rnd = random.Random(5)
        self.storms = [{"pos": V(p), "r": r, "vel": V(rnd.uniform(-12, 12), rnd.uniform(-12, 12)),
                        "puffs": [(V(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6)) * r, rnd.uniform(0.45, 0.75) * r)
                                  for _ in range(7)]}
                       for p, r in (((2250, 2300), 300), ((3800, 2600), 260), ((3600, 4000), 320),
                                    ((1800, 1000), 240))]
        self.clouds = [V(rnd.uniform(0, 6000), rnd.uniform(0, 6000)) for _ in range(60)]
        self.islands = [(V(900, 3200), 140), (V(5200, 3400), 110), (V(2700, 900), 90)]
        self.cam = self.pos - V(WIDTH / 2, HEIGHT / 2)

    def say(self, s, dur=2.4):
        self.toast = [s, dur]

    def next_goal(self):
        left = [i for i in range(3) if i not in self.photos]
        if left:
            return min((self.boats[i]["pos"] for i in left), key=lambda p: p.distance_to(self.pos))
        return APPROACH

    # --- update -----------------------------------------------------------------------
    def update(self, dt, game):
        self.t += dt
        self.spin += dt * 30
        if self.toast:
            self.toast[1] -= dt
            if self.toast[1] <= 0:
                self.toast = None
        if self.phase == "launch":
            self.update_launch(dt, game)
            return
        if self.fail or self.done_t is not None:
            if self.done_t is not None:
                self.done_t -= dt
                if self.done_t <= 0:
                    game.end_mini({"photos": len(self.photos), "fuel": self.fuel})
            return
        k = pygame.key.get_pressed()
        turn = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
        thr = (k[pygame.K_w] or k[pygame.K_UP]) - (k[pygame.K_s] or k[pygame.K_DOWN])
        self.speed = max(170.0, min(330.0, self.speed + thr * 140 * dt))
        in_storm = any(self.pos.distance_to(st["pos"]) < st["r"] * 0.8 for st in self.storms)
        self.head += turn * 1.6 * dt
        if in_storm:
            self.head += random.uniform(-1.6, 1.6) * dt
            self.shake = 6
            self.storm_t += dt
            if self.storm_t > 0.6:
                self.storm_t = 0
                self.say("Turbulence! Storms burn extra fuel. Fly around them!", 1.5)
        else:
            self.shake = max(0.0, self.shake - dt * 20)
        f = V(math.sin(self.head), -math.cos(self.head))
        self.pos += f * self.speed * dt
        self.fuel -= dt * (0.75 + (self.speed - 170) / 160 * 0.45) * (2.6 if in_storm else 1.0)
        self.flash = max(0.0, self.flash - dt)
        for st in self.storms:
            st["pos"] += st["vel"] * dt
        for i, b in enumerate(self.boats):
            if b["fleeing"]:
                d = (CARRIER - b["pos"]).normalize()
                b["pos"] += d * 90 * dt
                b["head"] = heading(d)
            else:
                b["a"] += dt * 0.5
                old = V(b["pos"])
                b["pos"] = b["c"] + V(math.cos(b["a"]), math.sin(b["a"])) * 70
                b["head"] = heading(b["pos"] - old)
            if random.random() < dt * 8:
                back = b["pos"] - V(math.sin(b["head"]), -math.cos(b["head"])) * 16
                game.water_fx.append(Particle(back, V(), 1.4, WHITE, 3, kind="foam"))
        if self.fuel <= 0:
            self.fuel = 0
            self.fail = "OUT OF FUEL! A rescue helicopter fished you out of the water."
        if len(self.photos) == 3 and self.pos.distance_to(APPROACH) < 170:
            self.done_t = 1.2
            self.say("Midway, Greyhound 41: three photos, on approach!", 2)
        target = self.pos + f * 120 - V(WIDTH / 2, HEIGHT / 2)
        self.cam += (target - self.cam) * min(1.0, dt * 4)
        game.update_effects(dt)

    def update_launch(self, dt, game):
        self.lv = min(1600.0, self.lv + 1500 * dt)
        self.lpos.y -= self.lv * dt
        for _ in range(3):
            game.particles.append(Particle(V(436 + random.uniform(-8, 8), self.lpos.y + 70),
                                           V(random.uniform(-40, 40), random.uniform(20, 80)), 0.9,
                                           (235, 235, 240), 10, drag=1.5, kind="smoke", grow=26))
        game.cam += (self.lpos - V(WIDTH / 2, HEIGHT / 2) - game.cam) * min(1.0, dt * 6)
        game.add_shake(3)
        game.update_effects(dt)
        if self.lpos.y < -260:
            self.phase = "fly"
            game.particles.clear()
            self.say("Airborne! Find the pirate boats in the search areas and photograph them.", 3.5)

    def handle_event(self, ev, game):
        if ev.type != pygame.KEYDOWN:
            return
        if self.fail and ev.key in (pygame.K_r, pygame.K_RETURN):
            self.reset_flight()
            return
        if ev.key == pygame.K_TAB:
            self.photos = [0, 1, 2]
            self.pos = V(APPROACH)
            self.phase = "fly"
            self.done_t = 0.5
            return
        if ev.key == pygame.K_SPACE and self.phase == "fly" and not self.fail:
            for i, b in enumerate(self.boats):
                if i not in self.photos and b["pos"].distance_to(self.pos) < PHOTO_RANGE:
                    self.photos.append(i)
                    b["fleeing"] = True
                    self.flash = 0.25
                    n = len(self.photos)
                    self.say(f"SNAP! Pirate boat {n}/3 photographed." +
                             (" Now head home to the Midway!" if n == 3 else ""), 3)
                    return
            self.say("Nothing in the viewfinder. Get closer to a pirate boat!", 1.8)

    # --- draw ---------------------------------------------------------------------------
    def draw(self, surf, game):
        if self.phase == "launch":
            cam = game.draw_level(surf, show_player=False, show_plane=False)
            p = self.lpos - cam
            game.shadow.fill((0, 0, 0, 0))
            lift = max(0.0, (300 - self.lpos.y) / 600)
            art.draw_c2(surf, p, 0.0, 1.0 + lift * 0.3, self.spin, game.shadow, (10 + lift * 40, 12 + lift * 30))
            surf.blit(game.shadow, (0, 0))
            art.draw_c2(surf, p, 0.0, 1.0 + lift * 0.3, self.spin)
            for q in game.particles:
                q.draw(surf, cam)
            text(surf, "LAUNCH!", 64, YELLOW, (WIDTH / 2, HEIGHT * 0.25), "center", bold=True)
            return
        cam = self.cam + V(random.uniform(-1, 1), random.uniform(-1, 1)) * self.shake
        world.draw_ocean(surf, cam, game.t)
        for p in game.water_fx:
            p.draw(surf, cam)
        for c, r in self.islands:
            pygame.draw.circle(surf, (230, 214, 160), c - cam, r + 14)
            pygame.draw.circle(surf, (90, 150, 80), c - cam, r)
        ship_tl = CARRIER - SHIP_CENTER * CSCALE - cam
        surf.blit(self.deck_small, ship_tl)
        for i, tgt in enumerate(TARGETS):
            if i not in self.photos:
                c = tgt - cam
                for k in range(16):
                    a = k / 16 * math.tau + self.t * 0.3
                    pygame.draw.arc(surf, YELLOW, (c.x - 230, c.y - 230, 460, 460), a, a + 0.18, 2)
                text(surf, "SEARCH AREA", 16, YELLOW, c + V(0, -244), "center", bold=True)
        for b in self.boats:
            art.draw_boat(surf, b["pos"] - cam, b["head"], self.t, scale=0.55)
        if len(self.photos) == 3:
            a = APPROACH - cam
            pygame.draw.circle(surf, GREEN, a, 170, 3)
            text(surf, "APPROACH", 16, GREEN, a + V(0, -184), "center", bold=True)
        sp = self.pos - cam
        game.shadow.fill((0, 0, 0, 0))
        art.c2_shadow(game.shadow, sp, self.head, PSCALE, (40, 46))
        surf.blit(game.shadow, (0, 0))
        art.draw_c2(surf, sp, self.head, PSCALE, self.spin)
        for c in self.clouds:
            cp = c - cam * 1.15
            cp = V(cp.x % 6000 - 2000, cp.y % 6000 - 2000)
            if -100 < cp.x < WIDTH + 100 and -100 < cp.y < HEIGHT + 100:
                alpha_circle(surf, (255, 255, 255), 70, cp, 40)
                alpha_circle(surf, (255, 255, 255), 60, cp + V(30, 10), 30)
        for st in self.storms:
            for off, r in st["puffs"]:
                alpha_circle(surf, (60, 64, 76), 120, st["pos"] + off - cam, r)
            if random.random() < 0.01:
                alpha_circle(surf, (255, 255, 230), 160, st["pos"] - cam, st["r"] * 0.5)
        if self.flash > 0:
            alpha_rect(surf, WHITE, 255 * self.flash / 0.25, (0, 0, WIDTH, HEIGHT))
        self.draw_hud(surf, cam)

    def draw_hud(self, surf, cam):
        text(surf, "CHAPTER 1, LEVEL 1: SCOUTING FLIGHT", 20, YELLOW, (20, 16), bold=True)
        text(surf, "A / D turn    W / S speed    SPACE take photo    (Tab: skip)", 16, WHITE, (20, 42))
        alpha_rect(surf, HUD_BG, 190, (16, 70, 300, 92), 8)
        text(surf, "FUEL", 15, WHITE, (28, 82), bold=True)
        r = pygame.Rect(80, 82, 220, 14)
        pygame.draw.rect(surf, (30, 30, 34), r, border_radius=4)
        fc = GREEN if self.fuel > 40 else (YELLOW if self.fuel > 20 else RED)
        pygame.draw.rect(surf, fc, (r.x, r.y, r.w * self.fuel / 100, r.h), border_radius=4)
        text(surf, f"SPEED {int(self.speed * 0.9)} kts", 15, WHITE, (28, 106), bold=True)
        text(surf, "PHOTOS", 15, WHITE, (28, 132), bold=True)
        for i in range(3):
            fr = pygame.Rect(100 + i * 44, 126, 36, 28)
            pygame.draw.rect(surf, (240, 240, 230), fr, border_radius=3)
            pygame.draw.rect(surf, (60, 90, 120) if i < len(self.photos) else (70, 70, 70), fr.inflate(-6, -6))
            if i < len(self.photos):
                art.draw_boat(surf, fr.center, math.pi / 2, self.t, scale=0.3)
        # radar
        rc = V(WIDTH - 110, 110)
        pygame.draw.circle(surf, (14, 40, 26), rc, 90)
        pygame.draw.circle(surf, (60, 200, 110), rc, 90, 2)
        rs = 90 / 3000

        def rp(p):
            d = (p - self.pos) * rs
            if d.length() > 86:
                d = d.normalize() * 86
            return rc + d

        for st in self.storms:
            pygame.draw.circle(surf, (90, 96, 110), rp(st["pos"]), max(3, st["r"] * rs))
        for i, b in enumerate(self.boats):
            if i not in self.photos:
                pygame.draw.circle(surf, (255, 90, 70), rp(b["pos"]), 4)
        pygame.draw.rect(surf, (230, 230, 230), (*(rp(CARRIER) - V(3, 6)), 6, 12))
        if len(self.photos) == 3:
            pygame.draw.circle(surf, GREEN, rp(APPROACH), 4)
        pygame.draw.circle(surf, YELLOW, rc, 4)
        text(surf, "RADAR", 13, (90, 220, 130), (rc.x, rc.y + 100), "center", bold=True)
        # goal arrow
        goal = self.next_goal()
        d = goal - self.pos
        dist = d.length()
        if dist > 240:
            d = d.normalize()
            sp = self.pos - cam
            home = len(self.photos) == 3
            col = GREEN if home else YELLOW
            chevron_trail(surf, sp + d * 115, d, 26, col, self.t)
            name = "APPROACH POINT" if home else "PIRATE BOAT"
            label = f"{name}  {dist / 300:.1f} nm"
            tw, th = font(16, True).size(label)
            lp = sp + d * (160 + abs(d.x) * tw / 2 + abs(d.y) * th / 2 + 8)
            lp.x = max(80, min(WIDTH - 80, lp.x))
            lp.y = max(70, min(HEIGHT - 110, lp.y))
            text(surf, label, 16, col, lp, "center", bold=True)
        if self.toast:
            alpha_rect(surf, HUD_BG, 210, (WIDTH / 2 - 360, HEIGHT - 80, 720, 44), 8)
            text(surf, self.toast[0], 19, (170, 230, 255), (WIDTH / 2, HEIGHT - 58), "center", bold=True)
        if self.fail:
            alpha_rect(surf, BLACK, 170, (0, 0, WIDTH, HEIGHT))
            text(surf, self.fail, 30, (255, 120, 100), (WIDTH / 2, HEIGHT / 2 - 20), "center", bold=True)
            text(surf, "Press R to fly the mission again", 24, WHITE, (WIDTH / 2, HEIGHT / 2 + 26), "center")
