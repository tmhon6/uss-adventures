"""Pirate Attack: a shooting gallery from the deck-edge gun, looking out to sea.

Pirate boats and jet skis race across the water: hit enough of them in each
wave to pass it. Grappling hooks land on the rail in front of you: shoot them
before a pirate climbs aboard. Don't shoot dolphins, gulls or fishing boats!
"""
import math
import random

import pygame

from settings import *
from util import V, text, alpha_rect, alpha_circle, lerp_color
import art

HORIZON = 250
RAIL_Y = 640
WAVES = [
    {"pirates": 6, "need": 4, "speed": 1.0, "grapples": 0, "dolphins": 1, "fishing": 0, "jetskis": 0, "big": 0},
    {"pirates": 7, "need": 5, "speed": 1.15, "grapples": 3, "dolphins": 2, "fishing": 1, "jetskis": 1, "big": 0},
    {"pirates": 6, "need": 7, "speed": 1.3, "grapples": 4, "dolphins": 2, "fishing": 1, "jetskis": 3, "big": 1},
]
MAG = 6
# Player two (Yellowy) is made for little hands: a big crosshair that hits any pirate it touches,
# a gentle pull toward the nearest pirate, no ammo to run out of, and shots that never hurt the
# dolphins, gulls or fishermen.
EASY_REACH = 70          # how far from the crosshair's middle a pirate still gets hit
EASY_SPEED = 380         # crosshair speed with the arrow keys (Bob's mouse is as fast as you like)
EASY_PULL = 160          # how fast the crosshair drifts toward a nearby pirate
EASY_PULL_RANGE = 170
P2_FIRE = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_RCTRL, pygame.K_SLASH, pygame.K_RSHIFT)


def depth_y(d):
    return HORIZON + 18 + d * 300


def depth_scale(d):
    return 0.45 + d * 1.15


class Target:
    """kind: pirate | big | jetski | dolphin | fishing | gull | grapple"""

    def __init__(self, kind, speed_mult):
        self.kind = kind
        self.t = random.uniform(0, 5)
        self.alive = True
        self.dead_t = None
        self.flash = 0.0
        self.hp = 2 if kind == "big" else 1
        self.fx = random.choice((-1, 1))
        self.d = {"pirate": random.uniform(0.15, 0.85), "big": random.uniform(0.1, 0.4),
                  "jetski": random.uniform(0.35, 0.95), "dolphin": random.uniform(0.3, 0.9),
                  "fishing": random.uniform(0.2, 0.7), "gull": 0.0, "grapple": 1.0}[kind]
        base = {"pirate": 110, "big": 60, "jetski": 230, "dolphin": 140, "fishing": 70, "gull": 120, "grapple": 0}[kind]
        self.speed = base * (0.6 + 0.6 * self.d) * speed_mult
        self.x = -120 if self.fx > 0 else WIDTH + 120
        self.y = depth_y(self.d)
        if kind == "gull":
            self.y = random.uniform(60, HORIZON - 40)
        if kind == "grapple":
            self.x = random.uniform(160, WIDTH - 160)
            self.timer = 3.4 / speed_mult
            self.speed = 0

    @property
    def pirate(self):
        return self.kind in ("pirate", "big", "jetski", "grapple")

    def scale(self):
        return 1.0 if self.kind in ("gull", "grapple") else depth_scale(self.d)

    def rect(self):
        s = self.scale()
        if self.kind == "grapple":
            climb = self.climb()
            return pygame.Rect(self.x - 26, RAIL_Y - 30 - climb * 40, 52, 60 + climb * 40)
        w, h = {"pirate": (70, 46), "big": (96, 80), "jetski": (46, 30), "dolphin": (60, 30),
                "fishing": (76, 48), "gull": (34, 16)}[self.kind]
        return pygame.Rect(self.x - w * s / 2, self.pos().y - h * s, w * s, h * s + 6 * s)

    def climb(self):
        return max(0.0, min(1.0, 1 - (self.timer - 0.2) / 1.6)) if self.kind == "grapple" else 0.0

    def pos(self):
        y = self.y + math.sin(self.t * 2.2) * 3 * self.scale()
        if self.kind == "dolphin":
            ph = (self.t * 1.6) % 2.0
            if ph < 1.0:
                y -= math.sin(ph * math.pi) * 70 * self.scale()
            else:
                y += 30  # underwater between jumps
        return V(self.x, y)

    def visible(self):
        if self.kind == "dolphin":
            return (self.t * 1.6) % 2.0 < 1.0
        return True

    def update(self, dt, game):
        self.t += dt
        self.flash -= dt
        if self.dead_t is not None:
            self.dead_t -= dt
            if self.dead_t <= 0:
                self.alive = False
            return None
        if self.kind == "grapple":
            self.timer -= dt
            if self.timer <= 0:
                self.alive = False
                return "boarded"
            return None
        self.x += self.fx * self.speed * dt
        if (self.fx > 0 and self.x > WIDTH + 140) or (self.fx < 0 and self.x < -140):
            self.alive = False
            return "escaped" if self.pirate else None
        return None

    def draw(self, surf, t):
        p = self.pos()
        s = self.scale()
        sinking = self.dead_t is not None
        if sinking:
            p = p + V(0, (1.0 - self.dead_t) * 40 * s)
        if self.kind == "grapple":
            hook = V(self.x, RAIL_Y - 8)
            pygame.draw.line(surf, (150, 110, 60), hook, (self.x + 10, HEIGHT), 3)
            pygame.draw.arc(surf, (90, 90, 96), (hook.x - 12, hook.y - 14, 24, 22), math.pi, math.tau, 4)
            pygame.draw.line(surf, (90, 90, 96), hook, hook + V(0, -16), 4)
            c = self.climb()
            if c > 0 and not sinking:
                head = V(self.x + 8, RAIL_Y + 30 - c * 60)
                pygame.draw.circle(surf, (214, 168, 128), head, 16)
                pygame.draw.arc(surf, (200, 30, 30), (head.x - 17, head.y - 20, 34, 30), 0, math.pi, 8)
                pygame.draw.circle(surf, (20, 20, 20), head + V(-5, 2), 3)
                pygame.draw.circle(surf, (20, 20, 20), head + V(6, 2), 3)
                pygame.draw.line(surf, (60, 30, 20), head + V(-6, 9), head + V(6, 9), 2)
            return
        if not self.visible() and not sinking:
            return
        flash = self.flash > 0
        if self.kind in ("pirate", "big"):
            art.draw_pirate_boat(surf, p, s, self.fx, t + self.t, flash, big=self.kind == "big")
        elif self.kind == "jetski":
            art.draw_jetski(surf, p, s, self.fx, t, flash)
        elif self.kind == "fishing":
            art.draw_fishing_boat(surf, p, s, self.fx, t)
        elif self.kind == "dolphin":
            ph = (self.t * 1.6) % 2.0
            ang = -self.fx * math.cos(min(1.0, ph) * math.pi) * 0.7
            art.draw_dolphin(surf, p, s, self.fx, ang)
        elif self.kind == "gull":
            art.draw_gull(surf, p, 1.0, self.t)
        if self.kind not in ("gull", "dolphin") and self.speed > 0 and not sinking:
            back = p + V(-self.fx * 34 * s, 2 * s)
            pygame.draw.line(surf, (230, 240, 250), back, back + V(-self.fx * 30 * s, 0), max(1, int(3 * s)))


class Gallery:
    def __init__(self, game):
        self.sky = pygame.Surface((WIDTH, HORIZON))
        for y in range(HORIZON):
            self.sky.fill(lerp_color((90, 150, 210), (200, 225, 240), y / HORIZON), (0, y, WIDTH, 1))
        self.sea = pygame.Surface((WIDTH, HEIGHT - HORIZON))
        for y in range(HEIGHT - HORIZON):
            self.sea.fill(lerp_color((60, 110, 150), (16, 58, 96), y / (HEIGHT - HORIZON)), (0, y, WIDTH, 1))
        self.wave_i = 0
        self.score = 0
        self.t = 0.0
        self.shooters = [{"id": 1, "pos": V(WIDTH * 0.4, 420)}]
        if game.player2:  # Yellowy gets a second gun, aimed with the arrow keys
            self.shooters.append({"id": 2, "pos": V(WIDTH * 0.6, 420), "easy": True})
        self.start_wave()

    def start_wave(self):
        w = WAVES[self.wave_i]
        self.targets = []
        self.hits = 0
        self.hearts = 3
        for sh in self.shooters:
            sh.update({"ammo": MAG, "reload_t": 0.0, "flash": 0.0, "recoil": 0.0})
        self.msg = None
        self.state = "intro"
        self.state_t = 2.2
        kinds = (["pirate"] * w["pirates"] + ["jetski"] * w["jetskis"] + ["big"] * w["big"] +
                 ["grapple"] * w["grapples"] + ["dolphin"] * w["dolphins"] + ["fishing"] * w["fishing"] +
                 ["gull"] * 3)
        random.shuffle(kinds)
        self.queue = []
        t = 0.5
        for k in kinds:
            self.queue.append((t, k))
            t += random.uniform(0.9, 1.8) / w["speed"]
        self.total = w["pirates"] + w["jetskis"] + w["big"] + w["grapples"]
        self.clock = 0.0

    def say(self, s, color=WHITE, dur=1.5):
        self.msg = [s, color, dur]

    # --- update ------------------------------------------------------------------------------
    def update(self, dt, game):
        self.t += dt
        for sh in self.shooters:
            sh["flash"] = max(0.0, sh["flash"] - dt)
            sh["recoil"] = max(0.0, sh["recoil"] - dt * 6)
            if sh["reload_t"] > 0:
                sh["reload_t"] -= dt
                if sh["reload_t"] <= 0:
                    sh["ammo"] = MAG
        self.shooters[0]["pos"] = V(pygame.mouse.get_pos())
        if len(self.shooters) > 1:
            k = pygame.key.get_pressed()
            mv = V(k[pygame.K_RIGHT] - k[pygame.K_LEFT], k[pygame.K_DOWN] - k[pygame.K_UP])
            p2 = self.shooters[1]
            p2["pos"] += mv * EASY_SPEED * dt
            near = self.nearest_pirate(p2["pos"], EASY_PULL_RANGE)
            if near is not None and self.state == "play":
                d = near.rect().center - p2["pos"]
                if d.length() > 4:
                    p2["pos"] += d.normalize() * min(d.length(), EASY_PULL * dt)
            p2["pos"].x = max(10, min(WIDTH - 10, p2["pos"].x))
            p2["pos"].y = max(60, min(HEIGHT - 80, p2["pos"].y))
        if self.msg:
            self.msg[2] -= dt
            if self.msg[2] <= 0:
                self.msg = None
        if self.state in ("intro", "passed", "failed"):
            self.state_t -= dt
            if self.state_t <= 0:
                if self.state == "intro":
                    self.state = "play"
                elif self.state == "passed":
                    if self.wave_i + 1 < len(WAVES):
                        self.wave_i += 1
                        self.start_wave()
                    else:
                        game.end_mini({"score": self.score})
                        return
            if self.state != "play":
                return
        self.clock += dt
        w = WAVES[self.wave_i]
        while self.queue and self.queue[0][0] <= self.clock:
            _, k = self.queue.pop(0)
            self.targets.append(Target(k, w["speed"]))
        for tg in self.targets:
            ev = tg.update(dt, game)
            if ev == "boarded":
                self.hearts -= 1
                game.add_shake(8)
                self.say("A pirate climbed aboard! The crew tossed him back in the sea.", (255, 140, 120), 2.0)
            elif ev == "escaped":
                self.say("One got away!", (255, 200, 140), 1.0)
        self.targets = [tg for tg in self.targets if tg.alive]
        if self.hearts <= 0:
            self.state, self.state_t = "failed", 1e9
        elif not self.queue and not self.targets:
            if self.hits >= w["need"]:
                self.state, self.state_t = "passed", 2.4
            else:
                self.state, self.state_t = "failed", 1e9
        game.update_effects(dt)

    def nearest_pirate(self, p, reach):
        """The closest pirate (boat, jet ski or grappling hook) within reach of point p."""
        best, best_d = None, reach
        for tg in self.targets:
            if not tg.pirate or tg.dead_t is not None or not tg.visible():
                continue
            r = tg.rect()
            cx, cy = max(r.left, min(p[0], r.right)), max(r.top, min(p[1], r.bottom))
            d = math.hypot(p[0] - cx, p[1] - cy)
            if d <= best_d:
                best, best_d = tg, d
        return best

    def shoot_easy(self, sh, game):
        sh["flash"] = 0.06
        sh["recoil"] = 1.0
        p = V(sh["pos"])
        hit = self.nearest_pirate(p, EASY_REACH)
        if hit is None:
            game.particles.append(_splash(p))
            return
        hit.hp -= 1
        hit.flash = 0.08
        if hit.hp <= 0:
            hit.dead_t = 1.0
            self.hits += 1
            self.score += 100
            self.say("Yellowy got one! +100", YELLOW, 1.0)
            from entities import Particle
            c = V(hit.rect().center)
            for i in range(10):
                a = i / 10 * math.tau
                game.particles.append(Particle(c, V(math.cos(a), math.sin(a)) * 220, 0.6, YELLOW, 6))

    def shoot(self, sh, game):
        if sh.get("easy"):
            if self.state == "play":
                self.shoot_easy(sh, game)
            return
        if self.state != "play" or sh["reload_t"] > 0:
            return
        if sh["ammo"] <= 0:
            self.reload(sh)
            return
        sh["ammo"] -= 1
        sh["flash"] = 0.06
        sh["recoil"] = 1.0
        p = V(sh["pos"])
        hit = None
        for tg in sorted(self.targets, key=lambda x: -x.d):  # nearest first
            if tg.dead_t is None and tg.visible() and tg.rect().collidepoint(p):
                hit = tg
                break
        if hit is None:
            game.particles.append(_splash(p))
        elif hit.pirate:
            hit.hp -= 1
            hit.flash = 0.08
            if hit.hp <= 0:
                hit.dead_t = 1.0
                self.hits += 1
                self.score += 100 if hit.kind != "jetski" else 150
                self.say("+100" if hit.kind != "jetski" else "+150", GREEN, 0.6)
                if hit.kind == "grapple":
                    self.say("Rope cut! SPLASH!", GREEN, 1.0)
        else:
            names = {"dolphin": "the dolphins", "fishing": "the fishermen", "gull": "the seagulls"}
            if hit.kind == "gull":
                self.say("Leave the seagulls alone!", (255, 200, 140), 1.2)
                hit.fx *= -1
                hit.speed *= 1.8
            else:
                self.hearts -= 1
                hit.flash = 0.2
                self.say(f"Hey! Not {names[hit.kind]}!", (255, 120, 100), 1.6)
        if sh["ammo"] == 0:
            self.reload(sh)

    @staticmethod
    def reload(sh):
        if sh["reload_t"] <= 0 and sh["ammo"] < MAG:
            sh["reload_t"] = 0.9

    def handle_event(self, ev, game):
        p1 = self.shooters[0]
        p2 = self.shooters[1] if len(self.shooters) > 1 else None
        if ev.type == pygame.MOUSEBUTTONDOWN:
            p1["pos"] = V(ev.pos)
            if ev.button == 1:
                self.shoot(p1, game)
            elif ev.button == 3:
                self.reload(p1)
        elif ev.type == pygame.KEYDOWN:
            if self.state == "failed" and ev.key in (pygame.K_r, pygame.K_RETURN):
                self.start_wave()
            elif ev.key == pygame.K_r:
                self.reload(p1)
            elif p2 and ev.key in P2_FIRE:
                self.shoot(p2, game)
            elif ev.key == pygame.K_TAB:
                game.end_mini({"score": self.score})

    # --- draw ------------------------------------------------------------------------------------
    def draw(self, surf, game):
        surf.blit(self.sky, (0, 0))
        pygame.draw.circle(surf, (255, 240, 200), (1040, 90), 40)
        for i in range(4):
            cx = (i * 380 + self.t * 12) % (WIDTH + 300) - 150
            for dx, dy, r in ((0, 0, 28), (26, 6, 22), (-24, 8, 20)):
                pygame.draw.circle(surf, (245, 248, 252), (cx + dx, 80 + i * 30 % 90 + dy), r)
        surf.blit(self.sea, (0, HORIZON))
        pygame.draw.polygon(surf, (70, 100, 90), [(80, HORIZON), (160, HORIZON - 26), (230, HORIZON - 14), (300, HORIZON)])
        for band in range(9):
            y = HORIZON + 14 + band ** 1.6 * 9
            off = (self.t * (10 + band * 8)) % 80
            for x in range(-80, WIDTH + 80, 80):
                pygame.draw.line(surf, lerp_color((120, 170, 210), (40, 90, 140), band / 9),
                                 (x + off, y), (x + off + 26 + band * 3, y), 2)
        for tg in sorted(self.targets, key=lambda x: x.d):
            if tg.kind != "grapple":
                tg.draw(surf, self.t)
        for p in game.particles:
            p.draw(surf, V())
        # deck edge and rail in the foreground
        pygame.draw.rect(surf, (74, 78, 84), (0, RAIL_Y + 12, WIDTH, HEIGHT - RAIL_Y))
        pygame.draw.line(surf, (150, 154, 160), (0, RAIL_Y), (WIDTH, RAIL_Y), 6)
        for x in range(0, WIDTH, 90):
            pygame.draw.line(surf, (130, 134, 140), (x, RAIL_Y), (x, RAIL_Y + 30), 5)
        for tg in self.targets:
            if tg.kind == "grapple":
                tg.draw(surf, self.t)
        for sh in self.shooters:
            mx, my = sh["pos"]
            base = V(WIDTH / 2 if len(self.shooters) == 1 else (WIDTH * 0.38 if sh["id"] == 1 else WIDTH * 0.62),
                     HEIGHT + 20)
            d = (V(mx, my) - base)
            d = d.normalize() if d.length_squared() else V(0, -1)
            tip = base + d * (190 - sh["recoil"] * 14)
            pygame.draw.line(surf, (40, 42, 46), base, tip, 26)
            pygame.draw.line(surf, (90, 94, 100) if sh["id"] == 1 else (200, 170, 60), base, tip, 12)
            if sh["flash"] > 0:
                pygame.draw.circle(surf, (255, 220, 120), tip + d * 14, 22)
                pygame.draw.circle(surf, (255, 250, 220), tip + d * 14, 11)
            if sh.get("easy"):
                pulse = 1 + 0.06 * math.sin(self.t * 6)
                alpha_circle(surf, YELLOW, 50, (mx, my), EASY_REACH * pulse)
                pygame.draw.circle(surf, YELLOW, (mx, my), EASY_REACH * pulse, 4)
                pygame.draw.circle(surf, (255, 255, 255), (mx, my), 6)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    pygame.draw.line(surf, YELLOW, (mx + dx * 20, my + dy * 20), (mx + dx * 50, my + dy * 50), 4)
                continue
            col = (255, 90, 80) if sh["reload_t"] > 0 else (WHITE if sh["id"] == 1 else YELLOW)
            pygame.draw.circle(surf, col, (mx, my), 16, 2)
            pygame.draw.circle(surf, col, (mx, my), 2)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pygame.draw.line(surf, col, (mx + dx * 10, my + dy * 10), (mx + dx * 24, my + dy * 24), 2)
        self.draw_hud(surf)

    def draw_hud(self, surf):
        w = WAVES[self.wave_i]
        text(surf, "CHAPTER 1, LEVEL 4: PIRATE ATTACK", 20, YELLOW, (20, 14), bold=True)
        text(surf, "Click to shoot    Right click / R reload    Don't hit friendlies!    (Tab: skip)", 15, WHITE, (20, 40))
        alpha_rect(surf, HUD_BG, 190, (16, HEIGHT - 70, 430, 54), 8)
        text(surf, f"WAVE {self.wave_i + 1}/{len(WAVES)}", 18, WHITE, (30, HEIGHT - 60), bold=True)
        text(surf, f"HITS {self.hits}/{w['need']} needed", 18, GREEN if self.hits >= w["need"] else WHITE,
             (150, HEIGHT - 60), bold=True)
        text(surf, f"SCORE {self.score}", 18, YELLOW, (320, HEIGHT - 60), bold=True)
        for k, sh in enumerate(self.shooters):
            x0 = 30 + k * 210
            if len(self.shooters) > 1:
                text(surf, "BOB" if sh["id"] == 1 else "YELLOWY", 12, WHITE, (x0, HEIGHT - 32), bold=True)
                x0 += 64 if sh["id"] == 2 else 34
            if sh.get("easy"):
                text(surf, "FIRE AWAY!", 13, YELLOW, (x0, HEIGHT - 32), bold=True)
                continue
            for i in range(MAG):
                c = YELLOW if i < sh["ammo"] else (60, 60, 60)
                pygame.draw.rect(surf, c, (x0 + i * 14, HEIGHT - 34, 9, 16), border_radius=3)
            if sh["reload_t"] > 0:
                text(surf, "RELOAD", 13, (255, 140, 120), (x0 + 90, HEIGHT - 32), bold=True)
        if len(self.shooters) > 1:
            text(surf, "Yellowy: arrows to aim, Enter or Space to fire!", 14, YELLOW, (WIDTH - 20, HEIGHT - 20),
                 "bottomright", bold=True)
        for i in range(3):
            c = (230, 60, 70) if i < self.hearts else (70, 70, 70)
            x = WIDTH - 40 - i * 34
            pygame.draw.circle(surf, c, (x - 6, 26), 8)
            pygame.draw.circle(surf, c, (x + 6, 26), 8)
            pygame.draw.polygon(surf, c, [(x - 14, 29), (x + 14, 29), (x, 44)])
        if self.msg:
            text(surf, self.msg[0], 26, self.msg[1], (WIDTH / 2, 150), "center", bold=True)
        if self.state == "intro":
            text(surf, f"WAVE {self.wave_i + 1}", 64, YELLOW, (WIDTH / 2, HEIGHT / 2 - 60), "center", bold=True)
            text(surf, f"Sink at least {w['need']} of {self.total} pirates", 26, WHITE, (WIDTH / 2, HEIGHT / 2), "center")
        elif self.state == "passed":
            text(surf, "WAVE CLEARED!", 64, GREEN, (WIDTH / 2, HEIGHT / 2 - 40), "center", bold=True)
        elif self.state == "failed":
            alpha_rect(surf, BLACK, 150, (0, 0, WIDTH, HEIGHT))
            why = "The pirates got aboard!" if self.hearts <= 0 else f"Only {self.hits} of {w['need']} hit."
            text(surf, why, 48, (255, 120, 100), (WIDTH / 2, HEIGHT / 2 - 40), "center", bold=True)
            text(surf, "Press R to try this wave again", 26, WHITE, (WIDTH / 2, HEIGHT / 2 + 16), "center")


def _splash(p):
    from entities import Particle
    return Particle(p, V(), 0.5, (230, 240, 255), 6, kind="ring", grow=50)
