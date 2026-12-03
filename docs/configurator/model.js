/* Pure configuration operations; usable offline and in Node tests. */
(function (root) {
  "use strict";
  const PRESETS = ["clock","host","spotify","codex","claude","agents","weather","status","gif","cpu","ram","rain"];
  const DEFAULTS = {
  "screens": [
    "clock",
    "host",
    "spotify",
    "codex",
    "claude",
    "agents",
    "weather",
    "status"
  ],
  "auto_rotate": true,
  "rotation_seconds": 15,
  "screen_rotation_seconds": {
    "clock": 9,
    "host": 5,
    "spotify": 30,
    "codex": 5,
    "claude": 5,
    "agents": 5,
    "weather": 5,
    "status": 10,
    "gif": 30,
    "morning": 10,
    "system_monitor": 5,
    "music_weather": 9
  },
  "screen_refresh_seconds": {
    "clock": 1,
    "host": 3,
    "spotify": 3,
    "codex": 10,
    "claude": 5,
    "agents": 5,
    "weather": 10,
    "status": 5,
    "gif": 3
  },
  "codex": {
    "refresh_seconds": 60
  },
  "weather": {
    "latitude": 1.3521,
    "longitude": 103.8198,
    "refresh_seconds": 900
  },
  "spotify": {
    "client_id_env": "SPOTIFY_CLIENT_ID",
    "refresh_seconds": 3
  },
  "layouts": {
    "morning": {
      "layout": "horizontal",
      "widgets": [
        "clock",
        "weather"
      ],
      "show_battery": true
    },
    "system_monitor": {
      "layout": "vertical",
      "widgets": [
        "cpu",
        "ram"
      ],
      "show_battery": true
    },
    "music_weather": {
      "layout": "horizontal",
      "widgets": [
        "spotify",
        "weather"
      ],
      "show_battery": true
    }
  },
  "show_battery": true,
  "buttons": {
    "upper_left": "previous",
    "upper_right": "next",
    "lower_left": "lock",
    "lower_right": "shortcut",
    "shortcut_screen": "clock",
    "shortcut_seconds": 10
  }
};
  const MODES = {full: 1, horizontal: 2, vertical: 2};
  const own = (object, key) => Object.prototype.hasOwnProperty.call(object, key);
  const clone = value => JSON.parse(JSON.stringify(value));
  const object = value => value && typeof value === "object" && !Array.isArray(value);
  const numeric = (value, fallback, min, max) => {
    if (value === "" || value === null || typeof value === "boolean") return fallback;
    const n = Number(value);
    return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : fallback;
  };
  function validLayout(spec) {
    return object(spec) && own(MODES, spec.layout) && Array.isArray(spec.widgets) &&
      spec.widgets.length === MODES[spec.layout] && spec.widgets.every(w => PRESETS.includes(w)) &&
      (spec.layout === "full" || (!spec.widgets.includes("gif") && spec.widgets.filter(w => w === "spotify").length <= 1));
  }
  function layout(config, name) {
    if (PRESETS.includes(name)) return {layout:"full", widgets:[name], show_battery:name !== "gif"};
    if (object(config.layouts) && own(config.layouts, name) && validLayout(config.layouts[name])) return config.layouts[name];
    return null;
  }
  function normalize(raw) {
    if (!object(raw)) throw new Error("Configuration must be a JSON object.");
    const result = clone(raw);
    if (!own(result, "screens")) result.screens = clone(DEFAULTS.screens);
    if (!Array.isArray(result.screens) || !result.screens.every(s => typeof s === "string")) throw new Error("screens must be a list of names.");
    for (const key of ["layouts","screen_rotation_seconds","screen_refresh_seconds"]) {
      if (!own(result, key) || result[key] === null) result[key] = {};
      else if (!object(result[key])) throw new Error(key + " must be an object.");
    }
    result.rotation_seconds = numeric(result.rotation_seconds, 15, 2, 86400);
    result.auto_rotate = result.auto_rotate !== false;
    return result;
  }
  const BUTTON_ACTIONS = ["previous","next","lock","shortcut","refresh","previous_track","next_track","play_pause","legacy"];
  const BUTTON_KEYS = ["upper_left","upper_right","lower_left","lower_right"];
  function buttonSettings(config) {
    const raw = object(config.buttons) ? config.buttons : {};
    const result = Object.fromEntries(BUTTON_KEYS.map(key => [key, BUTTON_ACTIONS.includes(raw[key]) ? raw[key] : "legacy"]));
    result.shortcut_screen = typeof raw.shortcut_screen === "string" ? raw.shortcut_screen : "clock";
    result.shortcut_seconds = numeric(raw.shortcut_seconds,10,2,300);
    return result;
  }
  function batteryVisible(config, spec) {
    return !!spec && config.show_battery !== false && spec.show_battery !== false && !spec.widgets.includes("gif");
  }
  function duration(config, name) {
    return numeric(own(config.screen_rotation_seconds,name) ? config.screen_rotation_seconds[name] : undefined,
      numeric(config.rotation_seconds,15,2,86400),2,86400);
  }
  function refresh(config, name) {
    const spec = layout(config, name);
    const defaults = {clock:1,host:3,spotify:3,codex:10,claude:5,agents:5,weather:10,status:5,gif:3,cpu:3,ram:3,rain:10};
    const fallback = spec ? Math.min(...spec.widgets.map(w => numeric(config.screen_refresh_seconds[w],defaults[w],1,25))) : 1;
    return numeric(own(config.screen_refresh_seconds,name) ? config.screen_refresh_seconds[name] : undefined, fallback,1,25);
  }
  function newName(config, requested) {
    const name = String(requested).trim();
    if (!/^[A-Za-z][A-Za-z0-9_-]{0,47}$/.test(name) || PRESETS.includes(name) ||
        ["__proto__","constructor","prototype"].includes(name) || config.screens.includes(name) || own(config.layouts,name))
      throw new Error("Use a unique name (letters, digits, underscores or hyphens).");
    return name;
  }
  function addCustom(config, requested) {
    const name = newName(config,requested);
    config.layouts[name] = {layout:"horizontal", widgets:["clock","weather"],show_battery:true};
    config.screens.push(name);
    return name;
  }
  function rename(config, from, requested) {
    if (from === requested) return from;
    const to = newName(config,requested);
    if (!own(config.layouts,from)) throw new Error("Only custom layouts can be renamed.");
    config.layouts[to] = config.layouts[from]; delete config.layouts[from];
    config.screens = config.screens.map(n => n === from ? to : n);
    if (object(config.buttons) && config.buttons.shortcut_screen === from) config.buttons.shortcut_screen = to;
    for (const key of ["screen_rotation_seconds","screen_refresh_seconds"]) {
      if (own(config[key],from)) {config[key][to] = config[key][from];delete config[key][from];}
    }
    return to;
  }
  function setLayout(config, name, mode, widgets, showBattery) {
    if (!own(config.layouts,name) || PRESETS.includes(name)) throw new Error("Select a custom layout.");
    const spec = {...config.layouts[name],layout:mode,widgets:[...widgets],show_battery:!!showBattery};
    if (!validLayout(spec)) throw new Error("Choose valid widgets. GIF is full-screen only, and use at most one Spotify widget.");
    Object.defineProperty(config.layouts,name,{value:spec,enumerable:true,writable:true,configurable:true});
  }
  function setMode(config,name,mode) {
    const spec = layout(config,name);
    if (!spec || !own(MODES,mode)) throw new Error("Invalid layout.");
    let widgets = spec.widgets.slice(0,MODES[mode]);
    if (mode !== "full") {
      widgets = widgets.map(w => w === "gif" ? "clock" : w);
      if (widgets.length < 2) widgets.push(widgets[0] === "weather" ? "clock" : "weather");
    }
    setLayout(config,name,mode,widgets,spec.show_battery !== false);
  }
  function reorder(config,from,to) {
    if (from < 0 || to < 0 || from >= config.screens.length || to >= config.screens.length) return;
    config.screens.splice(to,0,config.screens.splice(from,1)[0]);
  }
  function exportJSON(config) {
    if (!config.screens.some(name => layout(config,name))) throw new Error("Add at least one valid screen before saving.");
    return JSON.stringify(config,null,2) + "\n";
  }
  const api = {PRESETS,DEFAULTS,clone,normalize,layout,validLayout,duration,refresh,addCustom,rename,setLayout,setMode,reorder,exportJSON,BUTTON_KEYS,BUTTON_ACTIONS,buttonSettings,batteryVisible};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.TinyBoxConfig = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
