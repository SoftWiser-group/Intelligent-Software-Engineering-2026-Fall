(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry,A=B.Art,P=C.art,TAU=Math.PI*2;
  function pack(ctx,p,t) {
    const x=p.pos.x,y=p.pos.y;A.glow(ctx,x,y,24,P.health,0.12);A.plate(ctx,x-10,y-10,20,20,'#0D2B2D',P.health,4);
    A.line(ctx,[[x-6,y],[x+6,y]],P.white,3);A.line(ctx,[[x,y-6],[x,y+6]],P.white,3);
    A.line(ctx,[[x-6,y+13],[x+6,y+13]],P.health+'70',1);
  }
  function rays(ctx,a,w,clarity) {
    const distance=a.definitionId==='bossFan'?180:140,angles=a.angles||[0],p=C.projectiles[a.projectileConfigId];
    if(angles.length>1&&!clarity) {
      const base=Math.atan2(a.direction.y,a.direction.x);ctx.beginPath();ctx.moveTo(a.origin.x,a.origin.y);ctx.arc(a.origin.x,a.origin.y,distance,base+angles[0],base+angles[angles.length-1]);ctx.closePath();ctx.fillStyle=P.danger+'08';ctx.fill();
    }
    for(const angle of angles) {
      const direction={x:a.direction.x*Math.cos(angle)-a.direction.y*Math.sin(angle),y:a.direction.x*Math.sin(angle)+a.direction.y*Math.cos(angle)};
      const end={x:a.origin.x+direction.x*distance,y:a.origin.y+direction.y*distance};let first=1;
      for(const wall of w.obstacles){const h=G.sweepAabb(a.origin,end,p.halfW,p.halfH,wall);if(h)first=Math.min(first,h.t);}
      for(const [axis,lo,hi]of [['x',p.halfW,960-p.halfW],['y',p.halfH,640-p.halfH]])if(end[axis]<lo||end[axis]>hi)first=Math.min(first,((end[axis]<lo?lo:hi)-a.origin[axis])/(end[axis]-a.origin[axis]));
      const points=[[a.origin.x,a.origin.y],[a.origin.x+direction.x*distance*first,a.origin.y+direction.y*distance*first]];
      ctx.setLineDash([4,7]);A.line(ctx,points,'#030711',clarity?2.5:3.5);A.line(ctx,points,P.danger,clarity?0.8:1);ctx.setLineDash([]);
    }
  }
  function warning(ctx,a,w,clarity=false) {
    if(a.canceled||a.resolved||a.phase==='DONE'||a.phase==='RECOVERY')return;
    const player=a.team==='player',owner=player?w.player:null;
    const origin=player?owner.pos:a.mode==='chargeCircle'?a.chargeGoal:a.origin;
    if(a.mode==='projectile'||a.mode==='spread'){if(!player)rays(ctx,a,w,clarity);return;}
    const color=player?P.player:P.danger,radius=a.radius,progress=G.clamp((w.tick-a.phaseStartedTick)/(a.phaseUntilTick-a.phaseStartedTick||1),0,1);
    if(a.mode==='chargeCircle'){A.line(ctx,[[a.origin.x,a.origin.y],[a.chargeGoal.x,a.chargeGoal.y]],'#0A0A19',3);A.line(ctx,[[a.origin.x,a.origin.y],[a.chargeGoal.x,a.chargeGoal.y]],P.elite+'A0',1);}
    if(a.mode==='sector') {
      const angle=Math.atan2(a.direction.y,a.direction.x);A.ring(ctx,origin.x,origin.y,radius,color+'55',1,angle-a.angle/2,angle+a.angle/2);return;
    }
    if(!clarity) {
      ctx.save();ctx.beginPath();ctx.arc(origin.x,origin.y,radius,0,TAU);ctx.clip();
      ctx.fillStyle=player?'#48F6FF09':`rgba(255,92,102,${0.045+progress*0.075})`;ctx.fillRect(origin.x-radius,origin.y-radius,radius*2,radius*2);
      if(!player)for(let k=-radius*2;k<radius*2;k+=12){A.line(ctx,[[origin.x-radius+k,origin.y-radius],[origin.x+radius+k,origin.y+radius]],P.danger+(progress>0.7?'45':'27'),1);}
      // The decorative circle may cross the core, but masked facets never suggest wall penetration.
      for(const wall of w.obstacles){ctx.fillStyle='#050817DD';ctx.fillRect(wall.x,wall.y,wall.width,wall.height);}
      ctx.restore();
    }
    A.ring(ctx,origin.x,origin.y,radius,'#030711',clarity?3:4);A.ring(ctx,origin.x,origin.y,radius,color,clarity?1:1.5);
    if(!clarity){A.ring(ctx,origin.x,origin.y,radius+4,color+'70',1,-Math.PI/2,-Math.PI/2+progress*TAU);A.line(ctx,[[origin.x-5,origin.y],[origin.x+5,origin.y]],color,1);A.line(ctx,[[origin.x,origin.y-5],[origin.x,origin.y+5]],color,1);}
  }
  function trails(ctx,w,options) {
    for(const [key,samples]of Object.entries(w.fx.trails)) {
      if(key.startsWith('a')) {
        samples.forEach((sample,i)=>{if(options.reduceMotion&&i%2)return;const age=(w.tick-sample.bornTick)/60;ctx.save();ctx.globalAlpha=Math.max(0,0.16*(1-age/0.2));
          ctx.translate(sample.pos.x,sample.pos.y);ctx.rotate(Math.atan2(sample.direction.y,sample.direction.x));
          A.polygon(ctx,[[-12,-6],[11,0],[-12,6]],null,sample.kind==='player'?P.player:P[sample.kind],1);ctx.restore();});
      } else if(samples.length>1) {
        const team=samples[0].team,color=team==='enemy'?P.danger:samples[0].halfW>5?P.blue:P.player;
        ctx.save();ctx.globalAlpha=team==='enemy'?0.23:0.42;A.line(ctx,samples.map(s=>[s.pos.x,s.pos.y]),color,team==='enemy'?1:2);ctx.restore();
      }
    }
  }
  function particles(ctx,w,options) {
    const list=w.fx.particles,limit=options.reduceMotion?C.fxBudgets.reducedParticles:C.fxBudgets.particles;
    let visible=0;
    for(const p of list) {
      if(visible>=limit)break;if(options.reduceMotion&&p.id%2===1)continue;visible++;
      ctx.save();ctx.globalAlpha=G.clamp(p.remaining/p.duration,0,1)*0.8;
      if(p.kind==='debris'){ctx.translate(p.x,p.y);ctx.rotate(p.phase+p.age*3);A.polygon(ctx,[[-p.size*2,-p.size],[p.size*2,0],[-p.size,p.size*2]],'#172440',p.color,0.8);}
      else A.line(ctx,[[p.x,p.y],[p.x-p.vx*0.028,p.y-p.vy*0.028]],p.color,p.size*0.6);
      ctx.restore();
    }
  }
  function health(ctx,e) {
    const width=e.kind==='boss'?48:36,x=e.pos.x-width/2,y=e.pos.y-e.halfH-13;
    ctx.fillStyle='#02050ED9';ctx.fillRect(x-1,y-1,width+2,6);ctx.fillStyle='#26304C';ctx.fillRect(x,y,width,4);ctx.fillStyle=P[e.kind];ctx.fillRect(x,y,width*e.hp/e.maxHp,4);
    if(e.variant==='elite'){A.line(ctx,[[x-3,y-2],[x-5,y+2],[x-3,y+6]],P.elite,1);A.line(ctx,[[x+width+3,y-2],[x+width+5,y+2],[x+width+3,y+6]],P.elite,1);A.label(ctx,'精英',e.pos.x,y-5,9,P.elite);}
  }
  function redEdges(ctx,w,options) {
    if(w.redFlashRemaining<=0)return;
    const alpha=(options.reduceMotion?0.12:C.timings.redAlpha)*w.redFlashRemaining/C.timings.redFlash;
    for(const [x,y,width,height,x1,y1,x2,y2]of [[0,0,960,48,0,0,0,48],[0,592,960,48,0,640,0,592],[0,48,48,544,0,0,48,0],[912,48,48,544,960,0,912,0]]){
      const g=ctx.createLinearGradient(x1,y1,x2,y2);g.addColorStop(0,`rgba(255,50,95,${alpha})`);g.addColorStop(1,'rgba(255,50,95,0)');ctx.fillStyle=g;ctx.fillRect(x,y,width,height);
    }
  }
  function effect(ctx,f,w) {
    ctx.save();
    if(['slash','pulse','explosion','impactRing'].includes(f.kind)) {
      ctx.beginPath();ctx.rect(-8,-8,976,656);for(const wall of w.obstacles)ctx.rect(wall.x,wall.y,wall.width,wall.height);ctx.clip('evenodd');
    }
    A.drawEffect(ctx,f,w);ctx.restore();
  }
  function draw(canvas,w,state,options={reduceMotion:false}) {
    const dpr=Math.min(window.devicePixelRatio||1,2);if(canvas.width!==960*dpr||canvas.height!==640*dpr){canvas.width=960*dpr;canvas.height=640*dpr;}
    const ctx=canvas.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.globalAlpha=1;ctx.fillStyle=P.background;ctx.fillRect(0,0,960,640);
    const offset=B.Effects.viewOffset(w,options);ctx.save();ctx.translate(offset.x,offset.y);A.drawArena(ctx,w,w?w.simTime:0,options);
    if(w) {
      w.pickups.forEach(p=>pack(ctx,p,w.simTime));trails(ctx,w,options);particles(ctx,w,options);
      w.effects.filter(f=>f.layer==='ground').forEach(f=>effect(ctx,f,w));
      w.attacks.filter(a=>a.team==='player').forEach(a=>warning(ctx,a,w));w.attacks.filter(a=>a.team==='enemy').forEach(a=>warning(ctx,a,w));
      [w.player,...w.enemies].filter(a=>a.hp>0).forEach(a=>A.drawActor(ctx,a,w,w.simTime));
      w.projectiles.filter(p=>p.team==='player').forEach(p=>A.drawProjectile(ctx,p,w));
      w.effects.filter(f=>f.layer==='front').forEach(f=>effect(ctx,f,w));
      w.projectiles.filter(p=>p.team==='enemy').forEach(p=>A.drawProjectile(ctx,p,w));
      w.enemies.filter(e=>e.hp>0).forEach(e=>health(ctx,e));w.effects.filter(f=>f.layer==='text').forEach(f=>A.drawEffect(ctx,f,w));
      if(w.player.hp>0)A.drawActor(ctx,w.player,w,w.simTime,true);
      w.projectiles.filter(p=>p.team==='enemy').forEach(p=>A.drawProjectile(ctx,p,w,true));w.attacks.filter(a=>a.team==='enemy').forEach(a=>warning(ctx,a,w,true));
    }
    ctx.restore();if(w)redEdges(ctx,w,options);
  }
  B.Renderer={draw};
})();
