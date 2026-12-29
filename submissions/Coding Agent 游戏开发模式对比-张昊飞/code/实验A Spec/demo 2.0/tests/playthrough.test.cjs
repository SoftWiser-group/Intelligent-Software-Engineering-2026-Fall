/* Automated input-only playthrough. Reads World to steer; never changes HP, positions, waves or combat rules. */
const {chromium}=require('playwright'),path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {createServer}=require('../tools/serve.cjs');
const output=path.resolve(__dirname,'../test-results/advanced');
(async()=>{
  const server=createServer();await new Promise(r=>server.listen(0,'127.0.0.1',r));let browser;
  const report={date:new Date().toISOString(),mode:'input-only automated browser, debug manual fixed-step',stages:[],usedActions:[],errors:[]};
  try {
    browser=await chromium.launch({executablePath:process.env.BROWSER_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
    const page=await browser.newPage({viewport:{width:1200,height:1080}});page.on('pageerror',e=>report.errors.push(e.message));
    await page.goto('http://127.0.0.1:'+server.address().port+'/?debug=1&manual=1');await page.getByRole('button',{name:'开始游戏'}).click();
    const held=new Set(),seen=new Set(),used=new Set(),bossPhases=new Set();let dashUsed=false,paused=false,initialHp=150,pickupEvidence=0;
    for(let iteration=0;iteration<5000;iteration++) {
      const plan=await page.evaluate(()=>{
        const b=BattleGame,w=b.Game.session.world,G=b.Geometry,p=w.player,obstacles=w.obstacles;
        if(b.Game.session.state!=='PLAYING')return {state:b.Game.session.state,tick:w.tick,hp:p.hp};
        const enemies=w.enemies.slice().sort((a,c)=>G.distance(a.pos,p.pos)-G.distance(c.pos,p.pos)||a.id-c.id),e=enemies[0];
        let goal=null,shoot=[],distance=e?G.distance(e.pos,p.pos):0;
        const pack=w.pickups.filter(k=>p.hp<p.maxHp).sort((a,c)=>G.distance(a.pos,p.pos)-G.distance(c.pos,p.pos))[0];
        if(pack && G.distance(pack.pos,p.pos)<180 && (p.hp<110||!e))goal=pack.pos;
        else if(e) {
          const desired=e.kind==='boss'?200:e.hp<=34&&p.hp>80?55:p.cooldowns.meleeSkill===0&&p.hp>70?85:200;
          const angle=Math.atan2(p.pos.y-e.pos.y,p.pos.x-e.pos.x),offset=distance>desired+30?0:0.35;
          const candidates=[offset,-offset,0,0.7,-0.7,1.3,-1.3,Math.PI].map(a=>({x:e.pos.x+Math.cos(angle+a)*desired,y:e.pos.y+Math.sin(angle+a)*desired}));
          goal=candidates.find(g=>G.legal(p,g,obstacles)&&G.hasLineOfSight(g,e.pos,obstacles));
          if(!goal)goal=e.pos;
          if(!b.Combat.busy(w,p)&&p.dash.startedTick===null&&G.hasLineOfSight(p.pos,e.pos,obstacles)) {
            if(distance<=b.Config.playerCombat.qStages[p.qNextStage-1].radius&&p.cooldowns.meleeBasic===0)shoot.push('q');
            if(distance<=128&&p.cooldowns.meleeSkill===0)shoot.push('r');
            if(distance<320&&p.cooldowns.rangedBasic===0)shoot.push('e');
            if(distance<320&&p.cooldowns.rangedSkill===0)shoot.push('f');
          }
        } else if(pack)goal=pack.pos;
        let move={x:0,y:0};
        if(goal&&G.distance(p.pos,goal)>5) {
          let waypoint=goal;
          if(!G.safeSegment(p,p.pos,goal,w)) {
            const route=b.Navigation.findPath(p,p.pos,goal,b.Navigation.grid)||[];
            waypoint=route[0]||p.pos;
            for(const node of route){if(G.safeSegment(p,p.pos,node,w))waypoint=node;else break;}
          }
          const dx=waypoint.x-p.pos.x,dy=waypoint.y-p.pos.y,n=Math.hypot(dx,dy);
          if(n>3)move={x:Math.abs(dx)>n*0.25?Math.sign(dx):0,y:Math.abs(dy)>n*0.25?Math.sign(dy):0};
        }
        const danger=w.attacks.some(a=>a.team==='enemy'&&!a.resolved&&a.phaseUntilTick-w.tick<9&&a.phaseUntilTick>w.tick&&a.radius&&G.distance(p.pos,a.chargeGoal||a.origin)<a.radius+15)||w.projectiles.some(bullet=>bullet.team==='enemy'&&!w.enemyGroups[bullet.groupId]?.playerContactConsumed&&G.distance(bullet.pos,p.pos)<55);shoot=['f','r','q','e'].filter(key=>shoot.includes(key)).slice(0,1);return {state:'PLAYING',move,shoot,dash:danger&&p.dash.cooldownRemaining===0,bossPhase:w.enemies.find(e=>e.kind==='boss')?.phase,aim:e?e.pos:null,phase:w.wave.phase,wave:w.wave.waveNumber,tick:w.tick,hp:p.hp,packs:w.pickups.length};
      });
      if(plan.state!=='PLAYING'){report.result=plan.state;report.tick=plan.tick;report.hp=plan.hp;break;}
      const stage=plan.phase+':'+plan.wave;if(plan.bossPhase)bossPhases.add(plan.bossPhase);
      if(!seen.has(stage)){seen.add(stage);report.stages.push({stage,tick:plan.tick,hp:plan.hp});console.log('stage',stage,'tick',plan.tick,'hp',plan.hp);await page.screenshot({path:path.join(output,'play-'+stage.replace(':','-')+'.png'),fullPage:true});}
      if(plan.hp>initialHp)pickupEvidence++;initialHp=plan.hp;
      if(!paused&&plan.tick>200){await page.keyboard.press('p');const s=await page.evaluate(()=>JSON.stringify(BattleGame.test.snapshot()));await page.waitForTimeout(100);assert.equal(await page.evaluate(()=>JSON.stringify(BattleGame.test.snapshot())),s);await page.keyboard.press('p');for(const key of held)await page.keyboard.up(key);held.clear();paused=true;}
      const wanted=new Set();if(plan.move.x>0)wanted.add('d');if(plan.move.x<0)wanted.add('a');if(plan.move.y>0)wanted.add('s');if(plan.move.y<0)wanted.add('w');
      for(const key of held)if(!wanted.has(key)){await page.keyboard.up(key);held.delete(key);}
      for(const key of wanted)if(!held.has(key)){await page.keyboard.down(key);held.add(key);}
      if(plan.aim){const box=await page.locator('#arena').boundingBox();await page.mouse.move(box.x+plan.aim.x/960*box.width,box.y+plan.aim.y/640*box.height);}
      if(plan.dash||(!dashUsed&&plan.tick>=90)){await page.keyboard.press('Space');dashUsed=true;used.add('Space');}for(const key of plan.shoot){await page.keyboard.press(key);used.add(key);}
      await page.evaluate(()=>BattleGame.test.step(6));
      const legal=await page.evaluate(()=>{const b=BattleGame,w=b.Game.session.world;return [w.player,...w.enemies].every(a=>b.Geometry.legal(a,a.pos,w.obstacles));});assert.ok(legal,'actor entered obstacle');
      if(iteration%100===0)console.log('tick',plan.tick,'HP',plan.hp,'stage',stage);
    }
    report.usedActions=[...used];report.bossPhases=[...bossPhases];report.pauseUsed=paused;report.pickupHealingObservations=pickupEvidence;report.browser=await browser.version();
    await page.screenshot({path:path.join(output,'07-input-playthrough-result.png'),fullPage:true});
    assert.equal(report.result,'VICTORY');assert.equal(used.size,5);assert.equal(bossPhases.size,2);assert.ok(seen.has('NORMAL:1')&&seen.has('NORMAL:2')&&seen.has('NORMAL:3')&&seen.has('BOSS:3'));assert.ok(pickupEvidence>0);
    for(const key of held)await page.keyboard.up(key);
    await page.keyboard.press('n');await page.evaluate(()=>BattleGame.test.step(1800));
    const defeat=await page.evaluate(()=>BattleGame.test.snapshot());assert.equal(defeat.state,'DEFEAT');report.naturalDefeatTick=defeat.world.tick;
    await page.waitForTimeout(50);await page.screenshot({path:path.join(output,'08-natural-defeat.png'),fullPage:true});
    await page.getByRole('button',{name:'重新开始'}).click();const fresh=await page.evaluate(()=>BattleGame.test.snapshot());assert.equal(fresh.state,'PLAYING');assert.equal(fresh.world.tick,0);assert.equal(fresh.world.player.hp,150);assert.equal(fresh.world.enemies.length,4);report.defeatRestart='PASS';
    assert.deepEqual(report.errors,[]);report.status='PASS';
  }catch(e){report.status='FAIL';report.error=e.stack;console.error(e);process.exitCode=1;}
  finally{fs.writeFileSync(path.join(output,'playthrough-results.json'),JSON.stringify(report,null,2));if(browser)await browser.close();await new Promise(r=>server.close(r));}
})().catch(e=>{console.error(e);process.exitCode=1;});
