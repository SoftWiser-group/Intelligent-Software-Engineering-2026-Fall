const clamp = value => Math.max(0, Math.min(100, value));
const drains = {
  rest: {food:.18,water:.20},
  fishing: {food:.22,water:.24},
  rowing: {food:.27,water:.24}
};
const recipes = {
  oar: {wood:2,plastic:0,name:'船桨'},
  fire: {wood:2,plastic:0,name:'篝火'},
  filter: {wood:2,plastic:1,name:'海水过滤器'},
  generator: {wood:2,plastic:1,name:'电鳗发电机'},
  salvage: {wood:2,plastic:1,name:'打捞钩'},
  detector: {metal:2,plastic:1,name:'探测器'}
};
const consumableAliases={food:'fish',cooked:'cookedFish',water:'freshwater'};

export class Survival {
  #slots;
  #stored = {workbench:[],fire:[],filter:[],generator:[],salvage:[],detector:[]};
  #detector = null;

  constructor(slots=[]) {
    this.#slots=slots;
    this.life=100; this.comfort=50; this.food=80; this.water=80;
    this.inventory={wood:0,plastic:0,fish:0,cookedFish:0,chest:0,freshwater:0,rod:1,oar:0,workbench:0,fire:0,filter:0,generator:0,salvage:0,detector:0,metal:0};
    this.power=0; this.detectorOn=false;
    this.exhausted={food:0,water:0}; this.failed=false;
    this.message='从背包选钓竿开始钓鱼，在工作台制作船桨。';
  }
  update(dt,activity='rest') {
    const rates=Object.entries(drains[activity]);
    const hasFire=this.#slots.some(slot=>slot.building?.kind==='fire');
    let remaining=Math.max(0,dt);
    while(remaining>1e-9&&!this.failed) {
      let step=Math.min(remaining,1/120);
      for(const [key,rate] of rates) {
        if(this[key]>0) step=Math.min(step,this[key]/rate);
        else if(this.exhausted[key]<30) step=Math.min(step,30-this.exhausted[key]);
      }
      const damage=(this.food===0&&this.exhausted.food>=30)||(this.water===0&&this.exhausted.water>=30);
      const low=this.life<35||this.food<25||this.water<25;
      const high=!low&&(this.food>=75||this.water>=75);
      const c=this.comfort/100;
      const restComfort=low?-(.18+.42*c):high?.18+.42*(1-c):0;
      this.comfort=clamp(this.comfort+(restComfort+(hasFire?.30*(1-c):0))*step);
      this.life=clamp(this.life+(damage?-2.5:(this.comfort<=25?0:.8*(this.comfort-25)/75))*step);
      for(const [key,rate] of rates) {
        if(this[key]===0) {this.exhausted[key]+=step;if(Math.abs(this.exhausted[key]-30)<1e-10)this.exhausted[key]=30;}
        else {this[key]=Math.max(0,this[key]-rate*step);if(this[key]<1e-10)this[key]=0;}
      }
      if(this.life<=0)this.failed=true;
      remaining-=step;
    }
    this.advanceWork(Math.max(0,dt)-remaining);
    if(this.failed)this.message='生命耗尽，游戏结束。';
  }
  advanceWork(seconds) {
    let depleted=false;
    const generation=this.#slots.filter(slot=>slot.building?.kind==='generator'&&slot.building.enabled).length*4;
    if(this.detectorOn&&!this.#slots.some(slot=>slot.building===this.#detector)) {
      this.disablePower(this.#detector);
    }
    const rate=generation-(this.detectorOn?6:0);
    if(this.detectorOn&&rate<0&&this.power+rate*seconds<=0) {
      const afterDepletion=seconds-this.power/-rate;
      this.power=clamp(generation*afterDepletion);
      this.disablePower(this.#detector);
      depleted=true;
    } else this.power=clamp(this.power+rate*seconds);
    for(const {building} of this.#slots) {
      if(building?.state!=='working')continue;
      building.progress=Math.min(building.duration,building.progress+seconds);
      if(building.progress<building.duration-1e-9)continue;
      building.progress=building.duration;
      if(building.kind==='filter') {
        building.state='ready';
        this.message='淡水已过滤，请取出。';
      } else {
        building.state='idle'; building.progress=0; building.duration=0;
        this.inventory.cookedFish++;
        this.message='烤鱼已放进背包。';
      }
    }
    if(depleted)this.message='电量耗尽，探测器已关闭。';
  }
  get sleepCost() {
    const comfort=this.comfort/100;
    return {food:7-4*comfort,water:6-3*comfort};
  }
  get canSleep() {
    const cost=this.sleepCost;
    return !this.failed&&this.food>=cost.food&&this.water>=cost.water;
  }
  sleep(seconds) {
    if(!this.canSleep)return false;
    const cost=this.sleepCost;
    this.food-=cost.food;
    this.water-=cost.water;
    const before=this.life;
    if(this.life<50) this.life=clamp(this.life+10+16*this.comfort/100);
    const detectorWasOn=this.detectorOn;
    this.advanceWork(seconds);
    const depleted=detectorWasOn&&!this.detectorOn;
    const recovered=Math.round(this.life-before);
    this.message=(recovered?`睡了半天，恢复 ${recovered} 点生命。`:'睡了半天。')+(depleted?'电量耗尽，探测器已关闭。':'');
    return true;
  }
  craft(kind,workbench) {
    if(this.failed||!Object.hasOwn(recipes,kind)||(kind==='oar'&&this.inventory.oar))return false;
    if(workbench?.kind!=='workbench'||!this.#slots.some(slot=>slot.building===workbench))return false;
    const {name,...materials}=recipes[kind];
    const inventory=this.inventory;
    const labels={wood:'木板',plastic:'塑料片',metal:'金属片'};
    if(Object.entries(materials).some(([key,amount])=>inventory[key]<amount)) {
      this.message=`缺少${Object.entries(materials).map(([key,amount])=>`${labels[key]} ${Math.max(0,amount-inventory[key])}`).join('、')}。`;
      return false;
    }
    for(const [key,amount] of Object.entries(materials))inventory[key]-=amount;
    if(kind==='oar')inventory.oar++;
    else this.storeBuilding({kind,state:'idle',progress:0,duration:0});
    this.message=`${name}已放进背包。`;
    return true;
  }
  disablePower(building) {
    if(building?.kind==='generator'||building?.kind==='detector')building.enabled=false;
    if(building===this.#detector) {this.detectorOn=false;this.#detector=null;}
  }
  togglePower(slot,kind) {
    const building=slot?.building;
    if(this.failed||!this.#slots.includes(slot)||building?.kind!==kind||!['generator','detector'].includes(kind))
      return {ok:false,message:'设备不可用。'};
    if(kind==='generator') {
      building.enabled=!building.enabled;
      this.message=building.enabled?'发电机已开启。':'发电机已关闭。';
    } else if(this.detectorOn) {
      if(this.#detector!==building)return {ok:false,message:'已有探测器开启。'};
      this.disablePower(building); this.message='探测器已关闭。';
    } else {
      if(this.power<=0)return {ok:false,message:'电量不足，无法开启探测器。'};
      this.detectorOn=true; this.#detector=building; building.enabled=true; this.message='探测器已开启。';
    }
    return {ok:true,message:this.message};
  }
  storeBuilding(building) {
    this.disablePower(building);
    this.#stored[building.kind].push(building);
    this.inventory[building.kind]++;
  }
  takeBuilding(kind) {
    if(this.failed||!Object.hasOwn(this.#stored,kind))return null;
    const building=this.#stored[kind].pop();
    if(!building)return null;
    this.inventory[kind]--;
    return building;
  }
  useBuilding(building,action) {
    if(this.failed||!building||!this.#slots.some(slot=>slot.building===building))return false;
    if(building.kind==='filter'&&action==='claim'&&building.state==='ready') {
      this.inventory.freshwater++;
      building.state='idle'; building.progress=0; building.duration=0;
      this.message='取出了 1 份淡水。';
      return true;
    }
    if(building.state!=='idle')return false;
    const filter=building.kind==='filter'&&action==='fill';
    const cook=building.kind==='fire'&&action==='cook'&&this.inventory.fish>0;
    if(!filter&&!cook)return false;
    if(cook)this.inventory.fish--;
    building.state='working';
    building.progress=0;
    building.duration=(filter?8:5)/(.8+.4*this.comfort/100);
    this.message=filter?'已装入海水，正在过滤。':'正在烤鱼。';
    return true;
  }
  discard(kind) {
    if(this.failed||!['wood','plastic','metal','chest'].includes(kind)||!this.inventory[kind])return false;
    this.inventory[kind]--;
    this.message='已丢弃 1 份材料。';
    return true;
  }
  consume(kind) {
    if(this.failed)return false;
    if(Object.hasOwn(consumableAliases,kind))kind=consumableAliases[kind];
    if(!['fish','cookedFish','freshwater'].includes(kind))return false;
    const food=kind!=='freshwater', key=food?'food':'water';
    if(!this.inventory[kind]||this[key]>=100) {
      this.message=!this.inventory[kind]?`没有${food?'鱼':'淡水'}。`:`${food?'饱食度':'水分'}已满。`;
      return false;
    }
    this.inventory[kind]--;
    const amount=(kind==='cookedFish'?48:food?32:38)*(1.2-.4*this.comfort/100);
    this[key]=clamp(this[key]+amount);
    this.exhausted[key]=0;
    this.message=`${food?'饱食度':'水分'}恢复至 ${Math.round(this[key])}。`;
    return true;
  }
}
