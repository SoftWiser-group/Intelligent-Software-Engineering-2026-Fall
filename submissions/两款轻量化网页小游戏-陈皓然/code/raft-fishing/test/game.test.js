import test from 'node:test';
import assert from 'node:assert/strict';
import {FishingGame,InputController,WORLD,MAX_TIP_Y,INITIAL_OBJECTS,chargeAt,launchSnapshot,flightPoint,aimAt,ROD,SPRITES,HOOK_HALO,rodTip,sweepRoundedRect} from '../game.js';
const fresh=()=>new FishingGame(INITIAL_OBJECTS.map(o=>({...o})));
function until(g,condition){for(let i=0;i<3000;i++){if(condition())return;g.update(1/120);}assert.fail('timed out: '+g.phase);}
test('charge wave has exact limits and repeats',()=>{assert.equal(chargeAt(0),.1);assert.equal(chargeAt(1500),1);assert.equal(chargeAt(3000),.1);assert.equal(chargeAt(750),.55);});
test('mouse first click aims, second locks and charges; guards and cancel',()=>{const g=new FishingGame(),i=new InputController(g);i.sceneDown(1,'mouse',600,150,0);i.sceneUp(1,'mouse',600,150,10);assert.equal(g.phase,'ready');i.sceneMove(1,'mouse',300,100);i.sceneDown(2,'mouse',700,140,20);const locked=i.locked;i.sceneMove(2,'mouse',200,0);assert.deepEqual(i.locked,locked);assert.equal(i.sceneUp(3,'mouse',0,0,1020),false);i.present(1520);i.sceneUp(2,'mouse',0,0,1600);assert.equal(g.castDirection,1);assert.equal(g.castAngle,locked.angle);assert.equal(g.castPower,1);assert.equal(i.sceneDown(4,'mouse',300,100,1100),false);const g2=new FishingGame(),j=new InputController(g2);j.sceneDown(1,'mouse',600,100,0);j.cancel(1);assert.equal(j.mode,'idle');});
test('touch adjusts on scene release and only button charge casts',()=>{const g=new FishingGame(),i=new InputController(g);i.sceneDown(1,'touch',300,100,0);i.sceneMove(1,'touch',200,110);i.sceneUp(1,'touch',200,110,10);assert.equal(g.phase,'ready');assert.equal(i.direction,-1);assert.equal(i.startCharge(2,20),true);i.cancel(2);assert.equal(g.phase,'ready');i.startCharge(3,20);i.present(770);i.release(3,800);assert.equal(g.castPower,.55);assert.equal(g.castDirection,-1);});
test('tip remains within 20% throughout all phases and return stays horizontal then vertical',()=>{for(const d of [-1,1])for(const power of [.1,1]){const g=new FishingGame();g.cast(d,40,power);let depth,rx;for(let n=0;n<3000&&g.phase!=='ready';n++){if(g.phase==='horizontal'){depth??=g.hook.y;assert.equal(g.hook.y,depth);}if(g.phase==='vertical'){rx??=g.hook.x;assert.equal(g.hook.x,rx);}assert.ok(g.hook.y<=MAX_TIP_Y+1e-9);g.update(1/120);}assert.equal(depth,MAX_TIP_Y);assert.equal(rx,WORLD.startX+d*ROD.reelOffset);assert.equal(g.phase,'ready');}});
test('power changes range at the same angle',()=>{const xs=[];for(const p of [.1,1]){const g=new FishingGame();g.cast(1,40,p);until(g,()=>g.phase==='sink');xs.push(g.hook.x);}assert.ok(xs[1]-xs[0]>150);});
test('surface contact, underwater contact, and non-pullable decorations',()=>{const probe=new FishingGame();probe.cast(1,40,.7);until(probe,()=>probe.phase==='sink');const x=probe.hook.x;const wood={type:'wood',x,y:WORLD.water,surface:true,radius:12};const raft={type:'raft',x,y:WORLD.water,surface:true,radius:100};const g=new FishingGame([raft,wood]);g.cast(1,40,.7);until(g,()=>g.phase==='horizontal');assert.equal(g.caught,wood);assert.equal(g.hook.y,WORLD.water);const fish={type:'fish',x,y:310,radius:12};const h=new FishingGame([fish]);h.cast(1,40,.7);until(h,()=>h.phase==='horizontal');assert.equal(h.caught,fish);assert.ok(h.hook.y<310);});
test('fresh layout provides empty horizontal catch and credits exactly once at end',()=>{const g=fresh();g.cast(1,30,.85);until(g,()=>g.phase==='horizontal');assert.equal(g.caught,null);assert.equal(g.hook.y,MAX_TIP_Y);until(g,()=>g.caught!==null);assert.equal(g.caught.type,'fish');assert.equal(g.counts.fish,0);assert.equal(g.cast(-1,40,1),false);until(g,()=>g.phase==='ready');assert.equal(g.counts.fish,1);g.update(2);assert.equal(g.counts.fish,1);});
test('vertical lift never picks up',()=>{const fish={type:'fish',x:545,y:300,radius:20};const g=new FishingGame([fish]);g.cast(1,40);g.phase='vertical';g.hook={x:545,y:330};g.update(2);assert.equal(g.counts.fish,0);});
test('analytic preview is exactly the flight and splash for both sides and extremes',()=>{
  for(const direction of [-1,1])for(const angle of [10,40,90])for(const power of [.1,1])for(const dt of [1/120,.037,.2]){
    const launch=launchSnapshot(direction,angle,power), g=new FishingGame();g.castSnapshot(launch);
    assert.deepEqual(g.hook,launch.origin);
    const apex=flightPoint(launch,Math.max(0,-launch.vy/WORLD.gravity));
    const splash=flightPoint(launch,launch.duration);
    assert.ok(apex.y>=0);assert.ok(splash.x>=0&&splash.x<=WORLD.width);
    let impact;const step=g.step.bind(g);g.step=amount=>{const was=g.phase;step(amount);if(was==='flight'&&g.phase!=='flight')impact={...g.hook};};
    while(g.phase==='flight')g.update(dt);
    assert.deepEqual(impact,splash);
  }
});
test('release uses last presented snapshot, including a quick release',()=>{
  const g=new FishingGame(),i=new InputController(g);i.mode='aiming';i.direction=-1;i.angle=90;
  i.startCharge(1,100);const initial=i.present(100);i.release(1,1499);assert.equal(g.launch,initial);assert.equal(g.castPower,.1);
  const h=new FishingGame(),j=new InputController(h);j.mode='aiming';j.startCharge(2,0);const shown=j.present(750);j.release(2,1500);assert.equal(h.launch,shown);assert.equal(h.castPower,.55);
  assert.equal(aimAt(WORLD.startX,WORLD.startY-100).angle,90);
});
test('small shared silhouettes have precise rounded edge contact',()=>{
  const fish={type:'fish',x:600,y:300},g=new FishingGame([fish]);
  assert.ok(g.findHit({x:580,y:294-HOOK_HALO},{x:600,y:294-HOOK_HALO},false));
  assert.equal(g.findHit({x:610,y:293},{x:613,y:293},false),null);
  assert.equal(g.findHit({x:592,y:294},{x:592,y:294},false),null);
  assert.equal(sweepRoundedRect({x:-1,y:-1},{x:-1,y:-1},0,0,10,10,1.25),null);
  assert.notEqual(sweepRoundedRect({x:-.8,y:-.8},{x:-.8,y:-.8},0,0,10,10,1.25),null);
  assert.ok(SPRITES.wood[0][2]<WORLD.width*.03);
  for(const d of [-1,1])for(const a of [10,40,90])assert.deepEqual(launchSnapshot(d,a,1).origin,rodTip(d,a));
});
test('fast sweeps take the first eligible silhouette and cannot reach hidden targets',()=>{
  const first={type:'fish',x:600,y:300},second={type:'fish',x:650,y:300},g=new FishingGame([second,first]);
  assert.equal(g.findHit({x:550,y:300},{x:700,y:300},false).object,first);
  assert.equal(g.findHit({x:600,y:270},{x:600,y:MAX_TIP_Y},false).object,first);
  const hidden=new FishingGame([{type:'chest',x:600,y:370}]);
  assert.equal(hidden.findHit({x:600,y:270},{x:600,y:MAX_TIP_Y},false),null);
});
test('surface contact is analytic and flight overhead does not collect',()=>{
  const launch=launchSnapshot(1,40,.7),end=flightPoint(launch,launch.duration);
  const wood={type:'wood',x:end.x+13,y:WORLD.water,surface:true};
  const g=new FishingGame([wood]);g.castSnapshot(launch);g.update(launch.duration/2);assert.equal(g.caught,null);g.update(launch.duration);assert.equal(g.caught,wood);
  const missed=new FishingGame([{...wood,x:end.x+14}]);missed.castSnapshot(launch);until(missed,()=>missed.phase!=='flight');assert.equal(missed.caught,null);
});
test('raised rod offsets aim, the displayed trajectory and final reel height together',()=>{
  const game=new FishingGame(), input=new InputController(game);
  game.raftX=620;
  game.rodOffsetY=-54;
  input.mode='aiming';
  input.aim(500,100);
  assert.deepEqual({direction:input.direction,angle:input.angle},aimAt(500,100,620,-54));
  assert.ok(input.startCharge(1,0));
  const shown=input.present(750);
  assert.deepEqual(shown.origin,rodTip(input.direction,input.angle,620,-54));
  assert.ok(input.release(1,750));
  assert.equal(game.launch,shown);
  const splash=flightPoint(shown,shown.duration);
  assert.equal(splash.y,WORLD.water);
  until(game,()=>game.phase==='ready');
  assert.equal(game.hook.x,620-ROD.reelOffset);
  assert.equal(game.hook.y,WORLD.startY-54);
});
test('ordinary rod cannot collect metal even inside its reachable depth',()=>{
  const metal={type:'metal',x:600,y:300},game=new FishingGame([metal]);
  assert.equal(game.findHit({x:580,y:300},{x:620,y:300},false),null);
  game.cast(1,40,1);
  while(game.phase!=='ready'){assert.ok(game.hook.y<=MAX_TIP_Y+1e-9);game.update(1/120);}
  assert.ok(game.objects.includes(metal));
});
