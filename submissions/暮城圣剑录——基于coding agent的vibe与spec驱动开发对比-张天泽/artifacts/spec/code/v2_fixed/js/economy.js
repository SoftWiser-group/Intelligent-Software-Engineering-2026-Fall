// 经济、金币物理与磁吸、护符与强化（GD-01 ~ GD-05, IT-01 ~ IT-05, SP-03 ~ SP-07, BN-08, FX-10, AS-11）
import { ITEMS, PLAYER_CFG } from './constants.js';
import { clamp, randRange, rectOverlap } from './physics.js';

export class EconomyManager {
  constructor() {
    this.resetNewGame();
  }

  resetNewGame() {
    this.gold = 0;
    this.ownedCharms = [];
    this.equippedCharms = [];
    this.upgradeCounts = {
      hp_upgrade: 0,
      mana_upgrade: 0,
    };
  }

  hasCharm(id) {
    return this.ownedCharms.includes(id);
  }

  isEquipped(id) {
    return this.equippedCharms.includes(id);
  }

  getUpgradeCount(id) {
    return this.upgradeCounts[id] || 0;
  }

  getItemPrice(id) {
    const def = ITEMS[id];
    if (!def) return 0;
    if (def.type === 'charm') return def.price;
    const count = this.getUpgradeCount(id);
    return def.basePrice + def.priceStep * count;
  }

  canBuy(id) {
    const def = ITEMS[id];
    if (!def) return { ok: false, reason: 'invalid' };
    if (def.type === 'charm') {
      if (this.hasCharm(id)) return { ok: false, reason: 'owned' };
    } else {
      if (this.getUpgradeCount(id) >= def.maxCount) return { ok: false, reason: 'maxed' };
    }
    const price = this.getItemPrice(id);
    if (this.gold < price) return { ok: false, reason: 'gold', price };
    return { ok: true, price };
  }

  buyItem(id, player) {
    const def = ITEMS[id];
    const check = this.canBuy(id);
    if (!check.ok) {
      let msg = '';
      if (check.reason === 'owned') msg = `已拥有「${def.name}」`;
      else if (check.reason === 'maxed') msg = `「${def.name}」已强化至上限`;
      else msg = `金币不足（需 ${check.price}G）`;
      return { ok: false, message: msg, duration: 1.4, sound: 'buy_fail' };
    }

    this.gold -= check.price;
    if (def.type === 'charm') {
      this.ownedCharms.push(id);
      return {
        ok: true,
        message: `◆ 购得「${def.name}」！坐上圣椅按 E/B 装备 ◆`,
        duration: 2.2,
        sound: 'buy_ok',
      };
    }

    if (id === 'hp_upgrade') {
      this.upgradeCounts.hp_upgrade += 1;
      player.maxHp = Math.min(PLAYER_CFG.maxHpCap, player.maxHp + 1);
      player.hp = Math.min(player.maxHp, player.hp + 1);
      return {
        ok: true,
        message: `◆ 购得「${def.name}」！生命上限 +1 ◆`,
        duration: 2.2,
        sound: 'buy_ok',
      };
    }

    if (id === 'mana_upgrade') {
      this.upgradeCounts.mana_upgrade += 1;
      player.maxSilk += 25;
      player.silk = Math.min(player.maxSilk, player.silk + 25);
      return {
        ok: true,
        message: `◆ 购得「${def.name}」！灵力上限 +25 ◆`,
        duration: 2.2,
        sound: 'buy_ok',
      };
    }

    return { ok: false, message: '', duration: 0, sound: null };
  }

  toggleEquip(id, coinManager) {
    const def = ITEMS[id];
    if (!def || def.type !== 'charm' || !this.hasCharm(id)) {
      return { ok: false, message: '', duration: 0, playSound: false };
    }

    const idx = this.equippedCharms.indexOf(id);
    if (idx !== -1) {
      this.equippedCharms.splice(idx, 1);
      if (id === 'magnet_stone' && coinManager) {
        coinManager.releaseAllMagnetized();
      }
      return {
        ok: true,
        equipped: false,
        message: `已卸下「${def.name}」`,
        duration: 1.6,
        playSound: true,
      };
    }

    if (this.equippedCharms.length >= 3) {
      return {
        ok: false,
        equipped: false,
        message: '道具栏已满（最多装备 3 件），请先卸下一件',
        duration: 1.8,
        playSound: false,
      };
    }

    this.equippedCharms.push(id);
    return {
      ok: true,
      equipped: true,
      message: `◆ 已装备「${def.name}」 ◆`,
      duration: 1.6,
      playSound: true,
    };
  }

  unequipSlot(slotIndex, coinManager) {
    const id = this.equippedCharms[slotIndex];
    if (!id) return null;
    return this.toggleEquip(id, coinManager);
  }
}

export class CoinManager {
  constructor(textures, layer, vfx, audio) {
    this.textures = textures;
    this.layer = layer;
    this.vfx = vfx;
    this.audio = audio;

    this.trailGfx = new PIXI.Graphics();
    this.trailGfx.blendMode = PIXI.BLEND_MODES.ADD;
    this.layer.addChild(this.trailGfx);

    this.coins = [];
    this.magRingCooldown = 0;
  }

  clear() {
    for (const c of this.coins) {
      if (c.spr.parent) c.spr.parent.removeChild(c.spr);
      c.spr.destroy();
    }
    this.coins.length = 0;
    this.trailGfx.clear();
    this.magRingCooldown = 0;
  }

  releaseAllMagnetized() {
    for (const c of this.coins) {
      if (c.magnetized) {
        c.magnetized = false;
        c.trail.length = 0;
      }
    }
  }

  // GD-01
  spawnCoins(x, y, count, value) {
    for (let i = 0; i < count; i++) {
      const spr = new PIXI.Sprite(this.textures.prop_coin);
      spr.anchor.set(0.5);
      spr.width = 20;
      spr.height = 20;
      spr.position.set(x, y);
      this.layer.addChild(spr);

      this.coins.push({
        x,
        y,
        vx: randRange(-140, 140),
        vy: -randRange(230, 415),
        value,
        index: i,
        age: 0,
        life: 28,
        magnetDelay: 0.24 + 0.055 * i + randRange(0, 0.035),
        magnetized: false,
        magTime: 0,
        phase: randRange(0, Math.PI * 2),
        trail: [],
        spr,
      });
    }
  }

  update(dt, gameTime, solids, oneWays, player, economy) {
    if (this.magRingCooldown > 0) this.magRingCooldown = Math.max(0, this.magRingCooldown - dt);

    const hasMagnet = economy.isEquipped('magnet_stone');
    const pcx = player.getCenterX();
    const pcy = player.getCenterY() - 2;
    const playerSpeed = Math.hypot(player.vx, player.vy);
    const pickupBox = { x: player.x - 10, y: player.y - 10, w: player.w + 20, h: player.h + 20 };

    this.trailGfx.clear();

    for (let i = this.coins.length - 1; i >= 0; i--) {
      const c = this.coins[i];
      c.age += dt;
      c.life -= dt;
      if (c.life <= 0) {
        if (c.spr.parent) c.spr.parent.removeChild(c.spr);
        c.spr.destroy();
        this.coins.splice(i, 1);
        continue;
      }

      // 磁吸触发 IT-04
      if (!hasMagnet && c.magnetized) {
        c.magnetized = false;
        c.trail.length = 0;
      } else if (hasMagnet && !c.magnetized && c.age >= c.magnetDelay) {
        if (Math.hypot(pcx - c.x, pcy - c.y) < 520) {
          c.magnetized = true;
          c.magTime = 0;
        }
      }

      if (c.magnetized) {
        c.magTime += dt;
        const ramp = Math.min(1, c.magTime / 0.42);
        const dx = pcx - c.x;
        const dy = pcy - c.y;
        const d = Math.hypot(dx, dy);
        const nx = d > 1e-4 ? dx / d : 0;
        const ny = d > 1e-4 ? dy / d : 0;
        const s = c.index % 2 === 0 ? 1 : -1;
        const pullSpd = 190 + 470 * ramp * ramp + playerSpeed * 0.65;
        const swirlSpd = d > 48 ? (1 - ramp) * 145 * s : 0;
        const tvx = nx * pullSpd + -ny * swirlSpd;
        const tvy = ny * pullSpd + nx * swirlSpd;
        const lerpA = Math.min(1, dt * (6.8 + 11.5 * ramp));
        c.vx += (tvx - c.vx) * lerpA;
        c.vy += (tvy - c.vy) * lerpA;
        c.x += c.vx * dt;
        c.y += c.vy * dt;

        c.trail.push({ x: c.x, y: c.y });
        if (c.trail.length > 8) c.trail.shift();

        // 绘制磁吸拖尾 FX-10
        const segs = c.trail.length - 1;
        for (let k = 0; k < segs; k++) {
          const f = (k + 1) / segs;
          const p0 = c.trail[k];
          const p1 = c.trail[k + 1];
          this.trailGfx.lineStyle(1.5 + 4.5 * f, 0x56dcff, 0.48 * f);
          this.trailGfx.moveTo(p0.x, p0.y);
          this.trailGfx.lineTo(p1.x, p1.y);
          this.trailGfx.lineStyle(0.8 + 2.2 * f, 0xfff0a8, 0.72 * f);
          this.trailGfx.moveTo(p0.x, p0.y);
          this.trailGfx.lineTo(p1.x, p1.y);
        }
      } else {
        // 普通物理 GD-02
        const r = 9;
        c.vy = Math.min(820, c.vy + 960 * dt);

        // 水平移动
        const nx = c.x + c.vx * dt;
        const hBox = { x: nx - r, y: c.y - r, w: r * 2, h: r * 2 };
        let hHit = false;
        for (let s = 0; s < solids.length; s++) {
          if (rectOverlap(hBox, solids[s])) {
            hHit = true;
            break;
          }
        }
        if (hHit) {
          c.vx *= -0.45;
        } else {
          c.x = nx;
        }

        // 竖直移动
        const prevBottom = c.y + r;
        const ny = c.y + c.vy * dt;
        const vBox = { x: c.x - r, y: ny - r, w: r * 2, h: r * 2 };
        let landedTop = null;
        let hitCeilBottom = null;

        if (c.vy >= 0) {
          for (let s = 0; s < solids.length; s++) {
            const sr = solids[s];
            if (rectOverlap(vBox, sr)) {
              if (landedTop === null || sr.y < landedTop) landedTop = sr.y;
            }
          }
          for (let p = 0; p < oneWays.length; p++) {
            const ow = oneWays[p];
            if (c.x + r > ow.x && c.x - r < ow.x + ow.w && prevBottom <= ow.y + 8 && ny + r >= ow.y) {
              if (landedTop === null || ow.y < landedTop) landedTop = ow.y;
            }
          }
          if (landedTop !== null) {
            c.y = landedTop - r;
            c.vy = Math.abs(c.vy) > 95 ? -c.vy * 0.42 : 0;
            c.vx *= 0.72;
          } else {
            c.y = ny;
          }
        } else {
          for (let s = 0; s < solids.length; s++) {
            const sr = solids[s];
            if (rectOverlap(vBox, sr)) {
              if (hitCeilBottom === null || sr.y + sr.h > hitCeilBottom) hitCeilBottom = sr.y + sr.h;
            }
          }
          if (hitCeilBottom !== null) {
            c.y = hitCeilBottom + r;
            c.vy = 0;
          } else {
            c.y = ny;
          }
        }
      }

      // 拾取检测 GD-03
      let picked = false;
      if (c.age >= 0.16) {
        const cBox = { x: c.x - 9, y: c.y - 9, w: 18, h: 18 };
        if (rectOverlap(pickupBox, cBox)) picked = true;
        else if (c.magnetized && Math.hypot(pcx - c.x, pcy - c.y) < 16) picked = true;
      }

      if (picked) {
        economy.gold += c.value;
        this.audio.play('coin');
        if (c.magnetized) {
          this.vfx.spawnSparks(pcx, pcy, 5, 0x56dcff);
          this.vfx.spawnSparks(pcx, pcy, 3, 0xffe27a);
          if (this.magRingCooldown <= 0) {
            this.vfx.spawnRing(pcx, pcy, 36, 0x56dcff, 0.22);
            this.magRingCooldown = 0.075;
          }
        } else {
          this.vfx.spawnSparks(c.x, c.y, 4, 0xffe27a);
        }
        if (c.spr.parent) c.spr.parent.removeChild(c.spr);
        c.spr.destroy();
        this.coins.splice(i, 1);
        continue;
      }

      // 渲染金币 AS-11, GD-04
      const distP = Math.hypot(pcx - c.x, pcy - c.y);
      const nearScale = distP < 38 ? 0.68 + 0.32 * (distP / 38) : 1;
      const omega = c.magnetized ? 16 : 7.5;
      const flipScale = 0.65 + 0.35 * Math.cos(omega * gameTime + c.phase);
      const yOff = c.magnetized ? 0 : 2 * Math.sin(5 * gameTime + c.phase);

      c.spr.position.set(c.x, c.y + yOff);
      c.spr.width = 20 * nearScale * flipScale;
      c.spr.height = 20 * nearScale;
      c.spr.alpha = c.life < 3 ? Math.max(0.25, c.life / 3) : 1;
    }
  }
}
