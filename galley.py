"""The galley cookline: cook and serve dinner orders before time runs out.

Grab ingredients from the bins, cook patties on the grill and tots in the
fryer (don't let them burn!), build the order on a plate on the center
counter, and carry the plate to the serving window. Two cooks work great
together.
"""
import random

import pygame

from settings import *
from util import V, text, alpha_rect
from entities import Particle
from world import STATIONS
import art

RECIPES = {"Slider": frozenset({"bun", "patty"}), "Tots": frozenset({"tots"}),
           "Slider + Tots": frozenset({"bun", "patty", "tots"})}
COOK_TIME = 4.0
BURN_AFTER = 8.0
COOKS = {"patty_raw": ("patty", "patty_burnt"), "tots_frozen": ("tots", "tots_burnt")}
NICE = {"bun": "bun", "patty_raw": "raw patty", "patty": "cooked patty", "patty_burnt": "burnt patty",
        "tots_frozen": "frozen tots", "tots": "tots", "tots_burnt": "burnt tots"}


class Cookline:
    def __init__(self, coop):
        self.coop = coop
        self.slots = {"grill0": None, "grill1": None, "fryer": None}  # {"raw": name, "t": seconds}
        self.plates = {"plate0": {"items": set()}, "plate1": {"items": set()}}
        self.respawn = {}
        self.orders = []
        self.served = 0
        self.missed = 0
        self.time = 150.0
        self.goal = 8 if coop else 6
        self.next_order = 1.0
        self.gap = 10.0 if coop else 13.0
        self.done = False
        self.msg = None

    # --- helpers -----------------------------------------------------------------------
    @staticmethod
    def cooked_state(slot):
        done, burnt = COOKS[slot["raw"]]
        if slot["t"] < COOK_TIME:
            return slot["raw"]
        if slot["t"] < COOK_TIME + BURN_AFTER:
            return done
        return burnt

    def say(self, game, s):
        game.set_toast(s, 1.6)

    # --- interaction ---------------------------------------------------------------------
    def prompt(self, sid, pl):
        h = pl.held
        if sid in ("bun", "patty_raw", "tots_frozen"):
            return f"[E] Take {NICE[sid]}" if h is None else None
        if sid in self.slots:
            slot = self.slots[sid]
            want = "patty_raw" if sid.startswith("grill") else "tots_frozen"
            if slot is None and h == want:
                return "[E] Start cooking"
            if slot is not None and h is None:
                return f"[E] Take {NICE[self.cooked_state(slot)]}"
            return None
        if sid in self.plates:
            plate = self.plates[sid]
            if plate is None:
                return "[E] Put plate down" if isinstance(h, dict) else None
            if h is None:
                return "[E] Pick up plate"
            if isinstance(h, str):
                return f"[E] Add {NICE[h]} to plate"
            return None
        if sid == "window":
            return "[E] Serve!" if isinstance(h, dict) else None
        if sid == "trash":
            return "[E] Throw away" if h is not None else None
        return None

    def use(self, sid, pl, game):
        h = pl.held
        if sid in ("bun", "patty_raw", "tots_frozen"):
            if h is None:
                pl.held = sid
            return
        if sid in self.slots:
            slot = self.slots[sid]
            want = "patty_raw" if sid.startswith("grill") else "tots_frozen"
            if slot is None and h == want:
                self.slots[sid] = {"raw": h, "t": 0.0}
                pl.held = None
            elif slot is not None and h is None:
                pl.held = self.cooked_state(slot)
                self.slots[sid] = None
            return
        if sid in self.plates:
            plate = self.plates[sid]
            if plate is None:
                if isinstance(h, dict):
                    self.plates[sid] = h
                    self.respawn.pop(sid, None)
                    pl.held = None
            elif h is None:
                pl.held = plate
                self.plates[sid] = None
                self.respawn[sid] = 2.0
            elif isinstance(h, str):
                if h in ("patty_raw", "tots_frozen"):
                    self.say(game, "Cook it first!")
                elif h.endswith("burnt"):
                    self.say(game, "That's burnt! Toss it in the trash.")
                elif h in plate["items"]:
                    self.say(game, "This plate already has that.")
                else:
                    plate["items"].add(h)
                    pl.held = None
            return
        if sid == "window" and isinstance(h, dict):
            items = frozenset(h["items"])
            for o in self.orders:
                if RECIPES[o["name"]] == items:
                    self.orders.remove(o)
                    self.served += 1
                    pl.held = None
                    game.float_text(pl.pos - V(0, 50), f"Order up! {o['name']}", GREEN, 22)
                    return
            self.say(game, "Empty plate!" if not items else "Nobody ordered that! Check the tickets.")
            return
        if sid == "trash" and h is not None:
            pl.held = None

    # --- update --------------------------------------------------------------------------
    def update(self, dt, game):
        if self.done:
            return
        self.time -= dt
        for sid, slot in self.slots.items():
            if slot:
                slot["t"] += dt
                pos = STATIONS[sid][1]
                state = self.cooked_state(slot)
                if state.endswith("burnt") and random.random() < dt * 10:
                    game.particles.append(Particle(pos + V(random.uniform(-10, 10), -6), V(0, -40), 1.2,
                                                   (60, 60, 64), 8, drag=0.5, kind="smoke", grow=14))
                elif random.random() < dt * 5:
                    game.particles.append(Particle(pos + V(random.uniform(-10, 10), -6), V(0, -30), 0.8,
                                                   (235, 235, 240), 5, drag=0.5, kind="smoke", grow=8))
        for sid in list(self.respawn):
            self.respawn[sid] -= dt
            if self.respawn[sid] <= 0:
                del self.respawn[sid]
                if self.plates[sid] is None:
                    self.plates[sid] = {"items": set()}
        self.next_order -= dt
        if self.next_order <= 0 and len(self.orders) < 4:
            self.next_order = self.gap
            name = random.choice(["Slider", "Slider", "Tots", "Slider + Tots"])
            self.orders.append({"name": name, "t": 0.0, "max": 55.0})
        for o in list(self.orders):
            o["t"] += dt
            if o["t"] >= o["max"]:
                self.orders.remove(o)
                self.missed += 1
                self.say(game, f"Too slow! A hungry sailor gave up on their {o['name']}.")
        if self.served >= self.goal or self.time <= 0:
            self.done = True

    # --- draw ----------------------------------------------------------------------------
    def draw(self, surf, cam):
        for sid, slot in self.slots.items():
            d = STATIONS[sid][1] - cam
            if slot:
                art.draw_food(surf, d, self.cooked_state(slot), 1.0)
                k = min(1.0, slot["t"] / COOK_TIME)
                bar = pygame.Rect(d.x - 22, d.y + 20, 44, 6)
                pygame.draw.rect(surf, (30, 30, 30), bar)
                col = GREEN if k < 1 else (RED if slot["t"] > COOK_TIME + BURN_AFTER * 0.6 else YELLOW)
                pygame.draw.rect(surf, col, (bar.x, bar.y, bar.w * k, bar.h))
        for sid in ("bun", "patty_raw", "tots_frozen"):
            art.draw_food(surf, STATIONS[sid][1] - cam, sid, 0.9)
        for sid, plate in self.plates.items():
            if plate is not None:
                art.draw_food(surf, STATIONS[sid][1] - cam, plate, 1.1)

    def draw_hud(self, surf):
        x = 420
        for o in self.orders:
            r = pygame.Rect(x, 8, 150, 78)
            pygame.draw.rect(surf, (250, 248, 236), r, border_radius=6)
            pygame.draw.rect(surf, (180, 170, 140), r, 2, border_radius=6)
            text(surf, o["name"], 15, (40, 40, 40), (r.centerx, r.y + 12), "center", bold=True, shadow=False)
            art.draw_food(surf, (r.centerx, r.y + 42), {"items": set(RECIPES[o["name"]])}, 0.9)
            k = 1 - o["t"] / o["max"]
            pygame.draw.rect(surf, (220, 220, 210), (r.x + 8, r.bottom - 12, r.w - 16, 6))
            pygame.draw.rect(surf, GREEN if k > 0.4 else (YELLOW if k > 0.2 else RED),
                             (r.x + 8, r.bottom - 12, (r.w - 16) * k, 6))
            x += 160
        m, s = divmod(max(0, int(self.time)), 60)
        alpha_rect(surf, HUD_BG, 200, (14, 94, 300, 54), 8)
        text(surf, f"SERVED {self.served}/{self.goal}", 20, GREEN if self.served >= self.goal else WHITE,
             (26, 104), bold=True)
        text(surf, f"{m}:{s:02d}", 20, WHITE if self.time > 20 else RED, (240, 104), bold=True)
        text(surf, "Burnt food smokes: toss it!", 13, (200, 200, 200), (26, 128))
