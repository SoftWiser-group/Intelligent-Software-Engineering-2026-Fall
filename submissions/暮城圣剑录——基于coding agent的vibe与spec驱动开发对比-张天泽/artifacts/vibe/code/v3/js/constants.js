(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  SG.CONST = {
    VIEW_W: 1280,
    VIEW_H: 720,
    WORLD_W: 6500,
    WORLD_H: 2450,

    GRAVITY: 1420,
    MAX_FALL_SPEED: 820,

    // Final Boss Sanctum (Room R9)
    BOSS_GATE_X: 4950,
    BOSS_TRIGGER_X: 5060,
    BOSS_ARENA_LEFT: 4988,
    BOSS_ARENA_RIGHT: 6320,
    BOSS_FLOOR_Y: 2210,

    PLAYER: {
      W: 30,
      H: 50,
      MAX_HP: 7,
      MAX_SILK: 100,
      HEAL_COST: 45,
      HEAL_AMOUNT: 3, // Restores +3 HP per Bind cast!
      HEAL_DURATION: 0.85,
      SILK_PER_HIT: 14,
      MOVE_SPEED: 325,
      GROUND_ACCEL: 2500,
      AIR_ACCEL: 1950,
      JUMP_VEL: -575,
      DOUBLE_JUMP_VEL: -535,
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
      SLASH_ACTIVE: 0.11,
      SLASH_DAMAGE: 18,
      POGO_VEL: -505,
      HURT_INVULN: 0.95
    },

    COLORS: {
      BG_HEX: 0x3b78b8,
      STONE_FILL: 0xdce6f5,
      STONE_EDGE: 0x4db88a,
      GOLD_ACCENT: 0xffcf5c,
      HERO_CYAN: 0x56e4ff,
      HERO_SCARF: 0xff5268,
      VOID_VIOLET: 0xa04dff,
      VOID_CYAN: 0x52e8ff,
      VOID_MAGENTA: 0xff5ce1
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
