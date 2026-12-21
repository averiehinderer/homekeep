// Homekeep Chores panel. Plain web component: no build step.
class HomekeepPanel extends HTMLElement {
  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  set narrow(narrow) {
    this._narrow = narrow;
    this._render();
  }

  connectedCallback() {
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this._render();
  }

  _render() {
    if (!this.shadowRoot) return;
    const name = this._hass?.user?.name ?? "";
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; padding: 16px; color: var(--primary-text-color);
                background: var(--primary-background-color); min-height: 100%; box-sizing: border-box; }
        h1 { font-size: 24px; font-weight: 400; margin: 0 0 8px; }
        p { color: var(--secondary-text-color); margin: 0; }
      </style>
      <h1>Chores</h1>
      <p>${name ? `Hi ${escapeHtml(name)}. ` : ""}Nothing here yet.</p>
    `;
  }
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

customElements.define("homekeep-panel", HomekeepPanel);
