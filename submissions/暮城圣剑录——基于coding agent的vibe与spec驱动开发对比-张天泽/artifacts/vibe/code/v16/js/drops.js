(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  SG.ITEMS = {
    lucky_dice: {
      id: 'lucky_dice',
      kind: 'charm',
      name: '幸运骰子',
      shortLabel: '骰',
      price: 45,
      color: 0xffcf56,
      hex: '#ffcf56',
      desc: '装备于道具栏后，受到伤害时有 30% 概率免疫此次伤害。'
    },
    magnet_stone: {
      id: 'magnet_stone',
      kind: 'charm',
      name: '磁吸石',
      shortLabel: '磁',
      price: 35,
      color: 0x56dcff,
      hex: '#56dcff',
      desc: '装备于道具栏后，可大范围自动吸附并拾取怪物掉落的金币。'
    },
    damage_scroll: {
      id: 'damage_scroll',
      kind: 'charm',
      name: '增伤卷轴',
      shortLabel: '卷',
      price: 55,
      color: 0xf25c6e,
      hex: '#f25c6e',
      desc: '装备于道具栏后，使圣剑裂空斩伤害提高 50%（18 → 27）。'
    },
    hp_upgrade: {
      id: 'hp_upgrade',
      kind: 'upgrade',
      stat: 'hp',
      amount: 1,
      name: '圣血秘药',
      shortLabel: '血',
      basePrice: 40,
      stepPrice: 30,
      maxPurchases: 4,
      color: 0xe6465c,
      hex: '#e6465c',
      desc: '立即永久提升 1 点生命上限，并恢复生命（最多可购买 4 次）。'
    },
    mana_upgrade: {
      id: 'mana_upgrade',
      kind: 'upgrade',
      stat: 'mana',
      amount: 25,
      name: '星灵圣瓶',
      shortLabel: '灵',
      basePrice: 35,
      stepPrice: 25,
      maxPurchases: 4,
      color: 0x56dcff,
      hex: '#56dcff',
      desc: '立即永久提升 25 点灵力上限，并补充灵力（最多可购买 4 次）。'
    }
  };

  SG.getUpgradePrice = function (itemDef, purchaseCount) {
    if (!itemDef || itemDef.kind !== 'upgrade') return itemDef ? itemDef.price : 0;
    return itemDef.basePrice + (purchaseCount || 0) * itemDef.stepPrice;
  };

  class GoldCoin {
    constructor(x, y, vx, vy, value, coinTex, opts = {}) {
      this.x = x;
      this.y = y;
      this.vx = vx;
      this.vy = vy;
      this.r = 9;
      this.value = value || 6;
      this.life = 28.0;
      this.age = 0;
      this.magnetDelay = opts.magnetDelay !== undefined ? opts.magnetDelay : (0.24 + Math.random() * 0.06);
      this.pickupDelay = opts.pickupDelay !== undefined ? opts.pickupDelay : 0.16;
      this.bobPhase = Math.random() * Math.PI * 2;
      this.magnetized = false;
      this.magnetTime = 0;
      this.curveSign = ((opts.index || 0) % 2 === 0) ? 1 : -1;
      this.trail = [];
      this.sparkTimer = 0;
      this.dead = false;

      this.sprite = null;
      this.baseScale = 1;
      if (coinTex && coinTex.width > 1 && typeof PIXI !== 'undefined') {
        this.sprite = new PIXI.Sprite(coinTex);
        this.sprite.anchor.set(0.5, 0.5);
        this.sprite.width = 20;
        this.sprite.height = 20;
        this.baseScale = Math.abs(this.sprite.scale.y) || 1;
        this.sprite.position.set(this.x, this.y);
      }
    }

    getRect() {
      return { x: this.x - this.r, y: this.y - this.r, w: this.r * 2, h: this.r * 2 };
    }
  }

  class DropManager {
    constructor() {
      this.container = new PIXI.Container();
      this.gfx = new PIXI.Graphics();
      this.spriteLayer = new PIXI.Container();
      this.container.addChild(this.gfx);
      this.container.addChild(this.spriteLayer);
      this.coins = [];
      this._time = 0;
      this._absorbRingCd = 0;
      this._magnetPulse = 0;
      this._magnetRingPhase = 0;
    }

    clear() {
      for (const c of this.coins) {
        if (c.sprite && c.sprite.parent) c.sprite.parent.removeChild(c.sprite);
      }
      this.coins.length = 0;
      this._absorbRingCd = 0;
      this._magnetPulse = 0;
      this.gfx.clear();
    }

    spawnCoins(x, y, count = 4, valueEach = 6, coinTex = null) {
      for (let i = 0; i < count; i++) {
        const vx = (Math.random() - 0.5) * 280;
        const vy = -230 - Math.random() * 185;
        const magnetDelay = 0.24 + i * 0.055 + Math.random() * 0.035;
        const c = new GoldCoin(x, y, vx, vy, valueEach, coinTex, { index: i, magnetDelay });
        if (c.sprite) this.spriteLayer.addChild(c.sprite);
        this.coins.push(c);
      }
    }

    _drawHeroMagnetAura(g, pcx, pcy, magnetActive, pulse) {
      if (!magnetActive) return;

      // Subtle passive magnetic field & orbiting specks when Magnet Stone is equipped
      const baseAlpha = 0.14 + 0.14 * pulse;
      g.lineStyle(1.4, 0x56dcff, baseAlpha);
      g.drawCircle(pcx, pcy, 26 + Math.sin(this._time * 3.8) * 2.5);
      for (let k = 0; k < 2; k++) {
        const ang = this._time * 3.4 + k * Math.PI;
        const mx = pcx + Math.cos(ang) * 29;
        const my = pcy + Math.sin(ang) * 29;
        g.lineStyle(0);
        g.beginFill(0x8cf0ff, 0.45 + 0.45 * pulse);
        g.drawCircle(mx, my, 2.2);
        g.endFill();
      }

      // Active inward-contracting pull rings while coins are flying to the hero
      if (pulse > 0.02) {
        g.lineStyle(0);
        g.beginFill(0x56dcff, 0.14 * pulse);
        g.drawCircle(pcx, pcy, 22 + pulse * 10);
        g.endFill();

        for (let rIdx = 0; rIdx < 2; rIdx++) {
          const p = (this._magnetRingPhase + rIdx * 0.5) % 1;
          const radius = 86 - p * 70; // contracts inward 86 -> 16
          const ringAlpha = Math.sin(p * Math.PI) * 0.58 * pulse;
          g.lineStyle(1.6 + (1 - p) * 1.2, 0x56dcff, ringAlpha);
          g.drawCircle(pcx, pcy, radius);
        }
        g.lineStyle(0);
      }
    }

    _drawCoinMagnetFx(g, c, pcx, pcy) {
      // Soft cyan-gold halo behind flying coin
      g.lineStyle(0);
      g.beginFill(0x56dcff, 0.24);
      g.drawCircle(c.x, c.y, 14);
      g.endFill();
      g.beginFill(0xffe88c, 0.20);
      g.drawCircle(c.x, c.y, 9);
      g.endFill();

      // Subtle curved magnetic tether beam between coin and hero chest
      const mx = (c.x + pcx) * 0.5;
      const my = (c.y + pcy) * 0.5;
      const dx = pcx - c.x;
      const dy = pcy - c.y;
      const d = Math.hypot(dx, dy) || 1;
      const bow = Math.min(28, d * 0.14) * c.curveSign;
      const cx = mx - (dy / d) * bow;
      const cy = my + (dx / d) * bow;
      const tetherAlpha = Math.min(0.45, 0.16 + Math.min(1, c.magnetTime / 0.25) * 0.26);
      g.lineStyle(1.5, 0x56dcff, tetherAlpha);
      g.moveTo(c.x, c.y);
      g.quadraticCurveTo(cx, cy, pcx, pcy);
      g.lineStyle(0);

      // Tapered cyan + bright gold comet ribbon along recent flight positions
      const len = c.trail.length;
      for (let tIdx = 1; tIdx < len; tIdx++) {
        const p0 = c.trail[tIdx - 1];
        const p1 = c.trail[tIdx];
        const frac = tIdx / (len - 1);
        g.lineStyle(1.5 + frac * 4.5, 0x56dcff, frac * 0.48);
        g.moveTo(p0.x, p0.y);
        g.lineTo(p1.x, p1.y);
        g.lineStyle(0.8 + frac * 2.2, 0xfff0a8, frac * 0.72);
        g.moveTo(p0.x, p0.y);
        g.lineTo(p1.x, p1.y);
      }
      g.lineStyle(0);
    }

    update(dt, player, level, effects, sfx) {
      this._time += dt;
      this._absorbRingCd = Math.max(0, this._absorbRingCd - dt);
      this._magnetRingPhase = (this._magnetRingPhase + dt * 2.2) % 1;
      const g = this.gfx;
      g.clear();
      if (!player) return;

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2 - 2;
      const magnetActive = typeof player.hasEquipped === 'function' && player.hasEquipped('magnet_stone');
      const solids = level ? level.getSolidRects() : [];
      const oneWays = level ? level.getOneWayPlatforms() : [];
      const pickupRect = { x: player.x - 10, y: player.y - 10, w: player.w + 20, h: player.h + 20 };

      let pullingCount = 0;

      for (let i = this.coins.length - 1; i >= 0; i--) {
        const c = this.coins[i];
        c.age += dt;
        c.life -= dt;
        if (c.life <= 0) {
          if (c.sprite && c.sprite.parent) c.sprite.parent.removeChild(c.sprite);
          this.coins.splice(i, 1);
          continue;
        }

        const dx = pcx - c.x;
        const dy = pcy - c.y;
        const dist = Math.hypot(dx, dy);

        if (magnetActive && c.age >= c.magnetDelay && (c.magnetized || dist < 520)) {
          if (!c.magnetized) {
            c.magnetized = true;
            c.magnetTime = 0;
            c.trail = [{ x: c.x, y: c.y }];
            if (effects) {
              effects.spawnSparkles(c.x, c.y, 2, {
                color: [0x56dcff, 0xfff2b2], sizeMin: 6, sizeMax: 10, speedMax: 50, lifeMin: 0.16, lifeMax: 0.28
              });
            }
          }
          c.magnetTime += dt;
          const ramp = Math.min(1, c.magnetTime / 0.42);
          const heroSpd = Math.hypot(player.vx || 0, player.vy || 0);
          const pullSpeed = 190 + 470 * ramp * ramp + heroSpd * 0.65;
          const nx = dx / Math.max(dist, 1);
          const ny = dy / Math.max(dist, 1);
          const swirlFactor = dist > 48 ? (1 - ramp) * 145 * c.curveSign : 0;
          const targetVx = nx * pullSpeed - ny * swirlFactor;
          const targetVy = ny * pullSpeed + nx * swirlFactor;
          const steer = Math.min(1, dt * (6.8 + 11.5 * ramp));
          c.vx += (targetVx - c.vx) * steer;
          c.vy += (targetVy - c.vy) * steer;
          c.x += c.vx * dt;
          c.y += c.vy * dt;

          c.trail.push({ x: c.x, y: c.y });
          if (c.trail.length > 8) c.trail.shift();

          c.sparkTimer -= dt;
          if (c.sparkTimer <= 0 && effects) {
            c.sparkTimer = 0.055;
            effects.spawnParticles(c.x, c.y, 1, {
              color: [0x56dcff, 0xffe894], speedMin: 10, speedMax: 34, lifeMin: 0.14, lifeMax: 0.24,
              sizeMin: 2.2, sizeMax: 3.6, gravity: 0
            });
          }
        } else {
          c.magnetized = false;
          c.trail.length = 0;
          c.vy = Math.min(820, c.vy + 960 * dt);
          const nx = c.x + c.vx * dt;
          let blockedX = false;
          for (const s of solids) {
            if (nx + c.r > s.x && nx - c.r < s.x + s.w && c.y + c.r > s.y && c.y - c.r < s.y + s.h) {
              c.vx = -c.vx * 0.45;
              blockedX = true;
              break;
            }
          }
          if (!blockedX) c.x = nx;

          const prevBottom = c.y + c.r;
          const ny = c.y + c.vy * dt;
          let landedY = false;
          for (const s of solids) {
            if (c.x + c.r > s.x && c.x - c.r < s.x + s.w && ny + c.r > s.y && ny - c.r < s.y + s.h) {
              if (c.vy > 0) {
                c.y = s.y - c.r;
                c.vy = Math.abs(c.vy) > 95 ? -c.vy * 0.42 : 0;
                c.vx *= 0.72;
              } else {
                c.y = s.y + s.h + c.r;
                c.vy = 0;
              }
              landedY = true;
              break;
            }
          }
          if (!landedY && c.vy >= 0) {
            for (const p of oneWays) {
              if (c.x + c.r > p.x && c.x - c.r < p.x + p.w && prevBottom <= p.y + 8 && ny + c.r >= p.y) {
                c.y = p.y - c.r;
                c.vy = Math.abs(c.vy) > 95 ? -c.vy * 0.42 : 0;
                c.vx *= 0.72;
                landedY = true;
                break;
              }
            }
          }
          if (!landedY) c.y = ny;
        }

        const distNow = Math.hypot(pcx - c.x, pcy - c.y);
        const collected = c.magnetized
          ? (distNow < 16)
          : (c.age >= c.pickupDelay && SG.rectsOverlap(pickupRect, c.getRect()));

        if (collected) {
          if (typeof player.addGold === 'function') player.addGold(c.value);
          else player.gold = (player.gold || 0) + c.value;
          if (sfx && sfx.coinPickup) sfx.coinPickup();
          else if (sfx && sfx.coin) sfx.coin();
          if (effects) {
            if (c.magnetized) {
              effects.spawnSparks(pcx, pcy, 5, { color: 0x56dcff, speedMin: 70, speedMax: 190, lifeMin: 0.14, lifeMax: 0.28, gravity: 120 });
              effects.spawnSparks(pcx, pcy, 3, { color: 0xffe27a, speedMin: 50, speedMax: 150, lifeMin: 0.14, lifeMax: 0.26, gravity: 140 });
              if (this._absorbRingCd <= 0) {
                effects.spawnRing(pcx, pcy, 36, 0x56dcff, 0.22);
                this._absorbRingCd = 0.075;
              }
            } else {
              effects.spawnSparks(c.x, c.y, 4, { color: 0xffe27a, speedMin: 60, speedMax: 180, lifeMin: 0.14, lifeMax: 0.3, gravity: 180 });
            }
          }
          if (c.sprite && c.sprite.parent) c.sprite.parent.removeChild(c.sprite);
          this.coins.splice(i, 1);
          continue;
        }

        if (c.magnetized) {
          pullingCount++;
          this._drawCoinMagnetFx(g, c, pcx, pcy);
        }

        const spinSpeed = c.magnetized ? 16.0 : 7.5;
        const spinScaleX = 0.65 + 0.35 * Math.cos(this._time * spinSpeed + c.bobPhase);
        const floatY = c.magnetized ? 0 : Math.sin(this._time * 5 + c.bobPhase) * 2.0;
        const absorbShrink = (c.magnetized && distNow < 38) ? (0.68 + 0.32 * (distNow / 38)) : 1.0;

        if (c.sprite) {
          c.sprite.position.set(c.x, c.y + floatY);
          c.sprite.scale.set(c.baseScale * spinScaleX * absorbShrink, c.baseScale * absorbShrink);
          c.sprite.alpha = c.life < 3 ? Math.max(0.25, c.life / 3) : 1;
        } else {
          g.beginFill(c.magnetized ? 0xfff0a0 : 0xffe27a, 0.96);
          g.lineStyle(1.5, c.magnetized ? 0x56dcff : 0x5c3614, 1);
          g.drawEllipse(c.x, c.y + floatY, c.r * spinScaleX * absorbShrink, c.r * absorbShrink);
          g.endFill();
          g.lineStyle(0);
        }
      }

      const targetPulse = pullingCount > 0 ? 1 : 0;
      this._magnetPulse += (targetPulse - this._magnetPulse) * Math.min(1, dt * 7);
      this._drawHeroMagnetAura(g, pcx, pcy, magnetActive, this._magnetPulse);
    }
  }

  SG.GoldCoin = GoldCoin;
  SG.DropManager = DropManager;
})(window);
