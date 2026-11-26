"""Deck Shuffle: a sliding-block puzzle on the aircraft handler's board.

Real carriers plan deck moves on a table-sized model of the flight deck
(nicknamed the "Ouija board"). Jets only roll forward/back along their length;
helicopters can be moved any direction. Get the Greyhound to the elevator.
"""
import math
from collections import deque

import pygame

from settings import *
from util import V, text, alpha_rect
import art

N = 6
EXIT_ROW = 2
CELL = 84
BOARD = pygame.Rect(120, 112, N * CELL, N * CELL)

# (kind, x, y, w, h). The first piece is always the Greyhound.
PUZZLES = [
    [("c2", 1, 2, 2, 1), ("helo", 1, 3, 2, 2), ("jet", 1, 0, 1, 2), ("big", 0, 0, 1, 3),
     ("jet", 4, 0, 1, 2), ("big", 3, 0, 1, 3)],
    [("c2", 1, 2, 2, 1), ("big", 4, 3, 1, 3), ("jet", 4, 1, 1, 2), ("big", 3, 0, 1, 3), ("helo", 2, 3, 2, 2),
     ("big", 0, 2, 1, 3), ("big", 5, 1, 1, 3), ("jet", 1, 0, 1, 2), ("big", 0, 5, 3, 1)],
    [("c2", 0, 2, 2, 1), ("helo", 2, 1, 2, 2), ("helo", 4, 0, 2, 2), ("jet", 4, 4, 1, 2), ("big", 1, 3, 3, 1),
     ("jet", 1, 4, 1, 2), ("jet", 2, 4, 2, 1), ("jet", 2, 0, 2, 1), ("jet", 0, 0, 1, 2), ("jet", 0, 4, 1, 2),
     ("jet", 1, 0, 1, 2)],
]
JET_COLORS = [(150, 158, 168), (140, 150, 132), (168, 160, 150), (130, 144, 160)]


def axis(kind, w, h):
    return "any" if kind == "helo" else ("h" if w > h else "v")


def cells(x, y, w, h):
    return {(x + i, y + j) for i in range(w) for j in range(h)}


def solve(pieces):
    """Shortest solution as a list of (piece index, dx, dy) one-cell moves."""
    start = tuple((p["x"], p["y"]) for p in pieces)
    dims = [(p["w"], p["h"], p["axis"]) for p in pieces]
    prev = {start: None}
    q = deque([start])
    while q:
        st = q.popleft()
        if st[0][0] == N - dims[0][0]:
            path = []
            while prev[st]:
                st, mv = prev[st]
                path.append(mv)
            return path[::-1]
        for i, (x, y) in enumerate(st):
            w, h, ax = dims[i]
            occ = set()
            for j, (ox, oy) in enumerate(st):
                if j != i:
                    occ |= cells(ox, oy, dims[j][0], dims[j][1])
            dirs = {"h": ((1, 0), (-1, 0)), "v": ((0, 1), (0, -1))}.get(ax, ((1, 0), (-1, 0), (0, 1), (0, -1)))
            for dx, dy in dirs:
                nx, ny = x + dx, y + dy
                if nx < 0 or ny < 0 or nx + w > N or ny + h > N or cells(nx, ny, w, h) & occ:
                    continue
                ns = st[:i] + ((nx, ny),) + st[i + 1:]
                if ns not in prev:
                    prev[ns] = (st, (i, dx, dy))
                    q.append(ns)
    return None


class Shuffle:
    uses_mouse = True  # show the normal mouse pointer

    def __init__(self, game):
        self.idx = 0
        self.total_moves = 0
        self.t = 0.0
        self.load()

    def load(self):
        self.pieces = []
        for i, (kind, x, y, w, h) in enumerate(PUZZLES[self.idx]):
            self.pieces.append({"kind": kind, "x": x, "y": y, "w": w, "h": h, "axis": axis(kind, w, h),
                                "col": JET_COLORS[i % len(JET_COLORS)], "vis": V(x, y)})
        self.sel = 0
        self.moves = 0
        self.history = []
        self.drag = None
        self.win_t = None
        self.hint = None
        self.best = len(solve(self.pieces))

    # --- rules ---------------------------------------------------------------------------
    def can_move(self, i, dx, dy):
        p = self.pieces[i]
        if p["axis"] == "h" and dy or p["axis"] == "v" and dx:
            return False
        nx, ny = p["x"] + dx, p["y"] + dy
        if nx < 0 or ny < 0 or nx + p["w"] > N or ny + p["h"] > N:
            return False
        new = cells(nx, ny, p["w"], p["h"])
        for j, o in enumerate(self.pieces):
            if j != i and new & cells(o["x"], o["y"], o["w"], o["h"]):
                return False
        return True

    def move(self, i, dx, dy):
        if self.win_t is not None or not self.can_move(i, dx, dy):
            return False
        p = self.pieces[i]
        self.history.append((i, p["x"], p["y"]))
        p["x"] += dx
        p["y"] += dy
        self.moves += 1
        self.hint = None
        if i == 0 and p["x"] == N - p["w"]:
            self.win_t = 1.6
        return True

    def undo(self):
        if self.history and self.win_t is None:
            i, x, y = self.history.pop()
            self.pieces[i]["x"], self.pieces[i]["y"] = x, y
            self.moves += 1

    def show_hint(self):
        sol = solve(self.pieces)
        if sol:
            self.hint = sol[0]
            self.sel = sol[0][0]

    def piece_at(self, cx, cy):
        for i, p in enumerate(self.pieces):
            if (cx, cy) in cells(p["x"], p["y"], p["w"], p["h"]):
                return i
        return None

    @staticmethod
    def cell_of(pos):
        return int((pos[0] - BOARD.x) // CELL), int((pos[1] - BOARD.y) // CELL)

    # --- update / input -----------------------------------------------------------------------
    def update(self, dt, game):
        self.t += dt
        for p in self.pieces:
            tgt = V(p["x"], p["y"])
            p["vis"] += (tgt - p["vis"]) * min(1.0, dt * 16)
        if self.win_t is not None:
            self.win_t -= dt
            self.pieces[0]["vis"].x += dt * 3  # roll off onto the elevator
            if self.win_t <= 0:
                self.win_t = None
                self.total_moves += self.moves
                if self.idx + 1 < len(PUZZLES):
                    self.idx += 1
                    self.load()
                else:
                    game.end_mini({"moves": self.total_moves})

    def handle_event(self, ev, game):
        if ev.type == pygame.KEYDOWN:
            k = ev.key
            dirs = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1),
                    pygame.K_a: (-1, 0), pygame.K_d: (1, 0), pygame.K_w: (0, -1), pygame.K_s: (0, 1)}
            if k in dirs:
                self.move(self.sel, *dirs[k])
            elif k in (pygame.K_SPACE, pygame.K_e):
                self.sel = (self.sel + 1) % len(self.pieces)
            elif k == pygame.K_u:
                self.undo()
            elif k == pygame.K_r:
                self.total_moves += self.moves
                self.load()
            elif k == pygame.K_h:
                self.show_hint()
            elif k == pygame.K_TAB and self.win_t is None:
                p = self.pieces[0]
                for o in self.pieces[1:]:  # clear the runway the cheaty way
                    o["y"] = -10
                p["x"] = N - p["w"]
                self.win_t = 1.0
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            i = self.piece_at(*self.cell_of(ev.pos))
            if i is not None:
                self.sel = i
                self.drag = {"i": i, "cell": self.cell_of(ev.pos)}
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            self.drag = None
        elif ev.type == pygame.MOUSEMOTION and self.drag:
            cx, cy = self.cell_of(ev.pos)
            ox, oy = self.drag["cell"]
            i = self.drag["i"]
            while (cx, cy) != (ox, oy):  # step one cell at a time toward the mouse
                dx = (cx > ox) - (cx < ox)
                dy = (cy > oy) - (cy < oy)
                if dx and self.move(i, dx, 0):
                    ox += dx
                elif dy and self.move(i, 0, dy):
                    oy += dy
                else:
                    break
            self.drag["cell"] = (ox, oy)

    # --- draw ------------------------------------------------------------------------------------
    def draw(self, surf, game):
        surf.fill((22, 26, 34))
        for y in range(0, HEIGHT, 24):
            pygame.draw.line(surf, (28, 32, 42), (0, y), (WIDTH, y))
        # table and board
        pygame.draw.rect(surf, (110, 78, 48), BOARD.inflate(60, 60), border_radius=14)
        pygame.draw.rect(surf, (78, 54, 32), BOARD.inflate(60, 60), 4, border_radius=14)
        pygame.draw.rect(surf, (78, 82, 88), BOARD)
        for i in range(N + 1):
            pygame.draw.line(surf, (94, 98, 104), (BOARD.x + i * CELL, BOARD.y), (BOARD.x + i * CELL, BOARD.bottom))
            pygame.draw.line(surf, (94, 98, 104), (BOARD.x, BOARD.y + i * CELL), (BOARD.right, BOARD.y + i * CELL))
        ex = pygame.Rect(BOARD.right, BOARD.y + EXIT_ROW * CELL, CELL * 1.4, CELL)
        surf.fill((96, 100, 106), ex)
        for k in range(0, int(ex.h), 14):
            pygame.draw.line(surf, YELLOW if (k // 14) % 2 else (30, 30, 30), (ex.right - 6, ex.y + k),
                             (ex.right - 6, ex.y + k + 7), 6)
        text(surf, "ELEVATOR", 14, YELLOW, (ex.centerx, ex.bottom + 12), "center", bold=True)
        for i, p in enumerate(self.pieces):
            self.draw_piece(surf, i, p)
        if self.hint:
            i, dx, dy = self.hint
            p = self.pieces[i]
            c = V(BOARD.x + (p["x"] + p["w"] / 2) * CELL, BOARD.y + (p["y"] + p["h"] / 2) * CELL)
            d = V(dx, dy)
            tip = c + d * (max(p["w"], p["h"]) * CELL / 2 + 26 + math.sin(self.t * 8) * 4)
            pygame.draw.polygon(surf, YELLOW, [tip + d * 16, tip + V(-d.y, d.x) * 12, tip - V(-d.y, d.x) * 12])
        # side panel
        px = BOARD.right + 150
        text(surf, "CHAPTER 1, LEVEL 3: DECK SHUFFLE", 22, YELLOW, (px, 112), bold=True)
        text(surf, f"Puzzle {self.idx + 1} of {len(PUZZLES)}", 26, WHITE, (px, 150), bold=True)
        lines = ["Get the Greyhound (yellow) onto the ELEVATOR.",
                 "",
                 "Jets only roll forward and back.",
                 "Helicopters can be moved in any direction.",
                 "",
                 "Drag a piece with the mouse,",
                 "or Space to pick one + arrow keys.",
                 "",
                 "H  hint      U  undo      R  restart",
                 "(Tab: skip)"]
        for i, s in enumerate(lines):
            text(surf, s, 18, (215, 215, 220), (px, 196 + i * 26))
        text(surf, f"Moves: {self.moves}     Best possible: {self.best}", 20, WHITE, (px, 480), bold=True)
        if self.win_t is not None:
            text(surf, "CLEARED!", 54, GREEN, (BOARD.centerx, BOARD.centery), "center", bold=True)

    def draw_piece(self, surf, i, p):
        r = pygame.Rect(BOARD.x + p["vis"].x * CELL + 4, BOARD.y + p["vis"].y * CELL + 4,
                        p["w"] * CELL - 8, p["h"] * CELL - 8)
        hero = i == 0
        base = (120, 100, 40) if hero else ((70, 84, 70) if p["kind"] == "helo" else (60, 66, 78))
        pygame.draw.rect(surf, base, r, border_radius=10)
        edge = YELLOW if hero else (150, 156, 168)
        pygame.draw.rect(surf, edge, r, 3 if i != self.sel else 5, border_radius=10)
        if i == self.sel:
            pygame.draw.rect(surf, WHITE, r.inflate(6, 6), 2, border_radius=12)
        c = r.center
        if p["kind"] == "helo":
            art.draw_helo(surf, c, 0.6, self.t, 1.05)
        elif hero:
            art.draw_c2(surf, c, math.pi / 2, 0.62, None, folded=True)
        else:
            horiz = p["w"] > p["h"]
            ang = math.pi / 2 if horiz else 0.0
            length = max(p["w"], p["h"])
            if p["kind"] == "big":  # E-2 Hawkeye: same airframe family, with a radar dome on top
                sc = 0.78 if length == 3 else 0.6
                art.draw_c2(surf, c, ang, sc, None, folded=True)
                pygame.draw.ellipse(surf, (225, 225, 230), pygame.Rect(0, 0, 58 * sc, 58 * sc).move(
                    c[0] - 29 * sc, c[1] - 29 * sc))
                pygame.draw.line(surf, (60, 64, 72), (c[0] - 26 * sc, c[1]), (c[0] + 26 * sc, c[1]), 2)
                pygame.draw.ellipse(surf, (120, 124, 130), pygame.Rect(0, 0, 58 * sc, 58 * sc).move(
                    c[0] - 29 * sc, c[1] - 29 * sc), 2)
            else:
                art.draw_jet(surf, c, ang, 0.82, color=p["col"])
