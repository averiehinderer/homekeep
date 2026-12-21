# Homekeep Chores

Household chores for Home Assistant: rooms, repeating tasks, and a due list for each person, on a **Chores** page in the sidebar.

## Features

- **Rooms** come from your Home Assistant areas; pick which ones show (gear button).
- **Three kinds of task**
  - **Repeats**: every N days/weeks/months, counted from when it was last done.
  - **Fixed schedule**: every N days/weeks/months from a start date, whenever it was done.
  - **One-off**: with an optional deadline.
- **Who**: anyone, a specific person, or **take turns** between chosen people.
- **Home page**: your due checklist (yours plus unassigned; switch to Everyone) and today's completions, with Undo.
- **Edit or delete** a task by tapping it in its room.
- **History** of every check-off, overall or per room, kept permanently in one storage file per year. Check-offs also show in the logbook.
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
