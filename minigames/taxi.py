"""Drive the Greyhound around obstacles and stop it on a marked spot.

Used twice: taxiing onto the aft elevator on the flight deck, and towing
the plane (wings folded) into its hangar spot.
"""
import math

import pygame

from settings import *
from util import V, text, alpha_rect, rot
import art


def ang_diff(a, b):
    return (a - b + math.pi) % math.tau - math.pi


class Taxi:
    def __init__(self, game, level_key, pos, ang, target, target_ang, title, hint,
                 folded=False, tow=False, ang_tol=0.35, pos_tol=26, need_fold=False):
        self.level_key = level_key
        self.pos = V(pos)
        self.ang = ang
        self.v = 0.0
        self.target = V(target)
        self.target_ang = target_ang
        self.title = title
        self.hint = hint
        self.folded = folded
        self.need_fold = need_fold
        self.tow = tow
        self.ang_tol = ang_tol
        self.pos_tol = pos_tol
        self.bumps = 0
        self.hold = 0.0
        self.done_t = None
        self.t = 0.0
        self.toast = None
        game.set_level(level_key)

    def points(self):
        span = 46 if self.folded else 84
        return [(0, -62), (0, 56), (-span, -9), (span, -9), (-34, 52), (34, 52), (0, 0)]

    def fwd(self, ang=None):
        a = self.ang if ang is None else ang
        return V(math.sin(a), -math.cos(a))

    def clear(self, game, pos, ang):
        lv = game.levels[self.level_key]
        for x, y in rot(self.points(), ang, pos):
            if not lv.free(x, y, 1):
                return False
        return True

    def update(self, dt, game):
        self.t += dt
        if self.toast:
            self.toast[1] -= dt
            if self.toast[1] <= 0:
                self.toast = None
        if self.done_t is not None:
            self.done_t -= dt
            self.v = 0
            if self.done_t <= 0:
                game.end_mini({"pos": V(self.pos), "ang": self.ang, "bumps": self.bumps, "folded": self.folded})
            return
        k = pygame.key.get_pressed()
        thr = (k[pygame.K_w] or k[pygame.K_UP]) - (k[pygame.K_s] or k[pygame.K_DOWN])
        vmax = 90 if self.tow else 140
        if thr > 0:
            self.v = min(vmax, self.v + 80 * dt)
        elif thr < 0:
            self.v = max(-50, self.v - (160 if self.v > 0 else 60) * dt)
        else:
            self.v *= max(0.0, 1 - 1.8 * dt)
            if abs(self.v) < 2:
                self.v = 0.0
        steer = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
        new_ang = self.ang + steer * 1.4 * (self.v / 110) * dt
        new_pos = self.pos + self.fwd(new_ang) * self.v * dt
        if self.clear(game, new_pos, new_ang) or not self.clear(game, self.pos, self.ang):
            self.pos, self.ang = new_pos, new_ang
        elif abs(self.v) > 1:
            self.bumps += 1 if abs(self.v) > 25 else 0
            self.v = 0
            game.add_shake(3)
            self.toast = ["Bump! Back up (S) and try another angle.", 2.0]

        d = self.pos.distance_to(self.target)
        da = 0.0 if self.target_ang is None else abs(ang_diff(self.ang, self.target_ang))
        ready = self.folded or not self.need_fold
        if d < self.pos_tol and da < self.ang_tol and abs(self.v) < 15 and ready:
            self.hold += dt
            if self.hold > 0.5:
                self.done_t = 1.6
        else:
            self.hold = 0
        cam_t = self.pos + self.fwd() * 120 - V(WIDTH / 2, HEIGHT / 2)
        game.cam += (cam_t - game.cam) * min(1.0, dt * 5)
        game.update_effects(dt)

    def handle_event(self, ev, game):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_f and self.need_fold and self.done_t is None:
            want = not self.folded
            old = self.folded
            self.folded = want
            if not self.clear(game, self.pos, self.ang):  # no room to spread the wings here
                self.folded = old
                self.toast = ["No room to spread the wings here!", 2.0]
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_TAB and self.done_t is None:
            self.folded = self.folded or self.need_fold
            self.pos, self.v = V(self.target), 0
            if self.target_ang is not None:
                self.ang = self.target_ang
            self.done_t = 0.8

    def director_call(self):
        d = self.target - self.pos
        if self.done_t is not None:
            return "STOP! CHOCKS AND CHAINS!"
        if self.need_fold and not self.folded and d.length() < 260:
            return "FOLD YOUR WINGS (F)!"
        if d.length() < self.pos_tol:
            if self.target_ang is not None and abs(ang_diff(self.ang, self.target_ang)) > self.ang_tol:
                return "STRAIGHTEN OUT"
            return "STOP" if abs(self.v) > 14 else "HOLD..."
        return "SLOW DOWN" if d.length() < 90 else "COME AHEAD"

    def draw(self, surf, game):
        cam = game.draw_level(surf, show_player=False, show_plane=False)
        # target marker
        tp = self.target - cam
        pulse = 0.5 + 0.5 * math.sin(self.t * 5)
        pygame.draw.circle(surf, YELLOW, tp, self.pos_tol + 6 + pulse * 6, 3)
        if self.target_ang is not None:
            tip = tp + self.fwd(self.target_ang) * 70
            pygame.draw.line(surf, YELLOW, tp, tip, 3)
            pygame.draw.polygon(surf, YELLOW, [tip + self.fwd(self.target_ang) * 12,
                                               tip + self.fwd(self.target_ang + 2.4) * 10,
                                               tip + self.fwd(self.target_ang - 2.4) * 10])
        p = self.pos - cam
        game.shadow.fill((0, 0, 0, 0))
        art.draw_c2(surf, p, self.ang, 1.0, None, game.shadow, folded=self.folded)
        surf.blit(game.shadow, (0, 0))
        art.draw_c2(surf, p, self.ang, 1.0, None, folded=self.folded)
        if self.tow:
            art.draw_tractor(surf, p + self.fwd() * 84, self.ang)
            pygame.draw.line(surf, (40, 40, 40), p + self.fwd() * 62, p + self.fwd() * 70, 4)
        for q in game.particles:
            q.draw(surf, cam)
        # HUD
        text(surf, self.title, 22, YELLOW, (24, 20), bold=True)
        text(surf, self.hint, 16, (220, 220, 220), (24, 48))
        ctl = "W throttle   S brake / reverse   A / D steer"
        if self.need_fold:
            ctl += "   F fold wings" + ("  [FOLDED]" if self.folded else "")
        text(surf, ctl + "   (Tab: skip)", 16, (220, 220, 220), (24, 70))
        call = self.director_call()
        alpha_rect(surf, HUD_BG, 210, (WIDTH / 2 - 200, HEIGHT - 76, 400, 48), 8)
        text(surf, "Director: " + call, 22, YELLOW if "STOP" not in call else GREEN,
             (WIDTH / 2, HEIGHT - 52), "center", bold=True)
        if self.toast:
            text(surf, self.toast[0], 20, (255, 170, 150), (WIDTH / 2, HEIGHT - 110), "center", bold=True)
        if self.done_t is not None:
            text(surf, "PARKED!", 60, GREEN, (WIDTH / 2, HEIGHT * 0.33), "center", bold=True)
