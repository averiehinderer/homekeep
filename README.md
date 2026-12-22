# Homekeep Chores

Household chores for Home Assistant: rooms, repeating tasks, and a due list for each person, on a **Chores** page in the sidebar.

## Features

- **Rooms** come from your Home Assistant areas; pick which ones show (gear button).
- **Three kinds of task**
  - **Repeats**: every N days/weeks/months, counted from when it was last done.
  - **Fixed schedule**: every N days/weeks/months from a start date, whenever it was done.
  - **One-off**: with an optional deadline.
- **Who**: anyone, a specific person, or **take turns** between chosen people.
- **Home page**: your due checklist (yours plus unassigned; switch to Everyone), sorted by date or grouped by room (each device remembers which), and today's completions, with Undo.
- **Edit, pause or delete** a task by tapping it in its room. Paused tasks never come due.
- **Import** a chore list from CSV or YAML, and **export** chores or history as CSV (see below).
- **History** of every check-off, overall or per room, kept until you delete it, in one storage file per year. The bin button on a History page deletes one check-off without changing when the chore is next due (to put the chore back on the list, use Undo on the Home page instead). Check-offs also show in the logbook, where they stay.
- **View-only accounts**: an admin can untick an account under gear › Who can change chores, for example for a guest or wall tablet. It can still look and export. New accounts can change chores until you untick them; accounts in Home Assistant's `system-read-only` group never can.
- **Live sync** between phones and browsers.
- **Counters** for widgets: `sensor.chores_<person>_due`, `sensor.chores_<person>_done_today`, and household totals.

## Install

1. In Home Assistant, open the Marketplace (HACS) › ⋮ › **Custom repositories**.
2. Add `https://github.com/averiehinderer/homekeep` with type **Integration**.
3. Install **Homekeep Chores** and restart Home Assistant.
4. Settings › Devices & services › **Add integration** › Homekeep Chores.
5. Link each person's login in Settings › People so the page knows whose list to show.

Requires Home Assistant 2026.2 or newer.

## Home-screen widget (Android)

See [docs/android-widget.md](docs/android-widget.md).

## Links

| Path | Opens |
| --- | --- |
| `/homekeep` | Your due list |
| `/homekeep?list=everyone` | The whole household's due list |
| `/homekeep?room=<area_id>` | One room |

## Import and export

**Import** (admins only): gear › Import chores from a file. You'll see a preview first:
each room in the file is matched to a Home Assistant area (or a new area, or skipped),
and each name to a person. Chores already in a room with the same name are skipped,
so importing the same file twice adds nothing. A file can be up to 1 MB and 2,000 chores;
YAML aliases (`*name`) aren't supported.

**Export** (anyone): gear › Download chores as CSV, or the download button on a History
page (all check-offs, or just that room's). The chores file imports back unchanged.
Text that a spreadsheet would run as a formula (starting with `=`, `+`, `-` or `@`) gets an
apostrophe in front, which import takes off again.

CSV columns (header row required, any order; only `room`, `chore` and how often are needed):

| Column | Meaning |
| --- | --- |
| `room` | Room name, matched to an area |
| `chore` (or `name`) | Chore name |
| `type` | `standard` (repeats, the default), `fixed` (fixed schedule) or `once` (one-off) |
| `every`, `unit` | How often: a number and `days`, `weeks` or `months` |
| `frequency_days` | How often in days, used when `every`/`unit` are empty (7 → 1 week, 30 → 1 month) |
| `assignee` | A person's name, `Anyone`, or `Rotate` to take turns |
| `rotation` | Who takes turns, separated by `;` (empty: everyone) |
| `currently_with` | Whose turn it is now |
| `status` | `paused` imports the chore paused |
| `next_due` | Next due date (`YYYY-MM-DD`); a one-off's deadline. Empty: due today |
| `anchor` | Start date of a fixed schedule |

YAML files use the same fields under `rooms: [{name, chores: [...]}]`.
History exports have `date, time, chore, room, person`, newest first, in Home Assistant's time zone.

## Linked apps

Another app can read and check off chores over Home Assistant's
[WebSocket API](https://developers.home-assistant.io/docs/api/websocket/). Give it its own
Home Assistant account that isn't an administrator and isn't linked to a person, and use a
long-lived access token from that account.

`homekeep/task/complete` takes `task_id` and, optionally:

| Field | Meaning |
| --- | --- |
| `person` | Who did it (`person.<name>`). Only for an account with no person linked; a person's own account can only name itself. |
| `if_due` | The due date you last saw (`YYYY-MM-DD`, or `null` for none). If the chore has moved on, finished, been paused or been deleted since, nothing changes and the error code is `changed`. |
| `done_at` | When it was done, with a time zone (`2027-03-10T21:15:00-08:00`), yesterday or today. History and the next due date use that day. If the chore has been checked off at or after that time, the error code is `changed`. |

Send all three, and a check-off can safely be sent again after a lost connection: it only counts once.

## Data

Stored in Home Assistant's `.storage` folder (included in backups):

- `homekeep.tasks`: room choices and tasks.
- `homekeep.history_<year>`: completed check-offs, about 1.3 MB a year for ~120 chores.

## Develop

```
python3 -m venv .venv && .venv/bin/pip install -r requirements_test.txt
.venv/bin/pytest
```

The panel is a plain web component in `custom_components/homekeep/frontend/` with no build step. See `tasks/plan.md` and `tasks/todo.md`.
