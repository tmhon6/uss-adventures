"""USS Midway: Adventures

A plushie crew's day aboard the USS Midway, in five chapters, one per part
of the ship: the flight deck, the hangar bay, below decks, the island, and a
final stand against the Kraken.

Run:  python3 main.py
"""
import asyncio
import math
import random
import sys
import pygame

from settings import *

WEB = sys.platform == "emscripten"     # running in a browser (the pygbag build)
if WEB:
    # In a browser the sound is mixed between frames; a buffer shorter than the slowest frame
    # runs dry and the music crackles and skips. There are no sound effects, only music, so
    # a long buffer (about a fifth of a second) costs nothing.
    pygame.mixer.pre_init(44100, -16, 2, 8192)
from util import V, text, alpha_rect, rot
import art
import hud
import music
import world
from world import route_next
from entities import Particle, FloatText, Player
from chapters import CHAPTERS, FLAVOR, HangarBay, make_npcs
from characters import CHARACTERS
from minigames.helm import Helm
from minigames.airboss import AirBoss
from minigames.scenes import LevelCard

CHAPTER_NAMES = ["1. Flight Deck", "2. Hangar Bay", "3. Below Decks", "4. The Island", "5. The Kraken"]
EXITABLE = (Helm, AirBoss)  # Esc leaves these and you can come back later


def build_spots():
    """Interactive spots: (id, level, pos, radius). What they do depends on the chapter."""
    spots = [("food", "below", V(270, 395), 40), ("rack", "below", V(735, 900), 34),
             ("airboss", "island", V(330, 170), 42), ("helm", "island", V(350, 555), 42),
             ("radar", "island", V(165, 555), 40), ("chart", "island", V(555, 600), 50)]
    spots += [(f"table{i}", "below", V(t.centerx, t.centery), 62) for i, t in enumerate(world.TABLES)]
    spots += [(f"shower{i}", "below", p, 32) for i, p in enumerate(world.SHOWERS)]
    spots += [(f"valve{i}", "below", p, 46) for i, p in enumerate(world.VALVES)]
    spots += [(f"fire{i}", "below", p, 38) for i, p in enumerate(world.FIRE_STATIONS)]
    spots += [(f"tie{i}", "hangar", p, 26) for i, p in enumerate(HangarBay.TIE)]
    return spots


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.levels = world.build_levels()
        self.level = self.levels["deck"]
        self.title_ship = pygame.transform.rotozoom(self.level.surface, -90, 0.22)
        self.shadow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.spots = build_spots()
        self.t = 0.0
        self.cam = V(world.SHIP_CENTER) - V(WIDTH / 2, HEIGHT / 2)
        self.state = "title"
        music.play("title")
        self.paused_from = "play"
        self.menu_i = 0
        self.menu_mode = "chapters"   # or "levels"
        self.level_menu_i = 0
        self.want_p2 = False
        self.reset_session()

    # --- session ----------------------------------------------------------------------
    def reset_session(self):
        self.player = None
        self.player2 = None
        self.actor = None
        self.chapter = None
        self.plane = None
        self.npcs = make_npcs()
        self.items = []
        self.mini = None
        self.hide_player = False
        self.stats = {"time": 0.0}
        deck = self.levels["deck"]
        deck.jets = []
        for jid, pos, ang in world.DECK_JETS:
            deck.add_jet(jid, pos, ang)
        for lv in self.levels.values():
            lv.extra_circles = []
        self.clear_fx()

    def clear_fx(self):
        self.particles, self.water_fx, self.texts = [], [], []
        self.shake_amt = 0.0
        self.banner = None
        self.toast = None
        self.dialog = None
        self.busy = None
        self.fade = None
        self.death_t = None

    @property
    def players(self):
        return [p for p in (self.player, self.player2) if p is not None]

    def start_game(self, chapter_num, level=0):
        self.reset_session()
        self.player = Player(V(500, 2000), CHARACTERS[0]["kind"], pid=1)
        self.actor = self.player
        if self.want_p2:
            self.player2 = Player(V(540, 2000), CHARACTERS[1]["kind"], pid=2)
        if chapter_num >= 2:
            self.levels["deck"].remove_jet("cat1")
        self.start_chapter(chapter_num, level, fresh=True)

    def start_chapter(self, n, level=0, fresh=True):
        self.chapter = CHAPTERS[n](self)
        music.chapter(n - 1)
        self.show_card(level, fresh)

    def show_card(self, level, fresh):
        ch = self.chapter

        def go():
            ch.level_i = level
            ch.setup(level, fresh)
        self.dialog = None
        self.start_mini(LevelCard(self, ch, level, go))

    def next_level(self):
        ch = self.chapter
        if ch.level_i + 1 < len(ch.levels):
            self.show_card(ch.level_i + 1, False)
        elif ch.num + 1 in CHAPTERS:
            self.start_chapter(ch.num + 1, 0, fresh=False)
        else:
            self.finish_game({})

    def finish_game(self, result):
        self.state = "end"
        self.mini = None
        music.play("end")
        pygame.mouse.set_visible(True)

    # --- world helpers ---------------------------------------------------------------------
    def set_level(self, key):
        self.level = self.levels[key]

    def place_player(self, key, pos):
        self.set_level(key)
        self.player.pos = self.level.find_free(V(pos), self.player.r)
        self.player.kb = V()
        if self.player2:
            self.player2.pos = self.level.find_free(self.player.pos + V(44, 0), self.player2.r)
            self.player2.kb = V()
        self.cam = self.focus() - V(WIDTH / 2, HEIGHT / 2)

    def focus(self):
        ps = [p.pos for p in self.players if p.alive] or [self.player.pos]
        return sum(ps, V()) / len(ps)

    def leash_ok(self, who, new):
        """Keep both players on one screen."""
        other = self.player2 if who is self.player else self.player
        if other is None:
            return True
        d = new - other.pos
        old = who.pos - other.pos
        # Each direction on its own: only the one that's too far apart is held back, so you can
        # always slide sideways (otherwise standing under a crate with your friend straight
        # above you, every way out was "too far" and you were stuck).
        ok_x = abs(d.x) <= WIDTH - 220 or abs(d.x) <= abs(old.x) + 0.01
        ok_y = abs(d.y) <= HEIGHT - 200 or abs(d.y) <= abs(old.y) + 0.01
        return ok_x and ok_y

    def toggle_p2(self):
        if self.state == "title":
            self.want_p2 = not self.want_p2
            return
        if self.player2:
            self.player2 = None
            self.want_p2 = False
            self.set_toast("Yellowy is taking a nap. Press 2 to wake them up!")
        elif self.player:
            self.want_p2 = True
            self.player2 = Player(self.level.find_free(self.player.pos + V(44, 0), 13), CHARACTERS[1]["kind"], pid=2)
            self.set_toast("Yellowy joined! Arrows to move, Enter to use things.")

    def set_plane(self, level, pos, ang, folded=False):
        for lv in self.levels.values():
            lv.extra_circles = []
        if level is None:
            self.plane = None
            return
        self.plane = {"level": level, "pos": V(pos), "ang": ang, "folded": folded}
        f = V(math.sin(ang), -math.cos(ang))
        p = V(pos)
        self.levels[level].extra_circles = [(p.x, p.y, 20), (*(p + f * 42), 14), (*(p - f * 40), 14)]

    def npc(self, nid):
        for n in self.npcs:
            if n.id == nid:
                return n
        return None

    # --- effects ------------------------------------------------------------------------------
    def add_shake(self, amt):
        self.shake_amt = max(self.shake_amt, amt)

    def burst(self, pos, color, n=8, speed=180, size=4, life=0.45):
        for _ in range(n):
            v = V(1, 0).rotate(random.uniform(0, 360)) * random.uniform(0.3, 1.0) * speed
            self.particles.append(Particle(pos, v, random.uniform(0.5, 1.0) * life, color,
                                           size * random.uniform(0.6, 1.3)))

    def float_text(self, pos, s, color, size=20):
        self.texts.append(FloatText(pos, s, color, size))

    def set_banner(self, title, sub="", dur=3.2):
        self.banner = [title, sub, dur, dur]

    def set_toast(self, s, dur=2.4):
        self.toast = [s, dur]

    def update_effects(self, dt):
        for lst in (self.particles, self.water_fx, self.texts):
            for p in lst:
                p.update(dt)
        self.particles = [p for p in self.particles if p.alive]
        self.water_fx = [p for p in self.water_fx if p.alive]
        self.texts = [p for p in self.texts if p.alive]
        self.shake_amt = max(0.0, self.shake_amt - dt * 30)
        if self.level.key == "deck":
            self.water_fx.append(Particle((random.uniform(340, 700), 2735),
                                          (random.uniform(-25, 25), random.uniform(70, 110)),
                                          random.uniform(2.0, 3.2), WHITE, random.uniform(3, 7),
                                          drag=0.3, kind="foam"))
        if self.banner:
            self.banner[2] -= dt
            if self.banner[2] <= 0:
                self.banner = None
        if self.toast:
            self.toast[1] -= dt
            if self.toast[1] <= 0:
                self.toast = None

    # --- dialog, busy actions, transitions -------------------------------------------------------
    def start_dialog(self, lines, cb=None):
        self.dialog = {"lines": lines, "i": 0, "t": 0.0, "cb": cb}

    def advance_dialog(self):
        dl = self.dialog
        line = dl["lines"][dl["i"]][1]
        if dl["t"] * 60 < len(line):
            dl["t"] = 999
            return
        dl["i"] += 1
        dl["t"] = 0.0
        if dl["i"] >= len(dl["lines"]):
            self.dialog = None
            if dl["cb"]:
                dl["cb"]()

    def start_busy(self, label, dur, cb, fx=None):
        self.busy = {"label": label, "t": 0.0, "dur": dur, "cb": cb, "fx": fx}

    def begin_transition(self, action, msg):
        self.fade = {"t": 0.0, "stage": "out", "action": action, "msg": msg}

    def update_fade(self, dt):
        f = self.fade
        f["t"] += dt
        if f["stage"] == "out" and f["t"] >= 0.6:
            f["stage"], f["t"] = "in", 0.0
            f["action"]()
        elif f["stage"] == "in" and f["t"] >= 0.6:
            self.fade = None

    # --- minigames ---------------------------------------------------------------------------------
    def start_mini(self, mini):
        self.mini = mini
        self.state = "mini"
        pygame.mouse.set_visible(getattr(mini, "uses_mouse", False))

    def end_mini(self, result):
        m = self.mini
        self.mini = None
        self.state = "play"
        pygame.mouse.set_visible(False)
        if self.player:
            self.cam = self.focus() - V(WIDTH / 2, HEIGHT / 2)
        if isinstance(m, LevelCard):
            m.on_done()
        else:
            self.chapter.mini_done(m, result)

    def leave_mini(self):
        self.mini = None
        self.state = "play"
        pygame.mouse.set_visible(False)
        self.cam = self.focus() - V(WIDTH / 2, HEIGHT / 2)

    # --- interaction -------------------------------------------------------------------------------
    def player_locked(self):
        return bool(self.dialog or self.busy or self.fade or self.death_t is not None)

    def nearby(self, pl=None):
        """What a player would interact with: ('npc', npc) | ('spot', id, prompt) | ('portal', p)."""
        pl = pl or self.player
        if pl is None or not pl.alive:
            return None
        self.actor = pl
        best = None
        for n in self.npcs:
            if n.level == self.level.key and n.visible:
                d = n.pos.distance_to(pl.pos)
                if d < 54 and (best is None or d < best[0]):
                    best = (d, ("npc", n))
        if best:
            return best[1]
        spots = list(self.spots) + (self.chapter.extra_spots() if self.chapter else [])
        if self.plane:
            spots.append(("plane", self.plane["level"], self.plane["pos"], 85))
        for sid, lvl, pos, r in spots:
            if lvl == self.level.key and pos.distance_to(pl.pos) < r and self.chapter:
                prompt = self.chapter.spot_prompt(sid)
                if prompt:
                    return ("spot", sid, prompt)
        p = self.level.portal_at(pl.pos)
        if p:
            return ("portal", p)
        return None

    def prompt_text(self, pl=None):
        n = self.nearby(pl)
        if n is None:
            return None
        if n[0] == "npc":
            return f"[E] Talk to {n[1].name.split(',')[0]}"
        if n[0] == "spot":
            return n[2]
        return n[1].prompt

    def interact(self, pl=None):
        n = self.nearby(pl)
        if n is None:
            return
        if n[0] == "npc":
            npc = n[1]
            res = self.chapter.talk(npc) if self.chapter else None
            if res is None:
                res = ([(npc.name.split(",")[0], random.choice(FLAVOR.get(npc.id, ["Carry on, shipmate."])))], None)
            self.start_dialog(*res)
        elif n[0] == "spot":
            if n[2].startswith("[E]"):
                self.chapter.use_spot(n[1])
        else:
            p = n[1]
            self.begin_transition(lambda: self.arrive(p.dest, p.dest_pos), p.msg)

    def arrive(self, key, pos):
        self.place_player(key, pos)
        if self.chapter:
            self.chapter.on_level_enter(key)

    def objective_point(self):
        if not self.chapter or not self.player:
            return None
        tgt = self.chapter.target()
        if not tgt:
            return None
        lvl, pos = tgt
        if lvl == self.level.key:
            return V(pos)
        nxt = route_next(self.level.key, lvl)
        if nxt is None:
            return None
        doors = [p for p in self.level.portals if p.dest == nxt]
        if not doors:
            return None
        return V(min(doors, key=lambda p: V(p.rect.center).distance_to(self.player.pos)).rect.center)

    def spray(self, dt, pl):
        if pl.charge <= 0:
            if not self.toast:
                self.set_toast("Empty! Refill at a red FIRE station.")
            return
        pl.charge = max(0.0, pl.charge - 11 * dt)
        nozzle = pl.pos + pl.aim * 22
        for _ in range(3):
            self.particles.append(Particle(nozzle, pl.aim.rotate(random.uniform(-14, 14)) * random.uniform(200, 320),
                                           0.45, (240, 240, 245), 5, drag=2.5))
        if self.chapter:
            self.chapter.on_spray(nozzle, pl.aim, dt)

    def on_player_dead(self, who):
        if who is self.player2:  # Yellowy just gets carried out and patched up
            who.hp, who.alive, who.invuln = who.max_hp, True, 2.0
            who.pos = self.level.find_free(self.player.pos + V(-40, 0), who.r)
            self.set_toast("Yellowy got too much smoke! The medics patched them up.")
            return
        self.death_t = 1.6
        self.set_banner("TOO MUCH SMOKE!", "", 1.6)

    # --- events -------------------------------------------------------------------------------
    def handle_event(self, ev):
        if ev.type == pygame.QUIT:
            self.quit()
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_m:
            self.set_toast("Music off (M)" if music.toggle_mute() else "Music on (M)")
            return
        if self.state == "mini" and self.mini:
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                if isinstance(self.mini, EXITABLE):
                    self.leave_mini()
                    return
                if not hasattr(self.mini, "press"):  # the gauge uses Esc itself
                    self.pause()
                    return
            self.mini.handle_event(ev, self)
            return
        if ev.type == pygame.KEYDOWN:
            k = ev.key
            if k == pygame.K_2 and self.state in ("title", "play"):
                self.toggle_p2()
            elif self.state == "title":
                self.title_key(k)
            elif self.state == "play":
                if k == pygame.K_ESCAPE:
                    self.pause()
                elif k == pygame.K_F9 and self.chapter:  # developer shortcut: skip this level
                    self.dialog = self.busy = self.fade = None
                    self.chapter.finish_level()
                elif self.dialog:
                    if k in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.advance_dialog()
                elif not self.player_locked():
                    if k in (pygame.K_e, pygame.K_SPACE):
                        self.interact(self.player)
                    elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SLASH):
                        self.interact(self.player2 or self.player)
            elif self.state == "paused":
                if k == pygame.K_ESCAPE:
                    self.state = self.paused_from
                    pygame.mouse.set_visible(self.state == "mini" and getattr(self.mini, "uses_mouse", False))
                elif k == pygame.K_q:
                    self.go_title()
            elif self.state == "gameover":
                if k in (pygame.K_r, pygame.K_RETURN):
                    self.player.hp = self.player.max_hp
                    self.player.alive = True
                    self.death_t = None
                    self.state = "play"
                    pygame.mouse.set_visible(False)
                    self.chapter.retry()
                elif k == pygame.K_ESCAPE:
                    self.go_title()
            elif self.state == "end":
                if k in (pygame.K_RETURN, pygame.K_ESCAPE):
                    self.go_title()
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.state == "play" and self.dialog:
                self.advance_dialog()
            elif self.state == "title":
                for i, r in enumerate(self.menu_rects()):
                    if r.collidepoint(ev.pos):
                        if self.menu_mode == "chapters":
                            self.menu_i = i
                        else:
                            self.level_menu_i = i
                        self.title_key(pygame.K_RETURN)
                        break

    def menu_items(self):
        if self.menu_mode == "chapters":
            return [("New game: " if i == 0 else "") + name for i, name in enumerate(CHAPTER_NAMES)]
        levels = CHAPTERS[self.menu_i + 1].levels
        return [f"Level {i + 1}: {name}" for i, (name, _) in enumerate(levels)] + ["< Back"]

    def title_key(self, k):
        items = self.menu_items()
        n = len(items)
        sel = self.menu_i if self.menu_mode == "chapters" else self.level_menu_i
        if k in (pygame.K_UP, pygame.K_w):
            sel = (sel - 1) % n
        elif k in (pygame.K_DOWN, pygame.K_s):
            sel = (sel + 1) % n
        elif k in (pygame.K_RETURN, pygame.K_SPACE):
            if self.menu_mode == "chapters":
                self.menu_mode, self.level_menu_i = "levels", 0
            elif sel == n - 1:
                self.menu_mode = "chapters"
            else:
                self.menu_mode = "chapters"
                self.start_game(self.menu_i + 1, sel)
            return
        elif k in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            if self.menu_mode == "levels":
                self.menu_mode = "chapters"
            elif k == pygame.K_ESCAPE:
                self.quit()
            return
        if self.menu_mode == "chapters":
            self.menu_i = sel
        else:
            self.level_menu_i = sel

    def pause(self):
        self.paused_from = self.state
        self.state = "paused"
        pygame.mouse.set_visible(True)

    def go_title(self):
        self.reset_session()
        self.level = self.levels["deck"]
        self.state = "title"
        pygame.mouse.set_visible(True)
        music.play("title")

    def quit(self):
        if WEB:
            return                        # a web page can't close itself: just stay on the title
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass
        pygame.quit()
        sys.exit()

    # --- update -------------------------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        if self.state in ("title", "end"):
            self.cam += V(30, -12) * dt
        elif self.state == "mini":
            self.stats["time"] += dt
            self.mini.update(dt, self)
        elif self.state == "play":
            self.stats["time"] += dt
            self.update_play(dt)

    def update_play(self, dt):
        if self.fade:
            self.update_fade(dt)
            return
        if self.dialog:
            self.dialog["t"] += dt
        if self.busy:
            self.busy["t"] += dt
            if self.busy["t"] >= self.busy["dur"]:
                cb = self.busy["cb"]
                self.busy = None
                cb()
        for pl in self.players:
            pl.update(dt, self)
        for n in self.npcs:
            n.update(dt, self)
        for it in self.items:
            if it.alive and it.level == self.level.key and \
                    any(pl.pos.distance_to(it.pos) < 26 for pl in self.players):
                it.alive = False
                self.chapter.on_item(it)
        self.items = [it for it in self.items if it.alive]
        if self.state == "play":
            self.chapter.update(dt)
        self.update_effects(dt)
        target = self.focus() - V(WIDTH / 2, HEIGHT / 2)
        self.cam += (target - self.cam) * min(1.0, dt * 6)
        if self.death_t is not None:
            self.death_t -= dt
            if self.death_t <= 0:
                self.state = "gameover"
                pygame.mouse.set_visible(True)

    # --- drawing ---------------------------------------------------------------------------------
    def draw_level(self, surf, show_player=True, show_plane=True, under=None):
        shake = V(random.uniform(-1, 1), random.uniform(-1, 1)) * self.shake_amt
        cam = V(round(self.cam.x + shake.x), round(self.cam.y + shake.y))
        lv = self.level
        if lv.kind == "deck":
            world.draw_ocean(surf, cam, self.t)
            for p in self.water_fx:
                p.draw(surf, cam)
        else:
            surf.fill((14, 15, 18))
        if under:
            under(surf, cam)
        surf.blit(lv.surface, (-cam.x, -cam.y))

        plane = self.plane if (show_plane and self.plane and self.plane["level"] == lv.key) else None
        people = [n for n in self.npcs if n.level == lv.key and n.visible]
        heroes = []
        if show_player and not self.hide_player:
            heroes = [p for p in self.players if p.alive]
        self.shadow.fill((0, 0, 0, 0))
        for j in lv.jets:
            pygame.draw.polygon(self.shadow, (0, 0, 0, 85), rot(art.JET, j["ang"], j["pos"] - cam + V(6, 8), 0.9))
        if plane:
            art.c2_shadow(self.shadow, plane["pos"] - cam, plane["ang"], 1.0, folded=plane["folded"])
        for e in people + heroes:
            p = e.pos - cam
            pygame.draw.ellipse(self.shadow, (0, 0, 0, 70), (p.x - 14, p.y + 4, 30, 14))
        surf.blit(self.shadow, (0, 0))
        for j in lv.jets:
            art.draw_jet(surf, j["pos"] - cam, j["ang"], 0.9)
        if plane:
            art.draw_c2(surf, plane["pos"] - cam, plane["ang"], 1.0, None, folded=plane["folded"])
        for it in self.items:
            if it.level == lv.key:
                it.draw(surf, cam, self.t)
        if self.chapter:
            self.chapter.draw_extra(surf, cam)
        for e in sorted(people + heroes, key=lambda e: e.pos.y):
            if isinstance(e, Player):
                e.draw(surf, cam, self.t)
            else:
                e.draw(surf, cam, self)
        for p in self.particles:
            p.draw(surf, cam)
        for t in self.texts:
            t.draw(surf, cam)
        return cam

    def menu_rects(self):
        top = 296 if self.menu_mode == "chapters" else 318
        return [pygame.Rect(WIDTH / 2 - 210, top + i * 42, 420, 36) for i in range(len(self.menu_items()))]

    def draw_title(self, surf):
        world.draw_ocean(surf, self.cam, self.t)
        ship = self.title_ship
        surf.blit(ship, ship.get_rect(center=(WIDTH / 2, HEIGHT - 72 + math.sin(self.t * 1.2) * 4)))
        text(surf, "USS MIDWAY: ADVENTURES", 64, WHITE, (WIDTH / 2, 64), "center", bold=True)
        text(surf, "A plushie crew's day aboard an aircraft carrier", 24, YELLOW, (WIDTH / 2, 108), "center")
        alpha_rect(surf, HUD_BG, 190, (WIDTH / 2 - 340, 134, 680, 150), 10)
        bob, yel = CHARACTERS[0], CHARACTERS[1]
        art.draw_plush(surf, (WIDTH / 2 - 150, 238), bob["kind"], 1, self.t * 6, 1.5)
        text(surf, f"PLAYER 1: {bob['name'].upper()}", 18, WHITE, (WIDTH / 2 - 150, 156), "center", bold=True)
        text(surf, "WASD, mouse, E", 14, (190, 190, 200), (WIDTH / 2 - 150, 262), "center")
        art.draw_plush(surf, (WIDTH / 2 + 150, 238), yel["kind"], -1, self.t * 6 if self.want_p2 else 0,
                       1.5 if self.want_p2 else 1.1)
        text(surf, f"PLAYER 2: {yel['name'].upper()}", 18, WHITE if self.want_p2 else (130, 130, 140),
             (WIDTH / 2 + 150, 156), "center", bold=True)
        text(surf, "arrows, Enter  (press 2 to leave)" if self.want_p2 else "press 2 to join!", 14,
             YELLOW if not self.want_p2 else (190, 190, 200), (WIDTH / 2 + 150, 262), "center", bold=not self.want_p2)
        cur = self.menu_i if self.menu_mode == "chapters" else self.level_menu_i
        if self.menu_mode == "levels":
            text(surf, f"CHAPTER {CHAPTER_NAMES[self.menu_i]}", 18, YELLOW, (WIDTH / 2, 302), "center", bold=True)
        for i, (r, label) in enumerate(zip(self.menu_rects(), self.menu_items())):
            sel = i == cur
            alpha_rect(surf, (60, 80, 120) if sel else HUD_BG, 225 if sel else 170, r, 8)
            text(surf, label, 21, YELLOW if sel else WHITE, r.center, "center", bold=True)
        hint = "Up / Down + Enter to choose a chapter" if self.menu_mode == "chapters" else \
            "Enter to play this level   Esc: back"
        text(surf, hint, 15, (230, 230, 230), (WIDTH - 16, HEIGHT - 14), "bottomright")

    def draw_end(self, surf):
        world.draw_ocean(surf, self.cam, self.t, (24, 52, 92), (210, 150, 120))
        alpha_rect(surf, BLACK, 110, (0, 0, WIDTH, HEIGHT))
        text(surf, "THE END", 72, YELLOW, (WIDTH / 2, 100), "center", bold=True)
        lines = ["The Kraken sinks back into the deep, never to bother the Midway again.",
                 "At sunset the ship glides into San Diego Bay and ties up at Navy Pier.",
                 "",
                 "The real USS Midway served from 1945 to 1992, longer than any other",
                 "U.S. aircraft carrier of the 20th century. Today she is a museum at",
                 "Navy Pier in San Diego, where you can walk her decks yourself."]
        for i, s in enumerate(lines):
            text(surf, s, 24, WHITE, (WIDTH / 2, 180 + i * 34), "center")
        for i, c in enumerate(CHARACTERS):
            art.draw_plush(surf, (WIDTH / 2 - (len(CHARACTERS) - 1) * 70 + i * 140, 520), c["kind"], 1,
                           self.t * 6, 1.4)
        m, s = divmod(int(self.stats["time"]), 60)
        text(surf, f"Time aboard: {m}:{s:02d}      Enter: back to the title screen", 20, (220, 220, 220),
             (WIDTH / 2, 620), "center")

    def draw(self):
        surf = self.screen
        st = self.state
        under = self.paused_from if st == "paused" else st
        if st == "title":
            self.draw_title(surf)
        elif st == "end":
            self.draw_end(surf)
        elif under == "mini" and self.mini:
            self.mini.draw(surf, self)
        else:
            cam = self.draw_level(surf)
            hud.draw_hud(self, surf, cam)
            if self.fade:
                f = self.fade
                k = f["t"] / 0.6 if f["stage"] == "out" else 1 - f["t"] / 0.6
                k = max(0.0, min(1.0, k))
                alpha_rect(surf, BLACK, 255 * k, (0, 0, WIDTH, HEIGHT))
                text(surf, f["msg"], 26, WHITE, (WIDTH / 2, HEIGHT / 2), "center", bold=True, alpha=int(255 * k))
        if st == "paused":
            alpha_rect(surf, BLACK, 150, (0, 0, WIDTH, HEIGHT))
            text(surf, "PAUSED", 64, YELLOW, (WIDTH / 2, HEIGHT / 2 - 60), "center", bold=True)
            text(surf, "Esc: resume     Q: quit to title", 24, WHITE, (WIDTH / 2, HEIGHT / 2 + 10), "center")
        elif st == "gameover":
            alpha_rect(surf, BLACK, 150, (0, 0, WIDTH, HEIGHT))
            text(surf, "TOO MUCH SMOKE!", 60, (255, 110, 90), (WIDTH / 2, HEIGHT / 2 - 60), "center", bold=True)
            text(surf, "R: try again     Esc: title screen", 24, WHITE, (WIDTH / 2, HEIGHT / 2 + 10), "center")
        pygame.display.flip()

    async def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 1 / 30)
            for ev in pygame.event.get():
                self.handle_event(ev)
            self.update(dt)
            self.draw()
            await asyncio.sleep(0)  # lets the browser build (pygbag) breathe each frame


if __name__ == "__main__":
    asyncio.run(Game().run())
