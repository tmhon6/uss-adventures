"""On-foot entities: the player, crew NPCs, pickup items, and effects."""
import math
import random

import pygame

from settings import *
from util import V, alpha_circle, lerp_color, text
import art


# --- Effects -------------------------------------------------------------------

class Particle:
    def __init__(self, pos, vel, life, color, size, drag=4.0, kind="dot", grow=0.0):
        self.pos = V(pos)
        self.vel = V(vel)
        self.life = self.max_life = life
        self.color = color
        self.size = size
        self.drag = drag
        self.kind = kind
        self.grow = grow
        self.alive = True

    def update(self, dt):
        self.pos += self.vel * dt
        self.vel *= max(0.0, 1 - self.drag * dt)
        self.size += self.grow * dt
        self.life -= dt
        if self.life <= 0:
            self.alive = False

    def draw(self, surf, cam):
        k = max(0.0, self.life / self.max_life)
        p = (self.pos.x - cam.x, self.pos.y - cam.y)
        if self.kind == "dot":
            pygame.draw.circle(surf, self.color, p, max(1, self.size * k))
        elif self.kind == "foam":
            pygame.draw.circle(surf, lerp_color(OCEAN, self.color, k * 0.7), p, max(1, self.size))
        elif self.kind == "ring":
            alpha_circle(surf, self.color, 220 * k, p, self.size, 3)
        elif self.kind == "smoke":
            alpha_circle(surf, self.color, 150 * k, p, self.size)


class FloatText:
    def __init__(self, pos, s, color, size=20, life=1.2):
        self.pos = V(pos)
        self.s = s
        self.color = color
        self.size = size
        self.life = self.max_life = life
        self.alive = True

    def update(self, dt):
        self.pos.y -= 30 * dt
        self.life -= dt
        self.alive = self.life > 0

    def draw(self, surf, cam):
        a = 255 * min(1.0, self.life / (self.max_life * 0.4))
        text(surf, self.s, self.size, self.color, self.pos - cam, "center", bold=True, alpha=int(a))


# --- Player ----------------------------------------------------------------------

class Player:
    """pid 1 = Bob (WASD / mouse / E). pid 2 = Yellowy (arrows / Enter / Right Shift)."""
    r = 13

    def __init__(self, pos, kind="cubecat", pid=1):
        self.pos = V(pos)
        self.kind = kind
        self.pid = pid
        self.hp = self.max_hp = 100
        self.aim = V(0, -1)
        self.face = V(0, -1)
        self.vel = V()
        self.kb = V()
        self.tool = None          # None, "wrench", "extinguisher"
        self.held = None          # cookline: an ingredient name or a plate dict
        self.charge = 100.0       # extinguisher agent
        self.invuln = 0.0
        self.walk = 0.0
        self.alive = True

    def move_input(self, game):
        k = pygame.key.get_pressed()
        if self.pid == 1:
            arrows = game.player2 is None  # solo players can use the arrows too
            mx = (k[pygame.K_d] or (arrows and k[pygame.K_RIGHT])) - (k[pygame.K_a] or (arrows and k[pygame.K_LEFT]))
            my = (k[pygame.K_s] or (arrows and k[pygame.K_DOWN])) - (k[pygame.K_w] or (arrows and k[pygame.K_UP]))
        else:
            mx = k[pygame.K_RIGHT] - k[pygame.K_LEFT]
            my = k[pygame.K_DOWN] - k[pygame.K_UP]
        mv = V(mx, my)
        return mv.normalize() if mv.length_squared() else mv

    def running(self):
        return self.pid == 1 and bool(pygame.key.get_mods() & pygame.KMOD_LSHIFT)

    def spraying(self):
        if self.tool != "extinguisher":
            return False
        if self.pid == 1:
            return pygame.mouse.get_pressed()[0]
        return bool(pygame.key.get_mods() & pygame.KMOD_RSHIFT)

    def update(self, dt, game):
        self.invuln -= dt
        if game.player_locked():
            self.vel = V()
            return
        move = self.move_input(game)
        run = self.running()
        self.vel = move * (300 if run else 210)
        if move.length_squared():
            self.face = V(move)
            self.walk += dt * (17 if run else 13)
        to_m = V(pygame.mouse.get_pos()) + game.cam - self.pos
        if self.pid == 1 and self.tool == "extinguisher" and to_m.length_squared() > 16:
            self.aim = to_m.normalize()
            self.face = V(self.aim)
        else:
            self.aim = V(self.face)
        step = (self.vel + self.kb) * dt
        new = game.level.move(self.pos, step, self.r)
        if game.leash_ok(self, new):
            self.pos = new
        else:                                   # held back one way? still move the other way
            for part in (V(step.x, 0), V(0, step.y)):
                new = game.level.move(self.pos, part, self.r)
                if game.leash_ok(self, new):
                    self.pos = new
        self.kb *= max(0.0, 1 - 10 * dt)
        if self.spraying():
            game.spray(dt, self)

    def hurt(self, dmg, game, src=None):
        if self.invuln > 0 or not self.alive:
            return False
        self.hp -= dmg
        self.invuln = 0.6
        game.add_shake(6)
        game.burst(self.pos, (230, 80, 70), 6)
        if src is not None and V(src) != self.pos:
            self.kb += (self.pos - V(src)).normalize() * 240
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            game.on_player_dead(self)
        return True

    def draw(self, surf, cam, t):
        if not self.alive:
            return
        if self.invuln > 0 and int(self.invuln * 20) % 2 == 0:
            return
        p = self.pos - cam
        face_x = self.aim.x if self.tool == "extinguisher" else self.face.x
        art.draw_plush(surf, (p.x, p.y + 12), self.kind, face_x if abs(face_x) > 0.05 else 1, self.walk,
                       1.0, self.tool, self.aim)
        if self.held is not None:
            art.draw_food(surf, (p.x, p.y - 34), self.held, 1.0)


# --- Crew NPCs -------------------------------------------------------------------------------

SKINS = ((224, 180, 140), (190, 140, 100), (140, 96, 64), (236, 196, 160), (170, 120, 84))


class NPC:
    """A crew member you can talk to. Shirt colors follow flight deck jersey colors."""
    r = 13

    def __init__(self, nid, level, pos, name, shirt, hat=None, hat_style="cap", face=(0, 1),
                 item=None, skin=None, plush=None):
        self.id = nid
        self.level = level
        self.pos = V(pos)
        self.home = V(pos)
        self.name = name
        self.shirt = shirt
        self.hat = hat or shirt
        self.hat_style = hat_style
        self.face = V(face)
        self.default_face = V(face)
        self.item = item
        self.skin = skin or SKINS[sum(map(ord, nid)) % len(SKINS)]
        self.t = random.uniform(0, 5)
        self.walk = 0.0
        self.visible = True
        self.target = None  # walk somewhere (V) then stop
        self.plush = plush  # draw as a plushie instead of a sailor

    def update(self, dt, game):
        self.t += dt
        if self.target is not None:
            d = self.target - self.pos
            if d.length() < 4:
                self.target = None
            else:
                self.face = d.normalize()
                self.walk += dt * 13
                self.pos = game.levels[self.level].move(self.pos, self.face * 170 * dt, self.r)
            return
        pl = game.player
        if pl and game.level.key == self.level and pl.pos.distance_to(self.pos) < 120 and not self.plush:
            d = pl.pos - self.pos
            if d.length_squared():
                self.face = d.normalize()
        else:
            self.face = self.default_face

    def draw(self, surf, cam, game):
        if not self.visible:
            return
        p = self.pos - cam
        fx = self.face.x if abs(self.face.x) > 0.1 else (1 if self.default_face.x >= 0 else -1)
        if self.plush:
            art.draw_plush(surf, (p.x, p.y + 12), self.plush, fx, self.t * 2 if self.plush != "cat" else 0, 1.0)
        else:
            art.draw_crew(surf, (p.x, p.y + 12), self.shirt, self.skin, self.hat, self.hat_style, fx, self.walk,
                          self.item, self.t)
        if any(pl.pos.distance_to(self.pos) < 95 for pl in game.players):
            text(surf, self.name, 14, (230, 230, 230), (p.x, p.y - 42), "center", bold=True)
        if game.chapter and game.chapter.npc_has_news(self):
            bob = math.sin(self.t * 5) * 3
            pygame.draw.circle(surf, YELLOW, (p.x, p.y - 60 + bob), 9)
            text(surf, "!", 16, (40, 30, 0), (p.x, p.y - 60 + bob), "center", bold=True, shadow=False)


# --- Pickups ------------------------------------------------------------------------------------

class Item:
    def __init__(self, level, pos, kind, name):
        self.level = level
        self.pos = V(pos)
        self.kind = kind
        self.name = name
        self.alive = True

    def draw(self, surf, cam, t):
        art.draw_item(surf, self.pos - cam, self.kind, t)
