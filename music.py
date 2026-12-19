"""Background music: chiptune takes on classical tunes (see tools/make_music.py)."""
import os

import pygame

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "music")
CHAPTER_TRACKS = ["deck", "hangar", "below", "island", "kraken"]
VOLUME = 0.45

_current = None
_muted = False
_ok = None


def _ready():
    global _ok
    if _ok is None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            _ok = True
        except pygame.error:
            _ok = False  # no audio device: play silently
    return _ok


def play(name, fade_ms=600):
    """Loop the named track; does nothing if it is already playing."""
    global _current
    if name == _current or not _ready():
        return
    _current = name
    try:
        pygame.mixer.music.stop()      # (a fade cut short by load() clicks in the browser)
        pygame.mixer.music.load(os.path.join(DIR, name + ".ogg"))
        pygame.mixer.music.set_volume(0 if _muted else VOLUME)
        pygame.mixer.music.play(-1, fade_ms=fade_ms)
        if _muted:
            pygame.mixer.music.pause()
    except pygame.error:
        pass


def chapter(n):
    play(CHAPTER_TRACKS[n])


def toggle_mute():
    global _muted
    _muted = not _muted
    if _ready():
        try:
            # pause outright: in a browser, turning the volume down alone may not silence it
            if _muted:
                pygame.mixer.music.pause()
            else:
                pygame.mixer.music.set_volume(VOLUME)
                pygame.mixer.music.unpause()
        except pygame.error:
            pass
    return _muted
