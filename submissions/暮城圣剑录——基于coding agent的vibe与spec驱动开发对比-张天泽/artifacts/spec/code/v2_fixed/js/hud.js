// 画布内 HUD 与古书舆图（HUD-01 ~ HUD-10, MAP-01 ~ MAP-06, TM-02）
import { CANVAS_W, CANVAS_H, FONT_MAIN, FONT_WORLD, ITEMS, PLAYER_CFG } from './constants.js';
import { clamp } from './physics.js';

export function formatTime(sec) {
  const s = Math.max(0, Math.floor(sec));
  const mm = String(Math.floor(s / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return `${mm}:${ss}`;
}

export class HudAndMap {
  constructor(textures, hudLayer, mapLayer, levelData) {
    this.textures = textures;
    this.hudLayer = hudLayer;
    this.mapLayer = mapLayer;
    this.levelData = levelData;

    this.roomBanner = { text: '', timer: 0, duration: 2.6 };
    this.vanquishedVisible = false;
    this.vanquishedAlpha = 0;
    this.mapOpen = false;
    this.astrolabeAngle = 0;

    this._buildHud();
    this._buildMap();
  }

  _buildHud() {
    this.hudGfx = new PIXI.Graphics();
    this.hudLayer.addChild(this.hudGfx);

    // 4 枚技能圆章文字 HUD-02
    const medDefs = [
      { key: 'Z', label: '双跳' },
      { key: '⇧', label: '瞬步' },
      { key: 'C', label: '回血' },
      { key: 'Z', label: '滑翔' },
    ];
    this.medTexts = medDefs.map((d, idx) => {
      const cx = 48 + idx * 56;
      const cy = 46;
      const kt = new PIXI.Text(d.key, {
        fontFamily: FONT_MAIN,
        fontSize: 15,
        fontWeight: 'bold',
        fill: '#FFE8A0',
      });
      kt.anchor.set(0.5);
      kt.position.set(cx, cy - 1);

      const lt = new PIXI.Text(d.label, {
        fontFamily: FONT_MAIN,
        fontSize: 10.5,
        fontWeight: 'bold',
        fill: '#E2D1B5',
        stroke: '#12081B',
        strokeThickness: 3,
      });
      lt.anchor.set(0.5, 0);
      lt.position.set(cx, cy + 24);
      this.hudLayer.addChild(kt, lt);
      return { kt, lt };
    });

    // 丝线数值文字 HUD-03
    this.silkText = new PIXI.Text('', {
      fontFamily: FONT_MAIN,
      fontSize: 11,
      fontWeight: 'bold',
      fill: '#EAF8FF',
      stroke: '#12081B',
      strokeThickness: 3,
    });
    this.silkText.position.set(440, 50);
    this.hudLayer.addChild(this.silkText);

    // 金币图标与文字 HUD-04
    this.coinIcon = new PIXI.Sprite(this.textures.prop_coin);
    this.coinIcon.anchor.set(0.5);
    this.coinIcon.width = 18;
    this.coinIcon.height = 18;
    this.coinIcon.position.set(280, 82);
    this.hudLayer.addChild(this.coinIcon);

    this.goldText = new PIXI.Text('0 G', {
      fontFamily: FONT_MAIN,
      fontSize: 13.5,
      fontWeight: 'bold',
      fill: '#FFE27A',
      stroke: '#12081B',
      strokeThickness: 3,
    });
    this.goldText.position.set(294, 73);
    this.hudLayer.addChild(this.goldText);

    // 3 格护符栏简称 HUD-04
    this.slotTexts = [];
    for (let i = 0; i < 3; i++) {
      const st = new PIXI.Text('', {
        fontFamily: FONT_MAIN,
        fontSize: 12.5,
        fontWeight: 'bold',
        fill: '#FFE8A0',
      });
      st.anchor.set(0.5);
      st.position.set(392 + i * 32, 82);
      this.hudLayer.addChild(st);
      this.slotTexts.push(st);
    }

    // 右上信息栏 HUD-05
    this.topRightText = new PIXI.Text('', {
      fontFamily: FONT_MAIN,
      fontSize: 12.5,
      fontWeight: 'bold',
      fill: '#F3E4C8',
      stroke: '#12081B',
      strokeThickness: 3,
      align: 'right',
    });
    this.topRightText.anchor.set(1, 0);
    this.topRightText.position.set(CANVAS_W - 22, 20);
    this.hudLayer.addChild(this.topRightText);

    // 无敌徽章 HUD-05 / PL-31
    this.godBadgeText = new PIXI.Text('◆ 无敌模式 (A 关) ◆', {
      fontFamily: FONT_MAIN,
      fontSize: 12,
      fontWeight: 'bold',
      fill: '#FFE27A',
      stroke: '#12081B',
      strokeThickness: 3,
    });
    this.godBadgeText.anchor.set(1, 0);
    this.godBadgeText.position.set(CANVAS_W - 22, 48);
    this.godBadgeText.visible = false;
    this.hudLayer.addChild(this.godBadgeText);

    // 房间横幅 HUD-06
    this.bannerText = new PIXI.Text('', {
      fontFamily: FONT_MAIN,
      fontSize: 22,
      fontWeight: 'bold',
      fill: '#F6DCB0',
      stroke: '#12081B',
      strokeThickness: 5,
      letterSpacing: 3,
    });
    this.bannerText.anchor.set(0.5);
    this.bannerText.position.set(640, 108);
    this.bannerText.visible = false;
    this.hudLayer.addChild(this.bannerText);

    // 提示文字 HUD-08
    this.toastText = new PIXI.Text('', {
      fontFamily: FONT_MAIN,
      fontSize: 15,
      fontWeight: 'bold',
      fill: '#FFE49C',
      stroke: '#12081B',
      strokeThickness: 4,
    });
    this.toastText.anchor.set(0.5);
    this.toastText.position.set(640, 152);
    this.toastText.visible = false;
    this.hudLayer.addChild(this.toastText);

    // Boss 血条标题 HUD-07
    this.bossTitleText = new PIXI.Text('', {
      fontFamily: FONT_MAIN,
      fontSize: 15.5,
      fontWeight: 'bold',
      fill: '#F4D498',
      stroke: '#12081B',
      strokeThickness: 4,
    });
    this.bossTitleText.anchor.set(0.5, 1);
    this.bossTitleText.position.set(640, 650);
    this.bossTitleText.visible = false;
    this.hudLayer.addChild(this.bossTitleText);

    // Boss 陨落字幕 HUD-09
    this.vanquishedContainer = new PIXI.Container();
    this.vanquishedContainer.visible = false;
    this.vanquishedGfx = new PIXI.Graphics();
    this.vanquishedMain = new PIXI.Text('虚 空 掠 夺 者   已 陨 落', {
      fontFamily: FONT_MAIN,
      fontSize: 42,
      fontWeight: 'bold',
      fill: '#FFE69C',
      stroke: '#14081F',
      strokeThickness: 7,
      letterSpacing: 6,
    });
    this.vanquishedMain.anchor.set(0.5);
    this.vanquishedMain.position.set(640, 346);
    this.vanquishedSub = new PIXI.Text('✦  VOID REAVER VANQUISHED  ✦', {
      fontFamily: FONT_MAIN,
      fontSize: 15,
      fontWeight: 'bold',
      fill: '#F2C8D4',
      stroke: '#12081B',
      strokeThickness: 4,
      letterSpacing: 4,
    });
    this.vanquishedSub.anchor.set(0.5);
    this.vanquishedSub.position.set(640, 388);
    this.vanquishedContainer.addChild(this.vanquishedGfx, this.vanquishedMain, this.vanquishedSub);
    this.hudLayer.addChild(this.vanquishedContainer);

    // 底部操作说明 HUD-10
    this.bottomHelpText = new PIXI.Text(
      '←→ 移动  ·  Z 跳/二段跳/滑翔  ·  X 斩击  ·  Shift 瞬步  ·  C 回血  ·  ↑ 圣椅/行商  ·  Tab 舆图  ·  Esc 暂停',
      {
        fontFamily: FONT_MAIN,
        fontSize: 11.5,
        fill: '#D8C4AA',
        stroke: '#12081B',
        strokeThickness: 3,
      }
    );
    this.bottomHelpText.anchor.set(0.5, 1);
    this.bottomHelpText.position.set(640, 708);
    this.bottomHelpText.alpha = 0.84;
    this.hudLayer.addChild(this.bottomHelpText);
  }

  _buildMap() {
    this.mapLayer.visible = false;
    this.mapBgGfx = new PIXI.Graphics();
    this.mapAstroGfx = new PIXI.Graphics();
    this.mapAstroGfx.position.set(640, 360);
    this.mapContentGfx = new PIXI.Graphics();
    this.mapLabelsLayer = new PIXI.Container();

    this.mapLayer.addChild(this.mapBgGfx, this.mapAstroGfx, this.mapContentGfx, this.mapLabelsLayer);

    // 静态古书外观 MAP-02
    const g = this.mapBgGfx;
    g.beginFill(0x090410, 0.74).drawRect(0, 0, CANVAS_W, CANVAS_H).endFill();
    // 书皮
    g.lineStyle(3, 0xe6bf7c, 0.85);
    g.beginFill(0x281632, 0.96);
    g.drawRoundedRect(120, 52, 1040, 616, 14);
    g.endFill();
    // 书页
    g.lineStyle(1.5, 0xb89660, 0.72);
    g.beginFill(0x1b1026, 0.96);
    g.drawRoundedRect(142, 70, 996, 580, 8);
    g.endFill();
    // 书脊阴影
    g.lineStyle(0);
    g.beginFill(0x090410, 0.45);
    g.drawRect(634, 72, 12, 576);
    g.endFill();
    // 7 条书签丝带
    const ribbonCols = [0xc83e54, 0x52dcff, 0x9b4cff, 0xe6bf7c, 0x62b858, 0xe8884a, 0xd85898];
    for (let i = 0; i < 7; i++) {
      const ry = 112 + i * 68;
      g.beginFill(ribbonCols[i], 0.85);
      g.drawPolygon([1138, ry, 1172, ry, 1164, ry + 14, 1172, ry + 28, 1138, ry + 28]);
      g.endFill();
    }

    // 旋转星盘水印
    const ag = this.mapAstroGfx;
    ag.lineStyle(1.5, 0xe6bf7c, 0.14);
    ag.drawCircle(0, 0, 210);
    ag.drawCircle(0, 0, 155);
    ag.drawCircle(0, 0, 88);
    for (let i = 0; i < 12; i++) {
      const a = (i * Math.PI) / 6;
      ag.moveTo(Math.cos(a) * 88, Math.sin(a) * 88);
      ag.lineTo(Math.cos(a) * 210, Math.sin(a) * 210);
    }

    // 5 条舆图文案 MAP-06
    const emblem = new PIXI.Text('✦ CHRONICLE ATLAS ✦', {
      fontFamily: FONT_MAIN, fontSize: 11, fontWeight: 'bold', fill: '#E6BF7C', letterSpacing: 3,
    });
    emblem.anchor.set(0.5, 0);
    emblem.position.set(640, 80);

    const title = new PIXI.Text('暮城古域舆图', {
      fontFamily: FONT_MAIN, fontSize: 24, fontWeight: 'bold', fill: '#F6DCB0', letterSpacing: 5,
    });
    title.anchor.set(0.5, 0);
    title.position.set(640, 96);

    this.mapDiscoveredText = new PIXI.Text('', {
      fontFamily: FONT_MAIN, fontSize: 12.5, fontWeight: 'bold', fill: '#E2D1B5',
    });
    this.mapDiscoveredText.anchor.set(0, 0.5);
    this.mapDiscoveredText.position.set(168, 616);

    const legend = new PIXI.Text('◆ 圣椅   ■ 行商   ● 当前位置', {
      fontFamily: FONT_MAIN, fontSize: 12.5, fontWeight: 'bold', fill: '#E6BF7C',
    });
    legend.anchor.set(0.5, 0.5);
    legend.position.set(640, 616);

    const closeHint = new PIXI.Text('按 Tab 或 Esc 关闭舆图', {
      fontFamily: FONT_MAIN, fontSize: 12.5, fill: '#CBB69A',
    });
    closeHint.anchor.set(1, 0.5);
    closeHint.position.set(1112, 616);

    this.mapLayer.addChild(emblem, title, this.mapDiscoveredText, legend, closeHint);

    // 预建 12 房间标签
    this.mapRoomLabels = this.levelData.rooms.map((r) => {
      const t = new PIXI.Text('', {
        fontFamily: FONT_WORLD,
        fontSize: 11,
        fontWeight: 'bold',
        fill: '#F3E4C8',
        stroke: '#12081B',
        strokeThickness: 3,
        align: 'center',
      });
      t.anchor.set(0.5);
      this.mapLabelsLayer.addChild(t);
      return { room: r, text: t };
    });
  }

  showRoomBanner(roomName) {
    this.roomBanner.text = roomName;
    this.roomBanner.timer = 2.6;
    this.roomBanner.duration = 2.6;
  }

  showVanquished() {
    this.vanquishedVisible = true;
    this.vanquishedAlpha = 0;
  }

  reset() {
    this.roomBanner.timer = 0;
    this.vanquishedVisible = false;
    this.vanquishedAlpha = 0;
    this.mapOpen = false;
    this.mapLayer.visible = false;
  }

  setMapOpen(open) {
    this.mapOpen = open;
    this.mapLayer.visible = open;
  }

  getRoomAtCanvasPoint(cx, cy) {
    if (!this.mapOpen) return null;
    const ox = 168;
    const oy = 140;
    const mw = 944;
    const mh = 446;
    const sx = mw / this.levelData.world.w;
    const sy = mh / this.levelData.world.h;
    for (const r of this.levelData.rooms) {
      const rx = ox + r.x * sx;
      const ry = oy + r.y * sy;
      const rw = r.w * sx;
      const rh = r.h * sy;
      if (cx >= rx && cx <= rx + rw && cy >= ry && cy <= ry + rh) {
        return r;
      }
    }
    return null;
  }

  update(dt, gameTime, visible, player, economy, world, boss, audio, elapsedTime, toastState, isPanelOpen) {
    this.hudLayer.visible = visible;
    if (!visible) return;

    const g = this.hudGfx;
    g.clear();

    // 1. 技能圆章 HUD-02
    const avail = [
      player.canDoubleJump || player.grounded,
      player.dashCooldown <= 0 && (player.grounded || player.wallSlideDir !== 0 || player.canAirDash),
      player.canHealNow(),
      !player.grounded,
    ];
    for (let i = 0; i < 4; i++) {
      const cx = 48 + i * 56;
      const cy = 46;
      const on = avail[i];
      if (on) {
        g.beginFill(0xffe08a, 0.16).drawCircle(cx, cy, 24).endFill();
      }
      g.lineStyle(2, on ? 0xe6bf7c : 0x5c4a64, on ? 0.95 : 0.65);
      g.beginFill(on ? 0x261538 : 0x160d20, 0.9);
      g.drawCircle(cx, cy, 20);
      g.endFill();
      g.lineStyle(0);
      this.medTexts[i].kt.style.fill = on ? '#FFE8A0' : '#7A6882';
      this.medTexts[i].lt.alpha = on ? 0.95 : 0.55;
    }

    // 2. 生命菱形 HUD-03
    for (let i = 0; i < player.maxHp; i++) {
      const dx = 282 + i * 24;
      const dy = 30;
      const filled = i < player.hp;
      g.lineStyle(1.5, filled ? 0xf0cf86 : 0x6b5064, 0.95);
      g.beginFill(filled ? 0xe6465c : 0x2a1426, 0.95);
      g.drawPolygon([dx, dy - 10, dx + 9, dy, dx, dy + 10, dx - 9, dy]);
      g.endFill();
      if (filled) {
        g.lineStyle(0);
        g.beginFill(0xffa4b4, 0.72);
        g.drawPolygon([dx, dy - 6, dx + 4, dy - 1, dx, dy + 1, dx - 4, dy - 1]);
        g.endFill();
      }
    }
    g.lineStyle(0);

    // 3. 丝线条 HUD-03
    const barX = 272;
    const barY = 52;
    const barW = 160;
    const barH = 12;
    const silkRatio = clamp(player.silk / player.maxSilk, 0, 1);
    const canHeal = player.silk >= PLAYER_CFG.healCost;
    g.lineStyle(1.5, 0xe6bf7c, 0.78);
    g.beginFill(0x160d22, 0.9);
    g.drawRoundedRect(barX, barY, barW, barH, 4);
    g.endFill();
    g.lineStyle(0);
    if (silkRatio > 0) {
      g.beginFill(canHeal ? 0xffe484 : 0x56dcff, 0.95);
      g.drawRoundedRect(barX + 2, barY + 2, (barW - 4) * silkRatio, barH - 4, 3);
      g.endFill();
    }
    // 45 丝线刻度线
    const tickX = barX + barW * (PLAYER_CFG.healCost / player.maxSilk);
    g.lineStyle(1.5, 0xfff5d0, 0.8);
    g.moveTo(tickX, barY);
    g.lineTo(tickX, barY + barH);
    g.lineStyle(0);
    this.silkText.text = `${Math.floor(player.silk)}/${player.maxSilk}`;

    // 4. 金币与 3 格护符槽 HUD-04
    this.goldText.text = `${economy.gold} G`;
    for (let i = 0; i < 3; i++) {
      const sx = 379 + i * 32;
      const sy = 69;
      const charmId = economy.equippedCharms[i];
      if (charmId && ITEMS[charmId]) {
        const def = ITEMS[charmId];
        g.lineStyle(1.8, def.colorHex, 0.95);
        g.beginFill(0x281438, 0.92);
        g.drawRoundedRect(sx, sy, 26, 26, 5);
        g.endFill();
        this.slotTexts[i].text = def.short;
        this.slotTexts[i].style.fill = def.color;
      } else {
        g.lineStyle(1.2, 0xe6bf7c, 0.35);
        g.beginFill(0x140b20, 0.76);
        g.drawRoundedRect(sx, sy, 26, 26, 5);
        g.endFill();
        this.slotTexts[i].text = '';
      }
    }
    g.lineStyle(0);

    // 5. 右上信息栏 & 无敌徽章 HUD-05
    const curRoom = world.getRoomAt(player.getCenterX(), player.getCenterY());
    const muteStr = audio.muted ? 'M 音:关' : 'M 音:开';
    this.topRightText.text = `${curRoom.name}  ·  ${formatTime(elapsedTime)}  ·  Tab 舆图  ·  ${muteStr}  ·  Esc 暂停`;
    this.godBadgeText.visible = player.godMode;

    // 6. 房间横幅 HUD-06
    if (this.roomBanner.timer > 0 && (!boss || boss.state !== 'dying')) {
      this.roomBanner.timer = Math.max(0, this.roomBanner.timer - dt);
      const elapsed = this.roomBanner.duration - this.roomBanner.timer;
      let a = 1;
      if (elapsed < 0.25) a = elapsed / 0.25;
      else if (this.roomBanner.timer < 0.55) a = this.roomBanner.timer / 0.55;
      this.bannerText.text = `✦  ${this.roomBanner.text}  ✦`;
      this.bannerText.alpha = clamp(a, 0, 1);
      this.bannerText.visible = this.roomBanner.timer > 0;
    } else {
      this.bannerText.visible = false;
    }

    // 7. 提示文字 HUD-08（商店/背包打开时不画在画布上，补充 1）
    const outroT = boss && boss.state === 'dying' ? boss.outroTime : -1;
    if (!isPanelOpen && toastState && toastState.remaining > 0 && !(outroT >= 2.9)) {
      this.toastText.text = toastState.text;
      this.toastText.alpha = Math.min(1, 1.5 * toastState.remaining);
      this.toastText.visible = true;
    } else {
      this.toastText.visible = false;
    }

    // 8. Boss 血条 HUD-07
    const showBossBar = boss && boss.isBarVisible();
    const isDying = boss && boss.state === 'dying';
    const barAlpha = isDying && outroT >= 2.9
      ? clamp(1 - (outroT - 2.9) / 0.85, 0, 1)
      : 1;
    this.bossTitleText.visible = showBossBar && barAlpha > 0.005;
    if (showBossBar && barAlpha > 0.005) {
      this.bossTitleText.text = isDying
        ? '虚空掠夺者 · 渊翼魔君  [核心崩解中...]'
        : `虚空掠夺者 · 渊翼魔君  [阶段 ${boss.phase}/3]`;
      this.bossTitleText.style.fill = isDying
        ? '#FF9AA8'
        : (boss.phase === 3 ? '#FFDF78' : '#F4D498');
      this.bossTitleText.alpha = barAlpha;

      const bx = 330;
      const by = 658;
      const bw = 620;
      const bh = 16;
      const borderCol = isDying ? 0xff6880 : (boss.phase === 3 ? 0xffcf56 : 0xe6bf7c);
      g.lineStyle(2, borderCol, barAlpha);
      g.beginFill(0x160c22, 0.92 * barAlpha);
      g.drawRoundedRect(bx, by, bw, bh, 6);
      g.endFill();
      g.lineStyle(0);

      if (!isDying && boss.hp > 0) {
        const fillCol = boss.phase === 3 ? 0xffa838 : (boss.phase === 2 ? 0xc052ff : 0xd6365e);
        const fillW = Math.max(4, 616 * clamp(boss.hp / boss.maxHp, 0, 1));
        g.beginFill(fillCol, barAlpha);
        g.drawRoundedRect(bx + 2, by + 2, fillW, 12, 4);
        g.endFill();
      }
      // 33% 和 66% 竖直刻度线
      g.lineStyle(1.5, 0xf6ead0, 0.55 * barAlpha);
      for (const ratio of [0.33, 0.66]) {
        const mx = bx + bw * ratio;
        g.moveTo(mx, by);
        g.lineTo(mx, by + bh);
      }
      g.lineStyle(0);
    }

    // 9. Boss 陨落字幕 HUD-09
    if (isDying && outroT >= 3.08) {
      const a1 = clamp((outroT - 3.08) / 0.35, 0, 1);
      const a2 = clamp((4.6 - outroT) / 0.3, 0, 1);
      const a = a1 * a2;
      this.vanquishedContainer.visible = a > 0.005;
      if (this.vanquishedContainer.visible) {
        const bandH = 122 * (0.78 + 0.22 * a1);
        const bandTop = 360 - bandH * 0.5;
        const halfLen = 340 + 180 * a1;
        const vg = this.vanquishedGfx;
        vg.clear();
        vg.beginFill(0x0c0514, 0.68 * a);
        vg.drawRect(0, bandTop, CANVAS_W, bandH);
        vg.endFill();
        vg.lineStyle(2, 0xffe28a, 0.9 * a);
        vg.moveTo(640 - halfLen, bandTop + 8);
        vg.lineTo(640 + halfLen, bandTop + 8);
        vg.moveTo(640 - halfLen, bandTop + bandH - 8);
        vg.lineTo(640 + halfLen, bandTop + bandH - 8);
        vg.lineStyle(0);

        const sc = 0.92 + 0.08 * a1;
        this.vanquishedMain.scale.set(sc);
        this.vanquishedMain.alpha = a;
        this.vanquishedSub.alpha = 0.95 * a;
      }
    } else {
      this.vanquishedContainer.visible = false;
    }

    // 10. 古书舆图更新 MAP-01 ~ MAP-06
    if (this.mapOpen) {
      this._renderMap(dt, gameTime, player, world);
    }
  }

  _renderMap(dt, gameTime, player, world) {
    this.astrolabeAngle += 0.14 * dt;
    this.mapAstroGfx.rotation = this.astrolabeAngle;

    const g = this.mapContentGfx;
    g.clear();

    const ox = 168;
    const oy = 140;
    const mw = 944;
    const mh = 446;
    const sx = mw / this.levelData.world.w;
    const sy = mh / this.levelData.world.h;

    const toMapX = (wx) => ox + wx * sx;
    const toMapY = (wy) => oy + wy * sy;

    const typeColors = {
      normal: 0x4a325c,
      cavern: 0x3b2250,
      sky: 0x42567c,
      arena: 0x6a2e52,
      boss: 0x7c1f3a,
    };

    const curRoom = world.getRoomAt(player.getCenterX(), player.getCenterY());

    for (const item of this.mapRoomLabels) {
      const r = item.room;
      const disc = world.discoveredRooms.has(r.id);
      const rx = toMapX(r.x);
      const ry = toMapY(r.y);
      const rw = r.w * sx;
      const rh = r.h * sy;

      if (disc) {
        const isCur = r.id === curRoom.id;
        g.lineStyle(isCur ? 2.2 : 1.4, isCur ? 0xffe27a : 0xdcb872, isCur ? 1 : 0.72);
        g.beginFill(typeColors[r.type] || 0x4a325c, isCur ? 0.92 : 0.78);
        g.drawRoundedRect(rx + 1, ry + 1, rw - 2, rh - 2, 4);
        g.endFill();
        item.text.text = r.name.split('·')[0].trim();
        item.text.style.fill = isCur ? '#FFE8A0' : '#F3E4C8';
        item.text.alpha = 0.95;
      } else {
        g.lineStyle(1, 0x8a7294, 0.35);
        g.beginFill(0x160c20, 0.48);
        g.drawRoundedRect(rx + 1, ry + 1, rw - 2, rh - 2, 4);
        g.endFill();
        item.text.text = '???';
        item.text.style.fill = '#8A7294';
        item.text.alpha = 0.65;
      }
      item.text.position.set(rx + rw * 0.5, ry + rh * 0.5);
    }

    // 圣椅标记
    g.lineStyle(0);
    for (const b of this.levelData.benches) {
      const br = world.getRoomAt(b.x + b.w * 0.5, b.y + b.h * 0.5);
      if (!world.discoveredRooms.has(br.id)) continue;
      const bx = toMapX(b.x + b.w * 0.5);
      const by = toMapY(b.y + b.h * 0.5);
      const isCur = b.id === world.currentBenchId;
      g.beginFill(isCur ? 0xffe27a : 0x56dcff, 1);
      g.drawPolygon([bx, by - 5, bx + 5, by, bx, by + 5, bx - 5, by]);
      g.endFill();
    }

    // 商人标记
    for (const m of this.levelData.merchants) {
      const mr = world.getRoomAt(m.x + m.w * 0.5, m.y + m.h * 0.5);
      if (!world.discoveredRooms.has(mr.id)) continue;
      const mx = toMapX(m.x + m.w * 0.5);
      const my = toMapY(m.y + m.h * 0.5);
      g.beginFill(0xffcf56, 1);
      g.drawRect(mx - 4, my - 4, 8, 8);
      g.endFill();
    }

    // 玩家脉冲点
    const px = toMapX(player.getCenterX());
    const py = toMapY(player.getCenterY());
    const pulse = 6 + 3 * Math.sin(6 * gameTime);
    g.lineStyle(2, 0xffe49c, 0.85);
    g.drawCircle(px, py, pulse);
    g.lineStyle(0);
    g.beginFill(0xfff4d0, 1);
    g.drawCircle(px, py, 4);
    g.endFill();

    this.mapDiscoveredText.text = `已探索区域：${world.discoveredRooms.size} / ${this.levelData.rooms.length}`;
  }
}
