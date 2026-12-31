(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  SG.CONST = {
    VIEW_W: 1280,
    VIEW_H: 720,
    WORLD_W: 7600,
    WORLD_H: 2800,

    GRAVITY: 1420,
    MAX_FALL_SPEED: 820,

    BOSS_GATE_X: 6040,
    BOSS_TRIGGER_X: 6150,
    BOSS_ARENA_LEFT: 6080,
    BOSS_ARENA_RIGHT: 7420,
    BOSS_FLOOR_Y: 2480,

    PLAYER: {
      W: 30,
      H: 50,
      MAX_HP: 7,
      MAX_SILK: 100,
      HEAL_COST: 45,
      HEAL_AMOUNT: 3,
      HEAL_DURATION: 0.85,
      SILK_PER_HIT: 14,
      MOVE_SPEED: 325,
      GROUND_ACCEL: 2500,
      AIR_ACCEL: 1950,
      JUMP_VEL: -580,
      DOUBLE_JUMP_VEL: -540,
      SPRING_VEL: -790,
      GLIDE_MAX_FALL: 95,
      WALL_SLIDE_MAX_FALL: 118,
      WALL_JUMP_VY: -565,
      WALL_JUMP_NEUTRAL_VX: 110,
      WALL_REATTACH_COOLDOWN: 0.14,
      COYOTE_TIME: 0.10,
      JUMP_BUFFER: 0.12,
      WALL_COYOTE_TIME: 0.11,
      DASH_SPEED: 750,
      DASH_DURATION: 0.16,
      DASH_COOLDOWN: 0.42,
      SLASH_COOLDOWN: 0.24,
      SLASH_ACTIVE: 0.12,
      SLASH_DAMAGE: 18,
      POGO_VEL: -510,
      HURT_INVULN: 0.95
    },

    COLORS: {
      BG_HEX: 0x261830,
      STONE_FILL: 0x3b2f4a,
      STONE_EDGE: 0x8b6f5c,
      GOLD_ACCENT: 0xf0cf86,
      HERO_CYAN: 0x56dcff,
      CLEAVE_GOLD: 0xfff0b0,
      ECLIPSE_VIOLET: 0xa860ff,
      HERO_CRIMSON: 0xe6465c,
      VOID_VIOLET: 0x9b54ff,
      VOID_CYAN: 0x48e0ff,
      VOID_MAGENTA: 0xf460b4,
      GOD_GOLD: 0xffe27a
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
