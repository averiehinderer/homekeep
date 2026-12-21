# Android home-screen widget

Shows "4 due · 2 done" on your home screen, with a shortcut next to it that
opens your chore list. Uses the Home Assistant Android app's own widgets, so
there's nothing extra to install.

Replace `averie` below with your person's id (the counters are listed under
Settings › Devices & services › Homekeep Chores).

## 1. Counts widget

1. Long-press an empty spot on the home screen › **Widgets** › **Home Assistant** › **Template**.
2. Template:

   ```jinja
   {{ states('sensor.chores_averie_due') }} due · {{ states('sensor.chores_averie_done_today') }} done
   ```

3. Pick text size and background, then **Add widget**.

Tapping the template widget refreshes it; Android doesn't let it open a page.

## 2. Shortcut that opens your list

1. In the Home Assistant app: **Settings › Companion app › Manage shortcuts**.
2. Under **Pinned shortcuts**: Label `Chores`, Description `Open my chore list`,
   Type **Dashboard**, Path `/homekeep`.
3. Tap **Add to home screen** and drop it beside the widget.

Other paths you can use:

| Path | Opens |
| --- | --- |
| `/homekeep` | Home: your due list (yours + unassigned) |
| `/homekeep?list=everyone` | Home with the whole household's due list |
| `/homekeep?room=<area_id>` | A specific room (area id from Settings › Areas) |

## Household version

```jinja
{{ states('sensor.chores_household_due') }} due · {{ states('sensor.chores_household_done_today') }} done
```
