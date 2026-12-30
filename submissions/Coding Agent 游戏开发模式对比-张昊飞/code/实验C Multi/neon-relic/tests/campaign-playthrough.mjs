import { writeFileSync } from 'node:fs';
import { loadGame } from './vm-harness.mjs';

const { api } = loadGame();
api.start(42);
const route = [[160,100],[960,100],[960,600],[160,600]];
const stages=[];
for(let stage=1;stage<=3;stage++){
  let corner=0;
  for(let frame=0;frame<60*180&&['playing','bossDying'].includes(api.state.mode);frame++){
    const s=api.state,p=s.player,goal=route[corner];
    if(Math.hypot(p.x-goal[0],p.y-goal[1])<30)corner=(corner+1)%route.length;
    api.actions.move(goal[0]-p.x,goal[1]-p.y);
    const target=s.enemies.filter(e=>e.hp>0).sort((a,b)=>Math.hypot(a.x-p.x,a.y-p.y)-Math.hypot(b.x-p.x,b.y-p.y))[0];
    if(target){api.actions.aim(target.x,target.y);api.actions.ranged();api.actions.pierce();api.actions.melee();api.actions.whirlwind();}
    api.step(1/60);
  }
  stages.push({level:api.state.levelId,mode:api.state.mode,time:api.state.time,hp:api.state.player.hp,maxHp:api.state.player.maxHp,kills:api.state.kills,firstClear:api.state.rewardResult?.firstClear??false});
  if(api.state.mode!=='victory'||stage===3)break;
  api.nextLevel();
}
const result={environment:'Node VM + DOM/Canvas/localStorage stubs; no real-browser or human-play claim',seed:42,strategy:'same four perimeter waypoints in all stages; aim nearest living enemy; attempt all four attacks respecting real cooldowns; no debug damage/HP/invulnerability/state mutation',perStageLimitSeconds:180,completed:stages.length===3&&stages.every(s=>s.mode==='victory'),stages,permanentStats:api.progression.getPlayerStats(),save:api.progression.getSnapshot()};
writeFileSync(new URL('./campaign-playthrough.json',import.meta.url),JSON.stringify(result,null,2));
console.log(JSON.stringify(result,null,2));
if(!result.completed)process.exitCode=1;
