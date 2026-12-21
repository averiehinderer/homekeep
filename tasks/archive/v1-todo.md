# homekeep: tasks

## Phase 1: Foundation
- [x] **Task 1: Chores page in the sidebar.** Integration with a single-instance config flow registers a custom panel. Accept: after adding the integration, "Chores" appears in the sidebar and renders a placeholder; unloading removes it. Test: `pytest tests/test_init.py`.
- [x] **Task 2: Configurable room list.** Read HA areas; settings screen picks which show. Accept: choices persist across restart; areas existing at first setup start enabled; HA areas added later appear unselected. Test: `pytest tests/test_rooms.py`.

## Phase 2: Core loop
- [x] **Task 3: Add tasks in a room.** Room page with add form. Three types: *Repeats* (every N days/weeks/months after it's done; the default), *Fixed schedule* (every N from an anchor date), *One-off* (optional deadline). Schedule math in `schedule.py`.
- [x] **Task 4: Home checklist.** Due list with checkboxes; checking moves to today's Completed list. Writes a permanent completion record to `homekeep.history_<year>` from day one.
- [x] **Task 5: Completing advances the schedule.** Hook `schedule.next_due_after_completion` into checking off: repeats count from the day done, fixed schedules jump to the next occurrence (missed ones don't stack), one-offs move to History. Date math already unit-tested in Task 3.

## Phase 3: Two-person household
- [x] **Task 6: Assign to a person.** Who: Anyone, a specific person, or Take turns between chosen people (rotates to the next member after whoever did it). Home shows yours + unassigned, with a Mine/Everyone switch.
- [x] **Task 7: Live sync.** `homekeep/subscribe` pushes a change event to every open page (tasks, completions, rooms, HA areas, people). Pages also refresh on returning Home, on reopening the app, and at midnight.

## Phase 4: Widget and history
- [x] **Task 8: Count sensors.** `sensor.chores_<person>_due` / `_done_today` (their tasks + unassigned) and `sensor.chores_household_due` / `_done_today`. Update on every change; midnight tick resets them. New HA people get counters automatically.
- [x] **Task 9: Android widget.** Template widget + pinned shortcut to `/homekeep` (verified on Averie's phone: shortcut opens Chores, count updates fast). Guide: docs/android-widget.md.
- [x] **Task 10: History view and logbook.** `homekeep/history` pages newest-first across yearly files (overall or per room). History button on Home and in each room. Logbook line per check-off.

## Phase 5: Polish
- [x] **Task 11: Edit, delete, undo.** Tap a task in its room to edit name, room, type/schedule, next due, who. Delete keeps history. Undo on Completed today restores due date, turn and last-done; only the latest check-off of a task can be undone; logbook says "marked not done".
- [x] **Task 12: Day rollover and deleted HA areas.** Midnight tick refreshes pages and counters. Tasks whose area was deleted stay due and appear under a "No room" button, where they can be moved.
- [x] **Task 13: Mobile layout pass.** Checked every view at 360px: two-column room grid, Add button stays beside the name, edit labels inline, bigger checkbox tap area in rooms.
- [x] **Task 14: HACS packaging.** README, hacs.json (HA 2026.2+), manifest 1.0.0, GitHub Actions: hassfest, HACS validation, tests. Release v1.0.0.
