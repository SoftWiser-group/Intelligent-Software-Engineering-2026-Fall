const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {createServer}=require('../tools/serve.cjs');
const output=path.resolve(__dirname,'../test-results/advanced');
(async()=>{
  const server=createServer();await new Promise(r=>server.listen(0,'127.0.0.1',r));let browser;
  const report={date:new Date().toISOString(),cpu:os.cpus()[0]?.model,logicalProcessors:os.cpus().length,platform:os.platform()+' '+os.release(),mode:'automatic rAF, DPR1, five-second warmup + sixty-second measurement',errors:[]};
  try {
    browser=await chromium.launch({executablePath:process.env.BROWSER_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});report.browser=await browser.version();
    const page=await browser.newPage({viewport:{width:1200,height:1080},deviceScaleFactor:1});page.on('pageerror',e=>report.errors.push(e.message));
    await page.goto('http://127.0.0.1:'+server.address().port+'/?debug=1');await page.locator('#start').click();
    report.gpu=await page.evaluate(()=>{const c=document.createElement('canvas'),gl=c.getContext('webgl');if(!gl)return 'unavailable';const e=gl.getExtension('WEBGL_debug_renderer_info');return e?gl.getParameter(e.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);});
    await page.evaluate(()=>{
      const b=BattleGame,w=b.Entities.createWorld();w.wave.waveNumber=3;w.wave.phase='BOSS';w.enemies=[];b.Entities.spawnStage(w);w.player.pos={x:300,y:320};w.player.hp=w.player.maxHp=100000;
      w.enemies.forEach(e=>{e.visionRadius=1000;e.alertRemaining=6;});const boss=b.Entities.createEnemy('boss',null,{x:760,y:320},w);boss.phase=2;boss.introUntilTick=0;boss.moveSpeed=75;boss.visionRadius=1000;w.enemies.push(boss);
      b.Game.session.world=w;b.Game.session.accumulator=0;b.Game.session.lastFrameTime=null;b.Input.clear();
      const m=window.__measure={active:false,costs:[],intervals:[],last:null,updateCost:0,updateSteps:0,maxParticles:0,maxProjectiles:0,maxEnemies:0};
      const update=b.World.update,draw=b.Renderer.draw,raf=window.requestAnimationFrame.bind(window);
      b.World.update=(world,...args)=>{const start=performance.now();if(world.tick%12===0)for(let i=0;i<6;i++)b.Effects.emit(world,{kind:'explosion',origin:{x:250+i*18,y:310+i*7},radius:72});const result=update(world,...args);if(m.active){m.updateCost+=performance.now()-start;m.updateSteps++;m.maxParticles=Math.max(m.maxParticles,world.fx.particles.length);m.maxProjectiles=Math.max(m.maxProjectiles,world.projectiles.length);m.maxEnemies=Math.max(m.maxEnemies,world.enemies.length);}return result;};
      b.Renderer.draw=(...args)=>{const start=performance.now();const result=draw(...args);if(m.active){m.costs.push(m.updateCost+performance.now()-start);m.updateCost=0;}return result;};
      window.requestAnimationFrame=callback=>raf(timestamp=>{if(m.active){if(m.last!==null)m.intervals.push(timestamp-m.last);m.last=timestamp;}callback(timestamp);});
    });
    await page.waitForTimeout(5000);await page.evaluate(()=>{window.__measure.active=true;window.__measure.last=null;});
    for(let i=0;i<6;i++){await page.waitForTimeout(10000);console.log('performance seconds',10*(i+1));}
    const data=await page.evaluate(()=>{const m=window.__measure;m.active=false;return {costs:m.costs,intervals:m.intervals,updateSteps:m.updateSteps,maxParticles:m.maxParticles,maxProjectiles:m.maxProjectiles,maxEnemies:m.maxEnemies,tick:BattleGame.Game.session.world.tick,state:BattleGame.Game.session.state};});
    const percentile=(values,p)=>{const sorted=values.slice().sort((a,b)=>a-b);return sorted[Math.min(sorted.length-1,Math.ceil(p*sorted.length)-1)];};
    Object.assign(report,{frames:data.costs.length,updateSteps:data.updateSteps,jsP95:percentile(data.costs,.95),jsP99:percentile(data.costs,.99),rafP95:percentile(data.intervals,.95),rafP99:percentile(data.intervals,.99),maxParticles:data.maxParticles,maxProjectiles:data.maxProjectiles,maxEnemies:data.maxEnemies,state:data.state,tick:data.tick});
    report.status=report.jsP95<=12&&report.jsP99<=20&&report.rafP95<=20&&report.frames>=3000&&report.errors.length===0&&report.state==='PLAYING'?'PASS':'FAIL';
    report.fixture='Stress only: eight wave-3 enemies + extra phase-2 Boss, vision1000, player HP100000; six real FX explosion events every12 ticks. Production config unchanged.';
    await page.screenshot({path:path.join(output,'performance-stress.png'),fullPage:true});console.log(JSON.stringify(report));if(report.status!=='PASS')process.exitCode=1;
  }catch(e){report.status='FAIL';report.error=e.stack;console.error(e);process.exitCode=1;}
  finally{fs.writeFileSync(path.join(output,'performance-results.json'),JSON.stringify(report,null,2));if(browser)await browser.close();await new Promise(r=>server.close(r));}
})().catch(e=>{console.error(e);process.exitCode=1;});
