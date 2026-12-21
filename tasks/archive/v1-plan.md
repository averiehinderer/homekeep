# homekeep: plan

A Home Assistant custom integration (installed via HACS) that replaces Tody for a two-person household. It adds a **Chores** page to the sidebar.

> Rebuilt on 2026-12-21 from the earlier planning conversation. The original plan.md lived in a scratch folder this session can't reach.

## Decisions (confirmed by Averie)
1. Name `homekeep`, sidebar title "Chores".
2. Three task types: **Repeats** (Tody-style, next due counts from the last completion; the main case and the form's default), **Fixed schedule** (anchored to calendar dates; missed occurrences don't stack), **One-off** (optional deadline). The add form doesn't lead with a due date.
3. The Completed list shows today only. Every completion is kept permanently in History, and also logged to the HA logbook.
4. Unassigned tasks are visible to everyone.
5. Doing a task early is allowed and restarts its interval.
6. Finished one-off tasks move to History.
7. Android widget shows counts only (due / done today). No checking off from the home screen; tapping should open the right list.

## Architecture
- **Rooms** = Home Assistant areas, filtered by a settings screen.
- **People** = Home Assistant `person` entities; the logged-in user maps to their person.
- **Frontend** = one custom panel (plain web component, no build step), served by the integration.
- **API** = websocket commands under `homekeep/*`, with a subscription for live updates across devices.
- **Scheduling logic** = pure Python module with no HA imports, unit-tested on its own (month ends, DST).

## Storage and history growth
Three HA `Store` files under `.storage/`:
- `homekeep.tasks`: rooms config, tasks, last-completed times. Small.
- `homekeep.history_<year>`: one file per calendar year of completion records.

**Estimate.** 117 active chores from the Tody export. Completions per year = Σ 365 / interval ≈ 5,210 (~14/day), assuming everything is done on schedule. One record (id, task id, name, room, person, timestamp) ≈ 200–250 bytes of JSON. So ≈ 1.3 MB/year: ~3.9 MB after 3 years, ~6.5 MB after 5, as an upper bound.

**Why split.** HA rewrites a whole Store file on each save and holds it in memory. Splitting by year caps each write at ~1.3 MB and keeps task saves tiny. The History view loads one page (e.g. 50 records) at a time via websocket, newest first. No pruning is needed; an optional "keep N years" setting can come later.

## Widget
- Sensors per person: `sensor.homekeep_<person>_due`, `sensor.homekeep_<person>_done_today`, plus household totals. Update immediately; reset at local midnight.
- Android: Template widget showing "4 due · 2 done". Template widgets only refresh on tap, so a pinned HA app shortcut to `/homekeep?person=<id>` sits beside it to open the list. Verify on a real phone in Task 9.

## Phases and checkpoints
1. **Foundation** (Tasks 1–2) → checkpoint: Chores page visible, rooms configurable.
2. **Core loop** (Tasks 3–5) → checkpoint: try on both phones.
3. **Two-person household** (Tasks 6–7) → checkpoint.
4. **Widget and history** (Tasks 8–10) → checkpoint: widget on both phones, history survives restart.
5. **Polish** (Tasks 11–14).

## Risks
- HA frontend panel APIs change between releases: Task 1 pins a minimum HA version and is checked against current docs.
- Date math: isolated in `schedule.py` with thorough tests.
