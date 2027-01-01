import {INITIAL_OBJECTS, SPRITES, FishingGame, InputController, WORLD, sweepRoundedRect, HOOK_HALO} from './game.js?v=0.9.1';
import {Survival} from './survival.js?v=0.9.1';

const START=2500;
export const SLOT_WIDTH=30, DECK_RISE=54;
const WALK_SPEED=75, CLIMB_SPEED=60;
const deckY=floor=>WORLD.startY-floor*DECK_RISE;
const workbenchActions={craftOar:'oar',craftFire:'fire',craftFilter:'filter',craftGenerator:'generator',craftSalvage:'salvage',craftDetector:'detector'};
export const HALF_DAY=90;
export const BUDGET_MIN=20, BUDGET_MAX=28;
export const RAFT_BUILD = {
  widen: {wood:3,plastic:0,max:3},
  deck: {wood:4,plastic:1,max:2}
};
const weatherCycle=['clear','cloudy','rain','clear','cloudy','clear'];
const anchors=[
  ...INITIAL_OBJECTS.map(o=>({...o,x:o.x+2000})),
  {type:'wood',x:START-207,y:270,surface:true},
  {type:'wood',x:START+207,y:270,surface:true},
  {type:'wood',x:1800,y:270,surface:true},
  {type:'plastic',x:3200,y:270,surface:true}
];
function extent(o) {
  const parts=SPRITES[o.type];
  return {left:o.x+Math.min(...parts.map(p=>p[0])),right:o.x+Math.max(...parts.map(p=>p[0]+p[2]))};
}
function separated(a,b) {return Math.abs(a.x-b.x)>=52||Math.abs(a.y-b.y)>=32;}

export class RaftRun {
  #route=[];
  #onArrival=null;

  constructor({random=Math.random}={}) {
    this.random=random;this.raftX=START;this.direction=0;
    this.seconds=0;this.period=1;this.widen=0;this.deck=0;
    this.slots=[];this.#updateSlots();this.survival=new Survival(this.slots);
    this.#slot('0:0').building={kind:'workbench',state:'idle',progress:0,duration:0};
    this.player={x:0,y:deckY(0),floor:0,facing:1,moving:false,climbing:false,interacting:false};
    this.placement=null;this.activeSlot=null;this.fishing=false;
    this.salvage={phase:'idle',slotId:null,origin:null,hook:null,target:null,caught:null};
    this.game=new FishingGame([]);
    this.game.raftX=this.raftX;this.game.canCast=()=>this.canFish;
    this.input=new InputController(this.game);this.credited={...this.game.counts};
    this.refreshed=new Set();this.nextId=1;this.refresh(1);
  }
  get view(){return {left:this.raftX-500,right:this.raftX+500};}
  get hasOar(){return this.survival.inventory.oar>0;}
  get canFish(){return this.fishing&&!this.survival.failed&&!this.direction&&!this.placement&&!this.#route.length;}
  get resting(){
    return !this.survival.failed&&!this.direction&&!this.placement&&!this.#route.length&&
      this.game.phase==='ready'&&this.input.pointer===null&&this.salvage.phase==='idle';
  }
  get position(){return this.raftX;}
  get isNight(){return this.period%2===0;}
  get day(){return Math.ceil(this.period/2);}
  get daylightProgress(){return (this.seconds-(this.period-1)*HALF_DAY)/HALF_DAY;}
  get weather(){return weatherCycle[(this.period-1)%weatherCycle.length];}
  get activity(){return this.direction?'rowing':this.salvage.phase!=='idle'||this.game.phase!=='ready'||this.input.mode==='charging'?'fishing':'rest';}
  get width(){return SLOT_WIDTH*(3+2*this.widen);}
  get rowingSpeed(){return this.speedFor(this.widen,this.deck);}
  speedFor(widen,deck){return Math.max(0,Math.round(150*(1-.15*widen-.30*deck)));}
  #updateSlots(){
    const existing=new Map(this.slots.map(slot=>[slot.id,slot]));
    this.slots.length=0;
    for(let floor=0;floor<=this.deck;floor++){
      const edge=1+this.widen-floor;
      for(let column=edge===0?0:-edge;column<=edge;column++){
        const id=`${floor}:${column}`;
        this.slots.push(existing.get(id)??{id,floor,column,x:column*SLOT_WIDTH,y:deckY(floor),building:null});
      }
    }
  }
  #slot(id){return this.slots.find(slot=>slot.id===id);}
  #activeBuilding(id=this.activeSlot){
    if(!this.resting||this.fishing||!id||id!==this.activeSlot)return null;
    const slot=this.#slot(id);
    if(slot?.floor!==this.player.floor||slot.x!==this.player.x)return null;
    return slot.building;
  }
  #clearInput(){
    this.input.mode='idle';this.input.pointer=null;this.input.presented=null;
  }
  beginFishing(){
    if(this.fishing||!this.resting||!this.survival.inventory.rod)return false;
    this.closeBuilding();
    this.fishing=true;
    this.#syncRod();
    return true;
  }
  endFishing(){
    if(!this.fishing||this.game.phase!=='ready'||this.input.mode==='charging')return false;
    this.fishing=false;
    this.#clearInput();
    return true;
  }
  #syncRod(){
    this.game.raftX=this.raftX+this.player.x;
    this.game.rodOffsetY=this.player.y-WORLD.startY;
  }
  beginPlacement(kind){
    if(!this.resting||this.fishing)return false;
    const building=this.survival.takeBuilding(kind);
    if(!building)return false;
    this.closeBuilding();
    this.placement=building;
    this.survival.message='点木筏空格放置建筑。';
    return true;
  }
  cancelPlacement(){
    if(!this.placement||this.survival.failed)return false;
    this.survival.storeBuilding(this.placement);
    this.placement=null;
    this.survival.message='建筑已放回背包。';
    return true;
  }
  selectSlot(id){
    const slot=this.#slot(id);
    if(!slot||this.survival.failed||this.fishing||this.direction||this.#route.length||this.salvage.phase!=='idle')return false;
    if(this.placement&&slot.building){
      this.survival.message='该格已有建筑，请选择空格。';
      return false;
    }
    const placement=this.placement;
    this.#navigate(slot.floor,slot.x,()=>{
      if(placement&&this.placement===placement&&!slot.building){
        slot.building=placement;
        this.placement=null;
        this.survival.message='建筑已放置。';
      } else if(!placement&&slot.building){
        this.activeSlot=slot.id;
        this.player.interacting=true;
      }
    });
    return true;
  }
  closeBuilding(){
    this.activeSlot=null;
    this.player.interacting=false;
  }
  moveBuilding(id=this.activeSlot){
    const building=this.#activeBuilding(id);
    if(!building)return false;
    this.survival.disablePower(building);
    this.#slot(id).building=null;
    this.closeBuilding();
    this.placement=building;
    this.survival.message='点空格重新放置，或取消以放回背包。';
    return true;
  }
  useBuilding(id,action){
    const building=this.#activeBuilding(id);
    if(!building)return false;
    if(building.kind==='salvage'&&action==='aimSalvage'){
      const slot=this.#slot(id),origin={x:this.raftX+slot.x,y:slot.y};
      Object.assign(this.salvage,{phase:'aiming',slotId:id,origin,hook:{...origin},target:{x:origin.x,y:WORLD.bed},caught:null});
      return true;
    }
    if(action==='toggleGenerator'||action==='toggleDetector'){
      const result=this.survival.togglePower(this.#slot(id),action==='toggleGenerator'?'generator':'detector');
      this.survival.message=result.message;return result.ok;
    }
    if(building.kind!=='workbench')return this.survival.useBuilding(building,action);
    if(Object.hasOwn(workbenchActions,action))return this.survival.craft(workbenchActions[action], building);
    if(action==='widen'||action==='deck')return this.build(action);
    if(action==='removeDeck')return this.removeDeck();
    return false;
  }
  castSalvage(worldX){
    const s=this.salvage;
    if(s.phase!=='aiming'||!Number.isFinite(worldX)||worldX<0||worldX>WORLD.width*5||Math.abs(worldX-s.origin.x)>340)return false;
    s.target={x:worldX,y:WORLD.bed};s.phase='lowering';return true;
  }
  cancelSalvage(){
    if(this.salvage.phase!=='aiming')return false;
    this.salvage.phase='idle';return true;
  }
  #advanceSalvage(dt){
    const s=this.salvage;if(s.phase!=='lowering'&&s.phase!=='reeling')return;
    const destination=s.phase==='lowering'?s.target:s.origin;
    const dx=destination.x-s.hook.x,dy=destination.y-s.hook.y,distance=Math.hypot(dx,dy);
    const ratio=distance?Math.min(1,180*dt/distance):1;
    const next={x:s.hook.x+dx*ratio,y:s.hook.y+dy*ratio};
    if(s.phase==='lowering'){
      let best=null;
      for(const object of this.game.objects){
        if(object.caught||object.y<500||!['metal','plastic','chest'].includes(object.type))continue;
        for(const [x,y,w,h] of SPRITES[object.type]){
          const t=sweepRoundedRect(s.hook,next,object.x+x,object.y+y,w,h,HOOK_HALO);
          if(t!==null&&(!best||t<best.t))best={object,t};
        }
      }
      if(best){
        s.hook.x+=(next.x-s.hook.x)*best.t;s.hook.y+=(next.y-s.hook.y)*best.t;
        s.caught=best.object;s.caught.caught=true;s.phase='reeling';return;
      }
    }
    Object.assign(s.hook,next);
    if(ratio===1){
      if(s.phase==='lowering')s.phase='reeling';
      else {
        if(s.caught){
          const index=this.game.objects.indexOf(s.caught);
          if(index>=0){this.game.objects.splice(index,1);this.survival.inventory[s.caught.type]++;}
        }
        s.caught=null;s.phase='idle';
      }
    }
  }
  craftOar(){
    return this.useBuilding(this.activeSlot,'craftOar');
  }
  discard(kind){return this.salvage.phase==='idle'&&this.survival.discard(kind);}
  changeFloor(floor){
    if(this.survival.failed||this.fishing||this.direction||this.#route.length||this.salvage.phase!=='idle'||
       !Number.isInteger(floor)||floor<0||floor>this.deck||floor===this.player.floor)return false;
    this.#navigate(floor);
    return true;
  }
  #navigate(floor,x,onArrival=null){
    this.closeBuilding();
    let {x:position,floor:level}=this.player;
    while(level!==floor){
      const next=level+Math.sign(floor-level);
      const ladder=this.slots.find(slot=>slot.floor===Math.max(level,next)).x-10;
      if(position!==ladder)this.#route.push({x:ladder});
      this.#route.push({floor:next});
      position=ladder;
      level=next;
    }
    if(x!==undefined&&position!==x)this.#route.push({x});
    this.#onArrival=onArrival;
    this.#advancePlayer(0);
  }
  #advancePlayer(seconds){
    const p=this.player;
    while(this.#route.length){
      const step=this.#route[0];
      const climbing=step.floor!==undefined;
      const axis=climbing?'y':'x';
      const destination=climbing?deckY(step.floor):step.x;
      const distance=destination-p[axis], speed=climbing?CLIMB_SPEED:WALK_SPEED;
      p.moving=!climbing;p.climbing=climbing;
      if(!climbing)p.facing=Math.sign(distance)||p.facing;
      const needed=Math.abs(distance)/speed;
      if(needed>seconds){
        p[axis]+=Math.sign(distance)*speed*seconds;
        return;
      }
      p[axis]=destination;
      if(climbing)p.floor=step.floor;
      this.#route.shift();
      seconds-=needed;
    }
    p.moving=false;p.climbing=false;
    const onArrival=this.#onArrival;
    this.#onArrival=null;
    onArrival?.();
  }
  canBuild(part){
    const recipe=Object.hasOwn(RAFT_BUILD,part)&&RAFT_BUILD[part], inventory=this.survival.inventory;
    return !!recipe&&this.#activeBuilding()?.kind==='workbench'&&this[part]<recipe.max&&
      (part!=='deck'||this.widen>0)&&inventory.wood>=recipe.wood&&inventory.plastic>=recipe.plastic;
  }
  build(part){
    if(!this.canBuild(part))return false;
    const recipe=RAFT_BUILD[part];
    this.survival.inventory.wood-=recipe.wood;
    this.survival.inventory.plastic-=recipe.plastic;
    this[part]++;
    this.#updateSlots();
    const structure=part==='widen'?'木筏已加宽。':'上层甲板已搭好。';
    this.survival.message=structure+(this.rowingSpeed?'':'目前的木筏太重，船桨已经划不动。');
    return true;
  }
  removeDeck(){
    if(this.#activeBuilding()?.kind!=='workbench'||!this.deck)return false;
    if(this.slots.some(slot=>slot.floor===this.deck&&slot.building)){
      this.survival.message='拆除前请清空顶层建筑。';
      return false;
    }
    this.deck--;
    this.#updateSlots();
    this.survival.inventory.wood+=2;
    this.survival.message=`已拆除一层甲板，回收 2 块木板。当前桨速 ${this.rowingSpeed}。`;
    return true;
  }
  sleep(){
    if(!this.resting||!this.survival.sleep(HALF_DAY))return false;
    this.#clearInput();
    this.advanceClock(HALF_DAY);
    return true;
  }
  drive(direction){
    if(this.survival.failed||this.salvage.phase!=='idle')return false;
    if(!this.hasOar){this.survival.message='需要先在工作台制作船桨。';return false;}
    if(!this.rowingSpeed){this.survival.message='木筏太重，船桨已经划不动。';return false;}
    if((direction!==-1&&direction!==1)||this.game.phase!=='ready'||this.input.mode==='charging') {
      this.survival.message='收回鱼钩并结束蓄力后才能划船。';return false;
    }
    if(this.#route.length||this.placement){
      this.survival.message='走到目的地并结束放置后才能划船。';return false;
    }
    this.fishing=false;
    this.closeBuilding();
    this.#clearInput();
    this.direction=direction;return true;
  }
  stop(){this.direction=0;}
  sample(){const n=this.random();return Number.isFinite(n)?Math.max(0,Math.min(1-Number.EPSILON,n)):0;}
  refresh(period=this.period){
    const key=`1:${period}`;if(this.refreshed.has(key))return false;
    this.refreshed.add(key);this.dayBudget=BUDGET_MIN+Math.floor(this.sample()*(BUDGET_MAX-BUDGET_MIN+1));
    const objects=this.game.objects,view=this.view;
    let placed=0;
    if(period!==1){
      const outgoing=[];
      for(let i=objects.length-1;i>=0;i--){
        const o=objects[i],e=extent(o);
        if(o.caught)continue;
        if(e.right>=view.left&&e.left<=view.right)outgoing.push({...o});
        objects.splice(i,1);
      }
      this.resourceTransition={outgoing,startedAt:this.seconds};
      for(const offset of [-150,150,-210,210]){
        const o={type:'wood',x:this.raftX+offset,y:270,surface:true};
        if(o.x<140||o.x>4860||!objects.every(other=>separated(o,other)))continue;
        objects.push({...o,id:this.nextId++,appearedAt:this.seconds});
        if(++placed===2)break;
      }
    } else for(const o of anchors){objects.push({...o,id:this.nextId++});placed++;}
    const reservedWood=period===1?0:placed;
    let reservedPlastic=0;
    if(period!==1){
      for(const offset of [-270,270,-330,330]){
        const o={type:'plastic',x:this.raftX+offset,y:270,surface:true};
        if(o.x<140||o.x>4860||!objects.every(other=>separated(o,other)))continue;
        objects.push({...o,id:this.nextId++,appearedAt:this.seconds});placed++;reservedPlastic++;
        if(reservedPlastic===2)break;
      }
    }
    for(const offset of [-120,120,-180,180]){
      const o={type:'metal',x:this.raftX+offset,y:535};
      if(o.x<140||o.x>4860||!objects.every(other=>separated(o,other)))continue;
      objects.push({...o,id:this.nextId++,...(period!==1?{appearedAt:this.seconds}:{})});placed++;
      if(objects.filter(item=>item.type==='metal'&&!item.caught&&Math.abs(item.x-this.raftX)<=180).length===2)break;
    }
    const slots=[];
    for(let x=140;x<=4860;x+=60)for(const [type,y,surface,band] of [
      ['wood',270,true],['plastic',270,true],['fish',290,false,'shallow'],
      ['fish',320,false,'near'],['plastic',520,false],['chest',520,false]
    ])slots.push({type,x,y,...(surface?{surface:true}:{}),...(band?{band}:{})});
    for(let i=slots.length-1;i>0;i--){const j=Math.floor(this.sample()*(i+1));[slots[i],slots[j]]=[slots[j],slots[i]];}
    const place=o=>{
      const e=extent(o);
      if(!(e.right<view.left||e.left>view.right)||!objects.every(other=>separated(o,other)))return false;
      objects.push({...o,id:this.nextId++,...(period!==1?{appearedAt:this.seconds}:{})}); placed++;
      return true;
    };
    const remaining=this.dayBudget-(period===1?anchors.length:0);
    const quotas=[['wood',Math.ceil(remaining*.55)],['plastic',Math.floor(remaining*.20)],['fish',Math.floor(remaining*.15)]];
    for(const [type,quota] of quotas){
      let count=type==='wood'?reservedWood:type==='plastic'?reservedPlastic:0;
      for(const o of slots){
        if(count>=quota||placed>=this.dayBudget)break;
        if(o.type===type&&(type!=='plastic'||o.surface)&&place(o))count++;
      }
    }
    for(const o of slots){
      if(placed>=this.dayBudget)break;
      place(o);
    }
    return true;
  }
  advanceClock(seconds){
    this.seconds+=seconds;
    while(this.seconds>=this.period*HALF_DAY-1e-8){
      this.seconds=Math.max(this.seconds,this.period*HALF_DAY);
      this.period++;
      this.refresh();
    }
  }
  update(dt){
    if(!Number.isFinite(dt)||dt<=0||this.survival.failed)return;
    let remaining=dt;
    while(remaining>1e-9&&!this.survival.failed){
      const step=Math.min(remaining,.05,this.period*HALF_DAY-this.seconds);
      this.survival.update(step,this.activity);
      this.game.update(step);
      this.#advanceSalvage(step);
      this.raftX=Math.max(500,Math.min(4500,this.raftX+this.direction*this.rowingSpeed*step));
      if(!this.survival.failed)this.#advancePlayer(step);
      this.#syncRod();
      if((this.raftX===500&&this.direction<0)||(this.raftX===4500&&this.direction>0))this.stop();
      for(const key of Object.keys(this.credited)){
        const delta=this.game.counts[key]-this.credited[key];
        if(delta){this.survival.inventory[key]+=delta;this.credited[key]=this.game.counts[key];}
      }
      remaining-=step;
      this.advanceClock(step);
    }
    if(this.survival.failed)this.stop();
  }
}
