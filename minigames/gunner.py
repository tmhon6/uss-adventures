"""Finale: man the port-side deck gun and drive off the Kraken.

Tentacles reach for the deck: a red circle shows where one will slam. Shoot a
tentacle while it's reaching to block it (big damage to the Kraken), or after
it slams. Shoot down ink blobs before they hit the gun. Crabs climb aboard
once the Kraken gets angry. Don't let ship integrity reach zero.
"""
import math
import random

import pygame

from settings import *
from util import V, text, alpha_rect, alpha_circle, heading
from entities import Particle
import art

CAM = V(-470, 1160)
GUN = V(190, 1530)
GUN2 = V(250, 1720)  # Yellowy's mount, when a second player is in
KRAKEN_POS = V(-230, 1500)
PURPLE_DARK = (60, 20, 70)


class Tentacle:
    def __init__(self, kraken, target, warn):
        self.k = kraken
        self.target = V(target)
        self.warn = warn
        self.state = "reach"
        self.timer = warn
        self.hp = 4
        self.ext = 0.0
        self.flash = 0.0
        self.t = random.uniform(0, 6)
        self.bend = random.choice((-1, 1))
        self.alive = True

    def base(self):
        d = self.target - self.k.pos
        return self.k.pos + d.normalize() * self.k.r * 0.7

    def points(self, n=18):
        b = self.base()
        d = self.target - b
        length = d.length() or 1.0
        perp = V(-d.y, d.x) / length
        tip = b + d * self.ext
        sway = 1.0 if self.state == "reach" else 0.4
        pts = []
        for i in range(n + 1):
            u = i / n
            bend = math.sin(u * math.pi) * length * 0.15 * self.bend + math.sin(self.t * 4 + u * 7) * 12 * u * sway
            pts.append(b + (tip - b) * u + perp * bend * max(0.3, self.ext))
        return pts

    @staticmethod
    def radius_at(u):
        return 28 * (1 - u) + 10

    def hit_test(self, p, r):
        if self.state not in ("reach", "down") or self.ext < 0.15:
            return False
        pts = self.points(10)
        for i in range(2, 11):
            if p.distance_to(pts[i]) < self.radius_at(i / 10) + r:
                return True
        return False

    def hit(self, game, mini):
        self.hp -= 1
        self.flash = 0.06
        if self.hp <= 0:
            blocked = self.state == "reach"
            self.state, self.timer = "retract", 0.4
            self.k.hurt(14 if blocked else 8)
            for q in self.points(8)[3:]:
                game.burst(q, PURPLE, 4, 160, 6)
            mini.float(self.points(8)[-1], "BLOCKED!" if blocked else "SEVERED!", (230, 170, 255))

    def update(self, dt, game, mini):
        self.t += dt
        self.flash -= dt
        self.timer -= dt
        if self.state == "reach":
            self.ext = min(0.72, self.ext + dt * 0.72 / self.warn * 1.4)
            if self.timer <= 0:
                self.state, self.timer = "slam", 0.14
        elif self.state == "slam":
            self.ext = min(1.0, self.ext + dt / 0.14)
            if self.timer <= 0:
                self.ext = 1.0
                self.state, self.timer = "down", 1.7
                on_gun = self.target.distance_to(GUN) < 70
                mini.damage(16 if on_gun else 12, self.target)
                game.burst(self.target, (210, 210, 220), 14, 260, 5)
                game.particles.append(Particle(self.target, V(), 0.4, WHITE, 20, kind="ring", grow=160))
                mini.scare_crew(self.target)
        elif self.state == "down":
            if self.timer <= 0:
                self.state, self.timer = "retract", 0.5
        elif self.state == "retract":
            self.ext = max(0.0, self.ext - dt / 0.5)
            if self.ext <= 0:
                self.alive = False

    def draw(self, surf, cam):
        if self.state == "reach":
            k = 1 - max(0.0, self.timer) / self.warn
            tp = self.target - cam
            alpha_circle(surf, (230, 40, 40), 40 + 100 * k, tp, 60 * (0.3 + 0.7 * k))
            alpha_circle(surf, (255, 90, 90), 230, tp, 60, 3)
        pts = self.points()
        n = len(pts) - 1
        col = WHITE if self.flash > 0 else PURPLE
        for i, q in enumerate(pts):
            pygame.draw.circle(surf, PURPLE_DARK, q - cam, self.radius_at(i / n) + 3)
        for i, q in enumerate(pts):
            pygame.draw.circle(surf, col, q - cam, self.radius_at(i / n))
        for i in range(2, n, 2):
            d = pts[i + 1] - pts[i - 1]
            if d.length_squared() == 0:
                continue
            perp = V(-d.y, d.x).normalize()
            r = self.radius_at(i / n)
            pygame.draw.circle(surf, (230, 170, 205), pts[i] + perp * r * 0.45 - cam, max(2, r * 0.25))


class Kraken:
    def __init__(self):
        self.pos = V(KRAKEN_POS)
        self.r = 125
        self.hp = self.max_hp = 300
        self.rise = 0.0
        self.dying = 0.0
        self.flash = 0.0
        self.t = 0.0

    @property
    def rage(self):
        return 0 if self.hp > self.max_hp * 0.6 else (1 if self.hp > self.max_hp * 0.3 else 2)

    def hurt(self, dmg):
        if self.dying > 0:
            return
        self.hp = max(0, self.hp - dmg)
        self.flash = 0.06
        if self.hp <= 0:
            self.dying = 3.5

    def draw(self, surf, cam, look_at):
        k = self.rise if self.dying <= 0 else max(0.0, self.dying / 3.5)
        if k <= 0:
            return
        p = self.pos - cam + V(0, (1 - k) * 40)
        r = self.r * (0.55 + 0.45 * k)
        col = WHITE if self.flash > 0 else ((146, 42, 96) if self.rage == 2 else (112, 48, 130))
        alpha_circle(surf, (8, 16, 34), 140 * k, p, r * 1.6)
        for i in range(5):
            a0 = math.pi * (0.55 + i * 0.22)
            for j in range(9):
                u = j / 8
                a = a0 + math.sin(self.t * 2 + i + u * 3) * 0.35 * u
                pygame.draw.circle(surf, PURPLE_DARK, p + V(math.cos(a), math.sin(a)) * (r * 0.6 + u * r * 1.3),
                                   (1 - u) * r * 0.2 + 4)
        mant = pygame.Rect(0, 0, r * 2.3, r * 1.5)
        mant.midright = (p.x + r * 0.4, p.y)
        pygame.draw.ellipse(surf, PURPLE_DARK, mant.inflate(6, 6))
        pygame.draw.ellipse(surf, col, mant)
        pygame.draw.circle(surf, col, p, r * 0.85)
        for ox, oy, sr in ((-0.9, -0.3, 0.12), (-1.3, 0.2, 0.09), (-0.5, 0.4, 0.1), (-0.2, -0.5, 0.08)):
            pygame.draw.circle(surf, (170, 100, 180), p + V(ox, oy) * r, sr * r)
        look = (look_at - self.pos)
        look = look.normalize() if look.length_squared() else V(1, 0)
        iris = (230, 50, 40) if self.rage == 2 else (240, 200, 40)
        for sy in (-1, 1):
            e = p + V(r * 0.35, sy * r * 0.38)
            pygame.draw.circle(surf, (245, 240, 220), e, r * 0.2)
            pygame.draw.circle(surf, iris, e + look * r * 0.05, r * 0.15)
            slit = pygame.Rect(0, 0, r * 0.06, r * 0.22)
            slit.center = e + look * r * 0.07
            pygame.draw.ellipse(surf, (10, 10, 10), slit)


class Gunner:
    def __init__(self, game):
        self.reset(game)

    def reset(self, game):
        self.k = Kraken()
        self.tentacles = []
        self.ink = []      # [pos, vel]
        self.shells = []   # [pos, vel, life]
        self.crabs = []    # dicts
        self.integrity = 100.0
        self.heat = 0.0
        self.overheat = False
        self.fire_cd = 0.0
        self.tent_cd = 2.5
        self.ink_cd = 6.0
        self.crab_cd = 4.0
        self.splat = 0.0
        self.texts = []
        self.t = 0.0
        self.state = "rise"
        self.end_t = 0.0
        self.aim = V(-1, 0)
        self.p2 = game.player2 is not None
        self.cross2 = GUN2 - CAM + V(-260, -120)
        self.aim2 = V(-1, 0)
        self.heat2 = 0.0
        self.overheat2 = False
        self.fire_cd2 = 0.0
        game.set_level("deck")
        game.cam = V(CAM)

    def float(self, pos, s, color):
        self.texts.append([V(pos), s, color, 1.2])

    def damage(self, amt, at):
        if self.state != "fight":
            return
        self.integrity = max(0.0, self.integrity - amt)
        self.game.add_shake(10)
        self.float(at, f"-{amt}", (255, 120, 100))
        if self.integrity <= 0:
            self.state = "lost"

    def scare_crew(self, at):
        for n in self.game.npcs:
            if n.level == "deck" and n.pos.distance_to(at) < 120:
                away = (n.pos - at)
                away = away.normalize() if away.length_squared() else V(1, 0)
                tgt = self.game.levels["deck"].find_free(n.pos + away * 150 + V(random.uniform(-40, 40), 0), 13)
                n.target = tgt

    def pick_target(self, deck):
        if random.random() < 0.2:
            gun = random.choice((GUN, GUN2)) if self.p2 else GUN
            return V(gun) + V(random.uniform(-20, 20), random.uniform(-20, 20))
        for _ in range(30):
            p = V(random.uniform(220, 700), random.uniform(1220, 1830))
            if deck.inside(p.x, p.y, 20) and p.distance_to(GUN) > 90:
                return p
        return V(400, 1500)

    # --- update ----------------------------------------------------------------------------------
    def update(self, dt, game):
        self.game = game
        self.t += dt
        k = self.k
        k.t += dt
        k.flash -= dt
        game.cam = V(CAM)
        self.splat = max(0.0, self.splat - dt)
        for tx in self.texts:
            tx[0].y -= 30 * dt
            tx[3] -= dt
        self.texts = [tx for tx in self.texts if tx[3] > 0]
        if random.random() < dt * 2.5:
            a = random.uniform(0, math.tau)
            game.water_fx.append(Particle(k.pos + V(math.cos(a), math.sin(a)) * k.r * 1.1, V(), 1.4,
                                          (200, 220, 240), 10, kind="ring", grow=40))
        mouse = V(pygame.mouse.get_pos()) + CAM
        if (mouse - GUN).length_squared() > 1:
            self.aim = (mouse - GUN).normalize()
        for n in game.npcs:
            n.update(dt, game)
        game.update_effects(dt)

        if self.state == "rise":
            k.rise = min(1.0, k.rise + dt / 3.0)
            game.add_shake(5)
            if k.rise >= 1:
                self.state = "fight"
            return
        if self.state in ("lost", "won"):
            if self.state == "won":
                self.end_t -= dt
                if self.end_t <= 0:
                    game.end_mini({"integrity": self.integrity})
            return
        if k.dying > 0:
            k.dying -= dt
            if random.random() < dt * 12:
                game.burst(k.pos + V(random.uniform(-90, 90), random.uniform(-90, 90)), PURPLE, 8, 200, 7)
            for tt in self.tentacles:
                if tt.state != "retract":
                    tt.state, tt.timer = "retract", 0.5
            if k.dying <= 0:
                self.state = "won"
                self.end_t = 1.5
            self.update_tentacles(dt, game)
            return

        # Gun
        self.fire_cd -= dt
        self.heat = max(0.0, self.heat - 0.42 * dt)
        if self.overheat and self.heat < 0.35:
            self.overheat = False
        if pygame.mouse.get_pressed()[0] and self.fire_cd <= 0 and not self.overheat:
            self.fire_cd = 0.1
            self.heat += 0.065
            if self.heat >= 1:
                self.overheat = True
            d = self.aim.rotate(random.uniform(-2, 2))
            muzzle = GUN + self.aim * 40
            self.shells.append([muzzle, d * 950, 1.0])
            game.particles.append(Particle(muzzle, d * 80, 0.08, (255, 220, 120), 8))
        if self.p2:
            keys = pygame.key.get_pressed()
            self.cross2 += V(keys[pygame.K_RIGHT] - keys[pygame.K_LEFT],
                             keys[pygame.K_DOWN] - keys[pygame.K_UP]) * 560 * dt
            self.cross2.x = max(10, min(WIDTH - 10, self.cross2.x))
            self.cross2.y = max(10, min(HEIGHT - 10, self.cross2.y))
            d2 = self.cross2 + CAM - GUN2
            if d2.length_squared() > 1:
                self.aim2 = d2.normalize()
            self.fire_cd2 -= dt
            self.heat2 = max(0.0, self.heat2 - 0.42 * dt)
            if self.overheat2 and self.heat2 < 0.35:
                self.overheat2 = False
            if (keys[pygame.K_RETURN] or keys[pygame.K_RCTRL] or keys[pygame.K_SLASH]) and self.fire_cd2 <= 0 \
                    and not self.overheat2:
                self.fire_cd2 = 0.1
                self.heat2 += 0.065
                if self.heat2 >= 1:
                    self.overheat2 = True
                d = self.aim2.rotate(random.uniform(-2, 2))
                self.shells.append([GUN2 + self.aim2 * 40, d * 950, 1.0])
        self.update_shells(dt, game)

        # Kraken attacks
        rage = k.rage
        self.tent_cd -= dt
        limit = 1 + rage
        if self.tent_cd <= 0 and sum(1 for t in self.tentacles if t.state != "retract") < limit:
            self.tent_cd = (2.2, 1.7, 1.3)[rage]
            self.tentacles.append(Tentacle(k, self.pick_target(game.levels["deck"]), (2.2, 1.8, 1.5)[rage]))
        self.update_tentacles(dt, game)
        self.ink_cd -= dt
        if self.ink_cd <= 0:
            self.ink_cd = (6.0, 4.5, 3.5)[rage]
            base = (GUN - k.pos).normalize()
            for i in range(3 + rage):
                d = base.rotate((i - (2 + rage) / 2) * 8)
                self.ink.append([k.pos + d * k.r * 0.8, d * 170])
        for b in self.ink:
            b[0] += b[1] * dt
            if b[0].distance_to(GUN) < 30:
                b.append("hit")
                self.splat = 1.6
                self.damage(8, GUN)
        self.ink = [b for b in self.ink if len(b) == 2 and b[0].x < 900]
        if rage >= 1:
            self.crab_cd -= dt
            if self.crab_cd <= 0 and len(self.crabs) < 3:
                self.crab_cd = random.uniform(5, 8)
                y = random.uniform(1250, 1800)
                x = 70 + 210 * ((y - 1150) / 1300) + 24
                self.crabs.append({"pos": V(x, y), "hp": 3, "t": 0.0, "flash": 0.0})
                game.burst(V(x - 20, y), (220, 235, 255), 8, 140, 4)
        for c in self.crabs:
            c["t"] += dt
            c["flash"] -= dt
            d = GUN - c["pos"]
            if d.length() < 30:
                c["hp"] = 0
                self.damage(5, GUN)
            else:
                c["pos"] += d.normalize().rotate(math.sin(c["t"] * 3) * 40) * 50 * dt
        self.crabs = [c for c in self.crabs if c["hp"] > 0]

    def update_tentacles(self, dt, game):
        for tt in self.tentacles:
            tt.update(dt, game, self)
        self.tentacles = [tt for tt in self.tentacles if tt.alive]

    def update_shells(self, dt, game):
        k = self.k
        for s in self.shells:
            s[0] += s[1] * dt
            s[2] -= dt
            p = s[0]
            hit = False
            for tt in self.tentacles:
                if tt.hit_test(p, 4):
                    tt.hit(game, self)
                    hit = True
                    break
            if not hit:
                for b in self.ink:
                    if b[0].distance_to(p) < 14:
                        b.append("shot")
                        game.burst(b[0], (60, 20, 80), 6, 100, 4)
                        hit = True
                        break
            if not hit:
                for c in self.crabs:
                    if c["pos"].distance_to(p) < 20:
                        c["hp"] -= 1
                        c["flash"] = 0.08
                        if c["hp"] <= 0:
                            game.burst(c["pos"], (230, 120, 70), 10, 180, 5)
                        hit = True
                        break
            if not hit and k.rise >= 1 and p.distance_to(k.pos) < k.r * 0.9:
                k.hurt(1)
                game.burst(p, (200, 120, 220), 3, 100, 3, 0.2)
                hit = True
            if hit:
                s[2] = 0
        self.shells = [s for s in self.shells if s[2] > 0]

    def handle_event(self, ev, game):
        if ev.type == pygame.KEYDOWN:
            if self.state == "lost" and ev.key in (pygame.K_r, pygame.K_RETURN):
                self.reset(game)
            elif ev.key == pygame.K_TAB and self.state == "fight":
                self.k.hurt(self.k.hp)

    # --- draw --------------------------------------------------------------------------------------
    def draw(self, surf, game):
        k = self.k
        cam = game.draw_level(surf, show_player=False, under=lambda s, c: k.draw(s, c, GUN))
        for c in self.crabs:
            art.draw_crab(surf, c["pos"] - cam, heading(GUN - c["pos"]), c["t"], c["flash"] > 0, 0.9)
        for tt in self.tentacles:
            tt.draw(surf, cam)
        for b in self.ink:
            pygame.draw.circle(surf, (30, 10, 40), b[0] - cam, 11)
            pygame.draw.circle(surf, (70, 24, 90), b[0] - cam, 8)
        mounts = [(GUN, self.aim, (150, 156, 164))] + ([(GUN2, self.aim2, (220, 190, 70))] if self.p2 else [])
        for pos, aim, col in mounts:
            g = pos - cam
            pygame.draw.circle(surf, (60, 64, 70), g, 30)
            pygame.draw.circle(surf, (110, 116, 124), g, 24)
            pygame.draw.line(surf, (40, 42, 46), g, g + aim * 44, 10)
            pygame.draw.line(surf, col, g, g + aim * 42, 4)
            pygame.draw.circle(surf, (80, 84, 92), g, 12)
        for s in self.shells:
            pygame.draw.line(surf, (255, 236, 150), s[0] - cam - s[1].normalize() * 12, s[0] - cam, 3)
        for p in game.particles:
            p.draw(surf, cam)
        for pos, s, col, life in self.texts:
            text(surf, s, 22, col, pos - cam, "center", bold=True, alpha=int(255 * min(1.0, life / 0.5)))
        if self.splat > 0:
            alpha_rect(surf, (20, 6, 30), 200 * min(1.0, self.splat), (0, 0, WIDTH, HEIGHT))
            text(surf, "INKED!", 40, (200, 160, 255), (WIDTH / 2, HEIGHT / 2), "center", bold=True)
        self.draw_hud(surf)

    def draw_hud(self, surf):
        k = self.k
        text(surf, "CHAPTER 5: THE KRAKEN", 22, YELLOW, (24, 18), bold=True)
        text(surf, "Mouse aim, hold left click to fire. Shoot reaching tentacles to BLOCK them. Shoot down the ink!",
             16, (220, 220, 220), (24, 46))
        alpha_rect(surf, HUD_BG, 200, (20, 76, 300, 70), 8)
        text(surf, "SHIP", 15, WHITE, (34, 86), bold=True)
        bar = pygame.Rect(96, 86, 210, 14)
        pygame.draw.rect(surf, (30, 30, 34), bar, border_radius=4)
        ic = GREEN if self.integrity > 50 else (YELLOW if self.integrity > 25 else RED)
        pygame.draw.rect(surf, ic, (bar.x, bar.y, bar.w * self.integrity / 100, bar.h), border_radius=4)
        text(surf, "GUN HEAT", 15, WHITE, (34, 114), bold=True)
        hb = pygame.Rect(130, 114, 176, 14)
        pygame.draw.rect(surf, (30, 30, 34), hb, border_radius=4)
        pygame.draw.rect(surf, RED if self.overheat else (255, 160, 60), (hb.x, hb.y, hb.w * min(1, self.heat), hb.h),
                         border_radius=4)
        if self.overheat:
            text(surf, "OVERHEATED! Let it cool...", 18, RED, (WIDTH / 2, HEIGHT - 110), "center", bold=True)
        if self.p2:
            alpha_rect(surf, HUD_BG, 200, (20, 152, 300, 34), 8)
            text(surf, "YELLOWY HEAT", 14, YELLOW, (34, 162), bold=True)
            hb2 = pygame.Rect(150, 162, 156, 12)
            pygame.draw.rect(surf, (30, 30, 34), hb2, border_radius=4)
            pygame.draw.rect(surf, RED if self.overheat2 else YELLOW, (hb2.x, hb2.y, hb2.w * min(1, self.heat2), hb2.h),
                             border_radius=4)
            cx, cy = self.cross2
            pygame.draw.circle(surf, YELLOW, (cx, cy), 12, 2)
            pygame.draw.line(surf, YELLOW, (cx - 18, cy), (cx - 6, cy), 2)
            pygame.draw.line(surf, YELLOW, (cx + 6, cy), (cx + 18, cy), 2)
            text(surf, "Yellowy: arrows aim, hold Enter to fire", 14, YELLOW, (WIDTH - 20, HEIGHT - 70), "bottomright",
                 bold=True)
        if k.rise > 0 and k.hp > 0:
            w = 520
            r = pygame.Rect(WIDTH / 2 - w / 2, HEIGHT - 46, w, 18)
            text(surf, "THE KRAKEN", 18, (230, 180, 255), (WIDTH / 2, r.y - 14), "center", bold=True)
            pygame.draw.rect(surf, (30, 30, 34), r, border_radius=4)
            pygame.draw.rect(surf, (170, 70, 200), (r.x, r.y, r.w * k.hp / k.max_hp, r.h), border_radius=4)
        if self.state == "rise":
            text(surf, "THE KRAKEN!", 72, (230, 180, 255), (WIDTH / 2, HEIGHT * 0.3), "center", bold=True)
            text(surf, "Man the deck gun! Protect the Midway!", 26, WHITE, (WIDTH / 2, HEIGHT * 0.3 + 56), "center")
        mx, my = pygame.mouse.get_pos()
        pygame.draw.circle(surf, WHITE, (mx, my), 12, 2)
        pygame.draw.line(surf, WHITE, (mx - 18, my), (mx - 6, my), 2)
        pygame.draw.line(surf, WHITE, (mx + 6, my), (mx + 18, my), 2)
        if self.state == "lost":
            alpha_rect(surf, BLACK, 170, (0, 0, WIDTH, HEIGHT))
            text(surf, "THE KRAKEN WAS TOO STRONG", 52, (255, 110, 90), (WIDTH / 2, HEIGHT / 2 - 30), "center",
                 bold=True)
            text(surf, "Press R to try again", 26, WHITE, (WIDTH / 2, HEIGHT / 2 + 26), "center")
        if self.state == "won":
            text(surf, "THE KRAKEN RETREATS!", 64, GREEN, (WIDTH / 2, HEIGHT * 0.35), "center", bold=True)
