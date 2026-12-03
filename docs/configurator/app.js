"use strict";
const M = TinyBoxConfig;
const $ = id => document.getElementById(id);
const labels = {clock:"Clock",host:"Host stats",spotify:"Spotify",codex:"Codex",claude:"Claude",agents:"AI agents",weather:"Weather",status:"Status",gif:"GIF animation",cpu:"CPU usage",ram:"RAM usage",rain:"Rain forecast"};
let config = M.normalize(M.DEFAULTS), selected = 0, fileHandle = null, playback = null;
let locked = false, shortcut = null, shortcutTimer = null, musicPaused = false;
const actionLabels = {previous:"Previous screen",next:"Next screen",lock:"Lock / unlock",shortcut:"Temporary shortcut",refresh:"Refresh data",previous_track:"Previous track",next_track:"Next track",play_pause:"Play / pause",legacy:"Contextual (legacy)"};
const positionLabels = {upper_left:"Top left",upper_right:"Top right",lower_left:"Bottom left",lower_right:"Bottom right"};
const el = (tag,text,cls) => {const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node;};
const notice = message => {$("notice").textContent=message;};
function button(text,fn,cls,disabled=false) {const b=el("button",text,cls);b.type="button";b.disabled=disabled;b.addEventListener("click",fn);return b;}
function field(title,input) {const label=el("label",title);label.append(input);return label;}
function number(value,min,max,fn,step="1") {const input=el("input");input.type="number";input.min=min;input.max=max;input.step=step;input.value=value;input.addEventListener("change",()=>{if(input.value===""||!input.checkValidity()){input.value=value;return notice("Enter a valid value.");}fn(Number(input.value));});return input;}
function option(value,text){const o=el("option",text);o.value=value;return o;}
function assign(map,key,value){Object.defineProperty(map,key,{value,writable:true,enumerable:true,configurable:true});}
function activeName(){return config.screens[selected];}
function stop(){if(playback!==null){clearTimeout(playback);playback=null;}$("play").textContent="Play slideshow";}
function clearShortcut(){if(shortcutTimer!==null)clearTimeout(shortcutTimer);shortcutTimer=null;shortcut=null;}
function update(){stop();clearShortcut();locked=false;render();}
function move(from,to){M.reorder(config,from,to);if(selected===from)selected=to;else if(from<selected&&to>=selected)selected--;else if(from>selected&&to<=selected)selected++;update();}
function select(index){selected=index;update();}
function remove(index){config.screens.splice(index,1);if(index<selected)selected--;selected=Math.max(0,Math.min(selected,config.screens.length-1));update();}
function render(){
  const name=activeName();$("rotate").checked=config.auto_rotate;$("uniform").checked=Object.keys(config.screen_rotation_seconds).length===0;$("duration").value=config.rotation_seconds;
  $("count").textContent=config.screens.length+" screens";
  $("global-battery").checked=config.show_battery!==false;
  renderButtons();
  const list=$("screens");list.replaceChildren();
  config.screens.forEach((n,i)=>{
    const row=el("div",undefined,"screen-row"+(i===selected?" selected":""));const valid=M.layout(config,n);
    const title=button((labels[n]||n)+(valid?"":" (invalid)"),()=>select(i),"name");title.setAttribute("aria-pressed",String(i===selected));row.append(title,el("span",M.duration(config,n)+"s","seconds"),button("↑",()=>move(i,i-1),"move",i===0),button("↓",()=>move(i,i+1),"move",i===config.screens.length-1),button("×",()=>remove(i),"move"));list.append(row);
  });
  const presets=$("preset"),old=presets.value;presets.replaceChildren(...M.PRESETS.filter(n=>!config.screens.includes(n)).map(n=>option(n,labels[n]||n)),...Object.keys(config.layouts).filter(n=>!config.screens.includes(n)&&M.validLayout(config.layouts[n])).map(n=>option(n,n+" (custom)")));if([...presets.options].some(o=>o.value===old))presets.value=old;$("add-preset").disabled=!presets.options.length;
  renderEditor(name);
  preview();
  const total=config.screens.reduce((sum,n)=>sum+M.duration(config,n),0);
  $("timeline").replaceChildren(...config.screens.map(n=>{const d=el("div");d.style.flexGrow=String(M.duration(config,n));d.title=n+" · "+M.duration(config,n)+"s";return d;}));
  $("cycle").textContent=config.auto_rotate?"Complete rotation: "+Math.round(total)+" seconds":"Manual navigation · automatic rotation disabled";
  $("json").textContent=JSON.stringify(config,null,2);
  $("lat").value=config.weather?.latitude??1.3521;$("lon").value=config.weather?.longitude??103.8198;$("weather-refresh").value=config.weather?.refresh_seconds??900;$("codex-refresh").value=config.codex?.refresh_seconds??60;$("spotify-refresh").value=config.spotify?.refresh_seconds??3;
  $("save").disabled=$("download").disabled=!config.screens.some(n=>M.layout(config,n));$("play").disabled=!config.screens.length;
}
function renderEditor(name){
  const editor=$("editor");editor.replaceChildren();
  if(!name){$("kind").textContent="None";editor.append(el("p","Add a preset or custom screen to get started."));return;}
  const spec=M.layout(config,name),custom=Object.prototype.hasOwnProperty.call(config.layouts,name)&&!M.PRESETS.includes(name);
  $("kind").textContent=custom?"Custom layout":"Preset";
  if(!spec){editor.append(el("p","This layout is invalid or unsupported. Remove it or fix the JSON."));return;}
  if(custom){
    const nameInput=el("input");nameInput.type="text";nameInput.value=name;nameInput.maxLength=48;
    nameInput.addEventListener("change",()=>{try{M.rename(config,name,nameInput.value);update();}catch(e){notice(e.message);nameInput.value=name;}});
    editor.append(field("Screen name",nameInput));
    const choices=el("div",undefined,"layout-options");
    for(const [mode,title] of [["full","Full"],["horizontal","Top / bottom"],["vertical","Left / right"]]){
      const b=button("",()=>{M.setMode(config,name,mode);update();},"layout-option"+(mode===spec.layout?" selected":""));
      const mini=el("div",undefined,"mini "+mode);mini.append(el("span"));if(mode!=="full")mini.append(el("span"));b.append(mini,el("span",title));choices.append(b);
    }
    editor.append(choices);
    spec.widgets.forEach((widget,index)=>{
      const selectWidget=el("select");
      selectWidget.append(...M.PRESETS.filter(w=>spec.layout==="full"||(w!=="gif"&&(w!=="spotify"||!spec.widgets.some((s,i)=>i!==index&&s==="spotify")))).map(w=>option(w,labels[w]||w)));
      selectWidget.value=widget;
      selectWidget.addEventListener("change",()=>{const next=[...spec.widgets];next[index]=selectWidget.value;try{M.setLayout(config,name,spec.layout,next,spec.show_battery!==false);update();}catch(e){notice(e.message);}});
      editor.append(field(spec.layout==="horizontal"?(index?"Bottom widget":"Top widget"):spec.layout==="vertical"?(index?"Right widget":"Left widget"):"Widget",selectWidget));
    });
    const check=el("input");check.type="checkbox";check.checked=spec.show_battery!==false;check.disabled=config.show_battery===false||spec.widgets[0]==="gif";check.addEventListener("change",()=>{M.setLayout(config,name,spec.layout,spec.widgets,check.checked);update();});
    const label=el("label",undefined,"check");label.append(check,document.createTextNode(" Show battery indicator"));editor.append(label);
  }else{
    editor.append(el("p","This preset uses its full-screen renderer. Create a custom screen to mix widgets or hide the battery."));
    editor.append(button("Duplicate as custom",()=>{let i=1;while(config.layouts[name+"_custom"+i]||config.screens.includes(name+"_custom"+i))i++;const newName=M.addCustom(config,name+"_custom"+i);M.setLayout(config,newName,"full",[name],name!=="gif");selected=config.screens.length-1;update();}));
  }
  const override=number(M.duration(config,name),2,86400,v=>{assign(config.screen_rotation_seconds,name,v);update();});override.disabled=!config.auto_rotate||$("uniform").checked;
  editor.append(field("Display duration (seconds)",override),button("Use global duration",()=>{delete config.screen_rotation_seconds[name];update();},undefined,!Object.prototype.hasOwnProperty.call(config.screen_rotation_seconds,name)));
  const interval=number(M.refresh(config,name),1,25,v=>{assign(config.screen_refresh_seconds,name,v);update();});
  editor.append(field("Data refresh (seconds)",interval),button("Use default refresh",()=>{delete config.screen_refresh_seconds[name];update();},undefined,!Object.prototype.hasOwnProperty.call(config.screen_refresh_seconds,name)));
}
const sample={clock:["12:35","Wed 02 Dec","Local time"],host:["CPU 24%","RAM 62%",""],spotify:["Blinding","Lights","The Weeknd"],codex:["5h 62% left","7d 72% left","Rst 2h 0m"],claude:["Claude: 2","Usage unknown","Local processes"],agents:["Codex: 1","Claude: 2","Local processes"],weather:["Now 29 C","Hi 32 Lo 25","Rain 70%"],status:["New message","Telegram","Status update"],cpu:["24%","CPU usage",""],ram:["62%","RAM usage",""],rain:["Rain 70%","Daily max",""]};
const canvas=$("preview"),ctx=canvas.getContext("2d");
ctx.setTransform(6,0,0,6,0,0);
function text(value,x,y,width,size=7,color="#f4f8f6"){ctx.fillStyle=color;ctx.font="600 "+size+"px system-ui, sans-serif";let s=String(value||"");while(s&&ctx.measureText(s).width>width)s=s.slice(0,-1);ctx.fillText(s,x,y);}
function rect(x,y,w,h,color){ctx.fillStyle=color;ctx.fillRect(x,y,w,h);}
function bar(x,y,w,p){rect(x,y,w,3,"#38413d");rect(x,y,Math.round(w*p/100),3,"#4be593");}
function weather(x,y){rect(x+3,y,7,10,"#f7cc45");rect(x,y+3,13,4,"#f7cc45");rect(x+3,y+8,12,5,"#d8e3e7");rect(x+6,y+5,7,7,"#d8e3e7");}
function music(x,y){const heights=[5,12,8,15,6,10,4,13],phase=Math.floor(performance.now()/180);for(let i=0;i<5;i++){const h=musicPaused?3:heights[(phase+i*3)%8];rect(x+i*3,y+16-h,2,h,"#4be593");}}
function widget(id,x,y,w,h,battery){
  ctx.save();ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
  if(id==="gif"){[[0,0],[2,0],[-1,1],[0,1],[1,1],[2,1],[3,1],[-1,2],[1,2],[3,2],[0,3],[2,3]].forEach(([a,b])=>rect(x+w/2-8+a*5,y+h/2-9+b*5,5,5,"#62e99c"));ctx.restore();return;}
  const full=w===96&&h===64,vertical=h===64&&!full;
  const values=sample[id]||["Unavailable","",""];
  text((labels[id]||id).toUpperCase(),x+2,y+(full?8:6),battery?Math.min(w-4,w===48?16:63):w-4,full?7:5.5,"#55df94");
  if(full){
    if(id==="weather"||id==="rain"){weather(x+2,y+14);text(values[0],x+22,y+26,w-24,11);text(values[1],x+2,y+43,w-4,8);text(values[2],x+2,y+58,w-4,8);}
    else if(id==="spotify"){music(x+2,y+14);text(values[0],x+22,y+25,w-24,11);text(values[1],x+2,y+40,w-4,11);text(values[2],x+2,y+55,w-4,7);bar(x+1,y+60,w-2,62);}
    else if(id==="host"||id==="codex"){const host=id==="host";text(values[0],x+2,y+(host?24:21),w-4,host?11:8);bar(x+2,y+(host?27:23),w-4,host?24:62);text(values[1],x+2,y+(host?48:38),w-4,host?11:8);bar(x+2,y+(host?51:40),w-4,host?62:72);if(!host)text(values[2],x+2,y+58,w-4,7);}
    else{text(values[0],x+2,y+27,w-4,11);text(values[1],x+2,y+43,w-4,10);text(values[2],x+2,y+58,w-4,7);if(id==="cpu"||id==="ram")bar(x+2,y+60,w-4,parseInt(values[0]));}
  }else{
    let primary=id==="weather"?"29 C":id==="spotify"?"Blinding":values[0],aux=id==="weather"?"H32L25":id==="spotify"?"The Weeknd":values[1];
    const graphic=id==="weather"?weather:id==="spotify"?music:null;
    let tx=x+2,my=y+(vertical?35:20),ay=y+(vertical?53:30);
    if(graphic){graphic(vertical?x+16:x+2,y+(vertical?10:14));if(!vertical)tx=x+21;}
    text(primary,tx,my,x+w-tx-2,7);text(aux.toUpperCase(),tx,ay-2,x+w-tx-2,5.5);
    if(id==="spotify")bar(tx,y+(vertical?59:29),x+w-tx-2,62);
    else if(vertical&&primary.includes("%")){const p=Number((primary.match(/(\d+)%/)||[])[1]);if(Number.isFinite(p))bar(x+3,y+59,w-6,p);}
  }
  ctx.restore();
}
function preview(){
  const name=activeName(),spec=M.layout(config,name);rect(0,0,96,64,"#050807");
  $("preview-name").textContent=name?(labels[name]||name):"No screen";$("preview-time").textContent=name?M.duration(config,name)+"s":"";
  if(!spec){text("No screen",4,34,88,10);return;}
  const battery=M.batteryVisible(config,spec);
  if(spec.layout==="full")widget(spec.widgets[0],0,0,96,64,battery);
  else if(spec.layout==="horizontal"){widget(spec.widgets[0],0,0,96,32,battery);widget(spec.widgets[1],0,32,96,32,false);rect(0,31,96,1,"#37413b");}
  else{widget(spec.widgets[0],0,0,48,64,false);widget(spec.widgets[1],48,0,48,64,battery);rect(47,0,1,64,"#37413b");}
  if(battery){rect(67,0,29,9,"#050807");text("85%",72,7,24,7);}
  if(locked)$("preview-time").textContent="Locked";else if(shortcut)$("preview-time").textContent="Shortcut";
}
function renderButtons(){
  const current=M.buttonSettings(config), controls=$("button-settings"), legend=$("button-legend");controls.replaceChildren();legend.replaceChildren();
  for(const key of M.BUTTON_KEYS){
    const picker=el("select");picker.append(...M.BUTTON_ACTIONS.map(action=>option(action,actionLabels[action])));picker.value=current[key];
    picker.addEventListener("change",()=>{config.buttons={...config.buttons,[key]:picker.value};update();});
    controls.append(field(positionLabels[key],picker));
    const label=el("div");label.append(el("span",positionLabels[key]),el("strong",actionLabels[current[key]]));legend.append(label);
    const hw=$("hw-"+key);hw.textContent={previous:"‹",next:"›",lock:"L",shortcut:"★",refresh:"↻",previous_track:"«",next_track:"»",play_pause:"▶",legacy:"•"}[current[key]];hw.title=positionLabels[key]+": "+actionLabels[current[key]];
  }
  const target=el("select");target.append(...[...new Set(config.screens.filter(n=>M.layout(config,n)))].map(n=>option(n,labels[n]||n)));
  if(![...target.options].some(o=>o.value===current.shortcut_screen))target.prepend(option(current.shortcut_screen,current.shortcut_screen+" (not active)"));
  target.value=current.shortcut_screen;target.addEventListener("change",()=>{config.buttons={...config.buttons,shortcut_screen:target.value};update();});
  controls.append(field("Shortcut screen",target),field("Shortcut duration (seconds)",number(current.shortcut_seconds,2,300,v=>{config.buttons={...config.buttons,shortcut_seconds:v};update();})));
}
function hardware(key){
  const map=M.buttonSettings(config);let action=map[key];
  if(action==="legacy"){const music=M.layout(config,activeName())?.widgets.includes("spotify");action={upper_left:music?"previous_track":"previous",upper_right:music?"next_track":"next",lower_left:music?"play_pause":"refresh",lower_right:"next"}[key];}
  if(action==="previous"||action==="next"){clearShortcut();const running=playback!==null;stop();if(config.screens.length)selected=(selected+(action==="next"?1:-1)+config.screens.length)%config.screens.length;render();if(running&&!locked){$("play").textContent="Pause slideshow";tick();}}
  else if(action==="lock"){const running=playback!==null;stop();if(shortcut){clearShortcut();locked=true;}else locked=!locked;render();if(!locked&&(running||config.auto_rotate)){$("play").textContent="Pause slideshow";tick();}}
  else if(action==="shortcut"){const index=config.screens.indexOf(map.shortcut_screen);if(index<0){notice("Choose an active shortcut screen.");return;}if(!shortcut)shortcut={index:selected,locked,running:playback!==null};stop();if(shortcutTimer!==null)clearTimeout(shortcutTimer);selected=index;locked=false;render();shortcutTimer=setTimeout(()=>{const prior=shortcut;clearShortcut();if(!prior)return;selected=prior.index;locked=prior.locked;render();if(prior.running&&!locked){$("play").textContent="Pause slideshow";tick();}},map.shortcut_seconds*1000);}
  else if(action==="play_pause"){if(M.layout(config,activeName())?.widgets.includes("spotify"))musicPaused=!musicPaused;preview();}
  else if(action==="refresh")notice("Refresh requested (preview uses sample data).");
  else notice("Spotify track controls require a connected bridge; preview uses sample data.");
}
for(const key of M.BUTTON_KEYS)$("hw-"+key).addEventListener("click",()=>hardware(key));
$("global-battery").addEventListener("change",()=>{config.show_battery=$("global-battery").checked;update();});
function advance(direction){if(!config.screens.length)return;selected=(selected+direction+config.screens.length)%config.screens.length;update();}
function tick(){if(!config.screens.length){stop();return;}playback=setTimeout(()=>{selected=(selected+1)%config.screens.length;render();tick();},M.duration(config,activeName())*1000);}
$("previous").addEventListener("click",()=>advance(-1));$("next").addEventListener("click",()=>advance(1));
$("play").addEventListener("click",()=>{if(playback!==null)stop();else{clearShortcut();locked=false;$("play").textContent="Pause slideshow";tick();}});
$("rotate").addEventListener("change",()=>{config.auto_rotate=$("rotate").checked;update();});
$("uniform").addEventListener("change",()=>{config.screen_rotation_seconds=$("uniform").checked?{}:Object.fromEntries(config.screens.map(n=>[n,config.rotation_seconds]));update();});
$("duration").addEventListener("change",()=>{if($("duration").value!==""&&$("duration").checkValidity())config.rotation_seconds=Number($("duration").value);update();});
$("add-preset").addEventListener("click",()=>{const name=$("preset").value;if(name){config.screens.push(name);selected=config.screens.length-1;update();}});
$("add-custom").addEventListener("click",()=>{let i=1;while(config.layouts["screen_"+i]||config.screens.includes("screen_"+i))i++;M.addCustom(config,"screen_"+i);selected=config.screens.length-1;update();});
for(const [id,group,key] of [["lat","weather","latitude"],["lon","weather","longitude"],["weather-refresh","weather","refresh_seconds"],["codex-refresh","codex","refresh_seconds"],["spotify-refresh","spotify","refresh_seconds"]]){
  $(id).addEventListener("change",()=>{if($(id).value===""||!$(id).checkValidity()){render();return notice("Enter a valid integration setting.");}if(!config[group]||typeof config[group]!=="object"||Array.isArray(config[group]))config[group]={};config[group][key]=Number($(id).value);update();});
}
async function load(file,handle=null){if(file.size>1024*1024)throw new Error("Configuration exceeds 1 MB.");const data=M.normalize(JSON.parse(await file.text()));config=data;selected=0;fileHandle=handle;update();notice("Imported "+file.name+". Changes stay in this browser until you save.");}
$("import").addEventListener("click",async()=>{if(typeof window.showOpenFilePicker==="function"){try{const [handle]=await window.showOpenFilePicker({types:[{description:"JSON configuration",accept:{"application/json":[".json"]}}],multiple:false});await load(await handle.getFile(),handle);return;}catch(e){if(e.name==="AbortError")return;notice("Use the file picker fallback: "+e.message);}}$("file").click();});
$("file").addEventListener("change",async()=>{try{if($("file").files[0])await load($("file").files[0]);}catch(e){notice(e.message);}$("file").value="";});
function download(){const data=M.exportJSON(config);const url=URL.createObjectURL(new Blob([data],{type:"application/json"}));const a=el("a");a.href=url;a.download="config.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);notice("Downloaded config.json. Copy it to backend/ and restart TinyBox.");}
$("download").addEventListener("click",()=>{try{download();}catch(e){notice(e.message);}});
$("save").addEventListener("click",async()=>{try{const data=M.exportJSON(config);if(fileHandle){const out=await fileHandle.createWritable();await out.write(data);await out.close();notice("Saved to "+fileHandle.name+". Restart TinyBox to apply changes.");}else download();}catch(e){if(e.name!=="AbortError")notice("Could not save: "+e.message+". Use Download JSON instead.");}});
$("copy").addEventListener("click",async()=>{try{await navigator.clipboard.writeText(M.exportJSON(config));notice("Copied complete configuration.");}catch(e){notice("Clipboard unavailable. Use Download JSON instead.");}});
$("reset").addEventListener("click",()=>{if(confirm("Replace the editor contents with the example configuration? Your file is not changed until you save.")){config=M.normalize(M.DEFAULTS);fileHandle=null;selected=0;update();notice("Example configuration restored.");}});
render();

setInterval(()=>{if(M.layout(config,activeName())?.widgets.includes("spotify")&&!musicPaused)preview();},180);
