import {WORLD, ROD} from './game.js?v=0.9.1';
import {drawEquipment, drawOar, strokeAt} from './art/device-motion.js?v=0.9.1';

const {sin, cos, PI} = Math;
const tau = 2 * PI;
const horizon = 164;
// The game and preview pass a frozen visual clock for reduced motion.
const loop = (x, range) => (x % range + range) % range;
const mix = (a, b, p) => a.map((v, i) => Math.round(v + p * (b[i] - v)));
const rgb = color => 'rgb(' + color.join(',') + ')';

function image(name) {
  if (typeof Image === 'undefined') return null;
  const asset = new Image();
  asset.src = new URL('./art/' + name + '.webp?v=0.9.1', import.meta.url).href;
  return asset;
}
const coast = image('skyline'), hull = image('hull'), sailor = image('mariner');
const loaded = img => img?.complete && img.naturalWidth;

function band(ctx, y, bottom, colors) {
  const gradient = ctx.createLinearGradient(0, y, 0, bottom);
  colors.forEach(([offset, color]) => gradient.addColorStop(offset, color));
  ctx.fillStyle = gradient;
  ctx.fillRect(0, y, WORLD.width, bottom - y);
}

function disk(ctx, x, y, r, color) {
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, tau);
  ctx.fill();
}

function glow(ctx, x, y, radius, color) {
  const light = ctx.createRadialGradient(x, y, 0, x, y, radius);
  light.addColorStop(0, color);
  light.addColorStop(1, 'rgba(255,232,161,0)');
  ctx.fillStyle = light;
  ctx.fillRect(x - radius, y - radius, radius * 2, radius * 2);
}

function segment(ctx, x, y, endX, endY, color, width) {
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(endX, endY); ctx.stroke();
}

// Zenith, horizon, distant water, near water and the shallow layer.
const dawn = [[90,123,173], [255,195,126], [227,164,125], [47,145,159], [18,95,125]];
const noon = [[31,140,193], [213,249,227], [93,191,192], [18,161,171], [13,113,143]];
const dusk = [[98,76,140], [255,139,88], [201,106,100], [47,108,140], [26,68,108]];
const midnight = [[9,19,56], [55,91,140], [45,87,131], [14,65,97], [12,43,72]];
const rain = [[50,76,113], [162,182,191], [97,144,159], [36,107,129], [22,83,105]];

function sky(ctx, run, t, palette, x, y, cloud) {
  const night = run.isNight;
  band(ctx, 0, horizon, [[0, palette[0]], [.72, palette[1]], [1, palette[1]]]);
  if (night) {
    for (let i = 0; i < 87; i++) {
      const sx = loop(i * 157 - run.view.left * .025, WORLD.width), sy = (i * i * 31 + 17) % 140;
      ctx.globalAlpha = (.65 + .3 * sin(t / 430 + i)) * (1 - cloud * .8);
      disk(ctx, sx, sy, i % 9 === 0 ? 1.45 : .8, '#fffce8');
      if (i % 9 === 0) {
        segment(ctx, sx, sy - 3, sx, sy + 3, '#b9efff', .8);
        segment(ctx, sx - 3, sy, sx + 3, sy, '#b9efff', .8);
      }
    }
    ctx.globalAlpha = 1;
  }

  ctx.globalAlpha = 1 - cloud * .66;
  glow(ctx, x, y, night ? 77 : 146, night ? '#b8ebffc4' : '#ffdc89f5');
  disk(ctx, x, y, night ? 18 : 25, night ? '#d9f5ff' : '#fffbd6');
  if (night) {
    for (const [dx, dy, r] of [[-8, -6, 4], [5, 7, 5], [-5, 5, 2], [9, -7, 2]]) {
      disk(ctx, x + dx, y + dy, r, '#a8cfe2b4');
    }
  }
  if (loaded(coast)) {
    const clouds = [[0, 423], [423, 594], [1017, 423]];
    for (let i = 0; i < 5 + Math.round(cloud * 3); i++) {
      const [sx, sw] = clouds[i % 3];
      const w = 202 + (i * 107) % 179;
      const cx = loop(401 + i * 311 - run.view.left * .075 - t * (.004 + cloud * .007), 1430) - 403;
      const cy = (i * 41) % 94 - 18;
      ctx.globalAlpha = (night ? .18 : .72) * (1 - cloud * .42);
      ctx.drawImage(coast, sx, 218, sw, 262, cx, cy, w, w * 262 / sw);
    }
    // Two separately moving headlands leave a gap over the playable centre.
    ctx.globalAlpha = night ? .29 : .71 - .25 * cloud;
    const coastShift = (run.view.left - 2000) * .135;
    const left = loop(300 - coastShift, 1540) - 345;
    const right = loop(1165 - coastShift, 1540) - 480;
    ctx.drawImage(coast, 0, 0, 701, 204, left, horizon - 112, 385, 112);
    ctx.drawImage(coast, 848, 0, 592, 204, right, horizon - 110, 320, 110);
    ctx.globalAlpha = 1;
    if (night) {
      const lamp = right + 281;
      glow(ctx, lamp, horizon - 74, 19 + 6 * sin(t / 465), '#ffd984');
      disk(ctx, lamp, horizon - 74, 2, '#fffadd');
    }
  }
  ctx.globalAlpha = 1;
  if (cloud) band(ctx, 0, horizon, [[0, night ? '#0a193982' : '#344e6838'], [1, '#37648a00']]);

  for (let i = 0; i < 4; i++) {
    const x = loop(268 + i * 21 - run.view.left * .09 + t * .014, 1100) - 35;
    const y = 66 + i * 6 + 5 * sin(t / 1700 + i);
    const wing = 3 + 2.6 * sin(t / 174 + i);
    ctx.beginPath();
    ctx.moveTo(x - 7, y - wing);
    ctx.quadraticCurveTo(x - 2, y - wing, x, y);
    ctx.quadraticCurveTo(x + 2, y - wing, x + 7, y - wing);
    ctx.strokeStyle = night ? '#adc9dc85' : '#264466af'; ctx.lineWidth = 1.5; ctx.stroke();
  }
}

function ocean(ctx, run, t, palette, diskX, cloud) {
  const night = run.isNight;
  band(ctx, horizon, WORLD.water, [[0, palette[2]], [.36, palette[3]], [1, palette[4]]]);
  band(ctx, WORLD.water, WORLD.height, [[0, palette[3]], [.2, palette[4]], [.48, '#0d344c'], [1, '#061c31']]);
  const camera = run.view.left;
  // Broken specular highlights widen in perspective from the sun or moon.
  for (let i = 0; i < 84; i++) {
    const depth = i / 84;
    const x = diskX + (sin(i * 117 + t / 1150) + .4 * cos(t / 450 + i * 5)) * (14 + 89 * depth);
    const y = horizon + depth * 105;
    const width = (5 + 15 * depth) * (1.2 + .84 * sin(t / 260 + i * 3));
    ctx.globalAlpha = (1 - cloud * .69) * (.78 - .49 * depth);
    ctx.fillStyle = night ? '#bef4ff' : '#ffefbb';
    ctx.fillRect(x - width * .5, y, width, .9 + depth);
  }
  ctx.globalAlpha = 1;
  for (let i = 0; i < 165; i++) {
    const depth = (i * 73 % 167) / 167;
    const x = loop(i * 199 - camera * (.24 + depth * .7) + t * (.006 + depth * .006), 1090) - 60;
    const y = horizon + 2 + depth * 103 + 1.3 * sin(t / 470 + i);
    const width = (7 + (i * 17) % 29) * (.5 + depth);
    ctx.fillStyle = i % 3 === 0 ? '#05284430' : '#defff533';
    ctx.fillRect(x, y, width, .85 + depth);
  }
  // Light shafts and suspended plankton are behind the collectible sprites.
  for (let i = 0; i < 13; i++) {
    const x = loop(i * 131 - camera * .82 + 6 * sin(t / 1750 + i), 1220) - 80;
    ctx.fillStyle = night ? '#a3edff09' : '#a3edff16';
    ctx.beginPath(); ctx.moveTo(x, 270); ctx.lineTo(x + 30, 270);
    ctx.lineTo(x - 20, 390); ctx.lineTo(x - 64, 390); ctx.fill();
  }
  for (let i = 0; i < 65; i++) {
    const x = loop(i * 213 - camera * .88 + 7 * sin(t / 2110 + i), 1040) - 20;
    disk(ctx, x, 276 + loop(i * 67 - t * .003, 90), .5 + i % 3 * .42, '#c9fff561');
  }
  ctx.beginPath();
  for (let x = -5; x < 1010; x += 4) {
    const phase = x + camera;
    const y = WORLD.water + sin(phase / 17 + t / 545) + .6 * sin(phase / 6 - t / 423);
    if (x === -5) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.strokeStyle = night ? '#86e4ff9c' : '#cafff0ce'; ctx.lineWidth = 2; ctx.stroke();
  if (run.weather === 'rain') {
    ctx.beginPath();
    for (let i = 0; i < 125; i++) {
      const x = loop(i * 131 - t * .155 - camera, 1040) - 14;
      const y = loop(i * 79 + t * .404, WORLD.water + 8) - 12;
      ctx.moveTo(x, y); ctx.lineTo(x - 5, y + 13);
    }
    ctx.lineWidth = 1.2; ctx.strokeStyle = '#d7f6ff88'; ctx.stroke();
  }
}

export function drawSea(ctx, run, t) {
  const p = Math.min(1, Math.max(0, run.daylightProgress));
  const arc = sin(p * PI);
  const cloud = run.weather === 'rain' ? 1 : run.weather === 'cloudy' ? .55 : 0;
  const edge = p < .5 ? dawn : dusk;
  const palette = edge.map((color, i) => {
    const base = run.isNight ? mix(midnight[i], color, .32 * (1 - arc)) : mix(color, noon[i], Math.min(1, 1.65 * arc));
    return rgb(mix(base, rain[i], cloud * (run.isNight ? .16 : .82)));
  });
  const x = 160 + 675 * p, y = 119 - 79 * arc;
  ctx.save();
  sky(ctx, run, t, palette, x, y, cloud);
  ocean(ctx, run, t, palette, x, cloud);
  ctx.restore();
}

// Slot coordinates are fixed relative to the raft, including when it expands.
export function raftBob(run, t) { return .95 * sin(t / 453); }
// Canvas-world position at the underside of the crane's painted pulley.
export function salvageCableAnchor(run, slotId, t = 0) {
  const slot = run.slots.find(item => item.id === slotId && item.building?.kind === 'salvage');
  if (!slot) return null;
  const scale = 29 / 256;
  return {x: run.raftX + slot.x + (220 - 128) * scale,
    y: slot.y + raftBob(run, t) + (50 - 248) * scale};
}
export function slotBounds(run, slot, t = 0) {
  const x = run.raftX + slot.x, y = slot.y + raftBob(run, t);
  return {left:x-15, right:x+15, top:y-38, bottom:y+8};
}

function workbench(ctx, x, y) {
  ctx.fillStyle = '#543626'; ctx.fillRect(x-11,y-17,22,5);
  ctx.fillStyle = '#a96f42'; ctx.fillRect(x-12,y-20,24,4);
  ctx.fillStyle = '#69442e'; ctx.fillRect(x-9,y-13,3,13); ctx.fillRect(x+6,y-13,3,13);
  ctx.fillStyle = '#b8c3bc'; ctx.fillRect(x-3,y-24,8,4);
  ctx.fillStyle = '#594737'; ctx.fillRect(x,y-27,2,7);
}

export function drawRaft(ctx, run, t) {
  const slots = run.slots || [];
  const bob = raftBob(run,t);
  const comfort = Math.max(0, Math.min(1, (run.survival?.comfort ?? 50) / 100));
  ctx.save(); ctx.translate(run.raftX,bob);
  const ground = slots.filter(slot => slot.floor === 0);
  const halfWidth = ground.length * 15;
  ctx.fillStyle='#0b35486e'; ctx.beginPath(); ctx.ellipse(0,270,halfWidth+10,6,0,0,tau); ctx.fill();
  // Each flotation section is a fixed-width piece, joined at the slot seams.
  // The rounded dark underside meets the waterline at y=270.
  for (const slot of ground) {
    const x = slot.x, y = slot.y;
    ctx.fillStyle='#493328'; ctx.fillRect(x-15,y+7,30,23);
    ctx.fillStyle='#95643d'; ctx.fillRect(x-14,y+8,28,12);
    ctx.fillStyle='#bd8851'; ctx.fillRect(x-13,y+9,26,3);
    ctx.fillStyle='#69442f'; ctx.fillRect(x-14,y+19,28,10);
    ctx.fillStyle='#362b26'; ctx.fillRect(x-15,y+8,2,21);
    ctx.fillStyle=rgb(mix([110,83,64],[222,170,105],comfort)); ctx.fillRect(x-12,y+15,24,1);
    ctx.globalAlpha = 1 - comfort;
    segment(ctx,x-11,y+10,x-4,y+18,'#342d2a',1);
    segment(ctx,x+5,y+20,x+11,y+25,'#342d2a',1);
    ctx.globalAlpha = comfort;
    ctx.fillStyle='#e0b77a'; ctx.fillRect(x-5,y+12,10,4);
    ctx.fillStyle='#63462f'; ctx.fillRect(x-4,y+13,1,1); ctx.fillRect(x+3,y+13,1,1);
    ctx.globalAlpha = 1;
    ctx.fillStyle='#c09a64'; ctx.fillRect(x-12,y+10,2,11); ctx.fillRect(x+10,y+10,2,11);
  }
  // Support each upper deck at both ends, behind the planks and equipment.
  for (let floor=1; floor<=Math.max(0,...slots.map(slot=>slot.floor)); floor++) {
    const upper=slots.filter(slot=>slot.floor===floor);
    const lower=slots.filter(slot=>slot.floor===floor-1);
    if (!upper.length || !lower.length) continue;
    const left=Math.min(...upper.map(slot=>slot.x))-11;
    const right=Math.max(...upper.map(slot=>slot.x))+11;
    for (const x of [left,right]) {
      segment(ctx,x,upper[0].y+4,x,lower[0].y,'#493125',3);
      segment(ctx,x+1,upper[0].y+5,x+1,lower[0].y,'#a06e46',1);
    }
  }
  // Every plank has the same dimensions; extensions do not stretch artwork.
  for (const slot of slots) {
    const x=slot.x, y=slot.y;
    ctx.fillStyle=slot.floor ? '#694631' : '#70492f'; ctx.fillRect(x-15,y,30,8);
    ctx.fillStyle=rgb(mix([123,96,74],[216,165,101],comfort)); ctx.fillRect(x-15,y,29,3);
    ctx.fillStyle='#4d3327'; ctx.fillRect(x-15,y,1,8);
    ctx.fillStyle='#dfad70'; ctx.fillRect(x-12,y+1,23,1);
    if(run.placement && !slot.building) {
      ctx.strokeStyle='#9bffcd'; ctx.lineWidth=1.5; ctx.strokeRect(x-14,y-5,28,12);
    } else if(run.activeSlot === slot.id || run.activeSlot === slot) {
      ctx.strokeStyle='#ffe89a'; ctx.lineWidth=1.5; ctx.strokeRect(x-14,y-5,28,12);
    }
  }
  // Decorative lashings and a small hanging pennant never change slot geometry.
  for (const slot of ground) {
    const x=slot.x, y=slot.y;
    ctx.globalAlpha=.35+.65*comfort;
    segment(ctx,x-12,y+7,x-8,y+26,'#d4b17b',1.4);
    segment(ctx,x-8,y+7,x-12,y+26,'#d4b17b',1.4);
    disk(ctx,x-10,y+16,1.5,'#efd19b');
    if (slot === ground[Math.floor(ground.length / 2)]) {
      ctx.globalAlpha = comfort;
      ctx.fillStyle = '#d46d50';
      ctx.beginPath(); ctx.moveTo(x-9,y+17); ctx.lineTo(x+3,y+18);
      ctx.lineTo(x-3,y+25); ctx.closePath(); ctx.fill();
      segment(ctx,x-8,y+18,x+2,y+19,'#f2c382',1);
    }
    ctx.globalAlpha=1;
  }
  for (let i=0; i<ground.length; i++) {
    const slot=ground[i];
    ctx.save(); ctx.translate(slot.x,slot.y+8);
    ctx.rotate((1-comfort)*.12*sin(t/190+i*1.7));
    ctx.globalAlpha=1-comfort;
    segment(ctx,-13,0,12,1,'#514338',2);
    segment(ctx,4,2,11,5,'#c2a77b',1);
    ctx.restore();
  }
  if (ground.length) {
    const edge=ground[ground.length-1];
    // A cloth and its lamp are painted onto the deck, with no slot or collision.
    ctx.save(); ctx.globalAlpha=comfort;
    ctx.fillStyle='#d88852'; ctx.fillRect(edge.x-12,edge.y-3,17,3);
    segment(ctx,edge.x-11,edge.y-2,edge.x+4,edge.y-2,'#f4cb83',1);
    ctx.fillStyle='#6b452d'; ctx.fillRect(edge.x+6,edge.y-7,4,7);
    glow(ctx,edge.x+8,edge.y-8,16,'#ffd781');
    disk(ctx,edge.x+8,edge.y-8,2,'#ffe8a5'); ctx.restore();
    ctx.save(); ctx.translate(edge.x+10,edge.y+7);
    ctx.rotate((1-comfort)*.12*sin(t/180));
    segment(ctx,0,0,2,10,'#9b7955',1);
    ctx.globalAlpha=.25+.65*comfort;
    segment(ctx,2,10,7,12,'#e8bf80',2);
    ctx.restore();
    ctx.globalAlpha=comfort*.55; glow(ctx,edge.x,edge.y-7,19,'#ffd781'); ctx.globalAlpha=1;
  }
  // Ladders connect the left edge of each consecutive pair of floors.
  for(let floor=1; floor<=Math.max(0,...slots.map(slot=>slot.floor)); floor++) {
    const upper=slots.filter(slot=>slot.floor===floor);
    const lower=slots.filter(slot=>slot.floor===floor-1);
    if(!upper.length || !lower.length) continue;
    const x=Math.min(...upper.map(slot=>slot.x))-10;
    const top=upper[0].y, bottom=lower[0].y;
    segment(ctx,x-4,top-3,x-4,bottom,'#493125',2.5);
    segment(ctx,x+4,top-3,x+4,bottom,'#493125',2.5);
    for(let y=top+3;y<bottom;y+=7) segment(ctx,x-4,y,x+4,y,'#d2a16b',1.7);
  }
  for(const slot of slots) {
    const b=slot.building;
    if(!b) continue;
    if(b.kind==='workbench') workbench(ctx,slot.x,slot.y);
    else if(b.kind==='filter') drawEquipment(ctx,'still',slot.x,slot.y,29,t,{device:b.state,progress:b.progress,duration:b.duration});
    else if(b.kind==='fire') drawEquipment(ctx,'fire',slot.x,slot.y,28,t,{cookRemaining:b.state==='working' ? Math.max(.01,(b.duration||0)-(b.progress||0)) : 0});
    else if(b.kind==='generator') drawEquipment(ctx,'eel',slot.x,slot.y,29,t,{enabled:b.enabled});
    else if(b.kind==='salvage') drawEquipment(ctx,'crane',slot.x,slot.y,29,t,{});
    else if(b.kind==='detector') drawEquipment(ctx,'detector',slot.x,slot.y,29,t,{enabled:b.enabled});
  }
  ctx.restore();
}

// Each pose is a separate ink drawing. Horizontal offsets put the mitten
// nearest the fixed rod grip. The deck height and cast origin stay in world units.
const poses = [
  {boot: 247, pivot: 123, hand: [160, 171]}, {boot: 245, pivot: 127, hand: [168, 149]},
  {boot: 245, pivot: 160, hand: [210, 127]}, {boot: 246, pivot: 145, hand: [185, 151]},
  {boot: 246, pivot: 130, hand: [202, 145]}, {boot: 244, pivot: 134, hand: [157, 160]}
];

// Rendering-only history, keyed by canvas so preview objects may be recreated.
const anglerVisual = new WeakMap();
export function drawAngler(ctx, run, t) {
  const {game, input, direction} = run;
  const player = run.player;
  const fishingFacing = game.phase === 'ready' ? input.direction : game.castDirection;
  const facing = direction || (run.fishing ? fishingFacing : player.facing) || 1;
  const stroke = strokeAt(t);
  let pose = 0;
  if (direction) pose = 0;
  else if (player.moving || player.climbing) pose = 0;
  else if (player.interacting) pose = 0;
  else if (game.phase === 'flight') pose = 2;
  else if (game.phase === 'horizontal' || game.phase === 'vertical') pose = 0;
  else if (input.mode === 'charging') pose = 1;
  const {boot, pivot, hand} = poses[pose];
  const size = 48;
  const breath = .95 * sin(t / 453);
  ctx.save();
  ctx.translate(run.raftX + player.x, player.y + breath);
  ctx.scale(facing, 1);
  ctx.fillStyle = '#472e2e91'; ctx.beginPath(); ctx.ellipse(0, 0, 14, 2, 0, 0, tau); ctx.fill();
  ctx.save();
  let lean = 0;
  if (pose === 1) lean = -.08 * (input.presented?.power ?? .1);
  if (pose === 2 && t > 0) lean = .13 * Math.exp(-6 * game.flightTime);
  if (direction) lean = .22 * stroke.reach;
  const locomotion = !direction && (player.moving || player.climbing);
  const working = !direction && !locomotion && player.interacting;
  const reeling = !direction && !locomotion && !working && run.fishing &&
    (game.phase === 'horizontal' || game.phase === 'vertical');
  const step = locomotion ? sin(t / (player.climbing ? 170 : 125)) : 0;
  if (locomotion) lean = player.climbing ? -.12 : .09 * step;
  const bob = locomotion ? -Math.abs(step) * 1.8 : 0;
  const visualKey = direction ? 'row' : locomotion ? 'move' : working ? 'work' :
    reeling ? 'reel' : run.fishing ? 'hold' : 'rest';
  let visual = anglerVisual.get(ctx);
  if (!visual || t < visual.time) {
    visual = {key: visualKey, time: t, start: t, lean, bob, fromLean: lean, fromBob: bob};
    anglerVisual.set(ctx, visual);
  } else if (visual.key !== visualKey) {
    visual.key = visualKey;
    visual.start = t;
    visual.fromLean = visual.lean;
    visual.fromBob = visual.bob;
  }
  // t is the frozen visual clock while paused or in reduced-motion mode.
  const transition = t === 0 ? 1 : Math.min(1, Math.max(0, (t - visual.start) / 130));
  const ease = transition * transition * (3 - 2 * transition);
  lean = visual.fromLean + (lean - visual.fromLean) * ease;
  const visualBob = visual.fromBob + (bob - visual.fromBob) * ease;
  Object.assign(visual, {time: t, lean, bob: visualBob});
  ctx.translate(0, visualBob);
  ctx.rotate(lean);
  if (loaded(sailor)) {
    if (locomotion || working || reeling) {
      // Keep the illustrated head and torso; independently articulate the limbs.
      ctx.drawImage(sailor, 0, 0, 256, 115, -pivot*size/256, -boot*size/256, size, 115*size/256);
      ctx.drawImage(sailor, 85, 115, 95, 65, (85-pivot)*size/256, (115-boot)*size/256, 95*size/256, 65*size/256);
      const leg = locomotion ? (player.climbing ? 5 : 7) : 0;
      segment(ctx,-3,-13,-3-step*leg,-2-Math.max(0,step)*3,'#253c45',4.5);
      segment(ctx,3,-13,3+step*leg,-2-Math.max(0,-step)*3,'#344d50',4.5);
      segment(ctx,-3-step*leg,-2-Math.max(0,step)*3,1-step*leg,-2-Math.max(0,step)*3,'#62412e',3);
      segment(ctx,3+step*leg,-2-Math.max(0,-step)*3,7+step*leg,-2-Math.max(0,-step)*3,'#62412e',3);
      if (locomotion) {
        segment(ctx,-5,-27,-8+step*5,player.climbing ? -20-step*4 : -17,'#d19b6d',3);
        segment(ctx,5,-27,8-step*5,player.climbing ? -20+step*4 : -17,'#d19b6d',3);
      }
    } else ctx.drawImage(sailor, (pose % 3) * 256, Math.floor(pose / 3) * 256, 256, 256,
      -pivot * size / 256, -boot * size / 256, size, size);
  }
  ctx.restore();
  const dx = (hand[0] - pivot) * size / 256, dy = (hand[1] - boot) * size / 256;
  const grip = {x: dx * cos(lean) - dy * sin(lean), y: dx * sin(lean) + dy * cos(lean)};
  if (working) {
    // Reach into the work area, with a small, gentle hand movement.
    const reach = sin(t / 290);
    const handX = grip.x + (17 + reach - grip.x) * ease;
    const handY = grip.y + (-22 + reach - grip.y) * ease;
    segment(ctx, -4, -27, 2, -20, '#344d50', 4);
    segment(ctx, 2, -20, 10, -19 + reach, '#d19b6d', 3);
    segment(ctx, 5, -27, 11, -22, '#344d50', 4);
    segment(ctx, 11, -22, handX, handY, '#d19b6d', 3);
    disk(ctx, handX, handY, 1.8, '#e6b487');
  }
  if (direction) {
    drawOar(ctx, t, true, {x: grip.x, y: grip.y}, 270 - player.y - breath);
  } else if (run.fishing) {
    // The rod itself and the caught object belong to the game renderer.
    const x = ROD.offsetX, y = ROD.y + (game.rodOffsetY || 0) - player.y - breath;
    const crank = reeling ? t / 260 : 0;
    if (reeling) {
      // One hand holds the fixed rod base; the other follows the reel handle.
      segment(ctx, 5, -27, 10, -21, '#344d50', 4);
      segment(ctx, 10, -21, x, y, '#d19b6d', 3);
      const hx = grip.x + (x + 2 * cos(crank) - grip.x) * ease;
      const hy = grip.y + (y + 2 + 2 * sin(crank) - grip.y) * ease;
      segment(ctx, -4, -27, 0, -20, '#344d50', 4);
      segment(ctx, 0, -20, hx, hy, '#d19b6d', 3);
    } else segment(ctx, x, y, grip.x, grip.y, '#663c27', 2.6);
    disk(ctx, x, y + 2, 3.1, '#19333f');
    disk(ctx, x, y + 2, 2.1, '#d6974b');
    segment(ctx, x, y + 2, x + 2 * cos(crank), y + 2 + 2 * sin(crank), '#ffe5a3', 1.3);
    if (reeling) disk(ctx, grip.x + (x + 2 * cos(crank) - grip.x) * ease,
      grip.y + (y + 2 + 2 * sin(crank) - grip.y) * ease, 1.5, '#e6b487');
  }
  ctx.restore();
}
