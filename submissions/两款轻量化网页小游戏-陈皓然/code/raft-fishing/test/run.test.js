import test from 'node:test';
import assert from 'node:assert/strict';
import {DECK_RISE,HALF_DAY,RaftRun} from '../run.js';
import {chargeAt,FishingGame,flightPoint,launchSnapshot,ROD,SPRITES,WORLD} from '../game.js';

function catchTarget(run,x,type) {
  const target=run.game.objects.find(o=>o.x===x&&o.type===type);
  assert.ok(target,`missing ${type} at ${x}`);
  let choice;
  for(let angle=10;angle<=80&&!choice;angle+=5)for(let p=.1;p<=1.0001&&!choice;p+=.025){
    const objects=run.game.objects.map(o=>({...o})),t=objects[run.game.objects.indexOf(target)];
    const game=new FishingGame(objects);game.raftX=run.game.raftX;game.rodOffsetY=run.game.rodOffsetY;
    const direction=Math.sign(x-game.raftX);game.cast(direction,angle,p);
    while(game.phase!=='ready'&&!game.caught)game.update(1/60);
    if(game.caught===t)choice=[direction,angle,p];
  }
  assert.ok(choice,`no cast reaches ${type} at ${x}`);
  assert.ok(run.game.cast(...choice));
  while(run.game.phase!=='ready')run.update(1/60);
  assert.ok(!run.game.objects.includes(target));
  return choice;
}
const center='0:0';
const slot=(run,id)=>run.slots.find(item=>item.id===id);
function openBench(run,id=center){
  assert.ok(run.selectSlot(id));
  assert.equal(run.activeSlot,id);
}
test('empty starting raft and real catches fund the first workbench, oar and filter',()=>{
  const run=new RaftRun({random:()=>.5});
  assert.deepEqual(run.survival.inventory,{
    wood:0,plastic:0,fish:0,cookedFish:0,chest:0,freshwater:0,rod:1,oar:0,workbench:0,fire:0,filter:0,generator:0,salvage:0,detector:0,metal:0
  });
  assert.deepEqual(run.slots.map(({id,x,y,building})=>[id,x,y,building]),[
    ['0:-1',-30,240,null],[center,0,240,slot(run,center).building],['0:1',30,240,null]
  ]);
  assert.equal(run.activeSlot,null);
  assert.equal(run.fishing,false);
  assert.equal(run.discard('rod'),false);
  assert.equal(run.game.cast(),false);
  assert.equal(run.drive(1),false);
  assert.ok(run.beginFishing());
  assert.equal(run.selectSlot('0:1'),false);
  for(const x of [2650,2350,2293,2707])catchTarget(run,x,'wood');
  catchTarget(run,2760,'plastic');
  catchTarget(run,2700,'fish');
  assert.ok(run.survival.consume('fish'));
  assert.ok(run.endFishing());
  openBench(run);
  assert.ok(run.useBuilding(center,'craftOar'));
  assert.ok(run.drive(-1));
  assert.equal(run.input.sceneDown(1,'mouse',3000,150,0),false);
  assert.equal(run.game.cast(1,40,1),false);
  run.update(3.4);
  assert.ok(run.raftX<2000);
  run.stop();
  assert.ok(run.beginFishing());
  catchTarget(run,1800,'wood');
  assert.ok(run.endFishing());
  assert.ok(run.selectSlot(center));
  assert.ok(run.useBuilding(center,'craftFilter'));
  assert.ok(run.beginPlacement('filter'));
  assert.ok(run.selectSlot('0:1'));
  run.update(1);
  assert.ok(run.selectSlot('0:1'));
  assert.ok(run.useBuilding('0:1','fill'));
  run.update(10);
  assert.ok(run.useBuilding('0:1','claim'));
  assert.equal(run.survival.inventory.freshwater,1);
  assert.ok(run.beginFishing());
  assert.ok(run.game.cast(1,40,1));
  assert.equal(run.endFishing(),false);
  assert.equal(run.drive(-1),false);
});
test('walking defers placement or interaction until arrival, and never overwrites a building',()=>{
  const run=new RaftRun();
  run.survival.inventory.wood=2;
  openBench(run);
  const bench=slot(run,center).building;
  assert.ok(run.moveBuilding(center));
  assert.equal(run.beginFishing(),false);
  assert.equal(run.selectSlot('0:1'),true);
  assert.equal(slot(run,center).building,null);
  assert.equal(run.player.moving,true);
  run.update(.2);
  assert.ok(run.player.x>0&&run.player.x<30);
  assert.equal(slot(run,'0:1').building,null);
  assert.equal(run.activeSlot,null);
  assert.equal(run.beginFishing(),false);
  run.update(.21);
  assert.equal(run.player.x,30);
  assert.equal(run.player.moving,false);
  assert.equal(run.placement,null);
  assert.equal(slot(run,'0:1').building.kind,'workbench');
  assert.ok(run.selectSlot('0:1'));
  assert.equal(run.activeSlot,'0:1');
  assert.equal(run.useBuilding(center,'craftFire'),false);
  assert.equal(run.activeSlot,'0:1');
  assert.equal(run.player.interacting,true);
  assert.ok(run.selectSlot('0:-1'));
  run.update(.81);
  assert.equal(run.player.x,-30);
  assert.equal(run.player.facing,-1);
  assert.equal(run.activeSlot,null);
});
test('crafting requires the active workbench and discard only removes one material',()=>{
  const run=new RaftRun();
  const pack=run.survival.inventory;
  Object.assign(pack,{wood:10,plastic:4,chest:2,fish:1});
  assert.equal(run.craftOar(),false);
  assert.equal(run.survival.craft('filter'),false);
  assert.equal(run.build('widen'),false);
  assert.equal(run.useBuilding(center,'craftFire'),false);
  assert.equal(pack.wood,10);
  openBench(run);
  assert.equal(run.useBuilding('0:1','craftOar'),false);
  assert.ok(run.useBuilding(center,'craftOar'));
  assert.equal(run.useBuilding(center,'craftOar'),false);
  assert.ok(run.useBuilding(center,'craftFire'));
  assert.ok(run.useBuilding(center,'craftFilter'));
  assert.equal(pack.wood,4);
  assert.equal(pack.plastic,3);
  assert.equal(run.discard('oar'),false);
  assert.equal(run.discard('fish'),false);
  assert.equal(run.discard('filter'),false);
  assert.ok(run.discard('chest'));
  assert.equal(pack.chest,1);
  run.closeBuilding();
  assert.equal(run.useBuilding(center,'widen'),false);
});
test('moving, cancelling and placing a filter preserves the instance and pauses work',()=>{
  const run=new RaftRun();
  Object.assign(run.survival.inventory,{wood:3,plastic:1});
  openBench(run);
  assert.ok(run.useBuilding(center,'craftFilter'));
  assert.ok(run.beginPlacement('filter'));
  assert.ok(run.selectSlot('0:1'));
  run.update(.5);
  assert.ok(run.selectSlot('0:1'));
  assert.ok(run.useBuilding('0:1','fill'));
  run.update(2);
  const filter=slot(run,'0:1').building;
  const progress=filter.progress;
  assert.equal(filter.state,'working');
  assert.ok(progress>0&&progress<filter.duration);
  assert.ok(run.moveBuilding('0:1'));
  assert.equal(slot(run,'0:1').building,null);
  assert.equal(run.placement,filter);
  assert.ok(run.selectSlot('0:-1'));
  assert.ok(run.cancelPlacement());
  run.update(12);
  assert.equal(slot(run,'0:-1').building,null);
  assert.equal(run.survival.inventory.filter,1);
  assert.equal(filter.progress,progress);
  assert.ok(run.beginPlacement('filter'));
  assert.equal(run.placement,filter);
  assert.ok(run.selectSlot('0:-1'));
  assert.equal(slot(run,'0:-1').building,filter);
  assert.ok(run.selectSlot('0:-1'));
  assert.ok(run.sleep());
  assert.equal(filter.state,'ready');
  assert.ok(run.useBuilding('0:-1','claim'));
  assert.equal(run.survival.inventory.freshwater,1);
  assert.equal(run.useBuilding('0:-1','claim'),false);
});
test('both outer opening planks are reachable with mid-strength casts',()=>{
  const run=new RaftRun({random:()=>.5});
  for(const [side,x] of [[-1,2293],[1,2707]]){
    const game=new FishingGame(run.game.objects.map(object=>({...object})));
    game.raftX=run.raftX;
    assert.ok(game.cast(side,30,chargeAt(520)));
    while(game.phase!=='ready'&&!game.caught)game.update(1/60);
    assert.equal(game.caught?.x,x);
    assert.equal(game.caught?.type,'wood');
  }
});
test('refresh replaces old objects, preserves hooked identity and recovery is possible',()=>{
  for(const x of [500,2500,4500]){
    const run=new RaftRun({random:()=>.5});run.raftX=x;run.game.raftX=x;
    const old=run.game.objects.slice(), held=old[0];held.caught=true;
    run.survival.inventory.wood=0;
    run.advanceClock(HALF_DAY);
    assert.ok(run.game.objects.includes(held));
    assert.ok(old.slice(1).every(o=>!run.game.objects.includes(o)));
    assert.equal(run.game.objects.length,run.dayBudget+1);
    assert.ok(run.resourceTransition.outgoing.every(o=>!o.caught));
    held.caught=false;run.game.objects.splice(run.game.objects.indexOf(held),1);
    assert.ok(run.beginFishing());
    const near=run.game.objects.filter(o=>o.type==='wood'&&Math.abs(o.x-x)<=210);
    assert.equal(near.length,2);
    for(const o of near)catchTarget(run,o.x,'wood');
    assert.ok(run.endFishing());openBench(run);assert.ok(run.craftOar());
  }
});
test('a real hooked object survives a boundary and is credited once',()=>{
  const run=new RaftRun({random:()=>.5});assert.ok(run.beginFishing());
  assert.ok(run.game.cast(1,30,chargeAt(520)));
  while(!run.game.caught)run.update(1/60);
  const held=run.game.caught, before=run.survival.inventory.wood;
  run.advanceClock(HALF_DAY-run.seconds);
  assert.equal(run.game.caught,held);assert.ok(run.game.objects.includes(held));
  while(run.game.phase!=='ready')run.update(1/60);
  assert.equal(run.survival.inventory.wood,before+1);
  run.update(1);assert.equal(run.survival.inventory.wood,before+1);
});
test('budgets remain bounded with wood and plastic quotas',()=>{
  for(let n=0;n<60;n++){
    const r=new RaftRun({random:()=>n/60});r.advanceClock(HALF_DAY);
    assert.ok(r.dayBudget>=20&&r.dayBudget<=28);
    assert.equal(r.game.objects.length,r.dayBudget);
    assert.ok(r.game.objects.filter(o=>o.type==='wood').length>=Math.ceil(r.dayBudget*.55));
    assert.ok(r.game.objects.filter(o=>o.type==='plastic'&&o.surface).length>=Math.floor(r.dayBudget*.20));
  }
});
test('rowing cancels aiming, blocks charging and stops at world bounds',()=>{
  const r=new RaftRun();r.survival.inventory.wood=3;openBench(r);assert.ok(r.craftOar());
  assert.ok(r.beginFishing());
  r.input.sceneDown(1,'touch',2700,100,0);r.input.sceneUp(1,'touch',2700,100,1);
  assert.equal(r.input.mode,'aiming');assert.ok(r.drive(1));assert.equal(r.input.mode,'idle');
  assert.equal(r.input.startCharge(2,0),false);r.stop();
  assert.ok(r.beginFishing());r.input.mode='aiming';assert.ok(r.input.startCharge(2,0));assert.equal(r.drive(1),false);
  r.input.cancel(2);r.raftX=4499;r.game.raftX=4499;assert.ok(r.drive(1));r.update(1);
  assert.equal(r.raftX,4500);assert.equal(r.direction,0);
  const fresh=new RaftRun();assert.equal(fresh.raftX,2500);assert.equal(fresh.hasOar,false);assert.equal(fresh.input.mode,'idle');assert.equal(fresh.survival.inventory.wood,0);
});

test('sleep refreshes each half-day and advances survival',()=>{
  const r=new RaftRun({random:()=>.5}),old=r.game.objects.slice();
  r.survival.life=30;assert.ok(r.sleep());
  assert.equal(r.seconds,HALF_DAY);assert.ok(r.isNight);
  assert.ok(old.every(o=>!r.game.objects.includes(o)));assert.ok(r.survival.life>30);
});
test('sleeping mid-period starts the resource transition on waking',()=>{
  const run=new RaftRun({random:()=>.5});run.update(30);
  const visible=run.game.objects.find(o=>o.x>=run.view.left&&o.x<=run.view.right);
  assert.ok(run.sleep());assert.equal(run.seconds,120);
  assert.equal(run.resourceTransition.startedAt,run.seconds);
  assert.ok(run.resourceTransition.outgoing.some(o=>o.id===visible.id));
  assert.ok(!run.game.objects.includes(visible));
  assert.ok(run.game.objects.every(o=>o.appearedAt===run.seconds));
});
test('expansion retains materials on invalid builds and can outweigh an oar',()=>{
  const run=new RaftRun({random:()=>.5});
  Object.assign(run.survival.inventory,{wood:21,plastic:2});
  openBench(run);
  assert.equal(run.build('deck'),false);
  assert.equal(run.survival.inventory.wood,21);
  assert.ok(run.craftOar());
  const speed=run.rowingSpeed;
  const baseline=run.slots.map(slot=>({...slot}));
  assert.ok(run.build('widen')); assert.equal(run.width,150); assert.ok(run.rowingSpeed<speed);
  assert.deepEqual(run.slots.map(slot=>slot.x),[-60,-30,0,30,60]);
  for(const original of baseline)assert.deepEqual(slot(run,original.id),original);
  assert.ok(run.drive(1)); assert.equal(run.build('deck'),false); assert.equal(run.sleep(),false);
  const start=run.raftX;
  run.update(1);
  assert.ok(Math.abs(run.raftX-start-run.rowingSpeed)<1e-8);
  run.stop();
  assert.ok(run.selectSlot(center));
  assert.ok(run.build('deck')); assert.ok(run.build('deck'));
  const oldUpper=run.slots.filter(slot=>slot.floor>0);
  assert.ok(run.build('widen')); assert.ok(run.build('widen'));
  for(const original of oldUpper)assert.equal(slot(run,original.id),original);
  assert.equal(run.deck,2); assert.equal(run.width,270);
  assert.equal(run.rowingSpeed,0); assert.equal(run.drive(-1),false); assert.equal(run.canFish,false);
  assert.equal(run.build('widen'),false);
  assert.equal(run.survival.inventory.wood,2); assert.equal(run.survival.inventory.plastic,0);
  assert.ok(run.removeDeck());
  assert.equal(run.deck,1);
  assert.equal(run.survival.inventory.wood,4);
  assert.equal(run.survival.inventory.plastic,0);
  assert.ok(run.rowingSpeed>0&&run.drive(-1));
  assert.equal(run.removeDeck(),false);
});

test('deck access follows the ladder in both directions and moves the fishing anchor',()=>{
  const run=new RaftRun();
  Object.assign(run.survival.inventory,{wood:8,plastic:1});
  openBench(run);
  assert.ok(run.useBuilding(center,'widen'));
  assert.ok(run.useBuilding(center,'deck'));
  assert.deepEqual(run.slots.filter(slot=>slot.floor===1).map(slot=>slot.x),[-30,0,30]);
  assert.equal(run.changeFloor(2),false);
  assert.ok(run.changeFloor(1));
  assert.ok(run.player.moving);
  run.update(.75);
  assert.equal(run.player.x,-40);
  assert.ok(run.player.climbing);
  assert.equal(run.player.floor,0);
  assert.ok(run.player.y<240&&run.player.y>240-DECK_RISE);
  assert.equal(run.beginFishing(),false);
  assert.equal(run.selectSlot('0:-1'),false);
  run.update(1);
  assert.equal(run.player.y,240-DECK_RISE);
  assert.equal(run.player.floor,1);
  assert.equal(run.player.climbing,false);
  assert.ok(run.selectSlot('1:1'));
  run.update(1);
  assert.ok(run.beginFishing());
  assert.equal(run.game.raftX,run.raftX+30);
  assert.equal(run.game.rodOffsetY,-DECK_RISE);
  assert.ok(run.game.cast(1,30,.4));
  assert.deepEqual(run.game.launch.origin,launchSnapshot(1,30,.4,run.raftX+30,-DECK_RISE).origin);
  assert.equal(run.game.reelX,run.raftX+30+ROD.reelOffset);
  assert.equal(run.game.reelY,WORLD.startY-DECK_RISE);
  assert.equal(run.changeFloor(0),false);
  run.update(6);
  assert.ok(run.endFishing());
  assert.ok(run.selectSlot(center));
  run.update(1.1);
  assert.ok(run.player.climbing);
  assert.equal(run.player.x,-40);
  assert.equal(run.player.floor,1);
  assert.ok(run.player.y>240-DECK_RISE&&run.player.y<240);
  assert.equal(run.activeSlot,null);
  run.update(2);
  assert.equal(run.player.floor,0);
  assert.equal(run.player.y,240);
  assert.equal(run.player.x,0);
  assert.equal(run.activeSlot,center);
  assert.ok(run.removeDeck());
  assert.equal(run.slots.some(slot=>slot.floor>0),false);
});

test('a workbench on the top floor prevents its removal',()=>{
  const run=new RaftRun();Object.assign(run.survival.inventory,{wood:7,plastic:1});
  openBench(run);assert.ok(run.build('widen'));assert.ok(run.build('deck'));
  assert.ok(run.moveBuilding(center));assert.ok(run.selectSlot('1:0'));run.update(3);
  assert.ok(run.selectSlot('1:0'));assert.equal(run.removeDeck(),false);
  assert.equal(run.discard('workbench'),false);
});

test('real catches fund generator, salvage and detector across a refresh',()=>{
  const run=new RaftRun({random:()=>.5});assert.ok(run.beginFishing());
  for(const x of [2650,2350,2293,2707])catchTarget(run,x,'wood');
  for(const x of [2760,2240])catchTarget(run,x,'plastic');
  assert.ok(run.endFishing());openBench(run);
  assert.ok(run.useBuilding(center,'craftGenerator'));
  assert.ok(run.useBuilding(center,'craftSalvage'));
  assert.ok(run.beginPlacement('generator'));assert.ok(run.selectSlot('0:1'));run.update(1);
  assert.ok(run.selectSlot('0:1'));assert.ok(run.useBuilding('0:1','toggleGenerator'));
  assert.ok(run.beginPlacement('salvage'));assert.ok(run.selectSlot('0:-1'));run.update(1);
  assert.ok(run.selectSlot('0:-1'));
  for(const x of [2380,2620]){
    assert.ok(run.useBuilding('0:-1','aimSalvage'));
    assert.equal(run.sleep(),false);assert.equal(run.drive(1),false);
    assert.equal(run.beginFishing(),false);assert.equal(run.selectSlot(center),false);
    assert.equal(run.castSalvage(NaN),false);assert.equal(run.castSalvage(5000),false);
    assert.ok(run.castSalvage(x));assert.equal(run.cancelSalvage(),false);
    while(run.salvage.phase!=='idle')run.update(.05);
  }
  assert.equal(run.survival.inventory.metal,2);
  assert.ok(run.sleep());
  assert.ok(run.beginFishing());catchTarget(run,2770,'plastic');assert.ok(run.endFishing());
  assert.ok(run.selectSlot(center));run.update(1);
  assert.ok(run.useBuilding(center,'craftDetector'));
  assert.equal(run.survival.inventory.detector,1);
});
test('hooked salvage survives refresh and is credited once',()=>{
  const run=new RaftRun({random:()=>.5});
  // Install an existing device to isolate a boundary during an actual cast.
  slot(run,'0:-1').building={kind:'salvage'};
  assert.ok(run.selectSlot('0:-1'));run.update(1);
  assert.ok(run.useBuilding('0:-1','aimSalvage'));assert.ok(run.castSalvage(2380));
  while(!run.salvage.caught)run.update(.05);
  const held=run.salvage.caught;run.advanceClock(HALF_DAY-run.seconds);
  assert.ok(run.game.objects.includes(held));assert.equal(run.salvage.caught,held);
  while(run.salvage.phase!=='idle')run.update(.05);
  assert.equal(run.survival.inventory.metal,1);run.update(1);
  assert.equal(run.survival.inventory.metal,1);assert.ok(!run.game.objects.includes(held));
});
