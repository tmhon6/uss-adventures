"""Procedural top-down art: aircraft, people, crabs, boats.

Every shape is defined in local space with the nose pointing up (0, -1)
and rotated with util.rot(). No image assets needed.
"""
import math

import pygame

from util import rot, shift, ellipse_pts, darker

# --- Aircraft -----------------------------------------------------------------

JET = [(0, -48), (5, -36), (7, -18), (10, -8), (40, 6), (40, 12), (10, 10), (9, 28),
       (22, 40), (22, 45), (6, 42), (4, 48), (-4, 48), (-6, 42), (-22, 45), (-22, 40),
       (-9, 28), (-10, 10), (-40, 12), (-40, 6), (-10, -8), (-7, -18), (-5, -36)]
JET_CANOPY = [(0, -36), (3, -28), (2, -20), (-2, -20), (-3, -28)]


def draw_jet(surf, pos, ang, scale=1.0, color=(150, 158, 168), shadow=None, shadow_off=(6, 8)):
    if shadow is not None:
        sp = (pos[0] + shadow_off[0], pos[1] + shadow_off[1])
        pygame.draw.polygon(shadow, (0, 0, 0, 85), rot(JET, ang, sp, scale))
    pts = rot(JET, ang, pos, scale)
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.polygon(surf, darker(color, 55), pts, 2)
    pygame.draw.polygon(surf, (40, 62, 86), rot(JET_CANOPY, ang, pos, scale))
    for sx in (-1, 1):
        a, b = rot([(sx * 6, 26), (sx * 11, 42)], ang, pos, scale)
        pygame.draw.line(surf, darker(color, 55), a, b, max(1, int(3 * scale)))


C2_BODY = [(0, -64), (7, -58), (11, -40), (12, 30), (6, 58), (-6, 58), (-12, 30), (-11, -40), (-7, -58)]
C2_WING = [(-84, -16), (84, -16), (82, -2), (-82, -2)]
C2_WING_FOLDED = [(-44, -16), (44, -16), (44, -2), (-44, -2)]
C2_TAIL = [(-34, 46), (34, 46), (34, 55), (-34, 55)]
C2_NAC = [(-6, -34), (6, -34), (7, 4), (-7, 4)]


def _c2_polys(folded=False):
    return [C2_WING_FOLDED if folded else C2_WING, C2_TAIL, shift(C2_NAC, -34, 0), shift(C2_NAC, 34, 0), C2_BODY]


def draw_c2(surf, pos, ang, scale=1.0, spin=None, shadow=None, shadow_off=(8, 10), folded=False):
    """Twin-prop carrier cargo plane (top-down). Folded wings for the hangar."""
    if shadow is not None:
        sp = (pos[0] + shadow_off[0], pos[1] + shadow_off[1])
        for poly in _c2_polys(folded):
            pygame.draw.polygon(shadow, (0, 0, 0, 90), rot(poly, ang, sp, scale * 0.95))
    cols = [(196, 198, 196), (186, 188, 186), (168, 170, 170), (168, 170, 170), (216, 218, 214)]
    for poly, c in zip(_c2_polys(folded), cols):
        pts = rot(poly, ang, pos, scale)
        pygame.draw.polygon(surf, c, pts)
        pygame.draw.polygon(surf, (110, 114, 118), pts, 1)
    for fx in (-34, -12, 12, 34):
        a, b = rot([(fx, 43), (fx, 58)], ang, pos, scale)
        pygame.draw.line(surf, (120, 124, 128), a, b, max(2, int(3 * scale)))
    pygame.draw.polygon(surf, (40, 60, 84), rot([(-6, -54), (6, -54), (8, -45), (-8, -45)], ang, pos, scale))
    if folded:  # folded outer wing panels stand up: seen from above as thick bars
        for wx in (-44, 44):
            a, b = rot([(wx, -18), (wx, 2)], ang, pos, scale)
            pygame.draw.line(surf, (150, 152, 152), a, b, max(3, int(7 * scale)))
    for wx in ((-30, 30) if folded else (-62, 62)):
        c = rot([(wx, -9)], ang, pos, scale)[0]
        pygame.draw.circle(surf, (30, 50, 110), c, 5 * scale)
        pygame.draw.circle(surf, (240, 240, 240), c, 2 * scale)
    # Propellers seen edge-on from above: a line across each nacelle's nose.
    for nx in (-34, 34):
        if spin is None:
            a, b = rot([(nx - 18, -37), (nx + 18, -37)], ang, pos, scale)
            pygame.draw.line(surf, (40, 40, 44), a, b, 3)
        else:
            flick = 16 + 6 * math.sin(spin + nx)
            a, b = rot([(nx - flick, -37), (nx + flick, -37)], ang, pos, scale)
            pygame.draw.line(surf, (215, 215, 215), a, b, 2)


# --- People ---------------------------------------------------------------------

SHOULDERS = ellipse_pts(14, 8, 14)


def draw_person(surf, pos, ang, body, skin, hat, walk=0.0, item=None, hat_style="cap",
                scale=1.0, flash=False, t=0.0):
    if flash:
        body = skin = hat = (255, 255, 255)
    sw = math.sin(walk) * 4

    def R(pts):
        return rot(pts, ang, pos, scale)

    if item == "gun":
        a, b = R([(9, -4), (9, -27)])
        pygame.draw.line(surf, (34, 34, 38), a, b, max(2, int(5 * scale)))
    elif item == "pistol":
        a, b = R([(9, -4), (9, -19)])
        pygame.draw.line(surf, (50, 50, 55), a, b, max(2, int(4 * scale)))
    elif item == "cutlass":
        a, b = R([(11, -2), (15, -30)])
        pygame.draw.line(surf, (205, 210, 220), a, b, max(2, int(3 * scale)))
        pygame.draw.circle(surf, (210, 170, 60), R([(11, -4)])[0], 3 * scale)
    elif item == "wrench":
        a, b = R([(10, -4), (12, -24)])
        pygame.draw.line(surf, (170, 172, 180), a, b, max(2, int(4 * scale)))
        pygame.draw.circle(surf, (170, 172, 180), b, 4 * scale, 2)
    elif item == "extinguisher":
        a, b = R([(10, -8), (12, -26)])
        pygame.draw.line(surf, (30, 30, 30), a, b, max(2, int(3 * scale)))
        pygame.draw.circle(surf, (210, 30, 30), R([(10, -6)])[0], 6 * scale)
    elif item == "tray":
        pts = R([(-12, -14), (12, -14), (12, -26), (-12, -26)])
        pygame.draw.polygon(surf, (190, 194, 200), pts)
        for fx, col in ((-6, (210, 150, 60)), (5, (120, 170, 80))):
            pygame.draw.circle(surf, col, R([(fx, -20)])[0], 4 * scale)
    elif item == "wands":
        for sx, ph in ((-1, 0.0), (1, 1.6)):
            sw_ = math.sin(t * 6 + ph) * 8
            a, b = R([(sx * 12, -4), (sx * (20 + sw_ * 0.5), -24 + sw_)])
            pygame.draw.line(surf, (255, 150, 40), a, b, max(2, int(4 * scale)))

    for hx, hy in ((-12, -3 - sw), (10, -6 + sw)):
        pygame.draw.circle(surf, skin, R([(hx, hy)])[0], 4 * scale)

    pts = R(SHOULDERS)
    pygame.draw.polygon(surf, body, pts)
    pygame.draw.polygon(surf, darker(body), pts, 2)

    pygame.draw.circle(surf, skin, pos, 7.5 * scale)
    if hat_style == "cap":
        pygame.draw.polygon(surf, darker(hat, 20), R([(-5, -4), (5, -4), (4, -11), (-4, -11)]))
        pygame.draw.circle(surf, hat, R([(0, 1)])[0], 6.5 * scale)
    elif hat_style == "bandana":
        pygame.draw.circle(surf, hat, R([(0, 1.5)])[0], 7 * scale)
        for a, b in (((2, 6), (5, 13)), ((-1, 7), (-1, 14))):
            pa, pb = R([a, b])
            pygame.draw.line(surf, hat, pa, pb, max(2, int(3 * scale)))
    elif hat_style == "tricorn":
        pygame.draw.polygon(surf, hat, R([(0, -12), (12, 6), (-12, 6)]))
        pygame.draw.circle(surf, (min(255, hat[0] + 30),) * 3, R([(0, 1)])[0], 4 * scale, 1)
    elif hat_style == "dixie":
        pygame.draw.circle(surf, (250, 250, 250), pos, 7 * scale)
        pygame.draw.circle(surf, (210, 210, 215), pos, 4 * scale, 1)


# --- Sea creatures & boats -----------------------------------------------------

CRAB_BODY = ellipse_pts(17, 12, 16)


def draw_crab(surf, pos, ang, t, flash=False, scale=1.0):
    col = (255, 255, 255) if flash else (214, 84, 44)
    leg = (255, 255, 255) if flash else (160, 56, 28)

    def R(pts):
        return rot(pts, ang, pos, scale)

    for side in (-1, 1):
        for k in range(3):
            wig = math.sin(t * 14 + k * 1.7 + side) * 3
            a, b, c = R([(side * 12, -2 + k * 6), (side * 22, -6 + k * 8 + wig), (side * 27, 2 + k * 9 + wig)])
            pygame.draw.lines(surf, leg, False, [a, b, c], max(2, int(3 * scale)))
        arm_a, arm_b = R([(side * 8, -9), (side * 17, -21)])
        pygame.draw.line(surf, leg, arm_a, arm_b, max(2, int(4 * scale)))
        claw = R([(side * 17, -27)])[0]
        pygame.draw.circle(surf, col, claw, 7.5 * scale)
        ga, gb = R([(side * 17, -27), (side * 17, -35)])
        pygame.draw.line(surf, darker(col, 70), ga, gb, max(2, int(3 * scale)))
    pts = R(CRAB_BODY)
    pygame.draw.polygon(surf, col, pts)
    pygame.draw.polygon(surf, darker(col, 60), pts, 2)
    for sx in (-5, 5):
        e = R([(sx, -12)])[0]
        pygame.draw.circle(surf, (15, 15, 15), e, 3 * scale)
        pygame.draw.circle(surf, (255, 255, 255), (e[0] - 1, e[1] - 1), 1)


BOAT_HULL = [(0, -40), (12, -16), (14, 28), (10, 34), (-10, 34), (-14, 28), (-12, -16)]


def draw_boat(surf, pos, ang, t, flash=False, scale=1.0):
    hull = (255, 255, 255) if flash else (226, 224, 216)
    R = lambda pts: rot(pts, ang, pos, scale)  # noqa: E731
    pts = R(BOAT_HULL)
    pygame.draw.polygon(surf, hull, pts)
    pygame.draw.polygon(surf, (120, 30, 30), pts, 3)
    pygame.draw.polygon(surf, (40, 44, 52), R([(-8, -8), (8, -8), (8, 8), (-8, 8)]))
    a, b = R([(-7, -9), (7, -9)])
    pygame.draw.line(surf, (140, 200, 230), a, b, 3)
    pygame.draw.polygon(surf, (40, 40, 44), R([(-4, 34), (4, 34), (4, 41), (-4, 41)]))
    head = R([(0, 18)])[0]
    pygame.draw.circle(surf, (200, 150, 110), head, 6 * scale)
    pygame.draw.circle(surf, (200, 36, 36), R([(0, 19)])[0], 5 * scale)
    wave = math.sin(t * 8) * 3
    flag = R([(3, 26), (16, 24 + wave), (16, 32 + wave), (3, 32)])
    pygame.draw.polygon(surf, (20, 20, 20), flag)
    pygame.draw.circle(surf, (240, 240, 240), R([(10, 28 + wave * 0.5)])[0], max(1, 2 * scale))


# --- Props ----------------------------------------------------------------------------

TRACTOR = [(-10, -16), (10, -16), (12, 14), (-12, 14)]


def draw_tractor(surf, pos, ang, scale=1.0):
    """Small yellow aircraft tow tractor."""
    pts = rot(TRACTOR, ang, pos, scale)
    pygame.draw.polygon(surf, (230, 190, 40), pts)
    pygame.draw.polygon(surf, (120, 96, 20), pts, 2)
    for wx, wy in ((-12, -9), (12, -9), (-13, 8), (13, 8)):
        pygame.draw.circle(surf, (30, 30, 30), rot([(wx, wy)], ang, pos, scale)[0], 4 * scale)
    pygame.draw.circle(surf, (40, 40, 44), rot([(0, 4)], ang, pos, scale)[0], 5 * scale)


ITEM_COLORS = {"bolt": (180, 184, 192), "rag": (220, 80, 60), "can": (90, 160, 220),
               "nut": (200, 200, 120), "glove": (230, 200, 120), "wrench": (190, 194, 204),
               "flashlight": (250, 210, 60), "gauge": (120, 220, 140)}


def draw_item(surf, pos, kind, t):
    col = ITEM_COLORS.get(kind, (220, 220, 220))
    x, y = pos
    if kind in ("bolt", "nut"):
        pygame.draw.circle(surf, col, (x, y), 5)
        pygame.draw.circle(surf, (90, 90, 96), (x, y), 5, 1)
        if kind == "bolt":
            pygame.draw.line(surf, col, (x, y), (x + 9, y + 3), 3)
    elif kind == "rag":
        pygame.draw.polygon(surf, col, [(x - 8, y - 4), (x + 6, y - 7), (x + 8, y + 5), (x - 5, y + 7)])
    elif kind == "can":
        pygame.draw.rect(surf, col, (x - 4, y - 7, 8, 14), border_radius=2)
        pygame.draw.rect(surf, (220, 220, 220), (x - 4, y - 7, 8, 3))
    elif kind == "glove":
        pygame.draw.ellipse(surf, col, (x - 7, y - 5, 14, 10))
        pygame.draw.line(surf, col, (x + 4, y - 4), (x + 9, y - 9), 3)
    else:  # tools
        pygame.draw.rect(surf, (40, 40, 44), (x - 11, y - 6, 22, 12), border_radius=3)
        pygame.draw.rect(surf, col, (x - 9, y - 4, 18, 8), border_radius=3)
    if int(t * 2 + x) % 3 == 0:  # glint
        k = (t * 2 + x) % 1
        pygame.draw.line(surf, (255, 255, 255), (x - 10 * k, y - 12), (x + 10 * k, y - 12), 1)
        pygame.draw.line(surf, (255, 255, 255), (x, y - 12 - 6 * k), (x, y - 12 + 6 * k), 1)


def c2_shadow(shadow, pos, ang, scale=1.0, off=(8, 10), folded=False):
    sp = (pos[0] + off[0], pos[1] + off[1])
    for poly in _c2_polys(folded):
        pygame.draw.polygon(shadow, (0, 0, 0, 90), rot(poly, ang, sp, scale * 0.95))


# --- Plushie heroes (placeholder art) -------------------------------------------------
# Drawn front-on (not rotated) so they read as characters; they flip to face
# left/right and waddle as they walk.

def _star_pts(cx, cy, r_out, r_in, rot_a=0.0):
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / 5 + rot_a
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def _face(surf, cx, cy, fx, s, eye_dx=6, mouth=True):
    for ex in (-eye_dx, eye_dx):
        e = (cx + (ex + fx * 2) * s, cy)
        pygame.draw.circle(surf, (20, 20, 24), e, 2.6 * s)
        pygame.draw.circle(surf, (255, 255, 255), (e[0] - 0.8 * s, e[1] - 0.9 * s), 0.9 * s)
    if mouth:
        m = (cx + fx * 2 * s, cy + 5 * s)
        pygame.draw.arc(surf, (40, 30, 30), (m[0] - 3 * s, m[1] - 3 * s, 6 * s, 5 * s), math.pi * 1.1, math.pi * 1.9, 1)


def _held(surf, x, y, item, s, fx):
    if item == "tray":
        pygame.draw.rect(surf, (200, 204, 210), (x - 9 * s, y - 3 * s, 18 * s, 6 * s), border_radius=2)
        pygame.draw.circle(surf, (220, 160, 60), (x - 4 * s, y - 4 * s), 3 * s)
        pygame.draw.circle(surf, (120, 170, 80), (x + 4 * s, y - 4 * s), 3 * s)
    elif item == "wrench":
        pygame.draw.line(surf, (180, 184, 194), (x, y + 6 * s), (x + fx * 4 * s, y - 10 * s), max(2, int(3 * s)))
        pygame.draw.circle(surf, (180, 184, 194), (x + fx * 4 * s, y - 11 * s), 3.5 * s, 2)
    elif item == "extinguisher":
        pygame.draw.rect(surf, (210, 30, 30), (x - 4 * s, y - 9 * s, 8 * s, 15 * s), border_radius=3)
        pygame.draw.rect(surf, (40, 40, 40), (x - 2 * s, y - 12 * s, 4 * s, 3 * s))


def _cube(surf, x, y, s):
    cols = ((230, 50, 40), (250, 250, 250), (40, 160, 70), (250, 210, 40), (40, 90, 210), (250, 140, 30))
    size = 4.2 * s
    pygame.draw.rect(surf, (20, 20, 20), (x - size * 1.5 - 1, y - size * 1.5 - 1, size * 3 + 2, size * 3 + 2), border_radius=2)
    for i in range(3):
        for j in range(3):
            pygame.draw.rect(surf, cols[(i * 2 + j) % 6], (x - size * 1.5 + i * size + 0.5, y - size * 1.5 + j * size + 0.5,
                                                           size - 1, size - 1))


def draw_plush(surf, pos, kind, face_x=1, walk=0.0, scale=1.0, item=None, aim=None):
    """kind: 'star', 'cat', 'cubecat', 'rhino'. pos is the feet position."""
    s = scale
    fx = 1 if face_x >= 0 else -1
    bob = abs(math.sin(walk)) * 3 * s
    x, y = pos[0], pos[1] - bob
    if kind == "star":
        tilt = math.sin(walk) * 0.12
        pts = _star_pts(x, y - 16 * s, 21 * s, 10 * s, tilt)
        pygame.draw.polygon(surf, (252, 212, 60), pts)
        pygame.draw.polygon(surf, (200, 150, 20), pts, 2)
        pygame.draw.circle(surf, (255, 170, 170), (x - 8 * s, y - 12 * s), 2.5 * s)
        pygame.draw.circle(surf, (255, 170, 170), (x + 8 * s, y - 12 * s), 2.5 * s)
        _face(surf, x, y - 17 * s, fx, s, 4.5)
        hand = (x + fx * 17 * s, y - 12 * s)
    elif kind in ("cat", "cubecat"):
        body = (172, 172, 180)
        dark = (110, 110, 120)
        tail_x = x - fx * 22 * s
        pygame.draw.line(surf, dark, (tail_x, y - 10 * s), (tail_x - fx * 7 * s, y - 20 * s + math.sin(walk * 2) * 2), max(3, int(6 * s)))
        r = pygame.Rect(0, 0, 46 * s, 32 * s)
        r.midbottom = (x, y)
        for ex in (-1, 1):  # ears
            ear = [(x + ex * 17 * s, r.top + 8 * s), (x + ex * 19 * s, r.top - 6 * s), (x + ex * 8 * s, r.top + 2 * s)]
            pygame.draw.polygon(surf, body, ear)
            pygame.draw.polygon(surf, dark, ear, 1)
        pygame.draw.ellipse(surf, body, r)
        pygame.draw.ellipse(surf, dark, r, 2)
        for i in (-1, 0, 1):  # forehead stripes
            pygame.draw.line(surf, dark, (x + i * 5 * s + fx * 2 * s, r.top + 2 * s), (x + i * 5 * s + fx * 2 * s, r.top + 7 * s), 2)
        _face(surf, x, r.top + 13 * s, fx, s, 8, mouth=False)
        m = (x + fx * 2 * s, r.top + 18 * s)
        pygame.draw.arc(surf, (40, 30, 30), (m[0] - 4 * s, m[1] - 2 * s, 4 * s, 4 * s), math.pi, math.tau, 1)
        pygame.draw.arc(surf, (40, 30, 30), (m[0], m[1] - 2 * s, 4 * s, 4 * s), math.pi, math.tau, 1)
        for side in (-1, 1):  # whiskers
            for k in (-1, 1):
                a = (x + side * 13 * s + fx * 2 * s, r.top + 17 * s)
                pygame.draw.line(surf, dark, a, (a[0] + side * 8 * s, a[1] + k * 2 * s), 1)
        for px in (-12, -4, 4, 12):  # paws
            pygame.draw.ellipse(surf, (200, 200, 206), (x + px * s - 3 * s, y - 5 * s, 6 * s, 5 * s))
        if kind == "cubecat":
            _cube(surf, x + fx * 6 * s, y - 7 * s, s)
        hand = (x + fx * 20 * s, y - 10 * s)
    else:  # rhino
        body = (150, 160, 176)
        dark = (96, 104, 118)
        r = pygame.Rect(0, 0, 44 * s, 28 * s)
        r.midbottom = (x - fx * 3 * s, y - 4 * s)
        for lx in (-14, -5, 6, 14):
            pygame.draw.rect(surf, dark, (x + lx * s - 3 * s, y - 9 * s + (abs(math.sin(walk + lx)) * 2), 7 * s, 9 * s), border_radius=2)
        pygame.draw.ellipse(surf, body, r)
        pygame.draw.ellipse(surf, dark, r, 2)
        head = (x + fx * 17 * s, y - 18 * s)
        pygame.draw.circle(surf, body, head, 12 * s)
        pygame.draw.circle(surf, dark, head, 12 * s, 2)
        snout = (head[0] + fx * 9 * s, head[1] + 3 * s)
        pygame.draw.circle(surf, body, snout, 7 * s)
        horn = [(snout[0] + fx * 2 * s, snout[1] - 5 * s), (snout[0] + fx * 9 * s, snout[1] - 19 * s), (snout[0] + fx * 7 * s, snout[1] - 3 * s)]
        pygame.draw.polygon(surf, (236, 230, 216), horn)
        pygame.draw.polygon(surf, (180, 170, 150), horn, 1)
        pygame.draw.polygon(surf, (236, 230, 216), [(head[0] + fx * 2 * s, head[1] - 9 * s), (head[0] + fx * 4 * s, head[1] - 16 * s), (head[0] + fx * 6 * s, head[1] - 8 * s)])
        pygame.draw.ellipse(surf, dark, (head[0] - fx * 6 * s - 3 * s, head[1] - 14 * s, 6 * s, 8 * s))
        pygame.draw.circle(surf, (20, 20, 24), (head[0] + fx * 3 * s, head[1] - 2 * s), 2.4 * s)
        pygame.draw.circle(surf, (255, 255, 255), (head[0] + fx * 2.4 * s, head[1] - 2.8 * s), 0.8 * s)
        pygame.draw.line(surf, dark, (x - fx * 22 * s, y - 16 * s), (x - fx * 27 * s, y - 12 * s), 2)
        hand = (x + fx * 4 * s, y - 6 * s)
    if item:
        _held(surf, hand[0], hand[1], item, s, fx)
    if item == "extinguisher" and aim is not None:
        pygame.draw.line(surf, (40, 40, 40), hand, (hand[0] + aim[0] * 16 * s, hand[1] + aim[1] * 16 * s), 3)


def draw_crew(surf, pos, shirt, skin, hat, hat_style="cap", face_x=1, walk=0.0, item=None, t=0.0, scale=1.0):
    """Front-facing chibi sailor, sized to match the plushies. pos = feet."""
    s = scale
    fx = 1 if face_x >= 0 else -1
    x, y = pos
    step = math.sin(walk) * 2.5 * s
    pants = (44, 50, 70)
    for lx, dy in ((-4, step), (4, -step)):
        pygame.draw.rect(surf, pants, (x + lx * s - 3 * s, y - 10 * s + min(0, dy), 6 * s, 10 * s - abs(dy) * 0.3))
        pygame.draw.rect(surf, (30, 30, 34), (x + lx * s - 3.5 * s, y - 2 * s, 7 * s, 3 * s), border_radius=1)
    body = pygame.Rect(0, 0, 20 * s, 17 * s)
    body.midbottom = (x, y - 8 * s)
    if item == "wands":
        for side, ph in ((-1, 0.0), (1, 1.7)):
            a = math.sin(t * 6 + ph) * 0.6
            sh = (x + side * 9 * s, body.top + 4 * s)
            hand = (sh[0] + side * 7 * s, sh[1] - 9 * s)
            pygame.draw.line(surf, shirt, sh, hand, max(3, int(5 * s)))
            pygame.draw.line(surf, (255, 150, 40), hand,
                             (hand[0] + math.sin(a) * 14 * s * side, hand[1] - math.cos(a) * 14 * s), max(2, int(4 * s)))
    else:
        for side in (-1, 1):
            sw = math.sin(walk + (0 if side < 0 else math.pi)) * 2 * s
            pygame.draw.line(surf, shirt, (x + side * 9 * s, body.top + 3 * s), (x + side * 12 * s, body.top + 12 * s + sw),
                             max(3, int(5 * s)))
            pygame.draw.circle(surf, skin, (x + side * 12 * s, body.top + 13 * s + sw), 2.6 * s)
    pygame.draw.rect(surf, shirt, body, border_radius=int(6 * s))
    pygame.draw.rect(surf, tuple(max(0, c - 45) for c in shirt), body, 1, border_radius=int(6 * s))
    head = (x, body.top - 8 * s)
    pygame.draw.circle(surf, skin, head, 9 * s)
    for ex in (-3.2, 3.2):
        pygame.draw.circle(surf, (25, 25, 30), (head[0] + (ex + fx * 1.6) * s, head[1] + 1 * s), 1.4 * s)
    if hat_style == "dixie":
        pygame.draw.rect(surf, (250, 250, 250), (head[0] - 9 * s, head[1] - 12 * s, 18 * s, 6 * s), border_radius=3)
        pygame.draw.rect(surf, (225, 225, 230), (head[0] - 6 * s, head[1] - 16 * s, 12 * s, 5 * s), border_radius=2)
    elif hat_style == "cranial":
        pygame.draw.arc(surf, hat, (head[0] - 10 * s, head[1] - 11 * s, 20 * s, 18 * s), 0.1, math.pi - 0.1, max(3, int(6 * s)))
        pygame.draw.rect(surf, (40, 40, 44), (head[0] - 8 * s, head[1] - 4 * s, 16 * s, 3 * s), border_radius=1)
    else:  # ball cap with a brim toward where they're looking
        pygame.draw.arc(surf, hat, (head[0] - 9.5 * s, head[1] - 11 * s, 19 * s, 18 * s), 0.05, math.pi - 0.05, max(3, int(7 * s)))
        pygame.draw.line(surf, hat, (head[0], head[1] - 4 * s), (head[0] + fx * 12 * s, head[1] - 3 * s), max(2, int(3 * s)))


# --- Helicopter (top-down) ------------------------------------------------------------

HELO_BODY = [(0, -26), (9, -18), (10, 6), (4, 14), (-4, 14), (-10, 6), (-9, -18)]


def draw_helo(surf, pos, ang, t, scale=1.0, color=(120, 132, 110), spin=True):
    R = lambda pts: rot(pts, ang, pos, scale)  # noqa: E731
    a, b = R([(0, 10), (0, 46)])
    pygame.draw.line(surf, darker(color, 30), a, b, max(2, int(5 * scale)))
    ta, tb = R([(-8, 44), (8, 44)])
    pygame.draw.line(surf, darker(color, 50), ta, tb, max(2, int(3 * scale)))
    pts = R(HELO_BODY)
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.polygon(surf, darker(color, 50), pts, 2)
    pygame.draw.polygon(surf, (50, 70, 90), R([(-6, -20), (6, -20), (7, -10), (-7, -10)]))
    hub = R([(0, -4)])[0]
    for k in range(4):
        ra = (t * 18 if spin else 0.4) + k * math.pi / 2 + ang
        tip = (hub[0] + math.cos(ra) * 34 * scale, hub[1] + math.sin(ra) * 34 * scale)
        pygame.draw.line(surf, (40, 40, 44), hub, tip, max(2, int(3 * scale)))
    pygame.draw.circle(surf, (40, 40, 44), hub, 4 * scale)


# --- Side-view sea life and boats (for the shooting gallery) --------------------------

def _skull_flag(surf, x, y, s, t, fx):
    pygame.draw.line(surf, (60, 40, 20), (x, y), (x, y - 34 * s), max(1, int(2 * s)))
    w = math.sin(t * 7) * 2 * s
    flag = [(x, y - 34 * s), (x - fx * 18 * s, y - 32 * s + w), (x - fx * 18 * s, y - 22 * s + w), (x, y - 24 * s)]
    pygame.draw.polygon(surf, (20, 20, 22), flag)
    pygame.draw.circle(surf, (240, 240, 240), (x - fx * 9 * s, y - 28 * s + w * 0.5), max(1, 2.6 * s))


def _side_pirate(surf, x, y, s):
    pygame.draw.rect(surf, (140, 40, 40), (x - 5 * s, y - 14 * s, 10 * s, 14 * s), border_radius=int(3 * s))
    pygame.draw.circle(surf, (214, 168, 128), (x, y - 19 * s), 6 * s)
    pygame.draw.arc(surf, (200, 30, 30), (x - 6.5 * s, y - 26 * s, 13 * s, 12 * s), 0, math.pi, max(2, int(4 * s)))
    pygame.draw.circle(surf, (20, 20, 20), (x + 2 * s, y - 19 * s), max(1, 1.2 * s))


def draw_pirate_boat(surf, pos, s, fx, t, flash=False, big=False):
    """Side view. fx = +1 sailing right, -1 sailing left. pos = waterline center."""
    x, y = pos
    L = (90 if big else 64) * s
    hull_c = (255, 255, 255) if flash else ((90, 56, 34) if big else (150, 40, 36))
    hull = [(x - fx * L / 2, y - 14 * s), (x + fx * L / 2, y - 16 * s), (x + fx * (L / 2 - 12 * s), y + 2 * s),
            (x - fx * (L / 2 - 4 * s), y + 2 * s)]
    pygame.draw.polygon(surf, hull_c, hull)
    pygame.draw.polygon(surf, (40, 20, 14), hull, 2)
    pygame.draw.line(surf, (230, 200, 120), (x - fx * L / 2.2, y - 9 * s), (x + fx * L / 2.4, y - 10 * s), max(1, int(2 * s)))
    crew = 3 if big else 2
    for i in range(crew):
        _side_pirate(surf, x + fx * (-L / 4 + i * L / (crew + 1)), y - 14 * s, s)
    if big:
        pygame.draw.line(surf, (60, 40, 20), (x, y - 16 * s), (x, y - 70 * s), max(2, int(3 * s)))
        sail = [(x, y - 68 * s), (x - fx * 30 * s, y - 40 * s), (x, y - 26 * s)]
        pygame.draw.polygon(surf, (40, 36, 34), sail)
        pygame.draw.circle(surf, (235, 235, 235), (x - fx * 9 * s, y - 44 * s), 4 * s)
    _skull_flag(surf, x - fx * L / 2.4, y - 14 * s, s, t, fx)


def draw_jetski(surf, pos, s, fx, t, flash=False):
    x, y = pos
    body = (255, 255, 255) if flash else (30, 30, 34)
    pts = [(x - fx * 20 * s, y - 8 * s), (x + fx * 22 * s, y - 6 * s), (x + fx * 14 * s, y + 2 * s), (x - fx * 18 * s, y + 2 * s)]
    pygame.draw.polygon(surf, body, pts)
    pygame.draw.line(surf, (220, 40, 40), (x - fx * 16 * s, y - 4 * s), (x + fx * 16 * s, y - 3 * s), max(1, int(2 * s)))
    _side_pirate(surf, x - fx * 2 * s, y - 8 * s, s)


def draw_fishing_boat(surf, pos, s, fx, t):
    x, y = pos
    L = 70 * s
    hull = [(x - fx * L / 2, y - 12 * s), (x + fx * L / 2, y - 14 * s), (x + fx * (L / 2 - 10 * s), y + 2 * s),
            (x - fx * (L / 2 - 4 * s), y + 2 * s)]
    pygame.draw.polygon(surf, (236, 240, 244), hull)
    pygame.draw.polygon(surf, (60, 90, 140), hull, 2)
    pygame.draw.line(surf, (40, 110, 190), (x - fx * L / 2.2, y - 6 * s), (x + fx * L / 2.4, y - 7 * s), max(2, int(3 * s)))
    pygame.draw.rect(surf, (230, 230, 230), (x - 10 * s, y - 30 * s, 20 * s, 18 * s))
    pygame.draw.rect(surf, (90, 150, 200), (x - 7 * s, y - 27 * s, 14 * s, 6 * s))
    pygame.draw.line(surf, (90, 70, 50), (x - fx * 20 * s, y - 12 * s), (x - fx * 20 * s, y - 44 * s), max(1, int(2 * s)))
    pygame.draw.line(surf, (90, 70, 50), (x - fx * 20 * s, y - 44 * s), (x - fx * 34 * s, y - 14 * s), 1)


def draw_dolphin(surf, pos, s, fx, ang):
    """ang tilts the body along its jump arc."""
    body = [(-22, 0), (-10, -7), (12, -6), (24, -1), (12, 4), (-10, 5)]
    pts = rot([(fx * px, py) for px, py in body], ang, pos, s)
    pygame.draw.polygon(surf, (110, 140, 170), pts)
    pygame.draw.polygon(surf, (70, 96, 124), pts, 2)
    fin = rot([(fx * -2, -6), (fx * -8, -14), (fx * 4, -6)], ang, pos, s)
    pygame.draw.polygon(surf, (90, 118, 148), fin)
    tail = rot([(fx * -22, 0), (fx * -30, -6), (fx * -28, 6)], ang, pos, s)
    pygame.draw.polygon(surf, (90, 118, 148), tail)
    e = rot([(fx * 14, -2)], ang, pos, s)[0]
    pygame.draw.circle(surf, (20, 20, 24), e, max(1, 1.6 * s))


def draw_gull(surf, pos, s, t):
    x, y = pos
    f = math.sin(t * 10) * 6 * s
    pygame.draw.lines(surf, (250, 250, 250), False, [(x - 14 * s, y - f), (x - 5 * s, y), (x, y + 2 * s),
                                                     (x + 5 * s, y), (x + 14 * s, y - f)], max(2, int(3 * s)))


# --- Galley food (cookline) -------------------------------------------------------------

PATTY_COLORS = {"patty_raw": (226, 128, 128), "patty": (120, 72, 40), "patty_burnt": (34, 26, 22)}


def _bun(surf, x, y, s):
    pygame.draw.ellipse(surf, (214, 158, 82), (x - 13 * s, y - 8 * s, 26 * s, 14 * s))
    pygame.draw.ellipse(surf, (176, 120, 56), (x - 13 * s, y - 8 * s, 26 * s, 14 * s), 2)
    for dx in (-5, 0, 5):
        pygame.draw.circle(surf, (250, 240, 210), (x + dx * s, y - 4 * s), max(1, s))


def _patty(surf, x, y, s, kind):
    pygame.draw.ellipse(surf, PATTY_COLORS[kind], (x - 12 * s, y - 5 * s, 24 * s, 10 * s))
    pygame.draw.ellipse(surf, (40, 24, 16), (x - 12 * s, y - 5 * s, 24 * s, 10 * s), 1)


def _tots(surf, x, y, s, cooked=True, burnt=False):
    col = (50, 36, 28) if burnt else ((232, 170, 60) if cooked else (240, 232, 200))
    for i, (dx, dy) in enumerate(((-6, 0), (0, -3), (6, 0), (-3, 4), (3, 4))):
        pygame.draw.rect(surf, col, (x + (dx - 3) * s, y + (dy - 2) * s, 6 * s, 5 * s), border_radius=2)
        pygame.draw.rect(surf, (170, 110, 40) if cooked else (200, 196, 170),
                         (x + (dx - 3) * s, y + (dy - 2) * s, 6 * s, 5 * s), 1, border_radius=2)


def draw_food(surf, pos, item, scale=1.0):
    """item: 'bun', 'patty_raw', 'patty', 'patty_burnt', 'tots_frozen', 'tots', or a plate dict."""
    x, y = pos
    s = scale
    if isinstance(item, dict):  # plate
        pygame.draw.ellipse(surf, (245, 245, 248), (x - 22 * s, y - 10 * s, 44 * s, 22 * s))
        pygame.draw.ellipse(surf, (180, 184, 192), (x - 22 * s, y - 10 * s, 44 * s, 22 * s), 2)
        c = item["items"]
        if "tots" in c:
            _tots(surf, x + 9 * s, y + 1 * s, s * 0.8)
        if "bun" in c:
            _bun(surf, x - 6 * s, y + 3 * s, s * 0.8)
        if "patty" in c:
            _patty(surf, x - 6 * s, y - 1 * s, s * 0.8, "patty")
        if "bun" in c and "patty" in c:
            _bun(surf, x - 6 * s, y - 4 * s, s * 0.8)
        return
    if item == "bun":
        _bun(surf, x, y, s)
    elif item.startswith("patty"):
        _patty(surf, x, y, s, item)
    elif item.startswith("tots"):
        pygame.draw.rect(surf, (150, 150, 156), (x - 12 * s, y - 8 * s, 24 * s, 16 * s), 1, border_radius=3)
        _tots(surf, x, y, s, cooked=item == "tots", burnt=item == "tots_burnt")
