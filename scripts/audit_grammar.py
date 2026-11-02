"""Compare ReAct few-shot action/feedback templates with ALFWorld 0.4.2's alfred.twl2."""
import json
import re
from collections import Counter, defaultdict

PROMPTS = "/workspace/configs/react_prompts/alfworld_3prompts.json"
GRAMMAR = "/workspace/data/alfworld/logic/alfred.twl2"

E = r"[a-z]+ \d+"
NORMALIZE = [  # (verb template, regex over a few-shot action line)
    ("go to {r}", rf"^go to {E}$"),
    ("open {r}", rf"^open {E}$"),
    ("close {r}", rf"^close {E}$"),
    ("take {o} from {r}", rf"^take {E} from {E}$"),
    ("put {o} in/on {r}", rf"^put {E} in/on {E}$"),
    ("heat {o} with {r}", rf"^heat {E} with {E}$"),
    ("cool {o} with {r}", rf"^cool {E} with {E}$"),
    ("clean {o} with {r}", rf"^clean {E} with {E}$"),
    ("use {o}", rf"^use {E}$"),
    ("examine {o}", rf"^examine {E}$"),
    ("look", r"^look$"),
    ("inventory", r"^inventory$"),
]

prompts = json.load(open(PROMPTS))
actions = Counter()
feedback = defaultdict(Counter)
unmatched = Counter()
for key, text in prompts.items():
    lines = text.strip().splitlines()
    for i, line in enumerate(lines):
        if not line.startswith("> ") or line.startswith("> think:"):
            continue
        act = line[2:].strip()
        tmpl = next((t for t, rx in NORMALIZE if re.match(rx, act)), None)
        if tmpl is None:
            unmatched[act] += 1
            continue
        actions[tmpl] += 1
        if i + 1 < len(lines):
            fb = re.sub(rf"\b{E}\b", "<X>", lines[i + 1].strip())
            feedback[tmpl][fb[:70]] += 1

grammar = open(GRAMMAR).read()
g_templates = sorted(set(re.findall(r'template :: "([^"]+)"', grammar)))

print("=== ALFWorld 0.4.2 command templates ===")
for t in g_templates:
    print("  ", t)
print("\n=== few-shot action templates (count) ===")
for t, n in actions.most_common():
    print(f"  {n:4d}  {t}")
print("unmatched few-shot actions:", dict(unmatched) or "none")
print("\n=== few-shot feedback per template (top 2) ===")
for t in actions:
    print(f"  {t}:")
    for fb, n in feedback[t].most_common(2):
        print(f"      {n:3d}  {fb}")
