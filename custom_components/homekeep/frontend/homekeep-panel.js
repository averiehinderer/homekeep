// Homekeep Chores panel. Plain web component: no build step.

const STYLE = `
  :host { display: block; min-height: 100%; box-sizing: border-box;
          color: var(--primary-text-color); background: var(--primary-background-color);
          font-family: var(--paper-font-body1_-_font-family, inherit); }
  header { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 12px;
           background: var(--app-header-background-color, var(--primary-color));
           color: var(--app-header-text-color, var(--text-primary-color)); }
  header h1 { flex: 1; font-size: 20px; font-weight: 400; margin: 0; }
  header button { background: none; border: none; color: inherit; cursor: pointer;
                  width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; }
  header button:hover { background: rgba(255,255,255,0.12); }
  main { padding: 16px; }
  h2 { font-size: 14px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.04em;
       color: var(--secondary-text-color); margin: 8px 4px; }
  .card { background: var(--card-background-color); border-radius: var(--ha-card-border-radius, 12px);
          box-shadow: var(--ha-card-box-shadow, none);
          border: 1px solid var(--divider-color); overflow: hidden; margin-bottom: 16px; }
  .row { display: flex; align-items: center; gap: 16px; padding: 12px 16px; min-height: 48px;
         box-sizing: border-box; border-top: 1px solid var(--divider-color); }
  .row:first-child { border-top: none; }
  .row ha-icon { color: var(--secondary-text-color); }
  .row .name { flex: 1; }
  label.row { cursor: pointer; }
  input[type=checkbox] { width: 20px; height: 20px; accent-color: var(--primary-color); margin: 0; }
  .rooms { display: grid; gap: 12px;
           grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); }
  .room { display: flex; flex-direction: column; align-items: center; justify-content: center;
          gap: 8px; height: 112px; padding: 12px; box-sizing: border-box; cursor: pointer;
          background: var(--card-background-color); color: var(--primary-text-color);
          border: 1px solid var(--divider-color); border-radius: var(--ha-card-border-radius, 12px);
          box-shadow: var(--ha-card-box-shadow, none); font: inherit; text-align: center; }
  .room:hover { border-color: var(--primary-color); }
  .room:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .room ha-icon { --mdc-icon-size: 32px; color: var(--primary-color); }
  .room .name { font-size: 15px; line-height: 1.25; width: 100%; overflow: hidden;
                display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
  form.add { display: flex; flex-wrap: wrap; gap: 8px; padding: 12px 16px; align-items: center; }
  form.add input[type=text] { flex: 1 1 200px; }
  form.add input { font: inherit; padding: 10px 12px; border-radius: 8px; min-height: 44px; box-sizing: border-box;
                   border: 1px solid var(--divider-color); background: var(--card-background-color);
                   color: var(--primary-text-color); }
  form.add button { font: inherit; font-weight: 500; padding: 0 20px; min-height: 44px; border: none; border-radius: 8px;
                    background: var(--primary-color); color: var(--text-primary-color); cursor: pointer; }
  form.add button:disabled { opacity: 0.5; cursor: default; }
  .due { font-size: 13px; color: var(--secondary-text-color); white-space: nowrap; }
  .due.overdue { color: var(--error-color); }
  .due.today { color: var(--primary-color); }
  .empty, .error { padding: 16px; color: var(--secondary-text-color); }
  .error { color: var(--error-color); }
  .hint { color: var(--secondary-text-color); font-size: 14px; margin: 0 4px 12px; }
`;

const ICON_BACK = "M20,11V13H8L13.5,18.5L12.08,19.92L4.16,12L12.08,4.08L13.5,5.5L8,11H20Z";
const ICON_COG = "M12,15.5A3.5,3.5 0 0,1 8.5,12A3.5,3.5 0 0,1 12,8.5A3.5,3.5 0 0,1 15.5,12A3.5,3.5 0 0,1 12,15.5M19.43,12.97C19.47,12.65 19.5,12.33 19.5,12C19.5,11.67 19.47,11.34 19.43,11L21.54,9.37C21.73,9.22 21.78,8.95 21.66,8.73L19.66,5.27C19.54,5.05 19.27,4.96 19.05,5.05L16.56,6.05C16.04,5.66 15.5,5.32 14.87,5.07L14.5,2.42C14.46,2.18 14.25,2 14,2H10C9.75,2 9.54,2.18 9.5,2.42L9.13,5.07C8.5,5.32 7.96,5.66 7.44,6.05L4.95,5.05C4.73,4.96 4.46,5.05 4.34,5.27L2.34,8.73C2.21,8.95 2.27,9.22 2.46,9.37L4.57,11C4.53,11.34 4.5,11.67 4.5,12C4.5,12.33 4.53,12.65 4.57,12.97L2.46,14.63C2.27,14.78 2.21,15.05 2.34,15.27L4.34,18.73C4.46,18.95 4.73,19.03 4.95,18.95L7.44,17.94C7.96,18.34 8.5,18.68 9.13,18.93L9.5,21.58C9.54,21.82 9.75,22 10,22H14C14.25,22 14.46,21.82 14.5,21.58L14.87,18.93C15.5,18.67 16.04,18.34 16.56,17.94L19.05,18.95C19.27,19.03 19.54,18.95 19.66,18.73L21.66,15.27C21.78,15.05 21.73,14.78 21.54,14.63L19.43,12.97Z";
const ICON_MENU = "M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z";

const svg = (path) =>
  `<svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor"><path d="${path}"></path></svg>`;

class HomekeepPanel extends HTMLElement {
  constructor() {
    super();
    this._view = "home"; // "home" | "rooms-settings" | "room"
    this._rooms = null;
    this._roomId = null;
    this._tasks = null;
    this._saving = false;
    this._error = null;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._load();
  }

  set narrow(narrow) {
    this._narrow = narrow;
    this._render();
  }

  connectedCallback() {
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
      this.shadowRoot.addEventListener("change", (e) => this._onChange(e));
      this.shadowRoot.addEventListener("submit", (e) => this._onSubmit(e));
    }
    this._render();
  }

  async _load() {
    try {
      const res = await this._hass.callWS({ type: "homekeep/rooms/list" });
      this._rooms = res.rooms;
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  async _saveRooms(areaIds) {
    try {
      const res = await this._hass.callWS({ type: "homekeep/rooms/set", area_ids: areaIds });
      this._rooms = res.rooms;
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
      await this._load();
      return;
    }
    this._render();
  }

  async _openRoom(areaId) {
    this._view = "room";
    this._roomId = areaId;
    this._tasks = null;
    this._render();
    await this._loadTasks();
  }

  async _loadTasks() {
    try {
      const res = await this._hass.callWS({ type: "homekeep/tasks/list", area_id: this._roomId });
      this._tasks = res.tasks;
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  async _onSubmit(e) {
    e.preventDefault();
    const form = e.target;
    if (!form.matches("form.add") || this._saving) return;
    const name = form.elements.name.value.trim();
    if (!name) return;
    const due = form.elements.due.value || null;
    this._saving = true;
    this._render();
    try {
      await this._hass.callWS({ type: "homekeep/task/create", name, area_id: this._roomId, due });
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._saving = false;
    await this._loadTasks();
    this.shadowRoot.querySelector("form.add input[name=name]")?.focus();
  }

  _onClick(e) {
    const btn = e.target.closest("[data-action]");
    if (!btn) return;
    const action = btn.dataset.action;
    if (action === "menu") {
      this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
    } else if (action === "settings") {
      this._view = "rooms-settings";
      this._render();
    } else if (action === "back") {
      this._view = "home";
      this._roomId = null;
      this._tasks = null;
      this._render();
    } else if (action === "room") {
      this._openRoom(btn.dataset.area);
    }
  }

  _onChange(e) {
    const box = e.target.closest("input[data-area]");
    if (!box || !this._rooms) return;
    const enabled = new Set(this._rooms.filter((r) => r.enabled).map((r) => r.area_id));
    if (box.checked) enabled.add(box.dataset.area);
    else enabled.delete(box.dataset.area);
    // Optimistic update so the checkbox doesn't flicker.
    this._rooms = this._rooms.map((r) => ({ ...r, enabled: enabled.has(r.area_id) }));
    this._saveRooms([...enabled]);
  }

  _header() {
    if (this._view === "room") {
      const room = this._rooms?.find((r) => r.area_id === this._roomId);
      return `<header>
        <button data-action="back" aria-label="Back">${svg(ICON_BACK)}</button>
        <h1>${esc(room ? room.name : "Room")}</h1>
      </header>`;
    }
    if (this._view === "rooms-settings") {
      return `<header>
        <button data-action="back" aria-label="Back">${svg(ICON_BACK)}</button>
        <h1>Choose rooms</h1>
      </header>`;
    }
    const menu = this._narrow
      ? `<button data-action="menu" aria-label="Menu">${svg(ICON_MENU)}</button>`
      : "";
    return `<header>
      ${menu}
      <h1>Chores</h1>
      <button data-action="settings" aria-label="Choose rooms" title="Choose rooms">${svg(ICON_COG)}</button>
    </header>`;
  }

  _roomIcon(room) {
    return `<ha-icon icon="${esc(room.icon || "mdi:texture-box")}"></ha-icon>`;
  }

  _home() {
    if (!this._rooms) return `<div class="empty">Loading…</div>`;
    const rooms = this._rooms.filter((r) => r.enabled);
    if (!rooms.length) {
      return `<h2>Rooms</h2><div class="card"><div class="empty">No rooms yet. Use the settings button to choose which areas show up here.</div></div>`;
    }
    const buttons = rooms
      .map(
        (r) => `<button class="room" data-action="room" data-area="${esc(r.area_id)}">
          ${this._roomIcon(r)}<span class="name">${esc(r.name)}</span>
        </button>`
      )
      .join("");
    return `<h2>Rooms</h2><div class="rooms">${buttons}</div>`;
  }

  _room() {
    const form = `<form class="add" autocomplete="off">
        <input type="text" name="name" placeholder="Add a task, like “Wipe counters”" maxlength="100"
               aria-label="Task name" required ${this._saving ? "disabled" : ""}>
        <input type="date" name="due" value="${todayIso()}" aria-label="Due date" ${this._saving ? "disabled" : ""}>
        <button type="submit" ${this._saving ? "disabled" : ""}>Add</button>
      </form>`;
    let list;
    if (!this._tasks) list = `<div class="empty">Loading…</div>`;
    else if (!this._tasks.length) list = `<div class="empty">No tasks in this room yet.</div>`;
    else
      list = this._tasks
        .map((t) => {
          const d = dueLabel(t.due);
          return `<div class="row"><span class="name">${esc(t.name)}</span><span class="due ${d.cls}">${esc(d.text)}</span></div>`;
        })
        .join("");
    return `<div class="card">${form}</div><h2>Tasks</h2><div class="card">${list}</div>`;
  }

  _settings() {
    if (!this._rooms) return `<div class="empty">Loading…</div>`;
    if (!this._rooms.length) {
      return `<div class="card"><div class="empty">Home Assistant has no areas yet. Add some under Settings › Areas.</div></div>`;
    }
    const rows = this._rooms
      .map(
        (r) => `<label class="row">
          ${this._roomIcon(r)}
          <span class="name">${esc(r.name)}</span>
          <input type="checkbox" data-area="${esc(r.area_id)}" ${r.enabled ? "checked" : ""}>
        </label>`
      )
      .join("");
    return `<p class="hint">Rooms come from your Home Assistant areas. Pick the ones that should appear on the Chores page.</p>
      <div class="card">${rows}</div>`;
  }

  _render() {
    if (!this.shadowRoot) return;
    const typed = this.shadowRoot.querySelector("form.add input[name=name]")?.value;
    const typedDue = this.shadowRoot.querySelector("form.add input[name=due]")?.value;
    const body =
      this._view === "rooms-settings" ? this._settings() : this._view === "room" ? this._room() : this._home();
    const error = this._error ? `<div class="error">${esc(this._error)}</div>` : "";
    this.shadowRoot.innerHTML = `<style>${STYLE}</style>${this._header()}<main>${error}${body}</main>`;
    // Keep what was typed while saving; clear it once the task is added.
    if (this._saving && typed !== undefined) {
      this.shadowRoot.querySelector("form.add input[name=name]").value = typed;
      this.shadowRoot.querySelector("form.add input[name=due]").value = typedDue;
    }
  }
}

function todayIso() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function dueLabel(due) {
  if (!due) return { text: "", cls: "" };
  const days = Math.round((Date.parse(due) - Date.parse(todayIso())) / 86400000);
  if (days === 0) return { text: "Due today", cls: "today" };
  if (days === 1) return { text: "Tomorrow", cls: "" };
  if (days > 1) return { text: `In ${days} days`, cls: "" };
  if (days === -1) return { text: "1 day overdue", cls: "overdue" };
  return { text: `${-days} days overdue`, cls: "overdue" };
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

customElements.define("homekeep-panel", HomekeepPanel);
