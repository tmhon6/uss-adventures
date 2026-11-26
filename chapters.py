"""The story: five chapters, one per part of the ship, each split into levels.

  1 Flight Deck   Scouting Flight, Deck Duty, Deck Shuffle, Pirate Attack
  2 Hangar Bay    Tow and Chain, Lost Tools
  3 Below Decks   Galley Cookline, Organizing Planes, Mail Call, Steam and Fire
  4 The Island    Air Boss, At the Helm
  5 The Kraken    The Kraken

Each chapter is a small state machine driven by `self.step`. `setup(level, fresh)`
starts a level; `fresh` means it was picked from the menu (so the world has to be
put into the right state) rather than reached by playing. The Game asks the
chapter for the objective text and target, what NPCs say, and what spots do.
"""
import random

import pygame

from settings import *
from util import V
from entities import NPC, Item, Particle
from fire import Fire
import art
from world import (ELEVATOR_SPOT, ELEVATOR_HEADING, HANGAR_SPOT, HANGAR_SPOT_HEADING, VALVES, FIRE_STATIONS,
                   FIRE_ORIGIN, LANE_START, LANE_DIR, LANE_PERP, LANE_HEADING, ROLLOUT_S, STATIONS, MAZE_ROOMS,
                   MAZE_ROOM_CELLS, MAZE_W, MAZE_H, MCELL, maze_center)
from galley import Cookline
from minigames.pack import Pack
from minigames.landing import Landing
from minigames.taxi import Taxi
from minigames.gauge import Gauge
from minigames.airboss import AirBoss
from minigames.helm import Helm
from minigames.gunner import Gunner
from minigames.flight import Flight
from minigames.shuffle import Shuffle
from minigames.gallery import Gallery
from minigames.scenes import SleepScene

YELLOW_SHIRT = (236, 200, 50)
KHAKI = (196, 168, 116)
ROLLOUT_POS = LANE_START + LANE_DIR * ROLLOUT_S


def make_npcs():
    return [
        NPC("chief_deck", "deck", (470, 1990), "Chief Vance, Flight Deck", YELLOW_SHIRT, hat_style="cranial",
            face=(1, 0), item="wands"),
        NPC("shooter", "deck", (505, 470), "Lt. Kim, Catapult Officer", YELLOW_SHIRT, hat_style="cranial", face=(1, 0)),
        NPC("green", "deck", (360, 600), "Airman Diaz, Catapult Crew", (70, 160, 80), hat_style="cranial", face=(1, 0)),
        NPC("grape", "deck", (560, 2120), "Airman Okafor, Fuel Crew", (130, 70, 170), hat_style="cranial", face=(-1, 0)),
        NPC("red", "deck", (330, 1500), "PO Reyes, Ordnance", (200, 50, 40), hat_style="cranial", face=(1, 0)),
        NPC("blue1", "deck", (480, 1700), "Airman Cole, Handler", (60, 90, 190), hat_style="cranial", face=(-1, 0)),
        NPC("blue2", "deck", (560, 1350), "Airman Shah, Handler", (60, 90, 190), hat_style="cranial", face=(1, 0)),
        NPC("chief_hangar", "hangar", (430, 1520), "Chief Ramos, Hangar Deck", KHAKI, face=(1, 0)),
        NPC("plane_captain", "hangar", (610, 1260), "Airman Brooks, Plane Captain", (130, 90, 50), face=(-1, 0)),
        NPC("cook", "below", (270, 326), "CS2 Martinez, Cook", (240, 240, 240), hat_style="dixie", face=(0, 1)),
        NPC("galley_cook", "galley", (815, 470), "CS1 Okoro, Galley Boss", (240, 240, 240), hat_style="dixie",
            face=(-1, 0)),
        NPC("blob", "below", (650, 950), "Blob", (170, 170, 176), plush="cat", face=(1, 0)),
        NPC("rhino", "hangar", (330, 2390), "Rhino", (150, 160, 176), plush="rhino", face=(1, 0)),
        NPC("shipmate", "below", (735, 760), "Seaman Lee", (70, 90, 140), face=(0, 1)),
        NPC("engineer", "below", (500, 1470), "MM2 Ortiz, Engineering", (60, 80, 130), face=(0, 1)),
        NPC("airboss", "island", (200, 190), "CDR Walsh, Air Boss", KHAKI, hat=YELLOW_SHIRT, face=(0, -1)),
        NPC("miniboss", "island", (500, 200), "LCDR Price, Mini Boss", KHAKI, face=(0, -1)),
        NPC("captain", "island", (240, 660), "Captain Hayes", KHAKI, hat=(30, 40, 80), face=(1, 0)),
        NPC("ood", "island", (470, 570), "LTJG Novak, Officer of the Deck", KHAKI, face=(0, -1)),
    ]


# Things crew say when they have nothing chapter-specific to tell you.
FLAVOR = {
    "chief_deck": ["The flight deck is the most dangerous four and a half acres in the world. Eyes open!"],
    "shooter": ["Steam catapults take a jet from zero to about 150 miles per hour in two seconds."],
    "green": ["Green shirts run the catapults and arresting gear. We hooked your plane on the way in!"],
    "grape": ["Fuel crews wear purple, so everybody calls us 'grapes'. Thirsty jets, these."],
    "red": ["Red shirts handle ordnance. And crash and salvage, if anyone lands badly. Not you, though!"],
    "blue1": ["Blue shirts chock and chain the aircraft and drive the tractors."],
    "blue2": ["Midway was launched in 1945. She's older than my grandpa!"],
    "chief_hangar": ["The hangar deck holds most of the air wing. Every inch counts down here."],
    "plane_captain": ["A plane captain looks after one aircraft like it's their own."],
    "cook": ["We cook around 13,000 meals a day on this ship. Hope you like tater tots."],
    "galley_cook": ["A cook's best friend is a clean grill and a full ticket rail."],
    "blob": ["Zzz... five more minutes... zzz...", "Mmm... tater tots... zzz..."],
    "rhino": ["Rhino is guarding the hangar. Nothing gets past this horn!",
              "Rhino says: chain your planes down. Rough seas ahead!"],
    "shipmate": ["Racks are small, but after a day on the flight deck you'll sleep like a rock."],
    "engineer": ["Twelve boilers make the steam that turns the screws, runs the cats and makes the power."],
    "airboss": ["Pri-Fly runs everything that moves on the flight deck and in the air nearby."],
    "miniboss": ["I'm the Mini Boss. I keep the Boss's coffee hot and the deck moving."],
    "captain": ["A good sailor knows every part of the ship. Sounds like you're learning fast."],
    "ood": ["Officer of the Deck, aye. I keep watch for the Captain."],
}


class Chapter:
    num = 0
    title = ""
    subtitle = ""
    levels = []   # [(name, description)]

    def __init__(self, game):
        self.g = game
        self.step = None
        self.level_i = 0

    # Hooks the Game calls ------------------------------------------------------------
    def setup(self, level, fresh):
        pass

    def objective(self):
        return ""

    def target(self):
        return None

    def talk(self, npc):
        return None

    def npc_has_news(self, npc):
        return False

    def spot_prompt(self, sid):
        return None

    def use_spot(self, sid):
        pass

    def on_item(self, item):
        pass

    def on_level_enter(self, key):
        pass

    def update(self, dt):
        pass

    def draw_extra(self, surf, cam):
        pass

    def mini_done(self, mini, result):
        pass

    def on_spray(self, origin, aim, dt):
        pass

    def hazard(self):
        return False

    def retry(self):
        pass

    def extra_spots(self):
        """Interactive spots that only exist in this chapter: [(id, level, pos, radius)]."""
        return []

    def draw_hud(self, surf):
        pass

    def minimap_fog(self, level):
        """World rects to hide on the minimap (unexplored areas)."""
        return []

    # Helpers ---------------------------------------------------------------------------
    def npc(self, nid):
        return self.g.npc(nid)

    def npc_target(self, nid):
        n = self.npc(nid)
        return (n.level, n.pos)

    def say(self, lines, cb=None):
        self.g.start_dialog(lines, cb)

    def finish_level(self):
        self.g.next_level()


# =====================================================================================
class FlightDeck(Chapter):
    num = 1
    title = "Flight Deck"
    subtitle = "Four and a half acres of action"
    levels = [
        ("Scouting Flight", "Launch off the catapult in the Greyhound, find and photograph three pirate boats, "
                            "then fly back and land on the Midway."),
        ("Deck Duty", "Help the flight deck crew: walk the deck picking up FOD, then launch the alert jet."),
        ("Deck Shuffle", "The deck is jammed! Slide the aircraft around the handler's board to get your "
                         "Greyhound to the elevator."),
        ("Pirate Attack", "The pirates you photographed are coming! Man the deck gun and drive them off. "
                          "Don't hit the dolphins!"),
    ]
    FOD = [(520, 1500), (300, 1150), (600, 700), (420, 2400), (560, 2600), (250, 900), (690, 1050), (450, 1900)]
    FOD_KINDS = ["bolt", "rag", "can", "nut", "glove", "bolt", "nut", "rag"]

    def setup(self, level, fresh):
        g = self.g
        g.set_level("deck")
        self.launch = None
        deck = g.levels["deck"]
        if level == 0:
            deck.remove_jet("cat1")
            g.set_plane("deck", V(436, 380), 0.0)
            g.hide_player = True
            g.cam = V(436, 380) - V(WIDTH / 2, HEIGHT / 2)
            self.step = "launch"
            self.start_launch_gauge()
            return
        if not any(j["id"] == "cat1" for j in deck.jets):
            deck.add_jet("cat1", (436, 340), 0.0)
        g.hide_player = False
        if level == 1:
            if fresh or not g.plane:
                g.set_plane("deck", ROLLOUT_POS, LANE_HEADING)
                g.place_player("deck", ROLLOUT_POS + LANE_PERP * 80)
            self.step = "report"
            self.say([("Chief Vance", "Nice trap! Welcome aboard the Midway, shipmate."),
                      ("Chief Vance", "Come see me when you've got your sea legs. There's work to do on the flight deck.")])
        elif level == 2:
            if fresh:
                g.set_plane("deck", ROLLOUT_POS, LANE_HEADING)
            g.place_player("deck", V(520, 2000))
            self.step = "shuffle"
            self.say([("Chief Vance", "We need your Greyhound down in the hangar, but the deck is jammed solid."),
                      ("Chief Vance", "This is the handler's 'Ouija board': a model of the flight deck we use to plan every move."),
                      ("Chief Vance", "Slide the aircraft around until your Greyhound can roll onto the elevator. Jets only "
                                      "roll forward and back, but helos can go any direction.")],
                     lambda: g.start_mini(Shuffle(g)))
        elif level == 3:
            g.set_plane("deck", ELEVATOR_SPOT, ELEVATOR_HEADING, folded=True)
            g.place_player("deck", V(520, 2000))
            self.step = "pirates"
            self.say([("1MC (ship's speaker)", "Pirate boats closing on the port side! Man the deck guns!"),
                      ("Chief Vance", "Those are the boats you photographed! Get on the gun and drive them off!")],
                     lambda: g.start_mini(Gallery(g)))

    def start_launch_gauge(self):
        self.g.start_mini(Gauge("CATAPULT LAUNCH", "Set the steam pressure for the Greyhound's launch!",
                                needed=3, speed=2.2, zone=0.34, tag="launch"))

    def mini_done(self, mini, result):
        g = self.g
        if isinstance(mini, Gauge) and result.get("tag") == "launch":
            if not result.get("ok"):
                self.start_launch_gauge()
                return
            g.set_plane(None, None, None)
            g.start_mini(Flight(g))
        elif isinstance(mini, Flight):
            g.start_mini(Landing(g))
        elif isinstance(mini, Landing):
            g.set_plane("deck", result["pos"], result["ang"])
            g.hide_player = False
            g.place_player("deck", result["pos"] + LANE_PERP * 80)
            self.finish_level()
        elif isinstance(mini, Gauge):  # alert jet launch in Deck Duty
            if result.get("ok"):
                self.step = "launching"
                self.launch = {"pos": V(436, 340), "v": 0.0, "t": 0.0}
                g.levels["deck"].remove_jet("cat1")
                g.add_shake(6)
            else:
                g.set_toast("The shooter is waiting for you. Talk to Lt. Kim again.")
        elif isinstance(mini, Shuffle):
            g.set_plane("deck", ELEVATOR_SPOT, ELEVATOR_HEADING, folded=True)
            self.say([("Chief Vance", "Now THAT is how you spot a deck! Your Greyhound is on the elevator."),
                      ("1MC (ship's speaker)", "Now hear this: radar reports fast boats approaching..."),
                      ("Chief Vance", "Uh oh. I think your pirate friends followed you home.")], self.finish_level)
        elif isinstance(mini, Gallery):
            self.say([("Chief Vance", f"They're running for it! Score: {result.get('score', 0)}. Great shooting!"),
                      ("Chief Vance", "The deck's safe. Ride the elevator down with your plane. Chief Ramos will meet you in the hangar.")],
                     lambda: g.begin_transition(self.finish_level,
                                                "The elevator lowers you and the Greyhound into the hangar..."))

    def objective(self):
        left = sum(1 for it in self.g.items if it.level == "deck")
        return {
            "report": "Report to Chief Vance (yellow shirt) near your plane",
            "fod": f"FOD walkdown: pick up loose debris on the deck ({8 - left}/8)",
            "fod_done": "Tell Chief Vance the deck is clean",
            "catapult": "Help Lt. Kim launch the alert jet on the bow catapult",
            "launching": "Watch the launch!",
        }.get(self.step, "")

    def target(self):
        g = self.g
        if self.step in ("report", "fod_done"):
            return self.npc_target("chief_deck")
        if self.step == "fod":
            items = [it for it in g.items if it.level == "deck"]
            if items and g.player:
                return ("deck", min((it.pos for it in items), key=lambda p: p.distance_to(g.player.pos)))
        if self.step == "catapult":
            return self.npc_target("shooter")
        return None

    def npc_has_news(self, npc):
        return (npc.id == "chief_deck" and self.step in ("report", "fod_done")) or \
               (npc.id == "shooter" and self.step == "catapult")

    def talk(self, npc):
        g = self.g
        if npc.id == "chief_deck":
            if self.step == "report":
                def go():
                    self.step = "fod"
                    rnd = random.Random(7)
                    for p, k in zip(self.FOD, self.FOD_KINDS):
                        pos = g.levels["deck"].find_free(V(p) + V(rnd.uniform(-30, 30), rnd.uniform(-30, 30)), 8)
                        g.items.append(Item("deck", pos, k, "FOD"))
                return ([("Chief Vance", "First job: a FOD walkdown. FOD means Foreign Object Debris."),
                         ("Chief Vance", "A loose bolt or rag can get sucked into a jet engine and wreck it."),
                         ("Chief Vance", "Walk the deck and pick up every piece you find. There are eight. Follow the arrow!")],
                        go)
            if self.step == "fod_done":
                def go():
                    self.step = "catapult"
                return ([("Chief Vance", "Clean deck! Outstanding."),
                         ("Chief Vance", "Lt. Kim needs a hand launching the alert jet off the bow catapult. Head forward!")],
                        go)
        if npc.id == "shooter" and self.step == "catapult":
            def go():
                g.start_mini(Gauge("CATAPULT STEAM PRESSURE",
                                   "Set the pressure for the jet's weight. Too little and it goes in the water!",
                                   needed=3, speed=2.4, zone=0.32, tag="cat"))
            return ([("Lt. Kim", "You must be the new hand! I'm the catapult officer. We call it the 'shooter'."),
                     ("Lt. Kim", "Set the steam pressure for the launch. Hit the green zone three times."),
                     ("Lt. Kim", "Ready? Let's shoot this jet!")], go)
        return None

    def on_item(self, item):
        g = self.g
        g.float_text(item.pos, "FOD!", YELLOW)
        if not any(it.level == "deck" for it in g.items if it is not item and it.alive):
            self.step = "fod_done"
            g.set_toast("That's all the FOD. Report back to Chief Vance!")

    def update(self, dt):
        g = self.g
        if self.launch:
            L = self.launch
            L["t"] += dt
            L["v"] = min(1400.0, L["v"] + 1800 * dt)
            L["pos"].y -= L["v"] * dt
            for _ in range(3):
                g.particles.append(Particle(V(436 + random.uniform(-6, 6), L["pos"].y + 50),
                                            V(random.uniform(-40, 40), random.uniform(20, 80)), 0.9,
                                            (235, 235, 240), 9, drag=1.5, kind="smoke", grow=24))
            if L["t"] > 2.4:
                self.launch = None
                self.step = "done"
                self.say([("Lt. Kim", "Good shot! That jet's airborne. Great timing on the steam."),
                          ("Chief Vance (radio)", "Nice work, shipmate. Now come help me sort out this jammed deck.")],
                         self.finish_level)

    def draw_extra(self, surf, cam):
        if self.launch:
            art.draw_jet(surf, self.launch["pos"] - cam, 0.0, 0.9)


# =====================================================================================
class HangarBay(Chapter):
    num = 2
    title = "Hangar Bay"
    subtitle = "Below the flight deck"
    levels = [
        ("Tow and Chain", "Tow the Greyhound through the tight fire-door gap into its spot, then chain it down."),
        ("Lost Tools", "The plane captain lost three tools somewhere in the hangar. Find them before they become FOD!"),
    ]
    TIE = [V(448, 1150), V(552, 1150), V(448, 1226), V(552, 1226)]
    TOOLS = [((300, 780), "wrench", "Torque wrench"), ((700, 2575), "flashlight", "Flashlight"),
             ((292, 1880), "gauge", "Tire gauge")]

    def setup(self, level, fresh):
        g = self.g
        g.set_level("hangar")
        g.hide_player = False
        g.items = [it for it in g.items if it.level != "hangar"]
        if level == 0:
            g.set_plane("hangar", ELEVATOR_SPOT, ELEVATOR_HEADING, folded=True)
            g.place_player("hangar", V(600, 1700))
            self.chained = set()
            self.step = "tow"
            self.say([("Chief Ramos", "Welcome to the hangar deck! Wings folded, so she'll fit."),
                      ("Chief Ramos", "No engines indoors. Hop on the tow tractor and park her in the C-2 spot in Bay 1."),
                      ("Chief Ramos", "Mind the fire doors. The gap is tight!")])
        else:
            if fresh:
                g.set_plane("hangar", HANGAR_SPOT, HANGAR_SPOT_HEADING, folded=True)
                g.place_player("hangar", HANGAR_SPOT + V(90, 40))
            self.chained = {0, 1, 2, 3}
            self.step = "pc"

    def objective(self):
        return {
            "tow": "Tow the Greyhound to the yellow C-2 spot in Hangar Bay 1",
            "chain": f"Chain the plane down at the 4 tie-down points ({len(self.chained)}/4)",
            "pc": "Talk to Airman Brooks, the plane captain",
            "tools": f"Find the plane captain's missing tools ({3 - self.tools_left()}/3)",
            "tools_back": "Bring the tools back to Airman Brooks",
            "chief": "Report to Chief Ramos",
            "go_below": "Take the ladder down to the Mess Decks (near the forward elevator)",
        }.get(self.step, "")

    def tools_left(self):
        return sum(1 for it in self.g.items if it.level == "hangar")

    def target(self):
        g = self.g
        if self.step == "tow" and g.plane:
            return ("hangar", g.plane["pos"])
        if self.step == "chain":
            left = [p for i, p in enumerate(self.TIE) if i not in self.chained]
            if left and g.player:
                return ("hangar", min(left, key=lambda p: p.distance_to(g.player.pos)))
        if self.step in ("pc", "tools_back"):
            return self.npc_target("plane_captain")
        if self.step == "tools":
            items = [it for it in g.items if it.level == "hangar"]
            if items and g.player:
                return ("hangar", min((it.pos for it in items), key=lambda p: p.distance_to(g.player.pos)))
        if self.step == "chief":
            return self.npc_target("chief_hangar")
        if self.step == "go_below":
            return ("below", V(500, 300))
        return None

    def npc_has_news(self, npc):
        return (npc.id == "plane_captain" and self.step in ("pc", "tools_back")) or \
               (npc.id == "chief_hangar" and self.step == "chief")

    def talk(self, npc):
        g = self.g
        if npc.id == "plane_captain":
            if self.step == "pc":
                def go():
                    self.step = "tools"
                    for p, kind, name in self.TOOLS:
                        g.items.append(Item("hangar", g.levels["hangar"].find_free(V(p), 8), kind, name))
                return ([("Airman Brooks", "Thanks for parking her so neatly! I'm her plane captain."),
                         ("Airman Brooks", "Bad news: I lost three tools somewhere in the hangar. A torque wrench, a flashlight and a tire gauge."),
                         ("Airman Brooks", "A lost tool is FOD waiting to happen. Can you find them? Try all three bays.")], go)
            if self.step == "tools_back":
                def go():
                    self.step = "chief"
                return ([("Airman Brooks", "All three! You're a lifesaver."),
                         ("Airman Brooks", "Chief Ramos wanted to see you when you were done.")], go)
            if self.step == "tools":
                return ([("Airman Brooks", "Still missing some. Check behind the crates and near the workbench.")], None)
        if npc.id == "chief_hangar" and self.step == "chief":
            def go():
                self.step = "go_below"
            return ([("Chief Ramos", "Plane's chained, tools found. That's a full day's work!"),
                     ("Chief Ramos", "Chow's on. Take the ladder by the forward elevator down to the Mess Decks."),
                     ("Chief Ramos", "Eat, shower, get some sleep. Tomorrow you'll see the engine room.")], go)
        if npc.id == "chief_hangar" and self.step == "tow":
            return ([("Chief Ramos", "Hop on the tow tractor at the Greyhound's nose. Press E next to the plane.")], None)
        return None

    def spot_prompt(self, sid):
        if sid == "plane" and self.step == "tow":
            return "[E] Hop on the tow tractor"
        if sid.startswith("tie") and self.step == "chain" and int(sid[3]) not in self.chained:
            return "[E] Chain down"
        return None

    def use_spot(self, sid):
        g = self.g
        if sid == "plane" and self.step == "tow":
            p = g.plane
            g.set_plane(None, None, None)
            g.start_mini(Taxi(g, "hangar", p["pos"], p["ang"], HANGAR_SPOT, HANGAR_SPOT_HEADING,
                              "TOW THE GREYHOUND TO ITS SPOT",
                              "Wings folded. Line up with the fire-door gap, then stop in the C-2 spot nose-forward.",
                              folded=True, tow=True, ang_tol=0.3, pos_tol=24))
        elif sid.startswith("tie") and self.step == "chain":
            i = int(sid[3])

            def done():
                self.chained.add(i)
                if len(self.chained) >= 4:
                    self.step = "chained"
                    self.say([("Chief Ramos", "Chocked and chained. She won't roll an inch, even in rough seas!")],
                             self.finish_level)
            g.start_busy("Chaining down...", 1.2, done)

    def mini_done(self, mini, result):
        g = self.g
        g.set_plane("hangar", result["pos"], result["ang"], folded=True)
        g.place_player("hangar", HANGAR_SPOT + V(90, 40))
        self.step = "chain"
        g.set_toast("Parked! Now chain her down so she can't roll when the ship rocks.")

    def on_item(self, item):
        g = self.g
        g.float_text(item.pos, f"Found: {item.name}!", YELLOW)
        if not any(it.level == "hangar" and it is not item and it.alive for it in g.items):
            self.step = "tools_back"

    def on_level_enter(self, key):
        if key == "below" and self.step == "go_below":
            self.finish_level()

    def draw_extra(self, surf, cam):
        g = self.g
        if g.level.key != "hangar":
            return
        for i in self.chained:
            p = self.TIE[i]
            pygame.draw.line(surf, (60, 60, 60), p - cam, HANGAR_SPOT - cam + (p - HANGAR_SPOT) * 0.4, 4)
            pygame.draw.line(surf, (170, 170, 176), p - cam, HANGAR_SPOT - cam + (p - HANGAR_SPOT) * 0.4, 2)
        if self.step == "chain":
            for i, p in enumerate(self.TIE):
                if i not in self.chained:
                    pygame.draw.circle(surf, YELLOW, p - cam, 9, 2)


# =====================================================================================
class BelowDecks(Chapter):
    num = 3
    title = "Below Decks"
    subtitle = "Life aboard ship"
    levels = [
        ("Galley Cookline", "Dinner rush! Cook sliders and tots and serve the orders before the hungry crew gives up."),
        ("Organizing Planes", "The hangar is a mess. Fit every aircraft into the hangar bay on the handler's planning board."),
        ("Mail Call", "Deliver letters to six crew members somewhere in the maze of passageways. No arrows down "
                      "here: read the room signs!"),
        ("Steam and Fire", "Steam leaks in the engine room! Tighten the valves... and be ready for anything."),
    ]
    MAIL_TIME = 240.0
    THANKS = ["Mail! Finally, a letter from home. Thank you!", "Bless you, shipmate. Fair winds!",
              "A package! My new clippers. Need a haircut later?", "Restock orders! Candy bars for everyone.",
              "Oh good, the new soap order. Everything will smell fresh!", "My dental magazine! Remember to floss."]

    def setup(self, level, fresh):
        g = self.g
        g.hide_player = False
        self.fixed = set()
        self.fire = None
        self.fire_done = False
        self.cook = None
        self.mail = None
        g.npcs = [n for n in g.npcs if not n.id.startswith("mail")]
        for pl in g.players:
            pl.held = None
            pl.tool = None
        if fresh:
            g.set_plane("hangar", HANGAR_SPOT, HANGAR_SPOT_HEADING, folded=True)
        if level == 0:
            g.place_player("galley", V(480, 440))
            self.step = "cook_intro"
            self.say([("CS1 Okoro", "Welcome to the galley! Dinner rush starts NOW."),
                      ("CS1 Okoro", "Tickets show what to make. Patties go on the grill, tots in the fryer. Pull them before they burn!"),
                      ("CS1 Okoro", "Build each order on a plate on the center counter, then carry it to the SERVE window. Go go go!")],
                     self.start_cook)
        elif level == 1:
            g.place_player("below", V(500, 620))
            self.step = "pack"
            self.say([("Chief Ramos (phone)", "Shipmate! The hangar's a jumble after flight ops."),
                      ("Chief Ramos (phone)", "Use the handler's board and fit every aircraft into Hangar Bay 2. Pillars can't move!")],
                     lambda: g.start_mini(Pack(g)))
        elif level == 2:
            self.start_mail()
        else:
            g.place_player("below", V(735, 945))
            self.step = "engineer"
            self.say([("1MC (ship's speaker)", "Reveille, reveille! All hands heave out and trice up!"),
                      ("1MC (ship's speaker)", "Now hear this: steam leaks reported in Main Machinery Room 1."),
                      ("1MC (ship's speaker)", "Report to MM2 Ortiz in engineering. End of the passageway, down aft.")])

    # --- cookline -----------------------------------------------------------------------
    def start_cook(self):
        for pl in self.g.players:
            pl.held = None
        self.cook = Cookline(coop=self.g.player2 is not None)
        self.step = "cook"

    def cook_over(self):
        c = self.cook
        if c.served >= c.goal:
            self.step = "cook_done"
            self.say([("CS1 Okoro", f"{c.served} orders served! That's how you run a cookline."),
                      ("CS1 Okoro", "Grab a slider for yourself. You earned it!")], self.finish_level)
        else:
            self.step = "cook_retry"
            self.say([("CS1 Okoro", f"Time! Only {c.served} of {c.goal} orders went out."),
                      ("CS1 Okoro", "Tip: start the grill AND the fryer early, and keep a plate ready. Let's go again!")],
                     self.start_cook)

    def extra_spots(self):
        if self.step == "cook":
            return [(sid, "galley", stand, r) for sid, (stand, _, r) in STATIONS.items()]
        return []

    # --- mail -----------------------------------------------------------------------------
    def start_mail(self):
        g = self.g
        g.npcs = [n for n in g.npcs if not n.id.startswith("mail")]
        shirts = [(220, 220, 230), (60, 60, 70), (90, 130, 180), (120, 150, 100), (200, 200, 210), (230, 230, 240)]
        for i, cell in enumerate(MAZE_ROOM_CELLS):
            g.npcs.append(NPC(f"mail{i}", "maze", maze_center(cell) + V(0, 30), MAZE_ROOMS[i][1], shirts[i], face=(0, 1)))
        g.place_player("maze", maze_center((0, 0)) + V(0, 30))
        self.mail = {"left": set(range(len(MAZE_ROOM_CELLS))), "time": self.MAIL_TIME, "visited": set()}
        self.step = "mail_intro"
        names = ", ".join(f"{r[1]} ({r[0]})" for r in MAZE_ROOMS[:3])
        self.say([("Mail Clerk", "Mail call! Six letters, six crew members, and a whole maze of passageways."),
                  ("Mail Clerk", f"Look for {names}, and three more. Your list is on the left."),
                  ("Mail Clerk", "Your map only shows where you've already been. Get everything delivered before lights out!")],
                 lambda: setattr(self, "step", "mail"))

    # --- shared hooks ----------------------------------------------------------------------
    def hazard(self):
        return self.fire is not None and not self.fire.out

    def objective(self):
        if self.step == "mail" and self.mail:
            n = len(MAZE_ROOM_CELLS) - len(self.mail["left"])
            return f"Deliver the mail ({n}/{len(MAZE_ROOM_CELLS)}). Read the room signs!"
        return {
            "cook": "Cook and serve the orders on the tickets!",
            "engineer": "Report to MM2 Ortiz in the Main Machinery Room (end of the passageway)",
            "repair": f"Tighten the leaking steam valves ({len(self.fixed)}/3)",
            "fire_ext": "FIRE! Grab an extinguisher from a red FIRE station",
            "fire_out": "Put out the fire! Aim with the mouse, hold left click to spray",
            "report": "Report to MM2 Ortiz",
        }.get(self.step, "")

    def target(self):
        g = self.g
        pl = g.player
        near = lambda pts: ("below", min(pts, key=lambda p: p.distance_to(pl.pos)))  # noqa: E731
        if self.step in ("engineer", "report"):
            return self.npc_target("engineer")
        if self.step == "repair":
            left = [VALVES[i] for i in range(3) if i not in self.fixed]
            return near(left) if left else None
        if self.step == "fire_ext":
            return near(FIRE_STATIONS)
        if self.step == "fire_out" and self.fire:
            c = self.fire.nearest(pl.pos)
            return ("below", c) if c else None
        return None  # the galley and the mail maze have no guide arrow

    def npc_has_news(self, npc):
        if npc.id.startswith("mail") and self.mail and self.step == "mail":
            return int(npc.id[4:]) in self.mail["left"]
        return npc.id == "engineer" and self.step in ("engineer", "report")

    def talk(self, npc):
        g = self.g
        if npc.id.startswith("mail") and self.mail:
            i = int(npc.id[4:])
            if self.step == "mail" and i in self.mail["left"]:
                self.mail["left"].discard(i)
                g.float_text(npc.pos - V(0, 50), "Delivered!", GREEN)
                if not self.mail["left"]:
                    self.step = "mail_done"
                    return ([(npc.name, self.THANKS[i]),
                             ("1MC (ship's speaker)", "Taps, taps. Lights out. All hands turn in to your racks.")],
                            lambda: g.start_mini(SleepScene(g)))
                return ([(npc.name, self.THANKS[i])], None)
            return ([(npc.name, "Thanks again for the mail!")], None)
        if npc.id == "galley_cook" and self.step == "cook":
            return ([("CS1 Okoro", "Bins on the back counter, grill and fryer on the right, plates in the middle, SERVE window by me!")], None)
        if npc.id == "engineer":
            if self.step == "engineer":
                def go():
                    g.actor.tool = "wrench"
                    self.step = "repair"
                return ([("MM2 Ortiz", "Good, you're here! Three steam valves are leaking and the pressure's dropping."),
                         ("MM2 Ortiz", "No steam means no catapults, no electricity, and no propulsion."),
                         ("MM2 Ortiz", "Take this wrench. Tighten each valve, timing it on the gauge. One's by Boiler 1, one by the turbine, one down by the deck plates.")],
                        go)
            if self.step == "report":
                def go():
                    for pl in g.players:
                        pl.tool = None
                    self.finish_level()
                return ([("MM2 Ortiz", "Pressure's back in the green, and you fought a fire like a pro."),
                         ("MM2 Ortiz", "Word from the island: the Air Boss needs a hand in Pri-Fly. Then the Captain wants you on the bridge."),
                         ("MM2 Ortiz", "Go up to the flight deck and in through the island door. Fair winds!")], go)
            if self.step in ("fire_ext", "fire_out"):
                return ([("MM2 Ortiz", "Fire stations are the red boxes: one in the passageway, one by the reduction gear. GO!")], None)
        return None

    def spot_prompt(self, sid):
        s = self.step
        if s == "cook" and sid in STATIONS:
            return self.cook.prompt(sid, self.g.actor)
        if sid.startswith("valve"):
            i = int(sid[5])
            if i in self.fixed:
                return None
            if s == "repair":
                return "[E] Tighten the valve"
            if s in ("fire_ext", "fire_out"):
                return "Put out the fire first!"
        if sid.startswith("fire") and s in ("fire_ext", "fire_out", "repair", "report"):
            return "[E] Take an extinguisher" if self.g.actor.tool != "extinguisher" else "[E] Refill extinguisher"
        return None

    def use_spot(self, sid):
        g = self.g
        if self.step == "cook" and sid in STATIONS:
            self.cook.use(sid, g.actor, g)
        elif sid.startswith("valve") and self.step == "repair":
            i = int(sid[5])
            n = len(self.fixed)
            g.actor.tool = "wrench"
            g.start_mini(Gauge(f"STEAM VALVE {i + 1}", "Tighten it: press when the needle is in the green.",
                               needed=3, speed=2.2 + n * 0.5, zone=0.32 - n * 0.04, origin=VALVES[i], tag=i))
        elif sid.startswith("fire"):
            g.actor.tool = "extinguisher"
            g.actor.charge = 100.0
            g.set_toast("Extinguisher ready! " + ("Hold left click to spray." if g.actor.pid == 1 else
                                                  "Hold Right Shift to spray."))
            if self.step == "fire_ext":
                self.step = "fire_out"

    def mini_done(self, mini, result):
        g = self.g
        if isinstance(mini, SleepScene):
            g.npcs = [n for n in g.npcs if not n.id.startswith("mail")]
            self.finish_level()
        elif isinstance(mini, Pack):
            self.say([("Chief Ramos (phone)", "Every aircraft in its spot. That's a tidy hangar! Thanks, shipmate.")],
                     self.finish_level)
        elif isinstance(mini, Gauge) and result.get("ok"):
            self.fixed.add(result["tag"])
            g.float_text(VALVES[result["tag"]], "Leak fixed!", GREEN)
            if len(self.fixed) == 2 and not self.fire_done and self.fire is None:
                self.start_fire()
            elif len(self.fixed) == 3:
                self.step = "report"

    def start_fire(self):
        g = self.g
        self.fire = Fire(g.levels["below"])
        self.fire.ignite(FIRE_ORIGIN, 7)
        self.step = "fire_ext"
        g.add_shake(10)
        g.set_banner("FIRE! FIRE! FIRE!", "Class Bravo fire in Main Machinery Room 1!", 3.5)

    def retry(self):
        g = self.g
        g.place_player("below", V(500, 1415))
        g.player.tool = "extinguisher"
        g.player.charge = 100.0
        self.fire = Fire(g.levels["below"])
        self.fire.ignite(FIRE_ORIGIN, 7)
        self.step = "fire_out"

    def update(self, dt):
        g = self.g
        if self.step == "cook" and self.cook:
            self.cook.update(dt, g)
            if self.cook.done:
                self.cook_over()
        if self.mail and g.level.key == "maze":
            for pl in g.players:
                self.mail["visited"].add((int((pl.pos.x - 100) // MCELL), int((pl.pos.y - 100) // MCELL)))
            if self.step == "mail":
                self.mail["time"] -= dt
                if self.mail["time"] <= 0:
                    self.step = "mail_late"
                    self.say([("1MC (ship's speaker)", "Taps, taps, lights out! ...but the mail isn't finished."),
                              ("Mail Clerk", "Let's try the route again. Remember which rooms you found!")],
                             self.start_mail)
        if self.fire and g.level.key == "below":
            self.fire.update(dt, g)
            if self.fire.out and self.step == "fire_out":
                self.fire = None
                self.fire_done = True
                self.step = "repair" if len(self.fixed) < 3 else "report"
                self.say([("MM2 Ortiz", "FIRE'S OUT! Nice work with that extinguisher!"),
                          ("MM2 Ortiz", "Now let's finish the job: one more leaking valve.")])
        if g.level.key == "below" and self.step in ("engineer", "repair", "fire_ext", "fire_out"):
            for i, v in enumerate(VALVES):
                if i not in self.fixed and random.random() < dt * 8:
                    g.particles.append(Particle(v + V(random.uniform(-4, 4), -6),
                                                V(random.uniform(-30, 30), random.uniform(-70, -30)), 1.0,
                                                (235, 235, 240), 6, drag=1, kind="smoke", grow=18))

    def on_spray(self, origin, aim, dt):
        if self.fire:
            self.fire.extinguish(origin, aim, dt, self.g)

    def minimap_fog(self, level):
        if level.key != "maze" or not self.mail:
            return []
        seen = self.mail["visited"]
        return [pygame.Rect(100 + x * MCELL, 100 + y * MCELL, MCELL, MCELL)
                for x in range(MAZE_W) for y in range(MAZE_H) if (x, y) not in seen]

    def draw_extra(self, surf, cam):
        g = self.g
        if self.fire and g.level.key == "below":
            self.fire.draw(surf, cam)
        if self.cook and g.level.key == "galley":
            self.cook.draw(surf, cam)

    def draw_hud(self, surf):
        from util import text, alpha_rect
        if self.step == "cook" and self.cook:
            self.cook.draw_hud(surf)
        if self.mail and self.step in ("mail", "mail_done"):
            n = len(MAZE_ROOMS)
            alpha_rect(surf, HUD_BG, 190, (14, 94, 330, 40 + n * 24), 8)
            m, sec = divmod(max(0, int(self.mail["time"])), 60)
            text(surf, f"MAIL BAG          lights out in {m}:{sec:02d}", 15,
                 WHITE if self.mail["time"] > 30 else RED, (26, 104), bold=True)
            for i, (room, who) in enumerate(MAZE_ROOMS):
                done = i not in self.mail["left"]
                text(surf, f"[{'x' if done else ' '}] {who}  ({room})", 15, (120, 220, 140) if done else WHITE,
                     (26, 128 + i * 24), bold=not done)


# =====================================================================================
class Island(Chapter):
    num = 4
    title = "The Island"
    subtitle = "Pri-Fly and the Bridge"
    levels = [
        ("Air Boss", "Head up to Pri-Fly and run flight operations: bring six low-fuel aircraft home safely."),
        ("At the Helm", "Take the wheel on the Navigation Bridge and steer the Midway home through the channel buoys."),
    ]

    def setup(self, level, fresh):
        g = self.g
        g.hide_player = False
        self.helm = None
        if fresh:
            g.set_plane("hangar", HANGAR_SPOT, HANGAR_SPOT_HEADING, folded=True)
            g.place_player("island", V(370, 690) if level == 1 else V(330, 260))
        self.step = "airboss" if level == 0 else "captain"

    def objective(self):
        return {
            "airboss": "Report to the Air Boss in Pri-Fly (island door on the flight deck)",
            "boss_seat": "Take the Air Boss's console and recover the air wing",
            "captain": "Report to Captain Hayes on the Navigation Bridge",
            "helm": "Take the helm and steer the Midway home",
        }.get(self.step, "")

    def target(self):
        if self.step == "airboss":
            return self.npc_target("airboss")
        if self.step == "boss_seat":
            return ("island", V(330, 170))
        if self.step == "captain":
            return self.npc_target("captain")
        if self.step == "helm":
            return ("island", V(350, 555))
        return None

    def npc_has_news(self, npc):
        return (npc.id == "airboss" and self.step == "airboss") or (npc.id == "captain" and self.step == "captain")

    def talk(self, npc):
        if npc.id == "airboss" and self.step == "airboss":
            def go():
                self.step = "boss_seat"
            return ([("CDR Walsh, Air Boss", "So you're the one who launched my alert jet. Welcome to Pri-Fly!"),
                     ("CDR Walsh, Air Boss", "Six aircraft are heading home, low on gas. I need someone sharp at the console."),
                     ("CDR Walsh, Air Boss", "Call them down one at a time, but never onto a foul deck. Take my chair.")], go)
        if npc.id == "captain" and self.step == "captain":
            def go():
                self.step = "helm"
            return ([("Captain Hayes", "The Air Boss says you saved the day up there. Outstanding."),
                     ("Captain Hayes", "We're bringing the Midway home to San Diego. You have the helm."),
                     ("Captain Hayes", "Steer through the channel buoys. A carrier turns slowly, so plan ahead!")], go)
        if npc.id == "captain" and self.step == "helm":
            return ([("Captain Hayes", "The helm is the wheel at the front of the bridge. Take her home.")], None)
        return None

    def spot_prompt(self, sid):
        if sid == "airboss" and self.step == "boss_seat":
            return "[E] Sit at the Air Boss console"
        if sid == "helm" and self.step == "helm":
            return "[E] Take the helm" if self.helm is None else "[E] Back to the helm"
        if sid == "radar":
            return "[E] Look at the radar"
        if sid == "chart":
            return "[E] Look at the chart"
        return None

    def use_spot(self, sid):
        g = self.g
        if sid == "airboss" and self.step == "boss_seat":
            g.start_mini(AirBoss(g))
        elif sid == "helm" and self.step == "helm":
            if self.helm is None:
                self.helm = Helm(g)
            g.start_mini(self.helm)
        elif sid == "radar":
            self.say([("Radar", "Sweeping... Sea traffic near the coast, and one large blip below the surface that comes and goes.")])
        elif sid == "chart":
            self.say([("Chart", "Course plotted: four channel buoys, then the approach to San Diego Bay. Red buoys stay on your right.")])

    def mini_done(self, mini, result):
        g = self.g
        if isinstance(mini, AirBoss):
            self.step = "done"
            self.say([("CDR Walsh, Air Boss", f"{result['landed']} aircraft safely aboard. You've got the touch!"),
                      ("CDR Walsh, Air Boss", "The Captain wants you down on the Navigation Bridge. Stairs are on the right.")],
                     self.finish_level)
        elif isinstance(mini, Helm):
            self.say([("Captain Hayes", "What in the world... SOMETHING IS SURFACING OFF THE PORT SIDE!"),
                      ("Captain Hayes", "It's a KRAKEN! General quarters! General quarters!"),
                      ("Captain Hayes", "Get to the port deck gun, sailor. Protect this ship!")],
                     lambda: g.begin_transition(self.finish_level, "Sprinting to the port gun mount..."))


# =====================================================================================
class KrakenFight(Chapter):
    num = 5
    title = "The Kraken"
    subtitle = "Defend the Midway"
    levels = [
        ("The Kraken", "A giant Kraken is attacking the Midway! Man the port deck gun, block its tentacles, "
                       "and shoot down the ink."),
    ]

    def setup(self, level, fresh):
        self.g.hide_player = False
        self.g.start_mini(Gunner(self.g))

    def objective(self):
        return "Defend the Midway!"

    def mini_done(self, mini, result):
        self.g.finish_game(result)


CHAPTERS = {1: FlightDeck, 2: HangarBay, 3: BelowDecks, 4: Island, 5: KrakenFight}
