"""On-foot HUD: chapter + objective, minimap, objective arrow, prompts,
dialog box, progress bars, banners."""
import math

import pygame

from settings import *
from util import V, text, alpha_rect, font, chevron, chevron_trail
import world


def bar(surf, rect, frac, color, back=(30, 30, 34)):
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, back, r, border_radius=3)
    if frac > 0:
        pygame.draw.rect(surf, color, (r.x, r.y, r.w * max(0, min(1, frac)), r.h), border_radius=3)
    pygame.draw.rect(surf, (200, 200, 200), r, 1, border_radius=3)


def wrap(s, size, width, bold=False):
    f = font(size, bold)
    words, lines, cur = s.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if f.size(test)[0] > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines


def draw_minimap(game, surf):
    lv = game.level
    mini = lv.mini
    s = world.MINI_SCALE
    o = lv.mini_origin
    x0 = WIDTH - mini.get_width() - 22
    y0 = 18
    alpha_rect(surf, HUD_BG, 170, (x0 - 8, y0 - 8, mini.get_width() + 16, mini.get_height() + 34), 6)
    surf.blit(mini, (x0, y0))
    box = pygame.Rect(x0, y0, mini.get_width(), mini.get_height())

    def mp(p):
        return V(max(box.left, min(box.right, x0 + (p.x - o.x) * s)),
                 max(box.top, min(box.bottom, y0 + (p.y - o.y) * s)))

    for n in game.npcs:
        if n.level == lv.key and n.visible:
            pygame.draw.circle(surf, (230, 230, 230), mp(n.pos), 2)
    fog = game.chapter.minimap_fog(lv) if game.chapter else []
    for r in fog:  # unexplored areas stay dark
        pygame.draw.rect(surf, (12, 14, 20), ((r.x - o.x) * s + x0, (r.y - o.y) * s + y0, r.w * s + 1, r.h * s + 1))
    tgt = game.objective_point()
    if tgt is not None and int(game.t * 3) % 2 == 0:
        pygame.draw.circle(surf, YELLOW, mp(tgt), 4)
    for pl in game.players:
        pygame.draw.circle(surf, GREEN if pl.pid == 1 else YELLOW, mp(pl.pos), 3)
    text(surf, lv.name.upper(), 12, (200, 200, 200), (box.centerx, box.bottom + 13), "center", bold=True)


def draw_arrow(game, surf, cam):
    tgt = game.objective_point()
    if tgt is None or game.player is None:
        return
    sp = V(tgt) - cam
    margin = 50
    screen = pygame.Rect(margin, margin + 40, WIDTH - margin * 2, HEIGHT - margin * 2 - 40)
    bob = math.sin(game.t * 6) * 5
    if screen.collidepoint(sp):  # target on screen: a bobbing chevron pointing down at it
        chevron(surf, sp + V(0, -40 + bob), V(0, 1), 24, YELLOW)
        return
    c = V(WIDTH / 2, HEIGHT / 2)
    d = sp - c
    if d.length_squared() == 0:
        return
    d = d.normalize()
    tx = (screen.width / 2) / abs(d.x) if d.x else 1e9
    ty = (screen.height / 2) / abs(d.y) if d.y else 1e9
    edge = c + d * (min(tx, ty) - 30)
    chevron_trail(surf, edge, d, 24, YELLOW, game.t)


def draw_dialog(game, surf):
    dl = game.dialog
    speaker, line = dl["lines"][dl["i"]]
    shown = line[:int(dl["t"] * 60)]
    box = pygame.Rect(WIDTH / 2 - 460, HEIGHT - 190, 920, 160)
    alpha_rect(surf, HUD_BG, 235, box, 12)
    pygame.draw.rect(surf, (90, 110, 150), box, 2, border_radius=12)
    text(surf, speaker, 22, YELLOW, (box.x + 24, box.y + 16), bold=True)
    for i, ln in enumerate(wrap(shown, 22, box.w - 48)):
        text(surf, ln, 22, WHITE, (box.x + 24, box.y + 52 + i * 28))
    if len(shown) >= len(line) and int(game.t * 2) % 2 == 0:
        text(surf, "E / Space  >", 16, (180, 180, 180), (box.right - 20, box.bottom - 16), "midright")


def draw_hud(game, surf, cam):
    pl = game.player
    ch = game.chapter
    # Chapter + objective
    if ch:
        text(surf, f"CHAPTER {ch.num}: {ch.title.upper()}", 16, YELLOW, (20, 16), bold=True)
        obj = ch.objective()
        if obj:
            lines = wrap(obj, 20, 560, True)
            w = max(font(20, True).size(ln)[0] for ln in lines) + 26
            alpha_rect(surf, HUD_BG, 170, (14, 38, w, 14 + 26 * len(lines)), 6)
            for i, ln in enumerate(lines):
                text(surf, ln, 20, WHITE, (26, 46 + i * 26), bold=True)
    y = 120
    for who in game.players:
        if who.hp < who.max_hp or (ch and ch.hazard()):
            text(surf, "BOB" if who.pid == 1 else "YELLOWY", 15, WHITE, (20, y), bold=True)
            bar(surf, (110, y, 200, 14), who.hp / who.max_hp, (220, 60, 60))
            y += 22
    for who in game.players:
        if who.tool == "extinguisher":
            name = "BOB" if who.pid == 1 else "YELLOWY"
            text(surf, f"{name} EXTINGUISHER", 15, WHITE, (20, y), bold=True)
            bar(surf, (200, y, 110, 14), who.charge / 100, (230, 230, 240))
            y += 22

    draw_minimap(game, surf)
    if not game.dialog:
        draw_arrow(game, surf, cam)

    for who in game.players:
        prompt = game.prompt_text(who)
        if prompt and who.alive and not game.dialog and not game.busy:
            if who.pid == 2:
                prompt = prompt.replace("[E]", "[Enter]")
            p = who.pos - cam
            text(surf, prompt, 18, YELLOW if prompt.startswith("[") else (255, 160, 140),
                 (p.x, p.y - 44 - (14 if who.held is not None else 0)), "center", bold=True)
    if game.player2:
        text(surf, "P2 Yellowy: arrows move, Enter use, Right Shift spray   (2: leave)", 13, (230, 220, 150),
             (16, HEIGHT - 16), "bottomleft")
    else:
        text(surf, "Press 2 to add a second player", 13, (180, 180, 190), (16, HEIGHT - 16), "bottomleft")
    if ch:
        ch.draw_hud(surf)

    if game.busy:
        b = game.busy
        r = pygame.Rect(WIDTH / 2 - 160, HEIGHT - 120, 320, 18)
        text(surf, b["label"], 20, WHITE, (WIDTH / 2, r.y - 16), "center", bold=True)
        bar(surf, r, b["t"] / b["dur"], GREEN)

    if game.banner:
        title, sub, t, dur = game.banner
        a = int(255 * max(0.0, min(1.0, t / 0.6, (dur - t) / 0.4 + 0.2)))
        text(surf, title, 52, YELLOW, (WIDTH / 2, HEIGHT * 0.3), "center", bold=True, alpha=a)
        if sub:
            text(surf, sub, 24, WHITE, (WIDTH / 2, HEIGHT * 0.3 + 46), "center", alpha=a)

    if game.toast and not game.dialog:
        s, t = game.toast
        text(surf, s, 20, (255, 200, 150), (WIDTH / 2, HEIGHT - 150), "center", bold=True,
             alpha=int(255 * min(1.0, t / 0.4)))

    if game.dialog:
        draw_dialog(game, surf)

    if pl and pl.tool == "extinguisher" and pl.alive:
        mx, my = pygame.mouse.get_pos()
        pygame.draw.circle(surf, WHITE, (mx, my), 10, 2)
