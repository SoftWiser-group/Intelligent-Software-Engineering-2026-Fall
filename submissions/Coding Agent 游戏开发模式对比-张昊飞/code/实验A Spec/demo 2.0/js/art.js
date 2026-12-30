(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry,P=C.art,TAU=Math.PI*2;
  let floorCache=null;
  function polygon(ctx,points,fill,stroke,width=1) {
    ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();
    if(fill){ctx.fillStyle=fill;ctx.fill();}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke();}
  }
  function line(ctx,points,color,width=1) {
    ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
  }
  function ring(ctx,x,y,r,color,width=1,start=0,end=TAU) {ctx.beginPath();ctx.arc(x,y,r,start,end);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();}
  function label(ctx,text,x,y,size=12,color=P.white,align='center') {ctx.font=`${size}px "Microsoft YaHei",sans-serif`;ctx.textAlign=align;ctx.fillStyle=color;ctx.fillText(text,x,y);}
  function plate(ctx,x,y,w,h,fill,stroke,cut=5) {polygon(ctx,[[x+cut,y],[x+w-cut,y],[x+w,y+cut],[x+w,y+h-cut],[x+w-cut,y+h],[x+cut,y+h],[x,y+h-cut],[x,y+cut]],fill,stroke);}
  function glow(ctx,x,y,r,color,alpha=0.2) {
    const gradient=ctx.createRadialGradient(x,y,0,x,y,r);gradient.addColorStop(0,color+Math.round(alpha*255).toString(16).padStart(2,'0'));gradient.addColorStop(1,color+'00');ctx.fillStyle=gradient;ctx.fillRect(x-r,y-r,r*2,r*2);
  }
  function staticFloor() {
    if(floorCache)return floorCache;
    // The only full-size art cache is lazy: importing Art never touches Canvas in Node VM tests.
    floorCache=document.createElement('canvas');floorCache.width=960;floorCache.height=640;
    const ctx=floorCache.getContext('2d');ctx.fillStyle=P.background;ctx.fillRect(0,0,960,640);
    const wash=ctx.createRadialGradient(480,320,30,480,320,580);wash.addColorStop(0,'#10213A');wash.addColorStop(1,'#060C1C');ctx.fillStyle=wash;ctx.fillRect(0,0,960,640);
    for(let y=0;y<640;y+=160)for(let x=0;x<960;x+=160) {
      plate(ctx,x+3,y+3,154,154,'#0C1830','#172D46',12);
      line(ctx,[[x+18,y+7],[x+142,y+7]],'#213950');
      for(let i=0;i<4;i++)line(ctx,[[x+122+i*5,y+135],[x+122+i*5,y+146]],'#244057',2);
      ctx.fillStyle='#203A50';ctx.fillRect(x+14,y+138,3,3);ctx.fillRect(x+143,y+14,3,3);
    }
    ctx.strokeStyle='#19314E';ctx.globalAlpha=0.45;ctx.lineWidth=0.6;ctx.beginPath();
    for(let x=40;x<960;x+=40){ctx.moveTo(x,12);ctx.lineTo(x,628);}for(let y=40;y<640;y+=40){ctx.moveTo(12,y);ctx.lineTo(948,y);}ctx.stroke();ctx.globalAlpha=1;
    for(let i=0;i<480;i++){const x=(Math.imul(i,73)+19)%960,y=(Math.imul(i,151)+37)%640;ctx.fillStyle=i%3?'#24415613':'#9FD3E81C';ctx.fillRect(x,y,1,1);}
    for(const [sx,sy,fx,fy] of [[25,25,1,1],[935,25,-1,1],[25,615,1,-1],[935,615,-1,-1]]) {
      ctx.save();ctx.translate(sx,sy);ctx.scale(fx,fy);
      polygon(ctx,[[0,0],[95,0],[95,10],[20,10],[10,20],[10,70],[0,70]],'#152C43','#2D526B');
      for(let i=0;i<7;i++){ctx.fillStyle=i<3?'#428BFF50':'#245B7540';ctx.fillRect(25+i*8,3,4,3);}
      polygon(ctx,[[5,25],[12,32],[12,50],[5,43]],'#315267');ctx.restore();
    }
    line(ctx,[[12,80],[12,12],[180,12]],'#31516C',2);line(ctx,[[948,80],[948,12],[780,12]],'#31516C',2);
    line(ctx,[[12,560],[12,628],[180,628]],'#31516C',2);line(ctx,[[948,560],[948,628],[780,628]],'#31516C',2);
    ctx.strokeStyle='#214059';ctx.lineWidth=1;ctx.strokeRect(19,19,922,602);ctx.strokeStyle='#102638';ctx.strokeRect(23,23,914,594);
    for(let x=210;x<760;x+=20){ctx.fillStyle=x%40?'#28506C':'#315B76';ctx.fillRect(x,12,8,2);ctx.fillRect(x,626,8,2);}
    label(ctx,'P R I S M   //   C O N T A I N M E N T',480,30,10,'#43627C');
    label(ctx,'01  /  ENTRY',72,90,9,'#42627A');label(ctx,'REACTOR   P-09',480,615,10,'#43627C');
    const rails=[[[35,160],[320,160],[360,200]],[[925,160],[640,160],[600,200]],[[35,480],[320,480],[360,440]],[[925,480],[640,480],[600,440]],[[240,35],[240,100],[400,100],[400,175]],[[720,605],[720,540],[560,540],[560,465]]];
    for(const points of rails){line(ctx,points,'#071020',6);line(ctx,points,'#245B7555',2);for(const [x,y]of points)ring(ctx,x,y,3,'#31566D');}
    return floorCache;
  }
  function coreColor(w) {
    const state=w?.fx.core,level=state?state.from+(state.to-state.from)*G.clamp((w.tick-state.changedTick)/36,0,1):0;
    const colors=[[72,246,255],[255,63,147],[255,151,92]],i=Math.min(1,Math.floor(level)),a=colors[i],b=colors[i+1],t=level-i;
    return '#'+a.map((v,j)=>Math.round(v+(b[j]-v)*t).toString(16).padStart(2,'0')).join('');
  }
  function drawCore(ctx,w,t) {
    const color=coreColor(w),o=C.map.obstacles[0];
    glow(ctx,480,320,136,color,0.11);
    plate(ctx,400,206,164,240,'#030815','#030815',10);
    const metal=ctx.createLinearGradient(400,200,560,440);metal.addColorStop(0,'#36506A');metal.addColorStop(0.4,'#16273E');metal.addColorStop(1,'#34465C');
    plate(ctx,400,200,160,240,metal,'#69829A',8);plate(ctx,408,208,144,224,'#071025','#193C54',8);
    ctx.save();ctx.beginPath();ctx.rect(o.x+8,o.y+8,o.width-16,o.height-16);ctx.clip();
    for(const x of [416,544]){line(ctx,[[x,228],[x,402]],color+'35',2);for(let y=242;y<=394;y+=19)plate(ctx,x-4,y,8,10,'#173146',color+'70',2);}
    line(ctx,[[430,218],[440,231],[440,260],[451,271]],color+'90');line(ctx,[[530,422],[520,408],[520,382],[509,371]],color+'90');
    const column=ctx.createLinearGradient(460,0,500,0);column.addColorStop(0,color+'00');column.addColorStop(0.5,color+'26');column.addColorStop(1,color+'00');ctx.fillStyle=column;ctx.fillRect(460,211,40,218);
    ring(ctx,480,320,61,color+'38',1);ring(ctx,480,320,68,'#244E69',1,-Math.PI*0.9,Math.PI*0.55);
    ctx.save();ctx.translate(480,320);
    for(let i=0;i<6;i++) {
      const angle=t*TAU/6+i*TAU/6,x=Math.cos(angle)*58,y=Math.sin(angle)*75+Math.sin(t*TAU/3+i)*3;
      ctx.save();ctx.translate(x,y);ctx.rotate(angle);polygon(ctx,[[-9,0],[0,-5],[11,0],[0,5]],'#15364B',color+'90');line(ctx,[[-4,0],[5,0]],color,1.5);ctx.restore();
    }
    ctx.rotate(t*TAU/6);
    polygon(ctx,[[0,-48],[38,-5],[0,48],[-38,5]],'#0A1B38',color,2);
    polygon(ctx,[[0,-48],[0,0],[-38,5]],'#235B79',color+'60');polygon(ctx,[[0,-48],[38,-5],[0,0]],'#2C91AB',color+'A0');
    polygon(ctx,[[0,0],[38,-5],[0,48]],'#143051',color+'80');polygon(ctx,[[0,0],[0,48],[-38,5]],'#296D8C',color+'60');
    polygon(ctx,[[0,-29],[20,-2],[0,29],[-20,2]],color+'28',color+'90');
    line(ctx,[[0,-36],[0,34]],P.white+'A0',1);line(ctx,[[-25,3],[22,-3]],color,1);
    if(w&&w.fx.core.to===2)line(ctx,[[3,-34],[-7,-15],[5,-2],[-4,12],[3,32]],'#FFD166',2);
    ctx.restore();label(ctx,'PRISM / 09',480,407,10,color+'A0');ctx.restore();
    for(const [x,y,fx,fy] of [[400,200,1,1],[560,200,-1,1],[400,440,1,-1],[560,440,-1,-1]]) {
      ctx.save();ctx.translate(x,y);ctx.scale(fx,fy);polygon(ctx,[[0,8],[8,0],[38,0],[38,7],[14,7],[7,14],[7,43],[0,43]],'#3B5165','#8593A3');line(ctx,[[9,13],[9,31]],color,2);ctx.restore();
    }
    // Continuous collision outline stays crisp beneath all core decoration.
    ctx.strokeStyle='#7792A7';ctx.lineWidth=1;ctx.strokeRect(400.5,200.5,159,239);
  }
  function drawArena(ctx,w,t,options={}) {
    ctx.drawImage(staticFloor(),0,0);
    if(!options.reduceMotion)for(let i=0;i<6;i++) {
      const progress=(t/6+i/6)%1,x=i%2?925-285*progress:35+285*progress,y=i<2?160:i<4?480:i===4?100:540;
      line(ctx,[[x-8,y],[x,y]],'#48F6FF55',2);
    }
    const breath=0.06+0.06*Math.sin(t*TAU/3);ctx.fillStyle=`rgba(72,246,255,${breath})`;
    for(const [x,y]of [[30,292],[920,292],[442,35],[442,597]])ctx.fillRect(x,y,8,26);
    drawCore(ctx,w,t);
    if(w&&w.wave.phase==='INTERMISSION')for(let i=0;i<8;i++){const x=60+i*120;line(ctx,[[x,9],[x+26,9]],P.elite+'66',2);line(ctx,[[x,631],[x+26,631]],P.elite+'66',2);}
  }
  function drawActor(ctx,a,w,t,clarity=false) {
    const color=P[a.kind],elite=a.variant==='elite',angle=Math.atan2(a.facing.y,a.facing.x),motion=w.fx.motion[a.id]?.speed||0;
    const action=B.Combat.busy(w,a),progress=action?G.clamp((w.tick-action.phaseStartedTick)/(action.phaseUntilTick-action.phaseStartedTick||1),0,1):0;
    ctx.save();ctx.translate(a.pos.x,a.pos.y);
    if(clarity){if(a.kind==='player'){polygon(ctx,[[-4,0],[0,-5],[6,0],[0,5]],'#071020',P.player,1.5);polygon(ctx,[[0,-2],[3,0],[0,2],[-2,0]],P.white);ring(ctx,0,0,20,P.player+'A0',1.3,-0.9,0.9);ring(ctx,0,0,20,P.player+'A0',1.3,2.25,4.05);polygon(ctx,[[a.facing.x*20,a.facing.y*20],[a.facing.x*25-a.facing.y*3,a.facing.y*25+a.facing.x*3],[a.facing.x*25+a.facing.y*3,a.facing.y*25-a.facing.x*3]],P.white);}ctx.restore();return;}
    ctx.fillStyle='#01040CB0';ctx.beginPath();ctx.ellipse(1,13,a.halfW+4,7,0,0,TAU);ctx.fill();
    if(a.aiState==='RETURN'||a.aiState==='REST'){ring(ctx,0,0,21,P.health+'55',1);for(let i=0;i<3;i++){const y=12-((t*30+i*9)%28);line(ctx,[[-20+i*18,y],[-20+i*18,y-4]],P.health+'80');}}
    if(a.kind==='boss') {
      if(w.tick<a.introUntilTick){const intro=G.clamp(1-(a.introUntilTick-w.tick)/C.boss.introTicks,0,1);ring(ctx,0,0,48-intro*20,P.ranged+'75',1);for(let i=0;i<6;i++){ctx.save();ctx.rotate(i*TAU/6);line(ctx,[[28,-5],[40-intro*8,-5]],P.boss+'70',1);ctx.restore();}}
      const open=a.phase===2||a.transitionUntilTick!==null;
      const spread=a.phase===2?1:a.transitionUntilTick!==null?G.clamp(1-(a.transitionUntilTick-w.tick)/C.boss.transitionTicks,0,1):0;
      for(let i=0;i<3;i++){ctx.save();ctx.rotate(t*0.45+i*TAU/3);line(ctx,[[23,-10],[30+spread*4,-2],[28+spread*6,13],[21,17]],color+'85',1.5);polygon(ctx,[[26,-5],[30+spread*4,0],[26,5]],color+'25',color+'80');ctx.restore();}
      ctx.rotate(angle);for(let i=0;i<6;i++){const theta=i*TAU/6;ctx.save();ctx.rotate(theta);polygon(ctx,[[4,-5],[13,-9],[17,-4],[17,3],[10,8],[4,4]],'#42163F',color,1.5);line(ctx,[[9,-4],[14,-2]],open?P.elite:P.white,1);ctx.restore();}
      polygon(ctx,[[0,-10],[9,-4],[8,6],[0,11],[-9,4],[-8,-6]],open?'#FFB883':'#FF74B5','#030711',2);
      polygon(ctx,[[0,-6],[5,0],[0,6],[-5,0]],P.white);if(open)line(ctx,[[-12,-4],[-3,-1],[-6,4],[7,2],[13,8]],P.elite,1.5);
    } else {
      ctx.rotate(angle);
      const moving=Math.min(1,motion/200),cycle=Math.sin(t*18+a.id),windup=action?.phase==='WINDUP';
      if(a.kind==='player') {
        const wing=2+moving*3,thrust=2+moving*(6+cycle*2),dash=a.dash.startedTick!==null;
        line(ctx,[[-12,-6],[-12-thrust*(dash?2:1),-6]],P.player+'70',3);line(ctx,[[-12,6],[-12-thrust*(dash?2:1),6]],P.blue+'90',3);
        polygon(ctx,[[-12,-8],[-5,-13-wing],[5,-10],[1,-5]],'#27558A','#4CAAF0');polygon(ctx,[[-12,8],[-5,13+wing],[5,10],[1,5]],'#143D70','#4CAAF0');
        polygon(ctx,[[-13,-6],[-5,-11],[13,-3],[16,0],[6,9],[-10,10],[-14,3]],'#132B49','#020916',4);
        polygon(ctx,[[-13,-6],[-5,-11],[13,-3],[16,0],[6,9],[-10,10],[-14,3]],'#204A6A',P.player,1.5);
        polygon(ctx,[[-6,-8],[13,-2],[2,1],[-9,-1]],'#BCF2F5');polygon(ctx,[[2,1],[13,-2],[6,7],[-5,5]],'#477DB1');
        polygon(ctx,[[-5,-3],[3,-5],[7,0],[-1,4],[-6,1]],P.player,'#030B1D',1.5);line(ctx,[[-13,-6],[-7,-6]],P.white,2);
        if(action&&['meleeSkill','rangedSkill'].includes(action.definitionId)&&windup){ring(ctx,0,0,22+progress*8,P.player+'80',1.5,-1.2,1.2);ring(ctx,0,0,19+progress*8,P.blue+'A0',1,2,4.3);}
      } else if(a.kind==='melee') {
        polygon(ctx,[[-13,-10],[4,-13],[14,-5],[9,0],[14,6],[1,13],[-13,8],[-9,0]],'#4D2230','#030711',4);
        polygon(ctx,[[-13,-10],[4,-13],[14,-5],[9,0],[14,6],[1,13],[-13,8],[-9,0]],'#4D2230',color,1.5);
        polygon(ctx,[[-10,-6],[0,-10],[7,-5],[-2,-1]],'#AB583F');polygon(ctx,[[-10,6],[0,10],[7,5],[-2,1]],'#70394A');
        for(const sign of [-1,1]){const swing=windup?progress*3:cycle*moving*1.5;line(ctx,[[2,sign*10],[13,sign*(13-swing)],[18,sign*(8-swing)]],color,2.5);}
        polygon(ctx,[[-6,-3],[10,0],[-6,3]],P.melee);line(ctx,[[-5,0],[4,0]],P.white,1);
      } else {
        plate(ctx,-14,-13,28,26,'#241D4A','#030711',5);plate(ctx,-14,-13,28,26,'#241D4A',color,5);
        for(const [x,y]of [[-12,-15],[7,-15],[-12,11],[7,11]])polygon(ctx,[[x,y],[x+7,y],[x+8,y+4],[x,y+4]],'#4D457C',color+'90');
        polygon(ctx,[[-8,-8],[4,-10],[9,-5],[-1,0],[-9,-2]],'#635399');ring(ctx,-2,0,7,color+'90');ring(ctx,-2,0,3,P.white,1.5);
        const recoil=action?.phase==='RECOVERY'?3*(1-progress):0;plate(ctx,2-recoil,-3,14,6,'#695D9A',color,2);line(ctx,[[6-recoil,0],[15-recoil,0]],P.white,1.5);
        if(elite)for(const y of [-6,6])line(ctx,[[2,y],[13+(windup?progress*3:0),y]],P.elite,2);
      }
      if(elite) {
        for(const sign of [-1,1])polygon(ctx,[[-12,sign*12],[-6,sign*18],[1,sign*16],[0,sign*12]],'#8C6138',P.elite,1.5);
        for(let i=0;i<3;i++)line(ctx,[[-13-i*2,-6+i*6],[-19-i*2,-7+i*6]],P.elite+'A0',1);
        ring(ctx,0,0,23,P.elite+'85',1,-1,0.9);ring(ctx,0,0,23,P.elite+'85',1,2.1,3.9);
      }
    }
    const bornAge=w.tick-a.bornTick;
    if(bornAge>=0&&bornAge<27){const y=-14+28*bornAge/27;line(ctx,[[-13,y],[13,y]],color+'A0',1.2);}
    const hit=w.fx.hits[a.id],age=hit?(w.tick-hit.tick)/60:99;
    if(age<0.07){polygon(ctx,[[-10,-7],[7,-10],[13,0],[1,10],[-12,4]],'#EAFDFFB0');}
    if(age<0.1)line(ctx,[[-10,-7],[-3,1],[5,-3],[10,8]],'#FF5C66',1);
    ctx.restore();
    if(a.kind==='player'&&a.dash.startedTick!==null){const protectedNow=B.Combat.immune(w);for(let i=0;i<4;i++)ring(ctx,a.pos.x,a.pos.y,23,protectedNow?P.white:P.player,1.5,i*TAU/4,i*TAU/4+0.8);}
  }
  function drawProjectile(ctx,p,w,clarity=false) {
    const spent=p.groupId&&w.enemyGroups[p.groupId]?.playerContactConsumed,color=p.team==='enemy'?P.danger:p.halfW>5?P.blue:P.player;
    ctx.save();ctx.translate(p.pos.x,p.pos.y);ctx.rotate(Math.atan2(p.direction.y,p.direction.x));
    if(p.team==='enemy') {
      const r=p.halfW;polygon(ctx,[[-r-1,-r],[r,0],[-r-1,r],[-r-3,0]],spent?'#2D1526':'#110915',spent?'#773A4D':color,clarity?1.5:2);
      if(!spent)polygon(ctx,[[-r+1,-2],[r-1,0],[-r+1,2]],P.bulletCore);
    } else if(!clarity) {
      polygon(ctx,[[-10,-p.halfH/2],[4,-p.halfH],[p.halfW+3,0],[4,p.halfH],[-10,p.halfH/2]],'#061228',color,1.5);
      line(ctx,[[-7,0],[p.halfW+2,0]],P.white,p.halfW>5?3:2);
      if(p.halfW>5){line(ctx,[[-18,-5],[-9,2],[0,-4]],P.player+'A0',1);line(ctx,[[-18,5],[-9,-2],[0,4]],P.blue,1.5);}
    }
    ctx.restore();
  }
  function drawEffect(ctx,f,w) {
    const age=f.age||0,p=G.clamp(age/f.duration,0,1),alpha=G.clamp(f.remaining/f.duration,0,1),o=f.origin;
    ctx.save();ctx.translate(o.x,o.y);ctx.globalAlpha=alpha;
    if(f.kind==='damage') {
      ctx.translate(0,-age*C.timings.textSpeed);ctx.font=`bold ${f.critical?22:17}px "Microsoft YaHei",sans-serif`;ctx.textAlign='center';
      const value=(f.critical?'暴击 ':'')+Number(f.amount.toFixed(2));ctx.strokeStyle='#040815';ctx.lineWidth=4;ctx.strokeText(value,0,0);ctx.fillStyle=f.critical?P.elite:P.white;ctx.fillText(value,0,0);
    } else if(f.kind==='slash') {
      const angle=Math.atan2(f.direction.y,f.direction.x),sweep=(f.stage===2?-1:1),travel=(p-0.5)*f.angle*sweep;
      ctx.rotate(angle+travel);for(let i=0;i<3;i++){const r=f.radius-i*5;ctx.beginPath();ctx.ellipse(0,0,r,r*0.6,0,-0.8,0.9);ctx.strokeStyle=i===0?P.white:i===1?P.player:P.blue;ctx.lineWidth=i===0?2:3-i*0.5;ctx.stroke();}
      if(f.stage===3){ctx.rotate(-0.9);ctx.beginPath();ctx.ellipse(0,0,f.radius,f.radius*0.62,0,-1.1,1);ctx.strokeStyle=P.white;ctx.lineWidth=2;ctx.stroke();}
    } else if(f.kind==='critical') {
      polygon(ctx,[[0,-18],[3,-3],[18,0],[3,3],[0,18],[-3,3],[-18,0],[-3,-3]],P.elite+'A0');for(let i=0;i<4;i++){ctx.rotate(Math.PI/2);line(ctx,[[13,0],[24,0]],P.elite,1.5);}
    } else if(f.kind==='muzzle') {
      ctx.rotate(Math.atan2(f.direction.y,f.direction.x));polygon(ctx,[[10,-3],[27,0],[10,3],[15,0]],f.enemy?P.bulletCore:P.white);
    } else if(f.kind==='pulse'||f.kind==='explosion'||f.kind==='impactRing') {
      const radius=f.radius*(0.35+0.65*p),color=f.color||(f.kind==='explosion'?P.blue:P.player);
      ring(ctx,0,0,radius,color,2.5);ring(ctx,0,0,radius*0.72,color+'65',1.5);glow(ctx,0,0,radius,color,0.1*alpha);
      for(let i=0;i<8;i++){const angle=i*TAU/8+p*0.6;ring(ctx,0,0,radius+8,color+'A0',1.5,angle,angle+0.22);}
      if(f.kind==='explosion')for(let i=0;i<6;i++){ctx.save();ctx.rotate(i*TAU/6+p);const r=10+p*32;polygon(ctx,[[r,-4],[r+14,0],[r,8]],'#3B7DBA40',P.player+'65');ctx.restore();}
    } else if(f.kind==='death') {
      const radius=f.actorKind==='boss'?27:15;ring(ctx,0,0,radius+p*25,f.color+'90',1.5);
      polygon(ctx,[[-radius,-4],[-3,-10],[0,-2],[-8,3]],'#15203A',f.color);polygon(ctx,[[2,0],[radius,-5],[7,10],[0,6]],'#15203A',f.color);
      line(ctx,[[-6,-4],[3,2],[-2,9]],P.white,1.5);
    } else if(f.kind==='phase'){ring(ctx,0,0,150,P.elite+'70',1);ring(ctx,0,0,100+50*p,P.ranged,1.5);for(let i=0;i<12;i++){ctx.rotate(TAU/12);line(ctx,[[138,0],[150,0]],P.elite+'90',2);}}
    else if(f.kind==='dashStart'){ring(ctx,0,0,12+22*p,P.player,1);}
    ctx.restore();
  }
  B.Art={drawArena,drawActor,drawProjectile,drawEffect,polygon,line,ring,label,plate,glow};
})();
