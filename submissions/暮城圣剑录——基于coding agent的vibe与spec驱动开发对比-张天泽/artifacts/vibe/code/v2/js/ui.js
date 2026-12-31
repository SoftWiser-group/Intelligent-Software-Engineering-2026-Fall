(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class UI {
    constructor() {
      this.container = new PIXI.Container();
      this.gfx = new PIXI.Graphics();
      this.container.addChild(this.gfx);

      this.zoneBannerText = '';
      this.zoneBannerTimer = 0;
      this.currentZoneId = 0;
      this.toastText = '';
      this.toastTimer = 0;

      const font = '"Segoe UI", "Microsoft YaHei", sans-serif';
      this.silkLabel = PIXI.Text
        ? new PIXI.Text('', { fontFamily: font, fontSize: 12, fill: 0xc5b8d8 })
        : null;
      this.topRightLabel = PIXI.Text
        ? new PIXI.Text('', { fontFamily: font, fontSize: 13, fill: 0xd4c9e3 })
        : null;
      this.bannerLabel = PIXI.Text
        ? new PIXI.Text('', { fontFamily: font, fontSize: 26, fontWeight: 'bold', fill: 0xf6efe4 })
        : null;
      this.toastLabel = PIXI.Text
        ? new PIXI.Text('', { fontFamily: font, fontSize: 16, fontWeight: 'bold', fill: 0xf2cf88 })
        : null;
      this.bossLabel = PIXI.Text
        ? new PIXI.Text('', { fontFamily: font, fontSize: 16, fontWeight: 'bold', fill: 0xe6b8ff })
        : null;
      this.controlsLabel = PIXI.Text
        ? new PIXI.Text(
            '←→↑↓ 移动/贴墙跳方向/上下劈   |   Z 跳跃·二段跳·长按滑翔·蹬墙跳   |   X 挥刀   |   左Shift 冲刺   |   C 吟唱回血   |   Esc 暂停',
            { fontFamily: font, fontSize: 12, fill: 0xd2c6e2 }
          )
        : null;

      if (this.silkLabel) {
        this.silkLabel.position.set(222, 57);
        this.container.addChild(this.silkLabel);
      }
      if (this.topRightLabel) {
        this.topRightLabel.anchor.set(1, 0);
        this.topRightLabel.position.set(SG.CONST.VIEW_W - 24, 22);
        this.container.addChild(this.topRightLabel);
      }
      if (this.bannerLabel) {
        this.bannerLabel.anchor.set(0.5, 0.5);
        this.bannerLabel.position.set(SG.CONST.VIEW_W / 2, 108);
        this.container.addChild(this.bannerLabel);
      }
      if (this.toastLabel) {
        this.toastLabel.anchor.set(0.5, 0.5);
        this.toastLabel.position.set(SG.CONST.VIEW_W / 2, 152);
        this.container.addChild(this.toastLabel);
      }
      if (this.bossLabel) {
        this.bossLabel.anchor.set(0.5, 1);
        this.bossLabel.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H - 70);
        this.container.addChild(this.bossLabel);
      }
      if (this.controlsLabel) {
        this.controlsLabel.anchor.set(0.5, 1);
        this.controlsLabel.alpha = 0.68;
        this.controlsLabel.position.set(SG.CONST.VIEW_W / 2, SG.CONST.VIEW_H - 10);
        this.container.addChild(this.controlsLabel);
      }
    }

    showZoneBanner(zone) {
      if (zone.id === this.currentZoneId) return;
      this.currentZoneId = zone.id;
      this.zoneBannerText = zone.name;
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

      // 1. Top-left Masks
      for (let i = 0; i < player.maxHp; i++) {
        const mx = 34 + i * 32;
        const my = 34;
        const filled = i < player.hp;

        g.beginFill(filled ? 0xf4ede2 : 0x1e182a, filled ? 1 : 0.78);
        g.lineStyle(2, filled ? 0xe3d5c0 : 0x5e5075, 1);
        g.moveTo(mx - 8, my - 4);
        g.lineTo(mx - 10, my - 14);
        g.lineTo(mx - 3, my - 8);
        g.lineTo(mx + 3, my - 8);
        g.lineTo(mx + 10, my - 14);
        g.lineTo(mx + 8, my - 4);
        g.quadraticCurveTo(mx + 9, my + 8, mx, my + 11);
        g.quadraticCurveTo(mx - 9, my + 8, mx - 8, my - 4);
        g.closePath();
        g.endFill();

        if (filled) {
          g.lineStyle(0);
          g.beginFill(0x14101c);
          g.drawCircle(mx - 3.2, my, 1.8);
          g.drawCircle(mx + 3.2, my, 1.8);
          g.endFill();
        }
      }

      // 2. Silk Gauge Bar
      const barX = 26;
      const barY = 58;
      const barW = 186;
      const barH = 12;
      const silkRatio = player.silk / player.maxSilk;
      const canHeal = player.silk >= SG.CONST.PLAYER.HEAL_COST && player.hp < player.maxHp;

      g.beginFill(0x120e1c, 0.88);
      g.lineStyle(1.6, canHeal ? 0xf2cf88 : 0x6f5c91, 1);
      g.drawRoundedRect(barX, barY, barW, barH, 6);
      g.endFill();

      if (silkRatio > 0) {
        g.lineStyle(0);
        g.beginFill(canHeal ? 0xf7e1aa : 0xe6dce8);
        g.drawRoundedRect(barX + 2, barY + 2, Math.max(4, (barW - 4) * silkRatio), barH - 4, 4);
        g.endFill();
      }

      const healMarkX = barX + (barW * SG.CONST.PLAYER.HEAL_COST) / player.maxSilk;
      g.lineStyle(2, 0xd13448, 1);
      g.moveTo(healMarkX, barY - 1);
      g.lineTo(healMarkX, barY + barH + 1);
      g.lineStyle(0);

      if (this.silkLabel) {
        this.silkLabel.text = player.healing
          ? '凝魂吟唱中...'
          : canHeal
            ? '丝绸就绪 [C 吟唱回血]'
            : `丝绸 ${Math.floor(player.silk)}%`;
        this.silkLabel.style.fill = player.healing || canHeal ? 0xf7e1aa : 0xb7abc9;
      }

      if (this.topRightLabel) {
        const zone = level.getZoneInfo(player.x);
        this.topRightLabel.text = `${zone.name}  |  ${elapsedTime.toFixed(1)}s  |  [M] 音效:${muted ? '关' : '开'}`;
      }

      // 3. Zone Banner
      if (this.bannerLabel) {
        if (this.zoneBannerTimer > 0) {
          const alpha = SG.clamp(
            Math.min(1, this.zoneBannerTimer * 1.4, (2.6 - this.zoneBannerTimer) * 3.5 + 0.2),
            0,
            1
          );
          this.bannerLabel.visible = true;
          this.bannerLabel.alpha = alpha;
          this.bannerLabel.text = this.zoneBannerText;
          g.lineStyle(1.5, 0xd6b68b, alpha * 0.75);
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

      // 5. Boss HP Bar
      if (boss.active && !boss.defeated) {
        const bw = 580;
        const bh = 14;
        const bx = (W - bw) / 2;
        const by = H - 62;
        const hpRatio = boss.hp / boss.maxHp;

        if (this.bossLabel) {
          this.bossLabel.visible = true;
          this.bossLabel.text = `失心蕾丝 · LOST LACE  [阶段 ${boss.phase}/3]`;
          this.bossLabel.style.fill = boss.phase >= 3 ? 0xf7d89c : 0xe6b8ff;
        }

        g.beginFill(0x0e0816, 0.9);
        g.lineStyle(2, boss.phase >= 3 ? 0xf2cf88 : 0xa452e0, 1);
        g.drawRoundedRect(bx, by, bw, bh, 7);
        g.endFill();

        if (hpRatio > 0) {
          g.lineStyle(0);
          g.beginFill(boss.phase >= 3 ? 0xf2cf88 : 0xb55cff);
          g.drawRoundedRect(bx + 2, by + 2, Math.max(4, (bw - 4) * hpRatio), bh - 4, 5);
          g.endFill();
        }

        g.lineStyle(1.5, 0xffffff, 0.45);
        for (const frac of [0.33, 0.66]) {
          const nx = bx + bw * frac;
          g.moveTo(nx, by + 1);
          g.lineTo(nx, by + bh - 1);
        }
        g.lineStyle(0);
      } else if (this.bossLabel) {
        this.bossLabel.visible = false;
      }
    }
  }

  SG.UI = UI;
})(window);
