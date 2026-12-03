# Demi's brain

The part of Demi that thinks. It runs on the home PC. Every avatar (the page on the PC, a phone,
a tablet) connects to it, so there is one Demi with one mood and one memory, whichever screen
you talk to.

What works now:

- **Conversation.** A local model through Ollama for everyday talk, Claude in the cloud for
  heavier requests (planning, research, code, long analysis). If one is down, the other
  answers. Her replies stream sentence by sentence, so she starts talking before the whole
  answer is written.
- **Expression.** She tags her own replies with emotions, gestures and sounds (`[[amused]]`,
  `[[nod]]`, `[[sigh]]`). The brain strips the tags from the spoken text and sends them as cues,
  so her face and pose change with the sentence they belong to.
- **Mood.** Nine attributes that drift back to her baseline (`shared/mood.json`, shared with the
  avatar). What she expresses and what happens to her move them, and they color the next reply.
- **Memory, first version.** Conversation turns, facts about people and the household (repeated
  facts merge, changed facts keep their history), a journal of meaningful events, privacy per
  item, and search. After a stretch of conversation the local model digests the turns into facts
  and journal entries, and the raw turns are dropped.
- **Content settings** per person (design 01): presets, per-person overrides, child, guest and
  public overlays that only tighten. The owner's default has no optional restrictions.
- **Permissions** (design 04): roles and action sensitivity tiers, with confirmation and
  verification rules. No device actions use them yet; that comes with Home Assistant.

Not yet: voice in and out (the avatar uses the device's voice), Home Assistant, recognizing who
is speaking, and the rest of the memory design (embeddings, weekly consolidation, storage budget).

## Setup on the PC

1. Install Python 3.11 or newer, then from this folder run `pip install -r requirements.txt`.
2. **Local model.** Install [Ollama](https://ollama.com) and pull a model that fits your
   graphics card's memory (VRAM). Set it as `model` under `[local]` in `config/brain.toml`.

   | VRAM | Model |
   | --- | --- |
   | 8 GB | `qwen3:8b` |
   | 12–16 GB | `qwen3:14b` (the default) |
   | 24 GB | `qwen3:32b` |

   Then run `ollama pull qwen3:14b`. Uncensored community fine-tunes exist if the stock model
   holds back where your content settings say it shouldn't.
3. **Cloud model (optional).** Sign in once with `ant auth login` (a Claude Console account,
   separate from claude.ai). An API key in `ANTHROPIC_API_KEY` works too. If Claude Code on that
   PC warns that its own `/login` is expiring or has ended, run `/login` first, or Claude Code can
   switch to this sign-in without asking and bill that Console account. Without either, the
   brain runs local-only. Set `enabled = false` under `[cloud]` to keep everything on the PC.
4. Edit `config/household.toml`: put your name under `[people.owner]` and add the other people
   in the house. Give the owner a `token` (passphrase) if anyone else is on your network.
5. Start it: `python -m demi_brain`. To try the connection without any model,
   use `python -m demi_brain --mock`.
6. On the avatar page, open **Talk**, enter `ws://<the PC's address>:8765` and your name from
   `household.toml` (for example `owner`), then press **Connect**.

### Connecting from the GitHub Pages site

The public site is served over https, and browsers won't let an https page open a plain `ws://`
connection. Until the brain has a certificate, use one of these:

- On the PC, open the page from a local copy, for example `python -m http.server` in the repo
  folder and then `http://localhost:8000`. The camera works on localhost.
- Put the brain behind an https tunnel or a reverse proxy with a certificate, and use `wss://`.

Serving the page and the brain together over https on the home network is the plan for phones.

## Configuration (`config/`)

| File | What |
| --- | --- |
| `identity.toml` | Who she is: identity, character, traits, starting tastes. The brain reads it and never writes it; changing it changes her (design 03 §2). |
| `content.toml` | Content settings, their levels, the presets (`default`, `relaxed`, `family`) and the overlays (`child`, `guest`, `public`). |
| `household.toml` | People, their role (what they may make her do) and preset (what she may say with them), plus the role caps. |
| `brain.toml` | Models, routing, server address, memory sizes. |

Her memory is `data/memory.sqlite3`. It isn't committed. Delete it to start her memory over;
her identity is unaffected.

## Notes on the cloud model

- Claude's own usage policies apply to replies that come from the cloud, whatever the content
  settings say. When the cloud model declines, the brain asks the local model instead
  (`local_on_refusal`). To check for a refusal, cloud replies are held until they finish, so
  heavy requests start speaking a little later. Local replies stream right away.
- The cloud request asks the API to answer with a fallback model if the main model is overloaded
  or unavailable (the `fallbacks` option).
- The stable part of her prompt (identity, character, how to express herself) is cached, so
  repeated turns cost less. Memories, mood and settings go in a second part that changes every turn.
- Effort is `low` for everyday turns sent to the cloud and `high` for heavy ones (`brain.toml`).

## Protocol

JSON over a WebSocket, one object per message.

| Direction | Message |
| --- | --- |
| device → brain | `hello {device, person, token?}`, `say {text}`, `interrupted {}`, `event {name}` |
| brain → device | `welcome {person, name, role, routes}`, `mood {values}`, `reply_start {}`, `segment {text, cues}`, `reply_end {route, interrupted}`, `notice`/`error {message}` |

A cue is `{kind: "emotion", name, intensity}`, `{kind: "gesture", name}` or
`{kind: "vocal", name}`. The names are the ones in `shared/mood.json`.

**Who's talking is not verified yet.** A device says who it is; a matching `token` is the only
check. Content settings follow that claim. Actions that matter will need real verification
(design 04 §14), and `permissions.py` already refuses high-sensitivity actions without it.

## Tests

`python -m unittest discover -s tests -v` (they use a stand-in model; no Ollama or key needed).

| Module | What |
| --- | --- |
| `demi_brain/server.py` | Sessions, the protocol, one conversational turn, consolidation |
| `demi_brain/llm.py` | Ollama, Claude and stand-in adapters; the router |
| `demi_brain/persona.py` | Builds her system prompt |
| `demi_brain/cues.py` | Splits the streamed reply into sentences with their cues |
| `demi_brain/memory.py` | The SQLite memory |
| `demi_brain/mood.py` | Mood (same model as the avatar) |
| `demi_brain/content.py` | Content settings resolution |
| `demi_brain/permissions.py` | What a role may do and when to confirm or verify |
