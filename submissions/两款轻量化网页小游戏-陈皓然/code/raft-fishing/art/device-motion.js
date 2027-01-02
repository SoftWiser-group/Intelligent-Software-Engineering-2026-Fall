// All device pivots use the original 256 px sprite cells. The preview and
// production scene deliberately share the same drawing code and clock units.
const atlas = typeof Image === 'undefined' ? null : new Image();
if (atlas) atlas.src = new URL('./devices.webp?v=0.8.2', import.meta.url).href;

const tau = 2 * Math.PI;
const wave = Math.sin;
const usable = () => atlas?.complete && atlas.naturalWidth;

function sprite(ctx, cell, x = 0, y = 0, w = 256, h = 256) {
  ctx.drawImage(atlas, (cell % 3) * 256 + x, Math.floor(cell / 3) * 256 + y, w, h, x, y, w, h);
}

function dot(ctx, x, y, r, color) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, tau);
  ctx.fillStyle = color;
  ctx.fill();
}

function halo(ctx, x, y, r, color) {
  const glow = ctx.createRadialGradient(x, y, 0, x, y, r);
  glow.addColorStop(0, color);
  glow.addColorStop(1, 'rgba(255,240,184,0)');
  ctx.fillStyle = glow;
  ctx.fillRect(x - r, y - r, 2 * r, 2 * r);
}

function steam(ctx, x, y, t, amount, color) {
  ctx.save();
  for (let i = 0; i < amount; i++) {
    const p = (t / 1450 + i / amount) % 1;
    ctx.globalAlpha = (1 - p) * .86;
    const drift = p * (25 * wave(i * 2 + 4 * p) - 24);
    dot(ctx, x + drift, y - 89 * p, 4 + p * 16, color);
  }
  ctx.restore();
}

function still(ctx, t, state) {
  sprite(ctx, 1);
  if (state.device === 'working') {
    steam(ctx, 77, 76, t, 7, '#fcf9df');
    halo(ctx, 85, 195, 36 + 5 * wave(t / 64), '#62fdffdb');
    const p = t % 680 / 680;
    const level = Math.min(1, state.progress / state.duration);
    // Replace the painted droplet with moving water inside the original glass.
    ctx.fillStyle = '#a8ede9';
    ctx.beginPath(); ctx.ellipse(195, 168, 6, 11, 0, 0, tau); ctx.fill();
    const surface = 184 - level * 10;
    ctx.fillStyle = '#28d8d4a0';
    ctx.fillRect(170, surface, 50, 201 - surface);
    ctx.beginPath(); ctx.ellipse(195, surface, 25, 4, 0, 0, tau); ctx.fill();
    dot(ctx, 195, 156 + p * p * (surface - 156), 3 + p, '#078f9f');
    if (p > .65) {
      ctx.beginPath();
      ctx.ellipse(195, surface, (p - .65) * 55, 3, 0, 0, tau);
      ctx.lineWidth = 2;
      ctx.strokeStyle = '#e8fdff';
      ctx.stroke();
    }
  } else if (state.device === 'ready') {
    const y = 92 + 9 * wave(t / 330);
    halo(ctx, 195, 181, 64, '#24ffffc9');
    // A floating water drop is reserved for an unclaimed batch.
    ctx.beginPath();
    ctx.moveTo(212, y - 42);
    ctx.bezierCurveTo(205, y - 22, 175, y + 5, 212, y + 10);
    ctx.bezierCurveTo(249, y + 5, 219, y - 22, 212, y - 42);
    ctx.fillStyle = '#29eef5';
    ctx.strokeStyle = '#083d54';
    ctx.lineWidth = 6;
    ctx.fill(); ctx.stroke();
    dot(ctx, 206, y - 4, 5, '#fff');
  }
}

function fire(ctx, t, state) {
  halo(ctx, 124, 150, 180 + 13 * wave(t / 79), '#ff9e23d0');
  // Keep the logs still as hot tongues of flame travel up from the embers.
  sprite(ctx, 2);
  for (let i = 0; i < 4; i++) {
    const p = (t / 740 + i / 4) % 1;
    const x = 87 + 28 * i + 8 * wave(t / 117 + i);
    const y = 152 - p * (i === 1 ? 131 : 91);
    const w = (1 - p) * 21;
    ctx.beginPath();
    ctx.moveTo(x - w, y);
    ctx.quadraticCurveTo(x - w, y - 20, x + 15 * wave(t / 103 + i), y - 54);
    ctx.quadraticCurveTo(x + 2 * w, y + 6, x - w, y);
    ctx.fillStyle = i % 2 ? '#fff6a2d9' : '#ffb827ce';
    ctx.fill();
  }
  for (let i = 0; i < 8; i++) {
    const p = (t / 1170 + i * .37) % 1;
    dot(ctx, 124 + 64 * wave(i * 4 + p * 2) - 23 * p, 120 - p * 185,
      5 * (1 - p) + 1, i % 2 ? '#ff8c20' : '#ffe88d');
  }
  if (state.cookRemaining > 0) {
    ctx.save();
    ctx.translate(128, 23 + 4 * wave(t / 140));
    ctx.rotate(-.26);
    ctx.strokeStyle = '#4d2b27'; ctx.lineWidth = 9;
    ctx.beginPath(); ctx.moveTo(-111, 0); ctx.lineTo(111, 0); ctx.stroke();
    ctx.fillStyle = state.cookRemaining < 2 ? '#db7534' : '#f9bf5e';
    ctx.strokeStyle = '#252c36'; ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(-41, 0); ctx.lineTo(-72, -20); ctx.lineTo(-72, 20); ctx.closePath();
    ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(3, 0, 53, 23, 0, 0, tau); ctx.fill(); ctx.stroke();
    dot(ctx, 34, -6, 5, '#172838');
    for (let i = -24; i < 22; i += 16) {
      ctx.beginPath(); ctx.moveTo(i, -12); ctx.lineTo(i - 6, 7); ctx.stroke();
    }
    ctx.restore();
    steam(ctx, 147, 2, t, 4, '#ffe2b9');
  }
}

// The hand, blade and splash are sampled at the same phase. During recovery
// the blade follows a shallower arc above the surface.
export function strokeAt(t) {
  const phase = t * tau / 1350;
  const reach = Math.cos(phase);
  const dip = Math.sin(phase);
  return {reach, dip, gripX: 10 + reach * 7, gripY: 225 + dip * 5, angle: -.70 - reach * .64};
}

export function drawOar(ctx, t, rowing, grip, waterY = 270) {
  const s = strokeAt(t);
  if (!rowing) return;
  const x = grip?.x ?? s.gripX, y = grip?.y ?? s.gripY;
  // A continuous cycle: entry, underwater pull, lift, then airborne recovery.
  const phase = ((t % 1350) + 1350) % 1350 / 1350;
  // The shaft is rigid: its angle describes entry, pull, exit and recovery.
  const angle = .95 + .55 * Math.sin(phase * tau);
  const length = 52;
  const tipX = x - length * Math.cos(angle);
  const tipY = y + length * Math.sin(angle);
  ctx.save();
  ctx.lineCap = 'round';
  ctx.strokeStyle = '#553523'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(x + 6 * Math.cos(angle), y - 6 * Math.sin(angle)); ctx.lineTo(tipX, tipY); ctx.stroke();
  ctx.strokeStyle = '#c18b52'; ctx.lineWidth = 1.4; ctx.stroke();
  const dx = tipX - x, dy = tipY - y;
  const ux = dx / length, uy = dy / length;
  ctx.translate(tipX,tipY); ctx.rotate(Math.atan2(uy,ux));
  ctx.fillStyle = '#a66c3d'; ctx.strokeStyle = '#563a29'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(-14,-2); ctx.quadraticCurveTo(-7,-4,-2,-4);
  ctx.quadraticCurveTo(2,0,-2,4); ctx.quadraticCurveTo(-7,4,-14,2); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.restore();
  if (tipY >= waterY) {
    ctx.save(); ctx.globalAlpha = Math.min(1, (tipY-waterY)/3 + .25);
    ctx.strokeStyle = '#dcfff8'; ctx.lineWidth = 1.4;
    ctx.beginPath(); ctx.ellipse(tipX, waterY, 5 + Math.min(5, (tipY-waterY) * .5), 2, 0, 0, tau); ctx.stroke();
    ctx.restore();
  }
}

// The last three illustrations have no gameplay or inventory effects.
function eel(ctx, t, state) {
  // Exclude the static arc between the terminals and redraw the discharge.
  sprite(ctx, 3, 0, 56, 78, 51);
  sprite(ctx, 3, 179, 56, 77, 51);
  sprite(ctx, 3, 78, 75, 23, 32);
  sprite(ctx, 3, 157, 75, 22, 32);
  sprite(ctx, 3, 0, 107, 256, 149);
  if (!state.enabled) return;
  const surge = (t % 1650) / 1650;
  if (surge < .5) {
    halo(ctx, 129, 67, 76, '#48e6ffe0');
    ctx.beginPath();
    ctx.moveTo(75, 68);
    for (let i = 1; i < 8; i++) ctx.lineTo(75 + i * 14, 67 + 14 * wave(t / 24 + i * 2.6));
    ctx.lineTo(181, 68);
    ctx.strokeStyle = '#00c4e6'; ctx.lineWidth = 9; ctx.stroke();
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 4; ctx.stroke();
  }
  for (let i = 0; i < 12; i++) {
    const p = (t / 2100 + i * .27) % 1;
    dot(ctx, 55 + (i * 53) % 140 + wave(t / 200 + i) * 3, 206 - 66 * p, 1 + i % 4, '#d4ffffac');
  }
  halo(ctx, 65 + (t / 12) % 124, 168, 29, '#fffb9875');
}

function engine(ctx, t) {
  ctx.translate(0, 1.5 * wave(t / 21));
  sprite(ctx, 4);
  ctx.save();
  ctx.beginPath(); ctx.arc(175, 179, 49, 0, tau); ctx.clip();
  ctx.translate(175, 179); ctx.rotate(t / 173); ctx.translate(-175, -179);
  sprite(ctx, 4);
  ctx.restore();
  steam(ctx, 228, 22, t * 1.6, 8, '#abd3d9');
}

// The active cable and hook are drawn by the game from its own coordinates.
function crane(ctx) {
  sprite(ctx, 5, 0, 0, 195, 256);
  sprite(ctx, 5, 195, 0, 61, 50);
}

function detector(ctx, t, state) {
  ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.strokeStyle = '#493c35'; ctx.lineWidth = 10;
  ctx.fillStyle = '#a5794d'; ctx.fillRect(67, 216, 122, 24);
  ctx.strokeRect(67, 216, 122, 24);
  ctx.beginPath(); ctx.moveTo(128, 215); ctx.lineTo(128, 141); ctx.stroke();
  ctx.fillStyle = '#3e6162'; ctx.beginPath(); ctx.arc(128, 102, 57, 0, tau); ctx.fill(); ctx.stroke();
  ctx.fillStyle = state.enabled ? '#66d5cb' : '#799391';
  ctx.beginPath(); ctx.arc(128, 102, 44, 0, tau); ctx.fill();
  ctx.strokeStyle = state.enabled ? '#d7fff0' : '#536d6a'; ctx.lineWidth = 5;
  ctx.beginPath(); ctx.moveTo(91, 102); ctx.lineTo(165, 102); ctx.moveTo(128, 65); ctx.lineTo(128, 139); ctx.stroke();
  if (state.enabled) {
    const angle = t / 850;
    ctx.strokeStyle = '#f9ffc1'; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(128, 102); ctx.lineTo(128 + 37 * Math.cos(angle), 102 + 37 * Math.sin(angle)); ctx.stroke();
    halo(ctx, 183, 191, 24, '#83fff7bd');
  }
  dot(ctx, 183, 191, 9, state.enabled ? '#aaffdf' : '#627574');
}

const effects = {still, fire, eel, engine, crane, detector};
export function drawEquipment(ctx, name, x, y, size, t, state) {
  if (!usable()) return;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(size / 256, size / 256);
  ctx.translate(-128, -248);
  effects[name](ctx, t, state);
  ctx.restore();
}
