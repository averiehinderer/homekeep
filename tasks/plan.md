# Implementation Plan: Import and export

## Overview
Let a household bring an existing chore list into Chores (first use: the 126 chores transcribed from Tody, `tody_chores.csv` / `.yaml`), and get their chores and history back out as spreadsheet-friendly files. Import lives under the Chores settings (gear) screen, is admin-only, always shows a preview before changing anything, and never creates duplicates. Export produces a CSV in the same format import reads, so a list can round-trip.

The v1 plan (Tasks 1–14, all done) is archived in `tasks/archive/`.

## Architecture Decisions
- **CSV is the interchange format.** Columns: `room, chore, assignee, currently_with, status, next_due, frequency_days, notes` (the transcribed Tody file already uses these; `frequency_days_suggested` is accepted as an alias). YAML in the transcription's `rooms: → chores:` shape is also accepted on import. No homekeep-specific JSON backup: Home Assistant backups already include `.storage/homekeep.*` for full restores.
- **Parsing happens in Python** (`importer.py`, pure functions, no HA imports) so it can be unit-tested against the real file. The panel uploads the file's text over the websocket; nothing is written until the user confirms.
- **Two-step API:** `homekeep/import/preview` (parse, suggest room → area and name → person matches, count duplicates and errors) then `homekeep/import/run` with the confirmed mapping. Both require an admin user, since import can create areas and add 100+ tasks.
- **Matching:** room and person names match case- and punctuation-insensitively, then by prefix ("Kitchen/Dining" → Kitchen). Unmatched rooms can be mapped to an existing area, created as a new area, or skipped.
- **Every imported chore is a Repeats task.** `frequency_days` becomes a natural interval (7 → 1 week, 30 → 1 month, 182 → 6 months). `Rotate (all)` becomes Take turns between the mapped people, starting with `currently_with`. Empty `next_due` → due today.
- **Duplicates:** a chore with the same name (case-insensitive) in the same target room is skipped, so re-running an import is safe.
- **Paused tasks are a prerequisite.** 9 of the Tody chores are paused, and Chores has no pause yet.
- **Export downloads from the browser** (Blob + download link). Task export uses the import columns; history export is one row per check-off.

## Task List
See `tasks/todo.md`.

### Phase 1: Import
- Task 1: Paused tasks
- Task 2: Import a CSV whose rooms already match (upload → preview → import)
- Task 3: Review room and person matches, create missing areas, YAML files
### Checkpoint: Import the real Tody list on Averie's Home Assistant

### Phase 2: Export
- Task 4: Export chores as CSV (round-trips through import)
- Task 5: Export history as CSV
### Checkpoint: Exports open in a spreadsheet; downloads work in the Android app

### Phase 3: Ship
- Task 6: README, version bump, release notes

## Risks and Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| Blob downloads may not work inside the Android app's WebView | Med | Check at the Phase 2 checkpoint. Fallback: an authenticated HTTP download view using HA's signed paths, which the app hands to Android's downloader. |
| A bad file half-imports | Med | Preview validates every row first; run re-validates and writes all tasks in one save, or none. |
| Room names don't match areas (e.g. "General Jamie", "Averie Office") | Low | Mapping step with create-area and skip options; nothing imports until every room is mapped or skipped. |
| Frequencies in the Tody file are guesses | Low | Imported chores are editable (Task 11 of v1); the preview shows each interval. |
| Large uploads over the websocket | Low | Cap file size at 1 MB (the Tody file is ~10 KB). |

## Open Questions
- Should the 9 paused Tody chores import paused (plan default), or be skipped?
- Export for everyone, or admins only? Plan default: anyone can export; only admins can import.
- Averie may have edited the CSV on the Mac (`~/www/homekeep/data/`). Import works from whichever file is uploaded, so no change needed; just use that copy.
