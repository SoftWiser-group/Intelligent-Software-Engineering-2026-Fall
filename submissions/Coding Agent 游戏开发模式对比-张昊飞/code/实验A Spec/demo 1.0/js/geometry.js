(function () {
  'use strict';
  const B = window.BattleGame, C = B.Config;
  const clamp = (v,a,b) => Math.max(a,Math.min(b,v));
  const distance = (a,b) => Math.hypot(a.x-b.x,a.y-b.y);
  function unit(v, fallback = {x:1,y:0}) {
    const n = Math.hypot(v.x,v.y);
    return n ? {x:v.x/n,y:v.y/n} : {...fallback};
  }
  const boxOf = a => ({x:a.pos.x-a.halfW,y:a.pos.y-a.halfH,width:a.halfW*2,height:a.halfH*2});
  const overlap = (a,b) => a.x < b.x+b.width && a.x+a.width > b.x && a.y < b.y+b.height && a.y+a.height > b.y;
  function legal(actor,pos,obstacles=C.map.obstacles,bounds=C.map) {
    return pos.x>=actor.halfW && pos.x<=bounds.width-actor.halfW && pos.y>=actor.halfH && pos.y<=bounds.height-actor.halfH &&
      !obstacles.some(o=>overlap(boxOf({...actor,pos}),o));
  }
  // Open slab intersection for sight/movement: touching an edge is allowed.
  function entersInterior(p0,p1,box) {
    let lo=0, hi=1;
    for (const [axis,min,max] of [['x',box.x,box.x+box.width],['y',box.y,box.y+box.height]]) {
      const d=p1[axis]-p0[axis];
      if (d===0) { if (p0[axis]<=min || p0[axis]>=max) return false; }
      else { const a=(min-p0[axis])/d,b=(max-p0[axis])/d; lo=Math.max(lo,Math.min(a,b)); hi=Math.min(hi,Math.max(a,b)); }
    }
    return lo<hi && hi>0 && lo<1;
  }
  function hasLineOfSight(a,b,obstacles) { return !obstacles.some(o=>entersInterior(a,b,o)); }
  const expand = (box,hw,hh) => ({x:box.x-hw,y:box.y-hh,width:box.width+2*hw,height:box.height+2*hh});
  function safeSegment(actor,a,b,world) {
    return legal(actor,a,world.obstacles) && legal(actor,b,world.obstacles) &&
      !world.obstacles.some(o=>entersInterior(a,b,expand(o,actor.halfW,actor.halfH)));
  }
  function sweepAabb(p0,p1,hw,hh,box) {
    const e=expand(box,hw,hh); let lo=0,hi=1;
    for (const [axis,min,max] of [['x',e.x,e.x+e.width],['y',e.y,e.y+e.height]]) {
      const d=p1[axis]-p0[axis];
      if (d===0) { if(p0[axis]<min || p0[axis]>max) return null; }
      else { const a=(min-p0[axis])/d,b=(max-p0[axis])/d; lo=Math.max(lo,Math.min(a,b)); hi=Math.min(hi,Math.max(a,b)); }
    }
    return lo<=hi && hi>=0 && lo<=1 ? {t:lo,point:{x:p0.x+(p1.x-p0.x)*lo,y:p0.y+(p1.y-p0.y)*lo}} : null;
  }
  function moveAxis(actor,axis,delta,obstacles,bounds) {
    if (!delta) return;
    const other=axis==='x'?'y':'x',half=axis==='x'?actor.halfW:actor.halfH;
    const otherHalf=axis==='x'?actor.halfH:actor.halfW;
    let target=clamp(actor.pos[axis]+delta,half,(axis==='x'?bounds.width:bounds.height)-half);
    for(const o of obstacles) {
      const start=o[axis],end=start+(axis==='x'?o.width:o.height);
      const oStart=o[other],oEnd=oStart+(axis==='x'?o.height:o.width);
      if(actor.pos[other]+otherHalf<=oStart || actor.pos[other]-otherHalf>=oEnd) continue;
      if(delta>0 && actor.pos[axis]+half<=start && target+half>start) target=Math.min(target,start-half);
      if(delta<0 && actor.pos[axis]-half>=end && target-half<end) target=Math.max(target,end+half);
    }
    actor.pos[axis]=target;
  }
  function moveActor(actor,d,obstacles,bounds=C.map) {
    const start={...actor.pos},n=Math.ceil(Math.max(Math.abs(d.x),Math.abs(d.y))/C.timings.moveSubstep);
    for(let i=0;i<n;i++) { moveAxis(actor,'x',d.x/n,obstacles,bounds); moveAxis(actor,'y',d.y/n,obstacles,bounds); }
    const actual={x:actor.pos.x-start.x,y:actor.pos.y-start.y};
    return {actual,blocked:Math.abs(actual.x-d.x)>1e-9 || Math.abs(actual.y-d.y)>1e-9};
  }
  B.Geometry={clamp,distance,unit,boxOf,overlap,legal,hasLineOfSight,safeSegment,sweepAabb,moveActor};
})();
