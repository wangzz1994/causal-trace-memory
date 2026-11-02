# OOD diagnosis: mt_ood_ctm512 vs mt_ood_retry_nomem (Qwen2.5-7B, K=3, greedy)

CPU-only replay of the logged trajectories (scripts/ood_retry_diag.py); ctm ledger reconstructed with the same memory class and tokenizer, budget 512. Classes: see the docstring of the script.

| run | SR | won at attempt 1 / 2 / 3 |
|---|---|---|
| mt_ood_ctm512 | 76.9 | 82 / 12 / 9 |
| mt_ood_retry_nomem | 76.9 | 72 / 20 / 11 |

Discordant games: ctm lost 12, ctm won 12. Attempts reset to the identical initial state in 134/134 ctm games, so a sighting from an earlier attempt cannot be stale; only its rendering and use can fail.

## 1. ctm lost, retry won (12 games)

Class: **not_strict** 3, **no_knowledge** 5, **knew_later** 1, **t1** 3

| game | task | retry won at | retry took | ctm knew after T1 | shown T2-3 | trimmed T2-3 | ctm went / took (T2-3) | misleading failure | class |
|---|---|---|---|---|---|---|---|---|---|
| look_at_obj_in_light-Bowl-None-DeskLamp-308 (066606) | look at bowl under the desklamp. | 2 | bowl 1 from desk 2 | desklamp 1 on shelf 3 | 100% | 0% | yes / yes | — | not_strict |
| look_at_obj_in_light-CD-None-DeskLamp-308 (463362) | examine the cd with the desklamp. | 3 | cd 3 from desk 2 | desklamp 1 on shelf 3, cd 3 on desk 2 | 100% | 0% | yes / yes | — | not_strict |
| look_at_obj_in_light-CD-None-DeskLamp-308 (281296) | examine the cd with the desklamp. | 1 | cd 2 from desk 1 | desklamp 1 on shelf 3, cd 2 on desk 1 | 0% | 0% | no / no | — | not_strict |
| pick_and_place_simple-Vase-None-Safe-219 (244321) | put a vase in safe. | 2 | vase 1 from shelf 10 | — | 0% | 0% | no / no | — | no_knowledge |
| pick_and_place_simple-Vase-None-Safe-219 (748352) | put some vase on safe. | 2 | vase 1 from dresser 1 | — | 0% | 0% | no / no | — | no_knowledge |
| pick_and_place_simple-Vase-None-Safe-219 (776817) | put a vase in safe. | 2 | vase 2 from shelf 6 | — | 0% | 0% | no / no | — | no_knowledge |
| pick_clean_then_place_in_recep-Mug-None-CoffeeMachine-10 (558505) | put a clean mug in coffeemachine. | 2 | mug 1 from countertop 2 | mug 1 on countertop 2 | 100% | 83% | yes / yes | — | knew_later |
| pick_clean_then_place_in_recep-Pan-None-CounterTop-10 (013084) | clean some pan and put it in countertop. | 2 | pan 1 from stoveburner 2 | — | 0% | 0% | no / no | — | no_knowledge |
| pick_clean_then_place_in_recep-Pan-None-CounterTop-10 (891433) | clean some pan and put it in countertop. | 2 | pan 1 from stoveburner 2 | — | 0% | 0% | no / no | — | no_knowledge |
| pick_clean_then_place_in_recep-SoapBar-None-Cabinet-424 (162873) | clean some soapbar and put it in cabinet. | 1 | soapbar 1 from toilet 1 | — | 0% | 62% | no / no | — | t1 |
| pick_heat_then_place_in_recep-Mug-None-Cabinet-10 (669381) | heat some mug and put it in cabinet. | 1 | mug 1 from cabinet 4 | — | 0% | 0% | no / no | — | t1 |
| pick_two_obj_and_place-PepperShaker-None-Drawer-10 (460197) | put two peppershaker in drawer. | 1 | peppershaker 1 from countertop 2 | peppershaker 1 on countertop 2 | 100% | 78% | yes / yes | — | t1 |

Exploration in the lost games (successful 'go to' / 'open' of a location):

| game | class | ctm ever visited where retry found the target | ctm visits T2-3 | of which locations not visited in T1 |
|---|---|---|---|---|
| look_at_obj_in_light-Bowl-None-DeskLamp-308 (066606) | not_strict | yes | 14 | 4 |
| look_at_obj_in_light-CD-None-DeskLamp-308 (463362) | not_strict | yes | 3 | 0 |
| look_at_obj_in_light-CD-None-DeskLamp-308 (281296) | not_strict | yes | 0 | 0 |
| pick_and_place_simple-Vase-None-Safe-219 (244321) | no_knowledge | no | 13 | 2 |
| pick_and_place_simple-Vase-None-Safe-219 (748352) | no_knowledge | no | 0 | 0 |
| pick_and_place_simple-Vase-None-Safe-219 (776817) | no_knowledge | no | 2 | 0 |
| pick_clean_then_place_in_recep-Mug-None-CoffeeMachine-10 (558505) | knew_later | yes | 3 | 0 |
| pick_clean_then_place_in_recep-Pan-None-CounterTop-10 (013084) | no_knowledge | no | 50 | 4 |
| pick_clean_then_place_in_recep-Pan-None-CounterTop-10 (891433) | no_knowledge | no | 36 | 3 |
| pick_clean_then_place_in_recep-SoapBar-None-Cabinet-424 (162873) | t1 | no | 22 | 0 |
| pick_heat_then_place_in_recep-Mug-None-Cabinet-10 (669381) | t1 | no | 23 | 3 |
| pick_two_obj_and_place-PepperShaker-None-Drawer-10 (460197) | t1 | yes | 17 | 2 |

Attempt outcomes recorded by the ctm ledger (lost games):

- look_at_obj_in_light-Bowl-None-DeskLamp-308 (066606): T1 failed (30 steps): no target object taken -> never used the desklamp | T2 failed (30 steps): use desklamp 1
- look_at_obj_in_light-CD-None-DeskLamp-308 (463362): T1 failed (30 steps): use desklamp 1 -> take cd 3 from desk 2
- look_at_obj_in_light-CD-None-DeskLamp-308 (281296): 
- pick_and_place_simple-Vase-None-Safe-219 (244321): T1 failed (30 steps): no target object taken -> never put a vase in/on a safe | T2 failed (30 steps): no target object taken -> never put a vase in/on a safe
- pick_and_place_simple-Vase-None-Safe-219 (748352): T1 failed (30 steps): no target object taken -> never put a vase in/on a safe | T2 failed (30 steps): no target object taken -> never put a vase in/on a safe
- pick_and_place_simple-Vase-None-Safe-219 (776817): T1 failed (30 steps): no target object taken -> never put a vase in/on a safe | T2 failed (30 steps): no target object taken -> never put a vase in/on a safe
- pick_clean_then_place_in_recep-Mug-None-CoffeeMachine-10 (558505): T1 failed (30 steps): take mug 1 from countertop 2 -> clean mug 1 with sinkbasin 1 -> put mug 1 in/on sinkbasin 1 -> never put a mug in/on a coffeemachine | T2 failed (30 steps): take mug 1 from countertop 2 -> never put a mug in/on a coffeemachine
- pick_clean_then_place_in_recep-Pan-None-CounterTop-10 (013084): T1 failed (30 steps): no target object taken -> never put a pan in/on a countertop | T2 failed (30 steps): no target object taken -> never put a pan in/on a countertop
- pick_clean_then_place_in_recep-Pan-None-CounterTop-10 (891433): T1 failed (30 steps): no target object taken -> never put a pan in/on a countertop | T2 failed (30 steps): no target object taken -> never put a pan in/on a countertop
- pick_clean_then_place_in_recep-SoapBar-None-Cabinet-424 (162873): T1 failed (30 steps): take soapbottle 1 from countertop 1 -> never put a soapbar in/on a cabinet | T2 failed (30 steps): take soapbottle 1 from countertop 1 -> never put a soapbar in/on a cabinet
- pick_heat_then_place_in_recep-Mug-None-Cabinet-10 (669381): T1 failed (30 steps): no target object taken -> never put a mug in/on a cabinet | T2 failed (30 steps): no target object taken -> never put a mug in/on a cabinet
- pick_two_obj_and_place-PepperShaker-None-Drawer-10 (460197): T1 failed (30 steps): take peppershaker 1 from countertop 2 -> put peppershaker 1 in/on drawer 1 | T2 failed (30 steps): take peppershaker 2 from countertop 3 -> put peppershaker 2 in/on countertop 2 -> never put a peppershaker in/on a drawer

## 2. ctm won, retry lost (12 games)

Ledger entry used: **t1** 5, **sighting** 5, **retry_not_strict** 1, **failures** 1

| game | task | ctm won at | steps T1 → winning attempt | target known before | earlier failures avoided / repeated | searched-empty locations skipped | class |
|---|---|---|---|---|---|---|---|
| look_at_obj_in_light-AlarmClock-None-DeskLamp-308 (616606) | look at alarmclock under the desklamp. | 1 | 8 → 8 | — | 0 / 0 | 0 | t1 |
| pick_and_place_simple-SaltShaker-None-Cabinet-10 (743650) | put some saltshaker on cabinet. | 3 | 30 → 8 | saltshaker 1 on shelf 2 | 0 / 1 | 12 | sighting |
| pick_and_place_simple-SaltShaker-None-Cabinet-10 (723170) | put some saltshaker on cabinet. | 3 | 30 → 7 | saltshaker 1 on shelf 1 | 5 / 1 | 8 | sighting |
| pick_clean_then_place_in_recep-SoapBar-None-Cabinet-424 (567644) | clean some soapbar and put it in cabinet. | 1 | 13 → 13 | — | 0 / 0 | 0 | t1 |
| pick_clean_then_place_in_recep-SoapBar-None-CounterTop-424 (966890) | clean some soapbar and put it in countertop. | 2 | 30 → 10 | soapbar 1 on countertop 1 | 2 / 3 | 1 | sighting |
| pick_cool_then_place_in_recep-Mug-None-Cabinet-10 (082363) | put a cool mug in cabinet. | 1 | 8 → 8 | — | 0 / 0 | 0 | t1 |
| pick_cool_then_place_in_recep-Pan-None-CounterTop-10 (738670) | put a cool pan in countertop. | 2 | 30 → 16 | — | 0 / 0 | 0 | retry_not_strict |
| pick_cool_then_place_in_recep-Pan-None-CounterTop-10 (768805) | cool some pan and put it in countertop. | 1 | 16 → 16 | — | 0 / 0 | 0 | t1 |
| pick_heat_then_place_in_recep-Cup-None-Cabinet-10 (594820) | put a hot cup in cabinet. | 1 | 21 → 21 | — | 0 / 0 | 0 | t1 |
| pick_heat_then_place_in_recep-Mug-None-Cabinet-10 (341887) | put a hot mug in cabinet. | 2 | 30 → 7 | mug 3 on countertop 1, mug 1 in cabinet 2, mug 2 in cabinet 6 | 2 / 2 | 3 | sighting |
| pick_two_obj_and_place-CD-None-Safe-308 (897916) | put two cd in safe. | 2 | 30 → 17 | cd 3 on drawer 5 | 1 / 0 | 6 | failures |
| pick_two_obj_and_place-SoapBar-None-GarbageCan-424 (357168) | put two soapbar in garbagecan. | 3 | 30 → 12 | soapbar 2 on toilet 1, soapbar 1 on toilet 1 | 0 / 2 | 9 | sighting |

## 3. Stalled later attempts (all games, attempts 2-3)

An attempt counts as stalled when >= 20 of its steps are 'think' or one command is repeated >= 10 times (e.g. 'task failed: ...', 'report to initial position').

| run | attempts 2-3 | stalled | games with a stalled attempt |
|---|---|---|---|
| mt_ood_ctm512 | 83 | 25 (30%) | 18 |
| mt_ood_retry_nomem | 98 | 13 (13%) | 12 |
| mt140_ctm512 | 79 | 35 (44%) | 24 |
| mt140_retry_nomem | 117 | 20 (17%) | 17 |
| mt_ood_sw512 | 101 | 40 (40%) | 27 |
| mt_ood_ctm512_cem4 | 95 | 34 (36%) | 25 |

ctm-lost discordant games with a stalled ctm attempt: 9 of 12 (look_at_obj_in_light-Bowl-None-DeskLamp-308 (066606), pick_and_place_simple-Vase-None-Safe-219 (244321), pick_and_place_simple-Vase-None-Safe-219 (748352), pick_and_place_simple-Vase-None-Safe-219 (776817), pick_clean_then_place_in_recep-Mug-None-CoffeeMachine-10 (558505), pick_clean_then_place_in_recep-Pan-None-CounterTop-10 (891433), pick_clean_then_place_in_recep-SoapBar-None-Cabinet-424 (162873), pick_heat_then_place_in_recep-Mug-None-Cabinet-10 (669381), pick_two_obj_and_place-PepperShaker-None-Drawer-10 (460197)).

Replay check: 0 steps where the replayed render length differs from the logged mem_tokens.


## 4. Reading (10/28)

**Conclusion (one sentence).** On OOD, the memory's gains in later attempts (5 games where a sighting from an earlier
attempt led straight to the target, 30 → 7–12 steps, plus 1 game won by avoiding earlier failures) are cancelled by
5 games where attempt 1 never saw the target, so the ledger had nothing to carry over and the ctm agent then stalled
(think-only or give-up loops) instead of re-exploring as the memoryless retry did, plus 3 desklamp games lost only
to strict scoring. No loss was traced to a misleading failure cause or a truncated ledger entry, and stale sightings
cannot occur (identical reset in all 134 games).

- ctm losses, 12: no_knowledge 5 (3 × Vase→Safe in room 219, 2 × clean Pan in room 10; retry found the object in a
  location ctm never visited in any attempt), not_strict 3 (env win without "use desklamp" while holding the
  object), t1 3 (retry won at attempt 1, so only the within-attempt memory form differs), knew_later 1 (the mug was
  known and taken, but put in the sink basin instead of the coffee machine). misleading 0, truncated 0.
- ctm wins, 12: t1 5, sighting 5, failures 1, retry_not_strict 1.
- At attempt 1 the two runs split 5 : 3 in ctm's favour, and in later attempts 6 : 6 (counting not_strict on
  both sides as losses).
- Stalling is not specific to OOD: the memory agents stall in 30–44% of their later attempts (ctm ID 44%, OOD 30%;
  sw512 OOD 40%; CEM OOD 36%), against 13–17% for the memoryless retry. On ID it is outweighed by more sighting wins.
  This is a behavioural cost of showing the agent its earlier failures ("T1 failed: no target object taken"): with no
  location to go to, the model reasons about the failure instead of exploring.

## 5. Low-cost proposals (not run; for the user to decide)

1. When the ledger has no target sighting after a failed attempt, render the locations not yet opened or visited
   ("not yet searched: shelf 7–12, dresser 1") instead of only the searched-empty list. Rule-based, no LLM; one OOD
   greedy run ≈ 1.6 GPU h, McNemar against mt_ood_ctm512 and mt_ood_retry_nomem.
2. An anti-stall line in the attempt header ("Act; do not only think. Explore locations you have not searched.").
   This is a prompt change for every memory, including retry, so it needs re-running the baselines and is a
   larger change (≈ 6 GPU h for ID+OOD of ctm512 / sw512 / retry).
3. Report the not_strict class separately in the paper (env-reported vs strict SR), since 3 of the 12 OOD losses
   are scoring rather than memory effects.
