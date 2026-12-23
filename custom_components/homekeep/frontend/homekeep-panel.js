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
           grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); }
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
  form.add { display: flex; flex-direction: column; gap: 10px; padding: 12px 16px; }
  form.add .line { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  form.add input[data-field=name] { flex: 1 1 0; min-width: 0; }
  form.add input, form.add select { font: inherit; padding: 8px 12px; border-radius: 8px; min-height: 44px;
                   box-sizing: border-box; border: 1px solid var(--divider-color);
                   background: var(--card-background-color); color: var(--primary-text-color); }
  form.add input[type=number] { width: 80px; }
  form.add .lbl { color: var(--secondary-text-color); }
  form.add .hint-inline { font-size: 13px; }
  form.add button.primary { font: inherit; font-weight: 500; padding: 0 20px; min-height: 44px; border: none;
                    border-radius: 8px; background: var(--primary-color); color: var(--text-primary-color); cursor: pointer; }
  form.add button:disabled { opacity: 0.5; cursor: default; }
  .seg { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 8px; overflow: hidden; }
  .seg button { font: inherit; font-size: 14px; padding: 0 12px; min-height: 40px; border: none; cursor: pointer;
                background: none; color: var(--primary-text-color); border-left: 1px solid var(--divider-color); }
  .seg button:first-child { border-left: none; }
  .seg button.on { background: var(--primary-color); color: var(--text-primary-color); }
  .columns { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; align-items: start; }
  .columns section { min-width: 0; }
  @media (max-width: 600px) { .columns { grid-template-columns: 1fr; gap: 0; } }
  .scrim { position: fixed; inset: 0; background: rgba(0,0,0,0.4); z-index: 10; }
  .dialog { position: fixed; z-index: 11; left: 50%; top: 50%; transform: translate(-50%, -50%);
            width: min(360px, calc(100vw - 32px)); box-sizing: border-box; padding: 20px 24px 12px;
            background: var(--card-background-color); color: var(--primary-text-color);
            border-radius: var(--ha-dialog-border-radius, 16px); box-shadow: 0 8px 24px rgba(0,0,0,0.3); }
  .dialog h3 { margin: 0 0 8px; font-size: 18px; font-weight: 500; }
  .dialog p { margin: 0 0 16px; color: var(--secondary-text-color); min-height: 1em; }
  .dialog .actions { display: flex; justify-content: flex-end; gap: 8px; }
  .dialog button { font: inherit; font-weight: 500; min-height: 40px; padding: 0 16px; border-radius: 8px;
                   border: none; cursor: pointer; background: none; color: var(--primary-color); }
  .dialog button.primary { background: var(--primary-color); color: var(--text-primary-color); }
  .chip { display: inline-flex; align-items: center; gap: 6px; padding: 0 12px; min-height: 36px; border-radius: 18px;
          border: 1px solid var(--divider-color); cursor: pointer; font-size: 14px; }
  .chip.on { border-color: var(--primary-color); background: rgba(3,169,244,0.08); }
  .chip input { width: 16px; height: 16px; }
  .warn { color: var(--error-color); }
  .more { display: flex; justify-content: center; margin: 8px 0 24px; }
  .more button { font: inherit; font-weight: 500; min-height: 40px; padding: 0 20px; border-radius: 8px; cursor: pointer;
                 border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-color); }
  .row .box { display: flex; align-items: center; cursor: pointer; padding: 12px; margin: -12px; }
  .edit-btn { flex: 1; text-align: left; background: none; border: none; padding: 0; font: inherit;
              color: inherit; cursor: pointer; }
  .undo { font: inherit; font-size: 13px; font-weight: 500; background: none; border: none; cursor: pointer;
          color: var(--primary-color); padding: 4px 8px; margin-right: -8px; }
  .row .del { flex: none; display: grid; place-items: center; width: 44px; height: 44px; margin: -8px -12px -8px -8px;
              padding: 0; background: none; border: none; border-radius: 50%; cursor: pointer; color: var(--secondary-text-color); }
  .row .del:hover { color: var(--error-color); }
  .row .del svg { width: 20px; height: 20px; }
  form.edit .lbl.fixed { width: 80px; flex: none; }
  form.edit label.line input, form.edit label.line select { flex: 1 1 0; min-width: 0; }
  form.edit label.line { flex-wrap: nowrap; }
  .actions-line { margin-top: 8px; }
  .actions-line .spacer { flex: 1; }
  form.add button.ghost { font: inherit; font-weight: 500; min-height: 44px; padding: 0 16px; border: none; border-radius: 8px;
                          background: none; color: var(--primary-color); cursor: pointer; }
  form.add button.danger { font: inherit; font-weight: 500; min-height: 44px; padding: 0 16px; border-radius: 8px; cursor: pointer;
                           background: none; color: var(--error-color); border: 1px solid var(--error-color); }
  .dialog button.danger-fill { background: var(--error-color); }
  .room.warn-room { color: var(--error-color); border-color: var(--error-color); }
  .room.warn-room svg { width: 32px; height: 32px; }
  .row.paused .edit-btn { color: var(--secondary-text-color); }
  .paused-box { color: var(--secondary-text-color); }
  .paused-box svg { width: 20px; height: 20px; }
  form.edit label.line input.switch { flex: none; width: 20px; height: 20px; min-height: 0; }
  .link-row { width: 100%; background: none; border: none; font: inherit; color: inherit; text-align: left; cursor: pointer; }
  .link-row svg, .file-row svg { color: var(--secondary-text-color); }
  .filebtn { font-weight: 500; color: var(--primary-color); white-space: nowrap; }
  .map-row select { font: inherit; padding: 8px 12px; border-radius: 8px; min-height: 44px; max-width: 55%;
                    border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
  .import-actions { display: flex; justify-content: flex-end; margin-bottom: 24px; }
  .import-actions button, .import-done button { font: inherit; font-weight: 500; min-height: 44px; padding: 0 20px; border: none;
                    border-radius: 8px; background: var(--primary-color); color: var(--text-primary-color); cursor: pointer; }
  .import-actions button:disabled { opacity: 0.5; cursor: default; }
  .import-done { padding: 20px; }
  .import-done h3 { margin: 0 0 8px; font-size: 18px; font-weight: 500; }
  .import-done p { margin: 0 0 16px; color: var(--secondary-text-color); }
  .h2row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .due-head { flex-wrap: wrap; min-height: 32px; margin-bottom: 8px; }
  .due-head h2 { margin: 0 4px; }
  .due-head .switches { display: flex; flex-wrap: wrap; gap: 8px; }
  .row .sub:empty { display: none; }
  .group { margin: 0; padding: 10px 16px; font-size: 14px; font-weight: 500; color: var(--primary-text-color);
           background: var(--secondary-background-color); border-top: 1px solid var(--divider-color); }
  .group:first-child { border-top: none; }
  .group .count { color: var(--secondary-text-color); font-weight: 400; }
  .seg.small button { min-height: 30px; font-size: 13px; padding: 0 10px; }
  .row.check { cursor: pointer; }
  .row.busy { opacity: 0.5; }
  .row.done .name { color: var(--secondary-text-color); }
  .row.done .t { text-decoration: line-through; }
  .row .sub { font-size: 13px; color: var(--secondary-text-color); margin-top: 2px; }
  .due { font-size: 13px; color: var(--secondary-text-color); white-space: nowrap; }
  .due.overdue { color: var(--error-color); }
  .due.today { color: var(--primary-color); }
  .empty, .error { padding: 16px; color: var(--secondary-text-color); }
  .error { color: var(--error-color); }
  .hint { color: var(--secondary-text-color); font-size: 14px; margin: 0 4px 12px; }
`;

const ICON_BACK = "M20,11V13H8L13.5,18.5L12.08,19.92L4.16,12L12.08,4.08L13.5,5.5L8,11H20Z";
const ICON_COG = "M12,15.5A3.5,3.5 0 0,1 8.5,12A3.5,3.5 0 0,1 12,8.5A3.5,3.5 0 0,1 15.5,12A3.5,3.5 0 0,1 12,15.5M19.43,12.97C19.47,12.65 19.5,12.33 19.5,12C19.5,11.67 19.47,11.34 19.43,11L21.54,9.37C21.73,9.22 21.78,8.95 21.66,8.73L19.66,5.27C19.54,5.05 19.27,4.96 19.05,5.05L16.56,6.05C16.04,5.66 15.5,5.32 14.87,5.07L14.5,2.42C14.46,2.18 14.25,2 14,2H10C9.75,2 9.54,2.18 9.5,2.42L9.13,5.07C8.5,5.32 7.96,5.66 7.44,6.05L4.95,5.05C4.73,4.96 4.46,5.05 4.34,5.27L2.34,8.73C2.21,8.95 2.27,9.22 2.46,9.37L4.57,11C4.53,11.34 4.5,11.67 4.5,12C4.5,12.33 4.53,12.65 4.57,12.97L2.46,14.63C2.27,14.78 2.21,15.05 2.34,15.27L4.34,18.73C4.46,18.95 4.73,19.03 4.95,18.95L7.44,17.94C7.96,18.34 8.5,18.68 9.13,18.93L9.5,21.58C9.54,21.82 9.75,22 10,22H14C14.25,22 14.46,21.82 14.5,21.58L14.87,18.93C15.5,18.67 16.04,18.34 16.56,17.94L19.05,18.95C19.27,19.03 19.54,18.95 19.66,18.73L21.66,15.27C21.78,15.05 21.73,14.78 21.54,14.63L19.43,12.97Z";
const ICON_HISTORY = "M13.5,8H12V13L16.28,15.54L17,14.33L13.5,12.25V8M13,3A9,9 0 0,0 4,12H1L4.96,16.03L9,12H6A7,7 0 0,1 13,5A7,7 0 0,1 20,12A7,7 0 0,1 13,19C11.07,19 9.32,18.21 8.06,16.94L6.64,18.36C8.27,20 10.5,21 13,21A9,9 0 0,0 22,12A9,9 0 0,0 13,3";
const ICON_MENU = "M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z";

const NO_ROOM = "_no_room";
const DUE_SORT_KEY = "homekeep.dueSort";
const ICON_DOWNLOAD = "M5,20H19V18H5M19,9H15V3H9V9H5L12,16L19,9Z";
const ICON_CHEVRON = "M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z";
const ICON_PAUSE = "M14,19H18V5H14M6,19H10V5H6V19Z";
const ICON_DELETE = "M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z";
const ICON_ALERT = "M13,14H11V10H13M13,18H11V16H13M1,21H23L12,2L1,21Z";

const svg = (path) =>
  `<svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor"><path d="${path}"></path></svg>`;

class HomekeepPanel extends HTMLElement {
  constructor() {
    super();
    this._view = "home"; // "home" | "rooms-settings" | "room"
    this._rooms = null;
    this._roomId = null;
    this._tasks = null;
    this._homeData = null; // { today, me, due, completed_today }
    this._people = [];
    this._history = null; // { records, more, loading }
    this._historyArea = null;
    this._accounts = null; // admins only, loaded with the settings page
    this._backTo = "home";
    this._me = null;
    this._canEdit = true; // false for view-only accounts; the server enforces it
    this._everyone = false;
    this._dueSort = loadDueSort(); // "date" | "room"
    this._completing = new Set();
    this._saving = false;
    this._confirmId = null;
    this._confirmRecord = null; // history record waiting for a yes to delete
    this._error = null;
    this._form = newForm();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._applyUrl();
      this._load();
    }
    this._subscribe();
  }

  // Deep links for widgets and app shortcuts:
  //   /homekeep?list=everyone   Home with the whole household's due list
  //   /homekeep?room=<area_id>  straight into a room
  _applyUrl() {
    const params = new URLSearchParams(window.location.search);
    if (params.get("list") === "everyone") this._everyone = true;
    if (params.get("list") === "mine") this._everyone = false;
    const room = params.get("room");
    if (room) this._openRoom(room);
  }

  // Live updates: Home Assistant sends an event whenever chores, rooms or
  // people change (from any device), and the page reloads what it shows.
  async _subscribe() {
    if (this._unsub || this._subscribing || !this._hass || !this.isConnected) return;
    this._subscribing = true;
    try {
      this._unsub = await this._hass.connection.subscribeMessage(() => this._refreshSoon(), {
        type: "homekeep/subscribe",
      });
      console.info("homekeep: live updates on");
      // The phone app drops the connection when it goes to the background and
      // reconnects when reopened. Updates sent in between are lost, so catch up
      // every time the connection comes back.
      this._conn = this._hass.connection;
      this._onReconnect ??= () => this._refreshSoon();
      this._conn.addEventListener("ready", this._onReconnect);
    } catch (err) {
      console.warn("homekeep: live updates unavailable", err);
    }
    this._subscribing = false;
  }

  _refreshSoon() {
    clearTimeout(this._refreshTimer);
    this._refreshTimer = setTimeout(() => this._refresh(), 250);
  }

  async _refresh() {
    if (!this._hass) return;
    if (this._view === "room" || this._view === "edit") await this._loadTasks();
    if (this._view === "history") await this._reloadHistory();
    if (this._view === "rooms-settings") await this._loadAccounts();
    await this._load();
  }

  // Safety net in case a live update is ever missed: refresh once a minute
  // while the page is on screen.
  _startPolling() {
    clearInterval(this._pollTimer);
    this._pollTimer = setInterval(() => {
      if (document.visibilityState === "visible" && !this._saving && !this._confirmId && !this._confirmRecord) this._refresh();
    }, 60000);
  }

  _scheduleMidnight() {
    clearTimeout(this._midnightTimer);
    const now = new Date();
    const next = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 0, 0, 5);
    this._midnightTimer = setTimeout(() => {
      this._refresh();
      this._scheduleMidnight();
    }, next - now);
  }

  disconnectedCallback() {
    if (this._unsub) {
      this._unsub();
      this._unsub = null;
    }
    if (this._conn && this._onReconnect) {
      this._conn.removeEventListener("ready", this._onReconnect);
      this._conn = null;
    }
    window.removeEventListener("focus", this._onVisible);
    window.removeEventListener("pageshow", this._onVisible);
    clearTimeout(this._midnightTimer);
    clearTimeout(this._refreshTimer);
    clearInterval(this._pollTimer);
    document.removeEventListener("visibilitychange", this._onVisible);
  }

  set narrow(narrow) {
    this._narrow = narrow;
    this._render();
  }

  connectedCallback() {
    this._onVisible ??= () => {
      if (document.visibilityState === "visible") this._refreshSoon();
    };
    document.addEventListener("visibilitychange", this._onVisible);
    // The app's WebView doesn't always report visibility changes; these cover it.
    window.addEventListener("focus", this._onVisible);
    window.addEventListener("pageshow", this._onVisible);
    this._scheduleMidnight();
    this._startPolling();
    if (this._hass) {
      this._applyUrl();
      this._subscribe();
      this._refresh(); // catch up on anything missed while away
    }
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
      this.shadowRoot.addEventListener("change", (e) => this._onChange(e));
      this.shadowRoot.addEventListener("submit", (e) => this._onSubmit(e));
      this.shadowRoot.addEventListener("input", (e) => this._onInput(e));
      this.shadowRoot.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && (this._confirmId || this._confirmDelete || this._confirmRecord)) {
          this._confirmId = null;
          this._confirmRecord = null;
          this._confirmDelete = false;
          this._render();
        }
      });
    }
    this._render();
  }

  async _load() {
    try {
      const [rooms, home, people] = await Promise.all([
        this._hass.callWS({ type: "homekeep/rooms/list" }),
        this._hass.callWS({ type: "homekeep/home", everyone: this._everyone }),
        this._hass.callWS({ type: "homekeep/people" }),
      ]);
      this._rooms = rooms.rooms;
      this._people = people.people;
      this._me = people.me;
      this._canEdit = people.can_edit;
      if (this._form.who === null) this._form.who = this._people.length > 1 ? "rotate" : "anyone";
      this._homeData = home;
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  async _loadAccounts() {
    if (!this._hass?.user?.is_admin) return;
    try {
      this._accounts = (await this._hass.callWS({ type: "homekeep/accounts/list" })).accounts;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  async _setCanEdit(userId, canEdit) {
    // Optimistic update so the checkbox doesn't flicker.
    this._accounts = this._accounts.map((a) => (a.user_id === userId ? { ...a, can_edit: canEdit } : a));
    try {
      const res = await this._hass.callWS({ type: "homekeep/accounts/set", user_id: userId, can_edit: canEdit });
      this._accounts = res.accounts;
      this._error = null;
    } catch (err) {
      await this._loadAccounts();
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

  _onInput(e) {
    const field = e.target.closest("form.add [data-field]");
    if (!field || field.type === "checkbox") return;
    this._form[field.dataset.field] = field.value;
  }

  _assignPayload() {
    const who = this._form.who || "anyone";
    if (who === "anyone") return { mode: who };
    if (who === "rotate") return { mode: "rotate", people: this._rotationMembers() };
    return { mode: "person", person: who };
  }

  _rotationMembers() {
    const picked = this._form.rotation;
    return this._people.map((p) => p.entity_id).filter((e) => !picked || picked.includes(e));
  }

  _personName(entityId) {
    return this._people.find((p) => p.entity_id === entityId)?.name || entityId;
  }

  _whoLabel(t) {
    const mode = t.assign?.mode || "anyone";
    if (mode === "anyone") return "Anyone";
    const name = t.assignee === this._me ? "you" : this._personName(t.assignee);
    return mode === "rotate" ? (name === "you" ? "Your turn" : `${name}'s turn`) : cap(name);
  }

  _recurrencePayload() {
    const f = this._form;
    if (f.type === "once") return { type: "once" };
    const rec = { type: f.type, every: parseInt(f.every, 10), unit: f.unit };
    if (f.type === "fixed") rec.anchor = f.anchor;
    return rec;
  }

  async _openHistory(areaId) {
    this._backTo = this._view === "room" ? "room" : "home";
    this._view = "history";
    this._historyArea = areaId || null;
    this._history = null;
    this._render();
    await this._loadHistory(false);
  }

  async _loadHistory(more) {
    const prev = more && this._history ? this._history.records : [];
    const last = prev[prev.length - 1];
    if (this._history) this._history.loading = true;
    this._render();
    try {
      const res = await this._hass.callWS({
        type: "homekeep/history",
        limit: 50,
        area_id: this._historyArea,
        before: last ? [last.completed_at, last.id] : null,
      });
      this._history = { records: [...prev, ...res.records], more: res.more, loading: false };
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
      if (this._history) this._history.loading = false;
    }
    this._render();
  }

  // Refresh the records on screen, including any "Show older" pages.
  async _reloadHistory() {
    const area = this._historyArea;
    const want = Math.max(50, this._history?.records.length || 0);
    const records = [];
    let more = true;
    try {
      while (more && records.length < want) {
        const last = records[records.length - 1];
        const res = await this._hass.callWS({
          type: "homekeep/history",
          limit: Math.min(200, want - records.length),
          area_id: area,
          before: last ? [last.completed_at, last.id] : null,
        });
        records.push(...res.records);
        more = res.more;
      }
      // Left the page, or loaded more, while this was on its way.
      if (this._view !== "history" || this._historyArea !== area) return;
      if ((this._history?.records.length || 0) > want) return;
      this._history = { records, more, loading: false };
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  async _deleteRecord(record) {
    this._confirmRecord = null;
    this._render();
    let error = null;
    try {
      await this._hass.callWS({ type: "homekeep/history/delete", record_id: record.id, date: record.date });
      if (this._history) this._history.records = this._history.records.filter((r) => r.id !== record.id);
    } catch (err) {
      error = err.message || String(err);
    }
    await this._refresh();
    if (error) {
      this._error = error;
      this._render();
    }
  }

  async _onSubmit(e) {
    e.preventDefault();
    const form = e.target;
    if (!form.matches("form.add") || this._saving) return;
    if (this._view === "edit") {
      this._saveEdit();
      return;
    }
    const name = this._form.name.trim();
    if (!name) return;
    this._saving = true;
    this._render();
    let ok = false;
    try {
      await this._hass.callWS({
        type: "homekeep/task/create",
        name,
        area_id: this._roomId,
        recurrence: this._recurrencePayload(),
        deadline: this._form.type === "once" && this._form.deadline ? this._form.deadline : null,
        assign: this._assignPayload(),
      });
      this._error = null;
      ok = true;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._saving = false;
    if (ok) {
      // Keep the chosen type and interval for the next task; clear the name.
      this._form = { ...this._form, name: "", deadline: "" };
    }
    await this._loadTasks();
    this.shadowRoot.querySelector("form.add input[data-field=name]")?.focus();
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
      this._loadAccounts();
    } else if (action === "back" && this._view === "history" && this._backTo === "room") {
      this._view = "room";
      this._history = null;
      this._render();
      this._loadTasks();
    } else if (action === "export-tasks") {
      this._export({ type: "homekeep/export/tasks" });
    } else if (action === "export-history") {
      this._export({ type: "homekeep/export/history", ...(this._historyArea ? { area_id: this._historyArea } : {}) });
    } else if (action === "open-import") {
      this._view = "import";
      this._import = { rooms: {}, people: {} };
      this._render();
    } else if (action === "import-run") {
      this._importRun();
    } else if ((action === "back" && this._view === "import") || action === "import-finish") {
      const done = this._import?.result;
      this._import = null;
      this._view = done ? "home" : "rooms-settings";
      this._render();
      this._load();
    } else if (action === "back" && this._view === "edit") {
      this._closeEdit();
    } else if (action === "edit") {
      this._openEdit(btn.dataset.task);
    } else if (action === "delete") {
      this._confirmDelete = true;
      this._render();
    } else if (action === "delete-yes") {
      this._deleteTask();
    } else if (action === "undo") {
      btn.disabled = true;
      this._undo(btn.dataset.record, btn.dataset.date);
    } else if (action === "delete-record") {
      this._confirmRecord = this._history?.records.find((r) => r.id === btn.dataset.record) || null;
      this._render();
      this.shadowRoot.querySelector(".dialog [data-action=confirm-no]")?.focus();
    } else if (action === "delete-record-yes") {
      this._deleteRecord(this._confirmRecord);
    } else if (action === "history") {
      this._openHistory(btn.dataset.area);
    } else if (action === "more-history") {
      this._loadHistory(true);
    } else if (action === "back") {
      this._view = "home";
      this._roomId = null;
      this._tasks = null;
      this._history = null;
      this._form = { ...newForm(), who: this._people.length > 1 ? "rotate" : "anyone" };
      this._render();
      this._load();
    } else if (action === "room") {
      this._openRoom(btn.dataset.area);
    } else if (action === "confirm-yes") {
      const id = this._confirmId;
      this._confirmId = null;
      this._complete(id);
    } else if (action === "confirm-no") {
      this._confirmId = null;
      this._confirmRecord = null;
      this._confirmDelete = false;
      this._render();
    } else if (action === "everyone") {
      this._everyone = btn.dataset.value === "1";
      this._load();
    } else if (action === "due-sort") {
      this._dueSort = btn.dataset.value;
      saveDueSort(this._dueSort);
      this._render();
      this.shadowRoot.querySelector("[data-action=due-sort].on")?.focus();
    } else if (action === "type") {
      this._form.type = btn.dataset.type;
      this._render();
    }
  }

  async _complete(taskId) {
    if (this._completing.has(taskId)) return;
    this._completing.add(taskId);
    this._render();
    try {
      await this._hass.callWS({ type: "homekeep/task/complete", task_id: taskId });
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._completing.delete(taskId);
    if (this._view === "room") await this._loadTasks();
    await this._load();
  }

  _onChange(e) {
    if (e.target.matches?.("input[data-import-file]")) {
      this._onImportFile(e.target);
      return;
    }
    const mapRoom = e.target.closest("select[data-map-room]");
    const mapPerson = e.target.closest("select[data-map-person]");
    if (mapRoom || mapPerson) {
      if (mapRoom) this._import.rooms[mapRoom.dataset.mapRoom] = mapRoom.value;
      else this._import.people[mapPerson.dataset.mapPerson] = mapPerson.value;
      this._importPreview();
      return;
    }
    const account = e.target.closest("input[data-account]");
    if (account) {
      this._setCanEdit(account.dataset.account, account.checked);
      return;
    }
    const who = e.target.closest("select[data-field=who]");
    if (who) {
      // Show or hide the people taking turns right away.
      this._form.who = who.value;
      this._render();
      return;
    }
    const pausedBox = e.target.closest("input[data-field=paused]");
    if (pausedBox) {
      this._form.paused = pausedBox.checked;
      return;
    }
    const member = e.target.closest("input[data-member]");
    if (member) {
      const set = new Set(this._rotationMembers());
      if (member.checked) set.add(member.dataset.member);
      else set.delete(member.dataset.member);
      this._form.rotation = [...set];
      this._render();
      return;
    }
    const done = e.target.closest("input[data-complete]");
    if (done) {
      if (!done.checked) return;
      if (this._view === "room") {
        // In a room, ask first: these are often not due yet.
        done.checked = false;
        this._confirmId = done.dataset.complete;
        this._render();
        this.shadowRoot.querySelector(".dialog [data-action=confirm-yes]")?.focus();
      } else {
        this._complete(done.dataset.complete);
      }
      return;
    }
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
    if (this._view === "edit") {
      return `<header>
        <button data-action="back" aria-label="Back">${svg(ICON_BACK)}</button>
        <h1>Edit task</h1>
      </header>`;
    }
    if (this._view === "history") {
      const room = this._historyArea && this._rooms?.find((r) => r.area_id === this._historyArea);
      return `<header>
        <button data-action="back" aria-label="Back">${svg(ICON_BACK)}</button>
        <h1>${room ? `${esc(room.name)} history` : "History"}</h1>
        <button data-action="export-history" aria-label="Download history as CSV" title="Download history as CSV"
          ${this._exporting ? "disabled" : ""}>${svg(ICON_DOWNLOAD)}</button>
      </header>`;
    }
    if (this._view === "room") {
      const room = this._rooms?.find((r) => r.area_id === this._roomId);
      if (this._roomId === NO_ROOM) {
        return `<header>
          <button data-action="back" aria-label="Back">${svg(ICON_BACK)}</button>
          <h1>No room</h1>
        </header>`;
      }
      return `<header>
        <button data-action="back" aria-label="Back">${svg(ICON_BACK)}</button>
        <h1>${esc(room ? room.name : "Room")}</h1>
        <button data-action="history" data-area="${esc(this._roomId)}" aria-label="Room history" title="Room history">${svg(ICON_HISTORY)}</button>
      </header>`;
    }
    if (this._view === "rooms-settings") {
      return `<header>
        <button data-action="back" aria-label="Back">${svg(ICON_BACK)}</button>
        <h1>Settings</h1>
      </header>`;
    }
    if (this._view === "import") {
      return `<header>
        <button data-action="back" aria-label="Back">${svg(ICON_BACK)}</button>
        <h1>Import chores</h1>
      </header>`;
    }
    const menu = this._narrow
      ? `<button data-action="menu" aria-label="Menu">${svg(ICON_MENU)}</button>`
      : "";
    return `<header>
      ${menu}
      <h1>Chores</h1>
      <button data-action="history" aria-label="History" title="History">${svg(ICON_HISTORY)}</button>
      <button data-action="settings" aria-label="Settings" title="Settings">${svg(ICON_COG)}</button>
    </header>`;
  }

  _roomIcon(room) {
    return `<ha-icon icon="${esc(room.icon || "mdi:texture-box")}"></ha-icon>`;
  }

  _checkRow(t, sub, editable = false) {
    const d = dueLabel(t.due);
    const busy = this._completing.has(t.id);
    if (!this._canEdit) {
      const due = t.paused ? { text: "Paused", cls: "" } : d;
      return `<div class="row ${t.paused ? "paused" : ""}">
        <div class="name">${esc(t.name)}<div class="sub">${esc(sub)}</div></div>
        <span class="due ${due.cls}">${esc(due.text)}</span>
      </div>`;
    }
    if (editable) {
      const box = t.paused
        ? `<span class="box paused-box" title="Paused">${svg(ICON_PAUSE)}</span>`
        : `<label class="box"><input type="checkbox" data-complete="${esc(t.id)}" ${busy ? "checked disabled" : ""}
               aria-label="Mark ${esc(t.name)} done"></label>`;
      const due = t.paused ? { text: "Paused", cls: "" } : d;
      return `<div class="row ${busy ? "busy" : ""} ${t.paused ? "paused" : ""}">
        ${box}
        <button class="name edit-btn" data-action="edit" data-task="${esc(t.id)}" aria-label="Edit ${esc(t.name)}">
          ${esc(t.name)}<div class="sub">${esc(sub)}</div></button>
        <span class="due ${due.cls}">${esc(due.text)}</span>
      </div>`;
    }
    return `<label class="row check ${busy ? "busy" : ""}">
      <input type="checkbox" data-complete="${esc(t.id)}" ${busy ? "checked disabled" : ""}
             aria-label="Mark ${esc(t.name)} done">
      <div class="name">${esc(t.name)}<div class="sub">${esc(sub)}</div></div>
      <span class="due ${d.cls}">${esc(d.text)}</span>
    </label>`;
  }

  _rotationPicker(dis) {
    const members = this._rotationMembers();
    const chips = this._people
      .map(
        (p) => `<label class="chip ${members.includes(p.entity_id) ? "on" : ""}">
          <input type="checkbox" data-member="${esc(p.entity_id)}" ${members.includes(p.entity_id) ? "checked" : ""} ${dis}>
          ${esc(p.entity_id === this._me ? `${p.name} (me)` : p.name)}
        </label>`
      )
      .join("");
    const warn = members.length ? "" : `<span class="lbl hint-inline warn">Pick at least one person</span>`;
    return `<div class="line"><span class="lbl">Between</span>${chips}${warn}</div>`;
  }

  _mineToggle() {
    const b = (val, label) =>
      `<button type="button" role="radio" aria-checked="${this._everyone === (val === "1")}"
               class="${this._everyone === (val === "1") ? "on" : ""}" data-action="everyone" data-value="${val}">${label}</button>`;
    return `<div class="seg small" role="radiogroup" aria-label="Whose tasks">${b("0", "Mine")}${b("1", "Everyone")}</div>`;
  }

  _sortToggle() {
    const b = (val, label) =>
      `<button type="button" role="radio" aria-checked="${this._dueSort === val}"
               class="${this._dueSort === val ? "on" : ""}" data-action="due-sort" data-value="${val}">${label}</button>`;
    return `<div class="seg small" role="radiogroup" aria-label="Sort due chores by">${b("date", "Date")}${b("room", "Room")}</div>`;
  }

  _dueRows(due) {
    const who = (t) => (t.assignee && t.assignee !== this._me ? this._personName(t.assignee) : "");
    if (this._dueSort !== "room") {
      return due.map((t) => this._checkRow(t, `${t.area_name || ""}${who(t) ? ` · ${who(t)}` : ""}`)).join("");
    }
    return groupByRoom(due)
      .map(
        (g) => `<h3 class="group">${esc(g.name)} <span class="count">· ${g.tasks.length}</span></h3>
          ${g.tasks.map((t) => this._checkRow(t, who(t))).join("")}`
      )
      .join("");
  }

  _home() {
    if (!this._rooms || !this._homeData) return `<div class="empty">Loading…</div>`;
    const h = this._homeData;
    const due = h.due.length
      ? this._dueRows(h.due)
      : `<div class="empty">Nothing due. Nice work.</div>`;
    const doneRows = h.completed_today
      .map(
        (r) => `<div class="row done">
          <input type="checkbox" checked disabled aria-label="Done">
          <div class="name"><span class="t">${esc(r.task_name)}</span><div class="sub">${esc(r.area_name || "")}</div></div>
          <span class="due">${esc(timeLabel(r.completed_at))}</span>
          ${this._canEdit ? `<button class="undo" data-action="undo" data-record="${esc(r.id)}" data-date="${esc(r.date)}"
                  aria-label="Undo ${esc(r.task_name)}">Undo</button>` : ""}
        </div>`
      )
      .join("");
    const completed = h.completed_today.length
      ? doneRows
      : `<div class="empty">Nothing checked off yet today.</div>`;

    const rooms = this._rooms.filter((r) => r.enabled);
    const noRoom = h.no_room_count
      ? `<button class="room warn-room" data-action="room" data-area="${NO_ROOM}">
          ${svg(ICON_ALERT)}<span class="name">No room · ${h.no_room_count}</span>
        </button>`
      : "";
    const roomGrid = rooms.length || noRoom
      ? `<div class="rooms">${rooms
          .map(
            (r) => `<button class="room" data-action="room" data-area="${esc(r.area_id)}">
              ${this._roomIcon(r)}<span class="name">${esc(r.name)}</span>
            </button>`
          )
          .join("")}${noRoom}</div>`
      : `<div class="card"><div class="empty">No rooms yet. Use the settings button to choose which areas show up here.</div></div>`;

    return `${this._viewOnlyHint()}<div class="columns">
        <section>
          <div class="h2row due-head"><h2>Due · ${h.due.length}</h2>
            <div class="switches">${this._sortToggle()}${this._me ? this._mineToggle() : ""}</div></div>
          <div class="card">${due}</div>
        </section>
        <section><div class="h2row due-head"><h2>Completed today · ${h.completed_today.length}</h2></div><div class="card">${completed}</div></section>
      </div>
      <h2>Rooms</h2>${roomGrid}`;
  }

  _viewOnlyHint() {
    return this._canEdit ? "" : `<p class="hint">This account can look at chores but not change them.</p>`;
  }

  // Fields shared by the add form (in a room) and the edit page.
  _taskFields(f, dis, edit) {
    const typeBtn = (type, label) =>
      `<button type="button" role="radio" aria-checked="${f.type === type}" data-action="type" data-type="${type}"
               class="${f.type === type ? "on" : ""}" ${dis}>${label}</button>`;
    const unitSelect = `<select data-field="unit" aria-label="Unit" ${dis}>
        ${["days", "weeks", "months"].map((u) => `<option value="${u}" ${f.unit === u ? "selected" : ""}>${u}</option>`).join("")}
      </select>`;
    const every = `<span class="lbl">Every</span>
      <input type="number" data-field="every" min="1" max="3650" value="${esc(f.every)}" aria-label="Repeat every" required ${dis}>
      ${unitSelect}`;
    let options;
    if (f.type === "standard") {
      options = `${every}<span class="lbl hint-inline">after it's done</span>`;
    } else if (f.type === "fixed") {
      options = `${every}<span class="lbl">starting</span>
        <input type="date" data-field="anchor" value="${esc(f.anchor)}" aria-label="Start date" required ${dis}>`;
    } else {
      options = `<span class="lbl">Deadline</span>
        <input type="date" data-field="deadline" value="${esc(f.deadline)}" aria-label="Deadline (optional)" ${dis}>
        <span class="lbl hint-inline">optional</span>`;
    }
    const blocked = dis || (f.who === "rotate" && !this._rotationMembers().length) ? "disabled" : "";
    const nameLine = edit
      ? `<label class="line"><span class="lbl fixed">Name</span>
          <input type="text" data-field="name" value="${esc(f.name)}" maxlength="100" aria-label="Task name" required ${dis}></label>
         <label class="line"><span class="lbl fixed">Room</span>
          <select data-field="area" aria-label="Room" ${dis}>
            ${(this._rooms || []).some((r) => r.area_id === f.area) ? "" : `<option value="" selected disabled>Pick a room</option>`}
            ${(this._rooms || []).map((r) => `<option value="${esc(r.area_id)}" ${f.area === r.area_id ? "selected" : ""}>${esc(r.name)}</option>`).join("")}
          </select></label>`
      : `<div class="line">
          <input type="text" data-field="name" value="${esc(f.name)}" placeholder="Add a task, like “Wipe counters”"
                 maxlength="100" aria-label="Task name" required ${dis}>
          <button type="submit" class="primary" ${blocked}>Add</button>
        </div>`;
    const dueLine =
      edit && f.type !== "once"
        ? `<label class="line"><span class="lbl fixed">Next due</span>
            <input type="date" data-field="due" value="${esc(f.due)}" aria-label="Next due date" ${dis}></label>`
        : "";
    const pausedLine = edit
      ? `<label class="line"><span class="lbl fixed">Paused</span>
          <input type="checkbox" data-field="paused" class="switch" ${f.paused ? "checked" : ""} ${dis}>
          <span class="lbl hint-inline">Paused tasks never come due</span></label>`
      : "";
    const buttons = edit
      ? `<div class="line actions-line">
          <button type="button" class="danger" data-action="delete" ${dis}>Delete</button>
          <span class="spacer"></span>
          <button type="button" class="ghost" data-action="back" ${dis}>Cancel</button>
          <button type="submit" class="primary" ${blocked}>Save</button>
        </div>`
      : "";
    return `${nameLine}
        <div class="line">
          <div class="seg" role="radiogroup" aria-label="Task type">
            ${typeBtn("standard", "Repeats")}${typeBtn("fixed", "Fixed schedule")}${typeBtn("once", "One-off")}
          </div>
        </div>
        <div class="line options">${options}</div>
        ${dueLine}
        <div class="line">
          <span class="lbl ${edit ? "fixed" : ""}">Who</span>
          <select data-field="who" aria-label="Who does it" ${dis}>
            <option value="anyone" ${f.who === "anyone" ? "selected" : ""}>Anyone</option>
            ${this._people.length > 1 ? `<option value="rotate" ${f.who === "rotate" ? "selected" : ""}>Take turns</option>` : ""}
            ${this._people
              .map((p) => `<option value="${esc(p.entity_id)}" ${f.who === p.entity_id ? "selected" : ""}>${esc(p.entity_id === this._me ? `${p.name} (me)` : p.name)}</option>`)
              .join("")}
          </select>
        </div>
        ${f.who === "rotate" ? this._rotationPicker(dis) : ""}
        ${pausedLine}
        ${buttons}`;
  }

  _room() {
    const dis = this._saving ? "disabled" : "";
    const form = !this._canEdit
      ? this._viewOnlyHint()
      : this._roomId === NO_ROOM
        ? `<p class="hint">These tasks were in rooms that have since been deleted from Home Assistant. Tap one to move it to another room.</p>`
        : `<div class="card"><form class="add" autocomplete="off">${this._taskFields(this._form, dis, false)}</form></div>`;
    let list;
    if (!this._tasks) list = `<div class="empty">Loading…</div>`;
    else if (!this._tasks.length) list = `<div class="empty">No tasks in this room yet.</div>`;
    else
      list = this._tasks
        .map((t) => this._checkRow(t, `${scheduleLabel(t.recurrence)} · ${this._whoLabel(t)}`, true))
        .join("");
    return `${form}<h2>Tasks${this._canEdit ? " · tap one to edit" : ""}</h2><div class="card">${list}</div>`;
  }

  _editView() {
    const dis = this._saving ? "disabled" : "";
    return `<div class="card"><form class="add edit" autocomplete="off">${this._taskFields(this._form, dis, true)}</form></div>`;
  }

  _openEdit(taskId) {
    const t = this._tasks?.find((x) => x.id === taskId);
    if (!t) return;
    const rec = t.recurrence || { type: "once" };
    const mode = t.assign?.mode || "anyone";
    this._addForm = this._form;
    this._form = {
      name: t.name,
      area: t.area_id,
      type: rec.type,
      every: String(rec.every || 1),
      unit: rec.unit || "weeks",
      anchor: rec.anchor || t.due || todayIso(),
      deadline: rec.type === "once" ? t.due || "" : "",
      due: rec.type === "once" ? "" : t.due || "",
      who: mode === "person" ? t.assign.person : mode,
      rotation: mode === "rotate" ? t.assign.people || null : null,
      paused: !!t.paused,
    };
    this._editId = taskId;
    this._view = "edit";
    this._render();
  }

  _closeEdit() {
    this._view = "room";
    this._editId = null;
    this._form = this._addForm || newForm();
    this._render();
    this._loadTasks();
  }

  async _saveEdit() {
    const f = this._form;
    if (!f.name.trim()) return;
    if (!(this._rooms || []).some((r) => r.area_id === f.area)) {
      this._error = "Pick a room for this task.";
      this._render();
      return;
    }
    this._saving = true;
    this._render();
    try {
      await this._hass.callWS({
        type: "homekeep/task/update",
        task_id: this._editId,
        name: f.name,
        area_id: f.area,
        recurrence: this._recurrencePayload(),
        deadline: f.type === "once" && f.deadline ? f.deadline : null,
        due: f.type !== "once" && f.due ? f.due : null,
        assign: this._assignPayload(),
        paused: !!f.paused,
      });
      this._error = null;
      this._saving = false;
      this._closeEdit();
    } catch (err) {
      this._error = err.message || String(err);
      this._saving = false;
      this._render();
    }
  }

  async _deleteTask() {
    const id = this._editId;
    this._confirmDelete = false;
    this._saving = true;
    this._render();
    try {
      await this._hass.callWS({ type: "homekeep/task/delete", task_id: id });
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._saving = false;
    this._closeEdit();
  }

  async _undo(recordId, date) {
    try {
      await this._hass.callWS({ type: "homekeep/task/undo", record_id: recordId, date });
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    await this._refresh();
  }

  _historyView() {
    const h = this._history;
    if (!h) return `<div class="empty">Loading…</div>`;
    if (!h.records.length) return `<div class="card"><div class="empty">Nothing checked off yet.</div></div>`;
    const groups = [];
    for (const r of h.records) {
      const g = groups[groups.length - 1];
      if (g && g.date === r.date) g.items.push(r);
      else groups.push({ date: r.date, items: [r] });
    }
    const body = groups
      .map((g) => {
        const rows = g.items
          .map((r) => {
            const who = r.person ? (r.person === this._me ? "You" : this._personName(r.person) || r.person_name) : "";
            const sub = [this._historyArea ? null : r.area_name, who].filter(Boolean).join(" · ");
            return `<div class="row">
              <div class="name">${esc(r.task_name)}<div class="sub">${esc(sub)}</div></div>
              <span class="due">${esc(timeLabel(r.completed_at))}</span>
              ${this._canEdit ? `<button class="del" data-action="delete-record" data-record="${esc(r.id)}" title="Delete from history"
                      aria-label="Delete ${esc(r.task_name)} from history">${svg(ICON_DELETE)}</button>` : ""}
            </div>`;
          })
          .join("");
        return `<h2>${esc(dayHeading(g.date))} · ${g.items.length}</h2><div class="card">${rows}</div>`;
      })
      .join("");
    const more = h.more
      ? `<div class="more"><button data-action="more-history" ${h.loading ? "disabled" : ""}>${h.loading ? "Loading…" : "Show older"}</button></div>`
      : "";
    return body + more;
  }

  _dialog() {
    if (this._confirmDelete) {
      return `<div class="scrim" data-action="confirm-no"></div>
        <div class="dialog" role="alertdialog" aria-modal="true" aria-labelledby="dlg-title">
          <h3 id="dlg-title">Delete “${esc(this._form.name)}”?</h3>
          <p>It won't come due again. Its past check-offs stay in History.</p>
          <div class="actions">
            <button data-action="confirm-no">Cancel</button>
            <button class="primary danger-fill" data-action="delete-yes">Delete</button>
          </div>
        </div>`;
    }
    if (this._confirmRecord) {
      const r = this._confirmRecord;
      return `<div class="scrim" data-action="confirm-no"></div>
        <div class="dialog" role="alertdialog" aria-modal="true" aria-labelledby="dlg-title">
          <h3 id="dlg-title">Delete “${esc(r.task_name)}” from history?</h3>
          <p>${esc(dayHeading(r.date))}, ${esc(timeLabel(r.completed_at))}. This can't be undone. The chore's next due date stays the same.</p>
          <div class="actions">
            <button data-action="confirm-no">Cancel</button>
            <button class="primary danger-fill" data-action="delete-record-yes">Delete</button>
          </div>
        </div>`;
    }
    if (!this._confirmId) return "";
    const t = this._tasks?.find((x) => x.id === this._confirmId);
    if (!t) return "";
    const d = dueLabel(t.due);
    let when = "";
    if (d.cls === "overdue") when = `It's ${d.text}.`;
    else if (d.cls === "today") when = "It's due today.";
    else if (t.due) when = `It's not due until ${longDate(t.due)}.`;
    return `<div class="scrim" data-action="confirm-no"></div>
      <div class="dialog" role="alertdialog" aria-modal="true" aria-labelledby="dlg-title">
        <h3 id="dlg-title">Mark “${esc(t.name)}” done?</h3>
        <p>${esc(when)}</p>
        <div class="actions">
          <button data-action="confirm-no">Cancel</button>
          <button class="primary" data-action="confirm-yes">Mark done</button>
        </div>
      </div>`;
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
          <input type="checkbox" data-area="${esc(r.area_id)}" ${r.enabled ? "checked" : ""} ${this._canEdit ? "" : "disabled"}>
        </label>`
      )
      .join("");
    return `${this._viewOnlyHint()}<h2>Rooms</h2>
      <p class="hint">Rooms come from your Home Assistant areas. Pick the ones that should appear on the Chores page.</p>
      <div class="card">${rows}</div>
      ${this._accountsCard()}
      ${this._importCard()}
      <h2>Export</h2>
      <div class="card"><button class="row link-row" data-action="export-tasks" ${this._exporting ? "disabled" : ""}>
        <span class="name">Download chores as CSV<div class="sub">Opens in a spreadsheet, and can be imported again</div></span>
        ${svg(ICON_DOWNLOAD)}</button></div>`;
  }

  _accountsCard() {
    if (!this._hass?.user?.is_admin || !this._accounts) return "";
    const rows = this._accounts
      .map((a) => {
        const fixed = a.is_admin || a.read_only;
        const sub = a.is_admin
          ? "Administrator, can always change chores"
          : a.read_only
            ? "Read-only in Home Assistant"
            : a.can_edit
              ? "Can change chores"
              : "View only";
        return `<label class="row">
          <span class="name">${esc(a.name)}<div class="sub">${sub}</div></span>
          <input type="checkbox" data-account="${esc(a.user_id)}" ${a.can_edit ? "checked" : ""} ${fixed ? "disabled" : ""}>
        </label>`;
      })
      .join("");
    return `<h2>Who can change chores</h2>
      <p class="hint">Untick an account to make it view only: it can look at chores but not add, edit or check them off.</p>
      <div class="card">${rows}</div>`;
  }

  _importCard() {
    if (!this._hass?.user?.is_admin) return "";
    return `<h2>Import</h2>
      <div class="card"><button class="row link-row" data-action="open-import">
        <span class="name">Import chores from a file<div class="sub">CSV or YAML, for example a list copied from another chore app</div></span>
        ${svg(ICON_CHEVRON)}</button></div>`;
  }

  // Import

  _importView() {
    const im = this._import;
    if (im.result) {
      const r = im.result;
      const extra = [
        r.duplicates ? `${r.duplicates} already existed` : "",
        r.skipped ? `${r.skipped} in skipped rooms` : "",
        r.create_areas.length ? `New areas: ${r.create_areas.map(esc).join(", ")}` : "",
      ].filter(Boolean);
      return `<div class="card"><div class="import-done">
        <h3>Added ${plural(r.added, "chore")}</h3>
        ${extra.length ? `<p>${extra.join(" · ")}</p>` : ""}
        <button class="primary" data-action="import-finish">Done</button>
      </div></div>`;
    }
    const pick = `<div class="card"><label class="row file-row">
        <span class="name">${im.fileName ? esc(im.fileName) : "Choose a CSV or YAML file"}
          <div class="sub">Columns: room, chore, frequency_days, assignee, currently_with, next_due, status</div></span>
        <span class="filebtn">${im.fileName ? "Change" : "Choose file"}</span>
        <input type="file" data-import-file accept=".csv,.yaml,.yml,.txt,text/csv,text/plain" hidden>
      </label></div>`;
    if (im.error) return `${pick}<div class="error">${esc(im.error)}</div>`;
    const pv = im.preview;
    if (!pv) return pick + (im.busy ? `<div class="empty">Reading…</div>` : "");

    const areaOpts = (this._rooms || [])
      .map((a) => [a.area_id, a.name]);
    const roomRows = pv.rooms
      .map((r) => {
        const opts = [
          ...areaOpts,
          ["create", `New area “${r.name}”`],
          ["skip", "Don't import"],
        ];
        return `<label class="row map-row"><span class="name">${esc(r.name)}<div class="sub">${plural(r.count, "chore")}</div></span>
          <select data-map-room="${esc(r.name)}" ${im.busy ? "disabled" : ""}>
            ${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === r.match ? "selected" : ""}>${esc(l)}</option>`).join("")}
          </select></label>`;
      })
      .join("");
    const peopleRows = pv.people
      .map((p) => {
        const opts = [...this._people.map((x) => [x.entity_id, x.name]), ["", "Anyone"]];
        return `<label class="row map-row"><span class="name">${esc(p.name)}<div class="sub">${plural(p.count, "chore")}</div></span>
          <select data-map-person="${esc(p.name)}" ${im.busy ? "disabled" : ""}>
            ${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === p.match ? "selected" : ""}>${esc(l)}</option>`).join("")}
          </select></label>`;
      })
      .join("");
    const facts = [
      `${plural(pv.total, "chore")} in ${plural(pv.rooms.length, "room")}`,
      pv.paused ? `${pv.paused} paused` : "",
      pv.duplicates ? `${pv.duplicates} already here, will be skipped` : "",
      pv.skipped ? `${pv.skipped} in rooms you're not importing` : "",
    ].filter(Boolean);
    return `${pick}
      <p class="hint">${facts.join(" · ")}</p>
      <h2>Rooms</h2>
      <p class="hint">Pick the Home Assistant area for each room in the file.</p>
      <div class="card">${roomRows}</div>
      ${pv.people.length ? `<h2>People</h2>
      <p class="hint">Chores that rotate take turns among everyone in Home Assistant, starting with whoever's turn it was.</p>
      <div class="card">${peopleRows}</div>` : ""}
      <div class="import-actions">
        <button class="primary" data-action="import-run" ${im.busy || !pv.new ? "disabled" : ""}>
          ${im.busy ? "Working…" : pv.new ? `Import ${plural(pv.new, "chore")}` : "Nothing new to import"}</button>
      </div>`;
  }

  async _export(msg) {
    if (this._exporting) return;
    this._exporting = true;
    this._render();
    try {
      const res = await this._hass.callWS(msg);
      const blob = new Blob([res.csv], { type: "text/csv;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = res.filename;
      this.shadowRoot.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._exporting = false;
    this._render();
  }

  async _importPreview() {
    const im = this._import;
    im.busy = true;
    this._render();
    try {
      im.preview = await this._hass.callWS({
        type: "homekeep/import/preview", text: im.text, rooms: im.rooms, people: im.people,
      });
      im.error = null;
    } catch (err) {
      im.preview = null;
      im.error = err.message || String(err);
    }
    im.busy = false;
    this._render();
  }

  async _importRun() {
    const im = this._import;
    im.busy = true;
    this._render();
    try {
      im.result = await this._hass.callWS({
        type: "homekeep/import/run", text: im.text, rooms: im.rooms, people: im.people,
      });
      im.error = null;
    } catch (err) {
      im.error = err.message || String(err);
    }
    im.busy = false;
    this._render();
  }

  _onImportFile(input) {
    const file = input.files?.[0];
    if (!file) return;
    if (file.size > 1_000_000) {
      this._import = { fileName: file.name, error: "That file is too big (1 MB at most).", rooms: {}, people: {} };
      this._render();
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      this._import = { fileName: file.name, text: String(reader.result), rooms: {}, people: {} };
      this._importPreview();
    };
    reader.onerror = () => {
      this._import = { fileName: file.name, error: "Couldn't read that file.", rooms: {}, people: {} };
      this._render();
    };
    reader.readAsText(file);
  }

  _render() {
    if (!this.shadowRoot) return;
    // Re-rendering replaces the DOM; keep focus and caret in the field being typed in.
    const active = this.shadowRoot.activeElement;
    const field = active?.dataset?.field;
    let caret = null;
    try {
      caret = field && active.selectionStart != null ? [active.selectionStart, active.selectionEnd] : null;
    } catch (_) {
      caret = null; // some input types don't support selection
    }
    const body =
      this._view === "rooms-settings"
        ? this._settings()
        : this._view === "room"
          ? this._room()
          : this._view === "history"
            ? this._historyView()
            : this._view === "edit"
              ? this._editView()
              : this._view === "import"
                ? this._importView()
                : this._home();
    const error = this._error ? `<div class="error">${esc(this._error)}</div>` : "";
    this.shadowRoot.innerHTML = `<style>${STYLE}</style>${this._header()}<main>${error}${body}</main>${this._dialog()}`;
    if (field) {
      const el = this.shadowRoot.querySelector(`[data-field="${field}"]`);
      if (el && !el.disabled) {
        el.focus();
        if (caret) {
          try {
            el.setSelectionRange(caret[0], caret[1]);
          } catch (_) {}
        }
      }
    }
  }
}

function plural(n, word) {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

function todayIso() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function dayHeading(iso) {
  const days = Math.round((Date.parse(todayIso()) - Date.parse(iso)) / 86400000);
  if (days === 0) return "Today";
  if (days === 1) return "Yesterday";
  const d = new Date(`${iso}T00:00`);
  const sameYear = d.getFullYear() === new Date().getFullYear();
  return d.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric", year: sameYear ? undefined : "numeric" });
}

function longDate(iso) {
  return new Date(`${iso}T00:00`).toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
}

function timeLabel(iso) {
  return new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
}

function cap(s) {
  return s ? s[0].toUpperCase() + s.slice(1) : s;
}

function newForm() {
  // rotation: null = everyone; otherwise the person entity ids taking turns.
  return { name: "", type: "standard", every: "1", unit: "weeks", anchor: todayIso(), deadline: "", who: null, rotation: null };
}

function everyText(rec) {
  const unit = rec.every === 1 ? rec.unit.replace(/s$/, "") : rec.unit;
  return rec.every === 1 ? `Every ${unit}` : `Every ${rec.every} ${unit}`;
}

function scheduleLabel(rec) {
  if (!rec || rec.type === "once") return "One-off";
  if (rec.type === "standard") return everyText(rec);
  const start = new Date(`${rec.anchor}T00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  return `${everyText(rec)}, fixed from ${start}`;
}

// Rooms A to Z, chores without a room last. Inside a room the order is kept.
function groupByRoom(tasks) {
  const groups = new Map();
  for (const t of tasks) {
    const key = t.area_name ? t.area_id : NO_ROOM;
    if (!groups.has(key)) groups.set(key, { key, name: t.area_name || "No room", tasks: [] });
    groups.get(key).tasks.push(t);
  }
  return [...groups.values()].sort(
    (a, b) => (a.key === NO_ROOM) - (b.key === NO_ROOM) || a.name.localeCompare(b.name)
  );
}

// How the Due list is sorted is remembered on each device. Storage can be
// blocked, in which case the choice lasts until the page is closed.
function loadDueSort() {
  try {
    return localStorage.getItem(DUE_SORT_KEY) === "room" ? "room" : "date";
  } catch (_) {
    return "date";
  }
}

function saveDueSort(value) {
  try {
    localStorage.setItem(DUE_SORT_KEY, value);
  } catch (_) {
    // not remembered
  }
}

function dueLabel(due) {
  if (!due) return { text: "No deadline", cls: "" };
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
