# Import and export: tasks

## Phase 1: Import

- [x] **Task 1: Paused tasks**
  - Description: A task can be paused. Paused tasks never come due, don't count in the widget counters, and show as "Paused" (no checkbox) in their room. Unpausing a repeating task with no due date makes it due today.
  - Acceptance:
    - [ ] Edit page has a Paused switch; `homekeep/task/update` accepts `paused`.
    - [ ] Paused tasks are excluded from Home, `due_tasks` and `sensor.chores_*_due`; listed last in their room.
    - [ ] Completing a paused task is refused.
  - Verify: `pytest tests/test_paused.py`; full suite; preview of room + edit page.
  - Depends on: none. Files: `store.py`, `websocket.py`, `frontend/homekeep-panel.js`, `tests/test_paused.py`. Size: S.

- [x] **Task 2: Import a CSV whose rooms already match**
  - Description: Settings › Import chores: pick a file, see a preview (N chores in M rooms, K duplicates to skip, any row errors with line numbers), press Import, see a summary. This slice requires every room to match an existing area by name.
  - Acceptance:
    - [ ] `importer.parse` reads the real `tody_chores.csv` (126 rows) including quoted notes, paused rows and empty `next_due`; bad rows raise errors naming the line.
    - [ ] `homekeep/import/preview` and `homekeep/import/run` are admin-only; run adds all tasks in one save, skips same-name-same-room duplicates, and a second run adds nothing.
    - [ ] Interval, assignee (person / Anyone / Take turns starting with `currently_with`), next due and paused map as described in the plan.
  - Verify: `pytest tests/test_importer.py tests/test_import_api.py`; mock-panel preview screenshot.
  - Depends on: Task 1. Files: `importer.py`, `websocket.py`, `store.py`, `frontend/homekeep-panel.js`, tests. Size: M.

- [x] **Task 3: Review matches, create missing areas, YAML**
  - Description: The preview lists each source room with a dropdown (suggested area / another area / Create area "<name>" / Skip) and each person name with a dropdown of HA People (or Anyone). YAML files in the transcription's shape import the same way.
  - Acceptance:
    - [ ] Unmatched rooms default to "Create area"; import creates those areas and enables them on the Chores page.
    - [ ] Skipped rooms' chores are not imported and are counted in the summary.
    - [ ] `tody_chores.yaml` previews to the same chores as the CSV (except whose turn, which the YAML lacks).
  - Verify: `pytest tests/test_import_api.py -k mapping`; run against a real HA in the container with two users; screenshots.
  - Depends on: Task 2. Files: `importer.py`, `websocket.py`, `frontend/homekeep-panel.js`, tests. Size: M.

### Checkpoint: Import
- [x] Full suite passes; CI green.
- [x] Averie imports the real Tody file on her Home Assistant: 117 active + 9 paused chores in the right rooms, turns and due dates match Tody.
- [x] Re-importing the same file adds nothing.

## Phase 2: Export

- [x] **Task 4: Export chores as CSV**
  - Description: Settings › Export chores downloads `chores-YYYY-MM-DD.csv` with the import columns, one row per open task (Fixed-schedule and One-off tasks included with extra `type`, `anchor`, `deadline` columns that import understands).
  - Acceptance:
    - [ ] Export → import into an empty install recreates the same tasks (round-trip test).
    - [ ] Names with commas/quotes are escaped correctly.
  - Verify: `pytest tests/test_export.py`; open the file in a spreadsheet.
  - Depends on: Task 2. Files: `importer.py` (or `exporter.py`), `websocket.py`, `frontend/homekeep-panel.js`, tests. Size: S–M.

- [x] **Task 5: Export history as CSV**
  - Description: History screen › Export downloads every check-off (date, time, chore, room, person), newest first, across all yearly files; room history exports just that room.
  - Acceptance:
    - [ ] Includes records from every yearly file; respects the room filter.
    - [ ] Times are in Home Assistant's time zone.
  - Verify: `pytest tests/test_export.py -k history`.
  - Depends on: none (uses v1 history). Files: `history.py`, `websocket.py`, `frontend/homekeep-panel.js`, tests. Size: S.

### Checkpoint: Export
- [ ] Both exports download in a desktop browser and in the Android app (else switch to the signed-URL download, see plan risks).
- [ ] Full suite passes; CI green.

## Phase 3: Ship

- [ ] **Task 6: Docs and release**
  - Description: README section on import/export with the CSV column reference; manifest version 1.1.0; tell Averie to publish the release.
  - Acceptance: README documents every column and the matching rules; CI green.
  - Verify: CI; read-through.
  - Depends on: Tasks 1–5. Files: `README.md`, `manifest.json`. Size: XS.
