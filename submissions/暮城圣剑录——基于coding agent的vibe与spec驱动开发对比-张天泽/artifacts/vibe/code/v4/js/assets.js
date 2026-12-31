(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  function makeCanvasTexture(w, h, drawFn) {
    if (typeof document === 'undefined') return PIXI.Texture.EMPTY;
    const c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    const ctx = c.getContext('2d');
    drawFn(ctx, w, h);
    return PIXI.Texture.from(c);
  }

  class AssetManager {
    constructor() {
      this.textures = {};
      this.parts = {};
      this.loaded = false;
    }

    async loadAll() {
      const files = {
        bg_sky: 'assets/bg_sky.svg',
        bg_mid: 'assets/bg_mid.svg',
        bg_cavern: 'assets/bg_cavern.svg',
        bg_boss: 'assets/bg_boss.svg',
        tile_stone: 'assets/tile_stone.svg',
        player_art: 'assets/player_art.svg',
        boss_art: 'assets/boss_art.svg',
        enemy_walker: 'assets/enemy_walker.svg',
        enemy_spitter: 'assets/enemy_spitter.svg',
        enemy_swooper: 'assets/enemy_swooper.svg',
        enemy_shooter: 'assets/enemy_shooter.svg',
        vfx_spike: 'assets/vfx_spike.svg',
        vfx_wave: 'assets/vfx_wave.svg',
        vfx_orb: 'assets/vfx_orb.svg',
        vfx_slash: 'assets/vfx_slash.svg',
        vfx_glow: 'assets/vfx_glow.svg',
        vfx_hitstar: 'assets/vfx_hitstar.svg',
        prop_tree: 'assets/prop_tree.svg',
        prop_crystal: 'assets/prop_crystal.svg',
        prop_lantern: 'assets/prop_lantern.svg',
        prop_spring: 'assets/prop_spring.svg'
      };

      if (typeof PIXI !== 'undefined' && PIXI.Assets && typeof document !== 'undefined') {
        await Promise.all(
          Object.entries(files).map(async ([key, url]) => {
            try {
              this.textures[key] = await PIXI.Assets.load(url);
            } catch (e) {
              this.textures[key] = PIXI.Texture.EMPTY;
            }
          })
        );
      } else {
        for (const key of Object.keys(files)) {
          this.textures[key] = PIXI.Texture.EMPTY;
        }
      }

      this._buildSkeletalPartTextures();
      this.loaded = true;
    }

    _buildSkeletalPartTextures() {
      this.parts.pCapeWing = makeCanvasTexture(52, 56, (ctx) => {
        const g = ctx.createLinearGradient(0, 0, 0, 56);
        g.addColorStop(0, '#ff7888');
        g.addColorStop(0.68, '#d92848');
        g.addColorStop(1, '#ffd25a');
        ctx.fillStyle = g;
        ctx.strokeStyle = '#1b2238';
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.moveTo(40, 6);
        ctx.quadraticCurveTo(10, 14, 4, 46);
        ctx.lineTo(18, 42);
        ctx.lineTo(28, 52);
        ctx.lineTo(44, 42);
        ctx.quadraticCurveTo(46, 20, 40, 6);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      });

      this.parts.pSword = makeCanvasTexture(80, 22, (ctx) => {
        const g = ctx.createLinearGradient(12, 4, 78, 18);
        g.addColorStop(0, '#c2f3ff');
        g.addColorStop(0.55, '#ffffff');
        g.addColorStop(1, '#4ae2ff');
        ctx.fillStyle = g;
        ctx.strokeStyle = '#1b2238';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(14, 5);
        ctx.lineTo(66, 6);
        ctx.lineTo(78, 11);
        ctx.lineTo(66, 16);
        ctx.lineTo(14, 17);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#ffd25a';
        ctx.fillRect(10, 2, 5, 18);
      });

      this.parts.bSword = makeCanvasTexture(94, 24, (ctx) => {
        const g = ctx.createLinearGradient(14, 4, 92, 20);
        g.addColorStop(0, '#ffffff');
        g.addColorStop(0.45, '#68f2ff');
        g.addColorStop(1, '#b54cff');
        ctx.fillStyle = g;
        ctx.strokeStyle = '#24144d';
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(16, 6);
        ctx.lineTo(78, 8);
        ctx.lineTo(92, 12);
        ctx.lineTo(78, 16);
        ctx.lineTo(16, 18);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      });

      this.parts.bCapeWing = makeCanvasTexture(46, 58, (ctx) => {
        const g = ctx.createLinearGradient(0, 0, 0, 58);
        g.addColorStop(0, '#9e4dff');
        g.addColorStop(1, '#361b6e');
        ctx.fillStyle = g;
        ctx.strokeStyle = '#7cf5ff';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(36, 4);
        ctx.quadraticCurveTo(10, 20, 4, 52);
        ctx.lineTo(24, 46);
        ctx.lineTo(38, 54);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      });

      this.parts.eLeg = makeCanvasTexture(10, 20, (ctx) => {
        ctx.strokeStyle = '#243554';
        ctx.lineWidth = 3;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(5, 2);
        ctx.lineTo(5, 17);
        ctx.stroke();
      });

      this.parts.eManaOrb = makeCanvasTexture(28, 28, (ctx) => {
        const g = ctx.createRadialGradient(14, 14, 2, 14, 14, 13);
        g.addColorStop(0, '#ffffff');
        g.addColorStop(0.5, '#68f5ff');
        g.addColorStop(1, 'rgba(156, 107, 255, 0)');
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(14, 14, 13, 0, Math.PI * 2);
        ctx.fill();
      });

      this.parts.eWing = makeCanvasTexture(42, 28, (ctx) => {
        ctx.fillStyle = '#5ee2eb';
        ctx.strokeStyle = '#1e2d4d';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(38, 16);
        ctx.quadraticCurveTo(14, 2, 4, 14);
        ctx.lineTo(14, 22);
        ctx.lineTo(24, 18);
        ctx.lineTo(32, 24);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      });
    }
  }

  SG.AssetManager = AssetManager;
})(window);
