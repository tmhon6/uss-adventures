# USS Midway: Adventures

A plushie crew spends a day aboard the USS Midway (CV-41). It's an adventure game
in five chapters, one for each part of the ship. All art is drawn in code. The only
assets are a bundled font (DejaVu Sans, free license) and the music.

## Play in the browser

**https://tmhon6.github.io/uss-adventures/** — click the page once to start.
It's built automatically with [pygbag](https://pypi.org/project/pygbag/) on every push
to `main` (see `.github/workflows/pages.yml`). The first load takes a few seconds.

## Run on your computer

```
cd uss_adventures
python3 -m venv .venv          # first time only
source .venv/bin/activate
pip install pygame             # first time only
python main.py
```

## Music

Chiptune versions of public-domain classical pieces, made by `tools/make_music.py`
(square-wave lead, triangle bass, noise drums), saved as `assets/music/*.ogg`:

| Where | Piece |
|---|---|
| Title screen | Mozart, *Rondo alla Turca* |
| 1. Flight Deck | Mozart, *Eine kleine Nachtmusik* |
| 2. Hangar Bay | Petzold, *Minuet in G* |
| 3. Below Decks | Offenbach, *Can-can* |
| 4. The Island | Beethoven, *Ode to Joy* |
| 5. The Kraken | Grieg, *In the Hall of the Mountain King* (speeds up) |
| Ending | *Ode to Joy*, faster |

To change a tune, edit it in `tools/make_music.py` and run `python tools/make_music.py` (needs ffmpeg).

## Players

**Bob** is Player 1. **Yellowy** is an optional Player 2 on the same keyboard: press **2**
on the title screen or during play to join or leave. The camera keeps you both on screen.

| Action | Player 1: Bob | Player 2: Yellowy |
|---|---|---|
| Move | WASD (or arrows when playing alone) | Arrows |
| Run | Left Shift | |
| Talk, use, interact | E / Space | Enter |
| Spray extinguisher | Hold left click (aim with mouse) | Hold Right Shift (sprays where you face) |
| Shooting levels | Mouse aim, click | Arrows aim, Enter fire, Right Shift reload |

Esc pauses. M turns the music on or off. Tab skips a minigame and F9 skips an on-foot level (handy while testing).

Pick a chapter on the title screen, then a level.

## Chapters and levels

**Chapter 1: Flight Deck**
1. *Scouting Flight:* set the catapult pressure, launch, fly out and photograph three pirate
   boats (Space) while dodging storms and watching fuel, then fly the approach and land
   (follow the "meatball" and the LSO's radio calls, catch a wire).
2. *Deck Duty:* FOD walkdown, then set the catapult steam to launch the alert jet.
3. *Deck Shuffle:* sliding-block puzzles on the aircraft handler's "Ouija board". Jets only
   roll forward/back, helicopters move any direction. Get the Greyhound to the elevator.
   Three puzzles; H gives a hint.
4. *Pirate Attack:* shooting gallery from the deck gun. Hit enough pirates per wave, cut
   grappling ropes before pirates climb aboard, and don't shoot dolphins or fishermen.

**Chapter 2: Hangar Bay**
1. *Tow and Chain:* tow the plane through the fire-door gap to its spot and chain it down.
2. *Lost Tools:* find the plane captain's three missing tools.

**Chapter 3: Below Decks**
1. *Galley Cookline:* grab buns, patties and tots; cook on the grill and in the fryer (don't
   let them burn); build each ticket's order on a plate and carry it to the SERVE window.
2. *Organizing Planes:* a packing puzzle. Drag and rotate every aircraft into the hangar bay.
3. *Mail Call:* deliver six letters through a maze of passageways. No guide arrow: read the
   room signs; the map only shows where you've been.
4. *Steam and Fire:* tighten leaking steam valves, then put out an engine-room fire.

**Chapter 4: The Island**
1. *Air Boss:* call planes down in Pri-Fly and keep the landing area clear of tractors.
2. *At the Helm:* steer the Midway through the channel buoys toward San Diego.

**Chapter 5: The Kraken**
1. *The Kraken:* man the port deck gun. Block reaching tentacles, shoot down ink.

You can walk between every part of the ship at any time: elevators (deck ↔ hangar),
the ladder (hangar ↔ below decks), and the island door (deck ↔ island). The yellow
arrow and minimap always point to your next objective.

## The plushie cast

Edit `characters.py` to change names or descriptions. Their art lives in `art.draw_plush()`.

| Name | Role |
|---|---|
| Bob (gray kitty with a puzzle cube) | Player 1 |
| Yellowy (yellow star) | Player 2, optional |
| Blob (gray kitty) | Naps in berthing below decks |
| Rhino | Guards the hangar bay |

## Code layout

| File | What's in it |
|---|---|
| `main.py` | `Game`: states (title, play, minigame, pause, game over, end), dialog, interactions, drawing |
| `chapters.py` | The story. One class per chapter with its list of levels, crew roster, and all dialogue |
| `world.py` | Level geometry for the deck, hangar, below decks and island; portals; pre-rendered level art |
| `entities.py` | Players, crew and plushie NPCs, items, particles |
| `fire.py` | Spreading fire hazard |
| `galley.py` | The cookline: stations, cooking and burning, orders |
| `minigames/` | `flight` (scouting), `landing`, `shuffle` (sliding puzzle), `pack` (hangar packing), `gallery` (pirate shooting), `taxi` (tow), `gauge` (valves and catapult), `airboss`, `helm`, `gunner` (Kraken), `scenes` (sleep, level cards) |
| `art.py` | Procedural art: aircraft, crew, plushies, props |
| `hud.py` | Objective, minimap, arrow, dialog box, prompts |
| `characters.py` | The plushie cast |

## Ideas for next steps

- Real plushie art (photos or drawings of the actual stuffed animals) and real names
- Sound effects and music
- More chapters: the engine room in depth, the ship's store, a flight in the jet
- Save progress between sessions
