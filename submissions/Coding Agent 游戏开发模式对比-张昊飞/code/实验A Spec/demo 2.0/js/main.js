(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,I=B.Input;
  const params=new URLSearchParams(window.location.search),debug=params.get('debug')==='1',manual=debug&&params.get('manual')==='1';
  const session={state:'TUTORIAL',world:null,accumulator:0,lastFrameTime:null,input:I.state,presentationOptions:{reduceMotion:false}};
  let fatalError=false;
  const canvas=document.getElementById('arena'),overlay=document.getElementById('overlay');
  const tutorial=document.getElementById('tutorial'),panel=document.getElementById('status-panel'),resume=document.getElementById('resume');
  const el=id=>document.getElementById(id);
  const text=(id,value)=>{const node=el(id);if(node.textContent!==String(value))node.textContent=String(value);};
  const width=(id,value)=>{const node=el(id),str=value+'%';if(node.style.width!==str)node.style.width=str;};
  const time=seconds=>`${Math.floor(seconds/60).toString().padStart(2,'0')}:${Math.floor(seconds%60).toString().padStart(2,'0')}`;
  function resetTime(){session.accumulator=0;session.lastFrameTime=null;I.clear();}
  function pauseForError(error){fatalError=true;session.state='PAUSED';resetTime();updateUI();el('error').hidden=false;el('error').textContent='运行错误：'+error.message;console.error(error);}
  function updateHUD() {
    const w=session.world,p=w?.player;
    text('hud-hp',p?`${Math.ceil(p.hp)} / ${p.maxHp}`:'150 / 150');width('hp-fill',p?p.hp/p.maxHp*100:100);
    const phase=w?.wave;
    const stage=!w?'等待接入':phase.phase==='INTERMISSION'?(phase.waveNumber===3?'最终守卫接入':'WAVE 0'+(phase.waveNumber+1)+' / 重装信号')+' '+(Math.ceil(phase.transitionRemaining*10)/10).toFixed(1)+'s':phase.phase==='BOSS'||phase.phase==='COMPLETE'?'Boss 战 / 棱镜典狱':`第 ${phase.waveNumber} / 3 波`;
    text('hud-stage',stage);text('hud-enemies',w?`剩余敌人 ${w.enemies.length}`:'清理三波 · 挑战典狱');
    const count=p?.combo.hitCount||0;text('combo-count',count);text('combo-bonus','增伤 +'+Math.min(Math.floor(count/3),5)*5+'%');width('combo-fill',p?p.combo.remaining/(C.playerCombat.comboTicks*C.timings.STEP)*100:0);
    const boss=w?.enemies.find(e=>e.kind==='boss');text('boss-title',boss?'棱镜典狱 / PRISM WARDEN':'核心通道 / STANDBY');text('boss-value',boss?`${Math.ceil(boss.hp)} / ${boss.maxHp}`:'');
    text('boss-phase',boss?(boss.transitionUntilTick!==null?'过载转换':w.tick<boss.introUntilTick?'守卫接入':boss.phase===2?'阶段 2 · 过载':'阶段 1'):'');width('boss-fill',boss?boss.hp/boss.maxHp*100:0);
    for(const id of ['meleeBasic','rangedBasic','meleeSkill','rangedSkill','dash']) {
      const remaining=p?(id==='dash'?p.dash.cooldownRemaining:p.cooldowns[id]):0;
      text('cooldown-'+id,remaining===0?'就绪':(Math.ceil(remaining*10)/10).toFixed(1)+'s');
      const active=p?B.Combat.busy(w,p):null;
      const max=id==='dash'?C.dash.cooldown:id==='meleeBasic'?(active?.definitionId==='meleeBasic'?active.cooldown:C.playerCombat.qStages[Math.max(0,(p?.qNextStage||1)-1)].cooldown):C.attacks[id].cooldown;
      const card=el('card-'+id),value=Math.min(100,remaining/max*100).toFixed(2)+'%';
      if(card.style.getPropertyValue('--cooldown')!==value)card.style.setProperty('--cooldown',value);
      card.classList.toggle('cooling',remaining>0);
    }
    text('q-stage','下一斩 '+(p?.qNextStage||1));width('q-chain',p?p.qChainRemaining/(C.playerCombat.chainTicks*C.timings.STEP)*100:0);
    text('timer',time(w?.simTime||0));text('quality-state',session.presentationOptions.reduceMotion?'减少动态':'标准动态');
  }
  function updateUI() {
    const state=session.state,terminal=state==='VICTORY'||state==='DEFEAT';
    overlay.hidden=state==='PLAYING';tutorial.hidden=state!=='TUTORIAL';panel.hidden=state==='PLAYING'||state==='TUTORIAL';resume.hidden=state!=='PAUSED'||fatalError;
    const copy={PAUSED:['已暂停','火线已冻结。保持节奏，准备好后继续。'],VICTORY:['胜利','典狱核心失联。三重防线已全部突破。'],DEFEAT:['失败','棱机信号中断。利用预警与掩体，重新接入。']};
    if(copy[state]){text('status-title',copy[state][0]);text('status-description',copy[state][1]);}
    el('result-stats').hidden=!terminal;
    if(terminal){const w=session.world,s=w.stats;text('result-time',time(w.simTime));text('result-kills',`${s.kills} / ${s.eliteKills}`);text('result-combo',s.peakHitCount);text('result-critical',s.criticalSuccessfulCasts);text('result-damage',Number(s.damageTaken.toFixed(2)));}
    updateHUD();
  }
  function handleCommand(command) {
    const state=session.state,start=command==='START'&&state==='TUTORIAL',restart=command==='RESTART'&&['PAUSED','VICTORY','DEFEAT'].includes(state);
    if(start||restart) {
      try{const world=B.Entities.createWorld(C,C.seed);session.world=world;fatalError=false;session.state='PLAYING';resetTime();el('error').hidden=true;}
      catch(error){pauseForError(error);return;}
    } else if((command==='TOGGLE_PAUSE'||command==='PAUSE')&&state==='PLAYING'){session.state='PAUSED';resetTime();}
    else if((command==='TOGGLE_PAUSE'||command==='RESUME')&&state==='PAUSED'&&!fatalError){session.state='PLAYING';resetTime();}
    updateUI();
  }
  function singleStep() {
    if(session.state!=='PLAYING')return;
    const result=B.World.update(session.world,I.consumeStep(),C.timings.STEP,session.presentationOptions);
    if(result){session.state=result;resetTime();updateUI();}
  }
  function frame(now) {
    try {
      if(session.state==='PLAYING'&&!manual) {
        const delta=session.lastFrameTime===null?0:Math.max(0,Math.min(C.timings.maxFrame,(now-session.lastFrameTime)/1000));session.accumulator+=delta;
        let count=0;while(session.accumulator+1e-9>=C.timings.STEP&&count<C.timings.maxSteps&&session.state==='PLAYING'){session.accumulator=Math.max(0,session.accumulator-C.timings.STEP);singleStep();count++;}
      } else session.accumulator=0;
      session.lastFrameTime=now;B.Renderer.draw(canvas,session.world,session.state,session.presentationOptions);updateHUD();
    } catch(error){pauseForError(error);}
    window.requestAnimationFrame(frame);
  }
  B.Game={session,handleCommand};
  if(debug) {
    B.test={snapshot:()=>JSON.parse(JSON.stringify({state:session.state,world:session.world},(key,value)=>value instanceof Set?[...value].sort():Array.isArray(value)&&value.every(v=>v&&typeof v.id==='number')?value.slice().sort((a,b)=>a.id-b.id):value))};
    if(manual)B.test.step=(n=1)=>{if(!Number.isInteger(n)||n<0||n>100000)throw new RangeError('步数必须为0到100000的整数');for(let i=0;i<n;i++)singleStep();updateHUD();};
  }
  I.attach(handleCommand);
  el('start').addEventListener('click',()=>handleCommand('START'));resume.addEventListener('click',()=>handleCommand('RESUME'));el('restart').addEventListener('click',()=>handleCommand('RESTART'));el('pause').addEventListener('click',()=>handleCommand('TOGGLE_PAUSE'));
  for(const id of ['reduce-motion-tutorial','reduce-motion-pause'])el(id).addEventListener('change',event=>{
    session.presentationOptions.reduceMotion=!!event.target.checked;for(const other of ['reduce-motion-tutorial','reduce-motion-pause'])el(other).checked=session.presentationOptions.reduceMotion;updateHUD();
  });
  updateUI();window.requestAnimationFrame(frame);
})();
