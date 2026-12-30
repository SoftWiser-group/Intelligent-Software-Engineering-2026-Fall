const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createServer}=require('../tools/serve.cjs');
const output=path.resolve(__dirname,'../test-results/advanced'),shots=path.join(output,'visual');fs.mkdirSync(shots,{recursive:true});
(async()=>{
  const server=createServer();await new Promise(r=>server.listen(0,'127.0.0.1',r));let browser;const manifest={date:new Date().toISOString(),viewport:{width:1200,height:1080},dpr:1,shots:[],checks:[],errors:[]};
  try {
    browser=await chromium.launch({executablePath:process.env.BROWSER_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});manifest.browser=await browser.version();
    const page=await browser.newPage({viewport:manifest.viewport,deviceScaleFactor:1});page.on('pageerror',e=>manifest.errors.push(e.message));
    async function capture(name,native=true) {
      await page.evaluate(()=>{const b=BattleGame;b.Renderer.draw(document.getElementById('arena'),b.Game.session.world,b.Game.session.state,b.Game.session.presentationOptions);});
      await page.waitForTimeout(35);await page.screenshot({path:path.join(shots,name+'.png'),fullPage:true});
      const data=await page.evaluate(()=>{const b=BattleGame,w=b.Game.session.world;return {tick:w?.tick||0,state:b.Game.session.state,seed:w?.rngState,reduceMotion:b.Game.session.presentationOptions?.reduceMotion||false,canvas:document.getElementById('arena').toDataURL('image/png')};});
      if(native)fs.writeFileSync(path.join(shots,name+'-canvas.png'),Buffer.from(data.canvas.split(',')[1],'base64'));delete data.canvas;manifest.shots.push({name,...data});
    }
    // Baseline is served from the preserved, independently runnable checkout. No source/CSS modifications.
    for(const scene of ['arena','combat','boss']) {
      await page.goto('http://127.0.0.1:'+server.address().port+'/versions/demo-1.1/index.html?debug=1&manual=1');await page.locator('#start').click();
      if(scene==='combat'){await page.keyboard.press('r');await page.evaluate(()=>BattleGame.test.step(1));}
      if(scene==='boss')await page.evaluate(()=>{const b=BattleGame,w=b.Game.session.world;w.enemies=[];w.wave.phase='BOSS';const e=b.Entities.createEnemy('boss',null,{x:680,y:300},w);w.enemies.push(e);});
      await capture('baseline-'+scene);
    }
    await page.goto('http://127.0.0.1:'+server.address().port+'/?debug=1&manual=1');
    await page.evaluate(()=>{window.__nativeCombatRandom=BattleGame.Entities.nextCombatRandom;BattleGame.Entities.nextCombatRandom=()=>0.99;});
    await capture('01-tutorial-desktop');await page.setViewportSize({width:390,height:740});await capture('01-tutorial-small',false);await page.setViewportSize(manifest.viewport);await page.locator('#start').click();
    async function fixture(name,settings={}) {
      await page.evaluate(({name,settings})=>{
        const b=BattleGame,C=b.Config,E=b.Entities,s=b.Game.session;s.state='PLAYING';s.world=E.createWorld(C,C.seed);s.accumulator=0;s.lastFrameTime=null;b.Input.clear();s.presentationOptions.reduceMotion=false;
        const w=s.world;w.enemies=[];w.wave.phase='BOSS';w.player.pos={x:220,y:140};
        function add(kind,x,y,variant='normal') {const e=E.createEnemy(kind,variant==='elite'?2:kind==='boss'?null:1,{x,y},w,variant);e.moveSpeed=0;e.attackRemaining=e.specialRemaining=60;e.aiState='CHASE';if(kind==='boss'){e.introUntilTick=0;e.fanRemaining=e.lockRemaining=e.skillRemaining=60;}w.enemies.push(e);return e;}
        if(name==='arena'){w.player.pos={x:140,y:320};w.wave.phase='NORMAL';E.spawnStage(w);w.enemies.forEach(e=>{e.moveSpeed=0;e.attackRemaining=60;});}
        if(name==='roster'){w.player.pos={x:160,y:180};add('melee',310,180);add('ranged',650,180);add('melee',240,470,'elite');add('ranged',680,470,'elite');add('boss',810,320);}
        if(name==='target'){const e=add(settings.elite?'ranged':'melee',270,140,settings.elite?'elite':'normal');e.hp=e.maxHp=settings.hp||200;w.player.qNextStage=settings.stage||1;if(w.player.qNextStage>1)w.player.qChainRemaining=C.playerCombat.chainTicks*C.timings.STEP;}
        if(name==='dash')w.player.pos={x:220,y:140};
        if(name==='eliteM'){w.player.pos={x:350,y:140};const e=add('melee',200,140,'elite');e.moveSpeed=120;b.Combat.createEnemyAttack(w,e,'eliteMeleeDash');}
        if(name==='eliteR'){w.player.pos={x:450,y:140};const e=add('ranged',600,140,'elite');b.Combat.createEnemyAttack(w,e,'eliteRangedSpread');}
        if(name==='boss'){w.player.pos={x:680,y:320};const e=add('boss',800,320);e.phase=settings.phase||1;e.hp=settings.hp||600;if(settings.attack)b.Combat.createEnemyAttack(w,e,settings.attack);}
        if(name==='density') {
          w.player.pos={x:300,y:320};w.wave.phase='NORMAL';w.wave.waveNumber=3;E.spawnStage(w);
          const positions=[[220,200],[730,140],[170,320],[680,440],[330,500],[650,540],[140,500],[800,360]];
          w.enemies.forEach((e,i)=>{e.pos={x:positions[i][0],y:positions[i][1]};e.moveSpeed=0;e.attackRemaining=e.specialRemaining=60;});
          b.Combat.createEnemyAttack(w,w.enemies[2],'eliteMeleeDash');b.Effects.emit(w,{kind:'pulse',origin:{x:300,y:320}});
          // These use the production event/FX entry points; the density scene is explicitly a white-box arrangement.
          b.Effects.emit(w,{kind:'explosion',origin:{x:285,y:310},radius:72});b.Combat.tryPlayerAttack(w,'meleeSkill');b.Combat.applyDamageEvents(w,[{sourceId:w.player.id,attackId:E.id(w),targetId:w.enemies[0].id,amount:14,hitPos:w.enemies[0].pos},{sourceId:w.player.id,attackId:E.id(w),targetId:w.enemies[4].id,amount:21,critical:true,hitPos:w.enemies[4].pos}]);
          w.pickups.push(E.healthPack(w,{x:365,y:385}));
          const points=[[160,250],[200,275],[250,230],[300,225],[350,245],[365,300],[360,345],[345,400],[310,425],[260,410],[225,380],[180,345],[100,320],[120,390],[270,175],[330,185],[620,275],[650,300],[690,335],[720,365]];
          points.forEach(([x,y])=>w.projectiles.push({id:E.id(w),ownerId:w.enemies[1].id,team:'enemy',attackDefinitionId:'enemyRangedBasic',pos:{x,y},previousPos:{x:x+4,y:y+1},direction:{x:-1,y:0},speed:240,halfW:5,halfH:5,damage:8,lifeRemaining:2.5,removed:false,behavior:'direct',castId:null,groupId:null}));
        }
        b.Game.handleCommand('RESUME');
      },{name,settings});
    }
    await fixture('arena');await capture('02-arena-t000');await page.evaluate(()=>BattleGame.test.step(90));await capture('02-arena-t090');await page.evaluate(()=>BattleGame.test.step(90));await capture('02-arena-t180');
    await fixture('roster');await capture('03-roster-full');await page.setViewportSize({width:758,height:1080});assert.ok(Math.abs((await page.locator('#arena').boundingBox()).width-720)<1);await capture('03-roster-720');await page.setViewportSize(manifest.viewport);
    for(const [action,key,delay,stage]of [['q1','q',3,1],['q2','q',3,2],['q3','q',5,3],['r','r',6,1],['f','f',12,1]]) {
      await fixture('target',{stage});await page.keyboard.press(key);await page.evaluate(()=>BattleGame.test.step(1));await capture('04-player-actions-'+action+'-start');await page.evaluate(n=>BattleGame.test.step(n),delay);await capture('04-player-actions-'+action+'-release');
      await page.evaluate(()=>BattleGame.test.step(5));await capture('04-player-actions-'+action+'-recover');
    }
    await fixture('dash');await page.keyboard.down('d');await page.keyboard.press('Space');await page.evaluate(()=>BattleGame.test.step(1));await capture('04-player-actions-dash-start');await page.evaluate(()=>BattleGame.test.step(5));await capture('04-player-actions-dash-mid');await page.evaluate(()=>BattleGame.test.step(6));await page.keyboard.up('d');await capture('04-player-actions-dash-end');
    for(const kind of ['ordinary','critical','death','elite-death']) {
      await fixture('target',{hp:kind.includes('death')?18:200,elite:kind==='elite-death'});await page.evaluate(kind=>{BattleGame.Entities.nextCombatRandom=()=>kind==='critical'?0:0.99;},kind);await page.keyboard.press('q');await page.evaluate(()=>BattleGame.test.step(4));await capture('05-impact-'+kind);await page.evaluate(()=>BattleGame.test.step(9));await capture('05-impact-'+kind+'-later');
    }
    await fixture('target');await page.evaluate(()=>{const b=BattleGame,w=b.Game.session.world;b.Combat.applyDamageEvents(w,[{sourceId:w.enemies[0].id,attackId:9999,targetId:w.player.id,amount:10,hitPos:w.player.pos}]);});await capture('05-impact-player');
    await fixture('eliteM');await capture('06-elites-charge-start');await page.evaluate(()=>BattleGame.test.step(16));await capture('06-elites-charge-windup');await page.evaluate(()=>BattleGame.test.step(26));await capture('06-elites-charge-moving');await page.evaluate(()=>BattleGame.test.step(9));await capture('06-elites-charge-recovery');
    await fixture('eliteR');await capture('06-elites-spread-start');await page.evaluate(()=>BattleGame.test.step(15));await capture('06-elites-spread-windup');await page.evaluate(()=>BattleGame.test.step(15));await capture('06-elites-spread-fire');await page.evaluate(()=>BattleGame.test.step(10));await capture('06-elites-spread-flight');
    await page.evaluate(()=>{const w=BattleGame.Game.session.world;w.projectiles[1].pos={x:w.player.pos.x+18,y:w.player.pos.y};BattleGame.test.step(1);});await capture('06-elites-spread-consumed');
    for(const attack of ['bossFan','bossSlam']){await fixture('boss',{attack});await capture('07-boss-'+attack+'-start');await page.evaluate(n=>BattleGame.test.step(n),attack==='bossFan'?20:23);await capture('07-boss-'+attack+'-windup');await page.evaluate(n=>BattleGame.test.step(n),attack==='bossFan'?19:22);await capture('07-boss-'+attack+'-fire');if(attack==='bossFan'){await page.evaluate(()=>BattleGame.test.step(12));await capture('07-boss-bossFan-flight');}}
    await fixture('boss',{hp:331});await page.evaluate(()=>{const b=BattleGame,w=b.Game.session.world,e=w.enemies[0];b.Combat.applyDamageEvents(w,[{sourceId:w.player.id,attackId:b.Entities.id(w),targetId:e.id,amount:1,hitPos:e.pos}]);b.test.step(1);});await capture('07-boss-transition-00');await page.evaluate(()=>BattleGame.test.step(30));await capture('07-boss-transition-30');await page.evaluate(()=>BattleGame.test.step(30));await capture('07-boss-transition-60');
    await fixture('boss',{phase:2,attack:'bossLock'});await capture('07-boss-lock-00');await page.evaluate(()=>BattleGame.test.step(30));await capture('07-boss-lock-30');await page.evaluate(()=>BattleGame.test.step(29));await capture('07-boss-lock-59');await page.evaluate(()=>BattleGame.test.step(1));await capture('07-boss-lock-60');
    await fixture('boss',{phase:2,attack:'bossFan'});await page.evaluate(()=>BattleGame.test.step(36));await capture('07-boss-seven-bullets');await page.evaluate(()=>BattleGame.test.step(12));await capture('07-boss-seven-bullets-flight');
    await fixture('density');await page.evaluate(()=>BattleGame.test.step(6));const density=await page.evaluate(()=>{const w=BattleGame.Game.session.world;return {enemies:w.enemies.length,elite:w.enemies.filter(e=>e.variant==='elite').length,bullets:w.projectiles.length};});assert.deepEqual(density,{enemies:8,elite:4,bullets:20});
    await capture('08-density-standard');await page.setViewportSize({width:758,height:1080});assert.ok(Math.abs((await page.locator('#arena').boundingBox()).width-720)<1);await capture('08-density-standard-720');await page.setViewportSize(manifest.viewport);await page.evaluate(()=>BattleGame.Game.session.presentationOptions.reduceMotion=true);await capture('08-density-reduced');await page.setViewportSize({width:758,height:1080});await capture('08-density-reduced-720');await page.setViewportSize(manifest.viewport);manifest.checks.push({name:'density arrangement',...density});
    await fixture('target');await page.keyboard.press('r');await page.evaluate(()=>{BattleGame.test.step(3);const b=BattleGame,w=b.Game.session.world;b.Combat.applyDamageEvents(w,[{sourceId:99,attackId:99999,targetId:w.player.id,amount:1,hitPos:w.player.pos}]);b.test.step(1);});await page.keyboard.press('p');await capture('09-pause-before');const before=await page.evaluate(()=>({world:JSON.stringify(BattleGame.test.snapshot()),pixels:document.getElementById('arena').toDataURL()}));await page.waitForTimeout(5000);await capture('09-pause-after');const after=await page.evaluate(()=>({world:JSON.stringify(BattleGame.test.snapshot()),pixels:document.getElementById('arena').toDataURL()}));assert.deepEqual(after,before);manifest.checks.push({name:'pause 5 sec World and native Canvas exact equality',status:'PASS'});
    await page.locator('#reduce-motion-pause').check();const unchanged=await page.evaluate(()=>JSON.stringify(BattleGame.test.snapshot()));assert.equal(unchanged,before.world);await capture('09-pause-reduce-toggle');await page.locator('#resume').click();
    for(const wave of [1,2,3]){await fixture('arena');await page.evaluate(wave=>{const b=BattleGame,w=b.Game.session.world;w.enemies=[];w.wave.waveNumber=wave;b.Entities.spawnStage(w);},wave);await capture('10-hud-wave-'+wave);await page.evaluate(()=>{const w=BattleGame.Game.session.world;w.enemies.forEach(e=>e.hp=0);BattleGame.test.step(1);});await capture('10-hud-intermission-'+wave);}
    for(const result of ['victory','defeat']) {
      await fixture('boss',{hp:14});await page.evaluate(result=>{const b=BattleGame,w=b.Game.session.world,t=result==='victory'?w.enemies[0]:w.player;b.Combat.applyDamageEvents(w,[{sourceId:result==='victory'?w.player.id:99,attackId:99999,targetId:t.id,amount:9999,hitPos:t.pos}]);b.test.step(1);},result);await capture('10-hud-'+result);
    }
    await page.setViewportSize({width:390,height:740});await capture('10-hud-results-small',false);assert.deepEqual(manifest.errors,[]);manifest.status='PASS';
    console.log('Captured',manifest.shots.length,'screenshots plus native Canvas exports.');
  }catch(e){manifest.status='FAIL';manifest.error=e.stack;console.error(e);process.exitCode=1;}
  finally{fs.writeFileSync(path.join(output,'visual-results.json'),JSON.stringify(manifest,null,2));if(browser)await browser.close();await new Promise(r=>server.close(r));}
})().catch(e=>{console.error(e);process.exitCode=1;});
