/*
 * Dungeon Explorer — weapon catalogue and blade geometry.
 * Pure, dependency-free logic shared by the game, the maze generator and the
 * Node test suite. Nothing here touches the DOM or the canvas.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.DungeonWeapons = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const DEFAULT_WEAPON = "ember";

  const FACING = {
    up: { x: 0, y: -1 },
    right: { x: 1, y: 0 },
    down: { x: 0, y: 1 },
    left: { x: -1, y: 0 }
  };

  /*
   * Weapon stats:
   *   pattern  "single" — the tile directly ahead
   *            "line"   — every floor tile ahead up to `range` (stops at walls)
   *            "cleave" — the front tile plus the two diagonal front tiles
   *   power    damage dealt to armoured monsters (a sentry has 2 HP)
   *   charges  swings before the blade shatters and the ember blade returns;
   *            null means unlimited
   */
  const WEAPONS = {
    ember: {
      id: "ember",
      name: "余烬之刃",
      nameEn: "EMBER BLADE",
      shortName: "余烬刃",
      description: "均衡的初始佩刃，熄灭面前一格的怪物并拆解陷阱。",
      icon: "blade",
      pattern: "single",
      range: 1,
      cooldown: 0.5,
      power: 1,
      charges: null,
      accent: "#f2b55c",
      glow: "255, 198, 120",
      palette: ["#ffe1a8", "#f2b55c", "#e9dfcc"],
      pickupWeight: 0
    },
    daggers: {
      id: "daggers",
      name: "双子短匕",
      nameEn: "TWIN FANGS",
      shortName: "短匕",
      description: "迅捷的余烬双匕，挥刃冷却缩短至 0.28 秒；共 10 次斩击。",
      icon: "dagger",
      pattern: "single",
      range: 1,
      cooldown: 0.28,
      power: 1,
      charges: 10,
      accent: "#9fe4d4",
      glow: "150, 232, 214",
      palette: ["#cbf7ec", "#9fe4d4", "#5fb8a2"],
      pickupWeight: 1
    },
    glaive: {
      id: "glaive",
      name: "余烬长戟",
      nameEn: "ASHEN GLAIVE",
      shortName: "长戟",
      description: "长柄战戟贯穿面前两格直线上的所有目标；共 6 次斩击。",
      icon: "glaive",
      pattern: "line",
      range: 2,
      cooldown: 0.72,
      power: 1,
      charges: 6,
      accent: "#ffcf7a",
      glow: "255, 214, 140",
      palette: ["#fff0c4", "#ffcf7a", "#e09a4c"],
      pickupWeight: 1
    },
    maul: {
      id: "maul",
      name: "碎骨重锤",
      nameEn: "BONEBREAKER MAUL",
      shortName: "重锤",
      description: "横扫面前三格扇面，一击击碎骸骨守卫的护甲；共 4 次挥击。",
      icon: "hammer",
      pattern: "cleave",
      range: 1,
      cooldown: 0.85,
      power: 2,
      charges: 4,
      accent: "#ff9b6b",
      glow: "255, 160, 110",
      palette: ["#ffd2b0", "#ff9b6b", "#c7603f"],
      pickupWeight: 1
    }
  };

  const WEAPON_IDS = Object.keys(WEAPONS);

  // Each floor draws from its own pool, so early floors teach the light
  // weapons while the vault can offer the heavy maul.
  const PICKUP_POOLS = [
    ["daggers", "glaive"],
    ["daggers", "glaive", "maul"],
    ["glaive", "maul"]
  ];

  function isWeaponId(id) {
    return typeof id === "string" && Object.prototype.hasOwnProperty.call(WEAPONS, id);
  }

  function getWeapon(id) {
    return isWeaponId(id) ? WEAPONS[id] : WEAPONS[DEFAULT_WEAPON];
  }

  function createWeaponState() {
    return { id: DEFAULT_WEAPON, charges: null, maxCharges: null };
  }

  /**
   * Equip a found weapon. Returns a fresh state object so callers can keep
   * the old one for comparisons; unknown ids leave the state untouched.
   */
  function equipWeapon(state, id) {
    const current = state && isWeaponId(state.id) ? state : createWeaponState();
    if (!isWeaponId(id)) return current;
    const weapon = WEAPONS[id];
    if (weapon.charges === null) return createWeaponState();
    return { id: id, charges: weapon.charges, maxCharges: weapon.charges };
  }

  /**
   * Consume one swing from the equipped weapon. When the final charge is
   * spent the blade shatters and the explorer falls back to the ember blade.
   */
  function spendCharge(state) {
    const current = state && isWeaponId(state.id) ? state : createWeaponState();
    if (current.charges === null || current.charges === undefined) {
      return { state: current, broke: false };
    }
    const remaining = Math.max(0, current.charges - 1);
    if (remaining <= 0) {
      return { state: createWeaponState(), broke: true, shattered: current.id };
    }
    return {
      state: { id: current.id, charges: remaining, maxCharges: current.maxCharges },
      broke: false
    };
  }

  function chargesText(state) {
    const weapon = getWeapon(state && state.id);
    if (!state || state.charges === null || state.charges === undefined) {
      return "无限耐久";
    }
    return state.charges + " / " + (state.maxCharges || weapon.charges || 0) + " 次";
  }

  function facingVector(facing) {
    return FACING[facing] || FACING.down;
  }

  /**
   * Raw tiles covered by a swing, in priority order, without checking walls.
   * The front tile always comes first. Useful for attack effects even when the
   * blade only meets stone.
   */
  function getAttackArea(origin, facing, weaponId) {
    const weapon = getWeapon(weaponId);
    const dir = facingVector(facing);
    const point = origin || { x: 0, y: 0 };
    const cells = [];
    if (weapon.pattern === "line") {
      for (let step = 1; step <= weapon.range; step += 1) {
        cells.push({ x: point.x + dir.x * step, y: point.y + dir.y * step });
      }
    } else if (weapon.pattern === "cleave") {
      const perp = { x: -dir.y, y: dir.x };
      cells.push({ x: point.x + dir.x, y: point.y + dir.y });
      cells.push({ x: point.x + dir.x + perp.x, y: point.y + dir.y + perp.y });
      cells.push({ x: point.x + dir.x - perp.x, y: point.y + dir.y - perp.y });
    } else {
      cells.push({ x: point.x + dir.x, y: point.y + dir.y });
    }
    return cells;
  }

  function isFloor(grid, x, y) {
    return Boolean(
      grid &&
        y >= 0 &&
        y < grid.length &&
        x >= 0 &&
        x < grid[0].length &&
        grid[y][x] === 0
    );
  }

  /**
   * Walkable tiles actually struck by a swing. `single` and `cleave` need the
   * front tile to be open; `line` pierces floor tiles until a wall or its range
   * ends; `cleave` also catches the two diagonal tiles beside the front one.
   */
  function getAttackCells(origin, facing, grid, weaponId) {
    const weapon = getWeapon(weaponId);
    const area = getAttackArea(origin, facing, weaponId);
    if (weapon.pattern === "line") {
      const cells = [];
      for (let i = 0; i < area.length; i += 1) {
        const cell = area[i];
        if (!isFloor(grid, cell.x, cell.y)) break;
        cells.push({ x: cell.x, y: cell.y });
      }
      return cells;
    }
    if (!area.length || !isFloor(grid, area[0].x, area[0].y)) return [];
    return area.filter(function (cell) {
      return isFloor(grid, cell.x, cell.y);
    });
  }

  /**
   * Choose a weapon id for a pickup on the given zero-based floor index.
   * `used` contains ids already placed on the same floor so a level never
   * repeats a pickup. Deterministic for a supplied rng.
   */
  function pickWeaponId(floorIndex, rng, used) {
    const index = Math.max(0, Math.min(PICKUP_POOLS.length - 1, floorIndex || 0));
    const pool = PICKUP_POOLS[index];
    const taken = used || [];
    const fresh = pool.filter(function (id) {
      return taken.indexOf(id) === -1;
    });
    const source = fresh.length ? fresh : pool;
    const roll = typeof rng === "function" ? rng() : Math.random();
    const pick = Math.min(source.length - 1, Math.max(0, Math.floor(roll * source.length)));
    return source[pick];
  }

  return {
    DEFAULT_WEAPON: DEFAULT_WEAPON,
    WEAPONS: WEAPONS,
    WEAPON_IDS: WEAPON_IDS,
    PICKUP_POOLS: PICKUP_POOLS,
    isWeaponId: isWeaponId,
    getWeapon: getWeapon,
    createWeaponState: createWeaponState,
    equipWeapon: equipWeapon,
    spendCharge: spendCharge,
    chargesText: chargesText,
    getAttackArea: getAttackArea,
    getAttackCells: getAttackCells,
    pickWeaponId: pickWeaponId
  };
});
