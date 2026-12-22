# Implementation Plan: Sort due chores by room

## Overview
Add a Date / Room switch to the Due list on the Chores home page. Date is today's behavior: one list, most overdue first. Room puts the same chores under room headings, so you can clear one room at a time. The choice is remembered on each device.

Earlier plans (v1, import and export) are finished and archived in `tasks/archive/`. There is no separate spec; this plan is based on Averie's request and the current code (1.5.0).

## Architecture Decisions
- **Panel only, no server change.** `homekeep/home` already returns every due chore with `area_id` and `area_name`, sorted by due date then name. The panel regroups that list, so switching is instant and linked apps and widgets are unaffected.
- **Room headings, not just a different order.** Each heading shows the room name and its number of due chores. Rows under a heading drop the room name and keep the assignee's name where it shows today.
- **Order:** rooms A to Z, matching the Rooms grid. Inside a room, keep the server's order (most overdue first). Chores whose area was deleted go last, under "No room". Rooms with nothing due don't appear.
- **Remembered per device** in `localStorage` (`homekeep.dueSort`), so a phone and a wall tablet can differ. Default is Date. If storage is unavailable or holds an unknown value, use Date.
- **Works alongside Mine / Everyone.** The switch changes only the arrangement, never which chores show. It is available to view-only accounts, and to accounts with no linked person (who don't see Mine / Everyone).

## Dependency Graph
```
homekeep/home (existing, unchanged)
  └── Task 1: group by room + switch
        └── Task 2: remember the choice
              └── Task 3: README and version
```

## Task List
Details in `tasks/todo.md`.

### Phase 1: Feature
- Task 1: Switch the Due list between Date and Room
- Task 2: Remember the choice on each device
### Checkpoint: Averie reviews phone and desktop screenshots

### Phase 2: Ship
- Task 3: README and version 1.6.0
### Checkpoint: Released, and checked on Averie's phone

## Risks and Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| Two switches plus the "Due" heading don't fit on a narrow phone | Med | Let the heading row wrap; check at 360 px wide. |
| The page redraws after each check-off and live update, which could reset the switch | Low | Keep the choice in panel state, separate from loaded data; check it survives a check-off and a refresh. |
| The repo has no automated tests for the panel, so CI won't catch a regression here | Low | Drive the real panel file in a browser with sample data for each acceptance point. Adding a JavaScript test setup is out of scope. |

## Out of Scope
- Sorting Completed today, room pages or History.
- A link that opens straight into Room order (such as `/homekeep?sort=room`).

## Open Questions
None block the work. Defaults that are easy to change on review: rooms A to Z (instead of the room with the most overdue chore first), and the choice saved per device (instead of per account).
