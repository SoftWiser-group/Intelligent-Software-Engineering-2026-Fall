(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry;
  const secondsTicks=s=>Math.ceil(s/C.timings.STEP-1e-9);
  function random(w) {w.fxRngState=(Math.imul(1664525,w.fxRngState)+1013904223)>>>0;return w.fxRngState/4294967296;}
  function record(w,kind,data,duration,layer='ground',priority=1) {
    const effect={id:w.fx.nextId++,kind,bornTick:w.tick,age:0,remaining:secondsTicks(duration)*C.timings.STEP,
      duration:secondsTicks(duration)*C.timings.STEP,layer,priority,...data};
    w.effects.push(effect);return effect;
  }
  function particles(w,origin,count,color,speed=80,life=0.3,kind='spark') {
    // Draw all requested random samples before applying the budget: quality cannot alter any stream.
    const batch=[];
    for(let i=0;i<count;i++) {
      const angle=random(w)*Math.PI*2,v=speed*(0.25+random(w)*0.75),size=1+random(w)*2;
      const duration=life*(0.65+random(w)*0.35),phase=random(w)*Math.PI*2;
      batch.push({id:w.fx.nextId++,kind,bornTick:w.tick,age:0,remaining:duration,duration,
        x:origin.x,y:origin.y,vx:Math.cos(angle)*v,vy:Math.sin(angle)*v,size,phase,color,priority:kind==='debris'?2:1});
    }
    const candidates=w.fx.particles.concat(batch).sort((a,b)=>b.priority-a.priority||b.bornTick-a.bornTick||b.id-a.id);
    w.fx.particles=candidates.slice(0,w.fx.particleLimit);
    const retained=new Set(w.fx.particles.map(p=>p.id));
    return batch.filter(p=>retained.has(p.id));
  }
  function shake(w,amplitude,duration) {
    const ticks=secondsTicks(duration),old=w.fx.shake;
    const remaining=old?Math.max(0,old.startedTick+old.durationTicks-w.tick-1):0;
    w.fx.shake={startedTick:w.tick+1,durationTicks:Math.max(ticks,remaining),amplitude:Math.min(4,Math.max(amplitude,remaining?old.amplitude:0))};
  }
  function viewOffset(w,options={}) {
    const s=w&&w.fx.shake;if(!s||options.reduceMotion||w.tick<s.startedTick)return {x:0,y:0};
    const age=w.tick-s.startedTick;if(age>=s.durationTicks)return {x:0,y:0};
    const a=s.amplitude*(1-age/s.durationTicks);
    let x=(Math.sin(age*2.4+0.7)*0.65+Math.sin(age*4.1+1.2)*0.35)*a;
    let y=(Math.sin(age*2.9+2.1)*0.65+Math.sin(age*4.7+0.4)*0.35)*a;
    const n=Math.hypot(x,y);if(n>s.amplitude){x*=s.amplitude/n;y*=s.amplitude/n;}
    return {x,y};
  }
  function emit(w,event) {
    const origin={...(event.origin||event.actor?.pos||w.player.pos)},color=event.color||C.art.player;
    switch(event.kind) {
      case 'damage': {
        const critical=!!event.critical,life=critical?0.8:C.timings.textLife;
        record(w,'damage',{origin:{x:origin.x,y:origin.y-(event.actor?.halfH||14)-10},amount:event.amount,critical},life,'text',10);
        const actor=event.actor;if(actor)w.fx.hits[actor.id]={tick:w.tick,critical,color:actor.team==='player'?C.art.white:color};
        particles(w,origin,critical?10:5,critical?C.art.elite:color,critical?130:85,0.22);
        if(critical)record(w,'critical',{origin},0.18,'front',5);
        if(actor?.team==='player')shake(w,3,0.16);
        break;
      }
      case 'death': {
        const a=event.actor,elite=a.variant==='elite',life=elite?0.7:0.55;
        const burst=record(w,'death',{origin,actorKind:a.kind,variant:a.variant,facing:{...a.facing},color},life,'ground',5);
        const count=a.kind==='boss'?24:elite?18:10;
        const fragments=particles(w,origin,count,color,elite?110:85,life,'debris');
        if(a.kind==='boss'||a.kind==='player') {
          burst.terminal=true;
          // Place fragments outside the broken core before the immediate terminal freeze.
          fragments.forEach(p=>{
            const n=Math.hypot(p.vx,p.vy)||1,offset=8+p.size*5;p.x+=p.vx/n*offset;p.y+=p.vy/n*offset;
          });
        }
        break;
      }
      case 'attack': {
        const a=event.attack;
        if(a.team==='player'&&a.definitionId==='meleeBasic')record(w,'slash',{origin,direction:{...a.direction},stage:a.stage,radius:a.radius,angle:a.angle},a.visualDuration,'front',5);
        else if(a.definitionId==='meleeSkill') {record(w,'pulse',{origin,radius:a.radius},0.35,'ground',4);particles(w,origin,20,C.art.player,220,0.35);}
        else if(a.definitionId==='rangedBasic'||a.definitionId==='enemyRangedBasic'||a.mode==='spread')record(w,'muzzle',{origin,direction:{...a.direction},color,enemy:a.team==='enemy'},0.08,'front',3);
        else if(a.mode==='circle'||a.mode==='castCircle'||a.mode==='chargeCircle') {record(w,'impactRing',{origin,radius:a.radius,color},a.visualDuration,'ground',3);particles(w,origin,12,color,150,0.3);}
        break;
      }
      case 'explosion':record(w,'explosion',{origin,radius:event.radius||72},0.45,'ground',5);particles(w,origin,28,C.art.blue,240,0.45);break;
      case 'dash':record(w,'dashStart',{origin,direction:{...event.direction}},0.18,'ground',2);break;
      case 'phase':record(w,'phase',{origin,radius:150},1,'ground',5);particles(w,origin,28,C.art.elite,130,0.8);shake(w,4,0.25);break;
      case 'wave':w.fx.banner={bornTick:w.tick,remaining:0.45};break;
      case 'hitShake':shake(w,event.amplitude,event.duration);break;
      default:break;
    }
  }
  function sampleMotion(w) {
    const actors=[w.player,...w.enemies];
    for(const a of actors) {
      const key='a'+a.id,old=w.fx.motion[a.id],distance=old?G.distance(old.pos,a.pos):0;
      w.fx.motion[a.id]={pos:{...a.pos},speed:distance/C.timings.STEP,tick:w.tick};
      if(w.tick%2===0&&distance>0.01) {
        const trail=w.fx.trails[key]||(w.fx.trails[key]=[]);
        trail.push({pos:{...a.pos},direction:{...a.facing},bornTick:w.tick,kind:a.kind,dash:a.kind==='player'&&a.dash.startedTick!==null});
        const limit=a.kind==='player'?C.fxBudgets.playerTrail:C.fxBudgets.enemyTrail;
        if(trail.length>limit)trail.splice(0,trail.length-limit);
      }
    }
    for(const p of w.projectiles) {
      const trail=w.fx.trails['p'+p.id]||(w.fx.trails['p'+p.id]=[]);
      trail.push({pos:{...p.pos},bornTick:w.tick,team:p.team,halfW:p.halfW});
      if(trail.length>C.fxBudgets.projectileTrail)trail.shift();
    }
    for(const key of Object.keys(w.fx.trails)) {
      w.fx.trails[key]=w.fx.trails[key].filter(t=>w.tick-t.bornTick<=12);
      if(!w.fx.trails[key].length)delete w.fx.trails[key];
    }
    const live=new Set(actors.map(a=>String(a.id)));
    for(const id of Object.keys(w.fx.motion))if(!live.has(id))delete w.fx.motion[id];
    for(const id of Object.keys(w.fx.hits))if(w.tick-w.fx.hits[id].tick>12)delete w.fx.hits[id];
  }
  function update(w,dt) {
    for(const f of w.effects)if(f.bornTick!==w.tick){f.age+=dt;f.remaining=Math.max(0,f.remaining-dt);}
    for(const p of w.fx.particles)if(p.bornTick!==w.tick){p.age+=dt;p.remaining-=dt;p.x+=p.vx*dt;p.y+=p.vy*dt;p.vx*=0.96;p.vy*=0.96;}
    w.effects=w.effects.filter(f=>f.remaining>1e-9);w.fx.particles=w.fx.particles.filter(p=>p.remaining>1e-9);
    // Large decorative effects are expendable; text, actual attacks and warning zones are never dropped.
    const large=w.effects.filter(f=>f.layer==='ground').sort((a,b)=>b.priority-a.priority||b.bornTick-a.bornTick);
    const keep=new Set(large.slice(0,C.fxBudgets.largeEffects).map(f=>f.id));
    w.effects=w.effects.filter(f=>f.layer!=='ground'||keep.has(f.id));
    if(w.fx.banner.bornTick!==w.tick)w.fx.banner.remaining=Math.max(0,w.fx.banner.remaining-dt);
    const boss=w.enemies.find(e=>e.kind==='boss'),theme=w.wave.phase==='BOSS'?(boss&&(boss.phase===2||boss.transitionUntilTick!==null)?2:1):0;
    if(w.fx.core.to!==theme){const c=w.fx.core,t=G.clamp((w.tick-c.changedTick)/36,0,1);c.from=c.from+(c.to-c.from)*t;c.to=theme;c.changedTick=w.tick;}
    sampleMotion(w);
  }
  B.Effects={emit,update,viewOffset,shake};
})();
