export const WORLD = Object.freeze({width:1000,height:562.5,water:270,bed:540,startX:500,startY:240,gravity:310,sinkSpeed:125,reelSpeed:210,minSpeed:145,maxSpeed:300});
export const ROD = Object.freeze({offsetX:7,y:228,length:30,reelOffset:26});
export const HOOK_HALO = 1.25;
// Opaque sprite layers are also the exact collision silhouette.
export const SPRITES = Object.freeze({
  wood:[[-12,-3,24,6,'#75492f'],[-10,-4,20,4,'#bb8050'],[-8,-2,8,1,'#e4ac70']],
  plastic:[[-8,-4,16,7,'#d4eee1'],[-6,-5,12,2,'#f5f5d7'],[-5,-1,10,1,'#9acbc4']],
  fish:[[-7,-4,13,8,'#e9b45d'],[-5,-6,8,2,'#f6ce76'],[6,-2,4,4,'#df9051'],[10,-5,3,10,'#df9051'],[-5,-2,2,2,'#314e55']],
  metal:[[-10,-5,20,10,'#77828c'],[-7,-7,12,3,'#c0cbd0'],[-5,-2,9,2,'#9eaeb6']],
  chest:[[-10,-6,20,13,'#714b37'],[-8,-8,16,4,'#b77a49'],[-8,-2,16,7,'#af7545'],[-10,-1,20,2,'#e0b15c'],[-2,-2,4,5,'#f6d989']]
});
export const MAX_TIP_Y = WORLD.water + (WORLD.bed-WORLD.water)*.2;
export const INITIAL_OBJECTS = [
  {type:'wood',x:650,y:270,surface:true},{type:'wood',x:350,y:270,surface:true},
  {type:'plastic',x:760,y:270,surface:true},{type:'plastic',x:240,y:270,surface:true},
  {type:'fish',x:700,y:320,band:'near'},{type:'fish',x:300,y:320,band:'near'},
  {type:'fish',x:760,y:290,band:'shallow'},{type:'fish',x:240,y:298,band:'shallow'},
  {type:'chest',x:140,y:520},{type:'chest',x:860,y:520},{type:'plastic',x:180,y:520}
];
const PULLABLE=new Set(['wood','plastic','fish','chest']);
export const clampAngle=a=>Math.max(10,Math.min(90,a));
// A three-second triangle wave starts at 10% and reaches exactly 100%.
export function chargeAt(ms){const t=Math.max(0,ms)%3000/1500;return .1+.9*(t<=1?t:2-t);}
export function aimAt(x,y,raftX=WORLD.startX,offsetY=0){const dx=x-raftX;return {direction:dx<0?-1:1,angle:clampAngle(Math.atan2(WORLD.startY+offsetY-y,Math.abs(dx))*180/Math.PI)};}
export function rodTip(direction,angle,raftX=WORLD.startX,offsetY=0){const a=angle*Math.PI/180;return {x:raftX+direction*(ROD.offsetX+Math.cos(a)*ROD.length),y:ROD.y+offsetY-Math.sin(a)*ROD.length};}
export function launchSnapshot(direction, angle, power, raftX=WORLD.startX, offsetY=0) {
  direction=direction<0?-1:1; angle=clampAngle(angle); power=Math.max(.1,Math.min(1,power));
  const a=angle*Math.PI/180, speed=WORLD.minSpeed+(WORLD.maxSpeed-WORLD.minSpeed)*(power-.1)/.9;
  const origin=rodTip(direction,angle,raftX,offsetY);
  const vx=direction*speed*Math.cos(a), vy=-speed*Math.sin(a);
  const duration=(-vy+Math.sqrt(vy*vy+2*WORLD.gravity*(WORLD.water-origin.y)))/WORLD.gravity;
  return Object.freeze({direction,angle,power,origin:Object.freeze(origin),vx,vy,duration});
}
export function flightPoint(launch,t) {
  t=Math.max(0,Math.min(launch.duration,t));
  return {x:launch.origin.x+launch.vx*t,y:t===launch.duration?WORLD.water:launch.origin.y+launch.vy*t+.5*WORLD.gravity*t*t};
}
export class InputController {
  constructor(game){this.game=game;this.mode='idle';this.pointer=null;this.direction=1;this.angle=40;}
  aim(x,y){if(this.game.phase==='ready'&&this.mode==='aiming')Object.assign(this,aimAt(x,y,this.game.raftX,this.game.rodOffsetY));}
  sceneDown(id,kind,x,y,time){
    if(this.game.phase!=='ready'||!this.game.canCast()||this.pointer!==null)return false;
    if(kind==='touch'){this.pointer=id;this.mode='aiming';this.aim(x,y);return true;}
    if(this.mode==='idle'){this.pointer=id;this.mode='selecting';return true;}
    if(this.mode==='aiming'){this.aim(x,y);return this.startCharge(id,time);}
    return false;
  }
  sceneMove(id,kind,x,y){if(this.game.phase!=='ready')return;if(kind==='touch'){if(this.pointer===id)this.aim(x,y);}else if(this.mode==='aiming'&&this.pointer===null)this.aim(x,y);}
  sceneUp(id,kind,x,y,time,inside=true){
    if(this.pointer!==id)return false;
    if(this.mode==='selecting'){this.pointer=null;this.mode=inside?'aiming':'idle';if(inside)this.aim(x,y);return false;}
    if(kind==='touch'&&this.mode==='aiming'){if(inside)this.aim(x,y);this.pointer=null;return false;}
    if(this.mode==='charging')return this.release(id,time);
    return false;
  }
  startCharge(id,time){if(this.game.phase!=='ready'||!this.game.canCast()||this.mode!=='aiming'||this.pointer!==null)return false;this.pointer=id;this.mode='charging';this.started=time;this.locked={direction:this.direction,angle:this.angle};this.presented=launchSnapshot(this.direction,this.angle,.1,this.game.raftX,this.game.rodOffsetY);return true;}
  release(id,time){if(this.mode!=='charging'||this.pointer!==id)return false;const launch=this.presented;this.pointer=null;this.mode='idle';return this.game.castSnapshot(launch);}
  cancel(id){if(this.pointer===id){this.pointer=null;this.mode=this.mode==='selecting'?'idle':'aiming';}}
  power(time){return this.mode==='charging'?chargeAt(time-this.started):.1;}
  present(time){if(this.mode==='charging')this.presented=launchSnapshot(this.locked.direction,this.locked.angle,this.power(time),this.game.raftX,this.game.rodOffsetY);else if(this.mode==='aiming')this.presented=launchSnapshot(this.direction,this.angle,.1,this.game.raftX,this.game.rodOffsetY);else this.presented=null;return this.presented;}
}
// Segment against a rectangle expanded by a circular hook-tip allowance.
export function sweepRoundedRect(a,b,x,y,w,h,r){
  const dx=b.x-a.x,dy=b.y-a.y;let best=Infinity;
  function box(l,t,right,bottom){let lo=0,hi=1;for(const [p,d,min,max] of [[a.x,dx,l,right],[a.y,dy,t,bottom]]){if(d===0){if(p<min||p>max)return;}else{let u=(min-p)/d,v=(max-p)/d;if(u>v)[u,v]=[v,u];lo=Math.max(lo,u);hi=Math.min(hi,v);if(lo>hi)return;}}best=Math.min(best,lo);}
  box(x-r,y,x+w+r,y+h);box(x,y-r,x+w,y+h+r);
  const len=dx*dx+dy*dy;
  for(const [cx,cy] of [[x,y],[x+w,y],[x,y+h],[x+w,y+h]]){const fx=a.x-cx,fy=a.y-cy,c=fx*fx+fy*fy-r*r;if(c<=0){best=0;continue;}if(!len)continue;const dot=fx*dx+fy*dy,disc=dot*dot-len*c;if(disc>=0){const t=(-dot-Math.sqrt(disc))/len;if(t>=0&&t<=1)best=Math.min(best,t);}}
  return best===Infinity?null:best;
}
export class FishingGame {
  constructor(objects=[]){this.objects=objects;this.raftX=WORLD.startX;this.rodOffsetY=0;this.canCast=()=>true;this.counts={wood:0,plastic:0,fish:0,chest:0};this.phase='ready';this.hook={x:WORLD.startX,y:WORLD.startY};this.caught=null;}
  cast(direction=1,angle=40,power=1){return this.castSnapshot(launchSnapshot(direction,angle,power,this.raftX,this.rodOffsetY));}
  castSnapshot(launch){
    if(this.phase!=='ready'||!this.canCast()||!launch)return false;
    this.launch=launch;this.castDirection=launch.direction;this.castAngle=launch.angle;this.castPower=launch.power;
    this.flightTime=0;this.reelX=this.raftX+launch.direction*ROD.reelOffset;this.reelY=WORLD.startY+this.rodOffsetY;this.hook={...launch.origin};this.caught=null;this.phase='flight';return true;
  }
  findHit(a,b,surface){
    let best=null;for(const object of this.objects){
      if(!PULLABLE.has(object.type)||object.pullable===false||object.caught||!!object.surface!==surface)continue;
      for(const [x,y,w,h] of SPRITES[object.type]){const t=sweepRoundedRect(a,b,object.x+x,object.y+y,w,h,HOOK_HALO);if(t!==null&&(!best||t<best.t))best={object,t};}
    }return best;
  }
  take(object){this.caught=object;object.caught=true;}
  update(dt){let remaining=Math.max(0,dt);while(remaining>1e-9&&this.phase!=='ready'){const step=Math.min(remaining,1/120);this.step(step);remaining-=step;}}
  step(dt){
    const h=this.hook;
    if(this.phase==='flight'){
      this.flightTime=Math.min(this.launch.duration,this.flightTime+dt);
      Object.assign(h,flightPoint(this.launch,this.flightTime));
      if(this.flightTime===this.launch.duration){const hit=this.findHit(h,h,true);if(hit){this.take(hit.object);this.phase='horizontal';}else this.phase='sink';}
    }else if(this.phase==='sink'){
      const next={x:h.x,y:Math.min(MAX_TIP_Y,h.y+WORLD.sinkSpeed*dt)},hit=this.findHit(h,next,false);
      if(hit){h.y+=(next.y-h.y)*hit.t;this.take(hit.object);this.phase='horizontal';}else{h.y=next.y;if(h.y>=MAX_TIP_Y)this.phase='horizontal';}
    }else if(this.phase==='horizontal'){
      const distance=this.reelX-h.x,next={x:h.x+Math.sign(distance)*Math.min(Math.abs(distance),WORLD.reelSpeed*dt),y:h.y};
      if(!this.caught){const underwater=this.findHit(h,next,false),surface=h.y===WORLD.water?this.findHit(h,next,true):null,hit=!underwater?surface:!surface||underwater.t<=surface.t?underwater:surface;if(hit)this.take(hit.object);}
      h.x=next.x;if(h.x===this.reelX)this.phase='vertical';
    }else if(this.phase==='vertical'){
      h.y=Math.max(this.reelY,h.y-WORLD.reelSpeed*dt);
      if(h.y===this.reelY){if(this.caught){const caught=this.caught;this.counts[caught.type]++;this.objects.splice(this.objects.indexOf(caught),1);this.caught=null;}this.phase='ready';}
    }
  }
}
