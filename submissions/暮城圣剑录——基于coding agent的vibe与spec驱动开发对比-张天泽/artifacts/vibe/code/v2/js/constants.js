(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  SG.CONST = {
    VIEW_W: 1280,
    VIEW_H: 720,
    WORLD_W: 7500,
    WORLD_H: 720,

    GRAVITY: 1420,
    MAX_FALL_SPEED: 820,

    // Boss chamber coordinates
    BOSS_GATE_X: 6050,
    BOSS_TRIGGER_X: 6160,
    BOSS_ARENA_LEFT: 6085,
    BOSS_ARENA_RIGHT: 7395,
    BOSS_FLOOR_Y: 630,

    // Player tuning (v2)
    PLAYER: {
      W: 28,
      H: 48,
      MAX_HP: 6,
      MAX_SILK: 100,
      HEAL_COST: 45,
      HEAL_DURATION: 0.85, // Silksong Bind channeling time (position locked, no actions)
      SILK_PER_HIT: 14,
      MOVE_SPEED: 320,
      GROUND_ACCEL: 2500,
      AIR_ACCEL: 1950,
      JUMP_VEL: -565,
      DOUBLE_JUMP_VEL: -525,
      GLIDE_MAX_FALL: 95,
      WALL_SLIDE_MAX_FALL: 118,
      WALL_JUMP_VY: -560,
      WALL_JUMP_NEUTRAL_VX: 110, // Gentle clearance only when no arrow is held
      WALL_REATTACH_COOLDOWN: 0.14,
      COYOTE_TIME: 0.10,
      JUMP_BUFFER: 0.12,
      WALL_COYOTE_TIME: 0.11,
      DASH_SPEED: 740,
      DASH_DURATION: 0.16,
      DASH_COOLDOWN: 0.44,
      SLASH_COOLDOWN: 0.25,
      SLASH_ACTIVE: 0.11,
      SLASH_DAMAGE: 18,
      POGO_VEL: -495,
      HURT_INVULN: 0.95
    },

    COLORS: {
      BG_HEX: 0x07060d,
      STONE_FILL: 0x1e1b2a,
      STONE_EDGE: 0x4d4367,
      MOSS_ACCENT: 0x2f5349,
      SILK_CRIMSON: 0xd13448,
      SILK_CLOAK_DARK: 0x7f1627,
      IVORY: 0xf4ede2,
      NEEDLE: 0xe8eef5,
      VOID_CORE: 0x0b0812,
      VOID_GLOW: 0xb54cff,
      VOID_BRIGHT: 0xdf9cff,
      GOLD_SILK: 0xf2cf88
    }
  };

  SG.clamp = function (v, min, max) {
    return v < min ? min : v > max ? max : v;
  };

  SG.lerp = function (a, b, t) {
    return a + (b - a) * t;
  };

  SG.rectsOverlap = function (a, b) {
    return (
      a.x < b.x + b.w &&
      a.x + a.w > b.x &&
      a.y < b.y + b.h &&
      a.y + a.h > b.y
    );
  };
})(window);
