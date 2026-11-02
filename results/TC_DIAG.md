# TextCraft diagnosis: tc60_ctm512 vs tc60_sw512 (Qwen2.5-7B, K=3, greedy)

CPU-only replay of the logged trajectories (scripts/tc_diag.py); renders reconstructed with the same memory classes and tokenizer, budget 512.

| run | SR | SR@1 / @2 / @3 | won at attempt 1 / 2 / 3 |
|---|---|---|---|
| full | 21.7 | 18.3 / 18.3 / 21.7 | 11 / 0 / 2 |
| ctm512 | 35.0 | 31.7 / 35.0 / 35.0 | 19 / 2 / 0 |
| sw512 | 30.0 | 20.0 / 21.7 / 30.0 | 12 / 1 / 5 |

## 1. ctm512: the 39 games still lost after attempt 3

Class (see the docstring of scripts/tc_diag.py): **unused** 18, **no_knowledge** 18, **truncated** 3

- Attempt-2/3 failed commands: 1298; of these 684 (53%) had already failed in an earlier attempt — 283 while their ledger line was rendered, 401 while it was not.
- Ledger trimmed by the budget at 94% of attempt-2/3 steps on average (some line of the full ledger not rendered).
- Failed commands naming an item absent from the game's crafting commands (wrong spelling/plural/underscore, or an item from real Minecraft not listed): 628 of 2140 in the lost ctm games; in the won ctm games 24 of 219.
- Failure type in the lost games: not_obtainable 16, success-loop 11, missing_ingredients 9, wrong_recipe 3

| game | depth | task | blocker | ledger knew after T1 | blocker shown T2-3 | repeats shown / hidden | trimmed | class | failure type |
|---|---|---|---|---|---|---|---|---|---|
| tc:149 | 2 | craft nether brick slab | nether bricks | must_craft+failure | 100% | 3 / 1 | 100% | unused | missing_ingredients x22 |
| tc:182 | 2 | craft beehive | acacia planks | — | 0% | 2 / 4 | 98% | no_knowledge | wrong_recipe x20 |
| tc:199 | 2 | craft white concrete powder | white dye | must_craft+failure | 100% | 7 / 2 | 78% | unused | success-loop ('get 1 bone' x51) |
| tc:206 | 2 | craft leather helmet | leather helmet | failure | 100% | 6 / 0 | 0% | unused | success-loop ('get 1 rabbit hide' x74) |
| tc:215 | 2 | craft dark oak sign | dark oak planks | must_craft+failure | 100% | 8 / 4 | 100% | unused | wrong_recipe x29 |
| tc:258 | 2 | craft warped pressure plate | warped pressure plate | failure | 100% | 21 / 6 | 100% | unused | wrong_recipe x22 |
| tc:271 | 2 | craft anvil | anvil | — | 100% | 2 / 1 | 90% | no_knowledge | success-loop ('get 9 iron ingot' x41) |
| tc:327 | 2 | craft pink stained glass pane | pink dye | — | 30% | 8 / 0 | 50% | no_knowledge | missing_ingredients x67 |
| tc:375 | 2 | craft spruce fence | stick | failure | 100% | 6 / 6 | 100% | unused | not_obtainable x29 |
| tc:403 | 2 | craft soul torch | acacia planks | failure | 100% | 6 / 3 | 100% | unused | missing_ingredients x17 |
| tc:424 | 3 | craft yellow banner | yellow banner | failure | 0% | 0 / 38 | 100% | truncated | success-loop ('get 1 sunflower' x41) |
| tc:432 | 3 | craft magenta carpet | bone meal | — | 0% | 0 / 21 | 100% | no_knowledge | missing_ingredients x36 |
| tc:439 | 3 | craft magenta bed | acacia planks | — | 67% | 18 / 7 | 100% | no_knowledge | not_obtainable x70 |
| tc:447 | 3 | craft lime bed | acacia planks | — | 0% | 7 / 3 | 100% | no_knowledge | not_obtainable x41 |
| tc:450 | 3 | craft dark prismarine stairs | black dye | — | 0% | 5 / 3 | 100% | no_knowledge | success-loop ('get 1 prismarine shard' x71) |
| tc:453 | 3 | craft polished granite | polished granite | — | 100% | 2 / 1 | 50% | no_knowledge | missing_ingredients x12 |
| tc:457 | 3 | craft warped fungus on a stick | stick | must_craft+failure | 100% | 1 / 16 | 100% | unused | missing_ingredients x42 |
| tc:463 | 3 | craft brown bed | brown dye | must_craft+failure | 100% | 26 / 15 | 100% | unused | not_obtainable x81 |
| tc:465 | 3 | craft chiseled red sandstone | red sandstone slab | failure | 12% | 17 / 4 | 100% | truncated | not_obtainable x39 |
| tc:469 | 3 | craft repeater | redstone torch | must_craft+failure | 100% | 0 / 8 | 100% | unused | not_obtainable x28 |
| tc:477 | 3 | craft yellow carpet | yellow wool | — | 0% | 5 / 7 | 100% | no_knowledge | not_obtainable x44 |
| tc:482 | 3 | craft activator rail | acacia planks | — | 0% | 2 / 0 | 100% | no_knowledge | success-loop ('get 1 oak log' x71) |
| tc:485 | 3 | craft granite slab | granite | must_craft+failure | 100% | 13 / 11 | 100% | unused | missing_ingredients x27 |
| tc:489 | 3 | craft green bed | acacia planks | — | 0% | 30 / 2 | 100% | no_knowledge | success-loop ('get 4 string' x36) |
| tc:494 | 3 | craft gray terracotta | gray dye | failure | 50% | 0 / 30 | 100% | unused | missing_ingredients x37 |
| tc:501 | 3 | craft cyan carpet | blue dye | — | 0% | 9 / 5 | 100% | no_knowledge | success-loop ('get 4 string' x37) |
| tc:502 | 3 | craft mossy stone brick wall | mossy stone bricks | must_craft+failure | 100% | 2 / 6 | 100% | unused | not_obtainable x23 |
| tc:507 | 3 | craft orange bed | acacia planks | — | 0% | 0 / 19 | 100% | no_knowledge | not_obtainable x43 |
| tc:514 | 3 | craft magma block | magma block | failure | 100% | 31 / 4 | 100% | unused | not_obtainable x51 |
| tc:515 | 3 | craft magenta banner | purple dye | must_craft+failure | 100% | 0 / 3 | 100% | unused | success-loop ('get 1 pink tulip' x71) |
| tc:517 | 3 | craft painting | black dye | — | 0% | 1 / 16 | 100% | no_knowledge | not_obtainable x27 |
| tc:533 | 4 | craft lime banner | acacia planks | — | 0% | 18 / 33 | 100% | no_knowledge | not_obtainable x78 |
| tc:534 | 4 | craft gray banner | bone meal | — | 0% | 0 / 18 | 100% | no_knowledge | not_obtainable x68 |
| tc:536 | 4 | craft polished andesite slab | andesite | failure | 100% | 4 / 23 | 100% | unused | not_obtainable x27 |
| tc:538 | 4 | craft purple banner | purple banner | failure | 8% | 0 / 25 | 100% | truncated | not_obtainable x48 |
| tc:539 | 4 | craft polished andesite stairs | polished andesite | failure | 96% | 3 / 16 | 100% | unused | not_obtainable x39 |
| tc:540 | 4 | craft hopper minecart | acacia planks | — | 0% | 2 / 7 | 100% | no_knowledge | missing_ingredients x18 |
| tc:542 | 4 | craft lectern | acacia planks | — | 0% | 1 / 25 | 100% | no_knowledge | success-loop ('get 1 oak log' x49) |
| tc:543 | 4 | craft lodestone | stone bricks | must_craft+failure | 100% | 17 / 8 | 100% | unused | success-loop ('get 4 stone' x53) |

What-if (offline, ledger text only): the whole ledger fits the 230-token cap at 5% of attempt-2/3 steps of the lost games as rendered now, and at 43% with compact failure lines (short cause, no '-> tried').

Ledger at the end of the episode, examples:

tc:149 (craft nether brick slab, class unused, blocker nether bricks):
```
[Causal trace]
Knowledge:
- nether bricks: cannot be fetched, must be crafted (verified T1)
Fetchable with get (verified): nether wart, nether brick
Failures:
- 'get 3 nether bricks' failed x1 (cannot be fetched; it must be crafted) -> tried 'craft 6 nether bricks using 4 nether brick'
- 'craft 6 nether brick using 4 nether brick' failed x1 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -> tried 'craft 1 red nether bricks using 2 nether wart, 2 nether bric'
- 'craft 1 red nether bricks using 2 nether wart, 2 nether brick' failed x1 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -> tried 'craft 6 nether bricks using 4 nether brick'
- 'craft 6 nether bricks using 4 nether brick' failed x16 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -> tried 'get 2 nether wart'
- 'craft 6 nether brick using 4 nether brick, 2 nether brick' failed x2 (ingredients/counts do not match a crafting command) -> tried 'get 2 nether brick'
- 'craft 1 nether brick using 2 nether wart, 2 nether brick' failed x5 (ingredients/counts do not match a crafting command) -> tried 'get 2 nether wart'
- 'get 6 nether bricks' failed x3 (cannot be fetched; it must be crafted) -> tried 'get 2 nether wart'
- 'craft 4 nether brick stairs using 6 nether bricks' failed x3 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -
```

tc:199 (craft white concrete powder, class unused, blocker white dye):
```
[Causal trace]
Knowledge:
- white dye: cannot be fetched, must be crafted (verified T1)
- bonemeal: cannot be fetched, must be crafted (verified T1)
Fetchable with get (verified): bone, lily_of_the_valley
Failures:
- 'get 1 white dye' failed x1 (cannot be fetched; it must be crafted) -> tried 'get 1 bone'
- 'craft 1 white dye using 1 bone meal' failed x2 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -> tried 'get 1 bonemeal'
- 'craft 1 white dye using 1 lily_of_the_valley' failed x1 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -> tried 'get 1 lily_of_the_valley'
- 'get 1 bonemeal' failed x9 (cannot be fetched; it must be crafted) -> tried 'craft 1 bonemeal using 1 bone'
- 'craft 1 white dye using 1 lily_of_the_valley, 1 bone' failed x2 (ingredients/counts do not match a crafting command) -> tried 'craft 1 bonemeal using 1 bone'
- 'craft 1 bonemeal using 1 bone' failed x7 (ingredients/counts do not match a crafting command) -> tried 'get 1 lily_of_the_valley'
Trial outcomes:
- T1 failed (30 steps): crafted nothing crafted; white concrete powder never crafted; last failure 'get 1 bonemeal' (cannot be fetched; it must be crafted)
- T2 failed (30 steps): crafted nothing crafted; white concrete powder never crafted; last failure 'craft 1 bonemeal using 1 bone' (ingredients/counts do not match a crafting command)
```

tc:182 (craft beehive, class no_knowledge, blocker acacia planks):
```
[Causal trace]
Knowledge:
- planks: cannot be fetched, must be crafted (verified T1)
- recipe that worked: 'craft 1 honeycomb block using 4 honeycomb' (T3)
Fetchable with get (verified): oak log, dark oak log, honeycomb, birch log, dark oak logs
Failures:
- 'get 6 planks' failed x1 (cannot be fetched; it must be crafted) -> tried 'craft 4 oak planks using 1 oak logs'
- 'craft 4 oak planks using 1 oak logs' failed x3 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -> tried 'get 1 oak log'
- 'get 4 dark oak planks using 1 dark oak log' failed x1 (cannot be fetched; it must be crafted) -> tried 'get 1 birch log'
- 'get 4 birch planks using 1 birch log' failed x9 (cannot be fetched; it must be crafted) -> tried 'get 1 birch log'
- 'craft 4 dark oak planks using 3 dark oak logs' failed x1 (ingredients/counts do not match a crafting command) -> tried 'get 1 oak log'
- 'craft 4 oak planks using 1 oak log' failed x12 (ingredients/counts do not match a crafting command) -> tried 'get 1 oak log'
- 'get 4 oak planks using 1 oak log' failed x3 (cannot be fetched; it must be crafted) -> tried 'get 1 birch log'
- 'craft 4 birch planks using 1 birch log' failed x5 (ingredients/counts do not match a crafting command) -> tried 'get 1 dark oak log'
- 'craft 4 dark oak planks using 1 dark oak log' failed x6 (ingredients/counts do not match a crafting command) -> tried 'get 4 honeycomb'
Trial outcomes:
- T1 failed (30 steps): crafted nothing craf
```

tc:271 (craft anvil, class no_knowledge, blocker anvil):
```
[Causal trace]
Knowledge:
- iron block: cannot be fetched, must be crafted (verified T3)
- recipe that worked: 'craft 1 iron block using 9 iron ingot' (T2)
Fetchable with get (verified): iron ingot
Failures:
- 'craft 1 iron block using 9 iron ingot' failed x1 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -> tried 'get 9 iron ingot'
- 'craft 2 iron block using 18 iron ingot' failed x1 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -> tried 'get 9 iron ingot'
- 'craft 2 iron block using 9 iron ingot, 9 iron ingot' failed x1 (ingredients/counts do not match a crafting command) -> tried 'get 9 iron ingot'
- 'craft 1 anvil using 3 iron block, 4 iron ingot' failed x5 (ingredients missing from the inventory (or a generic ingredient not written as a specific kind)) -> tried 'get 9 iron ingot'
- 'craft 3 iron block using 27 iron ingot' failed x3 (ingredients/counts do not match a crafting command) -> tried 'get 3 iron ingot'
- 'get 3 iron block' failed x4 (cannot be fetched; it must be crafted) -> tried 'get 3 iron block using 9 iron ingot'
- 'get 3 iron block using 9 iron ingot' failed x1 (cannot be fetched; it must be crafted) -> tried 'craft 1 iron block using 9 iron ingot'
Trial outcomes:
- T1 failed (30 steps): crafted nothing crafted; anvil never crafted; last failure 'craft 3 iron block using 27 iron ingot' (ingredients/counts do not match a crafting command)
- T2 failed (30 s
```

## 2. sw512: the 5 games won at attempt 3

| game | depth | task | T1 top failure | T1/T2 crafted | T3 crafted | T3 failures | window at T3 start still shows T1's top failing command | ctm512 | full |
|---|---|---|---|---|---|---|---|---|---|
| tc:224 | 2 | craft green wool | ('get 1 white wool', 27) | [] / [] | ['white wool', 'green wool'] | 0 | True (502 tok) | won@1 | lost |
| tc:279 | 2 | craft warped button | ('get 1 stick', 17) | ['warped planks'] / ['warped planks', 'stick'] | ['warped planks', 'warped button'] | 10 | True (499 tok) | won@1 | lost |
| tc:336 | 2 | craft dark oak boat | ('get 5 dark oak planks', 1) | ['dark oak planks', 'dark oak planks'] / ['dark oak planks'] | ['dark oak planks', 'dark oak planks', 'dark oak planks', 'dark oak boat'] | 4 | True (495 tok) | won@1 | lost |
| tc:375 | 2 | craft spruce fence | ('get 2 spruce planks using 1 spruce logs', 9) | ['spruce planks', 'spruce planks'] / ['spruce planks', 'spruce planks', 'spruce planks'] | ['spruce planks', 'spruce planks', 'stick', 'spruce fence'] | 16 | False (506 tok) | lost | lost |
| tc:395 | 2 | craft stone brick slab | ('craft 4 stone brick using 4 stone', 26) | [] / [] | ['stone_bricks', 'stone_brick_slab'] | 17 | True (504 tok) | won@1 | lost |

First actions of attempt 1 vs attempt 3:
- tc:224 T1 ['get 1 white wool', 'get 4 string', 'get 1 green dye', 'craft 1 green wool using 1 green dye, 1 white wool'] → T3 ['get 4 string', 'get 4 string', 'get 4 string', 'get 4 string']
- tc:279 T1 ['get 1 warped stems', 'craft 4 warped planks using 1 warped stems', 'get 1 stick', 'get 2 warped planks'] → T3 ['get 1 warped stems', 'craft 4 warped planks using 1 warped stems', 'get 4 warped planks using 1 warped stems', 'get 4 warped planks using 1 warped stems']
- tc:336 T1 ['get 5 dark oak planks', 'get 1 dark oak logs', 'craft 4 dark oak planks using 1 dark oak logs', 'get 1 dark oak logs'] → T3 ['get 1 dark oak logs', 'get 1 dark oak logs', 'get 1 dark oak logs', 'craft 4 dark oak planks using 1 dark oak logs']
- tc:375 T1 ['get 4 spruce planks', 'get 1 spruce logs', 'craft 4 spruce planks using 1 spruce logs', 'get 2 stick'] → T3 ['get 4 stick using 2 spruce planks', 'get 4 stick using 2 spruce planks', 'get 2 spruce planks', 'get 2 spruce logs']
- tc:395 T1 ['get 3 stone bricks', 'get 4 stone', 'craft 4 stone brick using 4 stone', 'craft 4 stone brick using 4 stone'] → T3 ['get 4 stone_bricks', 'get 4 stone', 'get 4 stone_bricks', 'get 4 stone_bricks']

## 3. ctm512 vs sw512 disagreements (15 games; ctm-only 9, sw-only 6)

| game | depth | task | ctm512 | sw512 | loser's blocker | loser's failure type |
|---|---|---|---|---|---|---|
| tc:154 | 2 | craft diamond hoe | won@1 | lost | acacia planks | not_obtainable x57 |
| tc:182 | 2 | craft beehive | lost | won@1 | acacia planks | wrong_recipe x20 |
| tc:187 | 2 | craft shield | won@1 | lost | acacia planks | not_obtainable x47 |
| tc:194 | 2 | craft diorite wall | won@2 | lost | diorite wall | success-loop ('get 2 cobblestone' x45) |
| tc:199 | 2 | craft white concrete powder | lost | won@1 | white dye | success-loop ('get 1 bone' x51) |
| tc:226 | 2 | craft fire charge | won@1 | lost | fire charge | success-loop ('get 1 blaze rod' x37) |
| tc:260 | 2 | craft birch pressure plate | won@1 | lost | birch pressure plate | not_obtainable x47 |
| tc:271 | 2 | craft anvil | lost | won@1 | anvil | success-loop ('get 9 iron ingot' x41) |
| tc:327 | 2 | craft pink stained glass pane | lost | won@1 | pink dye | missing_ingredients x67 |
| tc:375 | 2 | craft spruce fence | lost | won@3 | stick | not_obtainable x29 |
| tc:440 | 3 | craft gray stained glass | won@1 | lost | gray dye | not_obtainable x73 |
| tc:465 | 3 | craft chiseled red sandstone | lost | won@1 | red sandstone slab | not_obtainable x39 |
| tc:467 | 3 | craft gray wool | won@1 | lost | black dye | not_obtainable x74 |
| tc:490 | 3 | craft dark prismarine slab | won@2 | lost | black dye | bad_format x57 |
| tc:519 | 3 | craft gray stained glass pane | won@1 | lost | gray stained glass | success-loop ('get 1 lily_of_the_valley' x31) |

| depth | n | ctm512 SR | sw512 SR |
|---|---|---|---|
| 2 | 24 | 58.3 | 58.3 |
| 3 | 28 | 25.0 | 14.3 |
| 4 | 8 | 0.0 | 0.0 |

Replay check: 0 steps whose reconstructed render length differs from the logged mem_tokens.

## 4. Low-cost improvement proposals (not run; for the user to decide)

ALFWorld ablation (results/ROUND3_SUMMARY.md, mt140, vs ctm512 79.3%): no_failures 67.1% (−12.2 pp, +5/−22,
p=0.002); no_sightings 82.1% (+10/−6, p=0.45); no_outcomes and no_searched 77.1% (n.s.). The failure section is
the ingredient that matters, and a shorter ledger is not worse. On TextCraft the failure section is what overflows
the 45% ledger cap (≈230 tokens): each line carries a long cause text and a '-> tried' tail, and trimming drops the
**oldest** failures first — exactly the attempt-1 knowledge a later attempt needs (see section 1: the what-if line and
the shown/hidden split of repeated failures).

1. **Compact, knowledge-first failure lines** (TCLedger rendering only; no LLM). One line per failed command with
   a 2–4 word cause ("must be crafted", "ingredients not in inventory", "no such recipe"), no '-> tried';
   must-craft facts and working recipes first; trimming drops the most recent single-occurrence failures before
   attempt-1 ones. The offline what-if in section 1 gives how much more of the ledger would then fit.
   Validation: one tc60 run of ctm512 with the new rendering ≈ 1.1 GPU h (tc60_ctm512 took 1.08 h on GPU0),
   McNemar against tc60_ctm512 / tc60_sw512. Optional ALFWorld non-regression check is not needed (the ALFWorld
   ledger class is untouched).
2. **Item-name grounding in the ledger** (deterministic). A large share of failed commands in the lost games
   name an item that does not occur in the game's crafting commands ('bonemeal' for 'bone meal',
   'lily_of_the_valley', 'stone_bricks', 'nether brick' vs 'nether bricks'); the env answers only "Could not find
   …", so the current ledger records "must be crafted", which is misleading. Rule: when a failed command names an
   item not in the header's crafting commands, record "'X' is not a valid item name; closest listed: 'Y'"
   (string similarity over the header vocabulary) instead of the cause. Validation: one tc60 run ≈ 1.1 GPU h; run
   it together with proposal 1 as a single variant (1.1 h) or as 1 and 1+2 (2.2 h). The sw512 baseline gets no
   such help, so a fair add-on is the same name hint appended to the observation for all memories (one more
   sw512 run, 0.9 h) — to separate "memory" from "better env feedback".

Total: 1.1–3.1 GPU h, no new code paths on ALFWorld.

## 5. (internal server note removed from the public release)

## 6. ALFWorld: how often the ledger exceeds the cap (where v2 would differ), 10/27

| run | replay | games | steps | ledger over the cap (v1 trims) | v2 render differs | games with any difference | replay mem_tokens mismatches |
|---|---|---|---|---|---|---|---|
| mt140_ctm512 | exact | 140 | 4807 | 384 (7.99%) | 384 (7.99%) | 17 | 0 |
| mt_ood_ctm512 | exact | 134 | 4717 | 503 (10.66%) | 503 (10.66%) | 15 | 0 |
| mt140_ctm512_t07_s1 | exact | 140 | 5141 | 585 (11.38%) | 585 (11.38%) | 20 | 0 |
| mt140_ctm512_t07_s2 | exact | 140 | 4953 | 455 (9.19%) | 455 (9.19%) | 18 | 0 |
| mt_ood_ctm512_t07_s1 | exact | 134 | 4590 | 344 (7.49%) | 344 (7.49%) | 13 | 0 |
| mt_ood_ctm512_t07_s2 | exact | 134 | 4496 | 365 (8.12%) | 365 (8.12%) | 15 | 0 |
| mt140_ctm512_cem4 | proxy | 140 | 5308 | 770 (14.51%) | 770 (14.51%) | 25 | n/a |
| mt_ood_ctm512_cem4 | proxy | 134 | 5156 | 658 (12.76%) | 658 (12.76%) | 18 | n/a |
