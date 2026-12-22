# Sort due chores by room: tasks

## Phase 1: Feature

- [x] **Task 1: Switch the Due list between Date and Room**
  - Description: A small Date / Room switch in the Due heading row, styled like Mine / Everyone. Room shows the due chores under room headings; Date is unchanged.
  - Acceptance:
    - [x] Room lists rooms A to Z with a due count each, most overdue first inside a room, "No room" last, and no empty rooms. Both orders contain exactly the same chores.
    - [x] Checking off, Undo, Mine / Everyone and live updates work in Room order and don't switch it back to Date. A room's heading goes when its last due chore is done.
    - [x] The switch can be used by keyboard and keeps focus, room names are real headings and are escaped, and nothing overflows at 360 px wide.
  - Verify: run the real panel file in Chromium with sample data (several rooms, a deleted area, a chore with no deadline, a view-only account, an account with no linked person, nothing due); screenshots at 360 px and desktop width; `pytest` still passes.
  - Depends on: none. Files: `frontend/homekeep-panel.js`. Size: S.

- [x] **Task 2: Remember the choice on each device**
  - Description: Save the switch in `localStorage` and read it when the page opens.
  - Acceptance:
    - [x] Choosing Room and reloading opens in Room order; a device that never chose opens in Date order.
    - [x] Blocked storage or an unknown saved value falls back to Date with no error on the page.
  - Verify: in Chromium, reload after choosing; repeat with storage throwing and with a junk value.
  - Depends on: Task 1. Files: `frontend/homekeep-panel.js`. Size: XS.

### Checkpoint: Feature
- [x] Every acceptance point above checked in the browser; `pytest` passes.
- [ ] Averie has seen the phone and desktop screenshots.

## Phase 2: Ship

- [x] **Task 3: README and version**
  - Description: Mention the Date / Room switch under Home page in the README and set the manifest version to 1.6.0.
  - Acceptance:
    - [x] README describes the switch and that each device remembers it.
    - [ ] Manifest says 1.6.0 and CI is green on the pull request.
  - Verify: CI; read-through.
  - Depends on: Tasks 1 and 2. Files: `README.md`, `manifest.json`. Size: XS.

### Checkpoint: Released
- [ ] Averie merges the pull request and publishes release v1.6.0.
- [ ] Averie checks on their phone that Room order works and is still selected after closing and reopening the app.
