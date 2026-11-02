# OOD diagnosis: mt140_ctm512 vs mt140_retry_nomem (Qwen2.5-7B, K=3, greedy)

CPU-only replay of the logged trajectories (scripts/ood_retry_diag.py); ctm ledger reconstructed with the same memory class and tokenizer, budget 512. Classes: see the docstring of the script.

| run | SR | won at attempt 1 / 2 / 3 |
|---|---|---|
| mt140_ctm512 | 79.3 | 91 / 12 / 8 |
| mt140_retry_nomem | 70.7 | 70 / 17 / 12 |

Discordant games: ctm lost 8, ctm won 20. Attempts reset to the identical initial state in 140/140 ctm games, so a sighting from an earlier attempt cannot be stale; only its rendering and use can fail.

## 1. ctm lost, retry won (8 games)

Class: **t1** 3, **knew_ignored** 1, **knew_later** 2, **no_knowledge** 2

| game | task | retry won at | retry took | ctm knew after T1 | shown T2-3 | trimmed T2-3 | ctm went / took (T2-3) | misleading failure | class |
|---|---|---|---|---|---|---|---|---|---|
| look_at_obj_in_light-AlarmClock-None-DeskLamp-323 (250790) | look at alarmclock under the desklamp. | 1 | alarmclock 2 from desk 1 | alarmclock 2 on desk 1, desklamp 1 on desk 1 | 100% | 0% | yes / no | — | t1 |
| look_at_obj_in_light-Bowl-None-DeskLamp-316 (962704) | examine the bowl with the desklamp. | 2 | bowl 1 from desk 1 | bowl 1 on desk 1, desklamp 1 on desk 1 | 100% | 0% | no / no | — | knew_ignored |
| look_at_obj_in_light-Box-None-DeskLamp-205 (330493) | look at box under the desklamp. | 3 | box 1 from diningtable 1 | desklamp 1 on sidetable 3 | 100% | 32% | yes / no | — | knew_later |
| look_at_obj_in_light-CD-None-DeskLamp-302 (526741) | examine the cd with the desklamp. | 2 | cd 1 from shelf 3 | desklamp 1 on sidetable 2, cd 1 on shelf 3 | 100% | 50% | yes / no | — | knew_later |
| look_at_obj_in_light-Laptop-None-DeskLamp-328 (622420) | look at laptop under the desklamp. | 1 | laptop 1 from desk 1 | desklamp 1 on desk 1, laptop 1 on desk 1 | 100% | 0% | yes / no | — | t1 |
| pick_and_place_simple-SprayBottle-None-Cabinet-413 (692464) | put a spraybottle in cabinet. | 2 | spraybottle 3 from toilet 1 | — | 0% | 0% | no / no | — | no_knowledge |
| pick_clean_then_place_in_recep-DishSponge-None-Cart-401 (972453) | put a clean dishsponge in cart. | 3 | dishsponge 4 from bathtubbasin 1 | — | 0% | 0% | no / no | — | no_knowledge |
| pick_cool_then_place_in_recep-Plate-None-Cabinet-27 (350651) | put a cool plate in cabinet. | 1 | plate 1 from diningtable 1 | plate 1 on diningtable 1 | 100% | 50% | yes / yes | — | t1 |

Exploration in the lost games (successful 'go to' / 'open' of a location):

| game | class | ctm ever visited where retry found the target | ctm visits T2-3 | of which locations not visited in T1 |
|---|---|---|---|---|
| look_at_obj_in_light-AlarmClock-None-DeskLamp-323 (250790) | t1 | yes | 4 | 0 |
| look_at_obj_in_light-Bowl-None-DeskLamp-316 (962704) | knew_ignored | yes | 0 | 0 |
| look_at_obj_in_light-Box-None-DeskLamp-205 (330493) | knew_later | no | 17 | 0 |
| look_at_obj_in_light-CD-None-DeskLamp-302 (526741) | knew_later | yes | 2 | 0 |
| look_at_obj_in_light-Laptop-None-DeskLamp-328 (622420) | t1 | yes | 8 | 4 |
| pick_and_place_simple-SprayBottle-None-Cabinet-413 (692464) | no_knowledge | no | 25 | 1 |
| pick_clean_then_place_in_recep-DishSponge-None-Cart-401 (972453) | no_knowledge | no | 6 | 1 |
| pick_cool_then_place_in_recep-Plate-None-Cabinet-27 (350651) | t1 | yes | 17 | 3 |

Attempt outcomes recorded by the ctm ledger (lost games):

- look_at_obj_in_light-AlarmClock-None-DeskLamp-323 (250790): T1 failed (30 steps): use desklamp 1 | T2 failed (30 steps): no target object taken -> never used the desklamp
- look_at_obj_in_light-Bowl-None-DeskLamp-316 (962704): T1 failed (30 steps): use desklamp 1 | T2 failed (30 steps): no target object taken -> never used the desklamp
- look_at_obj_in_light-Box-None-DeskLamp-205 (330493): T1 failed (30 steps): use desklamp 1 | T2 failed (30 steps): no target object taken -> never used the desklamp
- look_at_obj_in_light-CD-None-DeskLamp-302 (526741): T1 failed (30 steps): take cd 1 from shelf 3 -> never used the desklamp | T2 failed (30 steps): no target object taken -> never used the desklamp
- look_at_obj_in_light-Laptop-None-DeskLamp-328 (622420): T1 failed (30 steps): use desklamp 1 | T2 failed (30 steps): use desklamp 1
- pick_and_place_simple-SprayBottle-None-Cabinet-413 (692464): T1 failed (30 steps): no target object taken -> never put a spraybottle in/on a cabinet | T2 failed (30 steps): no target object taken -> never put a spraybottle in/on a cabinet
- pick_clean_then_place_in_recep-DishSponge-None-Cart-401 (972453): T1 failed (30 steps): no target object taken -> never put a dishsponge in/on a cart | T2 failed (30 steps): no target object taken -> never put a dishsponge in/on a cart
- pick_cool_then_place_in_recep-Plate-None-Cabinet-27 (350651): T1 failed (30 steps): take plate 1 from diningtable 1 -> cool plate 1 with fridge 1 -> never put a plate in/on a cabinet | T2 failed (30 steps): take plate 1 from diningtable 1 -> cool plate 1 with fridge 1 -> never put a plate in/on a cabinet

## 2. ctm won, retry lost (20 games)

Ledger entry used: **sighting** 5, **t1** 8, **other** 6, **failures** 1

| game | task | ctm won at | steps T1 → winning attempt | target known before | earlier failures avoided / repeated | searched-empty locations skipped | class |
|---|---|---|---|---|---|---|---|
| pick_and_place_simple-CreditCard-None-ArmChair-201 (258012) | put some creditcard on armchair. | 2 | 30 → 5 | creditcard 2 in drawer 1, creditcard 1 on tvstand 1 | 4 / 0 | 2 | sighting |
| pick_and_place_simple-Newspaper-None-Sofa-224 (949106) | put a newspaper in sofa. | 1 | 19 → 19 | — | 0 / 0 | 0 | t1 |
| pick_and_place_simple-Pencil-None-Dresser-330 (012892) | put some pencil on dresser. | 1 | 14 → 14 | — | 0 / 0 | 0 | t1 |
| pick_clean_then_place_in_recep-Cloth-None-Cabinet-405 (889497) | put a clean cloth in cabinet. | 3 | 30 → 30 | — | 0 / 0 | 0 | other |
| pick_clean_then_place_in_recep-Ladle-None-CounterTop-14 (191747) | clean some ladle and put it in countertop. | 2 | 30 → 20 | ladle 1 on countertop 1 | 0 / 1 | 2 | other |
| pick_clean_then_place_in_recep-Ladle-None-DiningTable-16 (205399) | put a clean ladle in diningtable. | 3 | 30 → 25 | ladle 1 on diningtable 1 | 1 / 1 | 12 | sighting |
| pick_cool_then_place_in_recep-Apple-None-Microwave-5 (823817) | put a cool apple in microwave. | 1 | 13 → 13 | — | 0 / 0 | 0 | t1 |
| pick_cool_then_place_in_recep-Bread-None-CounterTop-7 (307949) | cool some bread and put it in countertop. | 2 | 30 → 10 | bread 1 on countertop 2 | 0 / 0 | 3 | sighting |
| pick_cool_then_place_in_recep-Cup-None-SideTable-21 (237997) | put a cool cup in sidetable. | 1 | 10 → 10 | — | 0 / 0 | 0 | t1 |
| pick_cool_then_place_in_recep-Egg-None-Microwave-24 (645480) | put a cool egg in microwave. | 1 | 24 → 24 | — | 0 / 0 | 0 | t1 |
| pick_cool_then_place_in_recep-Tomato-None-CounterTop-12 (274181) | put a cool tomato in countertop. | 2 | 30 → 6 | tomato 1 on countertop 2 | 0 / 2 | 0 | sighting |
| pick_cool_then_place_in_recep-Tomato-None-Microwave-18 (159092) | put a cool tomato in microwave. | 1 | 12 → 12 | — | 0 / 0 | 0 | t1 |
| pick_heat_then_place_in_recep-Egg-None-CounterTop-2 (021026) | heat some egg and put it in countertop. | 2 | 30 → 7 | — | 1 / 0 | 8 | failures |
| pick_heat_then_place_in_recep-Mug-None-Cabinet-3 (335717) | put a hot mug in cabinet. | 1 | 12 → 12 | — | 0 / 0 | 0 | t1 |
| pick_heat_then_place_in_recep-Mug-None-SideTable-21 (088825) | put a hot mug in sidetable. | 2 | 30 → 29 | mug 1 on coffeemachine 1 | 0 / 0 | 9 | other |
| pick_heat_then_place_in_recep-Plate-None-Cabinet-1 (578973) | put a hot plate in cabinet. | 3 | 30 → 9 | plate 2 on countertop 2 | 0 / 0 | 1 | sighting |
| pick_two_obj_and_place-Book-None-Desk-313 (920681) | put two book in desk. | 2 | 30 → 24 | — | 0 / 0 | 4 | other |
| pick_two_obj_and_place-Box-None-CoffeeTable-213 (069627) | put two box in coffeetable. | 2 | 30 → 28 | — | 0 / 0 | 7 | other |
| pick_two_obj_and_place-CD-None-Drawer-304 (832893) | put two cd in drawer. | 1 | 30 → 30 | — | 0 / 0 | 0 | t1 |
| pick_two_obj_and_place-RemoteControl-None-Ottoman-203 (858723) | find two remotecontrol and put them in ottoman. | 3 | 30 → 24 | remotecontrol 1 on coffeetable 1, remotecontrol 2 on sofa 1 | 0 / 1 | 2 | other |

## 3. Stalled later attempts (all games, attempts 2-3)

An attempt counts as stalled when >= 20 of its steps are 'think' or one command is repeated >= 10 times (e.g. 'task failed: ...', 'report to initial position').

| run | attempts 2-3 | stalled | games with a stalled attempt |
|---|---|---|---|
| mt140_ctm512 | 79 | 35 (44%) | 24 |
| mt140_retry_nomem | 117 | 20 (17%) | 17 |
| mt140_ctm512 | 79 | 35 (44%) | 24 |
| mt140_retry_nomem | 117 | 20 (17%) | 17 |
| mt_ood_sw512 | 101 | 40 (40%) | 27 |
| mt_ood_ctm512_cem4 | 95 | 34 (36%) | 25 |

ctm-lost discordant games with a stalled ctm attempt: 8 of 8 (look_at_obj_in_light-AlarmClock-None-DeskLamp-323 (250790), look_at_obj_in_light-Bowl-None-DeskLamp-316 (962704), look_at_obj_in_light-Box-None-DeskLamp-205 (330493), look_at_obj_in_light-CD-None-DeskLamp-302 (526741), look_at_obj_in_light-Laptop-None-DeskLamp-328 (622420), pick_and_place_simple-SprayBottle-None-Cabinet-413 (692464), pick_clean_then_place_in_recep-DishSponge-None-Cart-401 (972453), pick_cool_then_place_in_recep-Plate-None-Cabinet-27 (350651)).

Replay check: 0 steps where the replayed render length differs from the logged mem_tokens.

