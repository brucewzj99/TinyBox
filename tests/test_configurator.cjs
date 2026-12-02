const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const M = require("../docs/configurator/model.js");

test("starter configuration matches backend example", () => {
  assert.deepEqual(M.DEFAULTS, JSON.parse(fs.readFileSync("backend/config.example.json","utf8")));
});
test("import, custom layouts and export preserve unrelated fields", () => {
  const config = M.normalize({screens:["clock"], rotation_seconds:15, weather:{latitude:1.35,custom:true}, future:{hello:"world"}});
  const name=M.addCustom(config,"morning");
  M.setLayout(config,name,"vertical",["cpu","ram"],false);
  config.screen_rotation_seconds[name]=9;
  config.screen_refresh_seconds[name]=3;
  M.rename(config,name,"monitor");
  M.reorder(config,1,0);
  const saved=JSON.parse(M.exportJSON(config));
  assert.deepEqual(saved.screens,["monitor","clock"]);
  assert.deepEqual(saved.layouts.monitor,{layout:"vertical",widgets:["cpu","ram"],show_battery:false});
  assert.equal(M.duration(saved,"monitor"),9);
  assert.equal(M.duration(saved,"clock"),15);
  assert.equal(M.refresh(saved,"monitor"),3);
  assert.deepEqual(saved.weather,{latitude:1.35,custom:true});
  assert.deepEqual(saved.future,{hello:"world"});
});
test("layout restrictions and name collisions", () => {
  const config=M.normalize(M.DEFAULTS);
  assert.throws(()=>M.addCustom(config,"clock"));
  assert.throws(()=>M.addCustom(config,"__proto__"));
  M.addCustom(config,"animation");
  M.setLayout(config,"animation","full",["gif"],false);
  assert.throws(()=>M.setLayout(config,"animation","horizontal",["gif","clock"],true));
  assert.throws(()=>M.setLayout(config,"animation","horizontal",["spotify","spotify"],true));
  M.setMode(config,"animation","horizontal");
  assert.deepEqual(config.layouts.animation.widgets,["clock","weather"]);
});
test("uniform duration, validation and unknown layouts", () => {
  const config=M.normalize({screens:["clock"],rotation_seconds:12,screen_rotation_seconds:{clock:5},unknown:42});
  assert.equal(M.duration(config,"clock"),5);
  config.screen_rotation_seconds={};
  assert.equal(M.duration(config,"clock"),12);
  assert.equal(JSON.parse(M.exportJSON(config)).unknown,42);
  assert.throws(()=>M.normalize({screens:"clock"}));
  assert.throws(()=>M.exportJSON(M.normalize({screens:[]})));
});

test("battery and button settings roundtrip and shortcut rename", () => {
  const config=M.normalize({screens:["clock"],show_battery:false,buttons:{lower_right:"shortcut",shortcut_screen:"clock",shortcut_seconds:10,extra:true}});
  assert.equal(M.batteryVisible(config,M.layout(config,"clock")),false);
  config.show_battery=true;
  assert.equal(M.batteryVisible(config,M.layout(config,"clock")),true);
  assert.equal(M.batteryVisible(config,M.layout(config,"gif")),false);
  assert.equal(M.buttonSettings(config).upper_left,"legacy");
  M.addCustom(config,"focus");
  config.buttons.shortcut_screen="focus";
  M.rename(config,"focus","work");
  const saved=JSON.parse(M.exportJSON(config));
  assert.equal(saved.buttons.shortcut_screen,"work");
  assert.equal(saved.buttons.extra,true);
});
