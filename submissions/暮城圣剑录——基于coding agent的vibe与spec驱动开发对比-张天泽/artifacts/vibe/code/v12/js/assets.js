(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  // 2 native-resolution 1344x756 Trial Arena JPG panoramas remain 1x; all 94 PNG assets are 4x xBR HD remastered
  const HD_ASSET_SCALE = 4;
  const NATIVE_1X_KEYS = new Set(['bg_arena_castle', 'bg_arena_crypt']);

  // Horizontal spritesheet strip definitions: key -> frame count
  const STRIP_COUNTS = {
    hero_idle: 4,
    hero_run: 12,
    hero_jump: 5,
    hero_attack: 6,
    hero_crouch: 3,
    hero_hurt: 3,
    hero_jump_attack: 6,
    hero_climb: 7,

    boss_idle: 6,
    boss_attack: 8,
    boss_breath_attack: 11,

    enemy_ghoul: 8,
    enemy_skeleton: 8,
    enemy_wizard: 15,
    enemy_skull: 8,
    enemy_ghost_idle: 7,
    enemy_ghost_shriek: 4,

    npc_bearded: 5,
    npc_hatman: 4,
    npc_oldman: 8,
    npc_woman: 7,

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
      this.parts = {}; // kept for compatibility
      this.loaded = false;
    }

    async loadAll() {
      const files = {
        // Multi-layer parallax backgrounds (GothicVania + Magic Cliffs)
        bg_town_sky: 'assets/bg/bg_town_sky.png',
        bg_town_mid: 'assets/bg/bg_town_mid.png',
        bg_cem_sky: 'assets/bg/bg_cem_sky.png',
        bg_cem_mountains: 'assets/bg/bg_cem_mountains.png',
        bg_cem_graveyard: 'assets/bg/bg_cem_graveyard.png',
        bg_sky_sky: 'assets/bg/bg_sky_sky.png',
        bg_sky_clouds: 'assets/bg/bg_sky_clouds.png',
        bg_sky_sea: 'assets/bg/bg_sky_sea.png',
        bg_sky_grounds: 'assets/bg/bg_sky_grounds.png',
        bg_castle: 'assets/bg/bg_castle.png',
        bg_crypt_hall: 'assets/bg/bg_crypt_hall.png',
        bg_church: 'assets/bg/bg_church.png',
        bg_arena_castle: 'assets/bg/bg_arena_castle.jpg',
        bg_arena_crypt: 'assets/bg/bg_arena_crypt.jpg',

        // Tiles & top caps
        tile_town_cap: 'assets/tiles/tile_town_cap.png',
        tile_town_wall: 'assets/tiles/tile_town_wall.png',
        tile_town_brick: 'assets/tiles/tile_town_brick.png',
        tile_wood_top: 'assets/tiles/tile_wood_top.png',
        tile_wood_left: 'assets/tiles/tile_wood_left.png',
        tile_wood_right: 'assets/tiles/tile_wood_right.png',
        tile_church_stone: 'assets/tiles/tile_church_stone.png',
        tile_church_cap: 'assets/tiles/tile_church_cap.png',
        tile_castle_amber: 'assets/tiles/tile_castle_amber.png',
        tile_castle_brick: 'assets/tiles/tile_castle_brick.png',
        tile_dungeon_stone: 'assets/tiles/tile_dungeon_stone.png',
        tile_dungeon_cap: 'assets/tiles/tile_dungeon_cap.png',
        tile_cem_cap: 'assets/tiles/tile_cem_cap.png',

        // Props
        prop_house_a: 'assets/props/prop_house_a.png',
        prop_house_b: 'assets/props/prop_house_b.png',
        prop_house_c: 'assets/props/prop_house_c.png',
        prop_street_lamp: 'assets/props/prop_street_lamp.png',
        prop_barrel: 'assets/props/prop_barrel.png',
        prop_crate: 'assets/props/prop_crate.png',
        prop_crate_stack: 'assets/props/prop_crate_stack.png',
        prop_wagon: 'assets/props/prop_wagon.png',
        prop_well: 'assets/props/prop_well.png',
        prop_sign: 'assets/props/prop_sign.png',
        prop_cem_statue: 'assets/props/prop_cem_statue.png',
        prop_cem_stone_1: 'assets/props/prop_cem_stone_1.png',
        prop_cem_stone_2: 'assets/props/prop_cem_stone_2.png',
        prop_cem_stone_3: 'assets/props/prop_cem_stone_3.png',
        prop_cem_stone_4: 'assets/props/prop_cem_stone_4.png',
        prop_cem_tree_1: 'assets/props/prop_cem_tree_1.png',
        prop_cem_tree_2: 'assets/props/prop_cem_tree_2.png',
        prop_cem_tree_3: 'assets/props/prop_cem_tree_3.png',
        prop_cem_bush_large: 'assets/props/prop_cem_bush_large.png',
        prop_cem_bush_small: 'assets/props/prop_cem_bush_small.png',
        prop_cem_pillar: 'assets/props/prop_cem_pillar.png',
        prop_church_column: 'assets/props/prop_church_column.png',
        prop_balustrade: 'assets/props/prop_balustrade.png',
        prop_church_niche: 'assets/props/prop_church_niche.png',
        prop_church_arch: 'assets/props/prop_church_arch.png',
        prop_dungeon_door: 'assets/props/prop_dungeon_door.png',
        prop_bench: 'assets/props/prop_bench.png',
        prop_spring: 'assets/props/prop_spring.png',
        prop_coin: 'assets/props/prop_coin.png',

        // Character / Boss / Enemy / NPC sprite strips
        hero_idle: 'assets/sprites/hero_idle.png',
        hero_run: 'assets/sprites/hero_run.png',
        hero_jump: 'assets/sprites/hero_jump.png',
        hero_attack: 'assets/sprites/hero_attack.png',
        hero_crouch: 'assets/sprites/hero_crouch.png',
        hero_hurt: 'assets/sprites/hero_hurt.png',
        hero_jump_attack: 'assets/sprites/hero_jump_attack.png',
        hero_climb: 'assets/sprites/hero_climb.png',

        boss_idle: 'assets/sprites/boss_idle.png',
        boss_attack: 'assets/sprites/boss_attack.png',
        boss_breath_attack: 'assets/sprites/boss_breath_attack.png',

        enemy_ghoul: 'assets/sprites/enemy_ghoul.png',
        enemy_skeleton: 'assets/sprites/enemy_skeleton.png',
        enemy_wizard: 'assets/sprites/enemy_wizard.png',
        enemy_skull: 'assets/sprites/enemy_skull.png',
        enemy_ghost_idle: 'assets/sprites/enemy_ghost_idle.png',
        enemy_ghost_shriek: 'assets/sprites/enemy_ghost_shriek.png',

        npc_bearded: 'assets/sprites/npc_bearded.png',
        npc_hatman: 'assets/sprites/npc_hatman.png',
        npc_oldman: 'assets/sprites/npc_oldman.png',
        npc_woman: 'assets/sprites/npc_woman.png',

        // Animated pixel-art VFX strips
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

        // Auxiliary pixel VFX
        vfx_pixel: 'assets/fx/vfx_pixel.png',
        vfx_diamond: 'assets/fx/vfx_diamond.png',
        vfx_glow: 'assets/fx/vfx_glow.png',
        vfx_ring: 'assets/fx/vfx_ring.png',
        vfx_rune_circle: 'assets/fx/vfx_rune_circle.png',
        vfx_rays: 'assets/fx/vfx_rays.png',
        vfx_streak: 'assets/fx/vfx_streak.png',
        vfx_stone_chunk: 'assets/fx/vfx_stone_chunk.png'
      };

      if (typeof PIXI !== 'undefined' && PIXI.Assets && typeof document !== 'undefined') {
        // Global 4x HD remaster defaults: smooth LINEAR scaling & no mipmap seams on spritesheets / TilingSprites
        if (PIXI.BaseTexture && PIXI.BaseTexture.defaultOptions) {
          if (PIXI.SCALE_MODES) PIXI.BaseTexture.defaultOptions.scaleMode = PIXI.SCALE_MODES.LINEAR;
          if (PIXI.MIPMAP_MODES) PIXI.BaseTexture.defaultOptions.mipmap = PIXI.MIPMAP_MODES.OFF;
        }
        await Promise.all(
          Object.entries(files).map(async ([k, url]) => {
            try {
              const targetRes = NATIVE_1X_KEYS.has(k) ? 1 : HD_ASSET_SCALE;
              const tex = await PIXI.Assets.load({
                src: url,
                data: {
                  resolution: targetRes,
                  scaleMode: PIXI.SCALE_MODES ? PIXI.SCALE_MODES.LINEAR : undefined,
                  mipmap: PIXI.MIPMAP_MODES ? PIXI.MIPMAP_MODES.OFF : undefined
                }
              });
              if (tex && tex.baseTexture) {
                if (targetRes !== 1 && tex.baseTexture.resolution !== targetRes && typeof tex.baseTexture.setResolution === 'function') {
                  tex.baseTexture.setResolution(targetRes);
                  if (tex.baseTexture.valid && typeof tex.updateUvs === 'function') {
                    tex.frame = new PIXI.Rectangle(0, 0, tex.baseTexture.width, tex.baseTexture.height);
                    tex.updateUvs();
                  }
                }
                if (PIXI.SCALE_MODES) tex.baseTexture.scaleMode = PIXI.SCALE_MODES.LINEAR;
                if (PIXI.MIPMAP_MODES) tex.baseTexture.mipmap = PIXI.MIPMAP_MODES.OFF;
                if (k.startsWith('tile_') || k.startsWith('bg_')) {
                  if (PIXI.WRAP_MODES) tex.baseTexture.wrapMode = PIXI.WRAP_MODES.REPEAT;
                }
              }
              this.textures[k] = tex;
            } catch (e) {
              this.textures[k] = PIXI.Texture.EMPTY;
            }
          })
        );
      } else {
        for (const k of Object.keys(files)) this.textures[k] = PIXI.Texture.EMPTY;
      }

      // Slice horizontal spritesheets into frame texture arrays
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
  SG.HD_ASSET_SCALE = HD_ASSET_SCALE;
  SG.NATIVE_1X_KEYS = NATIVE_1X_KEYS;
  SG.AssetManager = AssetManager;
})(window);
