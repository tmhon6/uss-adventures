"""Small math, geometry and drawing helpers."""
import math

import pygame

V = pygame.math.Vector2
TAU = math.tau

_fonts = {}

# Real regular + bold font files (pygame's built-in font only fakes bold, which
# spaces letters unevenly). First match wins; falls back to the built-in font.
FONT_FILES = [
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
]
# Bundled with the game (DejaVu, free license) so the web build has a real font too.
_HERE = __import__("os").path.dirname(__import__("os").path.abspath(__file__))
BUNDLED = (_HERE + "/assets/fonts/DejaVuSans.ttf", _HERE + "/assets/fonts/DejaVuSans-Bold.ttf")
# Sizes in the code were tuned for the built-in font, which renders smaller.
# DejaVu is wider than Arial, so it gets a slightly smaller scale.
TTF_SCALE = 0.7
_font_paths = None
_scale = TTF_SCALE


def _find_fonts():
    import os
    global _scale
    for regular, bold in FONT_FILES + [BUNDLED]:
        if os.path.exists(regular) and os.path.exists(bold):
            _scale = 0.64 if regular == BUNDLED[0] else TTF_SCALE
            return regular, bold
    return None


def font(size, bold=False):
    global _font_paths
    key = (size, bold)
    f = _fonts.get(key)
    if f is None:
        if _font_paths is None:
            _font_paths = _find_fonts() or ()
        if _font_paths:
            f = pygame.font.Font(_font_paths[1 if bold else 0], max(8, round(size * _scale)))
        else:
            f = pygame.font.Font(None, size)
        _fonts[key] = f
    return f


def text(surf, s, size, color, pos, anchor="topleft", bold=False, shadow=True, alpha=255):
    f = font(size, bold)
    img = f.render(s, True, color)
    rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    if shadow:
        sh = f.render(s, True, (0, 0, 0))
        if alpha < 255:
            sh.set_alpha(alpha)
        surf.blit(sh, rect.move(2, 2))
    if alpha < 255:
        img.set_alpha(alpha)
    surf.blit(img, rect)
    return rect


def alpha_circle(surf, color, alpha, center, radius, width=0):
    radius = int(radius)
    if radius <= 0 or alpha <= 0:
        return
    s = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
    pygame.draw.circle(s, (*color, int(min(255, alpha))), (radius + 1, radius + 1), radius, width)
    surf.blit(s, (center[0] - radius - 1, center[1] - radius - 1))


def alpha_rect(surf, color, alpha, rect, radius=0):
    r = pygame.Rect(rect)
    s = pygame.Surface(r.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (*color, int(alpha)), s.get_rect(), border_radius=radius)
    surf.blit(s, r.topleft)


def lerp_color(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def darker(c, amt=40):
    return tuple(max(0, v - amt) for v in c[:3])


def rot(points, ang, origin, scale=1.0):
    """Rotate local points (nose = (0,-1)) by ang and translate to origin."""
    c, s = math.cos(ang), math.sin(ang)
    ox, oy = origin
    return [(ox + (x * c - y * s) * scale, oy + (x * s + y * c) * scale) for x, y in points]


def shift(points, dx, dy):
    return [(x + dx, y + dy) for x, y in points]


def ellipse_pts(rx, ry, n=16):
    return [(math.cos(i / n * TAU) * rx, math.sin(i / n * TAU) * ry) for i in range(n)]


def heading(d):
    """Angle that rotates the local 'up' vector onto direction d."""
    return math.atan2(d[0], -d[1])


def point_in_poly(x, y, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y):
            if x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                inside = not inside
        j = i
    return inside


def dist_point_segment(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy), (cx, cy)


def circle_rect(cx, cy, r, rect):
    nx = max(rect.left, min(cx, rect.right))
    ny = max(rect.top, min(cy, rect.bottom))
    return (cx - nx) ** 2 + (cy - ny) ** 2 < r * r


def dashed(surf, color, a, b, width, on=28, off=22):
    a, b = V(a), V(b)
    d = b - a
    length = d.length()
    if length == 0:
        return
    u = d / length
    s = 0.0
    while s < length:
        e = min(length, s + on)
        pygame.draw.line(surf, color, a + u * s, a + u * e, width)
        s += on + off


def chevron(surf, center, d, size, color, width=None, outline=(20, 20, 20)):
    """A '>' chevron pointing along direction d."""
    d = V(d)
    if d.length_squared() == 0:
        return
    d = d.normalize()
    p = V(-d.y, d.x)
    c = V(center)
    tip = c + d * size * 0.55
    pts = [c - d * size * 0.45 + p * size * 0.8, tip, c - d * size * 0.45 - p * size * 0.8]
    w = width or max(3, int(size * 0.32))
    for col, ww in ((outline, w + 4), (color, w)):
        pygame.draw.lines(surf, col, False, pts, ww)
        for q in pts:
            pygame.draw.circle(surf, col, q, ww / 2)


def chevron_trail(surf, center, d, size, color, t, n=3, gap=None):
    """Several chevrons in a row that flow toward d, like a road sign."""
    d = V(d)
    if d.length_squared() == 0:
        return
    d = d.normalize()
    gap = gap or size * 0.9
    phase = (t * 2.0) % 1.0
    for i in range(n):
        k = (i + phase) / n
        col = tuple(int(c * (0.45 + 0.55 * k)) for c in color)
        chevron(surf, V(center) + d * gap * (i + phase - (n - 1) / 2), d, size, col)
