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
- [ ] **Task 9: Android widget.** Template widget + pinned shortcut that opens the person's list. Check refresh and tap behaviour on a real phone first.
- [ ] **Task 10: History view and logbook.** Paged history (overall and per room); logbook entry per completion; finished one-offs appear here.

## Phase 5: Polish
- [ ] **Task 11: Edit, delete, undo.** Undo removes the history record and updates counts; logbook shows "marked not done".
- [ ] **Task 12: Day rollover and deleted HA areas.**
- [ ] **Task 13: Mobile layout pass.**
- [ ] **Task 14: HACS packaging.** `hacs.json`, README, release.
