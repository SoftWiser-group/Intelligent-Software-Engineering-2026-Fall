(function (global) {
  const SG = (global.SilkGame = global.SilkGame || {});

  function makeCanvasTexture(w, h, drawFn) {
    if (typeof document === 'undefined') {
      return PIXI.Texture.EMPTY;
    }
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
        bg_far: 'assets/bg_far.jpg',
        bg_boss: 'assets/bg_boss.jpg',
        tile_stone: 'assets/tile_stone.jpg',
        player_art: 'assets/player_art.png',
        boss_art: 'assets/boss_art.png',
        enemy_walker: 'assets/enemy_walker.png',
        enemy_spitter: 'assets/enemy_spitter.png',
        enemy_swooper: 'assets/enemy_swooper.png',
        enemy_shooter: 'assets/enemy_shooter.png'
      };

      if (typeof PIXI !== 'undefined' && PIXI.Assets && typeof document !== 'undefined') {
        const entries = Object.entries(files);
        await Promise.all(
          entries.map(async ([key, url]) => {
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
      // High-DPI hand-inked auxiliary bone textures for articulated cloak panels, needles, legs, wings, sacs
      this.parts.pCloakWing = makeCanvasTexture(48, 56, (ctx) => {
        const g = ctx.createLinearGradient(0, 0, 0, 56);
        g.addColorStop(0, '#a11a2c');
        g.addColorStop(0.65, '#c92d42');
        g.addColorStop(1, '#5c0c19');
        ctx.fillStyle = g;
        ctx.strokeStyle = '#18090e';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(36, 4);
        ctx.quadraticCurveTo(8, 16, 4, 46);
        ctx.lineTo(14, 42);
        ctx.lineTo(22, 52);
        ctx.lineTo(32, 44);
        ctx.lineTo(42, 48);
        ctx.quadraticCurveTo(44, 20, 36, 4);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      });

      this.parts.pNeedle = makeCanvasTexture(72, 16, (ctx) => {
        ctx.strokeStyle = '#12101a';
        ctx.lineWidth = 2;
        // Ring pommel
        ctx.beginPath();
        ctx.arc(8, 8, 4.5, 0, Math.PI * 2);
        ctx.strokeStyle = '#d9e3f0';
        ctx.stroke();
        // Tapered silver blade
        const g = ctx.createLinearGradient(12, 4, 70, 12);
        g.addColorStop(0, '#b8c4d4');
        g.addColorStop(0.5, '#ffffff');
        g.addColorStop(1, '#dce6f2');
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.moveTo(12, 5);
        ctx.lineTo(70, 8);
        ctx.lineTo(12, 11);
        ctx.closePath();
        ctx.fill();
      });

      this.parts.bNeedle = makeCanvasTexture(82, 18, (ctx) => {
        const g = ctx.createLinearGradient(10, 4, 80, 14);
        g.addColorStop(0, '#c89bff');
        g.addColorStop(0.5, '#ffffff');
        g.addColorStop(1, '#e6ccff');
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.moveTo(14, 6);
        ctx.lineTo(80, 9);
        ctx.lineTo(14, 12);
        ctx.closePath();
        ctx.fill();
        // Ornate rapier guard
        ctx.strokeStyle = '#df9cff';
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.arc(14, 9, 6, -Math.PI * 0.6, Math.PI * 0.6);
        ctx.stroke();
      });

      this.parts.bDressHalf = makeCanvasTexture(42, 54, (ctx) => {
        ctx.fillStyle = '#170f24';
        ctx.strokeStyle = '#c56eff';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(32, 4);
        ctx.quadraticCurveTo(10, 20, 4, 48);
        ctx.lineTo(24, 44);
        ctx.lineTo(36, 50);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      });

      this.parts.eLeg = makeCanvasTexture(10, 20, (ctx) => {
        ctx.strokeStyle = '#d3c2e6';
        ctx.lineWidth = 2.6;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(5, 2);
        ctx.lineTo(5, 17);
        ctx.stroke();
      });

      this.parts.eSpitterSac = makeCanvasTexture(26, 26, (ctx) => {
        const g = ctx.createRadialGradient(13, 13, 2, 13, 13, 12);
        g.addColorStop(0, '#ffffff');
        g.addColorStop(0.5, '#d682ff');
        g.addColorStop(1, 'rgba(130, 35, 210, 0)');
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(13, 13, 12, 0, Math.PI * 2);
        ctx.fill();
      });

      this.parts.eWing = makeCanvasTexture(38, 28, (ctx) => {
        ctx.fillStyle = 'rgba(104, 48, 156, 0.85)';
        ctx.strokeStyle = '#d48aff';
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(34, 16);
        ctx.quadraticCurveTo(14, 2, 4, 14);
        ctx.lineTo(12, 22);
        ctx.lineTo(20, 18);
        ctx.lineTo(28, 24);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      });

      this.parts.eShooterCore = makeCanvasTexture(24, 24, (ctx) => {
        const g = ctx.createRadialGradient(12, 12, 1, 12, 12, 11);
        g.addColorStop(0, '#ffffff');
        g.addColorStop(0.55, '#e29eff');
        g.addColorStop(1, 'rgba(160, 60, 240, 0)');
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(12, 12, 11, 0, Math.PI * 2);
        ctx.fill();
      });
    }
  }

  SG.AssetManager = AssetManager;
})(window);
