"""Organizing Planes: fit every aircraft into the hangar bay.

Drag aircraft from the tray onto the hangar floor. Right-click, R or the mouse
wheel rotates the one you're holding. Support pillars can't be covered. Each
puzzle is built from a known arrangement, so it is always solvable, and the
hint button uses that arrangement.
"""
import math
import random

import pygame

from settings import *
from util import V, text, alpha_rect
import art

TYPES = {"c2": (3, 4), "jet": (2, 3), "helo": (2, 2), "tractor": (1, 2)}
NAMES = {"c2": "C-2 Greyhound", "jet": "Jet", "helo": "Helicopter", "tractor": "Tow tractor"}
PUZZLES = [
    (8, 5, [(4, 2)], ["c2", "jet", "jet", "helo", "tractor", "tractor"]),
    (9, 6, [(3, 1), (6, 4)], ["c2", "c2", "jet", "jet", "helo", "helo", "tractor", "tractor"]),
    (10, 6, [(2, 2), (5, 3), (8, 1)], ["c2", "c2", "jet", "jet", "jet", "helo", "helo", "tractor", "tractor"]),
]
CELL = 64
GRID_X, GRID_Y = 70, 150
TRAY = pygame.Rect(770, 150, 470, 470)
TCELL = 30


def construct(cols, rows, pillars, want):
    """Place every piece somewhere legal (biggest first). Returns {piece index: (x, y, w, h)}."""
    order = sorted(range(len(want)), key=lambda i: -TYPES[want[i]][0] * TYPES[want[i]][1])
    for seed in range(1, 20000):
        rnd = random.Random(seed)
        occ = set(pillars)
        sol = {}
        for i in order:
            w, h = TYPES[want[i]]
            for _ in range(300):
                ww, hh = (w, h) if rnd.random() < 0.5 else (h, w)
                x, y = rnd.randrange(cols - ww + 1), rnd.randrange(rows - hh + 1)
                cells = {(x + a, y + b) for a in range(ww) for b in range(hh)}
                if not cells & occ:
                    occ |= cells
                    sol[i] = (x, y, ww, hh)
                    break
            else:
                break
        if len(sol) == len(want):
            return sol
    raise RuntimeError("no packing found")


class Pack:
    uses_mouse = True  # show the normal mouse pointer

    def __init__(self, game):
        self.idx = 0
        self.t = 0.0
        self.load()

    def load(self):
        self.cols, self.rows, self.pillars, want = PUZZLES[self.idx]
        self.solution = construct(self.cols, self.rows, self.pillars, want)
        rnd = random.Random(self.idx)
        self.pieces = []
        for i, kind in enumerate(want):
            w, h = TYPES[kind]
            if rnd.random() < 0.5:
                w, h = h, w
            self.pieces.append({"kind": kind, "w": w, "h": h, "cell": None, "tray": V()})
        self.layout_tray()
        self.held = None  # (index, grab offset in px)
        self.done_t = None
        self.msg = None

    def layout_tray(self):
        x, y, row_h = TRAY.x + 16, TRAY.y + 40, 0
        for p in self.pieces:
            if p["cell"] is not None:
                continue
            w, h = p["w"] * TCELL, p["h"] * TCELL
            if x + w > TRAY.right - 10:
                x, y, row_h = TRAY.x + 16, y + row_h + 14, 0
            p["tray"] = V(x, y)
            x += w + 14
            row_h = max(row_h, h)

    def grid_rect(self, x, y, w, h):
        return pygame.Rect(GRID_X + x * CELL, GRID_Y + y * CELL, w * CELL, h * CELL)

    def occupied(self, skip=None):
        occ = set(self.pillars)
        for i, p in enumerate(self.pieces):
            if i != skip and p["cell"] is not None:
                x, y = p["cell"]
                occ |= {(x + a, y + b) for a in range(p["w"]) for b in range(p["h"])}
        return occ

    def fits(self, i, x, y):
        p = self.pieces[i]
        if x < 0 or y < 0 or x + p["w"] > self.cols or y + p["h"] > self.rows:
            return False
        cells = {(x + a, y + b) for a in range(p["w"]) for b in range(p["h"])}
        return not cells & self.occupied(skip=i)

    def say(self, s, dur=1.6):
        self.msg = [s, dur]

    def check_done(self):
        if all(p["cell"] is not None for p in self.pieces) and self.done_t is None:
            self.done_t = 1.8

    def hint(self):
        for i, p in enumerate(self.pieces):
            x, y, w, h = self.solution[i]
            if p["cell"] == (x, y) and (p["w"], p["h"]) == (w, h):
                continue
            # clear whatever sits where this piece belongs, then drop it in
            want = {(x + a, y + b) for a in range(w) for b in range(h)}
            for j, o in enumerate(self.pieces):
                if j != i and o["cell"] is not None:
                    ox, oy = o["cell"]
                    if want & {(ox + a, oy + b) for a in range(o["w"]) for b in range(o["h"])}:
                        o["cell"] = None
            p["w"], p["h"], p["cell"] = w, h, (x, y)
            self.layout_tray()
            self.say(f"Hint: the {NAMES[p['kind']]} goes here.")
            self.check_done()
            return

    # --- update / input ---------------------------------------------------------------------
    def update(self, dt, game):
        self.t += dt
        if self.msg:
            self.msg[1] -= dt
            if self.msg[1] <= 0:
                self.msg = None
        if self.done_t is not None:
            self.done_t -= dt
            if self.done_t <= 0:
                self.done_t = None
                if self.idx + 1 < len(PUZZLES):
                    self.idx += 1
                    self.load()
                else:
                    game.end_mini({})

    def piece_at(self, pos):
        for i, p in enumerate(self.pieces):
            if p["cell"] is not None:
                r = self.grid_rect(*p["cell"], p["w"], p["h"])
            else:
                r = pygame.Rect(p["tray"], (p["w"] * TCELL, p["h"] * TCELL))
            if r.collidepoint(pos):
                return i
        return None

    def rotate_held(self):
        if self.held is None:
            return
        p = self.pieces[self.held]
        p["w"], p["h"] = p["h"], p["w"]

    def handle_event(self, ev, game):
        if self.done_t is not None:
            return
        if ev.type == pygame.MOUSEBUTTONDOWN:
            if ev.button == 1:
                i = self.piece_at(ev.pos)
                if i is not None:
                    self.held = i
                    self.pieces[i]["cell"] = None
            elif ev.button in (3, 4, 5):
                self.rotate_held()
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self.held is not None:
            i = self.held
            p = self.pieces[i]
            mx, my = ev.pos
            x = round((mx - p["w"] * CELL / 2 - GRID_X) / CELL)
            y = round((my - p["h"] * CELL / 2 - GRID_Y) / CELL)
            if self.fits(i, x, y):
                p["cell"] = (x, y)
                self.check_done()
            elif pygame.Rect(GRID_X, GRID_Y, self.cols * CELL, self.rows * CELL).collidepoint(ev.pos):
                self.say("Doesn't fit there! Try rotating it (right-click or R).")
            self.held = None
            self.layout_tray()
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_r:
                self.rotate_held()
            elif ev.key == pygame.K_h:
                self.hint()
            elif ev.key == pygame.K_BACKSPACE:
                for p in self.pieces:
                    p["cell"] = None
                self.layout_tray()
            elif ev.key == pygame.K_TAB:
                for i, p in enumerate(self.pieces):
                    x, y, w, h = self.solution[i]
                    p["w"], p["h"], p["cell"] = w, h, (x, y)
                self.check_done()

    # --- draw --------------------------------------------------------------------------------
    def draw_piece(self, surf, p, rect, cell):
        hold = rect.inflate(-6, -6)
        col = {"c2": (120, 100, 40), "jet": (60, 66, 78), "helo": (70, 84, 70), "tractor": (110, 96, 40)}[p["kind"]]
        pygame.draw.rect(surf, col, hold, border_radius=8)
        pygame.draw.rect(surf, (170, 176, 188), hold, 2, border_radius=8)
        vertical = p["h"] > p["w"]
        ang = 0.0 if vertical else math.pi / 2
        sc = cell / 64
        c = hold.center
        if p["kind"] == "c2":
            art.draw_c2(surf, c, ang, 1.15 * sc, None, folded=True)
        elif p["kind"] == "jet":
            art.draw_jet(surf, c, ang, 1.2 * sc)
        elif p["kind"] == "helo":
            art.draw_helo(surf, c, 0.6, self.t, 1.2 * sc, spin=False)
        else:
            art.draw_tractor(surf, c, ang, 1.5 * sc)

    def draw(self, surf, game):
        surf.fill((22, 26, 34))
        text(surf, "CHAPTER 3, LEVEL 2: ORGANIZING PLANES", 22, YELLOW, (GRID_X, 40), bold=True)
        text(surf, f"Hangar Bay layout {self.idx + 1} of {len(PUZZLES)}: fit EVERY aircraft into the bay.", 18,
             WHITE, (GRID_X, 74))
        text(surf, "Drag to place.  Right-click / R / wheel rotates.  H hint.  Backspace clears.  (Tab: skip)",
             15, (200, 200, 205), (GRID_X, 100))
        g = pygame.Rect(GRID_X, GRID_Y, self.cols * CELL, self.rows * CELL)
        pygame.draw.rect(surf, (54, 56, 62), g.inflate(24, 24), border_radius=8)
        pygame.draw.rect(surf, (86, 88, 92), g)
        for x in range(self.cols + 1):
            pygame.draw.line(surf, (74, 76, 80), (g.x + x * CELL, g.y), (g.x + x * CELL, g.bottom))
        for y in range(self.rows + 1):
            pygame.draw.line(surf, (74, 76, 80), (g.x, g.y + y * CELL), (g.right, g.y + y * CELL))
        pygame.draw.rect(surf, YELLOW, g, 2)
        for x, y in self.pillars:
            r = self.grid_rect(x, y, 1, 1).inflate(-12, -12)
            pygame.draw.rect(surf, (40, 42, 48), r, border_radius=4)
            pygame.draw.rect(surf, (230, 190, 50), r, 3, border_radius=4)
        # ghost preview for the held piece
        if self.held is not None:
            p = self.pieces[self.held]
            mx, my = pygame.mouse.get_pos()
            x = round((mx - p["w"] * CELL / 2 - GRID_X) / CELL)
            y = round((my - p["h"] * CELL / 2 - GRID_Y) / CELL)
            if g.collidepoint(mx, my):
                ok = self.fits(self.held, x, y)
                ghost = pygame.Surface((p["w"] * CELL, p["h"] * CELL), pygame.SRCALPHA)
                ghost.fill((90, 220, 120, 70) if ok else (230, 70, 60, 70))
                surf.blit(ghost, (GRID_X + x * CELL, GRID_Y + y * CELL))
        for i, p in enumerate(self.pieces):
            if p["cell"] is not None and i != self.held:
                self.draw_piece(surf, p, self.grid_rect(*p["cell"], p["w"], p["h"]), CELL)
        alpha_rect(surf, HUD_BG, 220, TRAY, 10)
        text(surf, "AIRCRAFT TO PARK", 16, (200, 200, 210), (TRAY.x + 16, TRAY.y + 12), bold=True)
        for i, p in enumerate(self.pieces):
            if p["cell"] is None and i != self.held:
                self.draw_piece(surf, p, pygame.Rect(p["tray"], (p["w"] * TCELL, p["h"] * TCELL)), TCELL)
        left = sum(1 for p in self.pieces if p["cell"] is None)
        text(surf, f"{left} left to park", 18, WHITE, (TRAY.x + 16, TRAY.bottom - 30), bold=True)
        if self.held is not None:
            p = self.pieces[self.held]
            mx, my = pygame.mouse.get_pos()
            r = pygame.Rect(0, 0, p["w"] * CELL, p["h"] * CELL)
            r.center = (mx, my)
            self.draw_piece(surf, p, r, CELL)
        if self.msg:
            text(surf, self.msg[0], 20, (255, 200, 150), (GRID_X + g.w / 2, g.bottom + 40), "center", bold=True)
        if self.done_t is not None:
            text(surf, "BAY PACKED!", 60, GREEN, g.center, "center", bold=True)
