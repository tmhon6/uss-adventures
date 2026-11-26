"""Short non-interactive scenes."""
import math

import pygame

from settings import *
from util import V, text, alpha_rect


class SleepScene:
    """Lights out: the clock runs overnight to reveille."""
    DUR = 6.0

    def __init__(self, game):
        self.t = 0.0

    def update(self, dt, game):
        self.t += dt
        if self.t >= self.DUR:
            game.end_mini({})

    def handle_event(self, ev, game):
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_e):
            self.t = max(self.t, self.DUR - 0.5)

    def draw(self, surf, game):
        k = min(1.0, self.t / self.DUR)
        dark = int(30 * k)
        surf.fill((dark // 3, dark // 3, dark))
        minutes = int(21 * 60 + 30 + k * (8 * 60 + 30))
        hh, mm = (minutes // 60) % 24, minutes % 60
        text(surf, f"{hh:02d}:{mm:02d}", 64, (120, 220, 255), (WIDTH / 2, HEIGHT / 2 - 40), "center", bold=True)
        for i in range(3):
            ph = self.t * 1.2 + i * 0.6
            a = int(255 * (0.5 + 0.5 * math.sin(ph * 2)))
            text(surf, "z" * (i + 1), 30 + i * 10, (200, 200, 255),
                 (WIDTH / 2 + 120 + i * 40, HEIGHT / 2 - 120 - i * 30 - (ph % 1) * 20), "center", alpha=a)
        msg = "Lights out. The ship hums all night..." if k < 0.85 else "REVEILLE! REVEILLE!"
        text(surf, msg, 26, WHITE, (WIDTH / 2, HEIGHT / 2 + 40), "center")


class LevelCard:
    """Title card shown before each level."""
    uses_mouse = True  # show the normal mouse pointer


    def __init__(self, game, chapter, level_i, on_done):
        self.chapter = chapter
        self.level_i = level_i
        self.on_done = on_done
        self.t = 0.0

    def update(self, dt, game):
        self.t += dt
        game.cam += V(25, -8) * dt

    def handle_event(self, ev, game):
        if self.t < 0.4:
            return
        if (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e, pygame.K_TAB)) or \
                (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1):
            game.end_mini({})

    def draw(self, surf, game):
        import world
        import art
        from characters import CHARACTERS
        world.draw_ocean(surf, game.cam, game.t)
        alpha_rect(surf, HUD_BG, 200, (WIDTH / 2 - 420, 130, 840, 400), 16)
        ch = self.chapter
        name, desc = ch.levels[self.level_i]
        text(surf, f"CHAPTER {ch.num}: {ch.title.upper()}", 24, (190, 200, 220), (WIDTH / 2, 170), "center", bold=True)
        text(surf, f"LEVEL {self.level_i + 1} OF {len(ch.levels)}", 18, (160, 170, 190), (WIDTH / 2, 200), "center")
        text(surf, name.upper(), 56, YELLOW, (WIDTH / 2, 260), "center", bold=True)
        y = 320
        for ln in _wrap(desc, 24, 720):
            text(surf, ln, 24, WHITE, (WIDTH / 2, y), "center")
            y += 32
        for i in range(len(ch.levels)):
            c = YELLOW if i == self.level_i else ((120, 200, 130) if i < self.level_i else (70, 74, 84))
            pygame.draw.circle(surf, c, (WIDTH / 2 - (len(ch.levels) - 1) * 18 + i * 36, 440), 9)
        me = game.player.kind if game.player else CHARACTERS[0]["kind"]
        art.draw_plush(surf, (WIDTH / 2, 600), me, 1, self.t * 6, 1.6)
        if self.t > 0.4 and int(self.t * 2) % 2 == 0:
            text(surf, "Press Enter to start", 22, WHITE, (WIDTH / 2, 500), "center", bold=True)


def _wrap(s, size, width):
    from util import font
    f = font(size)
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
