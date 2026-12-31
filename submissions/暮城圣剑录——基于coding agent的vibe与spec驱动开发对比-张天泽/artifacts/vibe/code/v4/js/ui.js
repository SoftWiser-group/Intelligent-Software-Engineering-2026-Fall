(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class UI {
    constructor() {
      this.container = new PIXI.Container();
      this.gfx = new PIXI.Graphics();
      this.mapContainer = new PIXI.Container();
      this.mapGfx = new PIXI.Graphics();
      this.mapLabels = [];

      this.container.addChild(this.gfx);
      this.container.addChild(this.mapContainer);
      this.mapContainer.addChild(this.mapGfx);
      this.mapContainer.visible = false;

      this.showMap = false;
      this.zoneBannerText = '';
      this.zoneBannerTimer = 0;
      this.currentRoomId = '';
      this.toastText = '';
      this.toastTimer = 0;

      const font = '"Segoe UI", "Microsoft YaHei", sans-serif';
      this.silkLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 12, fontWeight: 'bold', fill: 0xffffff, stroke: 0x1b2c4d, strokeThickness: 3 }) : null;
      this.topRightLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 13, fontWeight: 'bold', fill: 0xffffff, stroke: 0x1b2c4d, strokeThickness: 3 }) : null;
      this.bannerLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 26, fontWeight: 'bold', fill: 0xffffff, stroke: 0x1a2d54, strokeThickness: 5 }) : null;
      this.toastLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 17, fontWeight: 'bold', fill: 0xffe478, stroke: 0x1a2d54, strokeThickness: 4 }) : null;
      this.bossLabel = PIXI.Text ? new PIXI.Text('', { fontFamily: font, fontSize: 16, fontWeight: 'bold', fill: 0x8ef5ff, stroke: 0x1e133b, strokeThickness: 4 }) : null;
      this.controlsLabel = PIXI.Text
        ? new PIXI.Text(
            '←→↑↓ 移动/长椅坐下(↑)/上下劈   |   Z 跳·二段跳·长按滑翔·蹬墙跳   |   X 挥剑   |   左Shift 冲刺   |   C 吟唱回3血   |   Tab 地图',
            { fontFamily: font, fontSize: 12, fontWeight: 'bold', fill: 0xf4f9ff, stroke: 0x162847, strokeThickness: 3 }
          )
        : null;

      if (this.silkLabel) { this.silkLabel.position.set(224, 57); this.container.addChild(this.silkLabel); }
      if (this.topRightLabel) { this.topRightLabel.anchor.set(1, 0); this.topRightLabel.position.set(SG.CONST.VIEW_W - 24, 22); this.container.addChild(this.topRightLabel); }
      if (this.bannerLabel) { this.bannerLabel.anchor.set(0.5, 0.5); this.bannerLabel.position.set(SG.CONST.VIEW_W / 2, 108); this.container.addChild(this.bannerLabel); }
      if (this.toastLabel) { this.toastLabel.anchor.set(0.5, 0.5); this.toastLabel.position.set(SG.CONST.VIEW_W / 2, 152); this.container.addChild(this.toastLabel); }
      if (this.bossLabel) { this.bossLabel.anchor.set(0.5, 1); this.bossLabel.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H - 70); this.container.addChild(this.bossLabel); }
      if (this.controlsLabel) { this.controlsLabel.anchor.set(0.5, 1); this.controlsLabel.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H - 10); this.container.addChild(this.controlsLabel); }

      // Map title & legend
      if (PIXI.Text) {
        this.mapTitle = new PIXI.Text('箱庭遗迹地图 · [Tab 关闭]', {
          fontFamily: font, fontSize: 20, fontWeight: 'bold', fill: 0xf5fbff
        });
        this.mapTitle.anchor.set(0.5, 0);
        this.mapTitle.position.set(SG.CONST.VIEW_W / 2, 92);
        this.mapContainer.addChild(this.mapTitle);

        this.mapLegend = new PIXI.Text('● 青色: 主角位置   ■ 金色: 休息长椅   ■ 橙红: 多波连战斗技场   ■ 紫晶: 虚空掠夺者圣殿', {
          fontFamily: font, fontSize: 13, fill: 0xd4e9ff
        });
        this.mapLegend.anchor.set(0.5, 0);
        this.mapLegend.position.set(SG.CONST.VIEW_W / 2, 596);
        this.mapContainer.addChild(this.mapLegend);
      }
    }

    initMapLabels(level) {
      if (!PIXI.Text) return;
      for (const l of this.mapLabels) {
        if (l.parent) l.parent.removeChild(l);
      }
      this.mapLabels.length = 0;
      const font = '"Segoe UI", "Microsoft YaHei", sans-serif';
      for (const r of level.rooms) {
        const lbl = new PIXI.Text(r.name, { fontFamily: font, fontSize: 11, fontWeight: 'bold', fill: 0xffffff });
        lbl.anchor.set(0.5, 0.5);
        this.mapContainer.addChild(lbl);
        this.mapLabels.push({ room: r, text: lbl });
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

    showToast(text, duration = 2.0) {
      this.toastText = text;
      this.toastTimer = duration;
    }

    update(dt) {
      if (this.zoneBannerTimer > 0) this.zoneBannerTimer = Math.max(0, this.zoneBannerTimer - dt);
      if (this.toastTimer > 0) this.toastTimer = Math.max(0, this.toastTimer - dt);
    }

    syncPixi(player, boss, level, muted, elapsedTime) {
      const W = SG.CONST.VIEW_W;
      const H = SG.CONST.VIEW_H;
      const g = this.gfx;
      g.clear();

      // 1. Top-left Anime Heart/Crystal HP Icons (7 Max HP!)
      for (let i = 0; i < player.maxHp; i++) {
        const mx = 34 + i * 28;
        const my = 32;
        const filled = i < player.hp;

        g.beginFill(filled ? 0xff5e7e : 0x1c2c4a, filled ? 1 : 0.72);
        g.lineStyle(2, filled ? 0xffffff : 0x7aa4d9, 1);
        g.moveTo(mx, my - 10);
        g.lineTo(mx + 10, my);
        g.lineTo(mx, my + 11);
        g.lineTo(mx - 10, my);
        g.closePath();
        g.endFill();

        if (filled) {
          g.lineStyle(0);
          g.beginFill(0xffd4df);
          g.drawCircle(mx - 2.5, my - 3, 2.2);
          g.endFill();
        }
      }

      // 2. Energy / Silk Gauge Bar
      const barX = 26;
      const barY = 58;
      const barW = 186;
      const barH = 12;
      const silkRatio = player.silk / player.maxSilk;
      const canHeal = player.silk >= SG.CONST.PLAYER.HEAL_COST && player.hp < player.maxHp;

      g.beginFill(0x162542, 0.88);
      g.lineStyle(1.8, canHeal ? 0xffdf78 : 0x7cb8f2, 1);
      g.drawRoundedRect(barX, barY, barW, barH, 6);
      g.endFill();

      if (silkRatio > 0) {
        g.lineStyle(0);
        g.beginFill(canHeal ? 0xffdf78 : 0x68e8ff);
        g.drawRoundedRect(barX + 2, barY + 2, Math.max(4, (barW - 4) * silkRatio), barH - 4, 4);
        g.endFill();
      }

      const healMarkX = barX + (barW * SG.CONST.PLAYER.HEAL_COST) / player.maxSilk;
      g.lineStyle(2, 0xff5268, 1);
      g.moveTo(healMarkX, barY - 1);
      g.lineTo(healMarkX, barY + barH + 1);
      g.lineStyle(0);

      if (this.silkLabel) {
        this.silkLabel.text = player.healing
          ? '凝光吟唱中 (+3血)...'
          : canHeal
            ? '星能就绪 [C 吟唱回3血]'
            : `星能 ${Math.floor(player.silk)}%`;
        this.silkLabel.style.fill = player.healing || canHeal ? 0xffe478 : 0xe4f2ff;
      }

      if (this.topRightLabel) {
        const room = level.getRoomAt(player.x + player.w / 2, player.y + player.h / 2);
        this.topRightLabel.text = `${room.name}  |  [Tab] 地图  |  ${elapsedTime.toFixed(1)}s  |  [M] 音效:${muted ? '关' : '开'}`;
      }

      // 3. Zone Banner
      if (this.bannerLabel) {
        if (this.zoneBannerTimer > 0) {
          const alpha = SG.clamp(Math.min(1, this.zoneBannerTimer * 1.4, (2.6 - this.zoneBannerTimer) * 3.5 + 0.2), 0, 1);
          this.bannerLabel.visible = true;
          this.bannerLabel.alpha = alpha;
          this.bannerLabel.text = this.zoneBannerText;
          g.lineStyle(2, 0xffdf78, alpha * 0.85);
          g.moveTo(W / 2 - 140, 126);
          g.lineTo(W / 2 + 140, 126);
          g.lineStyle(0);
        } else {
          this.bannerLabel.visible = false;
        }
      }

      // 4. Toast
      if (this.toastLabel) {
        if (this.toastTimer > 0) {
          this.toastLabel.visible = true;
          this.toastLabel.alpha = Math.min(1, this.toastTimer * 1.5);
          this.toastLabel.text = this.toastText;
        } else {
          this.toastLabel.visible = false;
        }
      }

      // 5. Boss HP Bar (虚空掠夺者)
      if (boss.active && !boss.defeated) {
        const bw = 600;
        const bh = 15;
        const bx = (W - bw) / 2;
        const by = H - 62;
        const hpRatio = boss.hp / boss.maxHp;

        if (this.bossLabel) {
          this.bossLabel.visible = true;
          this.bossLabel.text = `虚空掠夺者 · VOID REAVER  [阶段 ${boss.phase}/3]`;
          this.bossLabel.style.fill = boss.phase >= 3 ? 0x8ef5ff : 0xe6b8ff;
        }

        g.beginFill(0x1a1033, 0.9);
        g.lineStyle(2, boss.phase >= 3 ? 0x7ef5ff : 0xb55cff, 1);
        g.drawRoundedRect(bx, by, bw, bh, 7);
        g.endFill();

        if (hpRatio > 0) {
          g.lineStyle(0);
          g.beginFill(boss.phase >= 3 ? 0x6ef2ff : 0xb55cff);
          g.drawRoundedRect(bx + 2, by + 2, Math.max(4, (bw - 4) * hpRatio), bh - 4, 5);
          g.endFill();
        }

        g.lineStyle(1.5, 0xffffff, 0.55);
        for (const frac of [0.33, 0.66]) {
          const nx = bx + bw * frac;
          g.moveTo(nx, by + 1);
          g.lineTo(nx, by + bh - 1);
        }
        g.lineStyle(0);
      } else if (this.bossLabel) {
        this.bossLabel.visible = false;
      }

      // 6. Tab Box-Garden Map Overlay
      if (this.showMap) {
        this._drawMinimap(player, level, elapsedTime);
      }
    }

    _drawMinimap(player, level, time) {
      const mg = this.mapGfx;
      mg.clear();

      const panelX = 140;
      const panelY = 76;
      const panelW = 1000;
      const panelH = 560;

      // Backdrop panel
      mg.beginFill(0x11203d, 0.92);
      mg.lineStyle(2.5, 0x7ec8ff, 0.9);
      mg.drawRoundedRect(panelX, panelY, panelW, panelH, 14);
      mg.endFill();

      // Map coordinate transform
      const mapPadX = 48;
      const mapPadY = 66;
      const scaleX = (panelW - mapPadX * 2) / level.worldW;
      const scaleY = (panelH - mapPadY * 2 - 20) / level.worldH;
      const scale = Math.min(scaleX, scaleY);
      const ox = panelX + (panelW - level.worldW * scale) / 2;
      const oy = panelY + 56 + (panelH - 110 - level.worldH * scale) / 2;

      // Draw all 9 room outlines (Hollow Knight box-garden style!)
      for (const r of level.rooms) {
        const rx = ox + r.x * scale;
        const ry = oy + r.y * scale;
        const rw = r.w * scale;
        const rh = r.h * scale;

        let fillCol = r.discovered ? 0x2c669e : 0x1b365e;
        let strokeCol = r.discovered ? 0x8ae8ff : 0x4f78ad;
        if (r.type === 'sky') {
          fillCol = r.discovered ? 0x3b86c9 : 0x224973;
          strokeCol = 0xb8f0ff;
        } else if (r.type === 'cavern') {
          fillCol = r.discovered ? 0x1f6b7a : 0x15404d;
          strokeCol = 0x6ef5e8;
        } else if (r.type === 'arena') {
          fillCol = r.discovered ? 0x8a3a42 : 0x4a242b;
          strokeCol = 0xff9466;
        } else if (r.type === 'boss') {
          fillCol = r.discovered ? 0x562b8c : 0x331c54;
          strokeCol = 0xd88aff;
        }

        mg.beginFill(fillCol, r.discovered ? 0.85 : 0.55);
        mg.lineStyle(2, strokeCol, 0.95);
        mg.drawRoundedRect(rx, ry, rw, rh, 4);
        mg.endFill();
      }

      // Position room labels
      for (const item of this.mapLabels) {
        const r = item.room;
        item.text.position.set(ox + (r.x + r.w / 2) * scale, oy + (r.y + r.h / 2) * scale);
        item.text.alpha = r.discovered ? 0.95 : 0.5;
      }

      // Draw all 5 Benches (gold squares)
      mg.lineStyle(0);
      for (const b of level.benches) {
        const bx = ox + (b.x + b.w / 2) * scale;
        const by = oy + (b.y + b.h / 2) * scale;
        mg.beginFill(0xffdf78, 1);
        mg.drawRect(bx - 4, by - 4, 8, 8);
        mg.endFill();
      }

      // Draw Pulsing Player Position Marker!
      const px = ox + (player.x + player.w / 2) * scale;
      const py = oy + (player.y + player.h / 2) * scale;
      const pulseR = 9 + Math.sin(time * 7) * 3;
      mg.lineStyle(2.5, 0x6ef5ff, 0.85);
      mg.drawCircle(px, py, pulseR);
      mg.lineStyle(0);
      mg.beginFill(0xffffff, 1);
      mg.drawCircle(px, py, 5);
      mg.endFill();
    }
  }

  SG.UI = UI;
})(window);
