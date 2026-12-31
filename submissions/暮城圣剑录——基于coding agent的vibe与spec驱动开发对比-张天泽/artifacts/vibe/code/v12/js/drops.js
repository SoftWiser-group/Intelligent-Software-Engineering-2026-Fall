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
    constructor(x, y, vx, vy, value, coinTex) {
      this.x = x;
      this.y = y;
      this.vx = vx;
      this.vy = vy;
      this.r = 9;
      this.value = value || 6;
      this.life = 28.0;
      this.bobPhase = Math.random() * Math.PI * 2;
      this.magnetized = false;
      this.dead = false;

      this.sprite = null;
      if (coinTex && coinTex.width > 1 && typeof PIXI !== 'undefined') {
        this.sprite = new PIXI.Sprite(coinTex);
        this.sprite.anchor.set(0.5, 0.5);
        this.sprite.width = 20;
        this.sprite.height = 20;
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
    }

    clear() {
      for (const c of this.coins) {
        if (c.sprite && c.sprite.parent) c.sprite.parent.removeChild(c.sprite);
      }
      this.coins.length = 0;
      this.gfx.clear();
    }

    spawnCoins(x, y, count = 4, valueEach = 6, coinTex = null) {
      for (let i = 0; i < count; i++) {
        const vx = (Math.random() - 0.5) * 280;
        const vy = -230 - Math.random() * 185;
        const c = new GoldCoin(x, y, vx, vy, valueEach, coinTex);
        if (c.sprite) this.spriteLayer.addChild(c.sprite);
        this.coins.push(c);
      }
    }

    update(dt, player, level, effects, sfx) {
      this._time += dt;
      const g = this.gfx;
      g.clear();
      if (!player) return;

      const pcx = player.x + player.w / 2;
      const pcy = player.y + player.h / 2;
      const magnetActive = typeof player.hasEquipped === 'function' && player.hasEquipped('magnet_stone');
      const solids = level ? level.getSolidRects() : [];
      const oneWays = level ? level.getOneWayPlatforms() : [];
      const pickupRect = { x: player.x - 10, y: player.y - 10, w: player.w + 20, h: player.h + 20 };

      for (let i = this.coins.length - 1; i >= 0; i--) {
        const c = this.coins[i];
        c.life -= dt;
        if (c.life <= 0) {
          if (c.sprite && c.sprite.parent) c.sprite.parent.removeChild(c.sprite);
          this.coins.splice(i, 1);
          continue;
        }

        const dx = pcx - c.x;
        const dy = pcy - c.y;
        const dist = Math.hypot(dx, dy);

        if (magnetActive && dist < 460 && dist > 1) {
          c.magnetized = true;
          const pullSpeed = 740;
          const targetVx = (dx / dist) * pullSpeed;
          const targetVy = (dy / dist) * pullSpeed;
          c.vx += (targetVx - c.vx) * Math.min(1, dt * 14);
          c.vy += (targetVy - c.vy) * Math.min(1, dt * 14);
          c.x += c.vx * dt;
          c.y += c.vy * dt;
        } else {
          c.magnetized = false;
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

        if (SG.rectsOverlap(pickupRect, c.getRect())) {
          if (typeof player.addGold === 'function') player.addGold(c.value);
          else player.gold = (player.gold || 0) + c.value;
          if (sfx && sfx.coinPickup) sfx.coinPickup();
          else if (sfx && sfx.coin) sfx.coin();
          if (effects) effects.spawnSparks(c.x, c.y, 4, { color: 0xffe27a, speedMin: 60, speedMax: 180, lifeMin: 0.14, lifeMax: 0.3, gravity: 180 });
          if (c.sprite && c.sprite.parent) c.sprite.parent.removeChild(c.sprite);
          this.coins.splice(i, 1);
          continue;
        }

        const spinScaleX = 0.65 + 0.35 * Math.cos(this._time * 7.5 + c.bobPhase);
        const floatY = Math.sin(this._time * 5 + c.bobPhase) * 2.0;
        if (c.sprite) {
          c.sprite.position.set(c.x, c.y + floatY);
          c.sprite.scale.x = Math.abs(c.sprite.scale.y) * spinScaleX;
          c.sprite.alpha = c.life < 3 ? Math.max(0.25, c.life / 3) : 1;
        } else {
          g.beginFill(0xffe27a, 0.96);
          g.lineStyle(1.5, 0x5c3614, 1);
          g.drawEllipse(c.x, c.y + floatY, c.r * spinScaleX, c.r);
          g.endFill();
          g.lineStyle(0);
        }
      }
    }
  }

  SG.GoldCoin = GoldCoin;
  SG.DropManager = DropManager;
})(window);
