#!/usr/bin/env python3
"""Build the standalone game and its separate gold-pickup verification page."""
from pathlib import Path
from base64 import b64encode
import json
import re

ROOT = Path(__file__).resolve().parent.parent
html = (ROOT / 'index.html').read_text(encoding='utf-8')
css = (ROOT / 'style.css').read_text(encoding='utf-8')
js = (ROOT / 'game.js').read_text(encoding='utf-8')


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise SystemExit(f'Expected exactly one source anchor: {old!r}')
    return source.replace(old, new, 1)


art = {asset.stem: 'data:image/webp;base64,' + b64encode(asset.read_bytes()).decode('ascii')
       for asset in sorted((ROOT / 'art').glob('*.webp'))}
js = replace_once(js, 'const embeddedArt = {};', 'const embeddedArt = ' + json.dumps(art) + ';')
production_js = js


# Only the 1500 m Boss's rarity is controlled; combat and game effects remain native.
js = replace_once(js, 'dropBoss(target.z,game.x);',
                  'dropBoss(target.z,game.x,target.milestone === 1500 ? .90 : undefined); if (target.milestone === 1500) goldCheckSpawnBuffs();')
js = replace_once(js, '        collectPickup(item);', '        goldCheckCollect(item);')
js = replace_once(js, '    passGate(gate,chosenSide);', '    goldCheckPass(gate,chosenSide);')
js = replace_once(js, 'function updateHud() { updateItemsHud();',
                  'function updateHud() { goldCheckStatus(); updateItemsHud();')

fixture = r'''
// Standalone verification fixture; never included in the production game.
let goldCheckSnapshot = null, goldCheckHistory = [];
const goldCheckIds = [0,8,8,3,12,4,10];
document.title = '验证用 · 金色装备 · ' + document.title;
const goldCheckPanel = document.createElement('aside');
goldCheckPanel.id = 'goldCheckPanel';
goldCheckPanel.setAttribute('aria-live', 'polite');
goldCheckPanel.style.cssText = 'position:fixed;z-index:20;top:90px;right:8px;max-width:min(420px,94vw);max-height:65vh;overflow:auto;padding:10px;background:#10252ff2;color:#fff;border:1px solid #ffbd45;border-radius:8px;font:13px/1.5 sans-serif';
document.body.appendChild(goldCheckPanel);
function goldCheckSpawnBuffs() {
  const gold = game.pickups[game.pickups.length-1];
  gold.stat = 'power';
  // Ground pickups use the normal collision and temporary-buff path.
  for (const effect of ['power','rate'])
    game.pickups.push({kind:'green',effect,x:gold.x,z:Math.max(0,gold.z-14)});
}
function goldCheckValues() {
  return {squad:game.squad,power:game.power,rate:game.rate,
    floors:{...game.floors},caps:{...game.caps},
    actual:{power:actualStat('power'),rate:actualStat('rate')},
    buffs:game.buffs.map(b => ({effect:b.effect,tier:b.tier,multiplier:b.multiplier,remaining:b.remaining}))};
}
function goldCheckCollect(item) {
  const before = goldCheckValues();
  collectPickup(item);
  if (item.kind !== 'orange' || goldCheckSnapshot) return;
  goldCheckSnapshot = {before,after:goldCheckValues(),distance:game.distance};
  game.nextGate = 1e9;
  // Real choices on real gates, crossed through the normal update loop.
  goldCheckIds.forEach((id,i) => {
    const right = Object.assign(choices[id](), {pureNegative:id >= 8 && id <= 13});
    game.gates.push({z:35+i*20,options:[choices[0](),right],goldCheckId:id});
  });
}
function goldCheckPass(gate, side) {
  const before = goldCheckValues();
  passGate(gate, side);
  if (gate.goldCheckId === undefined) return;
  const after = goldCheckValues(), id = gate.goldCheckId;
  const stat = id === 8 ? 'squad' : id === 12 ? 'power' : id === 10 ? 'rate' : null;
  let without = null;
  if (stat) {
    const proposed = id === 8 ? before.squad-4 : before[stat]/2;
    without = Math.max(goldCheckSnapshot.before.floors[stat],Math.round(proposed*10)/10);
  }
  goldCheckHistory.push({label:gate.options[side].label,distance:game.distance,stat,
    before:stat ? before[stat] : null,without,after:stat ? after[stat] : null,values:after});
  if (goldCheckHistory.length === goldCheckIds.length) state = 'fixtureDone';
}
function goldCheckFormat(v) { return Number(v.toFixed(3)).toString(); }
function goldCheckLine(v) {
  return `人数 ${goldCheckFormat(v.squad)} / 火力 ${goldCheckFormat(v.power)} / 射速 ${goldCheckFormat(v.rate)}`;
}
function goldCheckBounds(v, key) {
  return `人数 ${goldCheckFormat(v[key].squad)} / 火力 ${goldCheckFormat(v[key].power)} / 射速 ${goldCheckFormat(v[key].rate)}`;
}
function goldCheckStatus() {
  if (!goldCheckSnapshot) {
    goldCheckPanel.innerHTML = `<strong>验证用 · 金色装备</strong><br>${game.bossKills ? 'Boss 已击败，等待同侧地面拾取' : '等待自动击败 1500m Boss'}<br>保持右侧，无需操作。`;
    return;
  }
  const s = goldCheckSnapshot, buffs = s.before.buffs.length
    ? s.before.buffs.map(b => `${b.tier} ${b.effect} ×${b.multiplier}，剩余 ${goldCheckFormat(b.remaining)} 秒`).join('；') : '无';
  const rows = goldCheckHistory.map((r,i) => `<tr><td>${i+1}. ${r.label}</td><td>${r.stat ? `${goldCheckFormat(r.before)} → ${goldCheckFormat(r.without)}` : '—'}</td><td>${r.stat ? goldCheckFormat(r.after) : goldCheckLine(r.values)}</td></tr>`).join('');
  goldCheckPanel.innerHTML = `<strong>验证用 · 金色装备 ${goldCheckHistory.length === 7 ? '验证完成' : '已拾取，等待通过右侧门'}</strong>
    <div>拾取距离 ${goldCheckFormat(s.distance)}m；拾取前永久：${goldCheckLine(s.before)}</div>
    <div>拾取前实际：火力 ${goldCheckFormat(s.before.actual.power)} / 射速 ${goldCheckFormat(s.before.actual.rate)}；Buff：${buffs}</div>
    <div>拾取后永久：${goldCheckLine(s.after)}</div>
    <div>拾取前下限：${goldCheckBounds(s.before,'floors')}</div>
    <div>拾取后下限：${goldCheckBounds(s.after,'floors')}</div>
    <div>拾取后上限：${goldCheckBounds(s.after,'caps')}</div>
    <table id="goldCheckHistory" style="border-collapse:collapse;width:100%;font-size:12px"><thead><tr><th>右侧门</th><th>无金色下限</th><th>实际结果</th></tr></thead><tbody>${rows}</tbody></table>`;
}
function startGoldCheck() {
  swipeTutorialComplete = true;
  start();
  goldCheckSnapshot = null; goldCheckHistory = [];
  game.distance = 1499; game.squad = 12; game.power = 4.5; game.rate = 2.6;
  game.floors.power = 2;
  game.x = .5;
  // Provide legal boundaries for normal drop placement; suppress unrelated spawns.
  game.lastGateWorld = 1470;
  game.nextGate = 200; game.nextWave = 1e9; game.nextPickup = 1e9;
  updateHud();
}
$('startButton').textContent = '开始验证用场景';
$('restartButton').textContent = '重新开始验证用场景';
$('startPanel').querySelector('p').textContent = '验证用：从 1499m 开始，保持右侧不动，自动击败 Boss、拾取金色装备并依次通过七道门。';
$('startButton').onclick = startGoldCheck;
$('restartButton').onclick = startGoldCheck;
const goldCheckRestart = document.createElement('button');
goldCheckRestart.id = 'goldCheckRestart';
goldCheckRestart.textContent = '重置验证用场景';
goldCheckRestart.style.cssText = 'position:fixed;z-index:21;right:12px;bottom:12px;padding:8px;color:#fff;background:#18333d;border:1px solid #ffbd45;border-radius:8px';
goldCheckRestart.onclick = startGoldCheck;
document.body.appendChild(goldCheckRestart);
goldCheckStatus();
'''
js = replace_once(js, 'function frame(now)', fixture + '\nfunction frame(now)')

def build_page(filename, script):
    page, css_count = re.subn(r'<link rel="stylesheet" href="style\.css\?[^\"]+">', lambda _: '<style>' + css + '</style>', html)
    page, js_count = re.subn(r'<script src="game\.js\?[^\"]+"></script>', lambda _: '<script>' + script + '</script>', page)
    if css_count != 1 or js_count != 1:
        raise SystemExit('Expected exactly one stylesheet and game script reference')
    output = ROOT / '.remaos/play' / filename
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding='utf-8')
    print(f'Built {output.relative_to(ROOT)} from index.html, style.css and game.js')


equipment_js = production_js
# Namespaced storage prevents the standalone fixture from modifying live progress.
equipment_js = replace_once(equipment_js, "'gateRunSwipeTutorialComplete'", "'gateRunEquipmentTestSwipeTutorialComplete'")
equipment_js = equipment_js.replace("'gateRunBest'", "'gateRunEquipmentTestBest'")
equipment_js = replace_once(equipment_js, '        collectPickup(item);', '        equipmentCollect(item);')
equipment_js = replace_once(equipment_js, '    passGate(gate,chosenSide);', '    equipmentPass(gate,chosenSide);')
equipment_js = replace_once(equipment_js, 'function frame(now)', (ROOT / 'tools/equipment-test.js').read_text(encoding='utf-8') + '\nfunction frame(now)')

build_page('gate-run-v0.8.3.html', production_js)
build_page('gate-run-equipment-test-v0.8.3.html', equipment_js)
build_page('gate-run-gold-check-v0.8.3.html', js)
