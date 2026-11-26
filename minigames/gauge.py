"""Timing gauge: press when the swinging needle is in the green zone.

Used for tightening steam valves and for setting catapult steam pressure.
Drawn as an overlay on top of the on-foot view.
"""
import math
import random

import pygame

from settings import *
from util import V, text, alpha_rect
from entities import Particle


class Gauge:
    def __init__(self, title, hint, needed=3, speed=2.2, zone=0.32, origin=None, tag=None):
        self.title = title
        self.hint = hint
        self.needed = needed
        self.hits = 0
        self.speed = speed
        self.zone_w = zone
        self.t = random.uniform(0, 3)
        self.flash = 0.0
        self.flash_col = GREEN
        self.origin = origin
        self.tag = tag
        self.done_t = None
        self.new_zone()

    def new_zone(self):
        self.zone = random.uniform(-0.62, 0.62)

    def needle(self):
        return math.sin(self.t * self.speed)

    def update(self, dt, game):
        self.t += dt
        self.flash -= dt
        game.update_effects(dt)
        if self.done_t is not None:
            self.done_t -= dt
            if self.done_t <= 0:
                game.end_mini({"ok": True, "tag": self.tag})

    def press(self, game):
        if self.done_t is not None:
            return
        if abs(self.needle() - self.zone) < self.zone_w / 2:
            self.hits += 1
            self.flash, self.flash_col = 0.25, GREEN
            if self.hits >= self.needed:
                self.done_t = 0.9
            else:
                self.new_zone()
                self.speed *= 1.12
        else:
            self.hits = max(0, self.hits - 1)
            self.flash, self.flash_col = 0.3, RED
            game.add_shake(4)
            if self.origin is not None:
                for _ in range(10):
                    game.particles.append(Particle(self.origin, V(1, 0).rotate(_ * 36) * 120, 0.8,
                                                   (235, 235, 240), 9, drag=2, kind="smoke", grow=20))

    def handle_event(self, ev, game):
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
                self.press(game)
            elif ev.key == pygame.K_ESCAPE:
                game.end_mini({"ok": False, "tag": self.tag})
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.press(game)

    def draw(self, surf, game):
        game.draw_level(surf)
        alpha_rect(surf, BLACK, 110, (0, 0, WIDTH, HEIGHT))
        box = pygame.Rect(0, 0, 520, 380)
        box.center = (WIDTH / 2, HEIGHT / 2)
        alpha_rect(surf, HUD_BG, 235, box, 12)
        if self.flash > 0:
            pygame.draw.rect(surf, self.flash_col, box, 4, border_radius=12)
        text(surf, self.title, 28, YELLOW, (box.centerx, box.top + 30), "center", bold=True)
        text(surf, self.hint, 18, (220, 220, 220), (box.centerx, box.top + 62), "center")
        c = V(box.centerx, box.top + 250)
        R = 150

        def pt(v, r=R):
            th = math.radians(-90 + v * 100)
            return c + V(math.cos(th), math.sin(th)) * r

        pygame.draw.lines(surf, (70, 72, 80), False, [pt(-1 + i / 20) for i in range(41)], 18)
        lo, hi = self.zone - self.zone_w / 2, self.zone + self.zone_w / 2
        pygame.draw.lines(surf, GREEN, False, [pt(lo + (hi - lo) * i / 8) for i in range(9)], 18)
        for i in range(11):
            v = -1 + i * 0.2
            pygame.draw.line(surf, (200, 200, 200), pt(v, R - 18), pt(v, R - 30), 2)
        n = self.needle()
        pygame.draw.line(surf, (255, 90, 60), c, pt(n, R - 8), 5)
        pygame.draw.circle(surf, (220, 220, 220), c, 12)
        for i in range(self.needed):
            col = GREEN if i < self.hits else (70, 70, 70)
            pygame.draw.circle(surf, col, (box.centerx - (self.needed - 1) * 16 + i * 32, box.bottom - 40), 11)
        text(surf, "E / Space / click when the needle is in the green   (Esc: back off)", 15,
             (190, 190, 190), (box.centerx, box.bottom - 14), "center")
        if self.done_t is not None:
            text(surf, "DONE!", 48, GREEN, (box.centerx, box.top + 130), "center", bold=True)
