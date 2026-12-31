(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  // Smooth multi-frame spell/explosion strips preserved from GothicVania Magic Pack 9 & Church
  const STRIP_COUNTS = {
    fx_slash: 9,
    fx_dark_bolt: 11,
    fx_fire_bomb: 14,
    fx_lightning: 10,
    fx_spark: 7,
    fx_fireball: 3,
    fx_hell_fire: 5,
    fx_ghost_appear: 6,
    fx_ghost_vanish: 7,
    fx_enemy_death: 6,
    fx_soul_death: 5
  };

  class AssetManager {
    constructor() {
      this.textures = {};
      this.sheets = {};
      this.parts = {};
      this.loaded = false;
    }

    async loadAll() {
      const mainFiles = {
        // 6 High-Definition Gothic Dark-Fantasy Panoramas
        bg_town_hd: 'assets/bg/bg_town_hd.jpg',
        bg_cemetery_hd: 'assets/bg/bg_cemetery_hd.jpg',
        bg_sky_hd: 'assets/bg/bg_sky_hd.jpg',
        bg_arena_castle: 'assets/bg/bg_arena_castle.jpg',
        bg_arena_crypt: 'assets/bg/bg_arena_crypt.jpg',
        bg_church_hd: 'assets/bg/bg_church_hd.jpg',

        // High-Resolution Seamless Gothic Masonry Tile
        tile_gothic_hd: 'assets/tiles/tile_gothic_hd.jpg',

        // HD Merchants & Props
        prop_merchant_baron: 'assets/hd/prop_merchant_baron.png',
        prop_merchant_crow: 'assets/hd/prop_merchant_crow.png',
        prop_bench_hd: 'assets/hd/prop_bench_hd.png',
        prop_lamp_hd: 'assets/hd/prop_lamp_hd.png',
        prop_coin_hd: 'assets/hd/prop_coin_hd.png',
        prop_coin: 'assets/hd/prop_coin_hd.png',
        prop_spring_hd: 'assets/hd/prop_spring_hd.png',
        prop_spring: 'assets/hd/prop_spring_hd.png',

        // Smooth Animated Spell Effect Strips (rendered with LINEAR filtering)
        fx_slash: 'assets/fx/fx_slash.png',
        fx_dark_bolt: 'assets/fx/fx_dark_bolt.png',
        fx_fire_bomb: 'assets/fx/fx_fire_bomb.png',
        fx_lightning: 'assets/fx/fx_lightning.png',
        fx_spark: 'assets/fx/fx_spark.png',
        fx_fireball: 'assets/fx/fx_fireball.png',
        fx_hell_fire: 'assets/fx/fx_hell_fire.png',
        fx_ghost_appear: 'assets/fx/fx_ghost_appear.png',
        fx_ghost_vanish: 'assets/fx/fx_ghost_vanish.png',
        fx_enemy_death: 'assets/fx/fx_enemy_death.png',
        fx_soul_death: 'assets/fx/fx_soul_death.png',

        // Smooth Anti-Aliased HD Particle & Spell VFX
        vfx_pixel: 'assets/hd_vfx/vfx_dot.png',
        vfx_diamond: 'assets/hd_vfx/vfx_sparkle.png',
        vfx_dot: 'assets/hd_vfx/vfx_dot.png',
        vfx_glow: 'assets/hd_vfx/vfx_glow.png',
        vfx_spark: 'assets/hd_vfx/vfx_spark.png',
        vfx_sparkle: 'assets/hd_vfx/vfx_sparkle.png',
        vfx_ember: 'assets/hd_vfx/vfx_ember.png',
        vfx_petal: 'assets/hd_vfx/vfx_petal.png',
        vfx_smoke: 'assets/hd_vfx/vfx_smoke.png',
        vfx_ring: 'assets/hd_vfx/vfx_ring.png',
        vfx_rays: 'assets/hd_vfx/vfx_rays.png',
        vfx_orb: 'assets/hd_vfx/vfx_orb.png',
        vfx_streak: 'assets/hd_vfx/vfx_streak.png',
        vfx_slash_arc: 'assets/hd_vfx/vfx_slash_arc.png',
        vfx_hit_flare: 'assets/hd_vfx/vfx_hit_flare.png',
        vfx_rune_circle: 'assets/hd_vfx/vfx_rune_circle.png',
        vfx_void_spike: 'assets/hd_vfx/vfx_void_spike.png',
        vfx_void_wave: 'assets/hd_vfx/vfx_void_wave.png',
        vfx_stone_chunk: 'assets/hd_vfx/vfx_stone_chunk.png'
      };

      const partFiles = {
        hero_head: 'assets/hd/hero_head.png',
        hero_torso_legs: 'assets/hd/hero_torso_legs.png',
        hero_cloak: 'assets/hd/hero_cloak.png',
        hero_offhand_arm: 'assets/hd/hero_offhand_arm.png',
        hero_weapon_arm: 'assets/hd/hero_weapon_arm.png',

        enemy_walker_hd: 'assets/hd/enemy_walker_hd.png',
        enemy_spitter_hd: 'assets/hd/enemy_spitter_hd.png',
        enemy_swooper_hd: 'assets/hd/enemy_swooper_hd.png',
        enemy_shooter_hd: 'assets/hd/enemy_shooter_hd.png',

        boss_body_hd: 'assets/hd/boss_body_hd.png',
        boss_weapon_arm_hd: 'assets/hd/boss_weapon_arm_hd.png',
        boss_claw_arm_hd: 'assets/hd/boss_claw_arm_hd.png'
      };

      if (typeof PIXI !== 'undefined' && PIXI.Assets && typeof document !== 'undefined') {
        // Silky High-Definition filtering: LINEAR scaling + trilinear mipmaps + anisotropic filtering
        if (PIXI.BaseTexture && PIXI.BaseTexture.defaultOptions) {
          if (PIXI.SCALE_MODES) PIXI.BaseTexture.defaultOptions.scaleMode = PIXI.SCALE_MODES.LINEAR;
          if (PIXI.MIPMAP_MODES) PIXI.BaseTexture.defaultOptions.mipmap = PIXI.MIPMAP_MODES.ON;
          PIXI.BaseTexture.defaultOptions.anisotropicLevel = 8;
        }
        const loadGroup = async (map, target, isMain) => {
          await Promise.all(
            Object.entries(map).map(async ([k, url]) => {
              try {
                const tex = await PIXI.Assets.load(url);
                if (tex && tex.baseTexture) {
                  if (PIXI.SCALE_MODES) tex.baseTexture.scaleMode = PIXI.SCALE_MODES.LINEAR;
                  if (PIXI.MIPMAP_MODES) tex.baseTexture.mipmap = PIXI.MIPMAP_MODES.ON;
                  if (isMain && k.startsWith('tile_') && PIXI.WRAP_MODES) {
                    tex.baseTexture.wrapMode = PIXI.WRAP_MODES.REPEAT;
                  }
                }
                target[k] = tex;
              } catch (e) {
                target[k] = PIXI.Texture.EMPTY;
              }
            })
          );
        };
        await Promise.all([
          loadGroup(mainFiles, this.textures, true),
          loadGroup(partFiles, this.parts, false)
        ]);
      } else {
        for (const k of Object.keys(mainFiles)) this.textures[k] = PIXI.Texture.EMPTY;
        for (const k of Object.keys(partFiles)) this.parts[k] = PIXI.Texture.EMPTY;
      }

      this._sliceAllStrips();
      this.loaded = true;
    }

    _sliceAllStrips() {
      for (const [key, count] of Object.entries(STRIP_COUNTS)) {
        const tex = this.textures[key];
        const frames = [];
        if (tex && tex.baseTexture && tex.width >= count && typeof PIXI.Rectangle === 'function') {
          const fw = Math.floor(tex.width / count);
          const fh = tex.height;
          for (let i = 0; i < count; i++) {
            const rect = new PIXI.Rectangle(i * fw, 0, fw, fh);
            frames.push(new PIXI.Texture(tex.baseTexture, rect));
          }
        } else if (tex) {
          for (let i = 0; i < count; i++) frames.push(tex);
        }
        this.sheets[key] = frames;
      }
    }

    getFrames(key) {
      return this.sheets[key] || [];
    }
  }

  SG.STRIP_COUNTS = STRIP_COUNTS;
  SG.AssetManager = AssetManager;
})(window);
