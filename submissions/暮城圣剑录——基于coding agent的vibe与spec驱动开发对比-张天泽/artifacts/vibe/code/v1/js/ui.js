(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class UI {
    constructor() {
      this.zoneBannerText = '';
      this.zoneBannerTimer = 0;
      this.currentZoneId = 0;
      this.toastText = '';
      this.toastTimer = 0;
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

    render(ctx, player, boss, level, muted, elapsedTime) {
      const W = SG.CONST.VIEW_W;
      const H = SG.CONST.VIEW_H;

      // 1. Top-left Masks & Silk Spool
      ctx.save();
      for (let i = 0; i < player.maxHp; i++) {
        const mx = 34 + i * 32;
        const my = 34;
        const filled = i < player.hp;

        ctx.fillStyle = filled ? '#f4ede2' : 'rgba(30, 24, 42, 0.78)';
        ctx.strokeStyle = filled ? '#e3d5c0' : '#5e5075';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(mx - 8, my - 4);
        ctx.lineTo(mx - 10, my - 14);
        ctx.lineTo(mx - 3, my - 8);
        ctx.lineTo(mx + 3, my - 8);
        ctx.lineTo(mx + 10, my - 14);
        ctx.lineTo(mx + 8, my - 4);
        ctx.quadraticCurveTo(mx + 9, my + 8, mx, my + 11);
        ctx.quadraticCurveTo(mx - 9, my + 8, mx - 8, my - 4);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();

        if (filled) {
          ctx.fillStyle = '#14101c';
          ctx.beginPath();
          ctx.arc(mx - 3.2, my, 1.8, 0, Math.PI * 2);
          ctx.arc(mx + 3.2, my, 1.8, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Silk gauge bar
      const barX = 26;
      const barY = 58;
      const barW = 186;
      const barH = 12;
      const silkRatio = player.silk / player.maxSilk;
      const canHeal = player.silk >= SG.CONST.PLAYER.HEAL_COST && player.hp < player.maxHp;

      ctx.fillStyle = 'rgba(18, 14, 28, 0.85)';
      ctx.strokeStyle = canHeal ? '#f2cf88' : '#6f5c91';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.roundRect(barX, barY, barW, barH, 6);
      ctx.fill();
      ctx.stroke();

      if (silkRatio > 0) {
        ctx.fillStyle = canHeal ? '#f7e1aa' : '#e6dce8';
        ctx.beginPath();
        ctx.roundRect(barX + 2, barY + 2, (barW - 4) * silkRatio, barH - 4, 4);
        ctx.fill();
      }

      // Heal cost notch
      const healMarkX = barX + (barW * SG.CONST.PLAYER.HEAL_COST) / player.maxSilk;
      ctx.strokeStyle = '#d13448';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(healMarkX, barY - 1);
      ctx.lineTo(healMarkX, barY + barH + 1);
      ctx.stroke();

      ctx.fillStyle = canHeal ? '#f7e1aa' : '#b7abc9';
      ctx.font = '12px "Segoe UI", "Microsoft YaHei", sans-serif';
      ctx.fillText(canHeal ? '丝绸就绪 [C 回血]' : `丝绸 ${Math.floor(player.silk)}%`, barX + barW + 10, barY + 10);

      // Top-right progress / timer / mute indicator
      const zone = level.getZoneInfo(player.x);
      ctx.textAlign = 'right';
      ctx.fillStyle = '#d4c9e3';
      ctx.font = '13px "Segoe UI", "Microsoft YaHei", sans-serif';
      ctx.fillText(`${zone.name}  |  ${elapsedTime.toFixed(1)}s  |  [M] 音效:${muted ? '关' : '开'}`, W - 24, 34);
      ctx.restore();

      // 2. Zone Banner
      if (this.zoneBannerTimer > 0) {
        const alpha = Math.min(1, this.zoneBannerTimer * 1.4, (2.6 - this.zoneBannerTimer) * 3.5 + 0.2);
        ctx.save();
        ctx.globalAlpha = SG.clamp(alpha, 0, 1);
        ctx.textAlign = 'center';
        ctx.fillStyle = '#f6efe4';
        ctx.font = 'bold 26px "Segoe UI", "Microsoft YaHei", sans-serif';
        ctx.fillText(this.zoneBannerText, W / 2, 118);
        ctx.strokeStyle = 'rgba(214, 182, 139, 0.7)';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(W / 2 - 140, 128);
        ctx.lineTo(W / 2 + 140, 128);
        ctx.stroke();
        ctx.restore();
      }

      // 3. Toast notification (checkpoint / phase)
      if (this.toastTimer > 0) {
        ctx.save();
        ctx.globalAlpha = Math.min(1, this.toastTimer * 1.5);
        ctx.textAlign = 'center';
        ctx.fillStyle = '#f2cf88';
        ctx.font = 'bold 16px "Segoe UI", "Microsoft YaHei", sans-serif';
        ctx.fillText(this.toastText, W / 2, 162);
        ctx.restore();
      }

      // 4. Boss Health Bar (Bottom Center)
      if (boss.active && !boss.defeated) {
        const bw = 580;
        const bh = 14;
        const bx = (W - bw) / 2;
        const by = H - 62;
        const hpRatio = boss.hp / boss.maxHp;

        ctx.save();
        ctx.textAlign = 'center';
        ctx.fillStyle = boss.phase >= 3 ? '#f7d89c' : '#e6b8ff';
        ctx.font = 'bold 16px "Segoe UI", "Microsoft YaHei", sans-serif';
        ctx.fillText(`失心蕾丝 · LOST LACE  [阶段 ${boss.phase}/3]`, W / 2, by - 10);

        ctx.fillStyle = 'rgba(14, 8, 22, 0.88)';
        ctx.strokeStyle = boss.phase >= 3 ? '#f2cf88' : '#a452e0';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.roundRect(bx, by, bw, bh, 7);
        ctx.fill();
        ctx.stroke();

        if (hpRatio > 0) {
          const hpGrad = ctx.createLinearGradient(bx, by, bx + bw, by);
          hpGrad.addColorStop(0, '#7822bd');
          hpGrad.addColorStop(1, boss.phase >= 3 ? '#f2cf88' : '#df9cff');
          ctx.fillStyle = hpGrad;
          ctx.beginPath();
          ctx.roundRect(bx + 2, by + 2, (bw - 4) * hpRatio, bh - 4, 5);
          ctx.fill();
        }

        // Phase threshold notches (33% and 66%)
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.45)';
        ctx.lineWidth = 1.5;
        for (const frac of [0.33, 0.66]) {
          const nx = bx + bw * frac;
          ctx.beginPath();
          ctx.moveTo(nx, by + 1);
          ctx.lineTo(nx, by + bh - 1);
          ctx.stroke();
        }
        ctx.restore();
      }

      // 5. Subtle bottom controls bar
      ctx.save();
      ctx.textAlign = 'center';
      ctx.fillStyle = 'rgba(210, 198, 226, 0.62)';
      ctx.font = '12px "Segoe UI", "Microsoft YaHei", sans-serif';
      ctx.fillText('←→↑↓ 移动/上下劈   |   Z 跳跃 · 二段跳 · 长按滑翔 · 贴墙蹬墙跳   |   X 挥刀   |   左Shift 冲刺   |   C 回血   |   Esc 暂停', W / 2, H - 14);
      ctx.restore();
    }
  }

  SG.UI = UI;
})(window);
