"""Demi's memory, first version (design 03). One SQLite file in the data folder.

Covered so far:
  working memory   recent conversation turns per session (design §5)
  semantic/social  facts with namespace, subject, source, confidence and privacy; the same fact
                   mentioned again merges into one record instead of piling up (§10, §16), a
                   changed fact keeps its previous value as history (§17)
  developing self  facts in the "self" namespace (§3)
  daily journal    meaningful events with a significance score (§6, §13)
  consolidation    turns of a finished stretch of conversation are turned into facts and journal
                   entries by the language model, then the raw turns are dropped (§14)
  recall           full-text search over facts and the journal, filtered by who is asking (§18, §23)
  deletion         a person's personal memories and everything derived from them (§23)
Not yet: embeddings, episodic/procedural/environmental stores, weekly+ consolidation, storage
budget enforcement, personality snapshots. Identity is not here at all: it is a config file the
brain cannot write (§2).
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path

PRIVACY = ["public", "household", "project", "personal", "confidential", "administrator", "internal"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS turns (
  id INTEGER PRIMARY KEY, session TEXT, person TEXT, role TEXT, text TEXT, ts REAL,
  consolidated INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS facts (
  id INTEGER PRIMARY KEY, namespace TEXT, subject TEXT, key TEXT, value TEXT,
  confidence REAL, source TEXT, privacy TEXT, owner TEXT, evidence INTEGER DEFAULT 1,
  created REAL, updated REAL, history TEXT DEFAULT '[]',
  UNIQUE(namespace, subject, key));
CREATE TABLE IF NOT EXISTS journal (
  id INTEGER PRIMARY KEY, ts REAL, day TEXT, title TEXT, summary TEXT, significance INTEGER,
  kind TEXT, people TEXT, privacy TEXT, owner TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS facts_fts USING fts5(subject, key, value);
CREATE VIRTUAL TABLE IF NOT EXISTS journal_fts USING fts5(title, summary);
"""


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-zA-Z0-9]{3,}", text.lower())][:24]


class Memory:
    def __init__(self, path: Path | str):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.db.commit()

    # ------------------------------------------------------------ working memory
    def add_turn(self, session: str, person: str, role: str, text: str) -> None:
        self.db.execute("INSERT INTO turns(session, person, role, text, ts) VALUES (?,?,?,?,?)",
                        (session, person, role, text, time.time()))
        self.db.commit()

    def recent_turns(self, session: str, n: int) -> list[dict]:
        rows = self.db.execute("SELECT role, text, person FROM turns WHERE session=? ORDER BY id DESC LIMIT ?",
                               (session, n)).fetchall()
        return [dict(r) for r in reversed(rows)]

    def forget_session(self, session: str) -> None:
        self.db.execute("DELETE FROM turns WHERE session=?", (session,))
        self.db.commit()

    # ------------------------------------------------------------ facts
    def remember(self, namespace: str, subject: str, key: str, value: str, *, source: str,
                 confidence: float = 0.6, privacy: str = "household", owner: str | None = None) -> int:
        now = time.time()
        row = self.db.execute("SELECT * FROM facts WHERE namespace=? AND subject=? AND key=?",
                              (namespace, subject, key)).fetchone()
        if row is None:
            cur = self.db.execute(
                "INSERT INTO facts(namespace, subject, key, value, confidence, source, privacy, owner, created, updated)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (namespace, subject, key, value, confidence, source, privacy, owner, now, now))
            fid = cur.lastrowid
        elif row["value"].strip().lower() == value.strip().lower():
            # the same thing again: more evidence, not another record
            fid = row["id"]
            conf = min(0.99, max(row["confidence"], confidence) + 0.05)
            self.db.execute("UPDATE facts SET evidence=evidence+1, confidence=?, updated=? WHERE id=?", (conf, now, fid))
        else:
            # it changed: keep what it used to be, so she knows it was true once
            fid = row["id"]
            hist = json.loads(row["history"])[-9:] + [{"value": row["value"], "until": now, "source": row["source"]}]
            self.db.execute("UPDATE facts SET value=?, confidence=?, source=?, evidence=1, updated=?, history=?,"
                            " privacy=? WHERE id=?",
                            (value, confidence, source, now, json.dumps(hist), privacy, fid))
        self.db.execute("DELETE FROM facts_fts WHERE rowid=?", (fid,))
        self.db.execute("INSERT INTO facts_fts(rowid, subject, key, value) VALUES (?,?,?,?)", (fid, subject, key, value))
        self.db.commit()
        return fid

    def facts(self, namespace: str | None = None, subject: str | None = None) -> list[dict]:
        q, a = "SELECT * FROM facts WHERE 1=1", []
        if namespace: q += " AND namespace=?"; a.append(namespace)
        if subject: q += " AND subject=?"; a.append(subject)
        return [dict(r) for r in self.db.execute(q + " ORDER BY updated DESC", a)]

    # ------------------------------------------------------------ journal
    def journal_add(self, title: str, summary: str, significance: int, *, kind: str = "event",
                    people: list[str] | None = None, privacy: str = "household", owner: str | None = None,
                    ts: float | None = None) -> int:
        ts = ts or time.time()
        day = time.strftime("%Y-%m-%d", time.localtime(ts))
        cur = self.db.execute("INSERT INTO journal(ts, day, title, summary, significance, kind, people, privacy, owner)"
                              " VALUES (?,?,?,?,?,?,?,?,?)",
                              (ts, day, title, summary, int(significance), kind, json.dumps(people or []), privacy, owner))
        self.db.execute("INSERT INTO journal_fts(rowid, title, summary) VALUES (?,?,?)", (cur.lastrowid, title, summary))
        self.db.commit()
        return cur.lastrowid

    # ------------------------------------------------------------ recall
    def _visible(self, privacy: str, owner: str | None, person: str, role: str) -> bool:
        if privacy == "public" or privacy == "internal":
            return True
        if privacy in ("household", "project"):
            return role in ("administrator", "household_member", "restricted_member")
        if privacy == "personal":
            return owner == person
        if privacy == "administrator":
            return role == "administrator"
        return False          # confidential: never recalled automatically

    def recall(self, query: str, person: str, role: str, limit: int = 8) -> list[dict]:
        words = _words(query)
        out: list[dict] = []
        if words:
            match = " OR ".join(f'"{w}"' for w in words)
            for r in self.db.execute("SELECT f.*, bm25(facts_fts) AS score FROM facts_fts JOIN facts f ON f.id=facts_fts.rowid"
                                     " WHERE facts_fts MATCH ? ORDER BY score LIMIT ?", (match, limit * 3)):
                if self._visible(r["privacy"], r["owner"], person, role):
                    out.append({"type": "fact", **dict(r)})
            for r in self.db.execute("SELECT j.*, bm25(journal_fts) AS score FROM journal_fts JOIN journal j ON j.id=journal_fts.rowid"
                                     " WHERE journal_fts MATCH ? ORDER BY score LIMIT ?", (match, limit * 2)):
                if self._visible(r["privacy"], r["owner"], person, role):
                    out.append({"type": "journal", **dict(r)})
        # what she knows about the person she's talking to is always relevant
        for r in self.db.execute("SELECT * FROM facts WHERE namespace='person' AND subject=? ORDER BY confidence DESC LIMIT 6", (person,)):
            if self._visible(r["privacy"], r["owner"], person, role) and all(o.get("id") != r["id"] or o["type"] != "fact" for o in out):
                out.append({"type": "fact", **dict(r)})
        out.sort(key=lambda x: x.get("score", 0))
        return out[:limit]

    # ------------------------------------------------------------ deletion (design §23)
    def forget_person(self, person: str) -> int:
        ids = [r[0] for r in self.db.execute("SELECT id FROM facts WHERE owner=? OR (namespace='person' AND subject=?)", (person, person))]
        for i in ids:
            self.db.execute("DELETE FROM facts_fts WHERE rowid=?", (i,))
        self.db.execute("DELETE FROM facts WHERE owner=? OR (namespace='person' AND subject=?)", (person, person))
        jids = [r[0] for r in self.db.execute("SELECT id FROM journal WHERE owner=?", (person,))]
        for i in jids:
            self.db.execute("DELETE FROM journal_fts WHERE rowid=?", (i,))
        self.db.execute("DELETE FROM journal WHERE owner=?", (person,))
        self.db.execute("DELETE FROM turns WHERE person=?", (person,))
        self.db.commit()
        return len(ids) + len(jids)

    # ------------------------------------------------------------ consolidation (design §14)
    def unconsolidated(self, session: str) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM turns WHERE session=? AND consolidated=0 ORDER BY id", (session,))]

    def apply_consolidation(self, session: str, result: dict, person: str, keep_recent: int) -> dict:
        """Store what the model extracted, then drop the raw turns (keeping the last few)."""
        n_f = n_j = 0
        for f in result.get("facts", []):
            try:
                ns = f.get("namespace", "person")
                if ns not in ("person", "household", "self", "real") and not ns.startswith(("project:", "fiction:")):
                    ns = "person"
                privacy = f.get("privacy", "household")
                if privacy not in PRIVACY:
                    privacy = "household"
                self.remember(ns, str(f["subject"])[:80], str(f["key"])[:80], str(f["value"])[:400],
                              source=f.get("source", "conversation"), confidence=float(f.get("confidence", 0.6)),
                              privacy=privacy, owner=person if privacy == "personal" else None)
                n_f += 1
            except (KeyError, TypeError, ValueError):
                continue
        for j in result.get("journal", []):
            try:
                sig = int(j.get("significance", 0))
                if sig < 20:                       # routine: not worth a journal line (design §13)
                    continue
                privacy = j.get("privacy", "household")
                self.journal_add(str(j["title"])[:120], str(j["summary"])[:800], sig, kind=j.get("kind", "event"),
                                 people=[person], privacy=privacy if privacy in PRIVACY else "household",
                                 owner=person if privacy == "personal" else None)
                n_j += 1
            except (KeyError, TypeError, ValueError):
                continue
        ids = [r["id"] for r in self.unconsolidated(session)]
        self.db.execute(f"UPDATE turns SET consolidated=1 WHERE id IN ({','.join('?' * len(ids))})", ids) if ids else None
        # raw turns go once consolidated, except the most recent ones (still working memory)
        self.db.execute("DELETE FROM turns WHERE session=? AND consolidated=1 AND id NOT IN"
                        " (SELECT id FROM turns WHERE session=? ORDER BY id DESC LIMIT ?)", (session, session, keep_recent))
        self.db.commit()
        return {"facts": n_f, "journal": n_j}


CONSOLIDATE_PROMPT = """You are Demi's memory consolidation. Below is a stretch of conversation between Demi and {person}.
Extract only what is worth remembering later. Reply with JSON only, no prose:
{{"facts": [{{"namespace": "person|household|self|real|project:<name>|fiction:<name>", "subject": "who or what it is about",
  "key": "short attribute, e.g. favorite_food", "value": "the fact", "confidence": 0.0-1.0,
  "source": "stated|demonstrated|reported_by_other|inferred", "privacy": "public|household|personal|confidential"}}],
 "journal": [{{"title": "short", "summary": "1-3 sentences from Demi's perspective", "significance": 0-100,
  "kind": "event|project|social|learning|self"}}]}}
Rules: confidence high only when stated outright; an inference is low. Fiction and hypotheticals go in a fiction: or
project: namespace, never as real facts. Things said privately are personal. "self" holds what Demi learned about her own
interests or habits, not her identity. Skip small talk. Significance: routine 20-39, meaningful 40-64, important 65-84,
major 85+. If nothing is worth keeping, return {{"facts": [], "journal": []}}.

Conversation:
{transcript}"""


def parse_json_reply(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return {}
