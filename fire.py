"""A spreading fire on a grid of cells, put out with an extinguisher."""
import math
import random

import pygame

from util import V, alpha_circle
from entities import Particle

CELL = 36


class Fire:
    MAX_CELLS = 24

    def __init__(self, level):
        self.level = level
        self.cells = {}  # (gx, gy) -> intensity 0..1
        self.spread_t = 2.0
        self.t = 0.0

    @staticmethod
    def center(k):
        return V(k[0] * CELL + CELL / 2, k[1] * CELL + CELL / 2)

    def _ok(self, k):
        c = self.center(k)
        return self.level.free(c.x, c.y, 6)

    def ignite(self, origin, n):
        g0 = (int(origin.x // CELL), int(origin.y // CELL))
        cand = [(g0[0] + dx, g0[1] + dy) for dx in range(-3, 4) for dy in range(-3, 4)]
        cand.sort(key=lambda k: self.center(k).distance_to(origin) + random.uniform(0, 20))
        for k in cand:
            if len(self.cells) >= n:
                break
            if self._ok(k):
                self.cells[k] = random.uniform(0.5, 1.0)

    @property
    def out(self):
        return not self.cells

    def update(self, dt, game):
        self.t += dt
        for k in self.cells:
            self.cells[k] = min(1.0, self.cells[k] + 0.22 * dt)
        self.spread_t -= dt
        if self.spread_t <= 0 and self.cells:
            self.spread_t = random.uniform(1.6, 2.6)
            if len(self.cells) < self.MAX_CELLS:
                k = random.choice(list(self.cells))
                if self.cells[k] > 0.7:
                    nb = (k[0] + random.choice((-1, 0, 1)), k[1] + random.choice((-1, 0, 1)))
                    if nb not in self.cells and self._ok(nb):
                        self.cells[nb] = 0.25
        if self.cells and random.random() < dt * 14:
            c = self.center(random.choice(list(self.cells)))
            game.particles.append(Particle(c + V(random.uniform(-12, 12), 0), V(random.uniform(-10, 10), -40),
                                           1.6, (60, 60, 64), 10, drag=0.6, kind="smoke", grow=16))
        for pl in game.players:
            if not pl.alive:
                continue
            for k, v in self.cells.items():
                if v > 0.35 and pl.pos.distance_to(self.center(k)) < 24:
                    pl.hurt(7, game, self.center(k))
                    break

    def extinguish(self, origin, aim, dt, game):
        for k in list(self.cells):
            c = self.center(k)
            d = c - origin
            dist = d.length()
            if dist < 170 and (dist < 30 or d.normalize().dot(aim) > 0.84):
                self.cells[k] -= 1.5 * dt
                if self.cells[k] <= 0:
                    del self.cells[k]
                    for _ in range(4):
                        game.particles.append(Particle(c, V(random.uniform(-30, 30), random.uniform(-50, -10)),
                                                       1.0, (220, 220, 225), 8, drag=1, kind="smoke", grow=14))

    def nearest(self, pos):
        if not self.cells:
            return None
        return min((self.center(k) for k in self.cells), key=lambda c: c.distance_to(pos))

    def draw(self, surf, cam):
        for k, v in self.cells.items():
            c = self.center(k) - cam
            alpha_circle(surf, (255, 120, 30), 70 * v, c, 30 * v + 6)
            for i in range(3):
                ph = self.t * 9 + i * 2.1 + k[0] * 1.3 + k[1] * 0.7
                off = V(math.sin(ph) * 6, -abs(math.cos(ph * 0.8)) * 10 * v)
                r = (14 - i * 4) * (0.5 + 0.5 * v)
                col = ((230, 60, 30), (255, 150, 40), (255, 230, 120))[i]
                pygame.draw.circle(surf, col, c + off * (1 + i * 0.3), max(2, r))
