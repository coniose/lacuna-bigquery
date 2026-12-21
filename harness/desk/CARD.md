# What goes on a card

Collection `cards`, one document per decision. The id is the piece and its version, such as `lamp-v1`.

| Field | What it holds |
|---|---|
| `title` | The piece, in the person's words |
| `status` | `pending`, `adjust`, `approved` or `rejected` |
| `version` | Number of this attempt |
| `created`, `judged` | ISO time with offset, taken from the system clock |
| `priority` | Number. Higher comes first |
| `media` | List of `{kind, url, caption}`. `kind` is `image`, `video` or `audio`. `url` is the `/_blob/...` address that `upload_asset` returned |
| `what` | One or two sentences on what this is |
| `look_at` | List: where the eye should go, with times |
| `weak` | List: what is weak, said by whoever built it. Never empty; if nothing is weak, nobody looked |
| `question` | The one decision being asked |
| `options`, `recommendation` | The choices and which one you would take |
| `files` | Paths of the full-quality files |
| `sha256` | The fingerprint that `harness/gates/video.py` printed for the exact file being judged |
| `replaced_by` | On an adjusted card, the id of the version that took its place. The old card then leaves the queue |
| `verdict` | After the vote: the person's words, short |

A card without `media` appears under "Quick decisions".

Collection `votes`, one document per vote: `card`, `vote` (`approved`, `adjust` or `rejected`), `words`, `at`.

## Rules

- **Never write a vote that was not given.** "Looks nice" is a comment. Ask whether it is a yes.
- **Approving is not publishing.** Publishing needs its own yes, for that piece.
- **One decision per card.** Two questions are two cards.
- **Nothing secret on a card.** Anyone you share the page with can read its data.

## Example (invented)

```json
{
  "title": "The lamp that notices you",
  "status": "pending",
  "version": 1,
  "created": "2030-01-05T14:20:00-03:00",
  "priority": 5,
  "media": [{"kind": "image", "url": "/_blob/ID", "caption": "One frame in every four"}],
  "what": "Three seconds. A desk lamp rests, dips and looks up at the viewer.",
  "look_at": ["The small dip before it looks up, around second 1", "The nod at the end"],
  "weak": ["The table is empty", "The nod may be too small to notice on a phone"],
  "question": "Does it feel like it noticed you?",
  "options": ["Yes, keep it", "Make the dip bigger", "Drop the idea"],
  "recommendation": "Make the dip bigger",
  "files": ["runs/lamp/frames"]
}
```
