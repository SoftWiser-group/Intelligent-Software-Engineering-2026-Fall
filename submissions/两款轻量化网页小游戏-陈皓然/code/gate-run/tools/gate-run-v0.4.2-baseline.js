(() => {
'use strict';
const canvas = document.getElementById('game'), ctx = canvas.getContext('2d');
const $ = id => document.getElementById(id);
let w, h, dpr, state = 'start', game, last = 0, keys = {}, pointer = null;
// Keep item draws independent of the existing gate and combat random stream.
let itemSeed = Date.now() >>> 0;
let itemRandom = () => { itemSeed = (1664525 * itemSeed + 1013904223) >>> 0; return itemSeed / 4294967296; };
const itemBetween = (a,b) => a + itemRandom() * (b-a);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const rand = (a, b) => a + Math.random() * (b - a);
function resize() { dpr = Math.min(devicePixelRatio || 1, 2); w = innerWidth; h = innerHeight; canvas.width = w * dpr; canvas.height = h * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
addEventListener('resize', resize); resize();
function reset() { game = { distance:0, kills:0, squad:8, power:1, rate:1, caps:{squad:120,power:8,rate:5}, floors:{squad:1,power:.2,rate:.2}, pickups:[], nextPickup:itemBetween(80,120), slots:[null,null,null], pickupSequence:0, buffs:[], lastBreakAt:-Infinity, breakCount:0, x:0, gates:[], lastGateWorld:null, zombies:[], particles:[], shots:[], nextGate:0, nextWave:24, nextBoss:1500, bossKills:0, fire:0, flash:0, message:'', messageTime:0 }; keys = {}; pointer = null; }
reset();
function showPanel(id) { $('overlay').classList.remove('hidden'); ['startPanel','endPanel','pausePanel'].forEach(p => $(p).classList.toggle('hidden', p !== id)); }
function start() { reset(); state = 'playing'; $('overlay').classList.add('hidden'); last = performance.now(); updateHud(); }
function pause() { if (state !== 'playing') return; state = 'paused'; keys = {}; pointer = null; showPanel('pausePanel'); }
function resume() { if (state !== 'paused') return; state = 'playing'; $('overlay').classList.add('hidden'); last = performance.now(); }
function end() { state = 'over'; let best = 0; try { best = Math.max(Number(localStorage.getItem('gateRunBest')) || 0, Math.floor(game.distance)); localStorage.setItem('gateRunBest', best); } catch (_) { best = Math.floor(game.distance); } $('finalDistance').textContent = Math.floor(game.distance); $('finalKills').textContent = game.kills; $('best').textContent = best; showPanel('endPanel'); }
$('startButton').onclick = start; $('restartButton').onclick = start; $('pauseButton').onclick = pause; $('resumeButton').onclick = resume;
const helpDialog = $('helpDialog');
let helpPaused = false;
$('helpButton').onclick = () => { if (helpDialog.open) return; helpPaused = state === 'playing'; if (helpPaused) pause(); helpDialog.showModal(); };
helpDialog.addEventListener('close', () => { if (helpPaused) { helpPaused = false; resume(); } });
for (let i=0; i<3; i++) $('itemSlot'+i).onclick = () => { if (state === 'playing') useSlot(i); };
addEventListener('keydown', e => { if (helpDialog.open) return; if (['1','2','3'].includes(e.key)) { if (state === 'playing' && !e.repeat) useSlot(Number(e.key)-1); return; } if (state === 'playing' && ['ArrowLeft','ArrowRight','a','d','A','D'].includes(e.key)) e.preventDefault(); if (e.key === 'Escape' || e.key === 'p' || e.key === 'P') { if (!e.repeat) state === 'playing' ? pause() : resume(); } keys[e.key.toLowerCase()] = true; });
addEventListener('keyup', e => { keys[e.key.toLowerCase()] = false; });
addEventListener('blur', () => { if (state === 'playing') pause(); });
canvas.addEventListener('pointerdown', e => { if (state !== 'playing') return; pointer = e.clientX; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener('pointermove', e => { if (pointer === null || state !== 'playing') return; game.x = clamp(game.x + (e.clientX - pointer) / (Math.min(w * .72, 760) * .42), -1, 1); pointer = e.clientX; });
canvas.addEventListener('pointerup', () => pointer = null); canvas.addEventListener('pointercancel', () => pointer = null);
for (const [id, key] of [['leftButton','arrowleft'],['rightButton','arrowright']]) { const b = $(id); b.addEventListener('pointerdown', e => { e.preventDefault(); keys[key] = true; b.setPointerCapture(e.pointerId); }); for (const event of ['pointerup','pointercancel','lostpointercapture']) b.addEventListener(event, () => keys[key] = false); }
function updateHud() { updateItemsHud(); $('distance').textContent = Math.floor(game.distance); $('kills').textContent = game.kills; $('squad').textContent = game.squad + ' / ' + game.caps.squad; $('power').textContent = game.power.toFixed(1) + ' / ' + game.caps.power.toFixed(1); $('rate').textContent = game.rate.toFixed(1) + ' / ' + game.caps.rate.toFixed(1); $('actualStats').textContent = `实际数值　火力 ${formatActual(actualStat('power'))}　射速 ${formatActual(actualStat('rate'))}`; $('waveLabel').textContent = '危机等级 ' + String(1 + Math.floor(game.distance / 180)).padStart(2,'0'); const gate = game.gates.find(g => !g.done && g.z <= 75 && g.options[game.x < 0 ? 0 : 1].kind === 'break'); const status = $('gateStatus'); if (!gate) { status.classList.add('hidden'); return; } const option = gate.options[game.x < 0 ? 0 : 1]; status.classList.remove('hidden'); status.textContent = option.lock > 0 ? `${option.name}破限门 · 破锁 ${Math.ceil(option.lock)} / 30` : `${option.name}破限门 · 已积累 +${earnedCap(option)} · 通过此门领取`; }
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
// These are base ordinary pairs, before tutorial and breakthrough overrides.
function ordinaryPair(distance) {
  const roll = Math.random(), negativeCount = roll < .46 ? 0 : roll < .82 ? 1 : 2;
  const positive = [0,1,2,3,4,5,6,7], division = [10,11,12], subtraction = [8,9,13];
  function take(pool) { return pool.splice(Math.floor(Math.random()*pool.length),1)[0]; }
  function negative() {
    const useDivision = division.length && (!subtraction.length || Math.random() < (distance < 1500 ? .45 : .5));
    return take(useDivision ? division : subtraction);
  }
  const pair = [];
  for (let i=0; i<negativeCount; i++) pair.push(negative());
  while (pair.length < 2) pair.push(take(positive));
  const orientation = Math.random();
  if (orientation < .5) pair.reverse();
  // The fractional half is uniform independent of orientation; offset the sides
  // so at most one pure-positive choice becomes a rare multiplier.
  const rareRoll = (orientation * 2) % 1;
  for (let side=0; side<2; side++) {
    const roll = (rareRoll + side*.5) % 1;
    if (pair[side] < 5 && roll < .05) pair[side] = roll < .025 ? 14 : 15;
  }
  return pair;
}
function addGate() { let [a,b] = ordinaryPair(game.distance); if (game.distance < 100) { a = 0; b = 3; } const options = [choices[a](), choices[b]()]; if (game.distance >= 220 && game.distance - game.lastBreakAt >= 192) { const side = game.breakCount % 2; options[side] = breakOption(['squad','power','rate'][game.breakCount % 3]); game.breakCount++; game.lastBreakAt = game.distance; } game.gates.push({z:game.distance < 1 ? 70 : 105, options}); }
function hitBreak(option, damage, runMeters) { let effective = damage * (.2 + .8 / (1 + Math.max(0,runMeters)/400)); if (option.lock > 0) { const used = Math.min(option.lock, effective); option.lock -= used; effective -= used; } option.damage += effective; }
function passGate(gate, side) { const option = gate.options[side]; if (option.kind === 'break') { const earned = earnedCap(option); if (earned > 0) { game.caps[option.stat] = Math.round((game.caps[option.stat] + earned)*10)/10; game.message = option.name + '上限 +' + earned + '（当前数值不变）'; } else game.message = option.lock > 0 ? '锁未击破，上限未提升' : '已破锁，伤害不足以提升上限'; } else { option.apply(); game.message = option.label; } game.messageTime = 1.8; game.flash = .3; }
const itemLabels = {power:'火力', rate:'射速'};
function applyBuff(effect, tier) {
  const duration = tier === 'purple' ? 8 : 5, multiplier = tier === 'purple' ? (effect === 'power' ? 1.65 : 1.60) : (effect === 'power' ? 1.30 : 1.35);
  const existing = game.buffs.find(b => b.effect === effect && b.tier === tier);
  if (existing) existing.remaining = duration;
  else game.buffs.push({effect,tier,multiplier,remaining:duration});
}
function buffMultiplier(effect) { return Math.max(1, ...game.buffs.filter(b => b.effect === effect).map(b => b.multiplier)); }
function actualStat(stat) { return Math.min(game[stat]*buffMultiplier(stat),game.caps[stat]); }
function formatActual(value) { return value.toFixed(3).replace(/(\.\d*?[1-9])0+$|\.0+$/, (_, fraction) => fraction || '.0'); }
function useSlot(index) { const item = game.slots[index]; if (!item) return; game.slots[index] = null; applyBuff(item.effect,'purple'); updateHud(); }
function collectPickup(item) {
  if (item.kind === 'green') applyBuff(item.effect,'green');
  else if (item.kind === 'purple') {
    const stored = {effect:item.effect, sequence:++game.pickupSequence};
    let slot = game.slots.findIndex(v => !v);
    if (slot < 0) { slot = game.slots.reduce((oldest,v,i,slots) => v.sequence < slots[oldest].sequence ? i : oldest, 0); applyBuff(game.slots[slot].effect,'purple'); }
    game.slots[slot] = stored;
  } else if (item.kind === 'orange') {
    const amount = {squad:20,power:1.2,rate:.8}[item.stat];
    game.floors[item.stat] = Math.min(game.caps[item.stat], Math.round((game.floors[item.stat]+amount)*10)/10);
  } else if (item.kind === 'red') {
    for (const stat of ['squad','power','rate']) game.floors[stat] = Math.max(game.floors[stat],game[stat]);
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
  game.pickups.push({kind,effect:kind === 'purple' ? randomEffect() : null,stat:kind === 'orange' ? ['squad','power','rate'][Math.floor(itemRandom()*3)] : null,x:side*clamp(Math.abs(x*.72),.12,.65),z:nearest});
}
function updateItemsHud() {
  for (let i=0; i<3; i++) { const button=$('itemSlot'+i), item=game.slots[i]; button.textContent = item ? itemLabels[item.effect] : '空'; button.disabled = !item || state !== 'playing'; button.setAttribute('aria-label', item ? `道具槽 ${i+1}：使用紫色${itemLabels[item.effect]}` : `道具槽 ${i+1}：空`); }
  $('itemBuffStatus').textContent = game.buffs.map(b => `${itemLabels[b.effect]} ×${b.multiplier.toFixed(2)} ${b.remaining.toFixed(1)}秒`).join('\n');
  $('itemFloorStatus').textContent = `保护下限 人数 ${game.floors.squad} · 火力 ${game.floors.power.toFixed(1)} · 射速 ${game.floors.rate.toFixed(1)}`;
}
function normalHp(distance) { const at1500 = 7 * Math.pow(1.48, 1500/180); return distance <= 1500 ? 7 * Math.pow(1.48, distance/180) : at1500 + .14 * (distance-1500); }
function addWave() { const level = 1 + Math.floor(game.distance / 180), count = Math.min(7, 2 + Math.floor(level / 2)), hp = normalHp(game.distance); for (let i=0; i<count; i++) game.zombies.push({x:rand(-.85,.85), z:108 + i*rand(4,9), hp, max:hp, phase:rand(0,6)}); }
function bossCoefficient() { return 1.1 - .3 * Math.pow(.8, game.bossKills); }
function addBoss(milestone) { const approach = 108/16, hp = game.squad * Number(game.power.toFixed(1)) * Number(game.rate.toFixed(1)) * approach * bossCoefficient(); game.zombies.push({boss:true, milestone, x:0, z:108, hp, max:hp, phase:0}); game.message = 'BOSS 来袭 · ' + milestone + ' 米'; game.messageTime = 2.5; }
function update(dt) {
  game.buffs.forEach(b => b.remaining -= dt); game.buffs = game.buffs.filter(b => b.remaining > 0);
  game.distance += dt*14; game.nextPickup -= dt*14; game.nextGate -= dt*14; game.nextWave -= dt*14; game.fire -= dt; game.messageTime -= dt; game.flash = Math.max(0, game.flash-dt*2);
  if (keys.arrowleft || keys.a) game.x -= dt*1.8; if (keys.arrowright || keys.d) game.x += dt*1.8; game.x = clamp(game.x,-1,1);
  if (game.nextGate <= 0) { addGate(); game.nextGate += game.distance < 1 ? 13 : 48; } if (game.nextWave <= 0) { addWave(); game.nextWave += Math.max(24, 36-game.distance/500); }
  if (game.nextPickup <= 0) { spawnGreen(); game.nextPickup += itemBetween(90,140); }
  for (const item of game.pickups) { item.z -= dt*14; if (item.z <= 0 && !item.done) { item.done = true; if ((item.x < 0) === (game.x < 0)) collectPickup(item); } } game.pickups = game.pickups.filter(item => !item.done);
  for (const gate of game.gates) { gate.z -= dt*14; if (gate.z <= 0 && !gate.done) { gate.done = true; game.lastGateWorld = game.distance + gate.z; passGate(gate, game.x < 0 ? 0 : 1); } } game.gates = game.gates.filter(g => g.z > -4);
  for (const zombie of game.zombies) { zombie.z -= dt*(zombie.boss ? 16 : 18 + Math.min(8,game.distance/300)); if (zombie.z <= 0 && !zombie.dead) { zombie.dead = true; const loss = Math.min(game.squad, Math.ceil(Math.max(0,zombie.hp))); game.squad -= loss; game.flash = .65; game.message = (zombie.boss ? 'BOSS 突破' : '小队受到攻击') + ' −' + loss; game.messageTime = 1.8; } }
  if (game.squad <= 0) { game.squad = 0; updateHud(); end(); return; }
  while (game.distance >= game.nextBoss) { addBoss(game.nextBoss); game.nextBoss += 800; }
  const targets = game.zombies.filter(z => !z.dead && z.z < (z.boss ? 100 : 75)).sort((a,b) => a.z-b.z);
  const selected = game.x < 0 ? 0 : 1;
  const gate = game.gates.filter(g => !g.done && g.z > 0 && g.z < 75 && g.options[selected].kind === 'break').sort((a,b) => a.z-b.z)[0];
  // Imminent zombies take priority; otherwise the selected breakthrough gate draws fire.
  const target = targets[0] && (targets[0].z < 18 || !gate) ? targets[0] : null;
  if ((target || gate) && game.fire <= 0) { const damage = Math.max(1, game.squad*.65*actualStat('power')); if (target) { target.hp -= damage; game.shots.push({x:target.x,z:target.z,life:.13}); if (target.hp <= 0) { target.dead = true; game.kills++; if (target.boss) { game.bossKills++; dropBoss(target.z,game.x); game.message = "BOSS 击败 · " + target.milestone + " 米"; game.messageTime = 2.5; } for(let i=0;i<7;i++) game.particles.push({x:target.x+rand(-.09,.09),z:target.z,life:rand(.25,.6),color:i%2?'#a2f459':'#f7d275'}); } } else { hitBreak(gate.options[selected], damage, game.distance); game.shots.push({x:selected ? .5 : -.5,z:gate.z,life:.13}); } game.fire = .42 / actualStat('rate'); }
  game.zombies = game.zombies.filter(z => !z.dead); game.shots.forEach(s => s.life -= dt); game.shots = game.shots.filter(s => s.life > 0); game.particles.forEach(p => p.life -= dt); game.particles = game.particles.filter(p => p.life > 0); updateHud();
}
function project(x,z) { const t = clamp(1-z/125,0,1), curve = t*t; return {x:w/2+x*(w*.035+Math.min(w*.38,500)*curve), y:h*.26+h*.68*curve, scale:.18+curve*1.1}; }
function poly(points, color) { ctx.fillStyle=color; ctx.beginPath(); points.forEach((p,i) => i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y)); ctx.closePath(); ctx.fill(); }
function line(a,b,color,width) { ctx.strokeStyle=color; ctx.lineWidth=width; ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); ctx.stroke(); }
function person(x,y,s,zombie,phase) { ctx.save(); ctx.translate(x,y); ctx.scale(s,s); ctx.fillStyle='rgba(0,0,0,.24)'; ctx.beginPath(); ctx.ellipse(0,1,13,5,0,0,7); ctx.fill(); const swing=Math.sin(phase)*3; ctx.strokeStyle=zombie?'#536d48':'#263f48'; ctx.lineWidth=5; ctx.lineCap='round'; line({x:-4,y:-13},{x:-5-swing,y:-1},ctx.strokeStyle,5); line({x:4,y:-13},{x:5+swing,y:-1},ctx.strokeStyle,5); ctx.fillStyle=zombie?'#718f5a':'#4e9d9f'; ctx.fillRect(-8,-29,16,17); ctx.strokeStyle=zombie?'#819c66':'#d3ad87'; line({x:-7,y:-25},{x:-13,y:-16},ctx.strokeStyle,4); line({x:7,y:-25},{x:14,y:-19},ctx.strokeStyle,4); ctx.fillStyle=zombie?'#a2b888':'#dcb995'; ctx.beginPath(); ctx.arc(0,-34,7,0,7); ctx.fill(); ctx.fillStyle=zombie?'#455a40':'#304c50'; ctx.fillRect(-6,-41,12,4); if(!zombie){ctx.fillStyle='#283a3a';ctx.fillRect(4,-25,14,4);} ctx.restore(); }
function drawGate(g) { const z=g.z; if(z<0||z>120)return; for(let i=0;i<2;i++){const left=project(i===0?-.98:.04,z),right=project(i===0?-.04:.98,z), p=project(0,z); const height=Math.max(22,155*p.scale), color=g.options[i].color; ctx.save(); ctx.shadowColor=color; ctx.shadowBlur=14*p.scale; ctx.fillStyle=color+'30'; ctx.fillRect(left.x,left.y-height,right.x-left.x,height); ctx.strokeStyle=color; ctx.lineWidth=Math.max(1,3*p.scale); ctx.strokeRect(left.x,left.y-height,right.x-left.x,height); ctx.shadowBlur=0; ctx.fillStyle='#071922c9'; ctx.fillRect(left.x,left.y-height*.78,right.x-left.x,height*.34); ctx.fillStyle='#fff'; ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.font=`900 ${clamp(22*p.scale,9,25)}px sans-serif`; ctx.fillText(g.options[i].label,(left.x+right.x)/2,left.y-height*.61,Math.max(1,right.x-left.x-8)); if(g.options[i].kind==='break'){const o=g.options[i];ctx.font=`bold ${clamp(16*p.scale,8,17)}px sans-serif`;ctx.fillText(o.lock>0?'锁 '+Math.ceil(o.lock):'上限 +'+earnedCap(o),(left.x+right.x)/2,left.y-height*.32,Math.max(1,right.x-left.x-8));} ctx.restore(); } }
// An upright glass sphere sits on the road; its symbol remains inside it.
function pickupRadius(item, p) {
  const fromCenter = Math.abs(p.x-w/2), halfWidth = project(1,item.z).x-w/2;
  return Math.min(20*p.scale, fromCenter*.9, (halfWidth-fromCenter)*.9);
}
function drawPickup(item, p) {
  const colors={green:'#73ff87',purple:'#cf8aff',orange:'#ffb72f',red:'#ff526b'};
  const color=colors[item.kind], r=pickupRadius(item,p), cy=p.y-r;
  const symbol=item.kind==='red'?'camera':item.kind==='orange'?item.stat:item.effect;
  ctx.save();
  // Projected positions can overlap a gate despite being separated in world z.
  // Exclude each panel independently so overlapping holes never cancel out.
  const extent=r+Math.max(5,r*.7);
  for (const gate of game.gates) {
    if (gate.z<0 || gate.z>120) continue;
    const scale=project(0,gate.z).scale, height=Math.max(22,155*scale);
    for (let i=0; i<2; i++) {
      const left=project(i===0?-.98:.04,gate.z), right=project(i===0?-.04:.98,gate.z);
      const margin=Math.max(1,3*scale)/2, x=left.x-margin, y=left.y-height-margin;
      const width=right.x-left.x+2*margin, panelHeight=height+2*margin;
      if (p.x+extent<x || p.x-extent>x+width || cy+extent<y || cy-extent>y+panelHeight) continue;
      ctx.beginPath(); ctx.rect(0,0,w,h); ctx.rect(x,y,width,panelHeight); ctx.clip('evenodd');
    }
  }
  ctx.translate(p.x,cy);
  ctx.fillStyle='rgba(0,0,0,.3)'; ctx.beginPath(); ctx.ellipse(0,r,r*.9,r*.22,0,0,Math.PI*2); ctx.fill();
  ctx.shadowColor=color; ctx.shadowBlur=Math.max(5,r*.7); ctx.fillStyle='rgba(139,221,237,.16)'; ctx.strokeStyle=color; ctx.lineWidth=Math.max(1,r*.09);
  ctx.beginPath(); ctx.arc(0,0,r,0,Math.PI*2); ctx.fill(); ctx.stroke(); ctx.shadowBlur=0;
  ctx.save(); ctx.scale(r/20,r/20); ctx.strokeStyle='#f5ffff'; ctx.fillStyle='#eaffff'; ctx.lineWidth=2.3; ctx.lineCap='round'; ctx.lineJoin='round';
  if(symbol==='power') {
    ctx.beginPath(); ctx.moveTo(-12,-4); ctx.lineTo(5,-4); ctx.lineTo(5,-7); ctx.lineTo(12,-7); ctx.lineTo(12,2); ctx.lineTo(4,2); ctx.lineTo(2,8); ctx.lineTo(-3,8); ctx.lineTo(-2,2); ctx.lineTo(-12,2); ctx.closePath(); ctx.fill();
  } else if(symbol==='rate') {
    ctx.beginPath(); ctx.moveTo(2,-12); ctx.lineTo(-8,1); ctx.lineTo(-2,1); ctx.lineTo(-4,12); ctx.lineTo(8,-3); ctx.lineTo(2,-3); ctx.closePath(); ctx.fill();
  } else if(symbol==='squad') {
    for (const x of [-7,0,7]) { ctx.beginPath(); ctx.arc(x,x===0?-5:-3,3,0,Math.PI*2); ctx.fill(); ctx.beginPath(); ctx.arc(x,7,4,Math.PI,0); ctx.fill(); }
  } else {
    ctx.fillRect(-11,-6,22,14); ctx.fillRect(-6,-9,7,3); ctx.fillStyle='#3a6670'; ctx.beginPath(); ctx.arc(1,1,5,0,Math.PI*2); ctx.fill(); ctx.strokeStyle='#eaffff'; ctx.stroke();
  }
  ctx.restore(); ctx.strokeStyle='rgba(255,255,255,.85)'; ctx.lineWidth=Math.max(1,r*.1); ctx.beginPath(); ctx.arc(0,0,r*.8,3.6,4.7); ctx.stroke();
  ctx.fillStyle='rgba(255,255,255,.8)'; ctx.beginPath(); ctx.arc(-r*.52,-r*.55,Math.max(1,r*.09),0,Math.PI*2); ctx.fill(); ctx.restore();
}
function draw() {
  const sky=ctx.createLinearGradient(0,0,0,h); sky.addColorStop(0,'#142e39'); sky.addColorStop(.34,'#45645c'); sky.addColorStop(.35,'#364d43'); sky.addColorStop(1,'#152c29'); ctx.fillStyle=sky;ctx.fillRect(0,0,w,h);
  ctx.fillStyle='#a8d3b319';ctx.beginPath();ctx.arc(w*.78,h*.18,Math.min(w,h)*.12,0,7);ctx.fill();
  // Distant ruined skyline.
  ctx.fillStyle='#1b3838'; for(let i=0;i<24;i++){let x=i*w/23, bh=(.025+(Math.sin(i*31.7)+1)*.025)*h;ctx.fillRect(x,h*.29-bh,w/30,bh);}
  const nearL=project(-1.2,0),nearR=project(1.2,0),farL=project(-1.2,125),farR=project(1.2,125); poly([farL,farR,nearR,nearL],'#344944');
  for(let z=0;z<125;z+=18){let a=(z+(game.distance%18)); if(a>125)continue; const p1=project(-1.2,a),p2=project(1.2,a);line(p1,p2,'#77938522',Math.max(1,project(0,a).scale*2));}
  line(farL,nearL,'#9dbba46b',2); line(farR,nearR,'#9dbba46b',2);
  for(let z=0;z<120;z+=18){let a=z+(game.distance%18),b=Math.min(125,a+7);if(a<125)line(project(0,a),project(0,b),'#dce6c54a',Math.max(1,project(0,a).scale*2));}
  const things=[...game.gates.map(g=>({z:g.z,type:'gate',obj:g})),...game.zombies.map(z=>({z:z.z,type:'zombie',obj:z})),...game.particles.map(p=>({z:p.z,type:'particle',obj:p})),...game.pickups.map(p=>({z:p.z,type:'pickup',obj:p}))].sort((a,b)=>b.z-a.z);
  for(const item of things){if(item.type==='gate')drawGate(item.obj);else {const p=project(item.obj.x,item.z);if(item.type==='pickup'){drawPickup(item.obj,p);}else if(item.type==='zombie'){person(p.x,p.y,p.scale*(item.obj.boss?2.7:1.5),true,performance.now()/180+item.obj.phase);if(item.obj.boss){const bw=Math.max(76,100*p.scale),by=p.y-125*p.scale;ctx.textAlign='center';ctx.font='bold 15px sans-serif';ctx.fillStyle='#ffdc75';ctx.fillText('BOSS',p.x,by-8);ctx.fillStyle='#20191d';ctx.fillRect(p.x-bw/2,by,bw,10);ctx.fillStyle='#ff526b';ctx.fillRect(p.x-bw/2,by,bw*Math.max(0,item.obj.hp/item.obj.max),10);ctx.strokeStyle='#ffe2a0';ctx.strokeRect(p.x-bw/2,by,bw,10);}else{ctx.fillStyle='#172a24';ctx.fillRect(p.x-12*p.scale,p.y-72*p.scale,24*p.scale,3*p.scale);ctx.fillStyle='#ff8c68';ctx.fillRect(p.x-12*p.scale,p.y-72*p.scale,24*p.scale*Math.max(0,item.obj.hp/item.obj.max),3*p.scale);}}else{ctx.fillStyle=item.obj.color;ctx.beginPath();ctx.arc(p.x,p.y-35*p.scale,3*p.scale,0,7);ctx.fill();}}}
  for(const shot of game.shots){const from=project(game.x*.72,2),to=project(shot.x,shot.z);line({x:from.x,y:from.y-62}, {x:to.x,y:to.y-30*to.scale},'#fff6a3',2);}
  const lane=game.x < 0 ? -1 : 1; const selectedA=project(lane < 0 ? -.98 : .04, 1), selectedB=project(lane < 0 ? -.04 : .98, 1); line(selectedA,selectedB,'#baff72',4);
  const count=Math.min(24,game.squad), player=project(game.x*.72,0); for(let i=0;i<count;i++){let col=i%6,row=Math.floor(i/6);person(player.x+(col-2.5)*19,player.y+row*9-50,1.05,false,performance.now()/180+i);}
  if(game.messageTime>0){ctx.textAlign='center';ctx.fillStyle='#fff';ctx.shadowColor='#c4ff69';ctx.shadowBlur=18;ctx.font='bold 22px sans-serif';ctx.fillText(game.message,w/2,h*.53);ctx.shadowBlur=0;} if(game.flash>0){ctx.fillStyle=`rgba(202,255,125,${game.flash*.12})`;ctx.fillRect(0,0,w,h);}
}
function frame(now){const dt=Math.min((now-last)/1000,.05);last=now;if(state==='playing')update(dt);draw();requestAnimationFrame(frame);} requestAnimationFrame(frame);
})();
