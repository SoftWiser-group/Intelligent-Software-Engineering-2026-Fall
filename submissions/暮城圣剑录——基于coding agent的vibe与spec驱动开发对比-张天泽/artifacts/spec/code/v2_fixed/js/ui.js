// DOM 浮层管理与商店/背包交互（UI-01 ~ UI-08, OV-01 ~ OV-19, SP-03 ~ SP-08, BN-05 ~ BN-10, 补充 1）
import { GAME_STATES, ITEMS } from './constants.js';
import { formatTime } from './hud.js';

export class UIController {
  constructor(callbacks) {
    this.cb = callbacks;

    this.overlays = {
      [GAME_STATES.START]: document.getElementById('overlay-start'),
      [GAME_STATES.PAUSED]: document.getElementById('overlay-pause'),
      [GAME_STATES.DEFEAT]: document.getElementById('overlay-defeat'),
      [GAME_STATES.VICTORY]: document.getElementById('overlay-victory'),
      [GAME_STATES.SHOP]: document.getElementById('overlay-shop'),
      [GAME_STATES.BACKPACK]: document.getElementById('overlay-backpack'),
    };

    this.defeatSubtitle = document.getElementById('defeat-subtitle');
    this.victorySubtitle = document.getElementById('victory-subtitle');

    this.shopTitle = document.getElementById('shop-title');
    this.shopGreeting = document.getElementById('shop-greeting');
    this.shopGold = document.getElementById('shop-gold');
    this.shopToast = document.getElementById('shop-toast');
    this.shopList = document.getElementById('shop-list');

    this.backpackStats = document.getElementById('backpack-stats');
    this.backpackToast = document.getElementById('backpack-toast');
    this.backpackSlots = document.getElementById('backpack-slots');
    this.backpackList = document.getElementById('backpack-list');

    this.activeMerchant = null;
    this.shopIndex = 0;
    this.backpackIndex = 0;

    this._bindButtons();
  }

  _bindButtons() {
    document.getElementById('btn-start-game').addEventListener('click', () => this.cb.onStartGame());
    document.getElementById('btn-pause-resume').addEventListener('click', () => this.cb.onResumeGame());
    document.getElementById('btn-pause-restart').addEventListener('click', () => this.cb.onStartGame());
    document.getElementById('btn-defeat-revive').addEventListener('click', () => this.cb.onReviveAtBench());
    document.getElementById('btn-defeat-restart').addEventListener('click', () => this.cb.onStartGame());
    document.getElementById('btn-victory-restart').addEventListener('click', () => this.cb.onStartGame());
    document.getElementById('btn-shop-close').addEventListener('click', () => this.cb.onClosePanel());
    document.getElementById('btn-backpack-close').addEventListener('click', () => this.cb.onClosePanel());
  }

  setState(state, ctx = {}) {
    for (const [k, el] of Object.entries(this.overlays)) {
      if (!el) continue;
      if (k === state) el.classList.remove('hidden');
      else el.classList.add('hidden');
    }

    if (state === GAME_STATES.DEFEAT && ctx.benchName) {
      this.defeatSubtitle.textContent = `你的意志正回返至「${ctx.benchName}」…… 已获得的金币、圣物与强化均已保留`;
    } else if (state === GAME_STATES.VICTORY && ctx.summary) {
      const s = ctx.summary;
      this.victorySubtitle.textContent = `恭喜通关「暮城圣剑录」！用时 ${formatTime(s.elapsed)} · 探索区域 ${s.discovered}/${s.totalRooms} · 持有金币 ${s.gold}G · 生命上限 ${s.maxHp} · 灵力上限 ${s.maxSilk}`;
    } else if (state === GAME_STATES.SHOP && ctx.merchant) {
      this.activeMerchant = ctx.merchant;
      this.shopIndex = 0;
      this.renderShop(ctx.economy);
    } else if (state === GAME_STATES.BACKPACK) {
      this.backpackIndex = 0;
      this.renderBackpack(ctx.economy, ctx.player);
    }
  }

  // 补充 1：更新面板内 22px 提示区（商店与背包）
  syncPanelToast(state, toastState) {
    const activeEl =
      state === GAME_STATES.SHOP
        ? this.shopToast
        : (state === GAME_STATES.BACKPACK ? this.backpackToast : null);

    if (this.shopToast && activeEl !== this.shopToast) {
      this.shopToast.textContent = '';
      this.shopToast.style.opacity = '0';
    }
    if (this.backpackToast && activeEl !== this.backpackToast) {
      this.backpackToast.textContent = '';
      this.backpackToast.style.opacity = '0';
    }

    if (activeEl) {
      if (toastState && toastState.remaining > 0) {
        activeEl.textContent = toastState.text;
        activeEl.style.opacity = String(Math.min(1, 1.5 * toastState.remaining));
      } else {
        activeEl.textContent = '';
        activeEl.style.opacity = '0';
      }
    }
  }

  renderShop(economy) {
    const m = this.activeMerchant;
    if (!m) return;
    this.shopTitle.textContent = m.title;
    this.shopGreeting.textContent = m.greeting;
    this.shopGold.textContent = `当前持有金币：${economy.gold} G`;

    this.shopList.innerHTML = '';
    const stock = m.stock || [];
    if (this.shopIndex >= stock.length) this.shopIndex = Math.max(0, stock.length - 1);

    stock.forEach((id, idx) => {
      const def = ITEMS[id];
      const check = economy.canBuy(id);
      const price = economy.getItemPrice(id);

      const card = document.createElement('div');
      card.className = 'item-card' + (idx === this.shopIndex ? ' selected' : '');

      const badge = document.createElement('div');
      badge.className = 'item-badge';
      badge.style.color = def.color;
      badge.style.borderColor = def.color;
      badge.textContent = def.short;

      const info = document.createElement('div');
      info.className = 'item-info';

      const header = document.createElement('div');
      header.className = 'item-header';

      const name = document.createElement('span');
      name.className = 'item-name';
      name.textContent = def.name;

      const tag = document.createElement('span');
      tag.className = 'item-tag';
      if (def.type === 'charm') {
        tag.textContent = economy.hasCharm(id) ? '圣物 · 已拥有' : '圣物护符';
      } else {
        tag.textContent = `强化 ${economy.getUpgradeCount(id)}/${def.maxCount}`;
      }

      header.append(name, tag);

      const desc = document.createElement('div');
      desc.className = 'item-desc';
      desc.textContent = def.desc;
      info.append(header, desc);

      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'item-btn';
      if (check.reason === 'owned') {
        btn.textContent = '已拥有';
        btn.disabled = true;
      } else if (check.reason === 'maxed') {
        btn.textContent = '已满级';
        btn.disabled = true;
      } else {
        btn.textContent = `购买 (${price}G)`;
        btn.disabled = !check.ok;
      }

      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        this.shopIndex = idx;
        this.cb.onShopBuy(id);
      });

      card.addEventListener('click', () => {
        this.shopIndex = idx;
        this.renderShop(economy);
      });

      card.append(badge, info, btn);
      this.shopList.appendChild(card);
    });
  }

  handleShopKey(code, economy) {
    if (!this.activeMerchant) return;
    const stock = this.activeMerchant.stock || [];
    if (code === 'ArrowUp') {
      if (stock.length > 0) {
        this.shopIndex = (this.shopIndex - 1 + stock.length) % stock.length;
        this.renderShop(economy);
      }
    } else if (code === 'ArrowDown') {
      if (stock.length > 0) {
        this.shopIndex = (this.shopIndex + 1) % stock.length;
        this.renderShop(economy);
      }
    } else if (code === 'Enter' || code === 'KeyZ') {
      if (stock[this.shopIndex]) {
        this.cb.onShopBuy(stock[this.shopIndex]);
      }
    } else if (code === 'Escape') {
      this.cb.onClosePanel();
    }
  }

  renderBackpack(economy, player) {
    const atk = player.getDamage(economy);
    this.backpackStats.textContent = `生命 ${player.hp}/${player.maxHp}  ·  灵力 ${Math.floor(player.silk)}/${player.maxSilk}  ·  斩击伤害 ${atk}  ·  金币 ${economy.gold}G`;

    // 3 格道具栏 OV-17
    this.backpackSlots.innerHTML = '';
    for (let i = 0; i < 3; i++) {
      const charmId = economy.equippedCharms[i];
      const slot = document.createElement('div');
      if (charmId && ITEMS[charmId]) {
        const def = ITEMS[charmId];
        slot.className = 'charm-slot equipped';
        const b = document.createElement('span');
        b.className = 'slot-badge';
        b.style.color = def.color;
        b.style.border = `1.5px solid ${def.color}`;
        b.textContent = def.short;
        const n = document.createElement('span');
        n.textContent = def.name;
        slot.append(b, n);
        slot.addEventListener('click', () => this.cb.onBackpackUnequipSlot(i));
      } else {
        slot.className = 'charm-slot empty';
        slot.textContent = `空道具槽 ${i + 1}`;
      }
      this.backpackSlots.appendChild(slot);
    }

    // 已有护符列表 OV-18, OV-19
    this.backpackList.innerHTML = '';
    const owned = economy.ownedCharms;
    if (owned.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'empty-list';
      empty.textContent = '行囊中尚无圣物护符。击杀怪物收集金币，前往暮光古镇或血月古道向商人购买！';
      this.backpackList.appendChild(empty);
      return;
    }

    if (this.backpackIndex >= owned.length) this.backpackIndex = Math.max(0, owned.length - 1);

    owned.forEach((id, idx) => {
      const def = ITEMS[id];
      const eq = economy.isEquipped(id);

      const card = document.createElement('div');
      card.className =
        'item-card' +
        (idx === this.backpackIndex ? ' selected' : '') +
        (eq ? ' is-equipped' : '');

      const badge = document.createElement('div');
      badge.className = 'item-badge';
      badge.style.color = def.color;
      badge.style.borderColor = def.color;
      badge.textContent = def.short;

      const info = document.createElement('div');
      info.className = 'item-info';

      const header = document.createElement('div');
      header.className = 'item-header';

      const name = document.createElement('span');
      name.className = 'item-name';
      name.textContent = def.name;

      const tag = document.createElement('span');
      tag.className = 'item-tag';
      tag.textContent = eq ? '已装备' : '未装备';
      header.append(name, tag);

      const desc = document.createElement('div');
      desc.className = 'item-desc';
      desc.textContent = def.desc;
      info.append(header, desc);

      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'item-btn';
      btn.textContent = eq ? '卸下' : '装备';
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        this.backpackIndex = idx;
        this.cb.onBackpackToggle(id);
      });

      card.addEventListener('click', () => {
        this.backpackIndex = idx;
        this.renderBackpack(economy, player);
      });

      card.append(badge, info, btn);
      this.backpackList.appendChild(card);
    });
  }

  handleBackpackKey(code, economy, player) {
    const owned = economy.ownedCharms;
    if (code === 'ArrowUp') {
      if (owned.length > 0) {
        this.backpackIndex = (this.backpackIndex - 1 + owned.length) % owned.length;
        this.renderBackpack(economy, player);
      }
    } else if (code === 'ArrowDown') {
      if (owned.length > 0) {
        this.backpackIndex = (this.backpackIndex + 1) % owned.length;
        this.renderBackpack(economy, player);
      }
    } else if (code === 'Enter' || code === 'KeyZ') {
      if (owned[this.backpackIndex]) {
        this.cb.onBackpackToggle(owned[this.backpackIndex]);
      }
    } else if (code === 'Escape' || code === 'KeyE' || code === 'KeyB' || code === 'KeyI') {
      this.cb.onClosePanel();
    }
  }
}
