/* Render: explicit runtime dependencies; classic script for file:// support. */
(() => {
  'use strict';
  const M = window.NeonRelicModules = window.NeonRelicModules || {};
  M.installRender = function installRender(R) {
    function poly(x,y,r,sides,angle=0) {
        R.ctx.beginPath();for(let i=0;i<sides;i++){const a=angle+i*R.TAU/sides;const px=x+Math.cos(a)*r,py=y+Math.sin(a)*r;i?R.ctx.lineTo(px,py):R.ctx.moveTo(px,py);}R.ctx.closePath();
      }

    function circle(x,y,r,color,fill=false,width=1) {R.ctx.beginPath();R.ctx.arc(x,y,Math.max(0,r),0,R.TAU);R.ctx.lineWidth=width;R.ctx.strokeStyle=color;R.ctx.fillStyle=color;fill?R.ctx.fill():R.ctx.stroke();}

    function drawGrid() {
        R.ctx.fillStyle='#0c1422';R.ctx.fillRect(0,0,R.W,R.H);
        const glow=R.ctx.createRadialGradient(R.W/2,R.H/2,20,R.W/2,R.H/2,650);glow.addColorStop(0,R.level.color+'20');glow.addColorStop(1,'#0a111d');R.ctx.fillStyle=glow;R.ctx.fillRect(0,0,R.W,R.H);
        R.ctx.strokeStyle='#24364a45';R.ctx.lineWidth=1;
        R.ctx.beginPath();for(let x=0;x<R.W;x+=40){R.ctx.moveTo(x,0);R.ctx.lineTo(x,R.H);}for(let y=0;y<R.H;y+=40){R.ctx.moveTo(0,y);R.ctx.lineTo(R.W,y);}R.ctx.stroke();
        R.ctx.strokeStyle='#395168';R.ctx.strokeRect(24,24,R.W-48,R.H-48);
        R.ctx.setLineDash([6,10]);R.ctx.strokeStyle='#36516860';R.ctx.strokeRect(41,41,R.W-82,R.H-82);R.ctx.setLineDash([]);
        R.ctx.font='10px Consolas,monospace';R.ctx.fillStyle='#3c5368';R.ctx.fillText('SECTOR 07  /  RESTRICTED ACCESS',57,64);R.ctx.textAlign='right';R.ctx.fillText('1120 × 700  /  NEON RELIC',R.W-57,R.H-55);R.ctx.textAlign='left';
        for(const p of R.spawns.slice(0,4)) {circle(p.x,p.y,34,'#31465a60');R.ctx.strokeStyle='#3b526855';R.ctx.beginPath();R.ctx.moveTo(p.x-42,p.y);R.ctx.lineTo(p.x+42,p.y);R.ctx.moveTo(p.x,p.y-42);R.ctx.lineTo(p.x,p.y+42);R.ctx.stroke();}
        // Faint circuit traces tie the walls to the arena's boundaries.
        R.ctx.strokeStyle='#42666b2c';R.ctx.beginPath();R.ctx.moveTo(560,24);R.ctx.lineTo(560,220);R.ctx.lineTo(400,220);R.ctx.lineTo(400,350);R.ctx.lineTo(24,350);R.ctx.moveTo(560,R.H-24);R.ctx.lineTo(560,480);R.ctx.lineTo(720,480);R.ctx.lineTo(720,350);R.ctx.lineTo(R.W-24,350);R.ctx.stroke();
      }

    function drawObstacles() {
        R.obstacles.forEach((o,i)=>{
          R.ctx.fillStyle='#030b1366';R.ctx.fillRect(o.x+8,o.y+10,o.w,o.h);
          const g=R.ctx.createLinearGradient(o.x,o.y,o.x,o.y+o.h);g.addColorStop(0,R.level.color+'26');g.addColorStop(1,R.level.color+'10');R.ctx.fillStyle=g;R.ctx.fillRect(o.x,o.y,o.w,o.h);
          R.ctx.strokeStyle=R.level.color+'82';R.ctx.lineWidth=1.5;R.ctx.strokeRect(o.x+.5,o.y+.5,o.w-1,o.h-1);
          R.ctx.strokeStyle=R.level.color+'57';R.ctx.beginPath();R.ctx.moveTo(o.x+1,o.y+1);R.ctx.lineTo(o.x+o.w-1,o.y+1);R.ctx.stroke();
          R.ctx.save();R.ctx.beginPath();R.ctx.rect(o.x+8,o.y+8,o.w-16,o.h-16);R.ctx.clip();R.ctx.strokeStyle='#5ea5a010';for(let x=o.x-o.h;x<o.x+o.w;x+=17){R.ctx.beginPath();R.ctx.moveTo(x,o.y);R.ctx.lineTo(x+o.h,o.y+o.h);R.ctx.stroke();}R.ctx.restore();
          if(i===0){R.ctx.strokeStyle='#4b7d7c6b';R.ctx.strokeRect(o.x+18,o.y+18,o.w-36,o.h-36);poly(o.x+o.w/2,o.y+o.h/2,32,4,0);R.ctx.strokeStyle='#78cbb66b';R.ctx.stroke();poly(o.x+o.w/2,o.y+o.h/2,16,4,0);R.ctx.stroke();R.ctx.fillStyle='#85b2aa9c';R.ctx.font='9px Consolas,monospace';R.ctx.textAlign='center';R.ctx.fillText('RELIC / CORE',o.x+o.w/2,o.y+o.h-34);R.ctx.textAlign='left';}
          else{R.ctx.fillStyle='#7bb4aa66';R.ctx.fillRect(o.x+12,o.y+o.h/2-2,18,4);R.ctx.fillRect(o.x+o.w-30,o.y+o.h/2-2,18,4);}
          for(const [x,y,dx,dy] of [[o.x,o.y,1,1],[o.x+o.w,o.y,-1,1],[o.x,o.y+o.h,1,-1],[o.x+o.w,o.y+o.h,-1,-1]]) {R.ctx.strokeStyle='#88ddc3';R.ctx.beginPath();R.ctx.moveTo(x,y+dy*8);R.ctx.lineTo(x,y);R.ctx.lineTo(x+dx*8,y);R.ctx.stroke();}
        });
      }

    function drawWarnings() {
        R.state.warnings.forEach(w=>{const progress=R.clamp((R.state.time-w.born)/(w.detonateAt-w.born),0,1);circle(w.x,w.y,w.r,'#ffb65a17',true);R.ctx.setLineDash([8,6]);circle(w.x,w.y,w.r,R.COLORS.gold,false,2);R.ctx.setLineDash([]);circle(w.x,w.y,w.r*progress,'#ffc56e77',false,3);R.ctx.fillStyle=R.COLORS.gold;R.ctx.font='bold 25px Consolas,monospace';R.ctx.textAlign='center';R.ctx.fillText('!',w.x,w.y+8);R.ctx.font='9px Consolas,monospace';R.ctx.fillText('IMPACT',w.x,w.y+29);R.ctx.textAlign='left';});
      }

    function drawPickup(item) {
        if(item.kind==='shield'){drawShieldPickup(item);return;}
        const bob=Math.sin((R.state.time-item.born)*4)*3;R.ctx.save();R.ctx.translate(item.x,item.y+bob);R.ctx.shadowColor=R.COLORS.mint;R.ctx.shadowBlur=15;poly(0,0,15,4,Math.PI/4);R.ctx.fillStyle='#173c36';R.ctx.fill();R.ctx.strokeStyle=R.COLORS.mint;R.ctx.stroke();R.ctx.fillStyle=R.COLORS.mint;R.ctx.fillRect(-6,-2,12,4);R.ctx.fillRect(-2,-6,4,12);R.ctx.restore();
      }

    function drawHealth(e,color) {
        const width=e.type==='boss'?70:38,y=e.y-e.r-13;
        R.ctx.fillStyle='#040b13';R.ctx.fillRect(e.x-width/2-1,y-1,width+2,5);R.ctx.fillStyle='#3e2536';R.ctx.fillRect(e.x-width/2,y,width,3);R.ctx.fillStyle=color;R.ctx.fillRect(e.x-width/2,y,width*R.clamp(e.hp/e.maxHp,0,1),3);
      }

    function drawEnemy(e) {
        const color=R.state.time<e.flashUntil?'#ffffff':e.type==='boss'?R.COLORS.gold:e.type==='ranged'?R.COLORS.purple:e.type==='charger'?'#ffad70':R.COLORS.red;
        const a=Math.atan2(R.state.player.y-e.y,R.state.player.x-e.x);R.ctx.save();R.ctx.translate(e.x,e.y);R.ctx.shadowColor=color;R.ctx.shadowBlur=13;
        if(e.mode==='return'||e.mode==='guard'){R.ctx.globalAlpha=.65;circle(0,0,e.r+8,'#77c69d66');}
        poly(0,0,e.r,e.type==='boss'?6:e.type==='ranged'?3:e.type==='charger'?5:4,e.type==='ranged'?a:a+Math.PI/4);R.ctx.fillStyle=e.type==='boss'?'#473321':e.type==='ranged'?'#2b2343':'#3b2033';R.ctx.fill();R.ctx.strokeStyle=color;R.ctx.lineWidth=2;R.ctx.stroke();
        if(e.type==='boss'){poly(0,0,e.r-9,6,-R.state.time*.4);R.ctx.stroke();circle(0,0,9,color);R.ctx.fillStyle=color;R.ctx.fillRect(-4,-4,8,8);}
        else {R.ctx.fillStyle=color;circle(Math.cos(a)*5,Math.sin(a)*5,4,color,true);R.ctx.strokeStyle=color;R.ctx.beginPath();R.ctx.moveTo(Math.cos(a)*e.r*.6,Math.sin(a)*e.r*.6);R.ctx.lineTo(Math.cos(a)*(e.r+7),Math.sin(a)*(e.r+7));R.ctx.stroke();}
        R.ctx.restore();drawHealth(e,color);
        if(e.type==='charger')drawChargeWarning(e);
        if(e.mode==='return'){R.ctx.font='9px "Microsoft YaHei",sans-serif';R.ctx.fillStyle='#9bdfb6';R.ctx.textAlign='center';R.ctx.fillText('回撤 / 恢复',e.x,e.y+e.r+18);R.ctx.textAlign='left';}
      }

    function drawPlayer(x=R.state.player.x,y=R.state.player.y,ghost=false,angle=R.state.player.aim) {
        const p=R.state.player;R.ctx.save();R.ctx.translate(x,y);R.ctx.rotate(angle);R.ctx.shadowColor=R.COLORS.mint;R.ctx.shadowBlur=ghost?3:18;
        const color=!ghost&&R.state.time<p.flashUntil?R.COLORS.red:R.COLORS.mint;
        circle(0,0,p.r+7,ghost?'#6cf4cf22':'#6cf4cf35');
        if(!ghost&&p.shield>0&&R.state.time<p.shieldUntil){R.ctx.setLineDash([10,4]);circle(0,0,p.r+17,R.COLORS.purple,false,2);R.ctx.setLineDash([]);}
        if(!ghost&&R.state.time<p.invulnerableUntil){R.ctx.setLineDash([4,5]);circle(0,0,p.r+12,'#d9fff0bb',false,2);R.ctx.setLineDash([]);}
        R.ctx.fillStyle=ghost?'#317666':'#12382f';poly(0,0,p.r,6,Math.PI/6);R.ctx.fill();R.ctx.strokeStyle=color;R.ctx.lineWidth=2;R.ctx.stroke();
        R.ctx.fillStyle=color;R.ctx.beginPath();R.ctx.moveTo(25,0);R.ctx.lineTo(10,-6);R.ctx.lineTo(12,6);R.ctx.closePath();R.ctx.fill();R.ctx.fillStyle='#e2fff8';R.ctx.fillRect(-4,-5,7,10);R.ctx.restore();
        if(!ghost){const width=44;R.ctx.fillStyle='#071018';R.ctx.fillRect(x-width/2-1,y+29,width+2,5);R.ctx.fillStyle='#27413d';R.ctx.fillRect(x-width/2,y+30,width,3);R.ctx.fillStyle=R.COLORS.mint;R.ctx.fillRect(x-width/2,y+30,width*p.hp/p.maxHp,3);}
      }

    function drawProjectile(b) {
        const color=b.owner==='player'?(b.pierce?R.COLORS.purple:R.COLORS.mint):(b.color||R.COLORS.red);const len=b.pierce?32:14,speed=Math.hypot(b.vx,b.vy);R.ctx.save();R.ctx.shadowColor=color;R.ctx.shadowBlur=b.pierce?20:10;R.ctx.strokeStyle=color;R.ctx.lineWidth=b.r*1.2;R.ctx.lineCap='round';R.ctx.beginPath();R.ctx.moveTo(b.x-b.vx/speed*len,b.y-b.vy/speed*len);R.ctx.lineTo(b.x,b.y);R.ctx.stroke();circle(b.x,b.y,b.r*.55,'#effffc',true);R.ctx.restore();
      }

    function drawEffect(e) {
        const age=R.state.time-e.born,t=R.clamp(age/e.life,0,1);R.ctx.save();R.ctx.globalAlpha=1-t;R.ctx.strokeStyle=e.color;R.ctx.fillStyle=e.color;
        if(e.kind==='particle'){R.ctx.fillRect(e.x+e.vx*age,e.y+e.vy*age,e.size,e.size);}
        else if(e.kind==='ghost'){R.ctx.globalAlpha=(1-t)*.3;drawPlayer(e.x,e.y,true,e.angle);}
        else if(e.kind==='slash') {
          R.ctx.translate(e.x,e.y);R.ctx.rotate(e.angle);R.ctx.lineWidth=14*(1-t)+2;R.ctx.shadowColor=e.color;R.ctx.shadowBlur=15;R.ctx.beginPath();R.ctx.arc(0,0,e.radius*(.7+t*.3),-(e.halfAngle||1.1)+t*.2,(e.halfAngle||1.1)-t*.2);R.ctx.stroke();R.ctx.lineWidth=2;R.ctx.strokeStyle='#eefff9';R.ctx.beginPath();R.ctx.arc(0,0,e.radius*(.7+t*.3)+6,-(e.halfAngle||1.1)*.85,(e.halfAngle||1.1)*.85);R.ctx.stroke();
        } else if(e.kind==='whirlwind') {
          R.ctx.translate(e.x,e.y);R.ctx.rotate(t*R.TAU);R.ctx.lineWidth=6*(1-t)+1;for(let i=0;i<3;i++){R.ctx.beginPath();R.ctx.arc(0,0,e.radius*(.4+t*.6),i*R.TAU/3,i*R.TAU/3+1.4);R.ctx.stroke();}circle(0,0,e.radius*t,'#6cf4cf33',true);
        } else if(e.kind==='bossDeath') {
          R.ctx.translate(e.x,e.y);R.ctx.rotate(t*1.7);R.ctx.shadowColor=e.color;R.ctx.shadowBlur=24;
          poly(0,0,e.radius*(1+t*.75),6);R.ctx.lineWidth=3*(1-t)+1;R.ctx.stroke();
          poly(0,0,e.radius*(1-t),6,-t*3);R.ctx.fill();
          circle(0,0,45+t*110,e.color,false,2);circle(0,0,20+t*75,e.color,false,1);
          for(let i=0;i<6;i++){const a=i*R.TAU/6,d=25+t*100;R.ctx.save();R.ctx.translate(Math.cos(a)*d,Math.sin(a)*d);R.ctx.rotate(a+t*3);R.ctx.fillRect(-7,-3,14,6);R.ctx.restore();}
        } else if(e.kind==='blast'){circle(e.x,e.y,e.radius*(.75+t*.25),e.color,false,10*(1-t));circle(e.x,e.y,e.radius*(1-t),e.color,true);}
        else if(e.kind==='ring'){circle(e.x,e.y,e.radius*(.35+t*.65),e.color,false,2);}
        else if(e.kind==='muzzle'){circle(e.x,e.y,18*(1-t),e.color,true);}
        R.ctx.restore();
      }

    function drawBossBar() {
        const boss=R.state.enemies.find(e=>e.type==='boss'&&e.hp>0);if(!boss)return;
        const w=420,x=(R.W-w)/2,y=70;R.ctx.fillStyle='#080f1dde';R.ctx.fillRect(x-18,y-33,w+36,57);R.ctx.font='11px "Microsoft YaHei",sans-serif';R.ctx.fillStyle=R.COLORS.gold;R.ctx.fillText('Ω  '+R.level.bossName,x,y-13);R.ctx.textAlign='right';R.ctx.font='10px Consolas,monospace';R.ctx.fillText(`${Math.ceil(boss.hp)} / ${boss.maxHp}`,x+w,y-13);R.ctx.textAlign='left';R.ctx.fillStyle='#3c2f2a';R.ctx.fillRect(x,y,w,6);R.ctx.fillStyle=R.COLORS.gold;R.ctx.fillRect(x,y,w*boss.hp/boss.maxHp,6);
      }

    function render() {
        const rect=R.canvas.getBoundingClientRect(),dpr=Math.min(window.devicePixelRatio||1,2),width=Math.max(1,Math.round(rect.width*dpr)),height=Math.max(1,Math.round(rect.height*dpr));
        if(R.canvas.width!==width||R.canvas.height!==height){R.canvas.width=width;R.canvas.height=height;}
        R.ctx.setTransform(R.canvas.width/R.W,0,0,R.canvas.height/R.H,0,0);
        R.ctx.fillStyle='#0c1422';R.ctx.fillRect(0,0,R.W,R.H);
        R.ctx.save();const offset=getShakeOffset();R.ctx.translate(offset.x,offset.y);
        drawGrid();drawWarnings();drawBossFanWarnings();R.state.pickups.forEach(drawPickup);drawObstacles();
        R.state.effects.filter(e=>e.kind==='ghost').forEach(drawEffect);
        R.state.enemies.filter(e=>e.hp>0).sort((a,b)=>a.y-b.y).forEach(drawEnemy);R.state.projectiles.forEach(drawProjectile);drawPlayer();
        R.state.effects.filter(e=>e.kind!=='ghost').forEach(drawEffect);
        for(const text of R.state.texts){const t=(R.state.time-text.born)/text.life;R.ctx.globalAlpha=1-t;R.ctx.fillStyle=text.color;R.ctx.font=`${text.big?'bold 18':'14'}px Consolas,"Microsoft YaHei",monospace`;R.ctx.textAlign='center';R.ctx.fillText(text.text,text.x,text.y-t*42);R.ctx.textAlign='left';R.ctx.globalAlpha=1;}
        // The crosshair follows world coordinates, independent of CSS pixels and DPR.
        if(R.state.mode==='playing'){const p=R.state.player,cx=p.x+Math.cos(p.aim)*65,cy=p.y+Math.sin(p.aim)*65;R.ctx.strokeStyle='#a5e6d773';R.ctx.lineWidth=1;R.ctx.beginPath();R.ctx.moveTo(cx-5,cy);R.ctx.lineTo(cx+5,cy);R.ctx.moveTo(cx,cy-5);R.ctx.lineTo(cx,cy+5);R.ctx.stroke();}
        drawBossBar();R.ctx.restore();
        drawLowHealth();
        if(R.state.time<R.state.screenFlashUntil){R.ctx.strokeStyle=`rgba(255,76,105,${(R.state.screenFlashUntil-R.state.time)*2.5})`;R.ctx.lineWidth=22;R.ctx.strokeRect(0,0,R.W,R.H);}
        R.syncUI();
      }
    function drawShieldPickup(item) {
      const y=item.y+Math.sin((R.state.time-item.born)*4)*3;
      R.ctx.save();R.ctx.shadowColor=R.COLORS.purple;R.ctx.shadowBlur=15;
      poly(item.x,y,16,6,Math.PI/6);R.ctx.fillStyle='#30244b';R.ctx.fill();R.ctx.strokeStyle=R.COLORS.purple;R.ctx.lineWidth=2;R.ctx.stroke();
      R.ctx.beginPath();R.ctx.moveTo(item.x-6,y-6);R.ctx.lineTo(item.x+6,y-6);R.ctx.lineTo(item.x+5,y+3);R.ctx.lineTo(item.x,y+8);R.ctx.lineTo(item.x-5,y+3);R.ctx.closePath();R.ctx.stroke();R.ctx.restore();
    }
    function drawChargeWarning(enemy) {
      if(enemy.chargePhase!=='windup'&&enemy.chargePhase!=='dashing')return;
      const dx=Math.cos(enemy.chargeAngle),dy=Math.sin(enemy.chargeAngle);
      const maxLength=R.level.charger.speed*R.level.speedMultiplier*R.level.charger.dashDuration;
      let length=maxLength;for(let d=5;d<=maxLength;d+=5)if(R.blocked(enemy.x+dx*d,enemy.y+dy*d,enemy.r)){length=d-5;break;}
      R.ctx.save();R.ctx.strokeStyle=enemy.chargePhase==='windup'?'#ffad7088':'#fff0b8';R.ctx.lineWidth=enemy.r*1.5;R.ctx.setLineDash([10,8]);R.ctx.beginPath();R.ctx.moveTo(enemy.x,enemy.y);R.ctx.lineTo(enemy.x+dx*length,enemy.y+dy*length);R.ctx.stroke();R.ctx.setLineDash([]);R.ctx.lineWidth=1;R.ctx.strokeStyle='#ffd1a8';R.ctx.beginPath();R.ctx.moveTo(enemy.x,enemy.y);R.ctx.lineTo(enemy.x+dx*length,enemy.y+dy*length);R.ctx.stroke();R.ctx.restore();
    }
    function drawBossFanWarnings() {
      for(const enemy of R.state.enemies) {
        if(enemy.hp<=0||!enemy.fanWindup)continue;
        const warning=enemy.fanWindup,config=R.level.boss;
        const progress=R.clamp((R.state.time-warning.startedAt)/(warning.fireAt-warning.startedAt),0,1),radius=260;
        R.ctx.save();R.ctx.translate(warning.x,warning.y);R.ctx.rotate(warning.angle);
        R.ctx.beginPath();R.ctx.moveTo(0,0);R.ctx.arc(0,0,radius,-config.fanSpread/2,config.fanSpread/2);R.ctx.closePath();R.ctx.fillStyle='#ffcf7814';R.ctx.fill();
        R.ctx.setLineDash([7,7]);R.ctx.strokeStyle='#ffd387';R.ctx.lineWidth=1.5+progress;
        for(let j=0;j<config.fanCount;j++) {
          const angle=-config.fanSpread/2+config.fanSpread*j/(config.fanCount-1),worldAngle=warning.angle+angle;
          let length=radius;
          for(let d=5;d<=radius;d+=5)if(!R.lineClear(warning.x,warning.y,warning.x+Math.cos(worldAngle)*d,warning.y+Math.sin(worldAngle)*d,6)){length=d-5;break;}
          R.ctx.beginPath();R.ctx.moveTo(Math.cos(angle)*enemy.r,Math.sin(angle)*enemy.r);R.ctx.lineTo(Math.cos(angle)*length,Math.sin(angle)*length);R.ctx.stroke();
        }
        R.ctx.setLineDash([]);R.ctx.beginPath();R.ctx.arc(0,0,enemy.r+9+progress*9,-config.fanSpread/2,config.fanSpread/2);R.ctx.stroke();R.ctx.restore();
      }
    }
    function getShakeOffset() {
      const shake=R.state.shake,age=R.state.time-shake.startedAt;
      if(!R.ui.shakeEnabled||R.state.time>=shake.until)return {x:0,y:0};
      const fade=1-age/(shake.until-shake.startedAt),amplitude=shake.amplitude*fade*R.ui.shakeStrength;
      return {x:Math.sin(age*110+1.3)*amplitude,y:Math.sin(age*95+2.1)*amplitude*.7};
    }
    function drawLowHealth() {
      const p=R.state.player;if(!R.ui.crisisBorderEnabled||p.hp<=0||p.hp/p.maxHp>.25)return;
      const alpha=.15+(.5+.5*Math.sin(R.state.time*5))*.1;
      const gradient=R.ctx.createRadialGradient(R.W/2,R.H/2,120,R.W/2,R.H/2,R.W*.6);
      gradient.addColorStop(0,'#ff335500');gradient.addColorStop(1,'rgba(255,38,74,'+alpha+')');R.ctx.fillStyle=gradient;R.ctx.fillRect(0,0,R.W,R.H);
      R.ctx.strokeStyle='rgba(255,76,105,'+(alpha+.15)+')';R.ctx.lineWidth=5;R.ctx.strokeRect(2,2,R.W-4,R.H-4);
    }
    function getFeedback() { return {lowHealth:R.state.player.hp/R.state.player.maxHp<=.25,shake:getShakeOffset(),shakeEnabled:R.ui.shakeEnabled,crisisBorderEnabled:R.ui.crisisBorderEnabled,crisisVisible:R.ui.crisisBorderEnabled&&R.state.player.hp>0&&R.state.player.hp/R.state.player.maxHp<=.25}; }
    Object.assign(R, { poly, circle, drawGrid, drawObstacles, drawWarnings, drawPickup, drawHealth, drawEnemy, drawPlayer, drawProjectile, drawEffect, drawBossBar, render, getShakeOffset, getFeedback });
  };
})();
