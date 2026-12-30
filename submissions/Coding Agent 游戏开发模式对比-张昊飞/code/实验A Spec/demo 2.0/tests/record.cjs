const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),{spawnSync}=require('node:child_process');
const {createServer}=require('../tools/serve.cjs');
const output=path.resolve(__dirname,'../test-results/advanced'),folder=path.join(output,'recording-frames');
const ffmpeg=process.env.FFMPEG_PATH||'E:/Software/JianyingPro/11.7.0.14652/ffmpeg.exe';
(async()=>{
  const server=createServer();await new Promise(r=>server.listen(0,'127.0.0.1',r));let browser;const report={date:new Date().toISOString(),mode:'automatic real-time rAF; staged production-factory scenes; keyboard and mouse actions; no speed-up or post-added effects',scenes:[],frames:0,errors:[]};
  try {
    fs.mkdirSync(folder,{recursive:true});browser=await chromium.launch({executablePath:process.env.BROWSER_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});const page=await browser.newPage({viewport:{width:1200,height:1080},deviceScaleFactor:1});page.on('pageerror',e=>report.errors.push(e.message));
    await page.goto('http://127.0.0.1:'+server.address().port+'/?debug=1');await page.locator('#start').click();const client=await page.context().newCDPSession(page),frames=[];
    client.on('Page.screencastFrame',event=>{client.send('Page.screencastFrameAck',{sessionId:event.sessionId}).catch(()=>{});const filename='frame_'+String(frames.length).padStart(5,'0')+'.jpg';fs.writeFileSync(path.join(folder,filename),Buffer.from(event.data,'base64'));frames.push({filename,time:event.metadata.timestamp});});
    async function scene(name) {
      report.scenes.push({name,elapsedMs:Date.now()-started});
      await page.evaluate(name=>{const b=BattleGame,C=b.Config,w=b.Entities.createWorld(C,C.seed);w.enemies=[];w.wave.phase=name==='boss'?'BOSS':'NORMAL';w.wave.waveNumber=name==='boss'?3:name==='elites'?2:1;w.player.pos={x:220,y:140};
        const add=(kind,pos,variant='normal')=>{const e=b.Entities.createEnemy(kind,variant==='elite'?2:kind==='boss'?null:1,pos,w,variant);w.enemies.push(e);return e;};
        if(name==='player'){const e=add('melee',{x:270,y:140});e.hp=e.maxHp=1000;e.moveSpeed=0;e.attackRemaining=60;}
        if(name==='elites'){w.player.pos={x:350,y:140};const e=add('melee',{x:200,y:140},'elite');e.specialRemaining=0;const r=add('ranged',{x:620,y:140},'elite');r.specialRemaining=0;}
        if(name==='boss'){w.player.pos={x:680,y:320};const e=add('boss',{x:800,y:320});e.hp=331;e.introUntilTick=0;e.fanRemaining=0;}
        b.Game.session.world=w;b.Game.session.state='PLAYING';b.Game.session.accumulator=0;b.Game.session.lastFrameTime=null;b.Input.clear();b.Game.handleCommand('RESUME');
      },name);
    }
    const aim=async(x,y)=>{const r=await page.locator('#arena').boundingBox();await page.mouse.move(r.x+x/960*r.width,r.y+y/640*r.height);};
    const wait=ms=>page.waitForTimeout(ms),press=key=>page.keyboard.press(key);
    const started=Date.now();await scene('player');await client.send('Page.startScreencast',{format:'jpeg',quality:85,maxWidth:1200,maxHeight:1080,everyNthFrame:2});
    await aim(270,140);await press('q');await wait(280);await press('q');await wait(280);await press('q');await wait(500);await press('r');await wait(500);await press('f');await wait(950);
    await page.keyboard.down('d');await press('Space');await wait(300);await page.keyboard.up('d');await page.keyboard.down('s');await wait(650);await page.keyboard.up('s');await aim(270,140);await press('e');await wait(1500);
    await scene('elites');await aim(200,140);await page.keyboard.down('s');await wait(850);await page.keyboard.up('s');await wait(550);await page.keyboard.down('a');await press('e');await wait(500);await page.keyboard.up('a');await aim(300,150);await press('f');await wait(900);await press('e');await wait(600);await page.keyboard.down('d');await press('Space');await wait(300);await page.keyboard.up('d');await wait(1300);
    await scene('boss');await aim(800,320);await wait(850);await press('e');await wait(400);await page.keyboard.down('s');await wait(700);await page.keyboard.up('s');await wait(1000);await page.keyboard.down('a');await press('f');await wait(650);await page.keyboard.up('a');await aim(800,320);await press('e');await wait(1100);await page.keyboard.down('d');await press('Space');await wait(300);await page.keyboard.up('d');await wait(1000);await press('p');report.scenes.push({name:'pause',elapsedMs:Date.now()-started});await wait(2200);await press('p');await wait(1500);
    const elapsed=Date.now()-started;if(elapsed<29000)await wait(29000-elapsed);await client.send('Page.stopScreencast');await wait(200);
    const concat=[];for(let i=0;i<frames.length;i++){concat.push("file '"+frames[i].filename+"'");if(i+1<frames.length)concat.push('duration '+Math.max(0.001,frames[i+1].time-frames[i].time).toFixed(6));}
    fs.writeFileSync(path.join(folder,'frames.txt'),concat.join('\n'));const video=path.join(output,'demo2-browser-30s.mp4');
    const result=spawnSync(ffmpeg,['-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i','frames.txt','-fps_mode','vfr','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','20','-b:v','0','-bf','0','-pix_fmt','yuv420p',video],{cwd:folder,encoding:'utf8',windowsHide:true});
    if(result.status!==0)throw new Error(result.stderr||result.error?.message||'Video encode failed');
    report.frames=frames.length;report.durationSeconds=frames.length>1?frames[frames.length-1].time-frames[0].time:0;report.browser=await browser.version();report.video=path.basename(video);report.status=report.errors.length===0&&report.durationSeconds>=20&&report.durationSeconds<=40?'PASS':'FAIL';
    // Only our generated frame directory, verified to remain inside this test output, may be removed.
    if(path.resolve(folder)!==path.resolve(output,'recording-frames')||!path.resolve(folder).startsWith(path.resolve(output)+path.sep))throw new Error('Frame cleanup path escaped test output');
    fs.rmSync(folder,{recursive:true,force:true});console.log(JSON.stringify(report));if(report.status!=='PASS')process.exitCode=1;
  }catch(e){report.status='FAIL';report.error=e.stack;console.error(e);process.exitCode=1;}
  finally{fs.writeFileSync(path.join(output,'recording-results.json'),JSON.stringify(report,null,2));if(browser)await browser.close();await new Promise(r=>server.close(r));}
})().catch(e=>{console.error(e);process.exitCode=1;});
