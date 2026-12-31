(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class UI {
    constructor() {
      this.container = new PIXI.Container();
      this.gfx = new PIXI.Graphics();
      this.mapContainer = new PIXI.Container();
      this.mapGfx = new PIXI.Graphics();
      this.mapLabels = [];
      this.mapNotes = [];

      this.container.addChild(this.gfx);
      this.mapContainer.addChild(this.mapGfx);
      this.mapContainer.visible = false;
      this.merchantMapLabels = [];
      this.equipSlotTexts = [];

      this.showMap = false;
      this.hoveredMapRoomId = null;
      this.zoneBannerText = '';
      this.zoneBannerTimer = 0;
      this.currentRoomId = '';
      this.toastText = '';
      this.toastTimer = 0;
      this._keyHints = { heal: 'C', map: 'Tab', inv: 'E', up: '↑', god: 'A', attack: 'X', dash: '左 Shift', jump: 'Z', down: '↓', left: '←', right: '→', cheatKill: 'K' };

      const font = '"Palatino Linotype", "Book Antiqua", Palatino, Georgia, "Noto Serif SC", "Microsoft YaHei", serif';
      this.spellLabel = PIXI.Text ? new PIXI.Text('X 圣剑斩 · Shift 瞬步 · C 回血 · A 无敌', { fontFamily: font, fontSize: 10.8, fontWeight: 'bold', fill: 0xf2dfc0, stroke: 0x12081b, strokeThickness: 3 }) : null;
      this.silkLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 12, fontWeight: 'bold', fill: 0xf2dfc0, stroke: 0x12081b, strokeThickness: 3 }) : null;
      this.goldLabel = PIXI.Text ? new PIXI.Text('0 G', { fontFamily: font, fontSize: 13, fontWeight: 'bold', fill: 0xffe27a, stroke: 0x12081b, strokeThickness: 3.5 }) : null;
      this.equipTitleLabel = PIXI.Text ? new PIXI.Text('道具栏', { fontFamily: font, fontSize: 11, fontWeight: 'bold', fill: 0xf0cf86, stroke: 0x12081b, strokeThickness: 3 }) : null;
      this.godBadgeLabel = PIXI.Text ? new PIXI.Text('★ 无敌模式已开启 [A]', { fontFamily: font, fontSize: 12, fontWeight: 'bold', fill: 0xffe680, stroke: 0x1a0c04, strokeThickness: 3.5 }) : null;
      this.topRightLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 12.2, fontWeight: 'bold', fill: 0xf2dfc0, stroke: 0x12081b, strokeThickness: 3 }) : null;
      this.bannerLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 27, fontWeight: 'bold', fill: 0xf4d498, stroke: 0x12081b, strokeThickness: 5 }) : null;
      this.toastLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 17, fontWeight: 'bold', fill: 0xffe49c, stroke: 0x12081b, strokeThickness: 4 }) : null;
      this.bossLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 15.5, fontWeight: 'bold', fill: 0xf4d498, stroke: 0x12081b, strokeThickness: 4 }) : null;

      // Dramatic full-screen centered Boss Defeat Banner ("虚空掠夺者 已陨落")
      this.vanquishTitle = PIXI.Text ? new PIXI.Text('虚 空 掠 夺 者   已 陨 落', {
        fontFamily: font, fontSize: 42, fontWeight: 'bold', letterSpacing: 6,
        fill: 0xffe69c, stroke: 0x14081f, strokeThickness: 7
      }) : null;
      this.vanquishSub = PIXI.Text ? new PIXI.Text('✦  VOID REAVER VANQUISHED  ✦', {
        fontFamily: font, fontSize: 15, fontWeight: 'bold', letterSpacing: 4,
        fill: 0xf2c8d4, stroke: 0x14081f, strokeThickness: 4
      }) : null;

      this.controlsLabel = PIXI.Text
        ? new PIXI.Text(
            '←→↑↓ 移动/圣椅&商人(↑)/上下劈   |   Z 跳·二段跳·滑翔·蹬墙跳   |   X 圣剑斩   |   Shift 瞬步   |   C 回3血   |   木椅[E/B]背包   |   Tab 地图',
            { fontFamily: font, fontSize: 11, fontWeight: 'bold', fill: 0xf2dfc0, stroke: 0x12081b, strokeThickness: 3 }
          )
        : null;

      if (this.spellLabel) { this.spellLabel.position.set(20, 60); this.container.addChild(this.spellLabel); }
      if (this.silkLabel) { this.silkLabel.position.set(414, 50); this.container.addChild(this.silkLabel); }
      if (this.goldLabel) { this.goldLabel.position.set(252, 78); this.container.addChild(this.goldLabel); }
      if (this.equipTitleLabel) { this.equipTitleLabel.position.set(20, 92); this.container.addChild(this.equipTitleLabel); }
      if (PIXI.Text) {
        for (let i = 0; i < 3; i++) {
          const st = new PIXI.Text('', { fontFamily: font, fontSize: 12, fontWeight: 'bold', fill: 0xf2dfc0, stroke: 0x12081b, strokeThickness: 3 });
          st.anchor.set(0.5, 0.5);
          st.position.set(78 + i * 36, 98);
          this.container.addChild(st);
          this.equipSlotTexts.push(st);
        }
      }
      if (this.godBadgeLabel) { this.godBadgeLabel.position.set(418, 17); this.godBadgeLabel.visible = false; this.container.addChild(this.godBadgeLabel); }
      if (this.topRightLabel) { this.topRightLabel.anchor.set(1, 0); this.topRightLabel.position.set(SG.CONST.VIEW_W - 24, 20); this.container.addChild(this.topRightLabel); }
      if (this.bannerLabel) { this.bannerLabel.anchor.set(0.5, 0.5); this.bannerLabel.position.set(SG.CONST.VIEW_W / 2, 108); this.container.addChild(this.bannerLabel); }
      if (this.toastLabel) { this.toastLabel.anchor.set(0.5, 0.5); this.toastLabel.position.set(SG.CONST.VIEW_W / 2, 152); this.container.addChild(this.toastLabel); }
      if (this.bossLabel) { this.bossLabel.anchor.set(0.5, 1); this.bossLabel.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H - 70); this.container.addChild(this.bossLabel); }
      if (this.controlsLabel) { this.controlsLabel.anchor.set(0.5, 1); this.controlsLabel.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H - 10); this.container.addChild(this.controlsLabel); }

      if (this.vanquishTitle) {
        this.vanquishTitle.anchor.set(0.5, 0.5);
        this.vanquishTitle.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H / 2 - 14);
        this.vanquishTitle.visible = false;
        this.container.addChild(this.vanquishTitle);
      }
      if (this.vanquishSub) {
        this.vanquishSub.anchor.set(0.5, 0.5);
        this.vanquishSub.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H / 2 + 28);
        this.vanquishSub.visible = false;
        this.container.addChild(this.vanquishSub);
      }
      // Keep parchment map spread above all HUD texts so nothing bleeds over the book frame
      this.container.addChild(this.mapContainer);

      if (PIXI.Text) {
        this.mapTitle = new PIXI.Text('GothicVania Chronicle · 暮城圣堂舆图', {
          fontFamily: font, fontSize: 21, fontWeight: 'bold', fontStyle: 'italic', fill: 0x2b1a14
        });
        this.mapTitle.anchor.set(0, 0); this.mapTitle.position.set(170, 92);
        this.mapContainer.addChild(this.mapTitle);

        this.mapSubNote = new PIXI.Text('「点击地图任意房间直接传送」 · 按 [Tab] 合上卷轴', {
          fontFamily: font, fontSize: 12.5, fontStyle: 'italic', fill: 0x7a1c28
        });
        this.mapSubNote.anchor.set(1, 0); this.mapSubNote.position.set(1110, 96);
        this.mapContainer.addChild(this.mapSubNote);

        this.mapLegend = new PIXI.Text('◆ 猎手: 当前    ★ 金星: 圣椅    ● 翠金: 商人    ■ 绯红: 试炼结界    ■ 紫金: 虚空掠夺者圣堂', {
          fontFamily: font, fontSize: 12.5, fontWeight: 'bold', fill: 0x2f1e18
        });
        this.mapLegend.anchor.set(0.5, 0); this.mapLegend.position.set(SG.CONST.VIEW_W / 2, 588);
        this.mapContainer.addChild(this.mapLegend);

        const marginalia = [
          { x: 185, y: 545, txt: '★ 圣椅旁按 ↑ 休息回满血并按 E/B 打开背包  ·  按 A 切换无敌模式', color: 0x3b2668 },
          { x: 1095, y: 545, txt: '● 点击任意房间即可瞬移传送  ·  试炼中按 [K] 秒杀本轮全部怪物', color: 0x165b33, ax: 1 }
        ];
        for (const n of marginalia) {
          const nt = new PIXI.Text(n.txt, { fontFamily: font, fontSize: 11.5, fontStyle: 'italic', fill: n.color });
          nt.anchor.set(n.ax || 0, 0);
          nt.position.set(n.x, n.y);
          this.mapContainer.addChild(nt);
          this.mapNotes.push(nt);
        }
      }
    }

    updateKeyLabels(input) {
      if (!input || typeof input.getKeyLabel !== 'function') return;
      const k = {
        left: input.getKeyLabel('moveLeft'),
        right: input.getKeyLabel('moveRight'),
        up: input.getKeyLabel('moveUp'),
        down: input.getKeyLabel('moveDown'),
        jump: input.getKeyLabel('jump'),
        attack: input.getKeyLabel('attack'),
        dash: input.getKeyLabel('dash'),
        heal: input.getKeyLabel('heal'),
        inv: input.getKeyLabel('inventory'),
        map: input.getKeyLabel('map'),
        god: input.getKeyLabel('godMode'),
        cheatKill: input.getKeyLabel('cheatClearWave')
      };
      this._keyHints = k;
      if (this.spellLabel) {
        this.spellLabel.text = `${k.attack} 圣剑斩 · ${k.dash} 瞬步 · ${k.heal} 回血 · ${k.god} 无敌`;
      }
      if (this.godBadgeLabel) {
        this.godBadgeLabel.text = `★ 无敌模式已开启 [${k.god}]`;
      }
      if (this.controlsLabel) {
        this.controlsLabel.text = `${k.left}${k.right}${k.up}${k.down} 移动/交互   |   ${k.jump} 跳/滑翔   |   ${k.attack} 斩击   |   ${k.dash} 瞬步   |   ${k.heal} 回3血   |   ${k.inv} 背包   |   ${k.map} 地图   |   ${k.cheatKill} 试炼清怪   |   Esc 菜单`;
      }
      if (this.mapSubNote) {
        this.mapSubNote.text = `「点击地图任意房间直接传送」 · 按 [${k.map}] 合上卷轴`;
      }
      if (this.mapNotes && this.mapNotes[0]) {
        this.mapNotes[0].text = `★ 圣椅旁按 ${k.up} 休息回满血并按 ${k.inv} 打开背包  ·  按 ${k.god} 切换无敌模式`;
      }
      if (this.mapNotes && this.mapNotes[1]) {
        this.mapNotes[1].text = `● 点击任意房间即可瞬移传送  ·  试炼中按 [${k.cheatKill}] 秒杀本轮全部怪物`;
      }
    }

    initMapLabels(level) {
      if (!PIXI.Text) return;
      for (const l of this.mapLabels) { if (l.text && l.text.parent) l.text.parent.removeChild(l.text); }
      for (const ml of this.merchantMapLabels) { if (ml.text && ml.text.parent) ml.text.parent.removeChild(ml.text); }
      this.mapLabels.length = 0;
      this.merchantMapLabels.length = 0;
      const font = '"Palatino Linotype", "Book Antiqua", Georgia, "Microsoft YaHei", serif';
      for (const r of level.rooms) {
        const lbl = new PIXI.Text(r.name, { fontFamily: font, fontSize: 11, fontWeight: 'bold', fill: 0x261614 });
        lbl.anchor.set(0.5, 0.5);
        this.mapContainer.addChild(lbl);
        this.mapLabels.push({ room: r, text: lbl });
      }
      if (level.merchants) {
        for (const m of level.merchants) {
          const mlbl = new PIXI.Text(`商·${m.name}`, { fontFamily: font, fontSize: 10.5, fontWeight: 'bold', fill: 0x145832 });
          mlbl.anchor.set(0.5, 1);
          this.mapContainer.addChild(mlbl);
          this.merchantMapLabels.push({ merchant: m, text: mlbl });
        }
      }
    }

    toggleMap() {
      this.showMap = !this.showMap;
      if (!this.showMap) this.hoveredMapRoomId = null;
      this.mapContainer.visible = this.showMap;
      return this.showMap;
    }

    getMapLayout(level) {
      const W = SG.CONST.VIEW_W;
      const coverX = 120, coverY = 66, coverW = 1040, coverH = 562;
      const pageX = coverX + 18, pageY = coverY + 14, pageW = coverW - 36, pageH = coverH - 28;
      const scaleX = (pageW - 96) / level.worldW, scaleY = (pageH - 165) / level.worldH;
      const scale = Math.min(scaleX, scaleY);
      const ox = pageX + (pageW - level.worldW * scale) / 2;
      const oy = pageY + 62 + (pageH - 130 - level.worldH * scale) / 2;
      return { W, coverX, coverY, coverW, coverH, pageX, pageY, pageW, pageH, scale, ox, oy };
    }

    getMapRoomAt(stageX, stageY, level) {
      if (!level || !level.rooms) return null;
      const { scale, ox, oy } = this.getMapLayout(level);
      for (const r of level.rooms) {
        const rx = ox + r.x * scale;
        const ry = oy + r.y * scale;
        const rw = r.w * scale;
        const rh = r.h * scale;
        if (stageX >= rx && stageX <= rx + rw && stageY >= ry && stageY <= ry + rh) {
          return r;
        }
      }
      return null;
    }

    showZoneBanner(room) {
      if (!room || room.id === this.currentRoomId) return;
      this.currentRoomId = room.id;
      this.zoneBannerText = room.name;
      this.zoneBannerTimer = 2.6;
    }

    showToast(text, duration = 2.0) { this.toastText = text; this.toastTimer = duration; }
    update(dt) {
      if (this.zoneBannerTimer > 0) this.zoneBannerTimer = Math.max(0, this.zoneBannerTimer - dt);
      if (this.toastTimer > 0) this.toastTimer = Math.max(0, this.toastTimer - dt);
    }

    _drawSpellMedallion(g, cx, cy, r, accentColor, active, keyText) {
      g.lineStyle(2, active ? 0xffe48c : 0xc29b54, 0.96);
      g.beginFill(active && keyText === 'A' ? 0x3b260c : 0x160c22, 0.90);
      g.drawCircle(cx, cy, r);
      g.endFill();
      g.lineStyle(1, accentColor, active ? 0.98 : 0.45);
      g.drawCircle(cx, cy, r - 3.5);
      // Gothic ruby/gold corner pips
      g.lineStyle(0);
      g.beginFill(active ? 0xffe48c : 0x8a344c, 0.92);
      g.drawRect(cx - 1.5, cy - r - 1.5, 3, 3);
      g.drawRect(cx - 1.5, cy + r - 1.5, 3, 3);
      g.endFill();

      g.beginFill(accentColor, active ? 0.95 : 0.48);
      if (keyText === 'X') {
        g.moveTo(cx - 7, cy + 5); g.lineTo(cx + 8, cy - 6); g.lineTo(cx + 5, cy - 2); g.lineTo(cx - 5, cy + 7);
      } else if (keyText === 'S') {
        g.moveTo(cx - 6, cy); g.lineTo(cx + 6, cy - 4); g.lineTo(cx + 3, cy); g.lineTo(cx + 6, cy + 4);
      } else if (keyText === 'A') {
        // Shield emblem
        g.moveTo(cx, cy - 7.5); g.lineTo(cx + 6.5, cy - 4); g.lineTo(cx + 5, cy + 3); g.lineTo(cx, cy + 8); g.lineTo(cx - 5, cy + 3); g.lineTo(cx - 6.5, cy - 4);
        g.closePath();
      } else {
        // Healing cross emblem
        g.drawRect(cx - 2, cy - 6.5, 4, 13);
        g.drawRect(cx - 6.5, cy - 2, 13, 4);
      }
      g.endFill();
    }

    syncPixi(player, boss, level, muted, elapsedTime) {
      const W = SG.CONST.VIEW_W, H = SG.CONST.VIEW_H;
      const g = this.gfx;
      g.clear();

      const canHeal = player.silk >= SG.CONST.PLAYER.HEAL_COST && player.hp < player.maxHp;
      const godOn = !!player.godMode;

      // Top-left 4 Gothic Medallions: Cleave(X), Dash(Shift), Heal(C), Invincible(A)
      this._drawSpellMedallion(g, 40, 32, 19, 0xfff0b0, player.slashTimer > 0, 'X');
      this._drawSpellMedallion(g, 86, 32, 19, 0x56dcff, player.dashCooldown <= 0, 'S');
      this._drawSpellMedallion(g, 132, 32, 19, canHeal || player.healing ? 0xffcf56 : 0x8e6f48, canHeal || player.healing, 'C');
      this._drawSpellMedallion(g, 178, 32, 19, godOn ? 0xffe478 : 0x7a688c, godOn, 'A');

      // Dynamic Vitality Blood-Ruby Gems (scales neatly past 7 after HP upgrades)
      const hpStartX = 228;
      const stepX = player.maxHp > 8 ? 20 : 24;
      for (let i = 0; i < player.maxHp; i++) {
        const mx = hpStartX + i * stepX, my = 25, filled = i < player.hp;
        const rimCol = godOn ? 0xffe478 : (filled ? 0xf0cf86 : 0x66506e);
        const fillCol = godOn && filled ? 0xffb84d : (filled ? 0xe03b54 : 0x160c22);
        g.beginFill(fillCol, filled ? 0.96 : 0.80);
        g.lineStyle(godOn ? 2.4 : 1.8, rimCol, 1);
        g.moveTo(mx, my - 9); g.lineTo(mx + 8, my); g.lineTo(mx, my + 10); g.lineTo(mx - 8, my);
        g.closePath(); g.endFill();
        if (filled) {
          g.lineStyle(0);
          g.beginFill(godOn ? 0xffffff : 0xffe4ec);
          g.drawRect(mx - 3, my - 4, 3, 3);
          g.endFill();
        }
      }

      // Active Invincibility Mode golden pill badge positioned cleanly after all HP rubies
      const hpEndX = hpStartX + Math.max(0, player.maxHp - 1) * stepX + 12;
      const badgeX = Math.max(408, hpEndX + 10);
      if (godOn) {
        const pulse = 0.78 + 0.22 * Math.sin(elapsedTime * 6);
        g.beginFill(0x3a2408, 0.90);
        g.lineStyle(1.8, 0xffe27a, pulse);
        g.drawRoundedRect(badgeX, 12, 152, 26, 13);
        g.endFill();
        g.lineStyle(0);
      }
      if (this.godBadgeLabel) {
        this.godBadgeLabel.position.set(badgeX + 10, 17);
        this.godBadgeLabel.visible = godOn;
        if (godOn) this.godBadgeLabel.alpha = 0.86 + 0.14 * Math.sin(elapsedTime * 6);
      }

      // Soul / Arcane Mana Bar
      const barX = 220, barY = 51, barW = 184, barH = 12;
      const silkRatio = player.silk / Math.max(1, player.maxSilk);
      g.beginFill(0x160c22, 0.90);
      g.lineStyle(1.6, canHeal ? 0xffdf78 : 0xe6bf7c, 0.92);
      g.drawRoundedRect(barX, barY, barW, barH, 5); g.endFill();

      if (silkRatio > 0) {
        g.lineStyle(0);
        g.beginFill(canHeal ? 0xffcf56 : 0x48d8ff);
        g.drawRoundedRect(barX + 2, barY + 2, Math.max(4, (barW - 4) * silkRatio), barH - 4, 3); g.endFill();
      }
      const healMarkX = barX + (barW * SG.CONST.PLAYER.HEAL_COST) / Math.max(1, player.maxSilk);
      g.lineStyle(2, 0xe84862, 1); g.moveTo(healMarkX, barY - 1); g.lineTo(healMarkX, barY + barH + 1); g.lineStyle(0);

      // Gold Counter Pill + 3 Equipped Relic Slots
      g.beginFill(0x160c22, 0.88);
      g.lineStyle(1.4, 0xe6bf7c, 0.86);
      g.drawRoundedRect(220, 72, 124, 24, 12);
      g.endFill();
      g.beginFill(0xffe27a, 1);
      g.lineStyle(1.2, 0x5c3614, 1);
      g.drawCircle(236, 84, 7.5);
      g.endFill();

      for (let i = 0; i < 3; i++) {
        const sx = 78 + i * 36, sy = 98;
        const eqId = player.equipped && player.equipped[i];
        const eqDef = eqId && SG.ITEMS ? SG.ITEMS[eqId] : null;
        g.beginFill(0x160c22, 0.90);
        g.lineStyle(1.8, eqDef ? eqDef.color : 0x6c5870, 0.96);
        g.drawRoundedRect(sx - 14, sy - 14, 28, 28, 5);
        g.endFill();
        if (this.equipSlotTexts[i]) {
          this.equipSlotTexts[i].text = eqDef ? eqDef.shortLabel : '·';
          this.equipSlotTexts[i].style.fill = eqDef ? eqDef.color : 0x6c5870;
        }
      }
      g.lineStyle(0);

      // Top-right Gothic status pill
      g.beginFill(0x160c22, 0.86);
      g.lineStyle(1.4, 0xe6bf7c, 0.80);
      g.drawRoundedRect(W - 432, 13, 416, 30, 14);
      g.endFill();
      g.lineStyle(0);

      if (this.silkLabel) {
        const hk = (this._keyHints && this._keyHints.heal) || 'C';
        this.silkLabel.text = player.healing ? '圣印吟唱中 (+3血)...' : canHeal ? `法阵就绪 [${hk} 回3血]` : `灵力 ${Math.floor(player.silk)}/${player.maxSilk}`;
        this.silkLabel.style.fill = player.healing || canHeal ? 0xffdf78 : 0xf2dfc0;
      }
      if (this.goldLabel) {
        this.goldLabel.text = `${player.gold || 0} G`;
      }
      if (this.topRightLabel) {
        const room = level.getRoomAt(player.x + player.w / 2, player.y + player.h / 2);
        const mk = (this._keyHints && this._keyHints.map) || 'Tab';
        this.topRightLabel.text = `${room.name}  |  ${mk} 地图  |  Esc 菜单  |  M 音:${muted ? '关' : '开'}`;
      }

      if (this.bannerLabel) {
        if (this.zoneBannerTimer > 0 && !boss.dying) {
          const alpha = SG.clamp(Math.min(1, this.zoneBannerTimer * 1.4, (2.6 - this.zoneBannerTimer) * 3.5 + 0.2), 0, 1);
          this.bannerLabel.visible = true; this.bannerLabel.alpha = alpha; this.bannerLabel.text = this.zoneBannerText;
          g.lineStyle(2, 0xe6bf7c, alpha * 0.85); g.moveTo(W / 2 - 148, 126); g.lineTo(W / 2 + 148, 126); g.lineStyle(0);
        } else {
          this.bannerLabel.visible = false;
        }
      }

      if (this.toastLabel) {
        if (this.toastTimer > 0 && !(boss.dying && boss.deathTimer > 2.9)) {
          this.toastLabel.visible = true;
          this.toastLabel.alpha = Math.min(1, this.toastTimer * 1.5);
          this.toastLabel.text = this.toastText;
        } else {
          this.toastLabel.visible = false;
        }
      }

      // Boss HP Bar (gracefully empties & fades out during Boss Defeat Stage 3-4)
      const showBossBar = (boss.active || boss.dying) && !boss.defeated;
      if (showBossBar) {
        const barAlpha = boss.dying ? SG.clamp(1 - Math.max(0, boss.deathTimer - 2.9) / 0.85, 0, 1) : 1;
        const bw = 620, bh = 16, bx = (W - bw) / 2, by = H - 62;
        const hpRatio = boss.dying ? 0 : (boss.hp / boss.maxHp);
        if (barAlpha > 0.01) {
          if (this.bossLabel) {
            this.bossLabel.visible = true;
            this.bossLabel.alpha = barAlpha;
            this.bossLabel.text = boss.dying
              ? '虚空掠夺者 · 渊翼魔君  [核心崩解中...]'
              : `虚空掠夺者 · 渊翼魔君  [阶段 ${boss.phase}/3]`;
            this.bossLabel.style.fill = boss.dying ? 0xff9aa8 : boss.phase >= 3 ? 0xffdf78 : 0xf4d498;
          }
          g.beginFill(0x160c22, 0.92 * barAlpha);
          g.lineStyle(2, boss.dying ? 0xff6880 : boss.phase >= 3 ? 0xffcf56 : 0xe6bf7c, barAlpha);
          g.drawRoundedRect(bx, by, bw, bh, 6); g.endFill();
          if (hpRatio > 0) {
            g.lineStyle(0);
            g.beginFill(boss.phase >= 3 ? 0xffa838 : boss.phase === 2 ? 0xc052ff : 0xd6365e, barAlpha);
            g.drawRoundedRect(bx + 2, by + 2, Math.max(4, (bw - 4) * hpRatio), bh - 4, 4); g.endFill();
          }
          g.lineStyle(1.5, 0xf6ead0, 0.55 * barAlpha);
          for (const frac of [0.33, 0.66]) { const nx = bx + bw * frac; g.moveTo(nx, by + 1); g.lineTo(nx, by + bh - 1); }
          g.lineStyle(0);
        } else if (this.bossLabel) {
          this.bossLabel.visible = false;
        }
      } else if (this.bossLabel) {
        this.bossLabel.visible = false;
      }

      // Dramatic "VOID REAVER VANQUISHED" gothic cinema banner during final phase of boss defeat animation
      const showVanquish = boss.dying && boss.deathTimer >= 3.08;
      if (showVanquish) {
        const vt = boss.deathTimer - 3.08;
        const fadeIn = SG.clamp(vt / 0.35, 0, 1);
        const fadeOut = SG.clamp((boss.deathDuration - boss.deathTimer) / 0.3, 0, 1);
        const va = fadeIn * fadeOut;
        const bandH = 122 * (0.78 + 0.22 * fadeIn);
        g.beginFill(0x0c0514, 0.68 * va);
        g.drawRect(0, H / 2 - bandH / 2, W, bandH);
        g.endFill();
        const lineW = 340 + 180 * fadeIn;
        g.lineStyle(2, 0xffe28a, 0.9 * va);
        g.moveTo(W / 2 - lineW, H / 2 - bandH / 2 + 8);
        g.lineTo(W / 2 + lineW, H / 2 - bandH / 2 + 8);
        g.moveTo(W / 2 - lineW, H / 2 + bandH / 2 - 8);
        g.lineTo(W / 2 + lineW, H / 2 + bandH / 2 - 8);
        g.lineStyle(0);
        if (this.vanquishTitle) {
          this.vanquishTitle.visible = true;
          this.vanquishTitle.alpha = va;
          const sc = 0.92 + 0.08 * fadeIn;
          this.vanquishTitle.scale.set(sc, sc);
        }
        if (this.vanquishSub) {
          this.vanquishSub.visible = true;
          this.vanquishSub.alpha = va * 0.95;
        }
      } else {
        if (this.vanquishTitle) this.vanquishTitle.visible = false;
        if (this.vanquishSub) this.vanquishSub.visible = false;
      }

      if (this.showMap) this._drawMinimap(player, level, elapsedTime);
    }

    _drawMinimap(player, level, time) {
      const mg = this.mapGfx;
      mg.clear();
      const W = SG.CONST.VIEW_W, H = SG.CONST.VIEW_H;

      mg.beginFill(0x090412, 0.72);
      mg.drawRect(0, 0, W, H);
      mg.endFill();

      const { coverX, coverY, coverW, coverH, pageX, pageY, pageW, pageH, scale, ox, oy } = this.getMapLayout(level);
      mg.beginFill(0x211228, 0.98);
      mg.lineStyle(3, 0xd4aa5a, 0.96);
      mg.drawRoundedRect(coverX, coverY, coverW, coverH, 10);
      mg.endFill();

      mg.beginFill(0xe8d6b4, 1);
      mg.lineStyle(2, 0xa8824c, 0.92);
      mg.drawRoundedRect(pageX, pageY, pageW, pageH, 5);
      mg.endFill();

      mg.lineStyle(6, 0xd4bc92, 0.55);
      mg.drawRoundedRect(pageX + 8, pageY + 8, pageW - 16, pageH - 16, 4);
      mg.lineStyle(0);
      mg.beginFill(0xb89a6e, 0.38);
      mg.drawRect(W / 2 - 10, pageY + 4, 20, pageH - 8);
      mg.endFill();
      mg.lineStyle(1.5, 0x7c5f3b, 0.6);
      mg.moveTo(W / 2, pageY + 4); mg.lineTo(W / 2, pageY + pageH - 4);
      mg.lineStyle(0);

      const ribbons = [0x821e30, 0x3b2a6e, 0x3c6b54, 0xc99c46, 0x6b2a6c, 0x2e5b78, 0xa23c28];
      for (let i = 0; i < ribbons.length; i++) {
        const rx = coverX + 260 + i * 86;
        const ry = coverY + coverH - 2;
        mg.beginFill(ribbons[i], 0.95);
        mg.moveTo(rx - 6, ry); mg.lineTo(rx + 6, ry);
        mg.lineTo(rx + 6, ry + 32); mg.lineTo(rx, ry + 24); mg.lineTo(rx - 6, ry + 32);
        mg.closePath(); mg.endFill();
      }

      const rcX = coverX + coverW - 120, rcY = pageY + 95;
      mg.lineStyle(1.4, 0x8a6b44, 0.42);
      mg.drawCircle(rcX, rcY, 54);
      mg.drawCircle(rcX, rcY, 40);
      for (let k = 0; k < 6; k++) {
        const a = (k * Math.PI) / 3 + time * 0.25;
        mg.moveTo(rcX + Math.cos(a) * 40, rcY + Math.sin(a) * 40);
        mg.lineTo(rcX + Math.cos(a + Math.PI * 0.66) * 40, rcY + Math.sin(a + Math.PI * 0.66) * 40);
      }
      mg.lineStyle(0);

      for (const r of level.rooms) {
        const rx = ox + r.x * scale, ry = oy + r.y * scale, rw = r.w * scale, rh = r.h * scale;
        const isHover = r.id === this.hoveredMapRoomId;
        let fillCol = r.discovered ? 0xc2929c : 0xd8c6a2;
        let strokeCol = r.discovered ? 0x321c22 : 0x8a7254;
        if (r.type === 'sky') { fillCol = r.discovered ? 0x7cb0d8 : 0xccbfa8; }
        else if (r.type === 'cavern') { fillCol = r.discovered ? 0x946ca2 : 0xcabca6; }
        else if (r.type === 'arena') { fillCol = r.discovered ? 0xd0626a : 0xd4b098; strokeCol = 0x721824; }
        else if (r.type === 'boss') { fillCol = r.discovered ? 0x8a52bc : 0xc8b2a6; strokeCol = 0x3e1468; }

        if (isHover) {
          mg.beginFill(fillCol, 0.90);
          mg.lineStyle(3.2, 0xffe478, 1);
        } else {
          mg.beginFill(fillCol, r.discovered ? 0.74 : 0.42);
          mg.lineStyle(2, strokeCol, r.discovered ? 0.94 : 0.55);
        }
        mg.drawRoundedRect(rx, ry, rw, rh, 4);
        mg.endFill();
      }

      for (const item of this.mapLabels) {
        const r = item.room;
        item.text.position.set(ox + (r.x + r.w / 2) * scale, oy + (r.y + r.h / 2) * scale);
        item.text.alpha = r.discovered ? 0.96 : 0.45;
      }

      mg.lineStyle(1, 0x2b1a14, 0.85);
      for (const b of level.benches) {
        const bx = ox + (b.x + b.w / 2) * scale, by = oy + (b.y + b.h / 2) * scale;
        mg.beginFill(0xffcf56, 1);
        mg.moveTo(bx, by - 5); mg.lineTo(bx + 5, by); mg.lineTo(bx, by + 5); mg.lineTo(bx - 5, by);
        mg.closePath(); mg.endFill();
      }

      // 2 Emerald & Gold Traveling Merchant Markers
      if (level.merchants) {
        for (const m of level.merchants) {
          const mx = ox + (m.x + m.w / 2) * scale, my = oy + (m.y + m.h / 2) * scale;
          mg.lineStyle(2, 0x2b1a14, 0.95);
          mg.beginFill(0x3ec478, 1);
          mg.drawCircle(mx, my, 6.5);
          mg.endFill();
          mg.lineStyle(0);
          mg.beginFill(0xffcf56, 1);
          mg.drawCircle(mx, my, 2.8);
          mg.endFill();
        }
        for (const item of this.merchantMapLabels) {
          const m = item.merchant;
          item.text.position.set(ox + (m.x + m.w / 2) * scale, oy + (m.y + m.h / 2) * scale - 9);
        }
      }

      const px = ox + (player.x + player.w / 2) * scale, py = oy + (player.y + player.h / 2) * scale;
      const pulseR = 9 + Math.sin(time * 7) * 3;
      mg.lineStyle(2.5, 0x9e1c36, 0.92); mg.drawCircle(px, py, pulseR);
      mg.lineStyle(1.5, 0x2b1a14, 1); mg.beginFill(0xffd866, 1); mg.drawCircle(px, py, 5); mg.endFill();
    }
  }

  SG.UI = UI;
})(window);
