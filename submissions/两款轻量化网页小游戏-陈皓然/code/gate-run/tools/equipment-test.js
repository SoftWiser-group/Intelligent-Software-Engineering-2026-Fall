// Injected only into the standalone equipment test page.
let equipmentMode = null, equipmentSnapshot = null, equipmentHistory = [];
const equipmentPanel = document.createElement('aside');
equipmentPanel.id = 'equipmentTestPanel';
equipmentPanel.style.cssText = 'position:fixed;z-index:30;top:68px;right:8px;width:min(320px,82vw);max-height:52vh;overflow:auto;padding:10px;background:#10252ff5;color:white;border:1px solid #ffbd45;border-radius:8px;font:13px/1.5 sans-serif';
equipmentPanel.innerHTML = `<strong>装备测试 · 独立场景</strong><div><button id="testGold">测试金装</button> <button id="testRed">测试红装</button> <button id="testGreen">绿光</button> <button id="testPurple">紫光</button></div><div id="equipmentResults"></div>`;
document.body.appendChild(equipmentPanel);
for(const button of equipmentPanel.querySelectorAll('button')) button.style.cssText='min-height:44px;min-width:44px;padding:4px 8px;margin:2px';
function equipmentValues() { return {squad:game.squad,power:game.power,rate:game.rate,floors:{...game.floors}}; }
function equipmentLine(v) { return `人数 ${v.squad} / 火力 ${v.power.toFixed(1)} / 射速 ${v.rate.toFixed(1)}`; }
function equipmentCollect(item) {
  const before=equipmentValues();
  collectPickup(item);
  if(equipmentSnapshot || (item.kind!=='orange' && item.kind!=='red')) return;
  equipmentSnapshot={before,after:equipmentValues()};
  // Both lanes carry the same native negative choice, so the player may steer freely.
  [8,12,10].forEach((id,i)=>game.gates.push({z:30+i*22,options:[choices[id](),choices[id]()],equipmentId:id}));
  equipmentStatus();
}
function equipmentPass(gate,side) {
  const before=equipmentValues();
  passGate(gate,side);
  if(gate.equipmentId===undefined || !equipmentSnapshot) return;
  const id=gate.equipmentId, stat=id===8?'squad':id===12?'power':'rate';
  const amount=id===8?-4:-before[stat]/2;
  const baseline=equipmentSnapshot.before.floors[stat];
  const without=Math.min(game.caps[stat],Math.max(Math.min(before[stat],baseline),Math.round((before[stat]+amount)*10)/10));
  equipmentHistory.push({label:gate.options[side].label,before:before[stat],without,after:game[stat]});
  equipmentStatus();
}
function equipmentStatus() {
  const result=$('equipmentResults');
  for(const [id,mode] of [['testGold','gold'],['testRed','red']]) $(id).setAttribute('aria-pressed',String(equipmentMode===mode));
  if(!equipmentMode) { result.innerHTML='<p>请选择金装、红装，或预览绿光和紫光。</p>'; return; }
  if(equipmentMode==='preview') { result.innerHTML='<p>当前：绿紫光预览。可依次点击绿光、紫光，观察叠加和到期。</p>'; return; }
  if(!equipmentSnapshot) { result.innerHTML=`<p>${equipmentMode==='gold'?'金装':'红装'}已生成，保持队伍在道具附近即可拾取；随后穿过三道负面门。</p>`; return; }
  const s=equipmentSnapshot;
  result.innerHTML=`<p>拾取前永久：${equipmentLine(s.before)}<br>拾取前下限：${equipmentLine(s.before.floors)}<br>拾取后下限：${equipmentLine(s.after.floors)}</p><strong>负面门：无新下限 → 实际</strong>${equipmentHistory.map(r=>`<div>${r.label}：${r.before} → ${r.without} → ${r.after}</div>`).join('')}<p>${equipmentHistory.length===3?'三道门已通过，可切换重新测试。':'继续前进通过负面门。'}</p>`;
}
function startEquipment(mode) {
  equipmentMode=mode; equipmentSnapshot=null; equipmentHistory=[];
  swipeTutorialComplete=true; start();
  game.squad=12; game.power=4.5; game.rate=2.6; game.floors.power=2;
  game.x=.5; game.lastGateWorld=-30; game.nextGate=100; game.nextWave=1e9; game.nextPickup=1e9; game.nextBoss=1e9;
  // Native drop placement and native collision; only rarity and gold stat are fixed.
  if(mode!=='preview') {
    dropBoss(32,game.x,mode==='gold'?.90:.99);
    if(mode==='gold') game.pickups[game.pickups.length-1].stat='power';
  }
  game.nextGate=1e9;
  equipmentStatus(); updateHud();
}
$('testGold').onclick=()=>startEquipment('gold');
$('testRed').onclick=()=>startEquipment('red');
$('testGreen').onclick=()=>{ if(state!=='playing' || equipmentMode!=='preview') startEquipment('preview'); applyBuff('power','green'); updateHud(); };
$('testPurple').onclick=()=>{ if(state!=='playing' || equipmentMode!=='preview') startEquipment('preview'); applyBuff('rate','purple'); updateHud(); };
$('startButton').onclick=()=>startEquipment('gold');
$('restartButton').onclick=()=>startEquipment(equipmentMode);
$('startButton').textContent='开始金装测试';
$('startPanel').querySelector('p').textContent='独立测试：选择金装或红装，拾取后通过三道负面门。';
equipmentStatus();
