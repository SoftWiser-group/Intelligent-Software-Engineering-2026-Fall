// 素材与关卡数据加载（AS-01, AS-03, AS-04, 补充 4）
import { ASSET_MANIFEST, SPRITE_FRAME_COUNTS } from './constants.js';

function loadImageElement(url) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`Failed to load image: ${url}`));
    img.src = url;
  });
}

function createTextureFromImage(img, resolution, repeat) {
  const base = PIXI.BaseTexture.from(img, {
    resolution,
    scaleMode: PIXI.SCALE_MODES.LINEAR,
    mipmap: PIXI.MIPMAP_MODES.OFF,
    wrapMode: repeat ? PIXI.WRAP_MODES.REPEAT : PIXI.WRAP_MODES.CLAMP,
  });
  return new PIXI.Texture(base);
}

export async function loadAllAssets() {
  const resp = await fetch('/prd/level_data.json');
  if (!resp.ok) {
    throw new Error(`Failed to load /prd/level_data.json (${resp.status})`);
  }
  const levelData = await resp.json();

  // 收集 decor 中引用的其他 prop_*（AS-01）
  const propSet = new Set(ASSET_MANIFEST.baseProps);
  if (levelData.decor) {
    for (const item of levelData.decor.backStructures || []) {
      if (item.tex) propSet.add(item.tex);
    }
    if (levelData.decor.props) {
      for (const item of levelData.decor.props.lamps || []) {
        if (item.tex) propSet.add(item.tex);
      }
      for (const item of levelData.decor.props.sprites || []) {
        if (item.tex) propSet.add(item.tex);
      }
    }
  }

  const jobs = [];
  const textures = {};

  const enqueue = (key, url, resolution, repeat) => {
    jobs.push(
      loadImageElement(url).then((img) => {
        textures[key] = createTextureFromImage(img, resolution, repeat);
      })
    );
  };

  for (const key of ASSET_MANIFEST.bgPng) {
    enqueue(key, `assets/bg/${key}.png`, 4, true);
  }
  for (const key of ASSET_MANIFEST.bgJpg) {
    enqueue(key, `assets/bg/${key}.jpg`, 1, true);
  }
  for (const key of ASSET_MANIFEST.sprites) {
    enqueue(key, `assets/sprites/${key}.png`, 4, false);
  }
  for (const key of ASSET_MANIFEST.fx) {
    enqueue(key, `assets/fx/${key}.png`, 4, false);
  }
  for (const key of ASSET_MANIFEST.tiles) {
    enqueue(key, `assets/tiles/${key}.png`, 4, true);
  }
  for (const key of propSet) {
    enqueue(key, `assets/props/${key}.png`, 4, false);
  }

  await Promise.all(jobs);

  // AS-04 横向等宽分帧
  const frames = {};
  for (const [key, count] of Object.entries(SPRITE_FRAME_COUNTS)) {
    const tex = textures[key];
    if (!tex) continue;
    const base = tex.baseTexture;
    const fw = Math.floor(tex.width / count);
    const fh = tex.height;
    const arr = [];
    for (let i = 0; i < count; i++) {
      arr.push(new PIXI.Texture(base, new PIXI.Rectangle(i * fw, 0, fw, fh)));
    }
    frames[key] = arr;
  }

  return { levelData, textures, frames };
}
