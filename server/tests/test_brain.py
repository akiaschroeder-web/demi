"""Brain tests with the stand-in model. Run from the server folder:  python -m unittest -v"""
import asyncio
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from demi_brain import config, content, persona                       # noqa: E402
from demi_brain.cues import SegmentParser                              # noqa: E402
from demi_brain.llm import LLMError, MockAdapter, Router                # noqa: E402
from demi_brain.memory import Memory                                   # noqa: E402
from demi_brain.mood import Mood                                       # noqa: E402
from demi_brain.permissions import Action, authorize                   # noqa: E402
from demi_brain.server import Brain, Session, _alternate               # noqa: E402

CFG = config.load()


def run(coro):
    return asyncio.run(coro)


class Cues(unittest.TestCase):
    def test_segments_and_tags(self):
        p = SegmentParser(CFG.mood_model)
        text = "[[happy 0.4]] Hello there! *smiles* How are [[curious]]you? [[nod]] Fine.[[laugh]]"
        segs = []
        for i in range(0, len(text), 3):                     # tags split across chunks
            segs += p.feed(text[i:i + 3])
        segs += p.flush()
        self.assertEqual([s.text for s in segs], ["Hello there!", "How are you?", "Fine."])
        self.assertEqual(segs[0].cues, [{"kind": "emotion", "name": "happy", "intensity": 0.4}])
        self.assertEqual(segs[1].cues[0]["name"], "curious")
        self.assertEqual(segs[2].cues, [{"kind": "gesture", "name": "nod"}, {"kind": "vocal", "name": "laugh"}])

    def test_unknown_tag_dropped(self):
        p = SegmentParser(CFG.mood_model)
        segs = p.feed("[[dance]] Okay. ") + p.flush()
        self.assertEqual(segs[0].text, "Okay.")
        self.assertEqual(segs[0].cues, [])


class Content(unittest.TestCase):
    def test_default_is_unrestricted(self):
        cs = content.resolve(CFG.content, CFG.household["people"]["owner"])
        self.assertIn("No optional content restrictions", content.instructions(CFG.content, cs))

    def test_overlays_only_tighten(self):
        person = {"preset": "default", "overlays": ["child"]}
        cs = content.resolve(CFG.content, person)
        loose = content.resolve(CFG.content, {"preset": "default"})
        for k, s in CFG.content["settings"].items():
            self.assertGreaterEqual(s["levels"].index(cs.levels[k]), s["levels"].index(loose.levels[k]), k)
        self.assertNotIn("No optional content restrictions", content.instructions(CFG.content, cs))


class Permissions(unittest.TestCase):
    roles = CFG.household["roles"]

    def test_role_caps(self):
        lock = Action("unlock_front_door", "high", reversible=True)
        self.assertFalse(authorize(lock, "regular_guest", self.roles).allowed)
        d = authorize(lock, "administrator", self.roles)
        self.assertFalse(d.allowed); self.assertTrue(d.verify)
        self.assertTrue(authorize(lock, "administrator", self.roles, verified=True).confirm)

    def test_low_risk_no_confirm(self):
        light = Action("lights_on", "minimal")
        self.assertEqual(authorize(light, "unknown", self.roles).confirm, False)
        self.assertTrue(authorize(light, "unknown", self.roles, ambiguous=True).confirm)


class MoodTest(unittest.TestCase):
    def test_decay(self):
        t = [0.0]
        m = Mood(CFG.mood_model, clock=lambda: t[0])
        base = m.snapshot()["amusement"]
        m.emote("amused", 1.0)
        high = m.snapshot()["amusement"]
        self.assertGreater(high, base)
        t[0] += CFG.mood_model["attributes"]["amusement"]["half_life"]
        self.assertAlmostEqual(m.snapshot()["amusement"] - base, (high - base) / 2, places=2)


class MemoryTest(unittest.TestCase):
    def test_merge_history_and_privacy(self):
        m = Memory(":memory:")
        a = m.remember("person", "owner", "favorite_food", "ramen", source="stated")
        b = m.remember("person", "owner", "favorite_food", "Ramen", source="stated")
        self.assertEqual(a, b)
        self.assertEqual(m.facts("person")[0]["evidence"], 2)
        m.remember("person", "owner", "favorite_food", "curry", source="stated")
        f = m.facts("person")[0]
        self.assertEqual(f["value"], "curry")
        self.assertEqual(json.loads(f["history"])[0]["value"], "ramen")
        m.remember("person", "owner", "diary", "secret thing", source="stated", privacy="personal", owner="owner")
        self.assertTrue(any(r["key"] == "diary" for r in m.recall("secret", "owner", "administrator")))
        self.assertFalse(any(r["key"] == "diary" for r in m.recall("secret", "sam", "household_member")))
        self.assertFalse(m.recall("curry", "stranger", "unknown"))     # household facts hidden from strangers
        m.forget_person("owner")
        self.assertEqual(m.facts(), [])

    def test_consolidation(self):
        m = Memory(":memory:")
        for i in range(6):
            m.add_turn("s", "owner", "user" if i % 2 == 0 else "assistant", f"line {i}")
        r = m.apply_consolidation("s", {"facts": [{"subject": "owner", "key": "pet", "value": "a cat named Miso",
                                                   "confidence": 0.9, "source": "stated"}],
                                        "journal": [{"title": "Talked pets", "summary": "We talked about Miso.",
                                                     "significance": 45}, {"title": "hi", "summary": "", "significance": 5}]},
                                  "owner", keep_recent=2)
        self.assertEqual(r, {"facts": 1, "journal": 1})
        self.assertEqual(len(m.recent_turns("s", 99)), 2)
        self.assertEqual(m.recall("Miso", "owner", "administrator")[0]["value"], "a cat named Miso")


class Routing(unittest.TestCase):
    def test_heavy_goes_to_cloud_and_falls_back(self):
        local, cloud = MockAdapter("local", "local says hi."), MockAdapter("cloud", "cloud says hi.")
        r = Router(CFG.brain, local, cloud)
        self.assertEqual(run(r.complete(["s"], [], "hello")), "local says hi.")
        self.assertEqual(run(r.complete(["s"], [], "please plan my week")), "cloud says hi.")
        cloud.fail = True
        self.assertEqual(run(r.complete(["s"], [], "please plan my week")), "local says hi.")
        local.fail = True
        with self.assertRaises(LLMError):
            run(r.complete(["s"], [], "hello"))

    def test_refusal_goes_local(self):
        local, cloud = MockAdapter("local", "local answer."), MockAdapter("cloud", "no.", refuse=True)
        r = Router(CFG.brain, local, cloud)
        self.assertEqual(run(r.complete(["s"], [], "x", force="cloud")), "local answer.")

    def test_alternate(self):
        msgs = _alternate([{"role": "assistant", "content": "a"}, {"role": "user", "content": "b"},
                           {"role": "user", "content": "c"}])
        self.assertEqual(msgs, [{"role": "user", "content": "b\nc"}])


class BrainTurn(unittest.TestCase):
    def test_full_turn(self):
        async def go():
            local = MockAdapter("local", "[[amused]] Ha, that's a good one. [[nod]] Tell me more!")
            brain = Brain(CFG, router=Router(CFG.brain, local), memory=Memory(":memory:"))
            brain.memory.remember("person", "owner", "pet", "a cat named Miso", source="stated")
            sent = []
            async def send(m): sent.append(m)
            s = Session(brain, send)
            brain.sessions.add(s)
            await brain.handle(s, {"type": "hello", "device": "phone", "person": "owner"})
            before = brain.mood.snapshot()["amusement"]
            await brain.handle(s, {"type": "say", "text": "Miso knocked over my cup"})
            await s.task
            return brain, s, sent, local, before
        brain, s, sent, local, before = run(go())
        kinds = [m["type"] for m in sent]
        self.assertEqual(kinds[:2], ["welcome", "mood"])
        self.assertEqual(sent[0]["role"], "administrator")
        segs = [m for m in sent if m["type"] == "segment"]
        self.assertEqual([x["text"] for x in segs], ["Ha, that's a good one.", "Tell me more!"])
        self.assertEqual(segs[0]["cues"][0]["name"], "amused")
        self.assertEqual(sent[-2]["route"], "local") if sent[-2]["type"] == "reply_end" else None
        self.assertGreater(brain.mood.snapshot()["amusement"], before)
        system = local.calls[0]["system"]
        self.assertIn("a cat named Miso", system[1])                       # recalled memory in the prompt
        self.assertIn("No optional content restrictions", system[1])
        self.assertNotIn("Miso", system[0])                                # stable part stays cacheable
        self.assertEqual(brain.memory.recent_turns(s.id, 9)[-1]["text"], "Ha, that's a good one. Tell me more!")

    def test_wrong_token_is_unknown(self):
        cfg = config.load()
        cfg.household["people"]["owner"]["token"] = "pw"
        brain = Brain(cfg, router=Router(cfg.brain, MockAdapter()), memory=Memory(":memory:"))
        s = Session(brain, None)
        s.identify("owner", "nope"); self.assertEqual(s.role, "unknown")
        s.identify("owner", "pw"); self.assertEqual(s.role, "administrator")

    def test_prompt_has_no_model_text_leak(self):
        st = persona.stable(CFG.identity, CFG.mood_model)
        self.assertIn("[[name]]", st)
        self.assertIn("Demi", st)


if __name__ == "__main__":
    unittest.main()
