/* DOM views, input and viewport budgeting. Tutorial and preferences never enter save data. */
(() => {
  'use strict';
  const M = window.NeonRelicModules = window.NeonRelicModules || {};
  M.installUI = function installUI(R) {
    const $ = R.$;
    function getThemeColor() {return ['menu','levelSelect'].includes(R.state.mode)?'#70f2ce':R.level.color;}
    function getAbilityMeta(stats=R.state.player) {
      const damage=base=>Math.round(base*stats.damageMultiplier);
      return {
        melee:{name:'弧光斩',damage:damage(stats.meleeDamage),baseDamage:stats.meleeDamage,cooldown:stats.meleeCooldown,radius:stats.meleeRadius,arc:Math.round(stats.meleeHalfAngle*360/Math.PI)},
        ranged:{name:'脉冲弹',damage:damage(stats.rangedDamage),baseDamage:stats.rangedDamage,cooldown:stats.rangedCooldown,speed:stats.rangedSpeed},
        whirlwind:{name:'离子旋风',damage:damage(stats.whirlwindDamage),baseDamage:stats.whirlwindDamage,cooldown:stats.whirlwindCooldown,radius:stats.whirlwindRadius},
        pierce:{name:'裂隙穿透',damage:damage(stats.pierceDamage),baseDamage:stats.pierceDamage,cooldown:stats.pierceCooldown,radius:stats.pierceRadius,speed:stats.pierceSpeed}
      };
    }
    function openSettings() {
      if(!['menu','paused'].includes(R.state.mode)||R.ui.tutorialOpen||R.ui.confirmNew||R.ui.settingsOpen)return false;
      R.ui.settingsOpen=true;R.lastMode='';syncUI();return true;
    }
    function closeSettings() {
      if(!R.ui.settingsOpen)return false;
      R.ui.settingsOpen=false;R.lastMode='';syncUI();return true;
    }
    function updateSettings(patch) {
      const result=R.settings.set(patch);
      Object.assign(R.ui,R.settings.getValues());
      R.lastMode='';syncUI();return result;
    }
    function setShakeEnabled(enabled) {updateSettings({shakeEnabled:Boolean(enabled)});return R.ui.shakeEnabled;}
    function syncSettingsControls() {
      const snapshot=R.settings.getSnapshot(),values=snapshot.values;
      $('shakeToggle').checked=values.shakeEnabled;
      $('shakeStrength').value=String(values.shakeStrength);
      $('shakeStrength').disabled=!values.shakeEnabled;
      $('crisisBorderToggle').checked=values.crisisBorderEnabled;
      $('settingsNotice').textContent=snapshot.message||(snapshot.persisted?'设置已保存':'设置仅在本次会话生效');
      $('settingsNotice').classList.toggle('save-warning',!snapshot.persisted||snapshot.corrupt);
    }
    function syncHUD() {
      const s = R.state, p = s.player;
      $('healthText').textContent = `${Math.ceil(p.hp)} / ${p.maxHp}`;
      $('healthFill').style.width = `${p.hp / p.maxHp * 100}%`;
      $('killsText').textContent = String(s.kills).padStart(2, '0');
      $('comboText').textContent = s.combo ? `${s.combo} ×` : '—';
      $('bestComboText').textContent = String(s.bestCombo).padStart(2, '0');
      const total = Math.floor(s.time);
      $('timeText').textContent = `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;
      $('statusText').textContent = ({ menu: '等待接入', levelSelect: '关卡导航已接入', playing: s.time < p.invulnerableUntil ? '相位保护中' : '战斗链路正常', paused: '战斗协议已暂停', bossDying: '核心信号消散中', victory: '遗迹控制权已恢复', defeat: '生命信号已中断' })[s.mode] || '';
      if (s.mode === 'playing' && p.shield > 0 && s.time < p.shieldUntil) $('statusText').textContent = `护盾 ${p.shield} · ${(p.shieldUntil - s.time).toFixed(1)}s`;
      $('waveLabel').textContent = `关 ${s.levelId} · ` + (s.wave ? s.wave === 4 ? 'Ω / ' + R.level.bossName : `${R.level.waveNames[s.wave-1]} · 第 ${s.wave}/3 波` : '准备就绪');
      $('levelName').textContent = R.level.name;
      const growth = R.progression.getPlayerStats();
      $('operatorGrowth').textContent = `生命上限 ${growth.maxHp} · 攻击 +${Math.round((growth.damageMultiplier - 1) * 100)}%`;
      document.querySelectorAll('[data-stage]').forEach(el => { const n = Number(el.dataset.stage); el.className = n === s.wave ? 'active' : n < s.wave ? 'done' : ''; });
      const stats=['menu','levelSelect'].includes(s.mode)?growth:p,abilities=getAbilityMeta(stats);
      document.querySelectorAll('[data-stage]').forEach(el=>{
        const n=Number(el.dataset.stage);el.querySelector('span').textContent=n<=3?R.level.waveNames[n-1]:R.level.bossName;
      });
      document.querySelectorAll('[data-ability]').forEach(el=>{
        const name=el.dataset.ability,meta=abilities[name],remaining=Math.max(0,p.cooldowns[name]-s.time);
        el.classList.toggle('cooling',remaining>0);el.querySelector('.cooldown').textContent=remaining>0?remaining.toFixed(1):'';
        if(!meta)return;
        const detail=name==='melee'?'范围 '+meta.radius+' · '+meta.arc+'°':name==='ranged'?'弹速 '+meta.speed:name==='whirlwind'?'半径 '+meta.radius:'弹体半径 '+meta.radius;
        el.querySelector('small').innerHTML='伤害 '+meta.damage+' · 冷却 '+meta.cooldown+'s<br>'+detail;
        el.setAttribute('title','基础伤害 '+meta.baseDamage+'，增幅 '+Math.round((stats.damageMultiplier-1)*100)+'%；'+detail);
      });
      $('waveBanner').textContent = s.banner;
      $('waveBanner').classList.toggle('visible', ['playing', 'bossDying'].includes(s.mode) && s.time < s.bannerUntil);
      if (document.documentElement) document.documentElement.style.setProperty('--mint', getThemeColor());
    }
    function setViewHeading(eyebrow, mark, title, description) {
      $('overlayEyebrow').textContent = eyebrow;
      $('overlayMark').textContent = mark;
      $('overlayTitle').textContent = title;
      $('overlayDescription').innerHTML = description;
    }
    function syncLevelChoices(snapshot) {
      M.Levels.levels.forEach(level => {
        const button = $('level' + level.id + 'Button'), unlocked = R.progression.isUnlocked(level.id);
        const cleared = snapshot.progress.clearedLevels.includes(level.id);
        button.disabled = !unlocked;
        button.innerHTML = `<span class="level-number">0${level.id}</span><span><b>${level.name}</b><small>${level.subtitle} · ${cleared ? '已通关 / 可重打' : unlocked ? '已解锁' : '尚未解锁'}</small></span><span>${unlocked ? '↗' : '▧'}</span>`;
      });
    }
    function syncVisibility() {
      const s = R.state, u = R.ui, tutorial = u.tutorialOpen, confirm = u.confirmNew,settings=u.settingsOpen;
      const menu = s.mode === 'menu', select = s.mode === 'levelSelect', pause = s.mode === 'paused', victory = s.mode === 'victory', defeat = s.mode === 'defeat';
      const subview = tutorial || confirm || settings;
      $('overlay').hidden = ['playing', 'bossDying'].includes(s.mode) && !subview;
      $('overlay').className = `overlay${settings?' settings-view':tutorial ? ' tutorial-view' : confirm ? ' confirm-view' : victory || defeat ? ' end' : pause ? ' pause' : select ? ' level-select-view' : ' campaign-view'}`;
      $('tutorialGrid').hidden = !tutorial;
      $('tutorialNote').hidden = !tutorial;
      $('tutorialBackButton').hidden = !tutorial;
      $('mainMenuActions').hidden = subview || !menu;
      $('continueButton').hidden = !menu;
      $('levelChoices').hidden = subview || !select;
      $('backMenuButton').hidden = subview || !select;
      $('confirmNewPanel').hidden = !confirm;
      $('growthSummary').hidden = subview || (!menu && !select && !victory);
      $('primaryButton').hidden = subview || menu || select;
      $('restartButton').hidden = subview || !pause;
      $('tutorialButton').hidden = subview || !['menu', 'levelSelect', 'paused', 'defeat'].includes(s.mode);
      $('selectLevelButton').hidden = subview || !['paused', 'defeat', 'victory'].includes(s.mode);
      $('nextLevelButton').hidden = subview || !victory || s.levelId >= 3;
      $('settingsPanel').hidden=!settings;
      $('settingsBackButton').hidden=!settings;
      $('settingsButton').hidden=subview||!['menu','paused'].includes(s.mode);
      $('rewardCard').hidden=subview||!victory||!s.rewardResult?.firstClear;
      $('saveNotice').hidden = subview;
      $('pauseButton').setAttribute('aria-label', pause ? '继续游戏' : '暂停游戏');
      $('overlayMark').style.color = defeat && !subview ? R.COLORS.red : getThemeColor();
    }
    function syncOverlay(snapshot) {
      const s = R.state, stats = R.progression.getPlayerStats();
      const summary = `最大生命 ${stats.maxHp} · 攻击增幅 +${Math.round((stats.damageMultiplier - 1) * 100)}%`;
      $('growthSummary').textContent = `角色成长 / ${summary}`;
      $('saveNotice').textContent = snapshot.message || (snapshot.hasSave ? snapshot.persisted ? '进度已保存' : '本次进度未保存' : '尚无进度，开始新的旅程');
      $('saveNotice').classList.toggle('save-warning', snapshot.corrupt || (snapshot.hasSave && !snapshot.persisted));
      $('continueButton').disabled = !R.progression.canContinue();
      $('nextLevelButton').disabled = !R.progression.isUnlocked(s.levelId + 1);
      if(R.ui.settingsOpen){
        setViewHeading('DISPLAY PREFERENCES','⚙','战斗显示设置','设置立即生效，独立于关卡与角色进度。<br>返回后仍停留在原来的面板。');
        syncSettingsControls();
      } else if (R.ui.confirmNew) {
        setViewHeading('NEW CAMPAIGN', '◇', '开始完全新游戏？', '这会清除关卡解锁与角色成长，从第一关重新出发。<br>重试当前关卡请使用暂停面板中的「重开本关」。');
      } else if (R.ui.tutorialOpen) {
        setViewHeading('FIELD MANUAL / 战斗协议', '◈', '战斗操作指南', '保持移动，交替使用近战与远程。<br>每关清除三波守卫，再击败核心守望者。');
      } else if (s.mode === 'menu') {
        setViewHeading('CAMPAIGN / 三段遗迹', '◈', '霓虹遗迹', '穿越前庭、回廊与失落核心。<br>首次通关解锁下一关，并永久强化你的行者。');
      } else if (s.mode === 'levelSelect') {
        setViewHeading('RELIC NAVIGATION', '◈', '选择行动区域', '已解锁的关卡可以重打。<br>进入关卡将恢复全部生命，并从第一波开始。');
        syncLevelChoices(snapshot);
      } else if (s.mode === 'paused') {
        setViewHeading('PROTOCOL SUSPENDED', 'Ⅱ', '战斗已暂停', '敌人、弹道与所有计时已冻结。<br>准备好后，继续这场反击。');
        $('primaryButton').innerHTML = '继续行动 <span>P / ENTER ↵</span>';
      } else if (s.mode === 'defeat') {
        setViewHeading('SIGNAL LOST', '⨯', '信号已中断', `调整节奏，再次出发。已获得的成长仍会保留。<br>本关消灭 ${s.kills} · 最高连击 ${s.bestCombo} · 用时 ${$('timeText').textContent}`);
        $('primaryButton').innerHTML = '重试本关 <span>R / ENTER ↵</span>';
      } else if (s.mode === 'victory') {
        const result = s.rewardResult;
        if(result?.firstClear)syncRewardCard(result);
        const reward = result?.firstClear ? `首次通关奖励：${result.reward.description}` : '本关已经通关，重打不会重复获得奖励。';
        setViewHeading('SECTOR COMPLETE', '◈', s.levelId === 3 ? '遗迹，重归寂静' : `${R.level.name} · 已肃清`, `${reward}<br>本关消灭 ${s.kills} · 最高连击 ${s.bestCombo} · 用时 ${$('timeText').textContent}`);
        $('primaryButton').innerHTML = '重打本关 <span>R / ENTER ↵</span>';
      }
      syncVisibility();
    }
    function syncRewardCard(result) {
      const before=getAbilityMeta(result.beforeStats),after=getAbilityMeta(result.stats),rows=[];
      const add=(label,a,b,suffix='')=>{if(a!==b)rows.push('<div><span>'+label+'</span><b>'+a+suffix+' <i>→</i> '+b+suffix+'</b></div>');};
      add('生命上限',result.beforeStats.maxHp,result.stats.maxHp);
      for(const name of ['melee','ranged','whirlwind','pierce']) {
        const a=before[name],b=after[name];add(a.name+'伤害',a.damage,b.damage);
        if(a.radius!==undefined)add(name==='pierce'?'穿透弹体半径':a.name+'范围',a.radius,b.radius);
        if(a.arc!==undefined)add('弧光斩扇区',a.arc,b.arc,'°');
        add(a.name+'冷却',a.cooldown,b.cooldown,'s');
        if(name==='ranged')add('脉冲弹速',a.speed,b.speed);
      }
      $('rewardName').textContent=result.reward.name;
      $('rewardChanges').innerHTML=rows.join('');
      $('rewardFootnote').textContent='强化将在下次进入关卡时生效 · 首通奖励仅领取一次';
    }
    function syncUI() {
      syncHUD();
      const snapshot = R.progression.getSnapshot();
      const unsaved = snapshot.corrupt || !snapshot.storageAvailable || (snapshot.hasSave && !snapshot.persisted);
      $('saveBadge').hidden = !unsaved;
      $('saveBadge').textContent = snapshot.corrupt ? '存档不可读取' : '本次未保存';
      $('saveBadge').setAttribute('title', snapshot.message || '当前进度仅保留在本次会话');
      const key = `${R.state.mode}:${R.ui.tutorialOpen}:${R.ui.confirmNew}:${R.ui.settingsOpen}:${JSON.stringify(R.settings.getSnapshot())}:${snapshot.progress.revision}:${snapshot.persisted}:${snapshot.corrupt}`;
      if (R.lastMode === key) return;
      R.lastMode = key;
      syncOverlay(snapshot);
    }
    function aim(x, y) {
      if (R.state.mode !== 'playing') return R.state.player.aim;
      R.state.player.aim = Math.atan2(y - R.state.player.y, x - R.state.player.x);
      return R.state.player.aim;
    }
    function pointFromEvent(event) {
      const rect = R.canvas.getBoundingClientRect(), offset = R.getShakeOffset();
      return { x: (event.clientX - rect.left) / rect.width * R.W - offset.x, y: (event.clientY - rect.top) / rect.height * R.H - offset.y };
    }
    function primaryAction() {
      if (R.ui.tutorialOpen || R.ui.confirmNew || R.ui.settingsOpen) return;
      if (R.state.mode === 'paused') R.togglePause();
      else if (['defeat', 'victory'].includes(R.state.mode)) R.restart();
      else if (R.state.mode === 'menu') R.start();
    }
    function keydown(event) {
      const key = event.code;
      const interactive = event.target?.closest?.('button,input,a,select,textarea') || ['BUTTON', 'INPUT', 'A', 'SELECT', 'TEXTAREA'].includes(event.target?.tagName);
      if (interactive && ['Enter', 'Space'].includes(key)) return;
      if(R.ui.settingsOpen){
        if(['KeyP','Enter','KeyR','Escape'].includes(key))event.preventDefault();
        if(key==='Escape'&&!event.repeat)closeSettings();return;
      }
      if (R.ui.tutorialOpen) {
        if (['KeyP', 'Enter', 'KeyR', 'Escape'].includes(key)) event.preventDefault();
        if (key === 'Escape' && !event.repeat) R.closeTutorial();
        return;
      }
      if (R.ui.confirmNew) { if (key === 'Escape' && !event.repeat) R.cancelNewGame(); return; }
      if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'KeyP', 'KeyF', 'KeyC', 'KeyQ', 'KeyE'].includes(key)) event.preventDefault();
      if (event.repeat) { if (R.state.mode === 'playing') R.input.keys.add(key); return; }
      if (key === 'Enter') { event.preventDefault(); if (R.state.mode === 'menu') R.newGame(); else primaryAction(); return; }
      if (key === 'KeyP') { R.togglePause(); return; }
      if (key === 'KeyR' && ['paused', 'victory', 'defeat'].includes(R.state.mode)) { R.restart(); return; }
      if (R.state.mode !== 'playing') return;
      R.input.manual = false;
      R.input.keys.add(key);
      if (key === 'KeyQ') R.whirlwind();
      if (key === 'KeyE') R.pierce();
      if (key === 'Space') R.dash();
      if (key === 'KeyF') R.melee();
      if (key === 'KeyC') R.ranged();
    }
    function bindEvents() {
      R.canvas.addEventListener('pointermove', event => { const point = pointFromEvent(event); aim(point.x, point.y); });
      R.canvas.addEventListener('pointerdown', event => {
        if (R.state.mode !== 'playing') return;
        const point = pointFromEvent(event);
        aim(point.x, point.y);
        if (event.button === 0) { R.input.left = true; R.melee(); }
        if (event.button === 2) { R.input.right = true; R.ranged(); }
        event.preventDefault();
      });
      R.canvas.addEventListener('contextmenu', event => event.preventDefault());
      window.addEventListener('pointerup', event => { if (event.button === 0) R.input.left = false; if (event.button === 2) R.input.right = false; });
      window.addEventListener('keydown', keydown);
      window.addEventListener('keyup', event => R.input.keys.delete(event.code));
      window.addEventListener('blur', () => { if (['playing', 'bossDying'].includes(R.state.mode)) R.togglePause(true); R.clearInput(); });
      document.addEventListener('visibilitychange', () => { if (document.hidden && ['playing', 'bossDying'].includes(R.state.mode)) R.togglePause(true); });
      $('pauseButton').addEventListener('click', () => R.togglePause());
      $('primaryButton').addEventListener('click', primaryAction);
      $('restartButton').addEventListener('click', () => { if (!R.ui.tutorialOpen&&!R.ui.settingsOpen&&!R.ui.confirmNew) R.restart(); });
      $('tutorialButton').addEventListener('click', R.openTutorial);
      $('tutorialBackButton').addEventListener('click', R.closeTutorial);
      $('newGameButton').addEventListener('click', () => R.newGame());
      $('confirmNewGameButton').addEventListener('click', () => R.newGame(true));
      $('cancelNewGameButton').addEventListener('click', R.cancelNewGame);
      $('continueButton').addEventListener('click', R.continueGame);
      $('selectLevelButton').addEventListener('click', R.openLevelSelect);
      $('nextLevelButton').addEventListener('click', R.nextLevel);
      $('backMenuButton').addEventListener('click', () => { if(R.ui.settingsOpen||R.ui.tutorialOpen||R.ui.confirmNew)return;R.state.mode = 'menu'; R.lastMode = ''; R.syncUI(); });
      for (let id = 1; id <= 3; id++) $('level' + id + 'Button').addEventListener('click', () => R.startLevel(id));
      $('settingsButton').addEventListener('click',openSettings);
      $('settingsBackButton').addEventListener('click',closeSettings);
      $('shakeToggle').addEventListener('change',event=>updateSettings({shakeEnabled:event.target.checked}));
      $('shakeStrength').addEventListener('change',event=>updateSettings({shakeStrength:Number(event.target.value)}));
      $('crisisBorderToggle').addEventListener('change',event=>updateSettings({crisisBorderEnabled:event.target.checked}));
      window.addEventListener('resize', () => fitLayout());
    }
    function computeLayout(width, height) {
      const desktop = width >= 980 && height >= 560, compact = height < 820 || width < 1300;
      const padding = width > 1600 ? 32 : 20, left = compact ? 168 : 210, right = compact ? 154 : 186;
      const gap = compact ? 14 : 22, topbar = compact ? 64 : 82, footer = 32, ability = compact ? 96 : 118;
      const availableWidth = Math.min(1800, width) - padding * 2 - left - right - gap * 2;
      const availableHeight = height - topbar - footer - 30 - 26 - 26 - ability - 6;
      const arenaWidth = Math.max(1, Math.min(availableWidth, (availableHeight - 2) * R.W / R.H + 2));
      const arenaHeight = (arenaWidth - 2) * R.H / R.W + 2;
      return { desktop, compact, padding, left, right, gap, topbar, footer, ability, arenaWidth, arenaHeight,
        appWidth: arenaWidth + left + right + gap * 2 + padding * 2, totalHeight: topbar + footer + 30 + 26 + 26 + ability + arenaHeight };
    }
    function fitLayout(width = window.innerWidth, height = window.innerHeight) {
      const layout = computeLayout(width, height), root = document.documentElement;
      if (root) {
        root.classList.toggle('fit-desktop', layout.desktop); root.classList.toggle('fit-compact', layout.compact);
        for (const [name, value] of Object.entries(layout)) if (typeof value === 'number') root.style.setProperty('--layout-' + name, value + 'px');
      }
      return layout;
    }
    Object.assign(R, { getAbilityMeta, getThemeColor, openSettings, closeSettings, updateSettings, setShakeEnabled, syncUI, aim, pointFromEvent, primaryAction, bindEvents, computeLayout, fitLayout });
  };
})();
