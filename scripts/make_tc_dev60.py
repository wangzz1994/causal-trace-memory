"""tc_dev60: fixed 60-game TextCraft dev set from tc_train (never the test set), stratified by depth as close to the
test set's 24/28/8 as the train split allows (train has only 3 depth-4 games): 24 d2 + 33 d3 + 3 d4, seed 0;
the two few-shot games (tc:201, tc:497) are excluded. -> data/tc_dev60.json"""
import json
import random

FEWSHOT = {"tc:201", "tc:497"}
QUOTA = {2: 24, 3: 33, 4: 3}
train = [t for t in json.load(open("/workspace/data/tc_train.json")) if t["gamefile"] not in FEWSHOT]
test = {t["gamefile"] for t in json.load(open("/workspace/data/tc_tasks_60.json"))}
rng = random.Random(0)
dev = []
for d, k in QUOTA.items():
    pool = sorted((t for t in train if t["depth"] == d and t["gamefile"] not in test), key=lambda t: t["gamefile"])
    dev += rng.sample(pool, k)
dev.sort(key=lambda t: int(t["gamefile"].split(":")[1]))
json.dump(dev, open("/workspace/data/tc_dev60.json", "w"), indent=1)
print(len(dev), {d: sum(t["depth"] == d for t in dev) for d in QUOTA})
