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
      this.container.addChild(this.mapContainer);
      this.mapContainer.addChild(this.mapGfx);
      this.mapContainer.visible = false;
      this.merchantMapLabels = [];
      this.equipSlotTexts = [];

      this.showMap = false;
      this.zoneBannerText = '';
      this.zoneBannerTimer = 0;
      this.currentRoomId = '';
      this.toastText = '';
      this.toastTimer = 0;

      const font = '"Palatino Linotype", "Book Antiqua", Palatino, Georgia, "Noto Serif SC", "Microsoft YaHei", serif';
      this.spellLabel = PIXI.Text ? new PIXI.Text('CLEAVE · 裂空魔杖斩', { fontFamily: font, fontSize: 12, fontWeight: 'bold', letterSpacing: 2, fill: 0xf6ead0, stroke: 0x110c22, strokeThickness: 3 }) : null;
      this.silkLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 12, fontWeight: 'bold', fill: 0xf6ead0, stroke: 0x110c22, strokeThickness: 3 }) : null;
      this.goldLabel = PIXI.Text ? new PIXI.Text('0 G', { fontFamily: font, fontSize: 13.5, fontWeight: 'bold', fill: 0xffdf78, stroke: 0x110c22, strokeThickness: 3.5 }) : null;
      this.equipTitleLabel = PIXI.Text ? new PIXI.Text('道具栏', { fontFamily: font, fontSize: 11.5, fontWeight: 'bold', fill: 0xf4dca6, stroke: 0x110c22, strokeThickness: 3 }) : null;
      this.topRightLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 12.5, fontWeight: 'bold', fill: 0xf6ead0, stroke: 0x110c22, strokeThickness: 3 }) : null;
      this.bannerLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 27, fontWeight: 'bold', fill: 0xf4dca6, stroke: 0x110c22, strokeThickness: 5 }) : null;
      this.toastLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 17, fontWeight: 'bold', fill: 0xffe49c, stroke: 0x110c22, strokeThickness: 4 }) : null;
      this.bossLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 16, fontWeight: 'bold', fill: 0xf4dca6, stroke: 0x110c22, strokeThickness: 4 }) : null;
      this.controlsLabel = PIXI.Text
        ? new PIXI.Text(
            '←→↑↓ 移动/木椅&商人(↑)   |   Z 跳·二段跳·御风   |   X 裂空斩   |   Shift 瞬步   |   C 回3血   |   木椅[E/B]背包   |   Tab 地图',
            { fontFamily: font, fontSize: 11.5, fontWeight: 'bold', fill: 0xf6ead0, stroke: 0x110c22, strokeThickness: 3 }
          )
        : null;

      if (this.spellLabel) { this.spellLabel.position.set(22, 62); this.container.addChild(this.spellLabel); }
      if (this.silkLabel) { this.silkLabel.position.set(364, 50); this.container.addChild(this.silkLabel); }
      if (this.goldLabel) { this.goldLabel.position.set(228, 76); this.container.addChild(this.goldLabel); }
      if (this.equipTitleLabel) { this.equipTitleLabel.position.set(22, 92); this.container.addChild(this.equipTitleLabel); }
      if (PIXI.Text) {
        for (let i = 0; i < 3; i++) {
          const st = new PIXI.Text('', { fontFamily: font, fontSize: 12, fontWeight: 'bold', fill: 0xf6ead0, stroke: 0x110c22, strokeThickness: 3 });
          st.anchor.set(0.5, 0.5);
          st.position.set(82 + i * 36, 98);
          this.container.addChild(st);
          this.equipSlotTexts.push(st);
        }
      }
      if (this.topRightLabel) { this.topRightLabel.anchor.set(1, 0); this.topRightLabel.position.set(SG.CONST.VIEW_W - 26, 20); this.container.addChild(this.topRightLabel); }
      if (this.bannerLabel) { this.bannerLabel.anchor.set(0.5, 0.5); this.bannerLabel.position.set(SG.CONST.VIEW_W / 2, 108); this.container.addChild(this.bannerLabel); }
      if (this.toastLabel) { this.toastLabel.anchor.set(0.5, 0.5); this.toastLabel.position.set(SG.CONST.VIEW_W / 2, 152); this.container.addChild(this.toastLabel); }
      if (this.bossLabel) { this.bossLabel.anchor.set(0.5, 1); this.bossLabel.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H - 70); this.container.addChild(this.bossLabel); }
      if (this.controlsLabel) { this.controlsLabel.anchor.set(0.5, 1); this.controlsLabel.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H - 10); this.container.addChild(this.controlsLabel); }

      if (PIXI.Text) {
        // Dark sepia ink typography for the aged parchment grimoire spread (Small Magic style!)
        this.mapTitle = new PIXI.Text('Painted Meadow Grimoire · 绘境魔导书舆图', {
          fontFamily: font, fontSize: 21, fontWeight: 'bold', fontStyle: 'italic', fill: 0x2b1d12
        });
        this.mapTitle.anchor.set(0, 0); this.mapTitle.position.set(170, 92);
        this.mapContainer.addChild(this.mapTitle);

        this.mapSubNote = new PIXI.Text('「十二处草甸与古堡箱庭，猫吃掉了一页笔记」 · 按 [Tab] 合上魔导书', {
          fontFamily: font, fontSize: 12.5, fontStyle: 'italic', fill: 0x8e2f1b
        });
        this.mapSubNote.anchor.set(1, 0); this.mapSubNote.position.set(1110, 96);
        this.mapContainer.addChild(this.mapSubNote);

        this.mapLegend = new PIXI.Text('◆ 巫师: 当前    ★ 金星: 木椅    ● 翠金: 商人    ■ 朱红: 试炼结界    ■ 紫金: 虚空掠夺者祭坛', {
          fontFamily: font, fontSize: 12.5, fontWeight: 'bold', fill: 0x35261a
        });
        this.mapLegend.anchor.set(0.5, 0); this.mapLegend.position.set(SG.CONST.VIEW_W / 2, 588);
        this.mapContainer.addChild(this.mapLegend);

        const marginalia = [
          { x: 185, y: 545, txt: '★ 木椅按 ↑ 回满血并可按 E/B 装备秘宝', color: 0x3b3287 },
          { x: 1095, y: 545, txt: '● 击杀怪物掉落金币，可向地图标记的商人购宝升级', color: 0x20683c, ax: 1 }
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

    initMapLabels(level) {
      if (!PIXI.Text) return;
      for (const l of this.mapLabels) { if (l.text && l.text.parent) l.text.parent.removeChild(l.text); }
      for (const ml of this.merchantMapLabels) { if (ml.text && ml.text.parent) ml.text.parent.removeChild(ml.text); }
      this.mapLabels.length = 0;
      this.merchantMapLabels.length = 0;
      const font = '"Palatino Linotype", "Book Antiqua", Georgia, "Microsoft YaHei", serif';
      for (const r of level.rooms) {
        const lbl = new PIXI.Text(r.name, { fontFamily: font, fontSize: 11, fontWeight: 'bold', fill: 0x2b1d12 });
        lbl.anchor.set(0.5, 0.5);
        this.mapContainer.addChild(lbl);
        this.mapLabels.push({ room: r, text: lbl });
      }
      if (level.merchants) {
        for (const m of level.merchants) {
          const mlbl = new PIXI.Text(`商·${m.name}`, { fontFamily: font, fontSize: 10.5, fontWeight: 'bold', fill: 0x165b33 });
          mlbl.anchor.set(0.5, 1);
          this.mapContainer.addChild(mlbl);
          this.merchantMapLabels.push({ merchant: m, text: mlbl });
        }
      }
    }

    toggleMap() {
      this.showMap = !this.showMap;
      this.mapContainer.visible = this.showMap;
      return this.showMap;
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
      // Dark indigo circular medallion + concentric gold filigree & emerald vine leaves (Small Magic HUD)
      g.lineStyle(2, active ? 0xffe49c : 0xc9a449, 0.96);
      g.beginFill(0x110c22, 0.86);
      g.drawCircle(cx, cy, r);
      g.endFill();
      g.lineStyle(1, accentColor, active ? 0.95 : 0.55);
      g.drawCircle(cx, cy, r - 4);
      // Botanical leaf accents around rim
      g.lineStyle(0);
      g.beginFill(0x52b832, 0.88);
      g.drawEllipse(cx - r + 2, cy - r * 0.45, 3.5, 2);
      g.drawEllipse(cx + r - 2, cy - r * 0.45, 3.5, 2);
      g.endFill();
      // Core emblem dot/glow
      g.beginFill(accentColor, active ? 0.92 : 0.5);
      if (keyText === 'X') {
        g.moveTo(cx - 7, cy + 5); g.lineTo(cx + 8, cy - 6); g.lineTo(cx + 5, cy - 2); g.lineTo(cx - 5, cy + 7);
      } else if (keyText === 'S') {
        g.drawCircle(cx, cy, 5.5);
      } else {
        g.drawCircle(cx, cy, 6.5);
      }
      g.endFill();
    }

    syncPixi(player, boss, level, muted, elapsedTime) {
      const W = SG.CONST.VIEW_W, H = SG.CONST.VIEW_H;
      const g = this.gfx;
      g.clear();

      const canHeal = player.silk >= SG.CONST.PLAYER.HEAL_COST && player.hp < player.maxHp;

      // Top-left 3 Small Magic Circular Spell Medallions: Cleave(X), Gale Dash(Shift), Zenith Heal(C)
      this._drawSpellMedallion(g, 42, 34, 21, 0xfff2b2, player.slashTimer > 0, 'X');
      this._drawSpellMedallion(g, 92, 34, 21, 0x42c8ff, player.dashCooldown <= 0, 'S');
      this._drawSpellMedallion(g, 142, 34, 21, canHeal || player.healing ? 0xffcf56 : 0x9b7e50, canHeal || player.healing, 'C');

      // Dynamic Vitality Gems (scales smoothly past 7 when HP upgrades purchased)
      const stepX = player.maxHp > 8 ? 20 : 24;
      for (let i = 0; i < player.maxHp; i++) {
        const mx = 188 + i * stepX, my = 26, filled = i < player.hp;
        g.beginFill(filled ? 0xf25c54 : 0x110c22, filled ? 0.96 : 0.78);
        g.lineStyle(1.8, filled ? 0xf4dca6 : 0x7c6a4a, 1);
        g.moveTo(mx, my - 9); g.lineTo(mx + 8, my); g.lineTo(mx, my + 10); g.lineTo(mx - 8, my);
        g.closePath(); g.endFill();
        if (filled) { g.lineStyle(0); g.beginFill(0xfff4d4); g.drawCircle(mx - 2, my - 2.5, 2); g.endFill(); }
      }

      // Arcane Mana Bar (top-left beside medallions)
      const barX = 180, barY = 50, barW = 174, barH = 12;
      const silkRatio = player.silk / Math.max(1, player.maxSilk);
      g.beginFill(0x110c22, 0.88);
      g.lineStyle(1.6, canHeal ? 0xffdf78 : 0xf1d9a4, 0.92);
      g.drawRoundedRect(barX, barY, barW, barH, 6); g.endFill();

      if (silkRatio > 0) {
        g.lineStyle(0);
        g.beginFill(canHeal ? 0xffcf56 : 0x42c8ff);
        g.drawRoundedRect(barX + 2, barY + 2, Math.max(4, (barW - 4) * silkRatio), barH - 4, 4); g.endFill();
      }
      const healMarkX = barX + (barW * SG.CONST.PLAYER.HEAL_COST) / Math.max(1, player.maxSilk);
      g.lineStyle(2, 0xf25c54, 1); g.moveTo(healMarkX, barY - 1); g.lineTo(healMarkX, barY + barH + 1); g.lineStyle(0);

      // Gold Counter Pill + 3 Equipped Charm Slots on HUD
      g.beginFill(0x110c22, 0.84);
      g.lineStyle(1.4, 0xf1d9a4, 0.85);
      g.drawRoundedRect(180, 72, 118, 24, 12);
      g.endFill();
      g.beginFill(0xffcf56, 1);
      g.lineStyle(1.2, 0x804a10, 1);
      g.drawCircle(196, 84, 7.5);
      g.endFill();

      for (let i = 0; i < 3; i++) {
        const sx = 82 + i * 36, sy = 98;
        const eqId = player.equipped && player.equipped[i];
        const eqDef = eqId && SG.ITEMS ? SG.ITEMS[eqId] : null;
        g.beginFill(0x110c22, 0.88);
        g.lineStyle(1.8, eqDef ? eqDef.color : 0x6c5e48, 0.96);
        g.drawRoundedRect(sx - 14, sy - 14, 28, 28, 6);
        g.endFill();
        if (this.equipSlotTexts[i]) {
          this.equipSlotTexts[i].text = eqDef ? eqDef.shortLabel : '·';
          this.equipSlotTexts[i].style.fill = eqDef ? eqDef.color : 0x6c5e48;
        }
      }
      g.lineStyle(0);

      // Top-right dark indigo & gold-rimmed pill backdrop
      g.beginFill(0x110c22, 0.82);
      g.lineStyle(1.4, 0xf1d9a4, 0.78);
      g.drawRoundedRect(W - 426, 13, 410, 30, 15);
      g.endFill();
      g.lineStyle(0);

      if (this.silkLabel) {
        this.silkLabel.text = player.healing ? '辉光吟唱中 (+3血)...' : canHeal ? '法阵就绪 [C 回3血]' : `法力 ${Math.floor(player.silk)}/${player.maxSilk}`;
        this.silkLabel.style.fill = player.healing || canHeal ? 0xffdf78 : 0xf6ead0;
      }
      if (this.goldLabel) {
        this.goldLabel.text = `${player.gold || 0} G`;
      }
      if (this.topRightLabel) {
        const room = level.getRoomAt(player.x + player.w / 2, player.y + player.h / 2);
        this.topRightLabel.text = `${room.name}  |  Tab 魔导书  |  ${elapsedTime.toFixed(1)}s  |  M 音:${muted ? '关' : '开'}`;
      }

      if (this.bannerLabel) {
        if (this.zoneBannerTimer > 0) {
          const alpha = SG.clamp(Math.min(1, this.zoneBannerTimer * 1.4, (2.6 - this.zoneBannerTimer) * 3.5 + 0.2), 0, 1);
          this.bannerLabel.visible = true; this.bannerLabel.alpha = alpha; this.bannerLabel.text = this.zoneBannerText;
          g.lineStyle(2, 0xf1d9a4, alpha * 0.85); g.moveTo(W / 2 - 140, 126); g.lineTo(W / 2 + 140, 126); g.lineStyle(0);
        } else {
          this.bannerLabel.visible = false;
        }
      }

      if (this.toastLabel) {
        if (this.toastTimer > 0) { this.toastLabel.visible = true; this.toastLabel.alpha = Math.min(1, this.toastTimer * 1.5); this.toastLabel.text = this.toastText; }
        else this.toastLabel.visible = false;
      }

      if (boss.active && !boss.defeated) {
        const bw = 600, bh = 15, bx = (W - bw) / 2, by = H - 62, hpRatio = boss.hp / boss.maxHp;
        if (this.bossLabel) {
          this.bossLabel.visible = true;
          this.bossLabel.text = `虚空掠夺者 · ECLIPSE ARCHMAGE  [阶段 ${boss.phase}/3]`;
          this.bossLabel.style.fill = boss.phase >= 3 ? 0xffdf78 : 0xf4dca6;
        }
        g.beginFill(0x110c22, 0.9); g.lineStyle(2, boss.phase >= 3 ? 0xffcf56 : 0xf1d9a4, 1);
        g.drawRoundedRect(bx, by, bw, bh, 7); g.endFill();
        if (hpRatio > 0) {
          g.lineStyle(0); g.beginFill(boss.phase >= 3 ? 0xffcf56 : 0xb85cff);
          g.drawRoundedRect(bx + 2, by + 2, Math.max(4, (bw - 4) * hpRatio), bh - 4, 5); g.endFill();
        }
        g.lineStyle(1.5, 0xf6ead0, 0.6);
        for (const frac of [0.33, 0.66]) { const nx = bx + bw * frac; g.moveTo(nx, by + 1); g.lineTo(nx, by + bh - 1); }
        g.lineStyle(0);
      } else if (this.bossLabel) {
        this.bossLabel.visible = false;
      }

      if (this.showMap) this._drawMinimap(player, level, elapsedTime);
    }

    _drawMinimap(player, level, time) {
      const mg = this.mapGfx;
      mg.clear();
      const W = SG.CONST.VIEW_W, H = SG.CONST.VIEW_H;

      // Backdrop dim
      mg.beginFill(0x0a0716, 0.62);
      mg.drawRect(0, 0, W, H);
      mg.endFill();

      // Open Weathered Hardcover Grimoire Spread (Direct replication of Small Magic Tab Spellbook!)
      const coverX = 120, coverY = 66, coverW = 1040, coverH = 562;
      mg.beginFill(0x1c1833, 0.98);
      mg.lineStyle(3, 0xc9a449, 0.95);
      mg.drawRoundedRect(coverX, coverY, coverW, coverH, 12);
      mg.endFill();

      // Aged tea-stained parchment spread inside cover
      const pageX = coverX + 18, pageY = coverY + 14, pageW = coverW - 36, pageH = coverH - 28;
      mg.beginFill(0xeadbb9, 1);
      mg.lineStyle(2, 0xb89658, 0.9);
      mg.drawRoundedRect(pageX, pageY, pageW, pageH, 6);
      mg.endFill();

      // Tea-stained inner border wash & center spine shadow crease
      mg.lineStyle(6, 0xd8c39a, 0.55);
      mg.drawRoundedRect(pageX + 8, pageY + 8, pageW - 16, pageH - 16, 4);
      mg.lineStyle(0);
      mg.beginFill(0xc2a878, 0.38);
      mg.drawRect(W / 2 - 10, pageY + 4, 20, pageH - 8);
      mg.endFill();
      mg.lineStyle(1.5, 0x8a6d43, 0.6);
      mg.moveTo(W / 2, pageY + 4); mg.lineTo(W / 2, pageY + pageH - 4);
      mg.lineStyle(0);

      // Hanging colored cloth-ribbon bookmarks below book edge
      const ribbons = [0x8e2f1b, 0x3a66d8, 0x528e38, 0xc9a449, 0x6b3a94, 0x3b8a9c, 0xc86438];
      for (let i = 0; i < ribbons.length; i++) {
        const rx = coverX + 260 + i * 86;
        const ry = coverY + coverH - 2;
        mg.beginFill(ribbons[i], 0.95);
        mg.moveTo(rx - 6, ry); mg.lineTo(rx + 6, ry);
        mg.lineTo(rx + 6, ry + 34); mg.lineTo(rx, ry + 26); mg.lineTo(rx - 6, ry + 34);
        mg.closePath(); mg.endFill();
      }

      // Faint geometric grimoire rune circle watermark in top-right parchment margin
      const rcX = coverX + coverW - 120, rcY = pageY + 95;
      mg.lineStyle(1.4, 0x9a7b4f, 0.42);
      mg.drawCircle(rcX, rcY, 54);
      mg.drawCircle(rcX, rcY, 40);
      for (let k = 0; k < 6; k++) {
        const a = (k * Math.PI) / 3 + time * 0.25;
        mg.moveTo(rcX + Math.cos(a) * 40, rcY + Math.sin(a) * 40);
        mg.lineTo(rcX + Math.cos(a + Math.PI * 0.66) * 40, rcY + Math.sin(a + Math.PI * 0.66) * 40);
      }
      mg.lineStyle(0);

      // Map layout inside the two parchment spreads
      const scaleX = (pageW - 96) / level.worldW, scaleY = (pageH - 165) / level.worldH;
      const scale = Math.min(scaleX, scaleY);
      const ox = pageX + (pageW - level.worldW * scale) / 2;
      const oy = pageY + 62 + (pageH - 130 - level.worldH * scale) / 2;

      for (const r of level.rooms) {
        const rx = ox + r.x * scale, ry = oy + r.y * scale, rw = r.w * scale, rh = r.h * scale;
        let fillCol = r.discovered ? 0x8cc06c : 0xdccaa4;
        let strokeCol = r.discovered ? 0x35261a : 0x8e7758;
        if (r.type === 'sky') { fillCol = r.discovered ? 0x7cb0de : 0xd0c6ae; }
        else if (r.type === 'cavern') { fillCol = r.discovered ? 0x789c94 : 0xd0c4a8; }
        else if (r.type === 'arena') { fillCol = r.discovered ? 0xd97568 : 0xd6b598; strokeCol = 0x782418; }
        else if (r.type === 'boss') { fillCol = r.discovered ? 0x9d75cf : 0xcfbba8; strokeCol = 0x482274; }

        mg.beginFill(fillCol, r.discovered ? 0.72 : 0.42);
        mg.lineStyle(2, strokeCol, r.discovered ? 0.92 : 0.55);
        mg.drawRoundedRect(rx, ry, rw, rh, 4);
        mg.endFill();
      }

      for (const item of this.mapLabels) {
        const r = item.room;
        item.text.position.set(ox + (r.x + r.w / 2) * scale, oy + (r.y + r.h / 2) * scale);
        item.text.alpha = r.discovered ? 0.96 : 0.45;
      }

      // 7 Golden bench star markers
      mg.lineStyle(1, 0x35261a, 0.85);
      for (const b of level.benches) {
        const bx = ox + (b.x + b.w / 2) * scale, by = oy + (b.y + b.h / 2) * scale;
        mg.beginFill(0xffcf56, 1);
        mg.moveTo(bx, by - 5); mg.lineTo(bx + 5, by); mg.lineTo(bx, by + 5); mg.lineTo(bx - 5, by);
        mg.closePath(); mg.endFill();
      }

      // 2 Emerald & Gold Merchant Map Markers
      if (level.merchants) {
        for (const m of level.merchants) {
          const mx = ox + (m.x + m.w / 2) * scale, my = oy + (m.y + m.h / 2) * scale;
          mg.lineStyle(2, 0x2b1d12, 0.95);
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

      // Pulsing indigo-and-gold wizard position medallion
      const px = ox + (player.x + player.w / 2) * scale, py = oy + (player.y + player.h / 2) * scale;
      const pulseR = 9 + Math.sin(time * 7) * 3;
      mg.lineStyle(2.5, 0x3a66d8, 0.9); mg.drawCircle(px, py, pulseR);
      mg.lineStyle(1.5, 0x2b1d12, 1); mg.beginFill(0xffcf56, 1); mg.drawCircle(px, py, 5); mg.endFill();
    }
  }

  SG.UI = UI;
})(window);
