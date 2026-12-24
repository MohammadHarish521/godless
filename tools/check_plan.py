"""Check the handoff data offline. No network or Studio calls."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]
folder = root / "episodes" / "04-no-clapper"
plan = json.loads((folder / "scenes.json").read_text())
draft = (folder / "shooting-draft.md").read_text()
scenes = plan["scenes"]


def check(valid, detail):
    if not valid:
        raise SystemExit(f"Invalid plan: {detail}")


check(len(scenes) == len({s["id"] for s in scenes}) == 8, "eight distinct scenes required")
total = 0
state = {}
for i, scene in enumerate(scenes, 1):
    name = scene["folder"]
    check(i == scene["number"] and name.startswith(f"{i:02} "), name)
    check(f"## {name}" in draft, name)
    check(all(ref in plan["cast_and_locations"] for ref in scene["refs"]), name)
    for key, value in scene["entry"].items():
        check(state.get(key, value) == value, f"{name} entry {key}")
    state.update(scene["exit"])
    t = 0
    for shot in scene["shots"]:
        check(shot["start"] == t < shot["end"], f"{name} near {t}")
        t = shot["end"]
        cue = f'**{shot["start"]}–{t}s** {shot["shot"]}'
        check(cue in draft, f"{name} text or timing at {t}s differs from Markdown")
    check(t == scene["seconds"] == 20, name)
    total += t
check(total == plan["source_seconds"], "duration")
print(f"Checked {len(scenes)} scenes, {sum(len(s['shots']) for s in scenes)} shots, {total} source seconds")
