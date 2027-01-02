// Loaded by the integration. Store the device ID so entity renames are harmless.
(() => {
  const tag = "avcx-sp548e-card";
  if (customElements.get(tag)) return;

  const presets = [
    ["Accueil", "home", 60, [255, 151, 71]],
    ["Spa", "spa", 38, [25, 218, 199]],
    ["Cinéma", "movie-open", 23, [103, 82, 255]],
    ["Pause", "coffee", 32, [255, 144, 65]],
    ["Nuit", "weather-night", 9, [38, 70, 255]],
    ["Extinction", "power"],
  ];

  function strips(hass) {
    return Object.values(hass.entities || {}).filter(e =>
      e.platform === "avcx_sp548e" && e.device_id && e.entity_id.startsWith("light.")
      && hass.states[e.entity_id]);
  }

  function stack(entity, settings) {
    const buttons = presets.map(([name, icon, brightness, rgb_color]) => ({
      type: "button", name, icon: "mdi:" + icon, icon_height: "32px",
      tap_action: {
        action: "perform-action",
        perform_action: rgb_color ? "light.turn_on" : "light.turn_off",
        target: {entity_id: entity},
        ...(rgb_color ? {data: {brightness, rgb_color}} : {}),
      },
      hold_action: {action: "none"},
    }));
    const cards = [
      {type: "tile", entity, tap_action: {action: "more-info"},
        features: [{type: "light-brightness"}]},
      {type: "grid", columns: 2, square: false, cards: buttons},
    ];
    if (settings.length) cards.push({type: "entities", entities: settings, show_header_toggle: false});
    return {type: "vertical-stack", cards};
  }

  class Editor extends HTMLElement {
    setConfig(config) { this.config = config; this.draw(); }
    set hass(hass) { this.ha = hass; this.draw(); }
    draw() {
      if (!this.config || !this.ha) return;
      const label = document.createElement("label");
      label.textContent = "Lumio · Ruban SP548E ";
      const select = document.createElement("select");
      select.style.cssText = "width:100%;margin-top:8px;border-radius:14px;border:1px solid var(--divider-color);padding:12px;font:inherit;color:inherit;background:var(--card-background-color)";
      select.add(new Option("Choisir un ruban…", ""));
      select.options[0].disabled = true;
      for (const {entity_id: id, device_id: device} of strips(this.ha)) {
        select.add(new Option((this.ha.states[id].attributes.friendly_name || "SP548E") + " · " + id, device));
      }
      select.value = this.config.device || "";
      select.onchange = () => this.dispatchEvent(new CustomEvent("config-changed", {
        bubbles: true, composed: true, detail: {config: {...this.config, device: select.value}},
      }));
      label.append(select);
      this.replaceChildren(label);
    }
  }

  class StripCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode: "open"}).innerHTML = `
        <style>
          :host {display:block;min-width:0}
          article {
            --surface:#fffaf0; --panel:#fffdf7; --text:#102e27; --sub:#50635c;
            --rim:#e8e2d4; --accent:#00634e;
            --sky:radial-gradient(ellipse at 98% 140%,#ff775f 42%,transparent 43%),linear-gradient(115deg,#ffe1a2,#ffbc5f);
            background:var(--surface); color:var(--text); padding:12px;
            border:1px solid var(--rim); border-radius:24px;
          }
          article.night {
            --surface:#070e26; --panel:#101d3c; --text:#f6f7ff; --sub:#bccde6;
            --rim:#31476e; --accent:#82f6d5;
            --sky:radial-gradient(ellipse at bottom right,#8b43d9,transparent 55%),linear-gradient(150deg,#102040 48%,#1881a1 62%,#60eedf 66%,#142549 72%);
          }
          header {display:flex;align-items:center;gap:6px;padding:3px 4px 12px;font-size:20px;font-weight:800;letter-spacing:-.7px}
          small {margin-left:auto;font-size:13px;color:var(--accent);letter-spacing:0}
          section {background:var(--sky);border-radius:18px;display:flex;align-items:center;justify-content:space-between;padding:6px 12px 6px 18px;margin-bottom:10px}
          strong {min-width:0;overflow-wrap:anywhere;font-size:23px;line-height:1.15;letter-spacing:-.6px}
          .night strong {text-shadow:0 1px 5px #071432}
          img {width:32%;max-width:100px;aspect-ratio:1;object-fit:contain;filter:drop-shadow(0 5px 7px #532c963d)}
          .off img {filter:grayscale(.85);opacity:.75}
          slot {display:block;--ha-card-background:var(--panel);--card-background-color:var(--panel);
            --ha-card-border-radius:16px;--ha-card-border-color:var(--rim);--primary-text-color:var(--text);
            --secondary-text-color:var(--sub);--primary-color:var(--accent);--paper-item-icon-color:var(--accent)}
        </style>
        <article><header><svg aria-hidden="true" width="26" height="26" viewBox="0 0 40 40" style="vertical-align:middle;flex:none"><defs><linearGradient id="lumioRibbon" x1="25%" y1="0%" x2="53%" y2="100%"><stop stop-color="#35e7bf"/><stop offset=".45" stop-color="#04ccea"/><stop offset=".74" stop-color="#277afa"/><stop offset="1" stop-color="#9d47fc"/></linearGradient></defs><path d="M17 3C11 9 2 28 3 33Q4 40 21 36C44 42 43 20 24 26L10 31C12 23 25 -1 17 3Z M16 34C32 26 39 31 30 34Q25 36 16 34Z" fill-rule="evenodd" fill="url(#lumioRibbon)"/></svg> Lumio <small></small></header>
        <section><strong></strong><img alt="" src="/avcx_sp548e/pop.png"></section><slot></slot></article>`;
      this.panel = this.shadowRoot.querySelector("article");
    }
    appearance(light) {
      const state = light && this.ha.states[light.entity_id];
      const dark = this.ha.themes?.darkMode ?? matchMedia("(prefers-color-scheme: dark)").matches;
      this.panel.classList.toggle("night", dark);
      this.panel.classList.toggle("off", state?.state !== "on");
      this.panel.querySelector("strong").textContent = state?.attributes.friendly_name || "SP548E";
      const level = state?.attributes.brightness;
      this.panel.querySelector("small").textContent = state?.state === "on"
        ? "Allumé" + (Number.isFinite(level) ? " · " + Math.round(level * 100 / 255) + " %" : "")
        : state?.state === "off" ? "Éteint" : light ? "Hors ligne" : "";
    }
    static getConfigElement() { return document.createElement(tag + "-editor"); }
    static getStubConfig(hass) {
      const devices = strips(hass);
      return devices.length === 1 ? {device: devices[0].device_id} : {};
    }
    getCardSize() { return 10 + (this.rows || 0); }
    setConfig(config) { this.config = config; this.draw(); }
    set hass(hass) { this.ha = hass; this.draw(); }
    draw() {
      if (!this.ha || !this.config) return;
      const {states, entities} = this.ha;
      const light = strips(this.ha).find(e => e.device_id === this.config.device);
      this.appearance(light);
      const ready = id => states[id] && !["unknown", "unavailable"].includes(states[id].state);
      if (!light || !ready(light.entity_id)) {
        this.key = null;
        this.child = null;
        this.textContent = light ? "Ruban indisponible" : "Choisis ton ruban SP548E dans la configuration de la carte.";
        return;
      }
      const rows = Object.values(entities).filter(e =>
        e.platform === "avcx_sp548e" && e.device_id === light.device_id &&
        /^(select|number)\./.test(e.entity_id) && ready(e.entity_id)
      ).map(e => e.entity_id).sort();
      const key = [light.entity_id, ...rows].join("|");
      if (key !== this.key) {
        this.key = key;
        this.rows = rows.length;
        this.child = null;
        this.replaceChildren();
        window.loadCardHelpers().then(helpers => {
          if (this.key !== key) return;
          const child = helpers.createCardElement(stack(light.entity_id, rows));
          child.hass = this.ha;
          this.child = child;
          this.replaceChildren(child);
        }).catch(() => {
          if (this.key !== key) return;
          this.textContent = "Chargement impossible. Actualise Home Assistant.";
          this.key = null;
        });
      } else if (this.child) this.child.hass = this.ha;
    }
  }

  customElements.define(tag + "-editor", Editor);
  customElements.define(tag, StripCard);
  (window.customCards ||= []).push({
    type: tag, name: "Lumio SP548E", preview: true,
    description: "Cinq ambiances, extinction et commandes adaptées au mode du ruban.",
  });
})();
