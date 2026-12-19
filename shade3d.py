"""Soft 3D shading for the characters.

Every body part (a plush's round body, a star, a horn, a sailor's head) is drawn as if it were
a rounded, stuffed shape lit from the top left: a bright side, a shaded side, a darker rim and
a glossy highlight. The lighting comes from one sphere "light map" made once at startup and
stretched over each shape. Finished parts are cached, so drawing them costs about one blit.
"""
import math

import pygame

LIGHT = (-0.55, -0.65, 0.75)       # from the top left, a little in front
_SIZE = 96
_maps = None
_cache = {}
_CACHE_MAX = 900


def _light_maps():
    """(shade, gloss): the shade multiplies a part's colour, the gloss is added on top."""
    global _maps
    if _maps is None:
        lx, ly, lz = LIGHT
        n = math.sqrt(lx * lx + ly * ly + lz * lz)
        lx, ly, lz = lx / n, ly / n, lz / n
        shade = pygame.Surface((_SIZE, _SIZE))
        gloss = pygame.Surface((_SIZE, _SIZE))
        for j in range(_SIZE):
            for i in range(_SIZE):
                x = (i + 0.5) / _SIZE * 2 - 1
                y = (j + 0.5) / _SIZE * 2 - 1
                r2 = x * x + y * y
                if r2 > 1:
                    k = 1 / math.sqrt(r2)
                    x, y, r2 = x * k, y * k, 1.0
                z = math.sqrt(max(0.0, 1 - r2))
                diff = max(0.0, x * lx + y * ly + z * lz)
                rim = 1 - 0.28 * r2 ** 3                       # the edges curl away: a touch darker
                v = (0.42 + 0.62 * diff) * rim
                c = int(max(0, min(255, v * 235)))
                shade.set_at((i, j), (c, c, c))
                # a soft glossy spot (plush is fuzzy, so keep it gentle)
                hx, hy = x + 0.36, y + 0.42
                g = int(110 * math.exp(-(hx * hx + hy * hy) / 0.05))
                gloss.set_at((i, j), (g, g, g))
        _maps = (shade, gloss)
    return _maps


def _part(w, h, color, shape, pts, gloss, outline):
    key = (w, h, color, shape, pts, gloss, outline)
    img = _cache.get(key)
    if img is not None:
        return img
    if len(_cache) > _CACHE_MAX:
        _cache.clear()
    shade, shine = _light_maps()
    img = pygame.Surface((w, h), pygame.SRCALPHA)
    img.blit(pygame.transform.smoothscale(shade, (w, h)), (0, 0))
    img.fill(color, special_flags=pygame.BLEND_RGB_MULT)
    if gloss:
        sh = pygame.transform.smoothscale(shine, (w, h))
        times = gloss
        while times > 0:                     # (a gloss over 1 adds the shine more than once)
            part = min(1.0, times)
            if part < 1.0:
                sh = sh.copy()
                sh.fill((int(255 * part),) * 3, special_flags=pygame.BLEND_RGB_MULT)
            img.blit(sh, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            times -= part
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    white = (255, 255, 255, 255)
    if shape == "ellipse":
        pygame.draw.ellipse(mask, white, (0, 0, w, h))
    elif shape == "rect":
        pygame.draw.rect(mask, white, (0, 0, w, h), border_radius=max(1, min(w, h) // 3))
    else:
        pygame.draw.polygon(mask, white, pts)
    img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    if outline:
        edge = tuple(max(0, int(c * 0.55)) for c in color)
        if shape == "ellipse":
            pygame.draw.ellipse(img, edge, (0, 0, w, h), 1)
        elif shape == "rect":
            pygame.draw.rect(img, edge, (0, 0, w, h), 1, border_radius=max(1, min(w, h) // 3))
        else:
            pygame.draw.aalines(img, edge, True, pts)
    _cache[key] = img
    return img


def blob(surf, rect, color, shape="ellipse", gloss=1.0, outline=True):
    """A rounded, lit ellipse ('ellipse') or soft box ('rect') filling rect."""
    r = pygame.Rect(rect)
    if r.w < 2 or r.h < 2:
        return
    surf.blit(_part(r.w, r.h, tuple(color), shape, None, gloss, outline), r.topleft)


def poly(surf, pts, color, gloss=1.0, outline=True):
    """A rounded, lit polygon (a star, an ear, a horn)."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0 = math.floor(min(xs)), math.floor(min(ys))
    w, h = math.ceil(max(xs)) - x0 + 1, math.ceil(max(ys)) - y0 + 1
    if w < 2 or h < 2:
        return
    local = tuple((round(x - x0), round(y - y0)) for x, y in pts)
    surf.blit(_part(w, h, tuple(color), "poly", local, gloss, outline), (x0, y0))


def ball(surf, center, r, color, gloss=1.0, outline=True):
    blob(surf, (round(center[0] - r), round(center[1] - r), round(2 * r), round(2 * r)), color, "ellipse", gloss,
         outline)


def tube(surf, a, b, width, color):
    """A rounded limb or tail from a to b."""
    ax, ay = a
    bx, by = b
    d = max(1.0, math.hypot(bx - ax, by - ay))
    n = max(2, int(d / (width * 0.15)) + 1)
    for i in range(n):
        t = i / (n - 1)
        ball(surf, (ax + (bx - ax) * t, ay + (by - ay) * t), width / 2, color, gloss=0.2, outline=False)


_shadows = {}


def ground_shadow(surf, center, w, h, alpha=70):
    """A soft shadow on the floor under a character."""
    key = (int(w), int(h), alpha)
    img = _shadows.get(key)
    if img is None:
        img = pygame.Surface((max(2, int(w)), max(2, int(h))), pygame.SRCALPHA)
        for k in range(6, 0, -1):
            f = k / 6
            rw, rh = img.get_width() * f, img.get_height() * f
            pygame.draw.ellipse(img, (0, 0, 20, int(alpha / 6)),
                                ((img.get_width() - rw) / 2, (img.get_height() - rh) / 2, rw, rh))
        _shadows[key] = img
    surf.blit(img, (center[0] - img.get_width() / 2, center[1] - img.get_height() / 2))


CUBE_COLS = ((230, 50, 40), (250, 250, 250), (40, 160, 70), (250, 210, 40), (40, 90, 210), (250, 140, 30))


def cube(surf, x, y, size, spin=0.0):
    """A little 3D puzzle cube: the front face, the top and one side, each a 3x3 grid."""
    s = size                       # one sticker
    d = s * 1.2                    # how far the top and side lean back
    fx, fy = x - s * 1.5, y - s * 1.5
    body = (18, 18, 22)
    front = [(fx, fy), (fx + 3 * s, fy), (fx + 3 * s, fy + 3 * s), (fx, fy + 3 * s)]
    top = [(fx, fy), (fx + d, fy - d), (fx + 3 * s + d, fy - d), (fx + 3 * s, fy)]
    side = [(fx + 3 * s, fy), (fx + 3 * s + d, fy - d), (fx + 3 * s + d, fy + 3 * s - d), (fx + 3 * s, fy + 3 * s)]
    for face in (top, side, front):
        pygame.draw.polygon(surf, body, face)
    k0 = int(spin) % 6

    def sticker(quad, i, j, col, light):
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = quad
        u0, u1, v0, v1 = i / 3 + 0.06, (i + 1) / 3 - 0.06, j / 3 + 0.06, (j + 1) / 3 - 0.06

        def at(u, v):
            return (ax + (bx - ax) * u + (dx - ax) * v, ay + (by - ay) * u + (dy - ay) * v)
        c = tuple(min(255, int(v * light)) for v in col)
        pygame.draw.polygon(surf, c, [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)])
    for i in range(3):
        for j in range(3):
            sticker(front, i, j, CUBE_COLS[(i * 2 + j + k0) % 6], 1.0)
            sticker([top[1], top[2], top[3], top[0]], i, j, CUBE_COLS[(i + j * 2 + 3 + k0) % 6], 1.12)
            sticker([side[0], side[1], side[2], side[3]], j, i, CUBE_COLS[(i + j + 1 + k0) % 6], 0.7)
    # a glint on the top corner
    pygame.draw.line(surf, (255, 255, 255), (fx + d * 0.6, fy - d * 0.6), (fx + d * 0.6 + s, fy - d * 0.6), 1)
