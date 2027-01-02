import { WORLD, MAX_TIP_Y, SPRITES, ROD, rodTip, flightPoint } from './game.js?v=0.9.1';
import { RaftRun, RAFT_BUILD } from './run.js?v=0.9.1';
import { drawSea, drawRaft, drawAngler, slotBounds, salvageCableAnchor } from './scene.js?v=0.9.1';

const canvas = document.querySelector('#sea');
const ctx = canvas.getContext('2d');
const $ = selector => document.querySelector(selector);
const itemButtons = [...$('#backpack-list').querySelectorAll('[data-item]')];
const buildingButtons = [...$('#building-menu').querySelectorAll('[data-building-action]')];

let run, survival, game, input;
const reducedMotion = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)');
let started=false, previous=null, landing=null, notice=null, lastVisualTime=0;
let walkingTap=null, salvageTap=null, selectedItem=null, confirmDiscard=false;
let shadeCanvas=null;
function reset() {
  run = new RaftRun();
  ({survival,game,input} = run);
  started = false;
  previous = null;
  landing = null;
  notice = null;
  lastVisualTime = 0;
  walkingTap = null;
  salvageTap = null;
  closeItem();
}

reset();
const statuses = {ready:'准备抛竿', flight:'鱼钩飞行中', sink:'鱼钩下沉中', horizontal:'正在收线', vertical:'正在提起'};
const names = {
  wood:'木板',plastic:'塑料片',fish:'生鱼',cookedFish:'烤鱼',chest:'宝箱',freshwater:'淡水',
  metal:'金属片',generator:'电鳗发电机',salvage:'打捞钩',detector:'探测器',rod:'钓竿',oar:'船桨',workbench:'工作台',fire:'篝火',filter:'海水过滤器'
};
const buildingKinds=['workbench','fire','filter','generator','salvage','detector'];
const materials=['wood','plastic','chest','metal'];
const foodAndWater=['fish','cookedFish','freshwater'];
const weatherNames = {clear:'晴',cloudy:'多云',rain:'小雨'};
const activityNames = {rest:'休息',fishing:'垂钓 · 食水消耗增加',rowing:'划船 · 饱食消耗较高'};
function write(id,text) {
  const element=$('#'+id);
  const value=String(text);
  if(element.textContent!==value)element.textContent=value;
}
function currentGoal() {
  const items=survival.inventory;
  if(!started||survival.failed)return '';
  if(run.placement)return `点击虚线空格放置${names[run.placement.kind]}，或选择取消放置。`;
  if(survival.water<25&&items.freshwater)return '水分快耗尽了，先喝一份淡水。';
  if(survival.food<25&&(items.cookedFish||items.fish))return '饱食度偏低，先吃一份鱼。';
  const placed=(kind,state)=>run.slots.some(({building})=>building?.kind===kind&&(!state||building.state===state));
  if(!run.hasOar)return items.wood>=2?'到工作台用 2 块木板制作船桨。':`收集木板制作船桨（${items.wood}/2）。`;
  if(!run.rowingSpeed)return '木筏太重。清空顶层后可到工作台拆除顶层。';
  if(placed('filter','ready'))return '到海水过滤器取出淡水。';
  if(!placed('filter')){
    if(items.filter)return '从背包选择海水过滤器，放到空格上。';
    return '用 2 块木板和 1 片塑料在工作台制作海水过滤器。';
  }
  if(placed('filter','idle')&&!items.freshwater)return '到海水过滤器装入海水。';
  if(!placed('fire')){
    return items.fire?'从背包选择篝火，放到空格上。':'用 2 块木板在工作台制作篝火。';
  }
  if(placed('fire','idle')&&items.fish&&!items.cookedFish)return '点篝火，把一条生鱼烤熟。';
  if(!run.widen)return '攒 3 块木板来扩宽木筏，为上层甲板留出位置。';
  if(!run.deck)return '攒 4 块木板和 1 片塑料，给木筏加一层。';
  return '天色变化时，附近会有新物资漂来。停船后可以睡半天。';
}
function drawObject(o,x=o.x,y=o.y) {
  for(const [dx,dy,w,h,color] of SPRITES[o.type]??[]){ctx.fillStyle=color;ctx.fillRect(x+dx,y+dy,w,h);}
}
function draw(time) {
  const preview=run.fishing?input.present(time):null;
  const visualTime=lastVisualTime=reducedMotion?.matches?0:time;
  ctx.setTransform(canvas.width/WORLD.width,0,0,canvas.height/WORLD.height,0,0);
  drawSea(ctx,run,visualTime);
  ctx.save();ctx.translate(-run.view.left,0);
  const transition=run.resourceTransition;
  const progress=!transition||reducedMotion?.matches?1:Math.max(0,Math.min(1,(run.seconds-transition.startedAt)/.85));
  if(transition&&progress<1){
    ctx.save();ctx.globalAlpha=1-progress;
    for(const o of transition.outgoing)drawObject(o);
    ctx.restore();
  }
  const visible=o=>!o.caught&&o!==run.salvage.caught&&o.x>=run.view.left-24&&o.x<=run.view.right+24;
  for(const o of game.objects)if(visible(o)&&(!transition||o.appearedAt!==transition.startedAt||progress===1))drawObject(o);
  if(transition&&progress<1){
    ctx.save();ctx.globalAlpha=progress;
    for(const o of game.objects)if(visible(o)&&o.appearedAt===transition.startedAt)drawObject(o);
    ctx.restore();
  }
  drawRaft(ctx,run,visualTime);
  if(started&&!survival.failed&&!run.fishing&&!run.direction&&run.salvage.phase==='idle'){
    for(const slot of run.slots){
      if(run.placement ? slot.building : !slot.building)continue;
      const b=slotBounds(run,slot,visualTime);
      ctx.save();ctx.strokeStyle=slot.id===run.activeSlot?'#fff5a8':'#e2fff1';
      ctx.lineWidth=slot.id===run.activeSlot?3:1.5;
      ctx.setLineDash(run.placement?[5,4]:[3,4]);
      ctx.strokeRect(b.left,b.top,b.right-b.left,b.bottom-b.top);ctx.restore();
    }
  }
  drawAngler(ctx,run,visualTime);
  const d=game.phase==='ready'?input.direction:game.castDirection;
  const a=(game.phase==='ready'?input.angle:game.castAngle)*Math.PI/180;
  landing=preview?flightPoint(preview,preview.duration):null;
  if(landing){
    const end=landing,fade=ctx.createLinearGradient(0,preview.origin.y,0,end.y);
    fade.addColorStop(0,'rgba(255,247,200,.9)');fade.addColorStop(1,'rgba(255,247,200,0)');
    ctx.save();ctx.setLineDash([8,7]);ctx.lineWidth=2;ctx.strokeStyle=fade;ctx.beginPath();ctx.moveTo(preview.origin.x,preview.origin.y);
    for(let n=1;n<=32;n++){const p=flightPoint(preview,preview.duration*n/32);ctx.lineTo(p.x,p.y);}ctx.stroke();
    ctx.restore();
    const target=game.findHit(end,end,true)?.object;
    landing.target=target?.type??null;
    ctx.strokeStyle=target?'#b3f6cc':'#e7f8ef97';
    ctx.lineWidth=target?2.4:1.4;
    ctx.beginPath();ctx.ellipse(end.x,end.y,10,4,0,0,2*Math.PI);ctx.stroke();
  }
  if(run.fishing){
    const rodStart={x:game.raftX+d*ROD.offsetX,y:ROD.y+game.rodOffsetY};
    const tip=rodTip(d,a*180/Math.PI,game.raftX,game.rodOffsetY);
    ctx.strokeStyle='#563e2d';ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(rodStart.x,rodStart.y);ctx.lineTo(tip.x,tip.y);ctx.stroke();
    if(game.phase!=='ready'){
      ctx.strokeStyle='#f5edcf';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(tip.x,tip.y);ctx.lineTo(game.hook.x,game.hook.y-8);ctx.stroke();
      ctx.fillStyle='#e9e6c8';ctx.fillRect(game.hook.x-1,game.hook.y-8,2,8);
      if(game.caught)drawObject(game.caught,game.hook.x,game.hook.y);
    }
  }
  if(run.salvage.caught)drawObject(run.salvage.caught,run.salvage.hook.x,run.salvage.hook.y);
  ctx.restore();
  const darkEnd=MAX_TIP_Y+(WORLD.bed-WORLD.water)*.1;
  const activeHook=['lowering','reeling'].includes(run.salvage.phase);
  if(!survival.detectorOn){
    const target=activeHook?(shadeCanvas??=document.createElement('canvas')).getContext('2d'):ctx;
    if(activeHook){
      if(shadeCanvas.width!==WORLD.width||shadeCanvas.height!==Math.ceil(WORLD.height)){shadeCanvas.width=WORLD.width;shadeCanvas.height=Math.ceil(WORLD.height);}
      target.clearRect(0,0,WORLD.width,WORLD.height);
    }
    const depthShade=target.createLinearGradient(0,MAX_TIP_Y,0,darkEnd);depthShade.addColorStop(0,'rgba(0,0,0,0)');depthShade.addColorStop(1,'#000');target.fillStyle=depthShade;target.fillRect(0,MAX_TIP_Y,WORLD.width,WORLD.height-MAX_TIP_Y);
    if(activeHook){
      const x=run.salvage.hook.x-run.view.left,y=run.salvage.hook.y;
      target.globalCompositeOperation='destination-out';
      const glow=target.createRadialGradient(x,y,24,x,y,90);glow.addColorStop(0,'rgba(0,0,0,1)');glow.addColorStop(1,'rgba(0,0,0,0)');
      target.fillStyle=glow;target.fillRect(x-90,y-90,180,180);
      target.globalCompositeOperation='source-over';ctx.drawImage(shadeCanvas,0,0);
    }
  }
  if(activeHook){
    const {origin,hook,slotId}=run.salvage;
    const anchor=salvageCableAnchor(run,slotId,visualTime)??origin;
    ctx.save();ctx.strokeStyle='#f3e8bf';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(anchor.x-run.view.left,anchor.y);ctx.lineTo(hook.x-run.view.left,hook.y);ctx.stroke();
    ctx.fillStyle='#e8cf86';ctx.fillRect(hook.x-run.view.left-3,hook.y-3,6,6);ctx.restore();
  }
}
function closeItem(){
  selectedItem=null;
  confirmDiscard=false;
}
function showMenu(id,visible){
  const menu=$('#'+id);
  if(menu.hidden===!visible)return;
  menu.hidden=!visible;
  if(visible)$('.survival').scrollTop=0;
}
function syncItemMenu(canPlay,canWork){
  for(const button of itemButtons){
    const kind=button.dataset.item, quantity=survival.inventory[kind];
    write(kind,quantity);
    button.hidden=quantity===0;
    button.disabled=!canPlay||run.salvage.phase!=='idle'||quantity===0;
    button.setAttribute('aria-expanded',String(canPlay&&selectedItem===kind));
  }
  if(selectedItem&&!survival.inventory[selectedItem])closeItem();
  const kind=selectedItem;
  if(!canPlay||!kind){
    showMenu('item-menu',false);
    return;
  }
  const primary=$('#item-primary');
  write('item-title',names[kind]);
  primary.hidden=kind==='oar'||(kind==='rod'&&run.fishing);
  let description='',action='',enabled=false;
  if(materials.includes(kind)){
    description=confirmDiscard?`确认丢弃 1 份${names[kind]}？`:`背包有 ${survival.inventory[kind]} 份。`;
    action=confirmDiscard?'确认丢弃':'丢弃 1 份';
    enabled=true;
  } else if(foodAndWater.includes(kind)){
    const water=kind==='freshwater';
    description=water?'饮用以恢复水分。':'食用以恢复饱食度。';
    action=water?'饮用':'食用';
    enabled=survival[water?'water':'food']<100;
  } else if(buildingKinds.includes(kind)){
    description='放置后可以点击建筑进行操作。';
    action='放置';
    enabled=canWork;
  } else if(kind==='rod'){
    description=run.fishing?'正在钓鱼。':'停船后可装备钓竿。';
    action='开始钓鱼';
    enabled=canWork;
  } else if(kind==='oar'){
    description='使用航行按钮划船或停桨。';
  }
  write('item-description',description);
  write('item-primary',action);
  primary.disabled=!enabled||!survival.inventory[kind]||run.salvage.phase!=='idle';
  showMenu('item-menu',true);
}
function syncBuildingMenu(canPlay){
  const building=canPlay?run.slots.find(slot=>slot.id===run.activeSlot)?.building:null;
  if(!building){
    showMenu('building-menu',false);
    return;
  }
  const {kind,state,progress,duration}=building;
  const fraction=duration?progress/duration:0, percent=Math.floor(fraction*100);
  $('#bench-actions').hidden=kind!=='workbench';
  $('#fire-actions').hidden=kind!=='fire';
  $('#filter-actions').hidden=kind!=='filter';
  for(const device of ['generator','salvage','detector'])$('#'+device+'-actions').hidden=kind!==device;
  const labels={
    workbench:'制作工具和建筑，也可扩建木筏。',
    fire:state==='working'?`正在烤鱼 · ${percent}%`:'篝火已点燃，可以烤鱼。',
    filter:{idle:'等待装入海水。',working:`正在过滤 · ${percent}%`,ready:'过滤完成，可以取出淡水。'}[state],
    generator:building.enabled?'发电机已开启，每秒发电 4。':'发电机已关闭。',
    detector:building.enabled?'探测器已开启，每秒耗电 6。':'探测器已关闭。',
    salvage:'选择水域位置后，打捞钩会降到海底并收回。'
  };
  write('building-title',names[kind]);
  write('building-state',labels[kind]);
  const meter=$('#building-progress');
  meter.hidden=!['fire','filter'].includes(kind)||(kind==='fire'&&state!=='working');
  meter.value=fraction;

  const items=survival.inventory;
  const allowed={
    craftOar:kind==='workbench'&&!run.hasOar&&items.wood>=2,
    craftFire:kind==='workbench'&&items.wood>=2,
    craftFilter:kind==='workbench'&&items.wood>=2&&items.plastic>=1,
    craftGenerator:kind==='workbench'&&items.wood>=2&&items.plastic>=1,
    craftSalvage:kind==='workbench'&&items.wood>=2&&items.plastic>=1,
    craftDetector:kind==='workbench'&&items.metal>=2&&items.plastic>=1,
    toggleGenerator:kind==='generator',toggleDetector:kind==='detector'&&(building.enabled||survival.power>0),aimSalvage:kind==='salvage',
    widen:kind==='workbench'&&run.canBuild('widen'),
    deck:kind==='workbench'&&run.canBuild('deck'),
    removeDeck:kind==='workbench'&&run.deck>0&&!run.slots.some(slot=>slot.floor===run.deck&&slot.building),
    cook:kind==='fire'&&state==='idle'&&items.fish>0,
    fill:kind==='filter'&&state==='idle',
    claim:kind==='filter'&&state==='ready'
  };
  for(const button of buildingButtons){
    const action=button.dataset.buildingAction;
    button.disabled=!allowed[action];
    if(action==='toggleGenerator'||action==='toggleDetector')button.textContent=`${building.enabled?'关闭':'开启'}${action==='toggleGenerator'?'发电机':'探测器'}`;
  }
  showMenu('building-menu',true);
}
function sync(time=performance.now()) {
  const canPlay=started&&!survival.failed;
  const canWork=canPlay&&run.resting&&!run.fishing&&run.salvage.phase==='idle';
  const ready=canPlay&&game.phase==='ready'&&run.canFish;
  let label='漂流中';
  if(!started)label='等待开始';
  else if(survival.failed)label='生命耗尽';
  else if(run.direction)label='航行中';
  else if(run.fishing)label=ready?{idle:'点击场景瞄准',selecting:'松开开始瞄准',aiming:'正在瞄准',charging:'正在蓄力'}[input.mode]:statuses[game.phase];
  else if(run.player.climbing)label='正在爬梯';
  else if(run.player.moving)label='正在行走';
  else if(run.placement)label='等待放置';
  $('#welcome').hidden=started;
  write('status',label);
  $('#status').dataset.phase=game.phase;
  $('#status').dataset.mode=input.mode;
  $('#cast').disabled=!ready||input.mode==='idle'||input.mode==='selecting';
  const power=input.mode==='charging'&&input.presented?input.presented.power:.1;
  $('#power').style.setProperty('--level',`${power*100}%`);
  $('#cast').style.setProperty('--hue',`${210-(power-.1)/.9*210}`);
  $('#cast').dataset.mode=input.mode;
  const bench=run.slots.find(slot=>slot.building?.kind==='workbench');
  $('#bench-shortcut').hidden=!canWork||!bench||run.activeSlot!==null||selectedItem!==null;
  $('#end-fishing').hidden=!canPlay||!run.fishing;
  $('#end-fishing').disabled=!ready||input.mode==='charging';
  $('#cancel-placement').hidden=!canPlay||!run.placement;
  $('#cancel-salvage').hidden=!canPlay||run.salvage.phase!=='aiming';
  const powerHelp=run.slots.some(slot=>slot.building?.kind==='generator')?'开启发电机补充电量':'在工作台制作并放置发电机';
  write('electricity-status',`电量 ${Math.ceil(survival.power)} / 100 · 探测器${survival.detectorOn?'运行中':'关闭'}${survival.power<=0?` · ${powerHelp}`:''}`);
  write('drift-goal',currentGoal());
  let castTip='';
  if(canPlay&&run.fishing){
    if(game.phase!=='ready')castTip=game.caught?`钩住${names[game.caught.type]}，正在收线。`:game.phase==='sink'?'水面没钩到东西，鱼钩会继续下沉。':'';
    else if(input.mode==='charging'&&landing?.target)castTip=`落点对准${names[landing.target]}，可以松手。`;
    else if(input.mode==='charging')castTip='盯住水面落点，落在漂浮物上时松手。';
    else if(notice&&time<notice.until)castTip=notice.text;
    else if(input.mode==='aiming')castTip='按住蓄力，松开抛竿。';
  } else if(canPlay&&run.salvage.phase==='aiming')castTip='点击水域选择打捞位置，或取消瞄准。';
  else if(canPlay&&run.salvage.phase!=='idle')castTip='打捞钩正在运行。';
  else if(canPlay&&!run.direction&&!run.placement&&run.slots.some(slot=>slot.building))castTip='点击虚线框中的建筑进行操作。';
  write('cast-tip',castTip);
  syncItemMenu(canPlay,canWork);
  syncBuildingMenu(canPlay);
  for(const key of ['life','comfort','food','water']){
    const value=survival[key], bar=$('#'+key+'-bar');
    write(key,Math.ceil(value));
    bar.value=value;
    bar.dataset.level=(key==='life'?value<35:key==='comfort'?value<=25:value<25)?'critical':'normal';
  }
  write('feedback',survival.message);
  const warnings=[];
  if(canPlay){
    if(survival.life<35)warnings.push('生命低');
    for(const [key,name] of [['food','饱食度'],['water','水分']]){
      if(survival[key]===0)warnings.push(survival.exhausted[key]>=30?`${name}耗尽，正在受伤`:`${name}耗尽，宽限剩余 ${Math.ceil(30-survival.exhausted[key])} 秒`);
      else if(survival[key]<25)warnings.push(`${name}低`);
    }
  }
  write('needs-status',warnings.join('；'));
  write('day',`第 ${run.day} 天`);
  write('daylight',run.isNight?'夜晚':'白昼');
  write('weather',weatherNames[run.weather]);
  write('activity-status',canPlay?activityNames[run.activity]:'');
  const cost=survival.sleepCost;
  $('#sleep').disabled=!canPlay||!run.resting||!survival.canSleep;
  $('#sleep').title=`饱食 −${cost.food.toFixed(1)}，水分 −${cost.water.toFixed(1)}。生命低于 50 时恢复。`;

  const voyage=$('#voyage-status');
  voyage.dataset.direction=run.direction;voyage.dataset.hasOar=String(run.hasOar);voyage.dataset.canFish=String(canPlay&&run.canFish);
  $('.survival').dataset.hasOar=String(run.hasOar);
  write('voyage-status',run.direction<0?'正在向左划':run.direction>0?'正在向右划':!run.hasOar?'尚无船桨':run.rowingSpeed?`已停船 · 桨速 ${run.rowingSpeed}`:'木筏过重，船桨划不动');
  write('position',`位置 ${Math.round(run.raftX)} / 5000`);
  const moving=run.player.moving||run.player.climbing;
  const canDrive=canPlay&&run.hasOar&&run.rowingSpeed>0&&game.phase==='ready'&&input.mode!=='charging'&&!moving&&!run.placement&&run.salvage.phase==='idle';
  $('#sail-left').disabled=!canDrive||run.direction===-1;
  $('#sail-right').disabled=!canDrive||run.direction===1;
  $('#sail-stop').disabled=!canPlay||run.direction===0;
  const canClimb=canPlay&&!run.fishing&&!run.direction&&!moving&&run.salvage.phase==='idle';
  write('floor-status',`第 ${run.player.floor+1} 层 / 共 ${run.deck+1} 层`);
  $('#floor-up').disabled=!canClimb||run.player.floor>=run.deck;
  $('#floor-down').disabled=!canClimb||run.player.floor===0;
  $('#restart').hidden=!survival.failed;
}
function point(event){
  const {left,top,right,bottom,width,height}=canvas.getBoundingClientRect();
  return {
    x:run.view.left+(event.clientX-left)*WORLD.width/width,
    y:(event.clientY-top)*WORLD.height/height,
    inside:event.clientX>=left&&event.clientX<=right&&event.clientY>=top&&event.clientY<=bottom
  };
}
function slotAt({x,y,inside}){
  if(!inside)return null;
  return run.slots.find(slot=>{
    const bounds=slotBounds(run,slot,lastVisualTime);
    const top=slot.building?bounds.top:bounds.top+15;
    return x>=bounds.left&&x<=bounds.right&&y>=top&&y<=bounds.bottom;
  })??null;
}
function primaryPointer(event){return event.pointerType==='touch'||event.button===0;}
canvas.addEventListener('pointerdown',event=>{
  if(!started||survival.failed||!primaryPointer(event))return;
  const p=point(event);
  if(!p.inside)return;
  if(run.salvage.phase==='aiming'){
    if(p.y>=WORLD.water){salvageTap={id:event.pointerId,x:event.clientX,y:event.clientY};canvas.setPointerCapture(event.pointerId);event.preventDefault();}
    return;
  }
  if(run.canFish){
    if(input.sceneDown(event.pointerId,event.pointerType,p.x,p.y,event.timeStamp)){
      canvas.setPointerCapture(event.pointerId);
      event.preventDefault();
    }
  } else if(!walkingTap&&!run.direction&&!run.player.moving&&!run.player.climbing){
    const slot=slotAt(p);
    if(!slot)return;
    walkingTap={id:event.pointerId,slot:slot.id,x:event.clientX,y:event.clientY};
    canvas.setPointerCapture(event.pointerId);
    event.preventDefault();
  }
  draw(event.timeStamp);sync(event.timeStamp);
});
function movedTooFar(event){
  return Math.hypot(event.clientX-walkingTap.x,event.clientY-walkingTap.y)>10;
}
canvas.addEventListener('pointermove',event=>{
  if(walkingTap?.id===event.pointerId&&movedTooFar(event))walkingTap=null;
  if(!run.canFish)return;
  const p=point(event);
  input.sceneMove(event.pointerId,event.pointerType,p.x,p.y);
});
canvas.addEventListener('pointerup',event=>{
  if(!started||survival.failed)return;
  const p=point(event);
  if(salvageTap?.id===event.pointerId){
    if(p.inside&&p.y>=WORLD.water&&Math.hypot(event.clientX-salvageTap.x,event.clientY-salvageTap.y)<=10&&!run.castSalvage(p.x))survival.message='位置超出打捞范围，请靠近设备选择水域。';
    salvageTap=null;sync(event.timeStamp);return;
  }
  if(walkingTap?.id===event.pointerId){
    const slot=slotAt(p);
    if(!movedTooFar(event)&&slot?.id===walkingTap.slot&&run.selectSlot(slot.id))closeItem();
    walkingTap=null;
  } else if(run.canFish){
    input.sceneUp(event.pointerId,event.pointerType,p.x,p.y,event.timeStamp,p.inside);
  }
  sync(event.timeStamp);
});
function cancelPointer(event){
  if(walkingTap?.id===event.pointerId)walkingTap=null;
  if(salvageTap?.id===event.pointerId)salvageTap=null;
  input.cancel(event.pointerId);
  sync();
}
canvas.addEventListener('pointercancel',cancelPointer);
canvas.addEventListener('lostpointercapture',cancelPointer);
const castButton=$('#cast');
document.addEventListener('contextmenu',event=>{
  if(event.target?.closest?.('button, canvas'))event.preventDefault();
});
castButton.addEventListener('pointerdown',event=>{
  if(!started||!run.canFish||!primaryPointer(event))return;
  if(input.startCharge(event.pointerId,event.timeStamp)){
    castButton.setPointerCapture(event.pointerId);
    event.preventDefault();
    draw(event.timeStamp);sync(event.timeStamp);
  }
});
castButton.addEventListener('pointerup',event=>{
  if(survival.failed)return;
  input.release(event.pointerId,event.timeStamp);sync(event.timeStamp);
});
castButton.addEventListener('pointercancel',cancelPointer);
castButton.addEventListener('lostpointercapture',cancelPointer);

function bindClick(element,action){
  element.addEventListener('click',()=>{
    if(element.disabled)return;
    action();sync();
  });
}
for(const button of itemButtons)bindClick(button,()=>{
  closeItem();
  run.closeBuilding();
  selectedItem=button.dataset.item;
});
bindClick($('#item-primary'),()=>{
  const kind=selectedItem;
  if(materials.includes(kind)){
    if(!confirmDiscard){confirmDiscard=true;return;}
    if(run.discard(kind))closeItem();
  } else if(foodAndWater.includes(kind)){
    if(survival.consume(kind))closeItem();
  } else if(kind==='rod'){
    if(run.beginFishing()){notice=null;closeItem();}
  } else if(buildingKinds.includes(kind)&&run.beginPlacement(kind)){
    closeItem();
  }
});
for(const button of buildingButtons)bindClick(button,()=>{
  const action=button.dataset.buildingAction;
  if(run.useBuilding(run.activeSlot,action)&&action==='aimSalvage')run.closeBuilding();
});
const actions={
  'bench-shortcut':()=>{
    const bench=run.slots.find(slot=>slot.building?.kind==='workbench');
    if(bench&&run.resting&&!run.fishing&&run.activeSlot===null&&!selectedItem)run.selectSlot(bench.id);
  },
  'item-cancel':closeItem,
  'building-close':()=>run.closeBuilding(),
  'building-move':()=>run.moveBuilding(run.activeSlot),
  'cancel-placement':()=>run.cancelPlacement(),
  'cancel-salvage':()=>run.cancelSalvage(),
  'end-fishing':()=>run.endFishing(),
  sleep:()=>run.sleep(),
  'sail-left':()=>run.drive(-1),
  'sail-right':()=>run.drive(1),
  'sail-stop':()=>run.stop(),
  'floor-up':()=>run.changeFloor(run.player.floor+1),
  'floor-down':()=>run.changeFloor(run.player.floor-1)
};
for(const [id,action] of Object.entries(actions))bindClick($('#'+id),action);
function tryLandscape(){
  if(!globalThis.matchMedia?.('(pointer: coarse)').matches)return;
  const orientation=globalThis.screen?.orientation;
  if(typeof orientation?.lock!=='function')return;
  const root=document.documentElement;
  if(!document.fullscreenElement && typeof root?.requestFullscreen==='function'){
    try {
      Promise.resolve(root.requestFullscreen()).then(()=>orientation.lock('landscape')).catch(()=>{});
    } catch {}
  } else {
    try { Promise.resolve(orientation.lock('landscape')).catch(()=>{}); } catch {}
  }
}
bindClick($('#start'),()=>{
  if(started)return;
  tryLandscape();
  started=true;
  previous=null;
});
bindClick($('#restart'),()=>{reset();$('#start').focus();});
document.addEventListener('visibilitychange',()=>{
  previous=null;
  walkingTap=null;
  salvageTap=null;
  if(document.hidden&&input.pointer!==null)input.cancel(input.pointer);
});
function frame(time) {
  if(started&&previous!==null&&!document.hidden&&!survival.failed) {
    const casting=game.phase!=='ready', before=casting?{...game.counts}:null;
    run.update((time-previous)/1000);
    if(casting&&game.phase==='ready') {
      const caught=Object.keys(before).find(type=>game.counts[type]>before[type]);
      notice={text:caught?`收到${names[caught]} +1`:'这竿是空钩，试试改变角度或力度。',until:time+2400};
    }
  }
  previous=time;
  draw(time);sync(time);requestAnimationFrame(frame);
}
if(typeof ResizeObserver==='function') {
  new ResizeObserver(([entry])=>{
    const width=entry.contentRect.width;
    if(width<=0)return;
    const density=Math.min(globalThis.devicePixelRatio||1,2);
    const columns=Math.max(1,Math.min(100,Math.round(width*density/16)));
    if(canvas.width===columns*16)return;
    canvas.width=columns*16;
    canvas.height=columns*9;
    draw(lastVisualTime);
  }).observe(canvas);
}
sync();requestAnimationFrame(frame);
