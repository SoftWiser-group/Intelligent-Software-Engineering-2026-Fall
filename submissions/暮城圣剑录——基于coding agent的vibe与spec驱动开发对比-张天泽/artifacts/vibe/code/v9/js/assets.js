(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  class AssetManager {
    constructor() {
      this.textures = {};
      this.parts = {};
      this.loaded = false;
    }

    async loadAll() {
      const mainFiles = {
        bg_meadow: 'assets/bg_meadow.jpg',
        bg_sky_colonnade: 'assets/bg_sky_colonnade.jpg',
        bg_ruins: 'assets/bg_ruins.jpg',
        bg_boss: 'assets/bg_boss.jpg',
        bg_arena_1: 'assets/bg_arena_1.jpg',
        bg_arena_2: 'assets/bg_arena_2.jpg',
        tile_ashlar: 'assets/tile_ashlar.jpg',
        tile_cottage: 'assets/tile_cottage.jpg',
        tile_monolith: 'assets/tile_monolith.jpg',
        prop_grass_strip: 'assets/prop_grass_strip.png',
        prop_windmill_sails: 'assets/prop_windmill_sails.png',
        prop_monolith: 'assets/prop_monolith.png',
        prop_lantern: 'assets/prop_lantern.png',
        prop_spring: 'assets/prop_spring.png',
        prop_coin: 'assets/prop_coin.png',
        prop_merchant_1: 'assets/prop_merchant_1.png',
        prop_merchant_2: 'assets/prop_merchant_2.png',
        prop_bench: 'assets/prop_bench.png',
        prop_crates: 'assets/prop_crates.png',
        vfx_glow: 'assets/vfx_glow.png',
        vfx_dot: 'assets/vfx_dot.png',
        vfx_spark: 'assets/vfx_spark.png',
        vfx_sparkle: 'assets/vfx_sparkle.png',
        vfx_ember: 'assets/vfx_ember.png',
        vfx_petal: 'assets/vfx_petal.png',
        vfx_smoke: 'assets/vfx_smoke.png',
        vfx_ring: 'assets/vfx_ring.png',
        vfx_rays: 'assets/vfx_rays.png',
        vfx_orb: 'assets/vfx_orb.png',
        vfx_streak: 'assets/vfx_streak.png',
        vfx_slash_arc: 'assets/vfx_slash_arc.png',
        vfx_hit_flare: 'assets/vfx_hit_flare.png',
        vfx_rune_circle: 'assets/vfx_rune_circle.png',
        vfx_void_spike: 'assets/vfx_void_spike.png',
        vfx_void_wave: 'assets/vfx_void_wave.png',
        vfx_stone_chunk: 'assets/vfx_stone_chunk.png'
      };

      const partFiles = {
        hero_head: 'assets/parts/hero_head.png',
        hero_offhand_arm: 'assets/parts/hero_offhand_arm.png',
        hero_weapon_arm: 'assets/parts/hero_weapon_arm.png',
        hero_cloak: 'assets/parts/hero_cloak.png',
        hero_torso_legs: 'assets/parts/hero_torso_legs.png',

        boss_head: 'assets/parts/boss_head.png',
        boss_rapier_arm: 'assets/parts/boss_rapier_arm.png',
        boss_claw_arm: 'assets/parts/boss_claw_arm.png',
        boss_torso_dress: 'assets/parts/boss_torso_dress.png',

        walker_head_horn: 'assets/parts/walker_head_horn.png',
        walker_front_claw: 'assets/parts/walker_front_claw.png',
        walker_carapace: 'assets/parts/walker_carapace.png',

        spitter_orb_head: 'assets/parts/spitter_orb_head.png',
        spitter_stalk_base: 'assets/parts/spitter_stalk_base.png',

        swooper_wing_l: 'assets/parts/swooper_wing_l.png',
        swooper_wing_r: 'assets/parts/swooper_wing_r.png',
        swooper_body: 'assets/parts/swooper_body.png',

        shooter_arm_l: 'assets/parts/shooter_arm_l.png',
        shooter_arm_r: 'assets/parts/shooter_arm_r.png',
        shooter_lantern: 'assets/parts/shooter_lantern.png',
        shooter_body: 'assets/parts/shooter_body.png'
      };

      if (typeof PIXI !== 'undefined' && PIXI.Assets && typeof document !== 'undefined') {
        // Sharp minification for the hi-res painted parts: trilinear mipmaps + anisotropic filtering
        if (PIXI.BaseTexture && PIXI.BaseTexture.defaultOptions && PIXI.MIPMAP_MODES) {
          PIXI.BaseTexture.defaultOptions.mipmap = PIXI.MIPMAP_MODES.ON;
          PIXI.BaseTexture.defaultOptions.anisotropicLevel = 8;
        }
        const loadGroup = async (map, target) => {
          await Promise.all(
            Object.entries(map).map(async ([k, url]) => {
              try {
                target[k] = await PIXI.Assets.load(url);
              } catch (e) {
                target[k] = PIXI.Texture.EMPTY;
              }
            })
          );
        };
        await Promise.all([
          loadGroup(mainFiles, this.textures),
          loadGroup(partFiles, this.parts)
        ]);
      } else {
        for (const k of Object.keys(mainFiles)) this.textures[k] = PIXI.Texture.EMPTY;
        for (const k of Object.keys(partFiles)) this.parts[k] = PIXI.Texture.EMPTY;
      }

      this.loaded = true;
    }
  }

  SG.AssetManager = AssetManager;
})(window);
