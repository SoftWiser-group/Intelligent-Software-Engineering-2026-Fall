/*
 * Dungeon Explorer — monsters, hunting AI and blade resolution.
 * Pure, dependency-free logic shared by the game and the Node test suite.
 *
 * Three monster kinds share one turn-based framework:
 *   - wisp   (余烬游魂): fast, fragile hunter that respects torch sanctuaries
 *   - sentry (骸骨守卫): slow 2-HP guard that enrages after its armour cracks
 *   - bat    (余烬蝠):    quick, erratic flier that dives in a straight line
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.DungeonEntities = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const CARDINALS = [
    [0, -1],
    [1, 0],
    [0, 1],
    [-1, 0]
  ];
  const CHASE_RANGE = 7;
  const WAKE_LOCK = 14;
  const BANISH_SECONDS = 6;
  const ATTACK_RANGE = 1;

  /*
   * Per-kind tuning. Wisp values are the original round-two/three behaviour
   * and must stay compatible with the existing tests.
   */
  const MONSTER_PROFILES = {
    wisp: {
      kind: "wisp",
      name: "余烬游魂",
      chaseRange: CHASE_RANGE,
      wakeLock: WAKE_LOCK,
      banishSeconds: BANISH_SECONDS,
      speed: 2,
      maxHp: 1,
      wanderRadius: 4,
      idleChance: 0.38
    },
    sentry: {
      kind: "sentry",
      name: "骸骨守卫",
      chaseRange: 5,
      wakeLock: 10,
      banishSeconds: 4,
      speed: 3,
      maxHp: 2,
      wanderRadius: 3,
      idleChance: 0.45
    },
    bat: {
      kind: "bat",
      name: "余烬蝠",
      chaseRange: 4,
      wakeLock: 6,
      banishSeconds: 3,
      speed: 1,
      maxHp: 1,
      wanderRadius: 4,
      idleChance: 0.28
    }
  };

  function key(x, y) {
    return x + "," + y;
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

  function distance(a, b) {
    return Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
  }

  /**
   * Same integer line walk used by the renderer's lantern visibility, so a
   * monster that "sees" the player through a wall would be a genuine bug.
   */
  function lineOfSight(grid, from, to) {
    const dx = to.x - from.x;
    const dy = to.y - from.y;
    if (dx === 0 && dy === 0) return true;
    const steps = Math.max(Math.abs(dx), Math.abs(dy)) * 2;
    for (let i = 1; i < steps; i += 1) {
      const t = i / steps;
      const x = Math.round(from.x + dx * t);
      const y = Math.round(from.y + dy * t);
      if (x === to.x && y === to.y) continue;
      if (grid[y] && grid[y][x] === 1) return false;
    }
    return true;
  }

  /**
   * Breadth-first path from `start` to `goal`, excluding the start tile.
   * `blocked` holds tiles the monster treats as impassable (torch sanctuaries).
   * Returns null when no route exists.
   */
  function findPath(grid, start, goal, blocked) {
    if (!isFloor(grid, start.x, start.y) || !isFloor(grid, goal.x, goal.y)) return null;
    if (blocked && blocked.has(key(goal.x, goal.y))) return null;
    if (start.x === goal.x && start.y === goal.y) return [];

    const queue = [start.x, start.y];
    const parents = new Map();
    parents.set(key(start.x, start.y), null);
    let head = 0;

    while (head < queue.length) {
      const cx = queue[head];
      const cy = queue[head + 1];
      head += 2;

      for (let d = 0; d < CARDINALS.length; d += 1) {
        const nx = cx + CARDINALS[d][0];
        const ny = cy + CARDINALS[d][1];
        if (!isFloor(grid, nx, ny)) continue;
        const k = key(nx, ny);
        if (parents.has(k)) continue;
        if (blocked && blocked.has(k)) continue;
        parents.set(k, key(cx, cy));
        if (nx === goal.x && ny === goal.y) {
          const path = [];
          let cursor = k;
          while (cursor && cursor !== key(start.x, start.y)) {
            const parts = cursor.split(",");
            path.push({ x: Number(parts[0]), y: Number(parts[1]) });
            cursor = parents.get(cursor);
          }
          return path.reverse();
        }
        queue.push(nx, ny);
      }
    }
    return null;
  }

  function pseudo(a, b, c) {
    let h =
      Math.imul((a + 1) | 0, 374761393) ^
      Math.imul((b + 1) | 0, 668265263) ^
      Math.imul((c + 1) | 0, 1442695041);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }

  function profileFor(kind) {
    return MONSTER_PROFILES[kind] || MONSTER_PROFILES.wisp;
  }

  function createMonster(kind, home, index, options) {
    const profile = profileFor(kind);
    const opts = options || {};
    return {
      kind: profile.kind,
      x: home.x,
      y: home.y,
      renderX: home.x,
      renderY: home.y,
      lastX: home.x,
      lastY: home.y,
      home: { x: home.x, y: home.y },
      index: index,
      phase: (index * 2.399963) % (Math.PI * 2),
      speed: Math.max(1, Math.floor(opts.speed || profile.speed)),
      facing: "down",
      alerted: false,
      lastSeenTick: -1000,
      dormantUntil: 0,
      slain: false,
      strikes: 0,
      hp: profile.maxHp,
      maxHp: profile.maxHp,
      enraged: false
    };
  }

  function createWisp(home, index, options) {
    return createMonster("wisp", home, index, options);
  }

  function createSentry(home, index, options) {
    return createMonster("sentry", home, index, options);
  }

  function createBat(home, index, options) {
    return createMonster("bat", home, index, options);
  }

  function isDormant(monster, now) {
    return monster.dormantUntil > (now || 0);
  }

  /**
   * A monster is a live threat only while it has not been slain and is not
   * sleeping off a banishment.
   */
  function isActive(monster, now) {
    return Boolean(monster) && !monster.slain && !isDormant(monster, now);
  }

  function monsterAt(monsters, x, y, now) {
    if (!monsters) return null;
    for (let i = 0; i < monsters.length; i += 1) {
      const monster = monsters[i];
      if (isActive(monster, now) && monster.x === x && monster.y === y) return monster;
    }
    return null;
  }

  /**
   * A free lair tile to retreat to. The home tile is preferred, but if another
   * monster is standing there we use an adjacent open tile so banishment can
   * never stack two monsters on one cell.
   */
  function freeLairCell(monster, grid, occupied, safe) {
    // The caller's occupancy set includes the monster's current tile. That is
    // not an obstacle when it happens to be the monster's own lair.
    const blocked = function (x, y) {
      if (x === monster.x && y === monster.y) return false;
      return occupied.has(key(x, y));
    };
    const homeFree =
      isFloor(grid, monster.home.x, monster.home.y) &&
      !blocked(monster.home.x, monster.home.y) &&
      !(safe && safe.has(key(monster.home.x, monster.home.y)));
    if (homeFree) return { x: monster.home.x, y: monster.home.y };
    for (let d = 0; d < CARDINALS.length; d += 1) {
      const nx = monster.home.x + CARDINALS[d][0];
      const ny = monster.home.y + CARDINALS[d][1];
      if (!isFloor(grid, nx, ny)) continue;
      if (blocked(nx, ny)) continue;
      if (safe && safe.has(key(nx, ny))) continue;
      return { x: nx, y: ny };
    }
    return { x: monster.home.x, y: monster.home.y };
  }

  function banish(monster, now, seconds, destination) {
    if (monster.slain) return monster;
    const target = destination || monster.home;
    monster.x = target.x;
    monster.y = target.y;
    monster.renderX = monster.x;
    monster.renderY = monster.y;
    monster.lastX = monster.x;
    monster.lastY = monster.y;
    monster.alerted = false;
    const profile = profileFor(monster.kind);
    monster.dormantUntil =
      (now || 0) + (seconds === undefined ? profile.banishSeconds : seconds);
    return monster;
  }

  /**
   * Permanently ends a monster for the current floor. Unlike a banishment it
   * does not return to its lair and will never wake again.
   */
  function extinguish(monster, now) {
    if (!monster) return false;
    monster.slain = true;
    monster.hp = 0;
    monster.alerted = false;
    monster.dormantUntil = Number.POSITIVE_INFINITY;
    monster.lastSeenTick = -1000;
    return true;
  }

  /**
   * The tile directly in front of the explorer, following the same facing
   * convention as the renderer. Range is one orthogonal step.
   */
  function attackTarget(player) {
    const facing = player && player.facing;
    let dx = 0;
    let dy = 1;
    if (facing === "up") dy = -1;
    else if (facing === "right") {
      dx = 1;
      dy = 0;
    } else if (facing === "left") {
      dx = -1;
      dy = 0;
    } else if (facing === "down") {
      dy = 1;
    }
    const origin = player || { x: 0, y: 0 };
    return { x: origin.x + dx * ATTACK_RANGE, y: origin.y + dy * ATTACK_RANGE };
  }

  /**
   * Apply one blade hit to a monster.
   *   - wisps and bats are fragile: one hit slays them
   *   - sentries absorb `power` points of armour and enrage if they survive
   */
  function applyHit(monster, power, now) {
    const kind = monster.kind || "wisp";
    if (kind === "sentry") {
      const current = monster.hp === undefined ? 1 : monster.hp;
      monster.hp = Math.max(0, current - power);
      if (monster.hp <= 0) {
        extinguish(monster, now || 0);
        return { kind: kind, killed: true };
      }
      monster.enraged = true;
      monster.alerted = true;
      monster.speed = Math.min(monster.speed, 2);
      return { kind: kind, killed: false };
    }
    extinguish(monster, now || 0);
    return { kind: kind, killed: true };
  }

  function hitResult(monster, cell, power, now) {
    const applied = applyHit(monster, power, now);
    return {
      hit: true,
      reason: applied.kind,
      kind: applied.kind,
      target: cell,
      wisp: monster,
      monster: monster,
      killed: applied.killed,
      damage: power
    };
  }

  /**
   * Resolve one blade swing. Without `context.cells` it checks the single tile
   * in front of the explorer (original behaviour). With `context.cells` it
   * evaluates every tile of a weapon's attack shape and returns `hits` for all
   * struck monsters. `context.power` defaults to 1.
   */
  function resolveAttack(monsters, context) {
    const ctx = context || {};
    const list = monsters || [];
    const now = ctx.now || 0;
    const power = Math.max(1, Math.floor(ctx.power || 1));
    const rawTarget = attackTarget(ctx.player);

    if (!Array.isArray(ctx.cells)) {
      if (!isFloor(ctx.grid, rawTarget.x, rawTarget.y)) {
        return { hit: false, reason: "wall", target: rawTarget, wisp: null, monster: null, kind: null, killed: false };
      }
      const target = monsterAt(list, rawTarget.x, rawTarget.y, now);
      if (!target) {
        return { hit: false, reason: "empty", target: rawTarget, wisp: null, monster: null, kind: null, killed: false };
      }
      const result = hitResult(target, rawTarget, power, now);
      result.hits = [result];
      return result;
    }

    const hits = [];
    const results = [];
    ctx.cells.forEach(function (cell) {
      if (!isFloor(ctx.grid, cell.x, cell.y)) {
        results.push({
          hit: false,
          reason: "wall",
          kind: null,
          target: cell,
          wisp: null,
          monster: null,
          killed: false
        });
        return;
      }
      const target = monsterAt(list, cell.x, cell.y, now);
      if (!target) {
        results.push({
          hit: false,
          reason: "empty",
          kind: null,
          target: cell,
          wisp: null,
          monster: null,
          killed: false
        });
        return;
      }
      const result = hitResult(target, cell, power, now);
      hits.push(result);
      results.push(result);
    });

    if (hits.length) {
      return {
        hit: true,
        reason: hits[0].reason,
        kind: hits[0].kind,
        target: hits[0].target,
        wisp: hits[0].wisp,
        monster: hits[0].monster,
        killed: hits.some(function (item) {
          return item.killed;
        }),
        hits: hits,
        results: results
      };
    }
    const reason = !ctx.cells.length && !isFloor(ctx.grid, rawTarget.x, rawTarget.y) ? "wall" : "empty";
    return {
      hit: false,
      reason: reason,
      kind: null,
      target: rawTarget,
      wisp: null,
      monster: null,
      killed: false,
      hits: [],
      results: results
    };
  }

  /**
   * Deterministic wandering around a lair. Wisp parameters reproduce the
   * original pseudo-random sequence exactly.
   */
  function wanderStep(monster, grid, safe, context, profile) {
    const radius = profile.wanderRadius;
    const options = [];
    for (let d = 0; d < CARDINALS.length; d += 1) {
      const nx = monster.x + CARDINALS[d][0];
      const ny = monster.y + CARDINALS[d][1];
      if (!isFloor(grid, nx, ny)) continue;
      if (safe && safe.has(key(nx, ny))) continue;
      if (distance({ x: nx, y: ny }, monster.home) > radius) continue;
      if (nx === monster.lastX && ny === monster.lastY) continue;
      options.push({ x: nx, y: ny });
    }
    // Cornered by its own trail: allow a step back rather than freezing.
    if (!options.length) {
      for (let d = 0; d < CARDINALS.length; d += 1) {
        const nx = monster.x + CARDINALS[d][0];
        const ny = monster.y + CARDINALS[d][1];
        if (!isFloor(grid, nx, ny)) continue;
        if (safe && safe.has(key(nx, ny))) continue;
        if (distance({ x: nx, y: ny }, monster.home) > radius) continue;
        options.push({ x: nx, y: ny });
      }
    }
    if (!options.length) return null;
    if (pseudo(monster.index, context.tick, monster.x * 31 + monster.y * 17) < profile.idleChance) {
      return null;
    }
    const pick = Math.floor(
      pseudo(monster.index + 11, context.tick, monster.y * 13 + monster.x * 7) * options.length
    );
    return options[Math.min(options.length - 1, pick)];
  }

  /**
   * Shared movement resolution: strikes the lantern, respects sanctuaries and
   * never lets two active monsters occupy the same tile.
   */
  function moveMonster(monster, next, context, profile, events, occupied) {
    const grid = context.grid;
    const player = context.player;
    const safe = context.safe || null;
    const now = context.now || 0;
    const kind = monster.kind || "wisp";
    if (!next) return;

    if (next.x === player.x && next.y === player.y) {
      // The lantern's brief grace after a hit keeps the same monster from
      // draining two hearts on consecutive steps.
      if (context.invulnerable) return;
      const from = { x: monster.x, y: monster.y };
      const retreat = freeLairCell(monster, grid, occupied, safe);
      monster.strikes += 1;
      banish(monster, now, profile.banishSeconds, retreat);
      occupied.delete(key(from.x, from.y));
      occupied.add(key(monster.x, monster.y));
      events.push({ type: "strike", wisp: monster, kind: kind, from: from });
      return;
    }

    const nextKey = key(next.x, next.y);
    if (safe && safe.has(nextKey)) return;
    if (occupied.has(nextKey)) return;

    const from = { x: monster.x, y: monster.y };
    occupied.delete(key(monster.x, monster.y));
    occupied.add(nextKey);
    monster.lastX = monster.x;
    monster.lastY = monster.y;
    monster.x = next.x;
    monster.y = next.y;
    monster.facing =
      next.x > from.x
        ? "right"
        : next.x < from.x
          ? "left"
          : next.y > from.y
            ? "down"
            : "up";
    events.push({ type: "move", wisp: monster, kind: kind, from: from, to: { x: next.x, y: next.y } });
  }

  /** Wisp and sentry share the same sight/BFS hunter behaviour. */
  function stepHunter(monster, context, profile, events, occupied) {
    const grid = context.grid;
    const player = context.player;
    const tick = context.tick || 0;
    const safe = context.safe || null;
    const kind = monster.kind || "wisp";
    const playerSafe = Boolean(safe && safe.has(key(player.x, player.y)));
    const playerDistance = distance(monster, player);
    const chaseRange = profile.chaseRange + (monster.enraged ? 1 : 0);
    const sees =
      !playerSafe &&
      playerDistance <= chaseRange &&
      lineOfSight(grid, monster, player);

    if (sees) {
      if (!monster.alerted) {
        monster.alerted = true;
        events.push({ type: "alert", wisp: monster, kind: kind });
      }
      monster.lastSeenTick = tick;
    } else if (monster.alerted && tick - monster.lastSeenTick > profile.wakeLock) {
      monster.alerted = false;
    }

    let next = null;
    if (sees) {
      const path = findPath(grid, monster, player, safe);
      if (path && path.length) next = path[0];
    } else if (distance(monster, monster.home) > 3) {
      const homePath = findPath(grid, monster, monster.home, safe);
      if (homePath && homePath.length) next = homePath[0];
    } else {
      next = wanderStep(monster, grid, safe, context, profile);
    }
    moveMonster(monster, next, context, profile, events, occupied);
  }

  /**
   * Bats are fast and twitchy: when the lantern is in sight they dive along
   * the clearest straight approach, otherwise they flutter around their lair.
   */
  function stepBat(monster, context, profile, events, occupied) {
    const grid = context.grid;
    const player = context.player;
    const tick = context.tick || 0;
    const safe = context.safe || null;
    const playerSafe = Boolean(safe && safe.has(key(player.x, player.y)));
    const playerDistance = distance(monster, player);
    const sees =
      !playerSafe &&
      playerDistance <= profile.chaseRange &&
      lineOfSight(grid, monster, player);

    if (sees) {
      if (!monster.alerted) {
        monster.alerted = true;
        events.push({ type: "alert", wisp: monster, kind: "bat" });
      }
      monster.lastSeenTick = tick;
    } else if (monster.alerted && tick - monster.lastSeenTick > profile.wakeLock) {
      monster.alerted = false;
    }

    let next = null;
    if (sees) {
      const dx = player.x - monster.x;
      const dy = player.y - monster.y;
      const direct = [];
      if (Math.abs(dx) >= Math.abs(dy)) {
        if (dx !== 0) direct.push({ x: monster.x + Math.sign(dx), y: monster.y });
        if (dy !== 0) direct.push({ x: monster.x, y: monster.y + Math.sign(dy) });
      } else {
        if (dy !== 0) direct.push({ x: monster.x, y: monster.y + Math.sign(dy) });
        if (dx !== 0) direct.push({ x: monster.x + Math.sign(dx), y: monster.y });
      }
      for (let i = 0; i < direct.length; i += 1) {
        const cell = direct[i];
        const blocked =
          !isFloor(grid, cell.x, cell.y) ||
          Boolean(safe && safe.has(key(cell.x, cell.y))) ||
          occupied.has(key(cell.x, cell.y));
        if (!blocked) {
          next = cell;
          break;
        }
      }
      if (!next) {
        const path = findPath(grid, monster, player, safe);
        if (path && path.length) next = path[0];
      }
    } else if (distance(monster, monster.home) > profile.wanderRadius) {
      const homePath = findPath(grid, monster, monster.home, safe);
      if (homePath && homePath.length) next = homePath[0];
    } else {
      next = wanderStep(monster, grid, safe, context, profile);
    }
    moveMonster(monster, next, context, profile, events, occupied);
  }

  /**
   * Advance every awake monster by one decision. `context`:
   *   grid, player, tick, now, safe (Set of keys), invulnerable
   * Returns events: { type: "alert" | "move" | "strike", wisp, kind }.
   */
  function stepMonsters(monsters, context) {
    const events = [];
    if (!monsters || !monsters.length || !context || !context.grid) return events;
    const now = context.now || 0;
    const tick = context.tick || 0;
    const occupied = new Set();

    monsters.forEach(function (monster) {
      if (isActive(monster, now)) occupied.add(key(monster.x, monster.y));
    });

    monsters.forEach(function (monster) {
      if (!isActive(monster, now)) return;
      if (tick % monster.speed !== 0) return;
      const kind = monster.kind || "wisp";
      const profile = profileFor(kind);
      if (kind === "bat") {
        stepBat(monster, context, profile, events, occupied);
      } else {
        stepHunter(monster, context, profile, events, occupied);
      }
    });

    return events;
  }

  /** Backwards-compatible wrapper used by the original wisp tests. */
  function stepWisps(wisps, context) {
    return stepMonsters(wisps, context);
  }

  return {
    CHASE_RANGE: CHASE_RANGE,
    BANISH_SECONDS: BANISH_SECONDS,
    ATTACK_RANGE: ATTACK_RANGE,
    MONSTER_PROFILES: MONSTER_PROFILES,
    createMonster: createMonster,
    createWisp: createWisp,
    createSentry: createSentry,
    createBat: createBat,
    stepMonsters: stepMonsters,
    stepWisps: stepWisps,
    findPath: findPath,
    lineOfSight: lineOfSight,
    isFloor: isFloor,
    isDormant: isDormant,
    isActive: isActive,
    monsterAt: monsterAt,
    wispAt: monsterAt,
    freeLairCell: freeLairCell,
    banish: banish,
    extinguish: extinguish,
    applyHit: applyHit,
    attackTarget: attackTarget,
    resolveAttack: resolveAttack,
    distance: distance,
    key: key
  };
});
