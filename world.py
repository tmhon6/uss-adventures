"""Ship geometry for every walkable level, plus pre-rendered level art.

Levels:
  deck    - the flight deck (polygon, open ocean around it)
  hangar  - the hangar bay, directly below the deck (same coordinates, so
            elevators line up)
  below   - below decks: mess, head, berthing, main machinery room
  island  - the island superstructure: Pri-Fly and the navigation bridge

Levels connect through Portals (elevators, ladders, the island door).
Aircraft on the deck/hangar are dynamic (`level.jets`) so they can be launched.
"""
import math
import random

import pygame

from settings import *
from util import (V, point_in_poly, dist_point_segment, circle_rect, shift, heading,
                  font, lerp_color, dashed)

SHIP_CENTER = V(500, 1400)

# --- Flight deck -------------------------------------------------------------------
DECK_POLY = [(440, 60), (560, 60), (700, 230), (740, 700), (750, 1500), (750, 2650),
             (700, 2720), (330, 2720), (280, 2450), (70, 1150), (80, 980), (270, 820), (300, 230)]
ISLAND = pygame.Rect(680, 1250, 66, 370)
ISLAND_DOOR = pygame.Rect(644, 1415, 36, 60)
ELEVATORS = {
    "Forward elevator": pygame.Rect(640, 1000, 95, 110),
    "Aft elevator": pygame.Rect(640, 1760, 100, 110),
    "Port elevator": pygame.Rect(275, 2190, 100, 110),
}
JET_R = 40
DECK_JETS = [("cat1", (436, 340), 0.0), ("cat2", (566, 310), 0.0),
             ("p1", (650, 2050), -math.pi / 2), ("p2", (650, 2200), -math.pi / 2),
             ("p3", (650, 2350), -math.pi / 2), ("p4", (650, 2500), -math.pi / 2)]

LANE_START = V(520, 2700)
LANE_DIR = V(-400, -1650).normalize()
LANE_PERP = V(-LANE_DIR.y, LANE_DIR.x)
LANE_HEADING = heading(LANE_DIR)
WIRES = (190, 235, 280, 325)
ROLLOUT_S = 600

# Where the Greyhound has to sit on the aft elevator (nose to port).
ELEVATOR_SPOT = V(688, 1815)
ELEVATOR_HEADING = -math.pi / 2

# --- Hangar bay --------------------------------------------------------------------------
HANGAR_POLY = [(260, 700), (740, 700), (740, 2600), (260, 2600)]
HANGAR_DIVIDERS = [pygame.Rect(260, 1395, 150, 14), pygame.Rect(590, 1395, 150, 14),
                   pygame.Rect(260, 1995, 160, 14), pygame.Rect(580, 1995, 160, 14)]
HANGAR_CRATES = [pygame.Rect(290, 1300, 50, 50), pygame.Rect(300, 1480, 56, 56),
                 pygame.Rect(690, 1440, 44, 44), pygame.Rect(290, 2500, 56, 56),
                 pygame.Rect(660, 2470, 56, 70)]
WORKBENCH = pygame.Rect(262, 1700, 36, 140)
HANGAR_JETS = [("h1", (380, 880), 0.3), ("h2", (620, 930), math.pi),
               ("h3", (470, 2250), -0.4), ("h4", (620, 2330), math.pi)]
HANGAR_LADDER = pygame.Rect(660, 720, 60, 50)
HANGAR_SPOT = V(500, 1180)
HANGAR_SPOT_HEADING = 0.0

# --- Below decks --------------------------------------------------------------------------
BELOW_FLOORS = [
    (pygame.Rect(420, 100, 160, 130), (112, 116, 122)),   # ladder well
    (pygame.Rect(460, 230, 80, 1170), (112, 116, 122)),   # passageway
    (pygame.Rect(100, 300, 340, 400), (156, 148, 124)),   # mess deck
    (pygame.Rect(440, 470, 20, 70), (112, 116, 122)),     # mess door
    (pygame.Rect(560, 300, 300, 280), (186, 200, 206)),   # head (showers)
    (pygame.Rect(540, 420, 20, 70), (112, 116, 122)),     # head door
    (pygame.Rect(560, 680, 320, 420), (96, 108, 140)),    # berthing
    (pygame.Rect(540, 860, 20, 70), (112, 116, 122)),     # berthing door
    (pygame.Rect(140, 1400, 720, 520), (84, 88, 86)),     # main machinery room
]
COUNTER = pygame.Rect(120, 350, 300, 26)
TABLES = [pygame.Rect(140, 450, 110, 34), pygame.Rect(290, 450, 110, 34), pygame.Rect(140, 550, 110, 34),
          pygame.Rect(290, 550, 110, 34), pygame.Rect(140, 640, 110, 30), pygame.Rect(290, 640, 110, 30)]
SHOWER_WALLS = [pygame.Rect(640, 300, 6, 80), pygame.Rect(720, 300, 6, 80), pygame.Rect(800, 300, 6, 80)]
SINKS = pygame.Rect(600, 556, 220, 24)
RACKS = [pygame.Rect(600, 700, 100, 40), pygame.Rect(600, 760, 100, 40),
         pygame.Rect(600, 990, 100, 40), pygame.Rect(600, 1050, 100, 40)] + \
        [pygame.Rect(770, y, 100, 40) for y in range(700, 1001, 60)]
MY_RACK = pygame.Rect(770, 880, 100, 40)
BOILERS = [pygame.Rect(180, 1450, 150, 170), pygame.Rect(180, 1700, 150, 170)]
TURBINE = pygame.Rect(600, 1450, 200, 120)
GEARBOX = pygame.Rect(620, 1720, 180, 140)
VALVES = [V(350, 1535), V(585, 1510), V(520, 1893)]
FIRE_STATIONS = [V(478, 1320), V(845, 1640)]
FIRE_ORIGIN = V(465, 1720)
SHOWERS = [V(600, 345), V(680, 345), V(760, 345), V(830, 345)]
BELOW_LADDER = pygame.Rect(460, 105, 80, 40)

# --- Island ---------------------------------------------------------------------------------
ISLAND_FLOORS = [
    (pygame.Rect(100, 100, 560, 240), (98, 104, 112)),    # Pri-Fly
    (pygame.Rect(560, 340, 70, 140), (80, 84, 90)),       # stairs
    (pygame.Rect(100, 480, 560, 260), (92, 98, 106)),     # navigation bridge
]
AIRBOSS_CONSOLE = pygame.Rect(260, 108, 140, 36)
PRIFLY_SIDE = pygame.Rect(110, 250, 40, 80)
HELM_CONSOLE = pygame.Rect(300, 488, 100, 36)
RADAR = pygame.Rect(120, 488, 90, 36)
CHART_TABLE = pygame.Rect(500, 620, 110, 70)
ISLAND_EXIT = pygame.Rect(330, 712, 80, 28)

# --- Galley (cookline) -----------------------------------------------------------------
GALLEY_FLOORS = [(pygame.Rect(100, 100, 760, 440), (226, 228, 232))]
GALLEY_COUNTER = pygame.Rect(100, 100, 760, 44)
GALLEY_ISLAND = pygame.Rect(300, 280, 360, 60)
GALLEY_SINK = pygame.Rect(600, 500, 180, 40)
GALLEY_WINDOW = pygame.Rect(848, 240, 12, 160)
# station id -> (where you stand to use it, where it's drawn, reach radius)
STATIONS = {
    "bun": (V(170, 175), V(170, 120), 50), "patty_raw": (V(290, 175), V(290, 120), 50),
    "tots_frozen": (V(410, 175), V(410, 120), 50), "grill0": (V(540, 175), V(540, 120), 46),
    "grill1": (V(640, 175), V(640, 120), 46), "fryer": (V(760, 175), V(760, 120), 50),
    "plate0": (V(420, 310), V(420, 310), 72), "plate1": (V(560, 310), V(560, 310), 72),
    "window": (V(815, 320), V(845, 320), 56), "trash": (V(160, 490), V(160, 490), 52),
}

# --- Mail maze (below-deck passageways) ------------------------------------------------------
MAZE_W, MAZE_H, MCELL = 7, 5, 300
MAZE_ROOMS = [("Sick Bay", "Doc Patel"), ("Chapel", "Chaplain Ruiz"), ("Barbershop", "Barber Jones"),
              ("Ship's Store", "Storekeeper Wu"), ("Laundry", "Laundryman Ali"), ("Dental", "Dr. Moore")]
ROOM_COLORS = [(190, 210, 220), (170, 150, 120), (200, 170, 170), (170, 190, 150), (180, 190, 210), (210, 200, 170)]


def maze_center(c):
    return V(100 + c[0] * MCELL + MCELL / 2, 100 + c[1] * MCELL + MCELL / 2)


def gen_maze(seed=11):
    rnd = random.Random(seed)
    W, H = MAZE_W, MAZE_H
    nb = lambda c: [(c[0] + dx, c[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))  # noqa: E731
                    if 0 <= c[0] + dx < W and 0 <= c[1] + dy < H]
    edges, visited, stack = set(), {(0, 0)}, [(0, 0)]
    while stack:
        c = stack[-1]
        opts = [n for n in nb(c) if n not in visited]
        if opts:
            n = rnd.choice(opts)
            edges.add(frozenset((c, n)))
            visited.add(n)
            stack.append(n)
        else:
            stack.pop()
    for _ in range(4):  # a few loops so it's not a pure tree
        c = (rnd.randrange(W), rnd.randrange(H))
        n = rnd.choice(nb(c))
        edges.add(frozenset((c, n)))
    deg = {c: 0 for c in visited}
    for e in edges:
        for c in e:
            deg[c] += 1
    ends = sorted((c for c in visited if deg[c] == 1 and c != (0, 0)),
                  key=lambda c: -(abs(c[0]) + abs(c[1])))
    others = sorted((c for c in visited if c not in ends and c != (0, 0)), key=lambda c: -(c[0] + c[1]))
    room_cells = (ends + others)[:len(MAZE_ROOMS)]
    rnd.shuffle(room_cells)
    return edges, room_cells


MAZE_EDGES, MAZE_ROOM_CELLS = gen_maze()


def _maze_floors():
    corridor = (120, 124, 130)
    floors = []
    for x in range(MAZE_W):
        for y in range(MAZE_H):
            c = maze_center((x, y))
            floors.append((pygame.Rect(c.x - 50, c.y - 50, 100, 100), corridor))
    for e in MAZE_EDGES:
        a, b = sorted(e)
        ca, cb = maze_center(a), maze_center(b)
        if a[1] == b[1]:
            floors.append((pygame.Rect(ca.x, ca.y - 50, cb.x - ca.x, 100), corridor))
        else:
            floors.append((pygame.Rect(ca.x - 50, ca.y, 100, cb.y - ca.y), corridor))
    floors.append((pygame.Rect(maze_center((0, 0)).x - 110, maze_center((0, 0)).y - 110, 220, 220), (150, 170, 200)))
    for i, cell in enumerate(MAZE_ROOM_CELLS):
        c = maze_center(cell)
        floors.append((pygame.Rect(c.x - 110, c.y - 110, 220, 220), ROOM_COLORS[i]))
    return floors


MAZE_FLOORS = _maze_floors()

MINI_SCALE = 0.068


class Portal:
    def __init__(self, rect, dest, dest_pos, prompt, msg):
        self.rect = pygame.Rect(rect)
        self.dest = dest
        self.dest_pos = V(dest_pos)
        self.prompt = prompt
        self.msg = msg


class Level:
    def __init__(self, key, name, kind, poly=None, floors=None, rects=(), circles=(), elevators=None):
        self.key = key
        self.name = name
        self.kind = kind
        self.poly = poly
        self.floors = [f[0] for f in floors] if floors else None
        self.floor_cols = floors
        self.rects = list(rects)
        self.circles = list(circles)
        self.extra_circles = []
        self.elevators = elevators or {}
        self.portals = []
        self.jets = []
        if poly:
            self.edges = [(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))]
            self.edge_w = [math.dist(a, b) for a, b in self.edges]
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            self.bounds = pygame.Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
        else:
            self.edges, self.edge_w = [], []
            self.bounds = self.floors[0].unionall(self.floors[1:])
        self.surface = None
        self.mini = None
        self.mini_origin = V(self.bounds.left - 20, self.bounds.top - 20)

    def add_jet(self, jid, pos, ang):
        self.jets.append({"id": jid, "pos": V(pos), "ang": ang})

    def remove_jet(self, jid):
        self.jets = [j for j in self.jets if j["id"] != jid]

    # --- collision -------------------------------------------------------------
    def _in_floors(self, x, y):
        for r in self.floors:
            if r.left <= x < r.right and r.top <= y < r.bottom:
                return True
        return False

    def inside(self, x, y, r=0.0):
        if self.floors is not None:
            if not self._in_floors(x, y):
                return False
            if r:
                d = r * 0.7
                for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (d, d), (-d, d), (d, -d), (-d, -d)):
                    if not self._in_floors(x + dx, y + dy):
                        return False
            return True
        if not point_in_poly(x, y, self.poly):
            return False
        if r:
            for a, b in self.edges:
                if dist_point_segment(x, y, *a, *b)[0] < r:
                    return False
        return True

    def all_circles(self):
        return self.circles + self.extra_circles + [(j["pos"].x, j["pos"].y, JET_R) for j in self.jets]

    def free(self, x, y, r):
        if not self.inside(x, y, r):
            return False
        for rc in self.rects:
            if circle_rect(x, y, r, rc):
                return False
        for cx, cy, cr in self.all_circles():
            if (x - cx) ** 2 + (y - cy) ** 2 < (r + cr) ** 2:
                return False
        return True

    def move(self, pos, delta, r):
        x, y = pos.x, pos.y
        if not self.free(x, y, r):
            nx, ny = x + delta.x, y + delta.y
            return V(nx, ny) if self.inside(nx, ny) else V(x, y)
        if self.free(x + delta.x, y, r):
            x += delta.x
        if self.free(x, y + delta.y, r):
            y += delta.y
        return V(x, y)

    def find_free(self, pos, r):
        pos = V(pos)
        if self.free(pos.x, pos.y, r):
            return pos
        for rad in range(8, 500, 8):
            for k in range(16):
                a = k / 16 * math.tau
                x, y = pos.x + math.cos(a) * rad, pos.y + math.sin(a) * rad
                if self.free(x, y, r):
                    return V(x, y)
        return pos

    def portal_at(self, pos):
        for p in self.portals:
            if p.rect.inflate(24, 24).collidepoint(pos):
                return p
        return None


# --- rendering helpers ------------------------------------------------------------------

def hazard_rect(surf, rect, w=5):
    pygame.draw.rect(surf, YELLOW, rect, w)
    step = 14
    for x in range(rect.left, rect.right, step * 2):
        for y in (rect.top + w // 2, rect.bottom - w // 2 - 1):
            pygame.draw.line(surf, (24, 24, 24), (x, y), (min(x + step, rect.right - 1), y), w)
    for y in range(rect.top, rect.bottom, step * 2):
        for x in (rect.left + w // 2, rect.right - w // 2 - 1):
            pygame.draw.line(surf, (24, 24, 24), (x, y), (x, min(y + step, rect.bottom - 1)), w)


def draw_ocean(surf, cam, t, base=OCEAN, light=OCEAN_LIGHT):
    surf.fill(base)
    sp = 90
    gx0 = int(cam.x // sp) - 1
    gy0 = int(cam.y // sp) - 1
    w_, h_ = surf.get_size()
    for gx in range(gx0, gx0 + w_ // sp + 3):
        for gy in range(gy0, gy0 + h_ // sp + 3):
            h = ((gx * 73856093) ^ (gy * 19349663)) & 0xFFFFFF
            ph = t * 1.3 + (h % 628) / 100.0
            a = (math.sin(ph) + 1) * 0.5
            x = gx * sp + (h % sp) - cam.x + math.sin(ph * 0.7) * 6
            y = gy * sp + ((h >> 8) % sp) - cam.y
            w = 8 + (h >> 4) % 14
            pygame.draw.line(surf, lerp_color(base, light, 0.2 + 0.8 * a), (x - w, y), (x + w, y), 2)


def label(surf, s, size, pos, color=(235, 235, 235), alpha=110):
    img = font(size, True).render(s, True, color)
    img.set_alpha(alpha)
    surf.blit(img, img.get_rect(center=pos))


def _render_deck(level):
    W, H = 1100, 2900
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    poly = level.poly
    pygame.draw.polygon(surf, (0, 10, 25, 90), shift(poly, 36, 44))
    pygame.draw.polygon(surf, HULL, shift(poly, 9, 13))

    tex = pygame.Surface((W, H), pygame.SRCALPHA)
    tex.fill((*DECK, 255))
    rnd = random.Random(41)
    for y in range(0, H, 64):
        pygame.draw.line(tex, (68, 72, 78), (0, y), (W, y), 1)
    for _ in range(14000):
        tex.fill(rnd.choice(((66, 70, 76), (84, 88, 94), (70, 74, 80))),
                 (rnd.randrange(W), rnd.randrange(H), 2, 2))
    end = LANE_START + LANE_DIR * 1760
    for side in (-1, 1):
        pygame.draw.line(tex, DECK_LINE, LANE_START + LANE_PERP * side * 78, end + LANE_PERP * side * 78, 3)
    dashed(tex, DECK_LINE, LANE_START, end, 5)
    for s in WIRES:
        c = LANE_START + LANE_DIR * s
        pygame.draw.line(tex, (30, 30, 32), c - LANE_PERP * 72, c + LANE_PERP * 72, 3)
        for side in (-1, 1):
            pygame.draw.circle(tex, (150, 150, 150), c + LANE_PERP * side * 74, 4)
    pygame.draw.lines(tex, YELLOW, False, [(500, 110), (500, 1150), (610, 1900), (600, 2700)], 2)
    for a, b in (((430, 170), (440, 900)), ((570, 170), (560, 900))):
        pygame.draw.line(tex, (46, 48, 52), a, b, 6)
        dashed(tex, (200, 200, 200), a, b, 1, 10, 10)
    for r in (pygame.Rect(400, 398, 72, 9), pygame.Rect(530, 368, 72, 9)):
        tex.fill((58, 62, 68), r)
    num = font(220, True).render("41", True, (235, 235, 235))
    num.set_alpha(200)
    tex.blit(num, num.get_rect(center=(500, 720)))
    for i, x in enumerate(range(330, 700, 24)):
        tex.fill(RED if i % 2 else WHITE, (x, 2704, 24, 16))

    mask = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, 255), poly)
    tex.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    surf.blit(tex, (0, 0))
    pygame.draw.polygon(surf, (150, 154, 160), poly, 3)

    for rect in level.elevators.values():
        surf.fill((92, 96, 102), rect)
        hazard_rect(surf, rect)

    shadow = pygame.Surface((W, H), pygame.SRCALPHA)
    shadow.fill((0, 0, 0, 80), ISLAND.move(-16, 18))
    surf.blit(shadow, (0, 0))
    pygame.draw.rect(surf, (104, 108, 116), ISLAND)
    pygame.draw.rect(surf, (70, 72, 78), ISLAND, 2)
    pygame.draw.rect(surf, (124, 128, 136), ISLAND.inflate(-14, -14))
    pygame.draw.rect(surf, (60, 110, 150), (ISLAND.x + 6, ISLAND.y + 8, ISLAND.w - 12, 8))
    pygame.draw.rect(surf, (52, 52, 56), (ISLAND.x + 14, ISLAND.y + 230, 38, 70))
    pygame.draw.rect(surf, (25, 25, 28), (ISLAND.x + 19, ISLAND.y + 236, 28, 58))
    mast = (ISLAND.centerx, ISLAND.y + 90)
    pygame.draw.line(surf, (60, 60, 64), (mast[0] - 26, mast[1]), (mast[0] + 26, mast[1]), 3)
    pygame.draw.line(surf, (60, 60, 64), (mast[0], mast[1] - 26), (mast[0], mast[1] + 26), 3)
    pygame.draw.circle(surf, (84, 88, 94), mast, 12)
    pygame.draw.circle(surf, (190, 190, 196), mast, 5)
    lbl = font(26, True).render("41", True, (230, 230, 230))
    surf.blit(lbl, lbl.get_rect(center=(ISLAND.centerx, ISLAND.y + 330)))
    # Island door
    pygame.draw.rect(surf, (40, 44, 50), (ISLAND.x - 2, ISLAND_DOOR.y + 6, 8, 48))
    pygame.draw.rect(surf, YELLOW, (ISLAND.x - 2, ISLAND_DOOR.y + 6, 8, 48), 2)
    return surf


def _render_hangar(level):
    W, H = 1100, 2900
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.rect(surf, (40, 42, 48), (244, 684, 512, 1932))
    floor = pygame.Rect(260, 700, 480, 1900)
    surf.fill((82, 84, 88), floor)
    for x in range(260, 741, 60):
        pygame.draw.line(surf, (74, 76, 80), (x, 700), (x, 2600))
    for y in range(700, 2601, 60):
        pygame.draw.line(surf, (74, 76, 80), (260, y), (740, y))
    pygame.draw.rect(surf, YELLOW, floor.inflate(-48, -48), 2)
    for s, y in (("HANGAR BAY 1", 1340), ("HANGAR BAY 2", 1460), ("HANGAR BAY 3", 2060)):
        label(surf, s, 34, (500, y), alpha=80)
    glow = pygame.Surface((W, H), pygame.SRCALPHA)
    for y in range(850, 2600, 300):
        pygame.draw.circle(glow, (255, 240, 200, 14), (500, y), 80)
    surf.blit(glow, (0, 0))
    for rect in level.elevators.values():
        surf.fill((96, 100, 106), rect)
        hazard_rect(surf, rect)
    # Parking spot for the Greyhound
    box = pygame.Rect(0, 0, 110, 150)
    box.center = (HANGAR_SPOT.x, HANGAR_SPOT.y - 4)
    pygame.draw.rect(surf, YELLOW, box, 3)
    pygame.draw.line(surf, YELLOW, (box.centerx, box.top + 8), (box.centerx, box.bottom - 8), 2)
    pygame.draw.line(surf, YELLOW, (box.centerx - 22, box.top + 8), (box.centerx + 22, box.top + 8), 3)
    label(surf, "C-2 SPOT", 18, (box.centerx, box.bottom + 14), YELLOW, 200)
    for r in HANGAR_DIVIDERS:
        surf.fill((54, 56, 62), r)
        hazard_rect(surf, r, 3)
    for r in HANGAR_CRATES:
        surf.fill((128, 96, 58), r)
        pygame.draw.rect(surf, (88, 62, 34), r, 3)
        pygame.draw.line(surf, (98, 70, 40), r.topleft, r.bottomright, 3)
        pygame.draw.line(surf, (98, 70, 40), r.topright, r.bottomleft, 3)
    surf.fill((120, 92, 60), WORKBENCH)
    pygame.draw.rect(surf, (70, 50, 30), WORKBENCH, 3)
    for y in range(WORKBENCH.y + 14, WORKBENCH.bottom - 10, 26):
        pygame.draw.rect(surf, (160, 160, 168), (WORKBENCH.x + 8, y, 18, 8))
    # Ladder hatch down to the mess decks
    surf.fill((30, 32, 36), HANGAR_LADDER)
    for y in range(HANGAR_LADDER.y + 8, HANGAR_LADDER.bottom - 4, 9):
        pygame.draw.line(surf, (150, 150, 156), (HANGAR_LADDER.x + 12, y), (HANGAR_LADDER.right - 12, y), 2)
    pygame.draw.rect(surf, YELLOW, HANGAR_LADDER, 3)
    label(surf, "LADDER: MESS DECKS", 14, (HANGAR_LADDER.centerx - 40, HANGAR_LADDER.bottom + 12), YELLOW, 220)
    return surf


def _render_interior(size, floor_cols):
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill((14, 15, 18, 255))
    for r, _ in floor_cols:
        pygame.draw.rect(surf, (54, 56, 62), r.inflate(24, 24))
    for r, c in floor_cols:
        surf.fill(c, r)
        for y in range(r.top, r.bottom, 40):
            pygame.draw.line(surf, lerp_color(c, (0, 0, 0), 0.08), (r.left, y), (r.right - 1, y))
        for x in range(r.left, r.right, 40):
            pygame.draw.line(surf, lerp_color(c, (0, 0, 0), 0.08), (x, r.top), (x, r.bottom - 1))
    return surf


def _steel(surf, r, col=(120, 124, 132)):
    surf.fill(col, r)
    pygame.draw.rect(surf, lerp_color(col, (0, 0, 0), 0.4), r, 3)


def _render_below(level):
    surf = _render_interior((1000, 2000), BELOW_FLOORS)
    label(surf, "MESS DECK", 30, (270, 680), alpha=70)
    label(surf, "HEAD", 30, (710, 500), alpha=70)
    label(surf, "BERTHING", 30, (735, 1080), alpha=70)
    label(surf, "MAIN MACHINERY ROOM 1", 30, (500, 1650), alpha=60)
    # Ladder up
    surf.fill((30, 32, 36), BELOW_LADDER)
    for x in range(BELOW_LADDER.x + 8, BELOW_LADDER.right - 4, 10):
        pygame.draw.line(surf, (150, 150, 156), (x, BELOW_LADDER.y + 8), (x, BELOW_LADDER.bottom - 8), 2)
    pygame.draw.rect(surf, YELLOW, BELOW_LADDER, 3)
    label(surf, "LADDER UP: HANGAR", 14, (500, BELOW_LADDER.bottom + 14), YELLOW, 220)
    # Mess: serving line and tables
    _steel(surf, COUNTER, (168, 172, 180))
    for i, x in enumerate(range(COUNTER.x + 16, COUNTER.right - 20, 46)):
        col = ((210, 150, 60), (120, 170, 80), (200, 80, 60), (230, 210, 140), (150, 100, 60), (90, 140, 200))[i % 6]
        pygame.draw.rect(surf, (90, 92, 98), (x, COUNTER.y + 4, 34, 18), border_radius=3)
        pygame.draw.rect(surf, col, (x + 3, COUNTER.y + 7, 28, 12), border_radius=3)
    for t in TABLES:
        pygame.draw.rect(surf, (70, 74, 80), t.inflate(0, 22), border_radius=4)  # benches
        pygame.draw.rect(surf, (200, 204, 210), t, border_radius=4)
        pygame.draw.rect(surf, (140, 144, 150), t, 2, border_radius=4)
    # Head: shower stalls and sinks
    for x in (600, 680, 760, 830):
        pygame.draw.circle(surf, (150, 160, 170), (x, 316), 8)
        pygame.draw.circle(surf, (110, 120, 130), (x, 316), 4)
        pygame.draw.circle(surf, (150, 170, 180), (x, 360), 12, 2)
    for w in SHOWER_WALLS:
        surf.fill((140, 150, 156), w)
    _steel(surf, SINKS, (210, 214, 220))
    for x in range(SINKS.x + 20, SINKS.right, 50):
        pygame.draw.ellipse(surf, (150, 170, 180), (x - 12, SINKS.y + 4, 24, 14))
    # Berthing racks
    for r in RACKS:
        mine = r == MY_RACK
        pygame.draw.rect(surf, (60, 64, 72), r.inflate(4, 4))
        pygame.draw.rect(surf, (40, 60, 110) if not mine else (60, 90, 160), r)
        pygame.draw.rect(surf, (235, 235, 240), (r.x + 4, r.y + 6, 22, r.h - 12), border_radius=4)
        if mine:
            pygame.draw.rect(surf, YELLOW, r, 2)
    label(surf, "YOUR RACK", 14, (MY_RACK.centerx, MY_RACK.bottom + 10), YELLOW, 230)
    # Engine room machinery
    for i, b in enumerate(BOILERS):
        _steel(surf, b, (150, 74, 54))
        for y in range(b.y + 16, b.bottom - 10, 30):
            for x in range(b.x + 14, b.right - 10, 30):
                pygame.draw.circle(surf, (110, 54, 40), (x, y), 3)
        label(surf, f"BOILER {i + 1}", 18, b.center, (255, 230, 200), 200)
    _steel(surf, TURBINE, (128, 134, 144))
    for x in range(TURBINE.x + 20, TURBINE.right - 10, 24):
        pygame.draw.line(surf, (96, 100, 108), (x, TURBINE.y + 8), (x, TURBINE.bottom - 8), 3)
    label(surf, "TURBINE", 18, TURBINE.center, (240, 240, 240), 200)
    _steel(surf, GEARBOX, (110, 116, 104))
    pygame.draw.circle(surf, (80, 84, 76), GEARBOX.center, 46, 6)
    label(surf, "REDUCTION GEAR", 16, (GEARBOX.centerx, GEARBOX.bottom - 16), (240, 240, 240), 200)
    for a, b in (((340, 1440), (590, 1440)), ((340, 1690), (600, 1690)), ((150, 1910), (850, 1910)),
                 ((850, 1420), (850, 1900))):
        pygame.draw.line(surf, (150, 150, 140), a, b, 8)
        pygame.draw.line(surf, (110, 110, 104), a, b, 2)
    for v in VALVES:
        pygame.draw.circle(surf, (60, 60, 60), v, 13)
        pygame.draw.circle(surf, (200, 40, 40), v, 11, 4)
        pygame.draw.line(surf, (200, 40, 40), (v.x - 10, v.y), (v.x + 10, v.y), 3)
        pygame.draw.line(surf, (200, 40, 40), (v.x, v.y - 10), (v.x, v.y + 10), 3)
    for s in FIRE_STATIONS:
        wall_x = 452 if s.x < 600 else 858
        pygame.draw.rect(surf, (200, 30, 30), (wall_x - 6, s.y - 16, 12, 32), border_radius=4)
        label(surf, "FIRE", 12, (s.x + (14 if s.x < 600 else -20), s.y - 24), (255, 120, 120), 230)
    return surf


def _render_island(level):
    surf = _render_interior((800, 820), ISLAND_FLOORS)
    # Pri-Fly windows look down on the flight deck
    win = pygame.Rect(100, 62, 560, 30)
    surf.fill((80, 84, 90), win)
    dashed(surf, WHITE, (110, 77), (650, 77), 3, 20, 14)
    for x in range(100, 661, 70):
        pygame.draw.line(surf, (30, 32, 36), (x, win.top), (x, win.bottom), 4)
    pygame.draw.rect(surf, (30, 32, 36), win, 4)
    # Bridge windows look out over the ocean
    bw = pygame.Rect(62, 480, 30, 260)
    surf.fill(OCEAN, bw)
    for y in range(bw.top + 10, bw.bottom, 22):
        pygame.draw.line(surf, OCEAN_LIGHT, (bw.x + 6, y), (bw.right - 6, y), 2)
    for y in range(480, 741, 65):
        pygame.draw.line(surf, (30, 32, 36), (bw.x, y), (bw.right, y), 4)
    pygame.draw.rect(surf, (30, 32, 36), bw, 4)
    label(surf, "PRI-FLY", 30, (380, 300), alpha=70)
    label(surf, "NAVIGATION BRIDGE", 30, (380, 700), alpha=60)
    _steel(surf, AIRBOSS_CONSOLE, (70, 76, 86))
    for i in range(5):
        pygame.draw.rect(surf, ((90, 220, 120), (240, 200, 60), (90, 200, 240))[i % 3],
                         (AIRBOSS_CONSOLE.x + 12 + i * 25, AIRBOSS_CONSOLE.y + 10, 14, 10))
    _steel(surf, PRIFLY_SIDE, (70, 76, 86))
    _steel(surf, HELM_CONSOLE, (70, 76, 86))
    hc = (HELM_CONSOLE.centerx, HELM_CONSOLE.bottom + 2)
    pygame.draw.circle(surf, (140, 100, 50), hc, 16, 4)
    for k in range(8):
        a = k * math.pi / 4
        pygame.draw.line(surf, (140, 100, 50), hc, (hc[0] + math.cos(a) * 20, hc[1] + math.sin(a) * 20), 3)
    _steel(surf, RADAR, (40, 46, 52))
    pygame.draw.circle(surf, (30, 90, 50), RADAR.center, 14)
    pygame.draw.circle(surf, (90, 220, 120), RADAR.center, 14, 1)
    _steel(surf, CHART_TABLE, (110, 86, 60))
    surf.fill((226, 222, 196), CHART_TABLE.inflate(-12, -12))
    pygame.draw.line(surf, (60, 100, 160), (CHART_TABLE.x + 14, CHART_TABLE.y + 40),
                     (CHART_TABLE.right - 16, CHART_TABLE.y + 18), 2)
    pygame.draw.circle(surf, (80, 60, 40), (180, 620), 16)
    surf.fill((60, 62, 68), ISLAND_EXIT)
    pygame.draw.rect(surf, YELLOW, ISLAND_EXIT, 3)
    label(surf, "TO FLIGHT DECK", 14, (ISLAND_EXIT.centerx, ISLAND_EXIT.y - 10), YELLOW, 220)
    return surf


def _render_galley(level):
    surf = _render_interior((1000, 680), GALLEY_FLOORS)
    for x in range(100, 860, 40):  # checker tiles
        for y in range(100, 540, 40):
            if (x // 40 + y // 40) % 2:
                surf.fill((210, 212, 218), (x, y, 40, 40))
    _steel(surf, GALLEY_COUNTER, (170, 176, 186))
    _steel(surf, GALLEY_ISLAND, (176, 182, 192))
    _steel(surf, GALLEY_SINK, (150, 160, 170))
    for x in (630, 700):
        pygame.draw.rect(surf, (120, 160, 190), (x, GALLEY_SINK.y + 8, 50, 24), border_radius=4)
    pygame.draw.circle(surf, (90, 96, 104), (160, 490), 20)
    pygame.draw.circle(surf, (60, 64, 70), (160, 490), 20, 3)
    label(surf, "TRASH", 12, (160, 516), (60, 60, 60), 220)
    surf.fill((250, 220, 120), GALLEY_WINDOW)
    label(surf, "SERVE", 14, (820, 228), (200, 120, 0), 255)
    names = {"bun": "BUNS", "patty_raw": "PATTIES", "tots_frozen": "TOTS", "grill0": "GRILL", "grill1": "GRILL",
             "fryer": "FRYER"}
    for sid, (_, d, _) in STATIONS.items():
        if sid in names:
            r = pygame.Rect(0, 0, 70, 36)
            r.center = d
            col = (60, 60, 64) if sid.startswith("grill") else ((200, 200, 120) if sid == "fryer" else (120, 140, 160))
            pygame.draw.rect(surf, col, r, border_radius=6)
            pygame.draw.rect(surf, (40, 40, 44), r, 2, border_radius=6)
            label(surf, names[sid], 13, (d.x, d.y - 28), (235, 235, 240), 255)
    label(surf, "GALLEY", 34, (480, 450), (150, 150, 160), 120)
    return surf


def _render_maze(level):
    surf = _render_interior((2300, 1700), MAZE_FLOORS)
    rooms = set(MAZE_ROOM_CELLS) | {(0, 0)}
    for e in MAZE_EDGES:  # overhead pipes along the passageways (not through rooms)
        a, b = sorted(e)
        if a in rooms or b in rooms:
            continue
        ca, cb = maze_center(a), maze_center(b)
        off = V(0, -38) if a[1] == b[1] else V(-38, 0)
        pygame.draw.line(surf, (160, 150, 120), ca + off, cb + off, 4)
    c0 = maze_center((0, 0))
    label(surf, "MAIL ROOM", 22, (c0.x, c0.y - 80), (30, 40, 70), 200)
    for i, cell in enumerate(MAZE_ROOM_CELLS):
        c = maze_center(cell)
        label(surf, MAZE_ROOMS[i][0].upper(), 22, (c.x, c.y - 82), (40, 40, 50), 210)
    return surf


def _build_minimap(level):
    s = MINI_SCALE
    o = level.mini_origin
    w = int((level.bounds.w + 40) * s)
    h = int((level.bounds.h + 40) * s)
    mini = pygame.Surface((max(w, 40), max(h, 30)), pygame.SRCALPHA)
    if level.poly:
        pts = [((x - o.x) * s, (y - o.y) * s) for x, y in level.poly]
        pygame.draw.polygon(mini, (120, 126, 134, 230), pts)
        pygame.draw.polygon(mini, (200, 204, 210), pts, 1)
    else:
        for r in level.floors:
            pygame.draw.rect(mini, (120, 126, 134, 230),
                             ((r.x - o.x) * s, (r.y - o.y) * s, max(2, r.w * s), max(2, r.h * s)))
    for r in level.rects:
        pygame.draw.rect(mini, (60, 62, 68), ((r.x - o.x) * s, (r.y - o.y) * s, max(2, r.w * s), max(2, r.h * s)))
    for p in level.portals:
        r = p.rect
        pygame.draw.rect(mini, CYAN, ((r.x - o.x) * s, (r.y - o.y) * s, max(3, r.w * s), max(3, r.h * s)), 1)
    return mini


def build_levels():
    deck = Level("deck", "Flight Deck", "deck", poly=DECK_POLY, rects=[ISLAND], elevators=ELEVATORS)
    for jid, pos, ang in DECK_JETS:
        deck.add_jet(jid, pos, ang)
    hangar = Level("hangar", "Hangar Bay", "hangar", poly=HANGAR_POLY,
                   rects=HANGAR_DIVIDERS + HANGAR_CRATES + [WORKBENCH], elevators=ELEVATORS)
    for jid, pos, ang in HANGAR_JETS:
        hangar.add_jet(jid, pos, ang)
    below = Level("below", "Below Decks", "interior", floors=BELOW_FLOORS,
                  rects=[COUNTER] + TABLES + SHOWER_WALLS + [SINKS] + RACKS + BOILERS + [TURBINE, GEARBOX])
    island = Level("island", "The Island", "interior", floors=ISLAND_FLOORS,
                   rects=[AIRBOSS_CONSOLE, PRIFLY_SIDE, HELM_CONSOLE, RADAR, CHART_TABLE],
                   circles=[(180, 620, 16)])

    for name, r in ELEVATORS.items():
        deck.portals.append(Portal(r, "hangar", r.center, f"[E] {name}: down to the Hangar Bay",
                                   "The elevator rumbles down to the Hangar Bay..."))
        hangar.portals.append(Portal(r, "deck", r.center, f"[E] {name}: up to the Flight Deck",
                                     "The elevator rises to the Flight Deck..."))
    deck.portals.append(Portal(ISLAND_DOOR, "island", (370, 690), "[E] Island door: Pri-Fly and the Bridge",
                               "Climbing the ladders inside the island..."))
    island.portals.append(Portal(ISLAND_EXIT, "deck", (655, 1445), "[E] Back out to the Flight Deck",
                                 "Heading back down to the flight deck..."))
    hangar.portals.append(Portal(HANGAR_LADDER, "below", (500, 175), "[E] Ladder down to the Mess Decks",
                                 "Climbing down the ladder..."))
    below.portals.append(Portal(BELOW_LADDER, "hangar", (690, 800), "[E] Ladder up to the Hangar Bay",
                                "Climbing up to the hangar..."))

    deck.surface = _render_deck(deck).convert_alpha()
    hangar.surface = _render_hangar(hangar).convert_alpha()
    below.surface = _render_below(below).convert_alpha()
    island.surface = _render_island(island).convert_alpha()
    galley = Level("galley", "Galley", "interior", floors=GALLEY_FLOORS,
                   rects=[GALLEY_COUNTER, GALLEY_ISLAND, GALLEY_SINK], circles=[(160, 490, 18)])
    maze = Level("maze", "Passageways", "interior", floors=MAZE_FLOORS)
    galley.surface = _render_galley(galley).convert_alpha()
    maze.surface = _render_maze(maze).convert_alpha()
    levels = {"deck": deck, "hangar": hangar, "below": below, "island": island, "galley": galley, "maze": maze}
    for lv in levels.values():
        lv.mini = _build_minimap(lv)
    return levels


# Which level you have to pass through to reach another one.
LINKS = {"deck": ("hangar", "island"), "hangar": ("deck", "below"), "below": ("hangar",), "island": ("deck",),
         "galley": (), "maze": ()}


def route_next(src, dst):
    """Next level on the shortest path from src to dst."""
    if src == dst:
        return None
    frontier, prev = [src], {src: None}
    while frontier:
        nxt = []
        for a in frontier:
            for b in LINKS[a]:
                if b not in prev:
                    prev[b] = a
                    nxt.append(b)
        frontier = nxt
    if dst not in prev:
        return None
    node = dst
    while prev[node] != src:
        node = prev[node]
    return node
