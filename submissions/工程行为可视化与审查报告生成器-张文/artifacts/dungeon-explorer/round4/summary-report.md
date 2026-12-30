# Run Summary — run-round4-20261214-093317

- 状态：COMPLETED
- 生成时间：2026-12-14T09:44:08.939404+00:00

## 概览（Overview）

| 类别 | 新增 | 修改 | 删除 |
| --- | --- | --- | --- |
| 文件 | 4 | 14 | 0 |
| 类 | 0 | 0 | 0 |
| 方法 | 80 | 10 | 34 |

## 受影响模块（Modules）

| 模块 | 文件 +/~/- | 类 +/~/- | 方法 +/~/- | 变更数 |
| --- | --- | --- | --- | --- |
| (root) | +0/~3/-0 | +0/~0/-0 | +0/~0/-0 | 3 |
| css | +0/~1/-0 | +0/~0/-0 | +0/~0/-0 | 1 |
| data | +0/~1/-0 | +0/~0/-0 | +0/~0/-0 | 1 |
| js | +2/~5/-0 | +0/~0/-0 | +77/~10/-34 | 7 |
| server | +0/~1/-0 | +0/~0/-0 | +0/~0/-0 | 1 |
| tests | +2/~3/-0 | +0/~0/-0 | +3/~0/-0 | 5 |

## 关键变更（Key Changes，共 142 条）

- [+] `FILE` `tests/monsters.test.js` monsters.test.js
- [+] `FUNCTION` `tests/monsters.test.js` gridFrom
- [+] `FUNCTION` `tests/monsters.test.js` safeOf
- [~] `FILE` `README.md` README.md
- [~] `FILE` `css/style.css` style.css
- [~] `FILE` `tests/maze.test.js` maze.test.js
- [~] `FILE` `server/records-db.js` records-db.js
- [+] `FILE` `tests/weapons.test.js` weapons.test.js
- [+] `FUNCTION` `tests/weapons.test.js` gridFrom
- [~] `FILE` `js/progress.js` progress.js
- [~] `FILE` `js/entities.js` entities.js
- [+] `FUNCTION` `js/entities.js` applyHit
- [+] `FUNCTION` `js/entities.js` createBat
- [+] `FUNCTION` `js/entities.js` createMonster
- [+] `FUNCTION` `js/entities.js` createSentry
- [+] `FUNCTION` `js/entities.js` freeLairCell
- [+] `FUNCTION` `js/entities.js` hitResult
- [+] `FUNCTION` `js/entities.js` monsterAt
- [+] `FUNCTION` `js/entities.js` moveMonster
- [+] `FUNCTION` `js/entities.js` profileFor
- [+] `FUNCTION` `js/entities.js` stepBat
- [+] `FUNCTION` `js/entities.js` stepHunter
- [+] `FUNCTION` `js/entities.js` stepMonsters
- [-] `FUNCTION` `js/entities.js` wispAt
- [~] `FUNCTION` `js/entities.js` banish
- [~] `FUNCTION` `js/entities.js` createWisp
- [~] `FUNCTION` `js/entities.js` extinguish
- [~] `FUNCTION` `js/entities.js` isActive
- [~] `FUNCTION` `js/entities.js` isDormant
- [~] `FUNCTION` `js/entities.js` resolveAttack
- [~] `FUNCTION` `js/entities.js` stepWisps
- [~] `FUNCTION` `js/entities.js` wanderStep
- [~] `FILE` `data/dungeon-records.json` dungeon-records.json
- [+] `FILE` `js/weapons.js` weapons.js
- [+] `FUNCTION` `js/weapons.js` chargesText
- [+] `FUNCTION` `js/weapons.js` createWeaponState
- [+] `FUNCTION` `js/weapons.js` equipWeapon
- [+] `FUNCTION` `js/weapons.js` facingVector
- [+] `FUNCTION` `js/weapons.js` getAttackArea
- [+] `FUNCTION` `js/weapons.js` getAttackCells
- [+] `FUNCTION` `js/weapons.js` getWeapon
- [+] `FUNCTION` `js/weapons.js` isFloor
- [+] `FUNCTION` `js/weapons.js` isWeaponId
- [+] `FUNCTION` `js/weapons.js` pickWeaponId
- [+] `FUNCTION` `js/weapons.js` spendCharge
- [~] `FILE` `js/game.js` game.js
- [+] `FUNCTION` `js/game.js` advanceMonsters
- [+] `FUNCTION` `js/game.js` allMonsters
- [+] `FUNCTION` `js/game.js` banishToLair
- [+] `FUNCTION` `js/game.js` checkExitAt
- [+] `FUNCTION` `js/game.js` collectGoldAt
- [+] `FUNCTION` `js/game.js` collectPotionAt
- [+] `FUNCTION` `js/game.js` collectShardAt
- [+] `FUNCTION` `js/game.js` collectWeaponAt
- [+] `FUNCTION` `js/game.js` monsterMeta
- [+] `FUNCTION` `js/game.js` monsterStrike
- [+] `FUNCTION` `js/game.js` resolveBladeHits
- [+] `FUNCTION` `js/game.js` setIconUse
- [+] `FUNCTION` `js/game.js` spawnMonsterMote
- [+] `FUNCTION` `js/game.js` triggerTrapAt
- [+] `FUNCTION` `js/game.js` updateMonsterThreat
- [-] `FUNCTION` `js/game.js` advanceWisps
- [-] `FUNCTION` `js/game.js` cellToScreen
- [-] `FUNCTION` `js/game.js` drawBones
- [-] `FUNCTION` `js/game.js` drawDecor
- [-] `FUNCTION` `js/game.js` drawDust
- [-] `FUNCTION` `js/game.js` drawExit
- [-] `FUNCTION` `js/game.js` drawFloorTile
- [-] `FUNCTION` `js/game.js` drawGhostArchitecture
- [-] `FUNCTION` `js/game.js` drawGold
- [-] `FUNCTION` `js/game.js` drawLighting
- [-] `FUNCTION` `js/game.js` drawMinimap
- [-] `FUNCTION` `js/game.js` drawMushrooms
- [-] `FUNCTION` `js/game.js` drawParticles
- [-] `FUNCTION` `js/game.js` drawParticlesDust
- [-] `FUNCTION` `js/game.js` drawPlayer
- [-] `FUNCTION` `js/game.js` drawPostGlow
- [-] `FUNCTION` `js/game.js` drawPotion
- [-] `FUNCTION` `js/game.js` drawScene
- [-] `FUNCTION` `js/game.js` drawShard
- [-] `FUNCTION` `js/game.js` drawStartSigil
- [-] `FUNCTION` `js/game.js` drawTorchBase
- [-] `FUNCTION` `js/game.js` drawTorchFlame
- [-] `FUNCTION` `js/game.js` drawTrap
- [-] `FUNCTION` `js/game.js` drawVignette
- [-] `FUNCTION` `js/game.js` drawWallTile
- [-] `FUNCTION` `js/game.js` drawWisp
- [-] `FUNCTION` `js/game.js` punch
- [-] `FUNCTION` `js/game.js` renderFrame
- [-] `FUNCTION` `js/game.js` spawnWispMote
- [-] `FUNCTION` `js/game.js` updateWispThreat
- [-] `FUNCTION` `js/game.js` wispStrike
- [-] `FUNCTION` `js/game.js` worldToScreen
- [~] `FUNCTION` `js/game.js` pauseGame
- [~] `FUNCTION` `js/game.js` resolveCell
- [~] `FILE` `js/audio.js` audio.js
- [~] `FILE` `index.html` index.html
- [~] `FILE` `tests/records-db.test.js` records-db.test.js
- [~] `FILE` `js/maze.js` maze.js
- [+] `FUNCTION` `js/maze.js` selectLairs
- [+] `FUNCTION` `js/maze.js` selectWeaponPickups
- [-] `FUNCTION` `js/maze.js` selectWisps
- [~] `FILE` `tests/progress.test.js` progress.test.js
- [~] `FILE` `package.json` package.json
- [+] `FILE` `js/renderer.js` renderer.js
- [+] `FUNCTION` `js/renderer.js` allMonsters
- [+] `FUNCTION` `js/renderer.js` cellToScreen
- [+] `FUNCTION` `js/renderer.js` createRenderer
- [+] `FUNCTION` `js/renderer.js` drawBat
- [+] `FUNCTION` `js/renderer.js` drawBones
- [+] `FUNCTION` `js/renderer.js` drawDecor
- [+] `FUNCTION` `js/renderer.js` drawDust
- [+] `FUNCTION` `js/renderer.js` drawExit
- [+] `FUNCTION` `js/renderer.js` drawFloorTile
- [+] `FUNCTION` `js/renderer.js` drawGhostArchitecture
- [+] `FUNCTION` `js/renderer.js` drawGold
- [+] `FUNCTION` `js/renderer.js` drawLighting
- [+] `FUNCTION` `js/renderer.js` drawMinimap
- [+] `FUNCTION` `js/renderer.js` drawMonster
- [+] `FUNCTION` `js/renderer.js` drawMushrooms
- [+] `FUNCTION` `js/renderer.js` drawParticles
- [+] `FUNCTION` `js/renderer.js` drawParticlesDust
- [+] `FUNCTION` `js/renderer.js` drawPlayer
- [+] `FUNCTION` `js/renderer.js` drawPostGlow
- [+] `FUNCTION` `js/renderer.js` drawPotion
- [+] `FUNCTION` `js/renderer.js` drawScene
- [+] `FUNCTION` `js/renderer.js` drawSentry
- [+] `FUNCTION` `js/renderer.js` drawShard
- [+] `FUNCTION` `js/renderer.js` drawStartSigil
- [+] `FUNCTION` `js/renderer.js` drawTorchBase
- [+] `FUNCTION` `js/renderer.js` drawTorchFlame
- [+] `FUNCTION` `js/renderer.js` drawTrap
- [+] `FUNCTION` `js/renderer.js` drawVignette
- [+] `FUNCTION` `js/renderer.js` drawWallTile
- [+] `FUNCTION` `js/renderer.js` drawWeaponPickup
- [+] `FUNCTION` `js/renderer.js` drawWisp
- [+] `FUNCTION` `js/renderer.js` isMonsterAwake
- [+] `FUNCTION` `js/renderer.js` monsterGlowRgb
- [+] `FUNCTION` `js/renderer.js` punch
- [+] `FUNCTION` `js/renderer.js` renderFrame
- [+] `FUNCTION` `js/renderer.js` visibleMonsters
- [+] `FUNCTION` `js/renderer.js` worldToScreen

## 关联风险（Risk References，共 2 条）

- risk:run-round4-20261214-093317:high_impact:chg:run-round4-20261214-093317:49c145240cf04770
- risk:run-round4-20261214-093317:high_impact:chg:run-round4-20261214-093317:5cd1b7d6c9028fb2
