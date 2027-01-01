(() => {
'use strict';
const canvas = document.getElementById('game');
let ctx = canvas.getContext('2d');
const $ = id => document.getElementById(id);
const embeddedArt = {};
const art = {};
if (typeof Image !== 'undefined') {
  for (const name of ['characters','skyline','gate','supplies']) {
    const image = new Image();
    image.src = embeddedArt[name] ?? `art/${name}.webp?v=0.8.3`;
    art[name] = image;
  }
}
const characterBounds = [
  [232,651],[504,1125],[311,674],[387,698],
  [840,1204],[512,707],[513,714],[472,710],
  [1226,1214],[1243,1234],[822,884],[852,878],[668,697],[708,649],[688,701]
];
// Atlas columns 0–2 have power above rate. Column 3 is squad above camera.
const supplyColumns = {green:0,purple:1,orange:2,red:3};
const supplyColors = {green:'#50ff76',purple:'#c163ff',orange:'#ffb311',red:'#ff3744'};
const isArtReady = image => image?.complete && image.naturalWidth > 0;
const reducedMotion = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
let w, h, dpr, horizon, baseline, state = 'start', game, last = 0, keys = {}, pointer = null;
const swipeTutorialKey = 'gateRunSwipeTutorialComplete';
let swipeTutorialComplete = false, pointerStartX = 0;
try { swipeTutorialComplete = localStorage.getItem(swipeTutorialKey) === '1'; } catch (_) {}
function updateSwipeTutorial() { $('swipeTutorial').classList.toggle('hidden', state !== 'playing' || swipeTutorialComplete); }
// Keep item draws independent of the existing gate and combat random stream.
let itemSeed = Date.now() >>> 0;
let itemRandom = () => { itemSeed = (1664525 * itemSeed + 1013904223) >>> 0; return itemSeed / 4294967296; };
let skinSeed = (Date.now() ^ 0xa51c9e77) >>> 0;
let skinRandom = () => { skinSeed = (1664525 * skinSeed + 1013904223) >>> 0; return skinSeed / 4294967296; };
function squadSkin() {
  const strength = game.squad * game.power * game.rate / 8;
  return strength >= 18 ? 3 : strength >= 6 ? 2 : strength >= 2 ? 1 : 0;
}
function bossSkin() {
  const previous = game.lastBossSkin;
  let skin = Math.floor(skinRandom() * (previous < 0 ? 7 : 6));
  if (previous >= 0 && skin >= previous) skin++;
  game.lastBossSkin = skin;
  return 8 + skin;
}
const itemBetween = (a,b) => a + itemRandom() * (b-a);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const rand = (a, b) => a + Math.random() * (b - a);
let canvasRevision=0;
function resize() { canvasRevision++; dpr = Math.min(devicePixelRatio || 1, 2); w = innerWidth; h = innerHeight; const inset = typeof getComputedStyle === 'function' ? getComputedStyle(canvas) : null;
  horizon = Math.max(112 + (parseFloat(inset?.scrollPaddingTop)||0),h*.245);
  baseline = h - (h<=500 ? 55 : 108) - (parseFloat(inset?.scrollPaddingBottom)||0);
  horizon = Math.min(horizon, baseline*.46);
  canvas.width = w * dpr; canvas.height = h * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
addEventListener('resize', resize);
canvas.addEventListener('contextrestored', resize);
resize();
// Visual time advances with the simulation, so pause and help hold a still frame.
let fx;
function reset() {
  const omittedNormalSkin = (skinSeed >>> 16) % 4;
  fx = {time:0, x:0, lean:0, volley:0, aim:null, stream:0, rate:1,
    muzzles:new Float32Array(24*3), trails:new Float32Array(24*4*4),
    alert:null, breach:0, bossBreach:false, messageColor:'#bdff6b'};
  game = { omittedNormalSkin, distance:0, kills:0, squad:8, power:1, rate:1, caps:{squad:120,power:8,rate:5}, floors:{squad:1,power:.2,rate:.2}, pickups:[], nextPickup:itemBetween(80,120), slots:[null,null,null], pickupSequence:0, buffs:[], lastBreakAt:-Infinity, breakCount:0, gateRow:0, recentNegativeSlots:[], voluntaryNegativeStreak:0, categoryLast:{squad:0,power:0,rate:0}, multiplierLast:{power:0,rate:0}, x:0, gates:[], lastGateWorld:null, zombies:[], particles:[], shots:[], nextGate:0, nextWave:24, nextBoss:1500, bossKills:0, lastBossSkin:-1, fire:0, flash:0, message:'', messageTime:0 }; keys = {}; pointer = null; }
reset();
function showPanel(id) { $('shell').classList.remove('running'); $('shell').classList.remove('intro'); updateSwipeTutorial(); $('overlay').classList.remove('hidden'); ['startPanel','endPanel','pausePanel'].forEach(p => $(p).classList.toggle('hidden', p !== id)); }
function start() { reset(); state = 'playing'; $('shell').classList.remove('intro'); $('shell').classList.add('running'); $('overlay').classList.add('hidden'); updateSwipeTutorial(); last = performance.now(); updateHud(); }
function pause() { if (state !== 'playing') return; state = 'paused'; keys = {}; pointer = null; showPanel('pausePanel'); }
function resume() { if (state !== 'paused') return; state = 'playing'; $('shell').classList.remove('intro'); $('shell').classList.add('running'); $('overlay').classList.add('hidden'); updateSwipeTutorial(); last = performance.now(); }
function end() { state = 'over'; let best = 0; try { best = Math.max(Number(localStorage.getItem('gateRunBest')) || 0, Math.floor(game.distance)); localStorage.setItem('gateRunBest', best); } catch (_) { best = Math.floor(game.distance); } $('finalDistance').textContent = Math.floor(game.distance); $('finalKills').textContent = game.kills; $('best').textContent = best; $('endReason').textContent = fx.alert?.type==='breach' ? fx.alert.text : '每一次突围，都让下一次走得更远。'; showPanel('endPanel'); }
$('startButton').onclick = start; $('restartButton').onclick = start; $('pauseButton').onclick = pause; $('resumeButton').onclick = resume;
const helpDialog = $('helpDialog');
let helpPaused = false;
$('helpButton').onclick = () => { if (helpDialog.open) return; helpPaused = state === 'playing'; if (helpPaused) pause(); helpDialog.showModal(); };
helpDialog.addEventListener('close', () => { if (helpPaused) { helpPaused = false; resume(); } });
for (let i=0; i<3; i++) $('itemSlot'+i).onclick = () => { if (state === 'playing') useSlot(i); };
addEventListener('keydown', e => { if (helpDialog.open) return; if (['1','2','3'].includes(e.key)) { if (state === 'playing' && !e.repeat) useSlot(Number(e.key)-1); return; } if (state === 'playing' && ['ArrowLeft','ArrowRight','a','d','A','D'].includes(e.key)) e.preventDefault(); if (e.key === 'Escape' || e.key === 'p' || e.key === 'P') { if (!e.repeat) state === 'playing' ? pause() : resume(); } keys[e.key.toLowerCase()] = true; });
addEventListener('keyup', e => { keys[e.key.toLowerCase()] = false; });
addEventListener('blur', () => { if (state === 'playing') pause(); });
canvas.addEventListener('pointerdown', e => { if (state !== 'playing') return; pointer = pointerStartX = e.clientX; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener('pointermove', e => { if (pointer === null || state !== 'playing') return; const previousX = game.x; game.x = clamp(game.x + (e.clientX - pointer) / (Math.min(w * .72, 760) * .42), -1, 1); pointer = e.clientX; if (!swipeTutorialComplete && Math.abs(e.clientX - pointerStartX) >= 24 && game.x !== previousX) { swipeTutorialComplete = true; try { localStorage.setItem(swipeTutorialKey, '1'); } catch (_) {} updateSwipeTutorial(); } });
canvas.addEventListener('pointerup', () => pointer = null); canvas.addEventListener('pointercancel', () => pointer = null);
function setReadout(id,value) {
  const el=$(id), text=String(value);
  if(el.textContent!==text) el.textContent=text;
}
function updateBossHud() {
  const boss=game.zombies.find(z=>z.boss && !z.dead);
  const banner=$('bossAlert');
  banner.classList.toggle('hidden', !boss && !fx.alert);
  if (!boss && !fx.alert) return;
  const ratio=boss ? clamp(boss.hp/boss.max,0,1) : 0;
  const warning=boss && boss.z<24;
  banner.classList.toggle('urgent', !!warning || fx.alert?.type==='breach');
  banner.classList.toggle('cleared', fx.alert?.type==='clear');
  const title=warning?'BOSS 即将越线':boss?.z>89?'BOSS 来袭':'BOSS · '+(bossNames[boss?.skin-8]||'首领');
  setReadout('bossTitle',boss?title:fx.alert.text);
  setReadout('bossDistance',boss ? Math.ceil(boss.z)+' m   /   '+Math.ceil(ratio*100)+'%' : '');
  const bar=$('bossBar'), transform='scaleX('+ratio+')';
  if (bar.style && bar.style.transform!==transform) bar.style.transform=transform;
}
function updateHud() { updateItemsHud();
  updateBossHud();
  setReadout('distance',Math.floor(game.distance));
  setReadout('kills',game.kills);
  setReadout('squad',game.squad+' / '+game.caps.squad);
  for(const key of ['power','rate']) setReadout(key,game[key].toFixed(1)+' / '+game.caps[key].toFixed(1));
  setReadout('actualStats',`实际数值　火力 ${formatActual(actualStat('power'))}　射速 ${formatActual(actualStat('rate'))}`);
  setReadout('waveLabel','危机等级 '+String(1+Math.floor(game.distance/180)).padStart(2,'0'));
  const side=game.x<0?0:1;
  const gate=game.gates.find(g=>!g.done && g.z<=75 && g.options[side].kind==='break');
  $('gateStatus').classList.toggle('hidden',!gate);
  if(!gate) return;
  const option=gate.options[side];
  setReadout('gateStatus',option.lock>0 ? `${option.name}破限门 · 破锁 ${Math.ceil(option.lock)} / 30` :
    `${option.name}破限门 · 已积累 +${earnedCap(option)} · 通过此门领取`);
}
const statNames = {squad:'人数', power:'火力', rate:'射速'};
function change(stat, amount) { const min = amount < 0 ? Math.min(game[stat], game.floors[stat]) : (stat === 'squad' ? 1 : .2); game[stat] = Math.min(game.caps[stat], Math.max(min, Math.round((game[stat] + amount)*10)/10)); }
const choices = [
  () => ({label:'人数 +5', color:'#65e6ff', apply:() => change('squad',5)}),
  () => ({label:'人数 +8', color:'#65e6ff', apply:() => change('squad',8)}),
  () => ({label:'人数 ×2', color:'#a9fa63', apply:() => change('squad',game.squad)}),
  () => ({label:'火力 +1.5', color:'#ffc564', apply:() => change('power',1.5)}),
  () => ({label:'射速 +1.0', color:'#c5a0ff', apply:() => change('rate',1)}),
  () => ({label:'火力 +2 / 人数 −3', color:'#ffae72', apply:() => { change('power',2); change('squad',-3); }}),
  () => ({label:'射速 +1.5 / 火力 −0.5', color:'#ffae72', apply:() => { change('rate',1.5); change('power',-.5); }}),
  () => ({label:'人数 +8 / 射速 −0.5', color:'#ffae72', apply:() => { change('squad',8); change('rate',-.5); }}),
  () => ({label:'人数 −4', color:'#ff8176', apply:() => change('squad',-4)}),
  () => ({label:'火力 −1', color:'#ff8176', apply:() => change('power',-1)}),
  () => ({label:'射速 ÷2', color:'#ff8176', apply:() => change('rate',-game.rate/2)}),
  () => ({label:'人数 ÷2', color:'#ff8176', apply:() => change('squad',Math.floor(game.squad/2)-game.squad)}),
  () => ({label:'火力 ÷2', color:'#ff8176', apply:() => change('power',-game.power/2)}),
  () => ({label:'射速 −1', color:'#ff8176', apply:() => change('rate',-1)}),
  () => ({label:'火力 ×1.5', color:'#ffc564', apply:() => change('power',game.power*.5)}),
  () => ({label:'射速 ×1.5', color:'#c5a0ff', apply:() => change('rate',game.rate*.5)})
];
function earnedCap(option) { return option.stat === 'squad' ? Math.floor(option.damage / 20) : Math.floor(option.damage / 20) / 10; }
function breakOption(stat) { return {kind:'break', stat, name:statNames[stat], label:statNames[stat] + '破限门', color:'#ffde70', lock:30, damage:0}; }
// Sample a fixed budget per row so sign, orientation and positive selection
// remain independent even when the player's history changes the sign outcome.
function ordinaryPair(distance) {
  const rolls = Array.from({length:12}, () => Math.random());
  const recent = game.recentNegativeSlots.reduce((sum, count) => sum + count, 0);
  const scale = 1 - .20 * (1 - Math.exp(-(recent/14 + game.voluntaryNegativeStreak/5)));
  const doubleChance = .215 * scale, singleChance = .27 * scale;
  const count = rolls[0] < doubleChance ? 2 : rolls[0] < doubleChance + singleChance ? 1 : 0;
  const signs = count === 2 ? [true,true] : count === 0 ? [false,false] : rolls[1] < .5 ? [true,false] : [false,true];
  const division = [10,11,12], subtraction = [8,9,13], used = [];
  const categories = ['squad','power','rate'], baseWeights = [4,2,2];
  const pools = {squad:[0,1,2,7], power:[3,5], rate:[4,6]};
  const weights = categories.map((category,i) => baseWeights[i] * (1 + .7 * (1 - Math.exp(-Math.max(0,distance-game.categoryLast[category])/300))));
  const weightSum = weights.reduce((sum, weight) => sum + weight, 0);
  return signs.map((negative, side) => {
    if (negative) {
      const useDivision = division.length && (!subtraction.length || rolls[2+side*2] < (distance < 1500 ? .45 : .5));
      const pool = useDivision ? division : subtraction;
      return pool.splice(Math.floor(rolls[3+side*2]*pool.length),1)[0];
    }
    let pick = rolls[6+side*3] * weightSum, category = categories[2];
    for (let i=0; i<categories.length; i++) { pick -= weights[i]; if (pick < 0) { category = categories[i]; break; } }
    const rare = category === 'power' ? 14 : category === 'rate' ? 15 : null;
    const drought = rare === null ? 0 : Math.max(0,distance-game.multiplierLast[category]-300);
    const rareChance = .075 + .12 * (1 - Math.exp(-drought/950));
    let ticket;
    if (rare !== null && !used.includes(rare) && rolls[7+side*3] < rareChance) ticket = rare;
    else {
      let available = pools[category].filter(id => !used.includes(id));
      if (!available.length) available = pools[category];
      ticket = available[Math.floor(rolls[8+side*3]*available.length)];
    }
    used.push(ticket);
    return ticket;
  });
}
function addGate() {
  let ids = ordinaryPair(game.distance);
  if (game.distance < 100) ids = [0,3];
  if (game.distance >= 220 && game.distance - game.lastBreakAt >= 192) {
    ids[game.breakCount % 2] = null;
    game.lastBreakAt = game.distance;
  }
  const options = ids.map(id => id === null ? breakOption(['squad','power','rate'][game.breakCount % 3]) : Object.assign(choices[id](), {pureNegative:id >= 8 && id <= 13}));
  if (ids.includes(null)) game.breakCount++;
  game.gateRow++;
  game.recentNegativeSlots.push(ids.filter(id => id !== null && id >= 8 && id <= 13).length);
  if (game.recentNegativeSlots.length > 10) game.recentNegativeSlots.shift();
  for (const id of ids) {
    const category = [0,1,2,7].includes(id) ? 'squad' : [3,5,14].includes(id) ? 'power' : [4,6,15].includes(id) ? 'rate' : null;
    if (category) game.categoryLast[category] = game.distance;
    if (id === 14 || id === 15) game.multiplierLast[category] = game.distance;
  }
  game.gates.push({z:game.distance < 1 ? 70 : 105, options});
}
function hitBreak(option, damage, runMeters) { let effective = damage * (.2 + .8 / (1 + Math.max(0,runMeters)/400)); if (option.lock > 0) { const used = Math.min(option.lock, effective); option.lock -= used; effective -= used; } option.damage += effective; }
function passGate(gate, side) { const option = gate.options[side]; fx.messageColor=option.color; game.voluntaryNegativeStreak = option.pureNegative && gate.options[1-side] && !gate.options[1-side].pureNegative ? game.voluntaryNegativeStreak + 1 : 0; if (option.kind === 'break') { const earned = earnedCap(option); if (earned > 0) { game.caps[option.stat] = Math.round((game.caps[option.stat] + earned)*10)/10; game.message = option.name + '上限 +' + earned + '（当前数值不变）'; } else game.message = option.lock > 0 ? '锁未击破，上限未提升' : '已破锁，伤害不足以提升上限'; } else { option.apply(); game.message = option.label; } game.messageTime = 1.8; game.flash = .3; }
const itemLabels = {power:'火力', rate:'射速'};
const goldFloorBonuses = {squad:20,power:1.2,rate:.8};
const goldStats = Object.keys(goldFloorBonuses);
function applyBuff(effect, tier) {
  const duration = tier === 'purple' ? 8 : 5, multiplier = tier === 'purple' ? (effect === 'power' ? 1.65 : 1.60) : (effect === 'power' ? 1.30 : 1.35);
  const existing = game.buffs.find(b => b.effect === effect && b.tier === tier);
  if (existing) existing.remaining = duration;
  else game.buffs.push({effect,tier,multiplier,remaining:duration});
}
function buffMultiplier(effect) { let max=1; for (const b of game.buffs) if (b.effect === effect) max=Math.max(max,b.multiplier); return max; }
function actualStat(stat) { return Math.min(game[stat]*buffMultiplier(stat),game.caps[stat]); }
function formatActual(value) { return value.toFixed(3).replace(/(\.\d*?[1-9])0+$|\.0+$/, (_, fraction) => fraction || '.0'); }
function useSlot(index) { const item = game.slots[index]; if (!item) return; game.slots[index] = null; applyBuff(item.effect,'purple'); updateHud(); }
function collectPickup(item) {
  const names={green:'绿色增益',purple:'紫色补给',orange:'金色下限提升',red:'红色下限保护'};
  game.pickupNotice={kind:item.kind,label:names[item.kind],until:fx.time+(reducedMotion ? .8 : 1.1)};
  if(item.kind==='red' || item.kind==='orange') {
    const tier=item.kind==='orange'?'gold':'red', until=fx.time+(reducedMotion ? .8 : 1.1);
    if(!game.pickupFrame) game.pickupFrame={};
    game.pickupFrame[tier]=until;
  }
  if (item.kind === 'green') applyBuff(item.effect,'green');
  else if (item.kind === 'purple') {
    const stored = {effect:item.effect, sequence:++game.pickupSequence};
    let slot = game.slots.findIndex(v => !v);
    if (slot < 0) { slot = game.slots.reduce((oldest,v,i,slots) => v.sequence < slots[oldest].sequence ? i : oldest, 0); applyBuff(game.slots[slot].effect,'purple'); }
    game.slots[slot] = stored;
  } else if (item.kind === 'orange') {
    const stat = item.stat;
    game.floors[stat] = Math.min(game.caps[stat], Math.round((game.floors[stat]+goldFloorBonuses[stat])*10)/10);
  } else if (item.kind === 'red') {
    for (const stat of goldStats) game.floors[stat] = Math.max(game.floors[stat],game[stat]);
  }
}
function randomEffect() { return itemRandom() < .5 ? 'power' : 'rate'; }
// Rows and pickups move at the same speed; world coordinates retain a passed row.
const pickupClearance = 12;
function pickupIntervals(minZ, maxZ) {
  const rows = game.gates.map(g => ({z:g.z, clearance:pickupClearance}));
  if (game.lastGateWorld !== null) rows.push({z:game.lastGateWorld - game.distance, clearance:pickupClearance});
  // The next scheduled row appears at z=105 after nextGate metres of travel.
  // It can move up to 0.7 m in its spawn frame, so predicted rows get 1 m extra.
  if (game.nextGate < 1000) {
    let next = 105 + game.nextGate;
    while (true) { rows.push({z:next, clearance:pickupClearance+1}); if (next > maxZ + pickupClearance+1) break; next += 48; }
  }
  rows.sort((a,b) => a.z-b.z);
  const unique = rows.filter((row,i) => i===0 || row.z-rows[i-1].z > 1e-7);
  const intervals = [];
  for (let i=1; i<unique.length; i++) {
    const a=Math.max(minZ,unique[i-1].z+unique[i-1].clearance);
    const b=Math.min(maxZ,unique[i].z-unique[i].clearance);
    if (a<=b) intervals.push([a,b]);
  }
  return intervals;
}
function spawnGreen() {
  const effect = randomEffect(), side = itemRandom() < .5 ? -1 : 1;
  const x = side * itemBetween(.12,.65);
  const intervals = pickupIntervals(24,105), total = intervals.reduce((sum,[a,b]) => sum+b-a,0);
  let offset = itemRandom()*total, z = intervals[intervals.length-1][1];
  for (const [a,b] of intervals) { if (offset <= b-a) { z=a+offset; break; } offset-=b-a; }
  game.pickups.push({kind:'green',effect,x,z});
}
function dropBoss(z, x, roll = itemRandom()) {
  const kind = roll < .90 ? 'purple' : roll < .99 ? 'orange' : 'red';
  const intervals = pickupIntervals(.5,125);
  let nearest = intervals[0][0], distance = Infinity;
  for (const [a,b] of intervals) { const candidate = clamp(z,a,b), delta = Math.abs(candidate-z); if (delta < distance) { nearest=candidate; distance=delta; } }
  const side = x < 0 ? -1 : 1;
  const item = {kind,effect:kind === 'purple' ? randomEffect() : null,x:side*clamp(Math.abs(x*.72),.12,.65),z:nearest};
  if (kind === 'orange') item.stat = goldStats[Math.floor(itemRandom()*goldStats.length)];
  game.pickups.push(item);
}
function setItemAttribute(element, name, value) {
  if (!element) return;
  const cache=element._itemAttributes || (element._itemAttributes={});
  if (cache[name]!==value) { element.setAttribute(name,value); cache[name]=value; }
}
function updateItemsHud() {
  for(let i=0;i<3;i++) {
    const id='itemSlot'+i, button=$(id), item=game.slots[i];
    const label=item?itemLabels[item.effect]:'空', disabled=!item || state!=='playing';
    const slotLabel=button.querySelector?.('.slot-label') || button;
    setItemAttribute(button,'data-filled',String(!!item));
    setItemAttribute(button,'data-kind',item?.effect || '');
    if(slotLabel.textContent!==label || button.disabled!==disabled) {
      slotLabel.textContent=label;
      button.disabled=disabled;
      button.setAttribute('aria-label',item?`道具槽 ${i+1}：使用紫色${label}`:`道具槽 ${i+1}：空`);
    }
  }
  const buffText=game.buffs.map(b=>`${itemLabels[b.effect]} ×${b.multiplier.toFixed(2)} ${b.remaining.toFixed(1)}秒`).join('\n');
  const buffStatus=$('itemBuffStatus');
  if(buffStatus.textContent!==buffText) {
    if(document.createElement && document.createTextNode) {
      if(buffStatus.children.length!==game.buffs.length) {
        buffStatus.textContent='';
        game.buffs.forEach((b,i)=>{
          if(i) buffStatus.appendChild(document.createTextNode('\n'));
          const row=document.createElement('span'); row.className='buff-row'; buffStatus.appendChild(row);
        });
      }
      game.buffs.forEach((b,i)=>{
        const row=buffStatus.children[i], text=`${itemLabels[b.effect]} ×${b.multiplier.toFixed(2)} ${b.remaining.toFixed(1)}秒`;
        setItemAttribute(row,'data-tier',b.tier);
        if(row.textContent!==text) row.textContent=text;
      });
    } else setReadout('itemBuffStatus',buffText);
  }
  const frame=game.pickupFrame?.red>fx.time?'red':game.pickupFrame?.gold>fx.time?'gold':game.buffs.some(b=>b.tier==='purple')?'purple':game.buffs.length?'green':'';
  setItemAttribute($('buffFrame'),'data-tier',frame);
  const notice=$('pickupNotice'), active=!!game.pickupNotice && fx.time<game.pickupNotice.until;
  if(notice) {
    if(notice.hidden===active) notice.hidden=!active;
    setItemAttribute(notice,'data-tier',active?(game.pickupNotice.kind==='orange'?'gold':game.pickupNotice.kind):'');
    const label=notice.querySelector?.('.pickup-notice-label');
    if(label && active && label.textContent!==game.pickupNotice.label) label.textContent=game.pickupNotice.label;
  }
  setReadout('itemFloorStatus',`保护下限 人数 ${game.floors.squad} · 火力 ${game.floors.power.toFixed(1)} · 射速 ${game.floors.rate.toFixed(1)}`);
}
function normalHp(distance) { const at1500 = 7 * Math.pow(1.48, 1500/180); return distance <= 1500 ? 7 * Math.pow(1.48, distance/180) : at1500 + .14 * (distance-1500); }
function addWave() { const level = 1 + Math.floor(game.distance / 180), count = Math.min(7, 2 + Math.floor(level / 2)), hp = normalHp(game.distance); for (let i=0; i<count; i++) { const x=rand(-.85,.85), z=108+i*rand(4,9), phase=rand(0,6), roll=Math.floor(skinRandom()*3); game.zombies.push({x,z,hp,max:hp,phase,skin:4+roll+(roll>=game.omittedNormalSkin ? 1 : 0)}); } }
function bossCoefficient() { return 1.1 - .3 * Math.pow(.8, game.bossKills); }
function addBoss(milestone) { const approach = 108/16, hp = game.squad * Number(game.power.toFixed(1)) * Number(game.rate.toFixed(1)) * approach * bossCoefficient(); game.zombies.push({boss:true, milestone, x:0, z:108, hp, max:hp, phase:0, skin:bossSkin()}); game.message = 'BOSS 来袭 · ' + milestone + ' 米'; game.messageTime = 2.5; }

// Find the first overlap during this tick, including a fast move across a lane.
function contactTime(unit, before, after) {
  let first=0, last=1;
  for(const [a,b] of [
    [unit.beforeX+unit.halfWidth-before.left,unit.x+unit.halfWidth-after.left],
    [before.right-unit.beforeX+unit.halfWidth,after.right-unit.x+unit.halfWidth],
    [unit.y+unit.halfDepth-before.top,unit.y+unit.halfDepth-after.top],
    [before.bottom-unit.y+unit.halfDepth,after.bottom-unit.y+unit.halfDepth]
  ]) {
    if(a<0&&b<0)return Infinity;
    if(a<0)first=Math.max(first,-a/(b-a));
    else if(b<0)last=Math.min(last,a/(a-b));
    if(first>last)return Infinity;
  }
  return first;
}
function pickupFootprint(item,z) {
  const p=project(item.x,z);
  const radius=pickupRadius({...item,z},p), depth=Math.max(3,radius*.25);
  return {left:p.x-radius,right:p.x+radius,top:p.y-depth,bottom:p.y+depth};
}
function gateFootprint(side,z) {
  // The small visual seam between gate panels belongs to the two lanes.
  const left=project(side===0?-.98:0,z), right=project(side===0?0:.98,z);
  return {left:left.x,right:right.x,top:left.y,bottom:left.y};
}
function advanceContacts(travel,previousX) {
  if(!game.squad)return;
  const lead=formation(game.x,0);
  const firstFoot=lead.y-Math.max(2,lead.height*.085);
  let soldiers;
  function team() {
    if(soldiers)return soldiers;
    soldiers=Array.from({length:Math.min(game.squad,24)},(_,index)=>{
      const foot=formation(game.x,index);
      return {...foot,beforeX:formation(previousX,index).x,
        halfWidth:foot.height*.24,halfDepth:Math.max(2,foot.height*.085)};
    });
    return soldiers;
  }
  for(const item of game.pickups) {
    const previousZ=item.z;
    item.z-=travel;
    const after=pickupFootprint(item,item.z);
    if(after.bottom>=firstFoot) {
      const before=pickupFootprint(item,previousZ);
      if(team().some(foot=>Number.isFinite(contactTime(foot,before,after)))) {
        item.done=true;
        collectPickup(item);
      }
    }
    if(item.z<=0)item.done=true;
  }
  game.pickups=game.pickups.filter(item=>!item.done);
  for(const gate of game.gates) {
    const previousZ=gate.z;
    gate.z-=travel;
    if(gate.done||project(0,gate.z).y<firstFoot)continue;
    let first=Infinity, chosenSide=-1;
    for(let side=0;side<gate.options.length;side++) {
      const before=gateFootprint(side,previousZ), after=gateFootprint(side,gate.z);
      for(const foot of team()) {
        const when=contactTime(foot,before,after);
        if(!Number.isFinite(when))continue;
        const center=previousX+(game.x-previousX)*when;
        if(when<first||(when===first&&side===(center<0?0:1))) {
          first=when;
          chosenSide=side;
        }
      }
    }
    if(chosenSide<0)continue;
    gate.done=true;
    gate.contactZ=gate.z;
    gate.chosenSide=chosenSide;
    game.lastGateWorld=game.distance+gate.z;
    passGate(gate,chosenSide);
  }
  game.gates=game.gates.filter(gate=>gate.z>-4);
}
function update(dt) {
  fx.time+=dt;
  fx.breach=Math.max(0,fx.breach-dt);
  if(fx.alert && (fx.alert.life-=dt)<=0) fx.alert=null;
  game.buffs.forEach(b => b.remaining -= dt); game.buffs = game.buffs.filter(b => b.remaining > 0);
  game.distance += dt*14; game.nextPickup -= dt*14; game.nextGate -= dt*14; game.nextWave -= dt*14; game.fire -= dt; game.messageTime -= dt; game.flash = Math.max(0, game.flash-dt*2);
  const previousX=fx.x;
  if (keys.arrowleft || keys.a) game.x -= dt*1.8; if (keys.arrowright || keys.d) game.x += dt*1.8; game.x = clamp(game.x,-1,1);
  fx.lean += (clamp((game.x-fx.x)/Math.max(.001,dt),-2,2)-fx.lean)*Math.min(1,dt*12);
  fx.x=game.x;
  if (game.nextGate <= 0) { addGate(); game.nextGate += game.distance < 1 ? 13 : 48; } if (game.nextWave <= 0) { addWave(); game.nextWave += Math.max(24, 36-game.distance/500); }
  if (game.nextPickup <= 0) { spawnGreen(); game.nextPickup += itemBetween(90,140); }
  advanceContacts(dt*14,previousX);
  for (const zombie of game.zombies) { zombie.z -= dt*(zombie.boss ? 16 : 18 + Math.min(8,game.distance/300)); if (zombie.z <= 0 && !zombie.dead) { zombie.dead = true; const loss = Math.min(game.squad, Math.ceil(Math.max(0,zombie.hp))); game.squad -= loss;
      if(zombie.boss || !fx.bossBreach || !fx.breach) {
        fx.breach=zombie.boss ? .75 : .35;
        fx.bossBreach=!!zombie.boss;
      }
      if(zombie.boss) fx.alert={type:'breach',text:'BOSS 突破　−'+loss+' 人',life:2.1};
      fx.messageColor='#ff9076'; game.flash = .65; game.message = (zombie.boss ? 'BOSS 突破' : '小队受到攻击') + ' −' + loss; game.messageTime = 1.8; } }
  if (game.squad <= 0) { game.squad = 0; updateHud(); end(); return; }
  while (game.distance >= game.nextBoss) { addBoss(game.nextBoss); game.nextBoss += 800; }
  let nearest;
  for (const z of game.zombies) if (!z.dead && z.z < (z.boss ? 100 : 75) && (!nearest || z.z < nearest.z)) nearest=z;
  const selected = game.x < 0 ? 0 : 1;
  let gate;
  for (const g of game.gates) if (!g.done && g.z > 0 && g.z < 75 && g.options[selected].kind === 'break' && (!gate || g.z < gate.z)) gate=g;
  // Imminent zombies take priority; otherwise the selected breakthrough gate draws fire.
  const target = nearest && (nearest.z < 18 || !gate) ? nearest : null;
  // Track the existing selection between hits. This visual clock never fires a shot.
  fx.aim=target || gate;
  fx.aimGate=!target && !!gate;
  fx.aimX=target ? target.x : selected ? .5 : -.5;
  const effectiveRate=fx.aim ? actualStat('rate') : 0;
  if(fx.aim) {
    fx.rate=clamp(effectiveRate,.2,5);
    if(!reducedMotion) fx.stream=(fx.stream+dt*(2+Math.sqrt(fx.rate)*2.3))%1;
  }
  if ((target || gate) && game.fire <= 0) { const damage = Math.max(1, game.squad*.65*actualStat('power')); if (target) { target.hp -= damage; recordShot(target.x,target.z,target); if (target.hp <= 0) { target.dead = true; game.kills++; if (target.boss) { game.bossKills++; fx.alert={type:'clear',text:'BOSS 击败　·　'+target.milestone+' m',life:2.1}; dropBoss(target.z,game.x); game.message = "BOSS 击败 · " + target.milestone + " 米"; game.messageTime = 2.5; } for(let i=0;i<7;i++) game.particles.push({x:target.x+rand(-.09,.09),z:target.z,life:rand(.25,.6),color:i%2?'#a2f459':'#f7d275'}); } } else { hitBreak(gate.options[selected], damage, game.distance); recordShot(selected ? .5 : -.5,gate.z,null); } game.fire = .42 / effectiveRate; }
  game.zombies = game.zombies.filter(z => !z.dead); game.shots.forEach(s => s.life -= dt); game.shots = game.shots.filter(s => s.life > 0); game.particles.forEach(p => p.life -= dt); game.particles = game.particles.filter(p => p.life > 0); updateHud();
}
const bossNames=['重甲暴君','深潜巨钳','冰原雪怪','熔岩巨像','菌林树怪','独眼机甲','荒漠巨蝎'];
function recordShot(x,z,target) {
  const index=fx.volley++ % squadColumns();
  if(target) target.hitTime=fx.time;
  game.shots.push({x,z,life:.13,index,origin:game.x,kind:!target?'gate':target.boss?'boss':'enemy'});
}
function project(x,z) {
  const t=clamp(1-z/125,0,1), perspective=t*(.24+.76*t);
  const halfWidth=clamp(w*.09,32,92)*(1-perspective)+Math.min(w*.42,530)*perspective;
  return {x:w/2+x*halfWidth, y:horizon+(baseline-horizon)*perspective, scale:.18+perspective*1.1};
}
function poly(points,color) {
  ctx.fillStyle=color; ctx.beginPath();
  points.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));
  ctx.closePath(); ctx.fill();
}
function line(a,b,color,width) {
  ctx.strokeStyle=color; ctx.lineWidth=width;
  ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); ctx.stroke();
}
function oval(x,y,rx,ry,color) {
  ctx.fillStyle=color; ctx.beginPath(); ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2); ctx.fill();
}
function gradient(y1,y2,top,bottom) {
  const g=ctx.createLinearGradient(0,y1,0,y2);
  g.addColorStop(0,top); g.addColorStop(1,bottom); return g;
}
function caption(text,x,y,size,color,maxWidth=w) {
  ctx.font='900 '+size+'px "Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif';
  ctx.fillStyle=color; ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillText(text,x,y,maxWidth);
}
// Atlas coordinates are relative to a 256px cell. Hip, inseam and sole positions are
// authored per pose. Claws, fists and the scorpion's pincers stay on the body.
const gait=[
  [151,123,221,247],[152,130,247,208],[151,123,220,247],[154,122,230,247],
  [175,125,247,211],[161,128,247,223],[163,126,247,224],[164,125,247,221],
  [177,120,211,247],[186,115,236,247],[183,115,230,247],[185,120,230,247],
  [194,114,229,247],[193,120,228,247],null
];
function drawCharacter(p,skin,height,phase,recoil=0,hit=0,simpleGait=false,staticPose=false) {
  const squad=skin<4, boss=skin>=8, stride=reducedMotion ? 0 : Math.sin(phase);
  const bob=reducedMotion || staticPose ? 0 : Math.abs(Math.cos(phase));
  const [width,sourceHeight]=characterBounds[skin]||characterBounds[4];
  const unit=height/(240*sourceHeight/Math.max(width,sourceHeight));
  const bodyWidth=height*width/sourceHeight;
  oval(p.x,p.y,bodyWidth*.54,height*.086,'#04101975');
  if(!isArtReady(art.characters) || !characterBounds[skin]) {
    oval(p.x,p.y-height*.5,bodyWidth*.36,height*.42,squad?'#53ded9':'#f59351');
    return;
  }
  const sx=skin%5*256, sy=Math.floor(skin/5)*256;
  const rise=bob*(squad?9:boss?5:8)+hit*9-recoil*12;
  ctx.save(); ctx.translate(p.x,p.y); ctx.scale(unit,unit);
  ctx.rotate(reducedMotion || staticPose ? 0 : stride*(boss ? .03 : squad ? .048 : .079)+(squad?fx.lean*.056:hit*.08));
  ctx.translate(-128,-248-rise);
  function part(x,y,sw,sh,dy=y,dh=sh) {
    ctx.drawImage(art.characters,sx+x,sy+y,sw,sh,x,dy,sw,dh);
  }
  if(simpleGait || !gait[skin] || height<26 || reducedMotion) {
    part(0,0,256,256);
  } else {
    const [hip,seam,leftSole,rightSole]=gait[skin];
    const swing=(squad?30:boss?13:21)*stride;
    // Keep one foot on the road and lift the other. Match each illustrated
    // sole independently because the foot on the far side is already raised.
    const leg=(sole,lift)=>(sole+2-hip)*(247-hip+rise-lift)/(sole-hip);
    part(0,hip,seam,leftSole+2-hip,hip,leg(leftSole,Math.max(0,swing)));
    part(seam,hip,256-seam,rightSole+2-hip,hip,leg(rightSole,Math.max(0,-swing)));
    part(0,0,256,hip+1);
  }
  ctx.restore();
}
function gateHeight(scale) {
  return Math.min(Math.max(30,116*scale),Math.max(48,(baseline-horizon)*.31));
}
function gatePanel(gate,side) {
  const a=project(side ? .04 : -.98,gate.z), b=project(side ? .98 : -.04,gate.z);
  const height=gateHeight(a.scale), width=b.x-a.x;
  return {x:a.x,y:a.y-height,width,height,scale:a.scale,center:(a.x+b.x)/2};
}
function drawGate(gate,labels) {
  if(gate.z<0 || gate.z>120) return;
  const selected=gate.chosenSide ?? (game.x<0 ? 0 : 1);
  const fade=gate.done ? clamp(1-(gate.contactZ-gate.z)/4,0,1) : 1;
  if(!fade) return;
  ctx.save();
  for(const [side,option] of gate.options.entries()) {
    const {x,y,width,height,scale,center}=gatePanel(gate,side);
    const color=option.color, active=side===selected, edge=Math.max(1,scale*2);
    ctx.globalAlpha=gate.done && !active ? fade*.32 : fade;
    if(!labels) {
      ctx.fillStyle=gradient(y,y+height,color+'49',color+(active?'24':'0a'));
      ctx.fillRect(x,y,width,height);
      ctx.strokeStyle=color; ctx.lineWidth=edge; ctx.strokeRect(x,y,width,height);
      if(isArtReady(art.gate)) ctx.drawImage(art.gate,x,y,width,height);
      ctx.fillStyle=color;
      ctx.fillRect(x+width*.09,y+height*.03,width*.82,edge);
      if(active) {
        ctx.fillStyle='#ccff73'; ctx.fillRect(x,y+height-edge,width,edge+1);
      }
      continue;
    }
    const lines=option.kind==='break'?[option.label,option.lock>0?'锁 '+Math.ceil(option.lock):'上限 +'+earnedCap(option)]:option.label.split(' / ');
    const font=Math.min(clamp(width*.16,10,29),height*(lines.length>1 ? .25 : .36));
    const panelH=Math.min(height*.79,font*(lines.length===2?2.62:1.63));
    const top=y+height*.12;
    ctx.fillStyle='#081821ef'; ctx.fillRect(x+edge,top,width-edge*2,panelH);
    ctx.fillStyle=color; ctx.fillRect(x+edge,top,edge,panelH);
    if(active) {
      const s=clamp(width*.055,3,9);
      poly([{x:center-s,y:y-1},{x:center+s,y:y-1},{x:center,y:y+s}],'#cbff64');
    }
    lines.forEach((label,i)=>{
      const ty=top+panelH*((i+.5)/lines.length);
      caption(label,center,ty,font*(i ? .86 : 1),i && option.kind!=='break'?'#ff9787':color,width-edge*2-5);
    });
  }
  ctx.restore();
}
// The collision footprint is the case's metal base. Its shadow extends farther.
function pickupRadius(item,p) {
  const halfWidth=project(1,item.z).x-w/2;
  const shoulder=halfWidth-Math.abs(p.x-w/2);
  return Math.max(0,Math.min(4+36*p.scale,halfWidth*.34,shoulder*.98,h*.1));
}
function drawPickup(item,p) {
  const r=pickupRadius(item,p);
  if(!r) return;
  const symbol=item.kind==='red'?'camera':item.kind==='orange'?item.stat:item.effect;
  const color=supplyColors[item.kind];
  if(item.kind==='red') {
    const pulse=reducedMotion ? 1 : .8+.2*Math.sin(fx.time*5);
    oval(p.x,p.y-r*.8,r*1.5*pulse,r*.65*pulse,'#ff3c5140');
    line({x:p.x-r*1.35,y:p.y},{x:p.x+r*1.35,y:p.y},'#ff6677aa',Math.max(1,r*.06));
    line({x:p.x-r*1.05,y:p.y-r*.2},{x:p.x+r*1.05,y:p.y-r*.2},'#ffd5d9aa',Math.max(1,r*.035));
    const rise=reducedMotion?0:(fx.time*.7%1)*r*.7;
    caption('▲',p.x,p.y-r*2.15-rise,Math.max(8,r*.55),'#ffabb3',r);
  }
  oval(p.x,p.y,r*1.1,r*.28,'#07121dd0');
  oval(p.x,p.y,r*1.02,r*.23,color+'99');
  if(isArtReady(art.supplies)) {
    const col=symbol==='squad'?3:supplyColumns[item.kind];
    const row=symbol==='rate'||symbol==='camera'?1:0;
    const u=r/118;
    ctx.drawImage(art.supplies,col*240,row*256,240,256,p.x-120*u,p.y-230*u,240*u,256*u);
  } else {
    ctx.fillStyle=color; ctx.fillRect(p.x-r,p.y-r*1.8,2*r,r*1.9);
    ctx.fillStyle='#0c2534'; ctx.fillRect(p.x-r*.84,p.y-r*1.65,1.68*r,1.44*r);
    caption(({power:'火力',rate:'射速',squad:'人数',camera:'相机'})[symbol],p.x,p.y-r*.93,r*.73,'#fff',r*1.6);
  }
}
// The bridge and its guard lights move in world metres, in the same direction
// as the gates. Rendering never advances the gate, pickup or skin random streams.
let landscapeCanvas, landscapeRevision=-1, landscapeSkyHeight, landscapeReady;
function drawLandscape(skyHeight) {
  const ready=isArtReady(art.skyline);
  // Limit the additional backing store on high-resolution displays.
  if (canvas.width > 1400 || !document.createElement) { paintLandscape(skyHeight); return; }
  if (!landscapeCanvas) landscapeCanvas=document.createElement('canvas');
  if (landscapeRevision!==canvasRevision || landscapeSkyHeight!==skyHeight || landscapeReady!==ready) {
    landscapeCanvas.width=canvas.width; landscapeCanvas.height=canvas.height;
    const cacheContext=landscapeCanvas.getContext('2d');
    if (!cacheContext) { paintLandscape(skyHeight); return; }
    const previous=ctx;
    try {
      ctx=cacheContext; ctx.setTransform(dpr,0,0,dpr,0,0);
      paintLandscape(skyHeight);
    } finally { ctx=previous; }
    landscapeRevision=canvasRevision; landscapeSkyHeight=skyHeight; landscapeReady=ready;
  }
  ctx.drawImage(landscapeCanvas,0,0,w,h);
}
function paintLandscape(skyHeight) {
  ctx.fillStyle=gradient(0,h,'#316571','#102529'); ctx.fillRect(0,0,w,h);
  if(isArtReady(art.skyline)) {
    // Crop excess sky on wide displays. Keep the waterline fixed to the bridge.
    const dh=Math.max(skyHeight,Math.min(w*.38,skyHeight*1.65));
    const dw=Math.max(w,dh*1.44), top=(skyHeight-dh)*.7;
    ctx.drawImage(art.skyline,(w-dw)/2,top,dw,dh);
    ctx.fillStyle=gradient(skyHeight*.72,top+dh,'#18363700','#153438');
    ctx.fillRect(0,skyHeight*.72,w,h);
  }
  ctx.fillStyle=gradient(0,Math.min(135,h*.22),'#04121dec','#04121d00'); ctx.fillRect(0,0,w,h*.42);
}
function drawBridge() {
  drawLandscape(horizon/.7);
  const far=project(1,125), near=project(1,0);
  function road(x,y) {
    const t=(y-horizon)/Math.max(1,baseline-horizon);
    return {x:w/2+x*(far.x-w/2+(near.x-far.x)*t),y};
  }
  function strip(left,right,color,from=horizon,to=h) {
    poly([road(left,from),road(right,from),road(right,to),road(left,to)],color);
  }
  const lane=game.x<0?-1:1;
  strip(-1.16,1.16,gradient(horizon,baseline,'#637f7c','#22363e'));
  strip(.025*lane,.995*lane,gradient(horizon,baseline,'#bdff5800','#b4ff5724'));
  for(const side of [-1,1]) {
    strip(1.02*side,1.16*side,'#112831');
    strip(1.04*side,1.085*side,'#779996');
    strip(1.12*side,1.16*side,'#415e60');
    for(const x of [.25,.72]) strip(x*side,(x+.094)*side,'#10262c23');
  }
  strip(-.015,.015,'#10242c82');
  for(let z=126-game.distance%14;z>-14;z-=14) {
    const a=project(0,clamp(z,0,125));
    const b=project(0,clamp(z+6,0,125));
    if(z<125 && z+6>0) strip(-.009,.009,'#fff3b6cd',b.y,a.y);
    if(z<0 || z>125) continue;
    line(project(-1,z),project(1,z),'#10252e74',Math.max(1,a.scale*1.7));
    for(const side of [-1,1]) {
      const p=project(side*1.105,z), u=p.scale;
      const post=Math.max(3,9*u);
      ctx.fillStyle='#0e222a'; ctx.fillRect(p.x-post*.5,p.y-post*2.5,post,post*2.7);
      ctx.fillStyle='#738d88'; ctx.fillRect(p.x-post*.5,p.y-post*2.5,post,post*.37);
      ctx.fillStyle='#ffc76d'; ctx.fillRect(p.x-post*.32,p.y-post*1.8,post*.64,post*.57);
      if(z+6<125) strip(1.04*side,1.085*side,'#ffc469',b.y,a.y);
    }
  }
  const lineY=baseline+1;
  strip(lane*.025,lane*.99,fx.breach?'#ff6546':'#ceff77',lineY,lineY+3);
  if(fx.breach>0) {
    const d=fx.breach/(fx.bossBreach ? .75 : .35), radius=(fx.bossBreach?116:62)*(1-d);
    ctx.save(); ctx.globalAlpha=d;
    strip(-1,1,gradient(lineY-65,lineY,'#ff442000','#f4533990'),lineY-65,lineY+6);
    if(!reducedMotion) strip(-1,1,'#ff9476',lineY-radius,lineY-radius+2);
    ctx.restore();
  }
}
function squadColumns() {
  const n=Math.min(game.squad,24);
  return Math.ceil(n/Math.ceil(n/6));
}
function formation(x,index) {
  const n=Math.min(game.squad,24), columns=squadColumns();
  const row=Math.floor(index/columns), rowSize=Math.min(columns,n-row*columns);
  const spacing=clamp(Math.min(w*.067,h*.043),16,34);
  const player=project(x*.72,0);
  const height=Math.min(spacing*1.9,h*.085);
  const rows=Math.ceil(n/columns);
  return {x:player.x+(index%columns-(rowSize-1)/2)*spacing,
    y:player.y-(rows-1-row)*height*.38-4,height};
}
const sharedPhases=[.35,Math.PI/2,Math.PI+.35,Math.PI*1.5];
let squadCanvas, squadCacheKey='', squadFrames=[];
function drawSquad() {
  const count=Math.min(24,game.squad), skin=squadSkin();
  const aim=fx.aim, muzzles=fx.muzzles;
  const phase=reducedMotion ? 0 : fx.time*13;
  const pulse=reducedMotion ? 0 : fx.stream;
  const kick=aim && !reducedMotion ? Math.max(0,1-pulse*3.8) : 0;
  const tilt=reducedMotion ? 0 : Math.sin(phase)*.048+fx.lean*.056;
  const anchor=project(game.x*.72,0), first=formation(game.x,0);
  const bob=reducedMotion ? 0 : first.height*(-Math.abs(Math.cos(phase))*.035+kick*.03);
  const cos=Math.cos(tilt), sin=Math.sin(tilt);
  const spacing=clamp(Math.min(w*.067,h*.043),16,34);
  const cw=Math.ceil(spacing*squadColumns()+first.height*2), ch=Math.ceil(first.height*4);
  const key=[canvasRevision,count,skin,cw,ch,isArtReady(art.characters)].join(':');
  const frame=reducedMotion ? 0 : Math.floor(phase/(Math.PI*2)*4)%4;
  if(squadCacheKey!==key) { squadFrames=[]; squadCacheKey=key; }
  squadCanvas=squadFrames[frame];
  let cached=false;
  if(document.createElement && cw*dpr<=1400 && ch*dpr<=1400) {
    if(!squadCanvas) {
      squadCanvas=document.createElement('canvas');
      const pixelWidth=Math.ceil(cw*dpr), pixelHeight=Math.ceil(ch*dpr);
      if(squadCanvas.width!==pixelWidth) squadCanvas.width=pixelWidth;
      if(squadCanvas.height!==pixelHeight) squadCanvas.height=pixelHeight;
      const cacheContext=squadCanvas.getContext('2d');
      if(cacheContext) {
        const previous=ctx;
        try {
          ctx=cacheContext; ctx.setTransform(1,0,0,1,0,0); ctx.clearRect(0,0,squadCanvas.width,squadCanvas.height);
          ctx.setTransform(dpr,0,0,dpr,0,0);
          for(let i=0;i<count;i++) {
            const p=formation(game.x,i);
            p.x=p.x-anchor.x+cw/2; p.y=p.y-anchor.y+ch-first.height*.35;
            drawSharedCharacter(p,skin,p.height,frame);
          }
          squadFrames[frame]=squadCanvas;
        } finally { ctx=previous; }
      }
    }
    if(squadFrames[frame]) {
      ctx.save(); ctx.translate(anchor.x,anchor.y+bob); ctx.rotate(tilt);
      ctx.drawImage(squadCanvas,-cw/2,-ch+first.height*.35,cw,ch); ctx.restore();
      cached=true;
    }
  }
  for(let i=0;i<count;i++) {
    const p=formation(game.x,i);
    if(!cached) {
      ctx.save(); ctx.translate(anchor.x,anchor.y+bob); ctx.rotate(tilt);
      p.x-=anchor.x; p.y-=anchor.y;
      drawSharedCharacter(p,skin,p.height,frame);
      p.x+=anchor.x; p.y+=anchor.y; ctx.restore();
    }
    if(!aim) continue;
    const mx=p.x-anchor.x+p.height*.21, my=p.y-anchor.y-p.height*.77;
    muzzles[i*3]=anchor.x+mx*cos-my*sin;
    muzzles[i*3+1]=anchor.y+bob+mx*sin+my*cos;
    muzzles[i*3+2]=pulse;
  }
  if(!aim) return;
  const end=project(fx.aimX,aim.z);
  end.y-=fx.aimGate ? gateHeight(end.scale)*.19 : enemyHeight(end.scale,aim.boss)*.55;
  drawSalvo(count,end);
}
// A fixed number of advancing dashes, shared across the formation.
// Reuse their coordinates for the copper edge and ivory tip.
function drawSalvo(count,end) {
  const m=fx.muzzles, trails=fx.trails;
  const trailCount=reducedMotion ? Math.min(count,6) : Math.min(count,16);
  const weight=clamp(Math.min(w,h)/390,.78,1.25)*(count>15 ? .8 : 1);
  let used=0;
  ctx.save();
  ctx.lineCap='round';
  ctx.beginPath();
  const centerX=m[0], centerY=m[1], centerDist=Math.max(1,Math.hypot(end.x-centerX,end.y-centerY));
  const outlineX=(end.x-centerX)/centerDist, outlineY=(end.y-centerY)/centerDist;
  for(let i=0;i<count;i++) {
    const x=m[i*3], y=m[i*3+1];
    ctx.moveTo(x-outlineX*7*weight,y-outlineY*7*weight);
    ctx.lineTo(x,y);
  }
  for(let i=0;i<trailCount;i++) {
    const index=Math.floor(i*count/trailCount);
    const x=m[index*3],y=m[index*3+1],pulse=m[index*3+2];
    const dx=end.x-x,dy=end.y-y,dist=Math.max(1,Math.hypot(dx,dy));
    const ux=dx/dist,uy=dy/dist;
    const length=Math.min(dist*.46,(10+(i%5)*3)*weight)*(1-.38*pulse);
    const tip=pulse*(dist-length)+length;
    trails[used++]=x+ux*(tip-length);
    trails[used++]=y+uy*(tip-length);
    trails[used++]=x+ux*tip;
    trails[used++]=y+uy*tip;
  }
  ctx.strokeStyle='#0a1a25';ctx.lineWidth=4*weight;ctx.stroke();
  // Let dashes run behind a nearer supply's icon. The muzzle stays in front.
  ctx.save();
  let minX=Infinity, minY=Infinity, maxX=-Infinity, maxY=-Infinity;
  for(let i=0;i<used;i+=2) { minX=Math.min(minX,trails[i]); maxX=Math.max(maxX,trails[i]); minY=Math.min(minY,trails[i+1]); maxY=Math.max(maxY,trails[i+1]); }
  const margin=2*weight;
  for(const item of game.pickups) {
    if(item.z>=fx.aim.z) continue;
    const p=project(item.x,item.z),r=pickupRadius(item,p);
    if(p.x+.72*r<minX-margin || p.x-.72*r>maxX+margin || p.y-.34*r<minY-margin || p.y-1.58*r>maxY+margin) continue;
    ctx.beginPath();ctx.rect(0,0,w,h);
    ctx.rect(p.x-.72*r,p.y-1.58*r,1.44*r,1.24*r);
    ctx.clip('evenodd');
  }
  for(let pass=0;pass<2;pass++) {
    ctx.beginPath();
    for(let i=0;i<used;i+=4) {
      const x=trails[i],y=trails[i+1],tx=trails[i+2],ty=trails[i+3];
      ctx.moveTo(pass ? x+(tx-x)*.32 : x,pass ? y+(ty-y)*.32 : y);
      ctx.lineTo(tx,ty);
    }
    ctx.strokeStyle=pass ? '#fffbd5' : '#ff962ce8';
    ctx.lineWidth=weight*(pass ? 1.65 : 3.6);
    ctx.stroke();
  }
  ctx.restore();
  for(let pass=0;pass<2;pass++) {
    ctx.beginPath();
    for(let i=0;i<count;i++) {
      const x=m[i*3],y=m[i*3+1],pulse=m[i*3+2];
      const r=(reducedMotion ? 2.4 : 2.1+Math.max(0,1-pulse*2.6)*3.8)*weight*(pass ? .57 : 1);
      ctx.moveTo(x,y-2*r);ctx.lineTo(x+r*.42,y-r*.36);
      ctx.lineTo(x+r*1.35,y);ctx.lineTo(x+r*.4,y+r*.26);
      ctx.lineTo(x,y+r);ctx.lineTo(x-r*.4,y+r*.26);
      ctx.lineTo(x-r*1.35,y);ctx.lineTo(x-r*.42,y-r*.36);ctx.closePath();
    }
    ctx.fillStyle=pass ? '#fffde8' : '#ff9c25eb';ctx.fill();
  }
  ctx.restore();
}
function enemyHeight(scale,boss) {
  return Math.min((boss?151:76)*scale+(boss?14:5),h*(boss ? .225 : .109));
}
const enemyFrames = new Map();
function drawSharedCharacter(p,skin,height,frame) {
  if(!isArtReady(art.characters) || !document.createElement) {
    drawCharacter(p,skin,height,reducedMotion ? 0 : sharedPhases[frame],0,0,false,true); return;
  }
  const key=skin+':'+frame;
  let sprite=enemyFrames.get(key);
  if(!sprite) {
    sprite=document.createElement('canvas'); sprite.width=160; sprite.height=140;
    const spriteContext=sprite.getContext('2d');
    if(!spriteContext) { drawCharacter(p,skin,height,reducedMotion ? 0 : sharedPhases[frame],0,0,false,true); return; }
    const previous=ctx;
    try { ctx=spriteContext; drawCharacter({x:80,y:125},skin,100,reducedMotion ? 0 : sharedPhases[frame],0,0,false,true); }
    finally { ctx=previous; }
    enemyFrames.set(key,sprite);
  }
  ctx.drawImage(sprite,p.x-height*.8,p.y-height*1.25,height*1.6,height*1.4);
}
function drawEnemy(z,p) {
  const height=enemyHeight(p.scale,z.boss), hit=clamp(1-(fx.time-(z.hitTime??-1))/.15,0,1);
  const phase=z.boss ? fx.time*5.4+z.phase : fx.time*8.7;
  if(z.boss) {
    const radius=height*(.49+(reducedMotion?0:Math.sin(phase)*.025));
    oval(p.x,p.y,radius,height*.133,'#ff532241');
    ctx.strokeStyle='#ff8554'; ctx.lineWidth=1.7;
    ctx.beginPath(); ctx.ellipse(p.x,p.y,radius,height*.133,0,0,Math.PI*2); ctx.stroke();
  }
  if(z.boss || hit) drawCharacter(p,z.skin,height,phase,0,hit,false);
  else drawSharedCharacter(p,z.skin,height,reducedMotion ? 0 : Math.floor(phase/(Math.PI*2)*4)%4);
  if(z.boss) return;
  const bw=Math.max(10,height*.5);
  ctx.fillStyle='#112731'; ctx.fillRect(p.x-bw/2,p.y-height-6,bw,3);
  ctx.fillStyle=hit?'#fff5bf':'#ffa875'; ctx.fillRect(p.x-bw/2,p.y-height-6,bw*z.hp/z.max,3);
}
// Only a real hit produces impact sparks. The stream itself has no hit test.
function drawShot(s) {
  const end=project(s.x,s.z), boss=s.kind==='boss';
  end.y-=s.kind==='gate' ? gateHeight(end.scale)*.19 : enemyHeight(end.scale,boss)*.55;
  const strength=clamp(s.life/.13,0,1);
  const r=reducedMotion ? 7 : (boss?24:16)*(1-strength)+4;
  ctx.save();ctx.globalAlpha=strength;
  ctx.beginPath();
  for(let i=0;i<(boss?9:6);i++) {
    const angle=i*2.4+s.index;
    const x=Math.cos(angle)*r,y=Math.sin(angle)*r;
    ctx.moveTo(end.x+x*.32,end.y+y*.32);
    ctx.lineTo(end.x+x,end.y+y);
  }
  ctx.lineWidth=boss?2.9:2.1;
  ctx.strokeStyle=s.kind==='gate'?'#93fdff':'#fff7b1';
  ctx.stroke();ctx.restore();
}
function drawMessage() {
  if(game.messageTime<=0 || game.message.startsWith('BOSS')) return;
  const size=h<=500?12:14, y=baseline+(h<=500?15:20);
  ctx.save(); ctx.globalAlpha=Math.min(1,game.messageTime*4);
  caption(game.message,w/2,y,size,fx.messageColor,w*.94);
  ctx.restore();
}
function drawIntro() {
  const portrait=w<=680 && h>500, center=w*(portrait ? .5 : .745);
  const base=portrait?Math.min(h*.37,h-353):h*.585;
  const unit=Math.min(w*(portrait ? .48 : .255),h*(portrait ? .255 : .42),base*.72);
  drawLandscape(base*1.15);
  // The same bridge continues beneath the title cast, with a low vanishing
  // point to leave the skyline clear behind their silhouettes.
  const deckY=base-unit*.15, deckEnd=base+unit*.92;
  const deck=(x,d)=>({x:center+unit*x*(.57+d*2.7),y:deckY+d*(deckEnd-deckY)});
  poly([deck(-1,0),deck(1,0),deck(1,1),deck(-1,1)],gradient(deckY,deckEnd,'#466566','#0d252c'));
  for(const side of [-1,1]) {
    poly([deck(.9*side,0),deck(.96*side,0),deck(.96*side,1),deck(.9*side,1)],'#c9a754');
    line(deck(.22*side,0),deck(.22*side,1),'#789a8d63',unit*.035);
    for(let i=0;i<5;i++) {
      const t=.015+i*.128;
      line(deck(side*.97,t),deck(side*.9,t+.028),'#132a2e',unit*.047);
    }
  }
  ctx.fillStyle=gradient(base*.75,h,'#122e3a00','#061420'); ctx.fillRect(0,base*.75,w,h);
  for(let i=0;i<26;i++) {
    const t=(i*.379+fx.time*.08)%1;
    oval(center+Math.sin(i*54)*unit*(.88+t*.37),base+unit*(.39-1.4*t),1+i%2,1+i%2,'#ffd16b9c');
  }
  for(const [skin,x,y,scale] of [[7,-.81,.1,.45],[6,.83,.07,.49],[8,0,0,1],[5,-.52,.21,.59],[4,.52,.23,.63]]) {
    drawCharacter({x:center+x*unit,y:base+y*unit},skin,scale*unit,fx.time*2.25+skin);
  }
  for(const side of [-1,1]) {
    const beam={x:center+unit*.18*side,y:base+unit*.21};
    const tip={x:center+unit*.33*side,y:base-unit*.19};
    line(beam,tip,'#ffc240',unit*.014);
    line(beam,tip,'#fffacd',unit*.005);
    oval(beam.x,beam.y,unit*.017,unit*.03,'#ffcf53');
  }
  for(let i=0;i<3;i++) {
    drawCharacter({x:center+(i-1)*unit*.198,y:base+unit*(i===1 ? .53 : .43)},[0,3,2][i],unit*(i===1 ? .49 : .37),fx.time*6+i);
  }
}
const renderThings=[], renderThingPool=[];
function appendRenderThings(objects,type,count) {
  for (const obj of objects) {
    const entry=renderThingPool[count] || (renderThingPool[count]={});
    entry.type=type; entry.obj=obj; renderThings[count++]=entry;
  }
  return count;
}
function draw() {
  if(state==='start') { drawIntro(); return; }
  drawBridge();
  const things=renderThings;
  let count=appendRenderThings(game.gates,'gate',0);
  count=appendRenderThings(game.zombies,'enemy',count);
  count=appendRenderThings(game.pickups,'pickup',count);
  things.length=count;
  things.sort((a,b)=>b.obj.z-a.obj.z);
  for(const {type,obj} of things) {
    if(type==='gate') drawGate(obj,false);
    else if(type==='pickup') drawPickup(obj,project(obj.x,obj.z));
    else drawEnemy(obj,project(obj.x,obj.z));
  }
  for(const [i,dust] of game.particles.entries()) {
    const p=project(dust.x,dust.z), age=1-dust.life/.6;
    oval(p.x+Math.sin(i*2.4)*age*16,p.y-(35+age*40)*p.scale,2.5*(1-age),2.5*(1-age),dust.color);
  }
  if(game.squad>0) {
    drawSquad();
    for(let i=Math.max(0,game.shots.length-2);i<game.shots.length;i++) drawShot(game.shots[i]);
    // Keep the labels readable over tracers and a crowded formation.
    for(const {type,obj} of things) if(type==='gate') drawGate(obj,true);
  }
  ctx.fillStyle=gradient(baseline,h,'#07172088','#06141eee');
  ctx.fillRect(0,baseline+5,w,h);
  drawMessage();
}
let lastDrawState, lastDrawRevision, lastDrawArt;
function frame(now) {
  const dt=Math.min((now-last)/1000,.05);
  last=now;
  if(state==='playing') update(dt);
  else if(state==='start' && !reducedMotion) fx.time+=dt;
  const artReady=(isArtReady(art.characters)?1:0) | (isArtReady(art.skyline)?2:0) | (isArtReady(art.gate)?4:0) | (isArtReady(art.supplies)?8:0);
  if (state === 'playing' || (state === 'start' && !reducedMotion) || state !== lastDrawState || canvasRevision !== lastDrawRevision || artReady !== lastDrawArt) {
    draw();
    lastDrawState=state; lastDrawRevision=canvasRevision; lastDrawArt=artReady;
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
})();
