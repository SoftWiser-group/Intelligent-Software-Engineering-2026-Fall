import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Mechanism validation, not a historical implementation comparison.
// Read the actual current event handler without changing or launching the game.
const gameDir = fileURLToPath(new URL('../', import.meta.url));
const sourcePath = path.join(gameDir, 'src/main.js');
const source = fs.readFileSync(sourcePath, 'utf8').replaceAll('\r\n', '\n');
const marker = "window.addEventListener('mousemove', (e) => {";
const markerIndex = source.indexOf(marker);
if (markerIndex < 0) throw new Error('Mouse handler marker not found');
const begin = markerIndex + marker.length;
const end = source.indexOf('\n    });', begin);
if (end < 0) throw new Error('Mouse handler end not found');
const handler = new Function('e', 'document', 'el', 'THREE', source.slice(begin, end));

const element = {};
const documentStub = { pointerLockElement: element };
const threeStub = {
  MathUtils: { clamp: (x, lo, hi) => Math.min(hi, Math.max(lo, x)) },
};
const initialState = () => ({ skipMoves: 0, mouseHist: [], camYaw: 0, camPitch: 0 });
const dispatch = (state, dx, dy = 0) => handler.call(
  state, { movementX: dx, movementY: dy }, documentStub, element, threeStub,
);
const round = (x) => +x.toFixed(6);
const radiansToDegrees = (x) => round(x * 180 / Math.PI);

const state = initialState();
const traces = [];
let unfilteredYaw = 0;
for (const [id, inputDescription, deltas] of [
  ['normal_45', '20 events of movementX = +45', Array(20).fill(45)],
  ['opposite_spike', 'One synthetic movementX = -900 after normal_45', [-900]],
  ['normal_80', '20 events of movementX = +80 after opposite_spike', Array(20).fill(80)],
]) {
  const filteredBefore = state.camYaw;
  const unfilteredBefore = unfilteredYaw;
  for (const dx of deltas) {
    dispatch(state, dx);
    // Constructed ablation: apply the same yaw sensitivity without filtering.
    unfilteredYaw -= dx * 0.0022;
  }
  const filteredDelta = state.camYaw - filteredBefore;
  const unfilteredDelta = unfilteredYaw - unfilteredBefore;
  traces.push({
    id, inputDescription,
    currentFilterYawDeltaRad: round(filteredDelta),
    currentFilterYawDeltaDeg: radiansToDegrees(filteredDelta),
    filterDisabledYawDeltaRad: round(unfilteredDelta),
    filterDisabledYawDeltaDeg: radiansToDegrees(unfilteredDelta),
  });
}

// This trace is ambiguous on purpose: a large opposite movement may be real.
// It documents a possible responsiveness cost instead of declaring every spike bogus.
const reverseState = initialState();
for (let i = 0; i < 20; i++) dispatch(reverseState, 45);
const reverseBefore = reverseState.camYaw;
dispatch(reverseState, -200);
const limitationDelta = reverseState.camYaw - reverseBefore;

const results = {
  title: 'Current input-filter mechanism replay with a constructed filter-disabled ablation',
  sourcePath: 'code/src/main.js',
  executionScope: 'Pure Node.js; source-extracted current callback; no browser, no physical mouse, no game file changes',
  comparisonMeaning: 'The filter-disabled case is constructed now. It is not a recovered historical build, a Coding Agent workflow experiment, or evidence of real-device failure rate.',
  yawSensitivityRadPerUnit: 0.0022,
  traces,
  limitation: {
    inputDescription: '20 events of +45, followed by one -200 treated as an intended fast reversal',
    currentFilterYawDeltaRad: round(limitationDelta),
    currentFilterYawDeltaDeg: radiansToDegrees(limitationDelta),
    filterDisabledYawDeltaRad: 0.44,
    filterDisabledYawDeltaDeg: radiansToDegrees(0.44),
    interpretation: 'The intended reversal is suppressed. Magnitude/direction filtering can reject legitimate abrupt inputs.',
  },
  conclusion: 'For these deterministic traces, the filter suppresses the -900 opposite spike while preserving sustained +45/+80 movement, and also suppresses an intended -200 reversal. Real-device validation is still required.',
};

const outDir = path.join(gameDir, 'test-results');
fs.mkdirSync(outDir, { recursive: true });
const outputPath = path.join(outDir, 'mouse-replay-results.json');
fs.writeFileSync(outputPath, JSON.stringify(results, null, 2) + '\n');
console.log(JSON.stringify(results, null, 2));
