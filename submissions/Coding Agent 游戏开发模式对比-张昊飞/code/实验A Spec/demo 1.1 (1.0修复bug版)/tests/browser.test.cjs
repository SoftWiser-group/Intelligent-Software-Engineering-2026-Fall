/* Browser verification requires Playwright and a locally installed Chromium browser. No game dependencies. */
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const {createServer}=require('../tools/serve.cjs');
const root=path.resolve(__dirname,'..'),output=path.join(root,'test-results');fs.mkdirSync(output,{recursive:true});
const browserPath=process.env.BROWSER_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const results=[],errors=[];
async function check(id,name,fn){try{const detail=await fn();results.push({id,name,status:'PASS',detail});console.log('PASS',id,name,detail||'');}catch(e){results.push({id,name,status:'FAIL',error:e.stack});console.error('FAIL',id,name,e.stack);}}
(async()=>{
  const server=createServer();await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const base='http://127.0.0.1:'+server.address().port;
  let browser;
  try {
    browser=await chromium.launch({executablePath:browserPath,headless:true});
    const context=await browser.newContext({viewport:{width:1200,height:900},deviceScaleFactor:1,
      ...(process.env.RECORD_VIDEO==='1'?{recordVideo:{dir:path.join(output,'videos'),size:{width:1200,height:900}}}:{})});
    await context.addInitScript(()=>{
      window.__audit={pending:0,maxPending:0,frames:0,listeners:{}};
      const original=window.requestAnimationFrame.bind(window);
      window.requestAnimationFrame=fn=>{const a=window.__audit;a.pending++;a.maxPending=Math.max(a.maxPending,a.pending);return original(now=>{a.pending--;a.frames++;fn(now);});};
      const add=EventTarget.prototype.addEventListener;
      EventTarget.prototype.addEventListener=function(type,fn,options){const target=this===window?'window':this===document?'document':this.id||this.tagName||'other';const key=target+':'+type;window.__audit.listeners[key]=(window.__audit.listeners[key]||0)+1;return add.call(this,type,fn,options);};
    });
    const page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
    const snap=()=>page.evaluate(()=>BattleGame.test.snapshot());
    const press=async key=>{await page.keyboard.press(key);};
    await check('B01','file URL loads offline; tutorial remains inert for 10 seconds',async()=>{
      await page.goto(pathToFileURL(path.join(root,'index.html')).href+'?debug=1&manual=1');await page.waitForFunction(()=>window.BattleGame?.test);
      for(const key of ['w','q','e','r','f','p','n'])await press(key);
      await page.waitForTimeout(10000);const s=await snap();assert.equal(s.state,'TUTORIAL');assert.equal(s.world,null);
      await page.screenshot({path:path.join(output,'01-tutorial.png'),fullPage:true});
      await page.getByRole('button',{name:'开始游戏'}).click();await page.evaluate(()=>BattleGame.test.step(1));const active=await snap();assert.equal(active.world.enemies.length,4);assert.equal(active.state,'PLAYING');
    });
    await check('B02','HTTP load, double start, scaled mouse, all attack keys, render pure',async()=>{
      await page.goto(base+'/?debug=1&manual=1');await page.getByRole('button',{name:'开始游戏'}).dblclick();assert.equal((await snap()).world.enemies.length,4);
      const rect=await page.locator('#arena').boundingBox();await page.mouse.move(rect.x+rect.width*.8,rect.y+rect.height*.25);
      await page.keyboard.down('d');await page.evaluate(()=>BattleGame.test.step(60));await page.keyboard.up('d');assert.ok(Math.abs((await snap()).world.player.pos.x-340)<1e-6);
      for(const key of ['q','e','r','f'])await press(key);await page.evaluate(()=>BattleGame.test.step(1));const s=await snap();assert.ok(Object.values(s.world.player.cooldowns).every(n=>n>0));assert.equal(s.world.projectiles.length,2);
      const actualAim=await page.evaluate(()=>BattleGame.Input.state.aimPos);
      assert.ok(Math.abs(actualAim.x-768)<1.5&&Math.abs(actualAim.y-160)<1.5,JSON.stringify({rect,actualAim}));
      const expected={x:actualAim.x-340,y:actualAim.y-320},norm=Math.hypot(expected.x,expected.y);assert.ok(Math.abs(s.world.player.facing.x-expected.x/norm)<1e-6);
      await page.waitForTimeout(150);assert.deepEqual(await snap(),s);await page.screenshot({path:path.join(output,'02-combat.png'),fullPage:true});
    });
    await check('B03','five 5-second real-time whole-World pause snapshots',async()=>{
      for(const scene of ['combat','return','rest','cast','intermission']) {
        await page.evaluate(scene=>{
          const b=BattleGame;b.Game.handleCommand('PAUSE');b.Game.handleCommand('RESTART');const w=b.Game.session.world;
          if(scene==='combat'){w.enemies[0].aiState='CHASE';Object.keys(w.player.cooldowns).forEach(id=>b.Combat.tryPlayerAttack(w,id));b.Combat.applyDamageEvents(w,[{sourceId:99,attackId:999,targetId:w.player.id,amount:8,hitPos:{...w.player.pos}},{sourceId:w.player.id,attackId:1000,targetId:w.enemies[0].id,amount:1,hitPos:{...w.enemies[0].pos}}]);}
          if(scene==='return'||scene==='rest'){const e=w.enemies[0];e.aiState=scene==='return'?'RETURN':'REST';e.hp=10;}
          if(scene==='cast'){w.enemies=[];w.wave.phase='BOSS';const boss=b.Entities.createEnemy('boss',null,{x:240,y:320},w);w.enemies.push(boss);b.Combat.createEnemyAttack(w,boss,'bossSlam');b.test.step(18);}
          if(scene==='intermission'){w.enemies.forEach(e=>e.hp=0);b.test.step(1);b.test.step(30);}
        },scene);
        await press('p');const before=await snap();assert.equal(before.state,'PAUSED');
        await press('w');await press('e');const rect=await page.locator('#arena').boundingBox();await page.mouse.move(rect.x+40,rect.y+40);
        await page.waitForTimeout(5000);assert.deepEqual(await snap(),before,scene);
        await page.getByRole('button',{name:'继续游戏'}).click();await page.evaluate(()=>BattleGame.test.step(1));const after=await snap();assert.equal(after.world.tick,before.world.tick+1);assert.deepEqual(after.world.player.pos,before.world.player.pos);
      }
    });
    await check('B04','ten DOM restarts retain one rAF chain and one listener set',async()=>{
      const before=await page.evaluate(()=>({...window.__audit.listeners}));
      for(let i=0;i<10;i++){await press('p');await page.getByRole('button',{name:'重新开始'}).click();}
      const after=await page.evaluate(()=>window.__audit);assert.deepEqual(after.listeners,before);assert.equal(after.maxPending,1);assert.equal(after.pending,1);
      await press('e');await page.evaluate(()=>BattleGame.test.step(1));assert.equal((await snap()).world.projectiles.length,1);
      await page.keyboard.down('d');await page.evaluate(()=>BattleGame.test.step(60));await page.keyboard.up('d');assert.ok(Math.abs((await snap()).world.player.pos.x-340)<1e-6);
      return {maxPending:after.maxPending,listeners:after.listeners};
    });
    await check('B05','automatic rAF runs; blur callback pauses; no 5-second catch-up',async()=>{
      await page.goto(base+'/?debug=1');await page.getByRole('button',{name:'开始游戏'}).click();await page.waitForTimeout(500);const s=await snap();assert.ok(s.world.tick>10&&s.world.tick<60);
      await page.evaluate(()=>window.dispatchEvent(new Event('blur')));const before=await snap();await page.waitForTimeout(5000);assert.deepEqual(await snap(),before);assert.equal(before.state,'PAUSED');
      await page.getByRole('button',{name:'继续游戏'}).click();await page.waitForTimeout(100);const after=await snap();assert.ok(after.world.tick-before.world.tick<15);
      const cdp=await context.newCDPSession(page);await cdp.send('Page.setWebLifecycleState',{state:'frozen'});await cdp.send('Page.setWebLifecycleState',{state:'active'});
      // Lifecycle APIs do not consistently set document.hidden in headless. Explicit visibility callback is also checked in logic tests.
      await page.keyboard.down('p');await page.keyboard.down('p');assert.equal((await snap()).state,'PAUSED');await page.keyboard.up('p');await press('p');assert.equal((await snap()).state,'PLAYING');
    });
    await check('B06','small viewport keeps tutorial and status buttons reachable',async()=>{
      await page.setViewportSize({width:390,height:740});await page.goto(base+'/?debug=1&manual=1');const start=page.getByRole('button',{name:'开始游戏'});await start.scrollIntoViewIfNeeded();assert.ok(await start.isVisible());await page.screenshot({path:path.join(output,'03-small-viewport.png'),fullPage:true});await start.click();await press('p');await page.getByRole('button',{name:'继续游戏'}).click();await press('p');await page.getByRole('button',{name:'重新开始'}).click();assert.equal((await snap()).state,'PLAYING');await page.setViewportSize({width:1200,height:900});
    });
    await check('B07','visible HP bars, Boss warning, damage text, terminal and restart',async()=>{
      await page.goto(base+'/?debug=1&manual=1');await page.getByRole('button',{name:'开始游戏'}).click();
      await page.evaluate(()=>{const b=BattleGame,w=b.Game.session.world;w.enemies=[];w.wave.phase='BOSS';w.player.pos={x:300,y:130};const e=b.Entities.createEnemy('boss',null,{x:380,y:130},w);w.enemies.push(e);e.skillRemaining=0;b.test.step(1);b.test.step(18);});
      await page.waitForTimeout(80);await page.screenshot({path:path.join(output,'04-boss-warning.png'),fullPage:true});
      await page.evaluate(()=>BattleGame.test.step(18));assert.equal((await snap()).world.player.hp,115);await page.waitForTimeout(80);await page.screenshot({path:path.join(output,'05-damage.png'),fullPage:true});
      await page.evaluate(()=>{const b=BattleGame,w=b.Game.session.world;w.player.hp=1;const e=w.enemies[0];e.skillRemaining=0;e.castingAttackId=null;w.attacks=[];b.test.step(37);});assert.equal((await snap()).state,'DEFEAT');assert.ok(await page.getByRole('heading',{name:'失败',exact:true}).isVisible());await page.screenshot({path:path.join(output,'06-defeat.png'),fullPage:true});await press('n');assert.equal((await snap()).world.enemies.length,4);
    });
    await check('B10','new bindings and real outside-vision E/F hits alert every enemy kind',async()=>{
      await page.goto(base+'/?debug=1&manual=1');
      const guide=await page.locator('.attack-guide kbd').allTextContents();assert.deepEqual(guide,['Q','E','R','F']);
      assert.ok((await page.locator('.hint').textContent()).includes('N'));await page.getByRole('button',{name:'开始游戏'}).click();
      const details=[];
      for(const kind of ['melee','ranged','boss'])for(const key of ['e','f']) {
        await page.evaluate(kind=>{
          const b=BattleGame;b.Game.handleCommand('PAUSE');b.Game.handleCommand('RESTART');const w=b.Game.session.world;
          w.enemies=[];w.wave.phase='BOSS';w.player.pos={x:140,y:100};
          const enemy=b.Entities.createEnemy(kind,kind==='boss'?null:1,{x:830,y:100},w);enemy.hp=enemy.maxHp=200;w.enemies.push(enemy);
        },kind);
        const box=await page.locator('#arena').boundingBox();await page.mouse.move(box.x+830/960*box.width,box.y+100/640*box.height);
        await press(key);
        const hit=await page.evaluate(()=>{
          const b=BattleGame,w=b.Game.session.world,e=w.enemies[0];let steps=0;
          while(e.hp===200&&steps++<125)b.test.step(1);
          const result={hp:e.hp,alert:e.alertRemaining,x:e.pos.x};b.test.step(60);
          return {...result,state:e.aiState,newX:e.pos.x};
        });
        assert.equal(hit.hp,key==='e'?185:150);assert.equal(hit.alert,6);assert.equal(hit.state,'CHASE');assert.ok(hit.newX<hit.x);details.push({kind,key,...hit});
      }
      await press('p');const before=await snap();await press('r');assert.deepEqual(await snap(),before);await press('n');const fresh=await snap();assert.equal(fresh.state,'PLAYING');assert.equal(fresh.world.tick,0);assert.ok(fresh.world.enemies.every(e=>e.alertRemaining===0));
      return details;
    });
    await check('B08','normal game has no debug API',async()=>{await page.goto(base);assert.equal(await page.evaluate(()=>BattleGame.test),undefined);});
    await check('B09','no browser runtime or console errors',async()=>{assert.deepEqual(errors,[]);});
    await context.close();
    fs.writeFileSync(path.join(output,'browser-results.json'),JSON.stringify({date:new Date().toISOString(),browser:await browser.version(),viewport:{width:1200,height:900},results,errors},null,2));
  }finally{if(browser)await browser.close();await new Promise(resolve=>server.close(resolve));}
  if(results.some(r=>r.status==='FAIL'))process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1;});
