(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config;
  const colors={player:'#83e7cd',melee:'#f6ab76',ranged:'#b2a0f9',boss:'#fa7e99'};
  function rounded(ctx,x,y,w,h,r,fill,stroke) {
    ctx.beginPath();ctx.roundRect(x,y,w,h,r);if(fill){ctx.fillStyle=fill;ctx.fill();}if(stroke){ctx.strokeStyle=stroke;ctx.stroke();}
  }
  function text(ctx,str,x,y,size=12,color='#dce7ed',align='left') {
    ctx.font=`${size}px "Microsoft YaHei", sans-serif`;ctx.fillStyle=color;ctx.textAlign=align;ctx.fillText(str,x,y);
  }
  function background(ctx,obstacles) {
    ctx.fillStyle='#13212c';ctx.fillRect(0,0,C.map.width,C.map.height);
    ctx.strokeStyle='#20313d';ctx.lineWidth=1;ctx.beginPath();
    for(let x=0;x<=C.map.width;x+=C.map.cellSize){ctx.moveTo(x,0);ctx.lineTo(x,C.map.height);}
    for(let y=0;y<=C.map.height;y+=C.map.cellSize){ctx.moveTo(0,y);ctx.lineTo(C.map.width,y);}ctx.stroke();
    ctx.strokeStyle='#466372';ctx.strokeRect(5,5,950,630);
    for(const o of obstacles) {
      rounded(ctx,o.x+4,o.y+6,o.width,o.height,5,'#070e1766');
      rounded(ctx,o.x,o.y,o.width,o.height,4,'#2a3b48','#526675');
      rounded(ctx,o.x+9,o.y+9,o.width-18,o.height-18,2,'#233440','#354d5d');
      ctx.save();ctx.beginPath();ctx.rect(o.x+10,o.y+10,o.width-20,o.height-20);ctx.clip();
      ctx.strokeStyle='#304754';ctx.lineWidth=8;
      for(let y=o.y-150;y<o.y+o.height+150;y+=26){ctx.beginPath();ctx.moveTo(o.x,y);ctx.lineTo(o.x+o.width,y+160);ctx.stroke();}ctx.restore();
      text(ctx,'PRISM',o.x+o.width/2,o.y+o.height/2,15,'#788c9a','center');
      text(ctx,'中央掩体',o.x+o.width/2,o.y+o.height/2+22,10,'#627a89','center');
    }
  }
  function pack(ctx,p) {
    rounded(ctx,p.pos.x-10,p.pos.y-10,20,20,4,'#1d4a40','#83e7cd');
    ctx.fillStyle='#b7f4db';ctx.fillRect(p.pos.x-6,p.pos.y-2,12,4);ctx.fillRect(p.pos.x-2,p.pos.y-6,4,12);
  }
  function shape(ctx,a) {
    const {x,y}=a.pos,r=a.halfW,c=colors[a.kind];ctx.save();ctx.translate(x,y);
    ctx.fillStyle='#0005';ctx.beginPath();ctx.ellipse(2,r+3,r+3,5,0,0,Math.PI*2);ctx.fill();
    ctx.fillStyle=a.kind==='player'?'#315c59':a.kind==='melee'?'#704733':a.kind==='ranged'?'#443d66':'#6b3449';
    ctx.strokeStyle=c;ctx.lineWidth=2;ctx.beginPath();
    if(a.kind==='player') ctx.arc(0,0,r-1,0,Math.PI*2);
    else if(a.kind==='melee') {ctx.moveTo(0,-r);ctx.lineTo(r,0);ctx.lineTo(0,r);ctx.lineTo(-r,0);ctx.closePath();}
    else if(a.kind==='ranged') ctx.rect(-r+1,-r+1,2*r-2,2*r-2);
    else {for(let i=0;i<6;i++){const angle=i*Math.PI/3-Math.PI/2;ctx.lineTo(Math.cos(angle)*r,Math.sin(angle)*r);}ctx.closePath();}
    ctx.fill();ctx.stroke();
    if(a.kind==='boss') {ctx.fillStyle=c;ctx.beginPath();ctx.moveTo(-9,-5);ctx.lineTo(-6,4);ctx.lineTo(6,4);ctx.lineTo(9,-5);ctx.lineTo(0,0);ctx.closePath();ctx.fill();}
    else {ctx.fillStyle=c;ctx.beginPath();ctx.arc(0,0,3,0,Math.PI*2);ctx.fill();}
    ctx.strokeStyle=c;ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(a.facing.x*(r-4),a.facing.y*(r-4));ctx.lineTo(a.facing.x*(r+6),a.facing.y*(r+6));ctx.stroke();
    ctx.restore();
  }
  function bar(ctx,x,y,width,ratio,color) {
    rounded(ctx,x,y,width,4,2,'#09131d');rounded(ctx,x,y,width*Math.max(0,ratio),4,2,color);
  }
  function attack(ctx,a,ground) {
    const d=C.attacks[a.definitionId],warning=!a.resolved;
    if(a.canceled||ground!==(d.mode!=='sector')) return;
    const color=a.team==='enemy'?'#fa7e99':'#83e7cd';
    ctx.save();ctx.translate(a.origin.x,a.origin.y);ctx.strokeStyle=color;
    ctx.globalAlpha=warning?1:Math.max(0,a.visualRemaining/d.visualDuration);
    const angle=Math.atan2(a.direction.y,a.direction.x);ctx.beginPath();
    if(d.mode==='sector'){ctx.moveTo(0,0);ctx.arc(0,0,d.radius,angle-d.angle/2,angle+d.angle/2);ctx.closePath();}
    else ctx.arc(0,0,d.radius,0,Math.PI*2);
    ctx.fillStyle=color+'18';ctx.fill();ctx.lineWidth=warning?2:3;if(warning) ctx.setLineDash([7,5]);ctx.stroke();
    if(warning){ctx.setLineDash([]);ctx.beginPath();ctx.arc(0,0,d.radius*(1-a.windupRemaining/d.windup),0,Math.PI*2);ctx.stroke();text(ctx,'震击',0,6,13,color,'center');}
    ctx.restore();
  }
  function bullet(ctx,p) {
    const c=p.team==='enemy'?'#ffbc87':p.halfW>5?'#b8b0ff':'#a0f8e4';
    ctx.save();ctx.strokeStyle=c+'66';ctx.lineWidth=p.halfW;ctx.beginPath();ctx.moveTo(p.previousPos.x,p.previousPos.y);ctx.lineTo(p.pos.x,p.pos.y);ctx.stroke();
    rounded(ctx,p.pos.x-p.halfW,p.pos.y-p.halfH,p.halfW*2,p.halfH*2,p.team==='enemy'?0:3,c);ctx.restore();
  }
  function hud(ctx,w) {
    const p=w.player,v=w.wave;
    rounded(ctx,20,18,220,57,8,'#0b1622ed','#2c4352');
    text(ctx,'生命',33,39,11,'#92aaa9');text(ctx,`${Math.ceil(p.hp)} / ${p.maxHp}`,226,39,12,colors.player,'right');bar(ctx,33,53,193,p.hp/p.maxHp,colors.player);
    const stage=v.phase==='BOSS'||v.phase==='COMPLETE'?'Boss 战':v.phase==='INTERMISSION'?(v.waveNumber===3?'Boss 即将出现':'下一波')+' '+(Math.ceil(v.transitionRemaining*10)/10).toFixed(1)+'s':`第 ${v.waveNumber} / 3 波`;
    text(ctx,stage,480,37,16,'#e3edf2','center');text(ctx,`剩余敌人 ${w.enemies.filter(e=>e.hp>0).length}`,480,57,11,'#92a8b8','center');
    rounded(ctx,819,18,121,36,8,'#0b1622ed','#2c4352');text(ctx,'P  暂停 / 继续',879,41,12,'#bccbd4','center');
    const boss=w.enemies.find(e=>e.kind==='boss');
    if(boss){text(ctx,`围场守卫   ${Math.ceil(boss.hp)} / ${boss.maxHp}`,480,89,12,colors.boss,'center');bar(ctx,300,98,360,boss.hp/boss.maxHp,colors.boss);}
    const labels=[['Q','扇形斩','meleeBasic'],['E','单发弹','rangedBasic'],['R','全周斩','meleeSkill'],['F','能量弹','rangedSkill']];
    labels.forEach(([key,label,id],i)=>{
      const x=274+i*106,remaining=p.cooldowns[id],ready=remaining===0;
      rounded(ctx,x,580,96,43,6,'#0b1622ed',ready?'#47766d':'#344655');
      text(ctx,key,x+12,605,17,ready?colors.player:'#6b8090');text(ctx,label,x+36,596,10,'#c5d3dc');
      text(ctx,ready?'就绪':(Math.ceil(remaining*10)/10).toFixed(1)+'s',x+36,613,11,ready?'#83e7cd':'#8ca2b2');
    });
    text(ctx,`${Math.floor(w.simTime/60).toString().padStart(2,'0')}:${Math.floor(w.simTime%60).toString().padStart(2,'0')}`,27,615,12,'#6f8797');
  }
  function draw(canvas,w) {
    const dpr=Math.min(window.devicePixelRatio||1,2);
    if(canvas.width!==C.map.width*dpr || canvas.height!==C.map.height*dpr){canvas.width=C.map.width*dpr;canvas.height=C.map.height*dpr;}
    const ctx=canvas.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.globalAlpha=1;
    background(ctx,w?w.obstacles:C.map.obstacles);
    if(!w){text(ctx,'PRISM ARENA',480,530,36,'#2d4755','center');return;}
    w.pickups.forEach(p=>pack(ctx,p));w.attacks.forEach(a=>attack(ctx,a,true));
    [w.player,...w.enemies].filter(a=>a.hp>0).forEach(a=>shape(ctx,a));
    w.projectiles.forEach(p=>bullet(ctx,p));w.attacks.forEach(a=>attack(ctx,a,false));
    w.enemies.filter(e=>e.hp>0).forEach(e=>bar(ctx,e.pos.x-21,e.pos.y-e.halfH-12,42,e.hp/e.maxHp,colors[e.kind]));
    w.effects.forEach(f=>{
      if(f.kind!=='damage') return;
      ctx.save();ctx.globalAlpha=f.remaining/C.timings.textLife;
      text(ctx,String(Number(f.amount.toFixed(2))),f.origin.x,f.origin.y-(C.timings.textLife-f.remaining)*C.timings.textSpeed,17,'#fff0d4','center');ctx.restore();
    });
    hud(ctx,w);
    if(w.redFlashRemaining>0){ctx.fillStyle=`rgba(240,45,64,${C.timings.redAlpha*w.redFlashRemaining/C.timings.redFlash})`;ctx.fillRect(0,0,C.map.width,C.map.height);}
  }
  B.Renderer={draw};
})();
