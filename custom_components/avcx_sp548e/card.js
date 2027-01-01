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
      label.textContent = "Ruban SP548E ";
      const select = document.createElement("select");
      select.style.cssText = "width:100%;padding:12px;font:inherit;color:inherit;background:var(--card-background-color)";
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
    static getConfigElement() { return document.createElement(tag + "-editor"); }
    static getStubConfig(hass) {
      const devices = strips(hass);
      return devices.length === 1 ? {device: devices[0].device_id} : {};
    }
    getCardSize() { return 7 + (this.rows || 0); }
    setConfig(config) { this.config = config; this.draw(); }
    set hass(hass) { this.ha = hass; this.draw(); }
    draw() {
      if (!this.ha || !this.config) return;
      const {states, entities} = this.ha;
      const light = strips(this.ha).find(e => e.device_id === this.config.device);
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
    type: tag, name: "AVCX SP548E", preview: true,
    description: "Cinq ambiances, extinction et commandes adaptées au mode du ruban.",
  });
})();
