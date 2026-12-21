# homekeep: tasks

## Phase 1: Foundation
- [x] **Task 1: Chores page in the sidebar.** Integration with a single-instance config flow registers a custom panel. Accept: after adding the integration, "Chores" appears in the sidebar and renders a placeholder; unloading removes it. Test: `pytest tests/test_init.py`.
- [x] **Task 2: Configurable room list.** Read HA areas; settings screen picks which show. Accept: choices persist across restart; areas existing at first setup start enabled; HA areas added later appear unselected. Test: `pytest tests/test_rooms.py`.

## Phase 2: Core loop
- [ ] **Task 3: Add a one-off task in a room.** Room view with add form; websocket `homekeep/task/create`.
- [ ] **Task 4: Home checklist.** Due list with checkboxes; checking moves to today's Completed list. Writes a permanent completion record to `homekeep.history_<year>` from day one.
- [ ] **Task 5: Recurring tasks.** `schedule.py`, Tody-style interval from last completion; early completion restarts. Unit tests for month ends and DST.

## Phase 3: Two-person household
- [ ] **Task 6: Assign to a person.** Your due list = yours + unassigned.
- [ ] **Task 7: Live sync.** Websocket subscription pushes changes to all open clients.

## Phase 4: Widget and history
- [ ] **Task 8: Count sensors.** Due and done-today per person plus household; midnight reset.
- [ ] **Task 9: Android widget.** Template widget + pinned shortcut that opens the person's list. Check refresh and tap behaviour on a real phone first.
- [ ] **Task 10: History view and logbook.** Paged history (overall and per room); logbook entry per completion; finished one-offs appear here.

## Phase 5: Polish
- [ ] **Task 11: Edit, delete, undo.** Undo removes the history record and updates counts; logbook shows "marked not done".
- [ ] **Task 12: Day rollover and deleted HA areas.**
- [ ] **Task 13: Mobile layout pass.**
- [ ] **Task 14: HACS packaging.** `hacs.json`, README, release.
