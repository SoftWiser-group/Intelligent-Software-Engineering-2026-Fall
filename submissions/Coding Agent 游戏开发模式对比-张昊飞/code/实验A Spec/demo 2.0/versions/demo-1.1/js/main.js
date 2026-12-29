(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,I=B.Input;
  const params=new URLSearchParams(window.location.search),debug=params.get('debug')==='1',manual=debug&&params.get('manual')==='1';
  const session={state:'TUTORIAL',world:null,accumulator:0,lastFrameTime:null,input:I.state};
  let fatalError=false;
  const canvas=document.getElementById('arena'),overlay=document.getElementById('overlay');
  const tutorial=document.getElementById('tutorial'),panel=document.getElementById('status-panel');
  const resume=document.getElementById('resume'),title=document.getElementById('status-title'),description=document.getElementById('status-description');
  function resetTime() {session.accumulator=0;session.lastFrameTime=null;I.clear();}
  function pauseForError(error) {
    fatalError=true;session.state='PAUSED';resetTime();updateUI();
    const el=document.getElementById('error');
    el.hidden=false;el.textContent='运行错误：'+error.message;
    console.error(error);
  }
  function updateUI() {
    const state=session.state;
    overlay.hidden=state==='PLAYING';tutorial.hidden=state!=='TUTORIAL';panel.hidden=state==='PLAYING'||state==='TUTORIAL';resume.hidden=state!=='PAUSED'||fatalError;
    const copy={PAUSED:['已暂停','围场已静止。准备好后继续战斗。'],VICTORY:['胜利','围场守卫已被击败。你完成了三波突围。'],DEFEAT:['失败','生命耗尽。调整走位，准备下一次挑战。']};
    if(copy[state]){title.textContent=copy[state][0];description.textContent=copy[state][1];}
  }
  function handleCommand(command) {
    const state=session.state;
    const start=command==='START'&&state==='TUTORIAL';
    const restart=command==='RESTART'&&['PAUSED','VICTORY','DEFEAT'].includes(state);
    if(start||restart) {
      try {
        // Build completely before replacing the old World. Failed spawning must never look like a cleared wave.
        const world=B.Entities.createWorld(C,C.seed);
        session.world=world;fatalError=false;session.state='PLAYING';resetTime();document.getElementById('error').hidden=true;
      } catch(error) {pauseForError(error);return;}
    }
    else if((command==='TOGGLE_PAUSE'||command==='PAUSE')&&state==='PLAYING') {session.state='PAUSED';resetTime();}
    else if((command==='TOGGLE_PAUSE'||command==='RESUME')&&state==='PAUSED'&&!fatalError) {session.state='PLAYING';resetTime();}
    updateUI();
  }
  function singleStep() {
    if(session.state!=='PLAYING') return;
    const result=B.World.update(session.world,I.consumeStep(),C.timings.STEP);
    if(result){session.state=result;resetTime();updateUI();}
  }
  function frame(now) {
    try {
      if(session.state==='PLAYING'&&!manual) {
        const delta=session.lastFrameTime===null?0:Math.max(0,Math.min(C.timings.maxFrame,(now-session.lastFrameTime)/1000));
        session.accumulator+=delta;
        let count=0;
        while(session.accumulator+1e-9>=C.timings.STEP && count<C.timings.maxSteps && session.state==='PLAYING') {
          session.accumulator=Math.max(0,session.accumulator-C.timings.STEP);singleStep();count++;
        }
      } else session.accumulator=0;
      session.lastFrameTime=now;B.Renderer.draw(canvas,session.world,session.state);
    } catch(error) {
      pauseForError(error);
    }
    window.requestAnimationFrame(frame);
  }
  B.Game={session,handleCommand};
  if(debug) {
    B.test={snapshot:()=>JSON.parse(JSON.stringify({state:session.state,world:session.world},(key,value)=>
      value instanceof Set?[...value].sort():Array.isArray(value)&&value.every(v=>v&&typeof v.id==='number')?value.slice().sort((a,b)=>a.id-b.id):value))};
    if(manual) B.test.step=(n=1)=>{if(!Number.isInteger(n)||n<0||n>100000) throw new RangeError('步数必须为0到100000的整数');for(let i=0;i<n;i++)singleStep();};
  }
  I.attach(handleCommand);
  document.getElementById('start').addEventListener('click',()=>handleCommand('START'));
  resume.addEventListener('click',()=>handleCommand('RESUME'));
  document.getElementById('restart').addEventListener('click',()=>handleCommand('RESTART'));
  updateUI();window.requestAnimationFrame(frame);
})();
