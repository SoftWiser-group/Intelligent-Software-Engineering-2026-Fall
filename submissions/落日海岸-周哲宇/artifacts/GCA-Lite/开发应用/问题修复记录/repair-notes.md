# 问题修复记录（Repair Notes）

以下为各轮人工/定向修补的用户提示与验收要求原文（对应 `fix_4`、`fix_5`、`fix_7`–`fix_16`，完整上下文见 `../../使用 Agent/完整对话记录/session-record-1.md`、`session-record-2.md`）。

说明：`telemetry.json` 共记录 25 轮 Build-Fix（包含盲审驳回后的自动返修与人工试玩触发的修补）；本文件收录其中 12 轮有明确人工/定向修补说明的轮次，其余轮次（含 `fix_1`–`fix_3`、`fix_6` 等）的提示原文可在完整对话记录中查看。

## fix_4 — Record 1 · Build-Fix · 2026-12-14 21:47:29 → 21:57:05

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
S1 sun/wheels pass: sun brightness/elevation, parked-car wheels and collision volumes.

Keep the S1 HUD, controls strip, loading overlay, spawn, `T` toggle and building density. Do not change gameplay logic beyond what is listed. Run `npm run typecheck` and `npm run build` at the end, then return a brief summary.

1) Sun: slightly brighter golden hour, lower dusk
- Keep the golden-hour sun at roughly the S1 azimuth and ~6.5° elevation, but make the sun disc and halo about 15–20% brighter and slightly warmer. Raise the directional sun intensity from `2.35` to about `2.50`; keep exposure near `0.90` so the scene does not wash out.
- Add a dusk sun direction that is clearly lower than the golden one (about 2–3° elevation instead of ~6.5°). In `Engine.setTwilight()` interpolate the sun direction together with the sun color/intensity blend; update `sunDirection`, the sky `uSunDir` uniform, the directional light position and the ocean `uSunDir`/specular direction so the low dusk sun is consistent everywhere.
- Make the transition smooth and reversible with `T`; do not hard-cut the sun position.

2) Parked-car wheels
- In `src/world/StreetCars.ts`, rebuild wheel setup from `public/models/manifest.json` wheel nodes, centers and radii.
- All four wheels must point straight forward at rest. Detect and un-bake any baked steering yaw in the wheel geometry (the sport car's front wheels have a noticeable baked angle); use a wheel pivot or a geometry counter-rotation. No crooked/wobbly wheels.
- Scale each wheel to its manifest radius and set the car root height so every wheel bottom touches the ground after the final car yaw. No floating car, no wheels sunk into the road, no wheel-arch clipping.
- Keep the S1 paint tint and contact shadow.

3) Parked-car collision volumes
- Replace the S1 oversized rotated AABB (full model width + 0.15 expansion) with a tight body collision volume:
  - body width excludes mirrors (roughly `0.82–0.88 × bounds.width`);
  - body length is roughly `0.94–0.97 × bounds.length`;
  - the volume should follow the car yaw, not a huge world-axis box.
- Prefer adding an oriented box (OBB) collider to `CollisionWorld` and resolving the player circle against it. If that is too invasive, use 3–4 tight yaw-aligned AABBs along the car's local length; either way, no invisible wall around the car and no walking through the body.
- Camera raycast/solids should hit the body volume, not the old oversized box. Keep the car visually and physically aligned.

Verification
- `npm run typecheck` and `npm run build` pass.
- Run the screenshot check once or twice and inspect the three screenshots: the golden sun should be a little brighter but not blown out; the parked cars should sit flat with straight wheels; the player should be able to stand close to a car without an oversized invisible collider.
- Do not add a headless browser tests, custom test scripts or preview directories.
- Describe the result as an S1 detail pass in the final summary.

## fix_5 — Record 1 · Build-Fix · 2026-12-14 23:50:25 → 00:10:17

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
S2 vehicle lights, NPC variation/spread, beach dressing and beach collision, plus the ground/contact-shadow/ocean issues blocking S2 review.

Keep the current S2 vehicle tuning, wheels, drift, HUD, spawn, `T` atmosphere and S1 controls intact. Do not change gameplay logic beyond what is listed. Run `npm run typecheck` and `npm run build` at the end, then return a brief summary.

1) Vehicle lights
- Entering a car must not force headlights on during golden hour. Auto-enable headlights only when `twilightFactor >= 0.35` (neon dusk); keep `L` as a manual toggle in both modes.
- Brake lights must only glow when `physics.isBraking || physics.handbrake` is true. Remove the non-braking base emissive (`0.25 / 1.05`); use a separate white reverse light if needed.
- Keep the two forward headlight cones from `VehicleVisuals`: soft forward scatter, fading over about 11.5 m, no ground blob, no clipping through terrain during body roll/pitch. The rig stays on the root/terrain frame, not the rolling body.
- Police lightbar stays independent of headlights.

2) NPC clothing and distribution
- `PedestrianManager` currently has several `shirt: '#ff6b6b'` (same as the player) and `#f7f1e4` (near the old player white). Remove all player-like colors; use a distinct palette of yellow, cyan, mint, pink, blue, olive and warm neutrals.
- Spread the 20 NPC patrol routes across the whole map: north and south promenade, beach paths, west Art Deco avenues, roundabout plaza and the beach bar. Only 2–3 should remain near the spawn area.
- Keep the current walk animation, contact shadows and `resolvePlayerCollision` behavior.

3) Remove urban props from the beach / remove dune mounds
- `Landmarks.ts` currently places a hydrant at `(46.7, 88.2)` and `(47.2, 104.5)` and crates near `(48.8, 82.5)` / `(49.5, 83.2)`. Move hydrants and crates to city sidewalks/street corners; remove them from the beach bar frontage and remove their old circle colliders.
- `Terrain.ts` end dunes and the 38 edge dunes create abrupt isolated mounds. Delete the dune mound instances entirely from the open beach; the beach should read as a flat white-sand plane down to the shoreline. Keep only a flat wet-sand band and a clean grass/sand edge at the park boundary; no round mounds, no berms, no bumps in the open sand, no blocking the ramps.
- The open beach should contain only beach furniture, umbrellas, towels, lifeguard towers, beach kiosks and the beach bar.

4) Beach collision
- `BeachDressing` must return collision volumes: small circles for umbrella poles, boxes for loungers, boxes for beach bar/kiosk structures. Towels stay non-colliding.
- Merge those colliders into `CollisionWorld` in `World.ts` so the player and vehicles cannot walk/drive through umbrellas, loungers or kiosks.
- Keep beach furniture grounded and visibly resting on the sand.

5) Ground, contact shadows and ocean
- The green bike lane and lawn currently read as flat untextured planes with hard edges. Add subtle texture/color variation, edge lines, lane markings and a low curb so they sit next to the cobblestone instead of looking like placeholder geometry.
- Fix the lawn/walkway seam and give the lawn/park a soft boundary rather than a straight hard cut.
- Add contact shadows for NPCs, benches, crates, bushes and kiosks; soften the player's oversized hard black blob to a smaller soft shadow consistent with the palm shadows.
- Improve the beach/ocean finish: broad white-sand beach, visible wave crests/foam near the shoreline, a warm sun glint path and a soft horizon fade instead of a flat teal band with straight white lines. Do not blow out the sand.

Verification
- `npm run typecheck` and `npm run build` pass.
- Run the screenshot check once or twice and inspect the three screenshots: the bike lane/lawn must not look like flat placeholder planes; NPCs must not wear the player's coral shirt and must be spread out; no hydrants/crates on the open sand; umbrellas/loungers must have collision.
- Do not add a headless browser tests, custom test scripts or preview directories.
- Describe the result as an S2 environment/lights pass in the final summary.

## fix_7 — Record 1 · Build-Fix · 2026-12-15 11:00:48 → 11:18:59

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
S3 beach props/ramp pass: destructible beach umbrellas/loungers and a finished seawall ramp.

Keep all current S1/S2/S3 behavior: HUD, wanted/police logic (a separate pass owns it), traffic, NPCs, deliveries, vehicles, beach clean-up and flat beach. Do not edit HUD/wanted/police/busted files in this fix.

1) Beach umbrellas and loungers become knockable/destructible
- `src/world/BeachDressing.ts` currently renders umbrellas, loungers, towels and shadows as static InstancedMeshes with no dynamic behavior.
- Convert the umbrellas and loungers (not the flat towels) into dynamic beach props:
  - each has a world position, yaw, ground contact, a small collision volume while intact;
  - vehicle impact at speed knocks it loose: apply an impulse, tumble/rotate, bounce and settle on the sand;
  - the umbrella canopy/pole should separate naturally from the lounger; do not leave it floating or welded to the sand;
  - the intact collision volume is removed once knocked away; the settled prop remains visible;
  - player collision should not walk through intact umbrellas/loungers.
- Reuse the current dynamic-prop/vehicle impulse path where practical instead of adding a second physics system. Keep the current beach layout, colors and contact shadows.
- Keep towels non-colliding and static.
- Do not turn the beach kiosk/bar into a loose prop.

2) Finish the beach ramps from the main road
- `src/world/Terrain.ts` builds the three ramps at `z = -110, 0, 110` as a thin inclined plane with two side strips. From the side the ramp reads hollow/incomplete: missing deck thickness, retaining walls, wing walls, railings and clean top/bottom transitions.
- Rebuild each ramp as a proper seawall access:
  - solid deck thickness and a closed underside/wedge so no open edge is visible from the side;
  - concrete retaining/wing walls on both sides with thickness and caps, meeting the promenade at the top and the sand at the bottom;
  - a simple metal or concrete railing/handrail along both sides, with posts;
  - top apron flush with the promenade/road, bottom apron blended into the sand with a short fillet so there is no floating lip or gap;
  - asphalt surface with edge lines/curb contrast and a subtle wet-sand transition at the bottom.
- Keep the ramp width, slope, drivable clearance and collision boxes consistent. Player/vehicle should still descend smoothly; side walls/railings must block walking through.
- Do not add visible gaps between ramp, seawall and beach.

Verification
- `npm run typecheck` and `npm run build` pass.
- Run the screenshot check once or twice and inspect the three screenshots plus a view from the side if practical: no hollow ramp edges, no floating umbrella/lounger, beach still flat with no dune mounds.
- Do not add a headless browser tests, custom test scripts or preview directories.
- Describe the result as an S3 beach/ramp detail pass in the final summary.

## fix_8 — Record 1 · Build-Fix · 2026-12-15 12:44:04 → 13:14:15

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
S4 audio/police/polish pass: make audio actually audible, then apply the final S4 lighting/bloom, wanted/police and visual polish feedback.

Keep the current HUD/minimap/photo mode/vehicle/beach behavior. Do not redesign the UI. Run `npm run typecheck` and `npm run build` at the end, then return a brief summary.

1) Audio: no sound / not unlocked
- `src/audio/AudioManager.ts` is currently constructed late in `bootstrap()`, after the world/assets load. If the first pointer/keyboard gesture happens before it is created, the unlock listeners miss it and the game stays silent.
- Create the `AudioManager` at the very start of `bootstrap()`, before the first `await`/asset load, so its one-time `pointerdown`/`keydown` unlock listeners are active immediately. If a gesture already happened before construction, queue it and call `unlock()` as soon as the manager exists.
- Add an explicit unlock path in `main.ts` for the first canvas click/keydown (call `audio.unlock()`), and keep the `M` mute toggle.
- Make the HUD audio badge actionable or clearly show `点击开启音效` until `audio.getSnapshot().unlocked` is true; after unlocking show `🔊 音效 [M]` / `🔇 静音 [M]`.
- Ensure the BGM buffer starts after decode and is actually connected: master gain ~0.85, BGM ~0.26, not muted by default. If MP3 decode fails, log the error and keep the procedural engine/siren/horn paths working.
- Expose `window.__sunsetDebug.getAudioSnapshot()` (unlocked, muted, bgmPlaying) for playtest diagnosis.
- Verify the first click/keydown starts BGM; engine loop starts when driving; horn `H` and crash cues are audible.

2) Daytime lights, bloom and NaN safety (final S4 values)
- At `twilightFactor = 0`, keep windows/storefronts/streetlights/skyline/neon very low; ramp them up only in dusk. Target values: warm windows `0.04 → 1.7`, storefronts `0.06 → 1.4`, streetlight globes `0.08 → 2.2`, neon `0.25 → 2.4`, skyline `0.05 → 1.1`.
- Headlights: auto-enable only at `twilightFactor >= 0.35`; `L` manual anytime; SpotLight intensity `10 → 26`, decay `1.5`.
- Bloom threshold `~1.12`; daytime strength `~0.16`, twilight `~0.36`.
- Keep the HDR sanitizer between RenderPass and bloom, render target `samples: 0`, and guard every custom GLSL `pow`/`normalize` so toggling `T` or entering a lit vehicle never produces black blocks.

3) Wanted/police final rules (integrate the last fixes)
- Final prop heat: hydrant `0.72`, crate `0.52`; pedestrian `1.10`; traffic crash and sidewalk speeding add heat with cooldowns.
- Only player-aggressor impacts raise wanted heat; police ramming the player does not.
- Keep the LOS-aware road graph start selection, wide whiskers, stuck recovery/relocation, close-range box-in, and delayed 92–138m police spawns.
- Keep the current star-up banner, chased/evading status, busted countdown bar and escaped/busted banners.

4) Visual polish blocking S4 review
- Shadows: palms, hotels, cars and beach props must cast visible directional shadows; keep the sun shadow focus/frustum on the player, enable cast/receive on the major meshes, and soften the player’s oversized hard blob so it matches the palm shadows.
- Beach/ocean: the east side must read as a beach vista, not a flat strip—visible wave crests/foam, a warm sun glint path, a soft horizon fade, and at least one lifeguard tower readable from the promenade. Keep the beach flat (no dune mounds) and keep current beach props.
- OCEAN DRIVE sign: move/rotate/reframe the wayfinding pylon so the full `OCEAN DRIVE` sign is visible in the three screenshots; reduce the oversized pale plinth and give it the same stone/brass trim as the post.
- Keep photo mode (`P`), `T` atmosphere, HUD/minimap and delivery/vehicle features intact.

Verification
- `npm run typecheck` and `npm run build` pass.
- Run the screenshot check once or twice and inspect the three screenshots: sign fully framed, shadows visible, beach/ocean readable.
- Audio cannot be validated by screenshots; use `getAudioSnapshot()` and a real click/keydown in playtest to confirm BGM/engine/horn.
- Do not add a headless browser tests, custom test scripts or preview directories.
- Describe the result as an S4 final polish pass in the final summary.

## fix_9 — Record 1 · Build-Fix · 2026-12-15 13:50:21 → 14:05:09

This is a single autonomous final quality pass. Act as a demanding art director, QA tester, and player. Play and inspect the current build, then find and fix the biggest remaining problems across the whole game: visual composition and lighting, beach/ocean and landmark framing, character/vehicle/NPC animation and grounding, traffic/police/wanted behavior, delivery loop, HUD/minimap readability, photo mode, audio wiring, and performance/stability.

You may make large, structural changes where they clearly improve the result; do not limit yourself to small tweaks. Preserve the game's core identity and all current player-facing features: a golden-hour Miami-style beach boulevard, third-person walk/drive, compact Chinese HUD, wanted/police, deliveries, photo mode, beach and ramps.

Work autonomously and do not ask questions. Use the dev server, debug hooks, and the screenshot check (up to 3 passes) to inspect screenshots and console/WebGL errors, then iterate. Do not add test frameworks or preview directories, do not modify tooling or configuration, and do not commit or push. Audio cannot be verified from screenshots; make sure the unlock/mute/debug wiring is correct.

Finish with `npm run typecheck`, `npm run build`, and at least one final screenshot pass; inspect the three screenshots yourself and fix what you see. Aim to finish within about 75 minutes and prioritize player-visible impact.

## fix_10 — Record 1 · Build-Fix · 2026-12-15 14:07:05 → 14:21:14

Human playtest feedback after the last pass. Fix these in the game itself, not just in UI labels. Do not redesign the HUD.

1) Spawn-area road surface: near the player spawn, the cobblestone promenade/park path visibly overlaps or sits flush on the asphalt road. Rebuild/align the terrain bands so the road, bike lane, curb, promenade and park path meet cleanly with a proper curb/height transition, with no z-fighting, floating slabs or cobblestone pasted over asphalt. Check from the default spawn and from a low side angle.

2) Vehicle beach intrusion: civilian/traffic vehicles can drive onto the beach/sand. Keep normal traffic on the road network. Only police in an active pursuit may use the seawall ramps to follow the player onto the beach, and they must use the ramps. Add route/collision constraints so ordinary cars cannot cross the seawall or wander across the beach. Verify with normal traffic and with a pursuit.

3) Pedestrians stuck on trees: some NPCs walk into a tree and stop. Add obstacle-aware steering or a stuck timer/repath so pedestrians route around palm trunks, trees, benches and other promenade props and never remain blocked. Verify by observing the promenade for a few minutes.

4) BGM still silent: the audio badge unlocks but no music is audible. Investigate the real chain: fetch/decode of `/audio/bgm_sunset.mp3`, AudioContext state/resume, bgmGain/master connection, and bgmSource.start(). Do not just change the HUD badge or claim it works. Use a headless browser probe or debug hook to verify the BGM buffer decoded with duration > 0, the context is running, and the source is playing. Also confirm `getAudioSnapshot().bgmPlaying` and expose the decoded BGM duration in the debug state if useful. If the MP3 is silent or corrupt, repair or replace the track. Keep `M` mute and the other SFX working.

Run `npm run typecheck`, `npm run build`, and at least one screenshot pass; inspect the three screenshots. Do not add test frameworks or preview directories, do not modify tooling or configuration, and do not commit or push. Finish with a brief summary of root causes and fixes.

## fix_11 — Record 2 · Build-Fix · 2026-12-15 19:59:22 → 20:31:50

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
Playtest fixes on the current S8 build. Implement all five items without regressing the S1–S8 systems.

1) NPC fear on guns and injury
- When the player equips, aims with, or fires a gun, nearby pedestrians should visibly flee.
- When an NPC is injured but not dead, it should also flee.
- Cover the player and NPC cases through the current pedestrian state machine, not a one-frame reaction.

2) Foot patrol arrest countdown
- While the player is wanted, foot patrol officers that get close to the player should progressively start the arrest/busted countdown, integrated with the current wanted/busted state.
- Cancel the countdown if the player escapes, enters a vehicle, or otherwise breaks the arrest condition.
- Coordinate with the current police pursuit so cars and foot officers do not fight over the same state.

3) Beach prop heat
- Destroying beach umbrellas and loungers should add wanted heat/progress, using the same prop-destruction reporting path as hydrants/crates.
- Do not require the player to be in a vehicle; on-foot destruction should count too.

4) Vehicle destroyed without instant respawn
- When a vehicle's durability reaches zero, do not immediately respawn the player.
- Force the player out of the vehicle, apply appropriate health damage, and let the current death/respawn flow handle the player only if that damage is lethal.
- Keep the wreck/explosion behavior and make sure the player cannot remain seated in a destroyed car.

5) Police collisions and star-based car count
- Give police cars and other world objects proper collision volumes; vehicles and props should not pass through each other or through police cars.
- Police spawn count must be exactly: 1 star = 1 police car, 2 stars = 2 police cars, 3 stars = 3 police cars. Remove the old 2/3/4 scaling.
- Keep the current pursuit/pathing/ramp behavior working with the new counts.

Run `npm run typecheck` and `npm run build`, then a screenshot pass. Keep the task focused; do not add test frameworks or preview directories, do not modify tooling or configuration, and do not commit or push. Reply with a brief summary of changed files and verified behavior.

## fix_12 — Record 2 · Build-Fix · 2026-12-15 20:33:07 → 20:54:18

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
Second S8 playtest pass. Apply these on top of the current build without regressing the previous fixes.

1) Destruction cleanup
- When a vehicle's durability reaches zero, do not turn it into a black char/burnt shell. Make it blink/flicker briefly and then disappear (remove it from the scene and collision), keeping the explosion/impact effects that already exist.
- When an NPC is downed/dead, play the fall, then blink/flicker and disappear. Do not leave permanent bodies. Make sure no collision, raycast, or AI behavior remains after removal.

2) Low-health screen atmosphere
- When the player's health is <= 20 and the player is alive, add a subtle dark-red screen-edge vignette.
- Ramp it gently as health drops, fade it out when healed, and do not obscure the HUD or photo mode.

3) Medkit hotkey
- Add a hotkey to spend $30 and restore 15 health, capped at max health.
- Use `H` on foot (keep `H` as the horn while driving). Only allow the purchase when cash >= $30 and health < max; otherwise show a clear HUD message.
- Deduct cash, heal by up to 15, and add the action to the control strip.

4) Arrest bail
- When the player is busted/arrested, deduct $500 bail from cash.
- Clamp cash at 0 (never negative). If cash is below $500, set it to 0 and still complete the arrest.
- Show a clear HUD/banner message for the bail deduction.

Run `npm run typecheck` and `npm run build`, then a screenshot pass. Do not add test frameworks or preview directories, do not modify tooling or configuration, and do not commit or push. Reply with a brief summary of changed files and verified behavior.

## fix_13 — Record 2 · Build-Fix · 2026-12-15 21:11:46 → 22:24:55

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
Third S8 playtest pass. Build on the earlier S8 fixes and do not regress them.

1) Arrest respawn
- When the player is busted and the bail is charged, return the player to the designated respawn point instead of leaving them at the arrest location.
- Force them out of any vehicle, clear the wanted/heat/pursuit and arrest countdown, reset the camera and player state, restore control, and prevent an immediate re-arrest.
- Keep the $500 bail deduction and its HUD message.

2) Police and arrest logic upgrade
- Upgrade foot patrol behavior: wanted foot officers should approach the player, keep a sensible arrest distance, and drive the arrest countdown; cancel it if the player escapes, enters a vehicle, or breaks contact.
- Upgrade police cars: coordinated pursuit/box-in, avoid ramming friendly police, avoid getting stuck on curbs/beach ramps, and hand off cleanly to foot officers when close.
- Make arrest state transitions robust so the player cannot be arrested from far away or repeatedly after release.

3) Player weapon and punch poses
- Improve the on-foot gun-holding/aiming/firing pose so the arms, torso and weapon alignment look natural for both pistol and rifle; avoid clipping into the body/camera.
- Improve the unarmed punch pose/timing so it reads as a proper punch rather than a generic arm swing.
- Keep the current equipment HUD and 1/2/3 switching.

4) Vehicle durability x3
- Increase durability for every vehicle type to 3x the current values.
- Keep damage feedback, smoke, wreck flicker/disappear, and explosion behavior consistent with the longer lifetime.

5) NPC and vehicle AI upgrade
- Pedestrians: better obstacle avoidance, panic/flee reactions to guns and injuries, and recovery from being stuck.
- Traffic: better lane keeping, following distance, avoidance of stopped vehicles/props, and recovery from blockages.
- Police: ensure navigation around corners, ramps and beach transitions works with the upgraded pursuit and 1/2/3 car counts.
- Preserve all S1–S8 systems and the current 1 star = 1 car, 2 stars = 2 cars, 3 stars = 3 cars rule.

Run `npm run typecheck` and `npm run build`, then a screenshot pass. Keep the work focused; do not add test frameworks or preview directories, do not modify tooling or configuration, and do not commit or push. Reply with a brief summary of changed files and verified behavior.

## fix_14 — Record 2 · Build-Fix · 2026-12-15 22:34:01 → 23:39:11

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
Fourth S8 playtest pass. Build on the earlier S8 fixes and do not regress them.

1) Rebuild the punch and gun poses
- The current punch looks like both hands waving upward, and the gun pose looks like both arms straight forward with open palms. Both are wrong.
- Make proper closed fists for the punch: one arm extends forward/at the target, the other guards near the chest, with a natural torso twist and timing. No upward waving.
- Make a proper weapon grip for both pistol and rifle: hands closed around the grip/foregrip, elbows bent, weapon held at chest/shoulder height, muzzle forward, no open palms and no straight double-arm reach.
- Inspect the player rig for hand/finger bones. If fingers are rigged, curl them into fists/grips. If they are not separately rigged, add a lightweight fist/grip pose or hand mesh in code or in the character asset so the hands actually read as fists. Do not use placeholder cubes.
- Check from third-person camera and photo mode for arm/hand/weapon clipping into the torso, head, or camera.

2) Make escaping easier
- Reduce police-car and foot-patrol vision/detection range so the player can break line of sight more easily. Use sensible sight cones/radii and line-of-sight checks; do not let distant police instantly reacquire.
- Change the wanted escape grace to 10 seconds: once the player is out of sight/contact, the wanted level should clear after about 10 seconds, instead of the current longer per-star timers.
- Keep pursuit aggressive when police actually have contact, but do not make it impossible to escape.

3) NPC and vehicle collision/avoidance
- Pedestrians still collide with each other, especially foot-patrol police and civilians. Add NPC-NPC separation/avoidance so they do not walk through or pile into each other, with police politely steering around civilians.
- Police cars and ordinary traffic cars can still hit/overlap each other. Make vehicle collision volumes reliable for all cars, including police, and add traffic/police avoidance and following distance so they do not drive through one another.
- Keep the current vehicle damage, wreck cleanup, and 1/2/3 police-car count behavior working.

Run `npm run typecheck` and `npm run build`, then a screenshot pass. Keep the work focused; do not add test frameworks or preview directories, do not modify tooling or configuration, and do not commit or push. Reply with a brief summary of changed files and verified behavior.

## fix_15 — Record 2 · Build-Fix · 2026-12-16 00:00:49 → 00:30:12

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
This is a full redo of the previous S8 fixes. The current result is still far from right. Inspect the implementation and rework the relevant systems properly instead of layering more small patches. Keep the good behavior from the earlier S8 fixes that already works.

1) Punch and gun poses
- Rework the player's unarmed punch and weapon poses from scratch. The current results still read as waving/open palms rather than combat poses.
- Use the player model's rigged finger bones to make real closed fists for punching and a real closed grip for pistol and rifle.
- Punch: one arm extends toward the target, the other guards near the chest, with natural torso twist and retraction. No upward waving.
- Gun: both hands close around the grip/fore-end, elbows bent, weapon held at chest/shoulder height, muzzle forward. No open palms and no straight double-arm reach.
- Verify from the third-person camera and photo mode; no arm/hand/weapon clipping. Use a debug screenshot or photo mode to inspect the pose if useful.

2) Wanted progress correctness
- Only player-initiated illegal actions may add wanted heat/stars/progress: player destruction of props (hydrants, crates, beach umbrellas/loungers), player-caused traffic crashes, player attacks on pedestrians/police, reckless driving, etc.
- Police ramming the player, AI-vs-AI collisions, NPCs injuring each other, environmental damage, or any event the player did not actively cause must NOT add heat/stars.
- Audit every report*/heat caller in `WantedSystem`, `InteractionController`, `VehicleDamage`, `DestructibleProps`, `BeachDressing`, `PedestrianManager`, `FootPatrol`, `PoliceDirector` and `main.ts`. Centralize the player-aggressor check where practical.

3) Escaping
- Reduce police-car and foot-patrol vision/detection so the player can actually break contact.
- When out of sight/contact, wanted level should clear after about 10 seconds. Keep pursuit aggressive only while contact is real.

4) NPC and vehicle collisions
- Fix remaining NPC-NPC and police-NPC overlap with proper separation/avoidance.
- Fix police-car vs civilian-car overlap/tunneling with reliable collision volumes and AI avoidance/following distance.
- Keep vehicle damage, wreck cleanup, and the 1/2/3 star → 1/2/3 police car behavior.

5) Wanted HUD UI
- Improve the wanted/progress HUD: make the current stars, heat/progress, chase/evade/busted state and countdown clearer and more readable.
- Keep the current compact Chinese HUD style; do not redesign the whole HUD.

Run `npm run typecheck` and `npm run build`, then a screenshot pass; inspect the screenshots. Do not add test frameworks or preview directories, do not modify tooling or configuration, and do not commit or push. Reply with a brief summary of changed files and verified behavior.

## fix_16 — Record 2 · Build-Fix · 2026-12-16 01:09:09 → 01:17:09

Task: Address the following human playtest feedback cleanly without regressing the current mechanics:
Small S8 tuning pass on the wanted/pursuit HUD. Build on the previous pass.

1) Slightly increase pursuit pressure
- Modestly raise police-car and foot-patrol pursuit aggression/vision compared with the current build, but keep the 10-second escape achievable. Do not return to the previous impossible pressure.

2) Keep stars until the escape is official
- When the player breaks contact, the wanted stars currently disappear too early. Keep the current wanted level and stars visible while the player is still evading/cooldown.
- Only clear the stars and heat after the escape timer completes and the state becomes officially escaped; then show the escaped banner and clear the wanted HUD.
- Keep the stars visible (optionally blinking) during the evading countdown. On busted, clear them as part of the arrest flow.

3) Lower and gradient the wanted progress
- Lower overall heat gain and tune thresholds so a single minor violation does not immediately trigger 1 star.
- Use a clear gradient: crate very light, hydrant a bit heavier, beach umbrella/lounger light, pedestrian hit moderate, carjacking a deliberate heavy crime, traffic crash/sidewalk speeding light-to-moderate, police ram heavy.
- Repeated or combined minor violations should escalate, but one crate or one hydrant should not instantly put the player at 1 star unless the surrounding heat justifies it.
- Keep the rule that only player-initiated illegal actions add heat; police ramming the player and AI-vs-AI events must not.

Keep the compact Chinese HUD style and the previous pass wanted status panel. Run `npm run typecheck` and `npm run build`, then a screenshot pass. Do not add test frameworks or preview directories, do not modify tooling or configuration, and do not commit or push. Reply with a brief summary of changed files and verified behavior.
