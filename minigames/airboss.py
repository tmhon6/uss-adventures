"""Air Boss in Pri-Fly: bring the air wing home.

Aircraft circle in the marshal stack, burning fuel. Click one to clear it to
land, but only when the landing area is clear. Deck tractors wander into the
landing area: click them (or press C) to order them out. Land a plane on a foul
deck and it has to wave off and go around, burning more fuel.
"""
import math
import random

import pygame

from settings import *
from util import V, text, alpha_rect, heading, alpha_circle
import art
import world
from world import LANE_START, LANE_DIR, LANE_PERP, LANE_HEADING, ROLLOUT_S

SC = 0.24
OX, OY = 40, 12
AIM_S = 240
PARK_SPOTS = [V(560, 640), V(610, 800), V(560, 930), V(400, 560), V(620, 1180), V(380, 1050)]
TRACTOR_HOMES = [V(640, 1950), V(620, 1700), V(610, 1180)]
CALLSIGNS = ["Rook 101", "Rook 104", "Talon 202", "Talon 207", "Greyhound 43", "Rook 110"]


def scr(p):
    return V(OX + p.x * SC, OY + p.y * SC)


def in_lane(p):
    d = p - LANE_START
    s = d.dot(LANE_DIR)
    lat = d.dot(LANE_PERP)
    return -60 < s < 1150 and abs(lat) < 88


class AirBoss:
    uses_mouse = True  # show the normal mouse pointer

    TOTAL = 6

    def __init__(self, game):
        self.deck_img = pygame.transform.rotozoom(game.levels["deck"].surface, 0, SC)
        self.reset()

    def reset(self):
        self.t = 0.0
        self.planes = []
        self.queue = []   # planes yet to arrive: (arrive_time, plane)
        fuels = [62, 55, 70, 24, 66, 58]
        arrive = [0, 0, 0, 9, 17, 25]
        for i, cs in enumerate(CALLSIGNS):
            p = {"cs": cs, "kind": "c2" if "Greyhound" in cs else "jet", "fuel": float(fuels[i]),
                 "state": "stack", "s": -900.0, "alt": 1.0, "pos": V(), "ang": LANE_HEADING,
                 "from": V(), "park": PARK_SPOTS[i], "tt": 0.0, "low": fuels[i] < 30}
            self.queue.append((arrive[i], p))
        self.tractors = []
        self.tractor_t = 6.0
        self.log = ["Boss: Recovery is open. Bring 'em home!"]
        self.landed = 0
        self.diverted = 0
        self.result_t = None
        self.passed = False

    # --- helpers -----------------------------------------------------------------------
    def say(self, s):
        self.log.append(s)
        self.log = self.log[-4:]

    def deck_foul(self):
        for tr in self.tractors:
            if in_lane(tr["pos"]):
                return True
        for p in self.planes:
            if p["state"] in ("rollout", "taxi") and in_lane(p["pos"]):
                return True
        return False

    def approaching(self):
        return any(p["state"] == "approach" for p in self.planes)

    def stack(self):
        return [p for p in self.planes if p["state"] in ("stack", "approach", "waveoff")]

    def lane_pos(self, s):
        return LANE_START + LANE_DIR * s

    # --- update -------------------------------------------------------------------------
    def update(self, dt, game):
        self.t += dt
        if self.result_t is not None:
            self.result_t -= dt
            if self.result_t <= 0 and self.passed:
                game.end_mini({"landed": self.landed, "diverted": self.diverted})
            return
        for item in list(self.queue):
            if self.t >= item[0]:
                self.queue.remove(item)
                self.planes.append(item[1])
                self.say(f"{item[1]['cs']}: Checking in, {int(item[1]['fuel'])} minutes of fuel."
                         + ("  LOW FUEL!" if item[1]["low"] else ""))
        for p in self.planes:
            st = p["state"]
            if st == "stack":
                p["fuel"] -= dt
                if p["fuel"] <= 0:
                    p["state"] = "diverted"
                    self.diverted += 1
                    self.say(f"{p['cs']}: Out of gas. Diverting to the beach!")
            elif st == "approach":
                p["fuel"] -= dt * 0.5
                p["s"] += 230 * dt
                p["alt"] = max(0.0, (AIM_S - p["s"]) / 1140)
                p["pos"] = self.lane_pos(p["s"])
                if p["s"] >= 120:
                    if self.deck_foul():
                        p["state"] = "waveoff"
                        p["fuel"] -= 8
                        self.say(f"Boss: WAVE OFF {p['cs']}! Foul deck!")
                        game.add_shake(3)
                    elif p["s"] >= AIM_S:
                        p["state"] = "rollout"
                        p["alt"] = 0
                        self.say(f"{p['cs']}: Trap! Clearing the landing area.")
            elif st == "waveoff":
                p["s"] += 260 * dt
                p["alt"] = min(1.2, p["alt"] + dt * 0.4)
                p["pos"] = self.lane_pos(p["s"])
                if p["s"] > 1900:
                    p["state"] = "stack"
                    p["s"] = -900
                    p["alt"] = 1.0
            elif st == "rollout":
                p["s"] += max(25.0, (ROLLOUT_S - p["s"]) * 2.2) * dt
                p["pos"] = self.lane_pos(p["s"])
                if p["s"] >= ROLLOUT_S - 5:
                    p["state"] = "taxi"
                    p["from"] = V(p["pos"])
                    p["tt"] = 0.0
            elif st == "taxi":
                p["tt"] += dt / 3.0
                k = min(1.0, p["tt"])
                p["pos"] = p["from"].lerp(p["park"], k)
                d = p["park"] - p["from"]
                if d.length_squared():
                    p["ang"] = heading(d)
                if k >= 1:
                    p["state"] = "parked"
                    self.landed += 1
        # Tractors that wander into the landing area
        self.tractor_t -= dt
        if self.tractor_t <= 0 and len(self.tractors) < 2:
            self.tractor_t = random.uniform(8, 13)
            home = random.choice(TRACTOR_HOMES)
            tgt = self.lane_pos(random.uniform(350, 900)) + LANE_PERP * random.uniform(-40, 40)
            self.tractors.append({"pos": V(home), "home": V(home), "tgt": tgt, "leaving": False, "ang": 0.0})
            self.say("Boss: Who's driving that tractor into my landing area?!")
        for tr in self.tractors:
            dest = tr["home"] if tr["leaving"] else tr["tgt"]
            d = dest - tr["pos"]
            if d.length() > 3:
                tr["ang"] = heading(d)
                tr["pos"] += d.normalize() * min(d.length(), 110 * dt)
            elif tr["leaving"]:
                tr["gone"] = True
        self.tractors = [tr for tr in self.tractors if not tr.get("gone")]

        resolved = self.landed + self.diverted
        if resolved >= self.TOTAL and not self.queue:
            self.passed = self.landed >= 4
            self.result_t = 3.5 if self.passed else 1e9

    # --- input ------------------------------------------------------------------------------
    def card_rects(self):
        rects = []
        for i, p in enumerate(self.all_known()):
            rects.append((pygame.Rect(400, 150 + i * 70, 420, 60), p))
        return rects

    def all_known(self):
        return [p for p in self.planes]

    def clear_tractors(self):
        n = 0
        for tr in self.tractors:
            if not tr["leaving"]:
                tr["leaving"] = True
                n += 1
        if n:
            self.say("Boss: Clear the landing area. NOW!")

    def handle_event(self, ev, game):
        if self.result_t is not None and not self.passed:
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_r, pygame.K_RETURN):
                self.reset()
            return
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_c:
                self.clear_tractors()
            elif ev.key == pygame.K_TAB:
                self.landed, self.diverted, self.queue = self.TOTAL, 0, []
            elif pygame.K_1 <= ev.key <= pygame.K_6:
                i = ev.key - pygame.K_1
                known = self.all_known()
                if i < len(known):
                    self.call_in(known[i])
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            m = V(ev.pos)
            for tr in self.tractors:
                if not tr["leaving"] and scr(tr["pos"]).distance_to(m) < 24:
                    tr["leaving"] = True
                    self.say("Tractor: Sorry Boss! Moving!")
                    return
            for r, p in self.card_rects():
                if r.collidepoint(m):
                    self.call_in(p)
                    return

    def call_in(self, p):
        if p["state"] != "stack":
            return
        if self.approaching():
            self.say("Boss: One at a time! Someone's already on approach.")
            return
        p["state"] = "approach"
        p["s"] = -900
        p["alt"] = 1.0
        self.say(f"Boss: {p['cs']}, cleared to land.")

    # --- draw ----------------------------------------------------------------------------------
    def draw(self, surf, game):
        world.draw_ocean(surf, V(self.t * 20, 0), game.t)
        surf.blit(self.deck_img, (OX, OY))
        foul = self.deck_foul()
        corners = [LANE_START + LANE_PERP * 88 - LANE_DIR * 60, LANE_START - LANE_PERP * 88 - LANE_DIR * 60,
                   LANE_START - LANE_PERP * 88 + LANE_DIR * 1150, LANE_START + LANE_PERP * 88 + LANE_DIR * 1150]
        lane = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pulse = 60 + 40 * math.sin(self.t * 8) if foul else 40
        pygame.draw.polygon(lane, ((255, 60, 50) if foul else (60, 230, 100)) + (int(pulse),), [scr(c) for c in corners])
        surf.blit(lane, (0, 0))
        mid = scr(LANE_START + LANE_DIR * 600) + V(-70, 0)
        text(surf, "FOUL DECK!" if foul else "CLEAR DECK", 18, (255, 90, 80) if foul else GREEN, mid, "center", bold=True)
        for tr in self.tractors:
            art.draw_tractor(surf, scr(tr["pos"]), tr["ang"], 0.6)
            if not tr["leaving"]:
                alpha_circle(surf, (255, 80, 60), 120 + 100 * math.sin(self.t * 10), scr(tr["pos"]), 16, 2)
        for p in self.planes:
            if p["state"] in ("approach", "waveoff", "rollout", "taxi", "parked"):
                sc = 0.27 * (1 + p["alt"] * 0.9)
                if p["kind"] == "c2":
                    art.draw_c2(surf, scr(p["pos"]), p["ang"], sc * 0.8)
                else:
                    art.draw_jet(surf, scr(p["pos"]), p["ang"], sc)
        # Right panel
        panel = pygame.Rect(370, 12, 890, 696)
        alpha_rect(surf, HUD_BG, 225, panel, 10)
        text(surf, "PRI-FLY: AIR BOSS", 30, YELLOW, (400, 30), bold=True)
        text(surf, "Click a plane (or press 1-6) to clear it to land, but only when the deck is CLEAR.", 17,
             (220, 220, 220), (400, 72))
        text(surf, "Tractors in the landing area make it FOUL: click them (or press C) to move them out.", 17,
             (220, 220, 220), (400, 96))
        text(surf, f"Recovered {self.landed} / {self.TOTAL}     Diverted {self.diverted}", 20, WHITE,
             (860, 150), bold=True)
        for i, (r, p) in enumerate(self.card_rects()):
            st = p["state"]
            hover = r.collidepoint(pygame.mouse.get_pos()) and st == "stack"
            col = (40, 46, 58) if not hover else (60, 72, 92)
            pygame.draw.rect(surf, col, r, border_radius=8)
            if p["low"] and st == "stack":
                pygame.draw.rect(surf, (255, 90, 60), r, 2, border_radius=8)
            text(surf, f"{i + 1}. {p['cs']}", 20, WHITE, (r.x + 14, r.y + 8), bold=True)
            label = {"stack": "In marshal stack: click to clear to land", "approach": "On approach...",
                     "waveoff": "Waving off, going around", "rollout": "Trapped!", "taxi": "Taxiing clear",
                     "parked": "Recovered", "diverted": "Diverted ashore"}[st]
            lc = {"parked": GREEN, "diverted": (255, 110, 90), "approach": CYAN}.get(st, (200, 200, 200))
            text(surf, label, 15, lc, (r.x + 14, r.y + 36))
            if st in ("stack", "approach", "waveoff"):
                f = max(0.0, p["fuel"]) / 70
                fb = pygame.Rect(r.right - 150, r.y + 22, 130, 14)
                pygame.draw.rect(surf, (20, 20, 24), fb, border_radius=4)
                fc = GREEN if p["fuel"] > 30 else (YELLOW if p["fuel"] > 15 else RED)
                pygame.draw.rect(surf, fc, (fb.x, fb.y, fb.w * min(1.0, f), fb.h), border_radius=4)
                text(surf, f"FUEL {int(max(0, p['fuel']))}", 13, WHITE, (fb.x, fb.y - 14))
        waiting = len(self.queue)
        if waiting:
            text(surf, f"{waiting} more aircraft inbound...", 16, (180, 180, 180), (400, 150 + len(self.planes) * 70 + 6))
        for i, s in enumerate(self.log):
            text(surf, s, 17, (170, 230, 255), (400, 590 + i * 26))
        text(surf, "(Tab: skip)", 13, (140, 140, 140), (1240, 690), "midright", shadow=False)
        if self.result_t is not None:
            alpha_rect(surf, BLACK, 160, (0, 0, WIDTH, HEIGHT))
            if self.passed:
                grade = {6: "OUTSTANDING!", 5: "Well done, Boss!", 4: "Good enough, all hands safe."}.get(self.landed, "")
                text(surf, "RECOVERY COMPLETE", 54, GREEN, (WIDTH / 2, HEIGHT / 2 - 40), "center", bold=True)
                text(surf, f"{self.landed} of {self.TOTAL} aircraft recovered. {grade}", 26, WHITE,
                     (WIDTH / 2, HEIGHT / 2 + 20), "center")
            else:
                text(surf, "TOO MANY DIVERTS", 54, (255, 110, 90), (WIDTH / 2, HEIGHT / 2 - 40), "center", bold=True)
                text(surf, "Recover at least 4 aircraft. Watch the low-fuel planes! Press R to try again.", 24,
                     WHITE, (WIDTH / 2, HEIGHT / 2 + 20), "center")
