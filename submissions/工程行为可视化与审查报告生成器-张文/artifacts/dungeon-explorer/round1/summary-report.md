# Run Summary — run-round1-20261212-134235

- 状态：COMPLETED
- 生成时间：2026-12-12T14:05:15.788145+00:00

## 概览（Overview）

| 类别 | 新增 | 修改 | 删除 |
| --- | --- | --- | --- |
| 文件 | 15 | 0 | 0 |
| 类 | 1 | 0 | 0 |
| 方法 | 121 | 0 | 0 |

## 受影响模块（Modules）

| 模块 | 文件 +/~/- | 类 +/~/- | 方法 +/~/- | 变更数 |
| --- | --- | --- | --- | --- |
| (root) | +6/~0/-0 | +0/~0/-0 | +0/~0/-0 | 6 |
| assets | +4/~0/-0 | +0/~0/-0 | +0/~0/-0 | 4 |
| css | +1/~0/-0 | +0/~0/-0 | +0/~0/-0 | 1 |
| js | +3/~0/-0 | +1/~0/-0 | +119/~0/-0 | 3 |
| tests | +1/~0/-0 | +0/~0/-0 | +2/~0/-0 | 1 |

## 关键变更（Key Changes，共 137 条）

- [+] `FILE` `css/style.css` style.css
- [+] `FILE` `index.html` index.html
- [+] `FILE` `assets/fonts/manrope-latin.woff2` manrope-latin.woff2
- [+] `FILE` `tests/maze.test.js` maze.test.js
- [+] `FUNCTION` `tests/maze.test.js` floorSet
- [+] `FUNCTION` `tests/maze.test.js` key
- [+] `FILE` `assets/fonts/cinzel-latin.woff2` cinzel-latin.woff2
- [+] `FILE` `server.js` server.js
- [+] `FILE` `assets/fonts/OFL-Manrope.txt` OFL-Manrope.txt
- [+] `FILE` `LICENSE` LICENSE
- [+] `FILE` `js/game.js` game.js
- [+] `FUNCTION` `js/game.js` activeDirection
- [+] `FUNCTION` `js/game.js` addLog
- [+] `FUNCTION` `js/game.js` announce
- [+] `FUNCTION` `js/game.js` buildDust
- [+] `FUNCTION` `js/game.js` buildFloor
- [+] `FUNCTION` `js/game.js` buildVitals
- [+] `FUNCTION` `js/game.js` cellKey
- [+] `FUNCTION` `js/game.js` cellToScreen
- [+] `FUNCTION` `js/game.js` clamp
- [+] `FUNCTION` `js/game.js` clearHeld
- [+] `FUNCTION` `js/game.js` clearTimers
- [+] `FUNCTION` `js/game.js` closeHelp
- [+] `FUNCTION` `js/game.js` completeFloor
- [+] `FUNCTION` `js/game.js` computeLayout
- [+] `FUNCTION` `js/game.js` die
- [+] `FUNCTION` `js/game.js` directionFromKey
- [+] `FUNCTION` `js/game.js` drawBones
- [+] `FUNCTION` `js/game.js` drawDecor
- [+] `FUNCTION` `js/game.js` drawDust
- [+] `FUNCTION` `js/game.js` drawExit
- [+] `FUNCTION` `js/game.js` drawFloorTile
- [+] `FUNCTION` `js/game.js` drawGhostArchitecture
- [+] `FUNCTION` `js/game.js` drawGold
- [+] `FUNCTION` `js/game.js` drawLighting
- [+] `FUNCTION` `js/game.js` drawMinimap
- [+] `FUNCTION` `js/game.js` drawMushrooms
- [+] `FUNCTION` `js/game.js` drawParticles
- [+] `FUNCTION` `js/game.js` drawParticlesDust
- [+] `FUNCTION` `js/game.js` drawPlayer
- [+] `FUNCTION` `js/game.js` drawPostGlow
- [+] `FUNCTION` `js/game.js` drawPotion
- [+] `FUNCTION` `js/game.js` drawScene
- [+] `FUNCTION` `js/game.js` drawShard
- [+] `FUNCTION` `js/game.js` drawStartSigil
- [+] `FUNCTION` `js/game.js` drawTorchBase
- [+] `FUNCTION` `js/game.js` drawTorchFlame
- [+] `FUNCTION` `js/game.js` drawTrap
- [+] `FUNCTION` `js/game.js` drawVignette
- [+] `FUNCTION` `js/game.js` drawWallTile
- [+] `FUNCTION` `js/game.js` emitPortalParticles
- [+] `FUNCTION` `js/game.js` enterFloor
- [+] `FUNCTION` `js/game.js` finishRun
- [+] `FUNCTION` `js/game.js` formatScore
- [+] `FUNCTION` `js/game.js` formatTime
- [+] `FUNCTION` `js/game.js` frame
- [+] `FUNCTION` `js/game.js` goToMenu
- [+] `FUNCTION` `js/game.js` handleKeyDown
- [+] `FUNCTION` `js/game.js` handleKeyUp
- [+] `FUNCTION` `js/game.js` hasLineOfSight
- [+] `FUNCTION` `js/game.js` hash2
- [+] `FUNCTION` `js/game.js` hideBanner
- [+] `FUNCTION` `js/game.js` hideOverlay
- [+] `FUNCTION` `js/game.js` hideToast
- [+] `FUNCTION` `js/game.js` iconMarkup
- [+] `FUNCTION` `js/game.js` initMenuScene
- [+] `FUNCTION` `js/game.js` installDebugApi
- [+] `FUNCTION` `js/game.js` isInteractiveElement
- [+] `FUNCTION` `js/game.js` makeGrid
- [+] `FUNCTION` `js/game.js` makeRunSeed
- [+] `FUNCTION` `js/game.js` makeSvgIcon
- [+] `FUNCTION` `js/game.js` openHelp
- [+] `FUNCTION` `js/game.js` pauseGame
- [+] `FUNCTION` `js/game.js` performAction
- [+] `FUNCTION` `js/game.js` pressDirection
- [+] `FUNCTION` `js/game.js` punch
- [+] `FUNCTION` `js/game.js` readBest
- [+] `FUNCTION` `js/game.js` releaseDirection
- [+] `FUNCTION` `js/game.js` renderFrame
- [+] `FUNCTION` `js/game.js` renderLog
- [+] `FUNCTION` `js/game.js` resetRunStats
- [+] `FUNCTION` `js/game.js` resizeCanvas
- [+] `FUNCTION` `js/game.js` resolveCell
- [+] `FUNCTION` `js/game.js` resumeGame
- [+] `FUNCTION` `js/game.js` revealAround
- [+] `FUNCTION` `js/game.js` runCodeFor
- [+] `FUNCTION` `js/game.js` schedule
- [+] `FUNCTION` `js/game.js` seedLabel
- [+] `FUNCTION` `js/game.js` setupEnvironment
- [+] `FUNCTION` `js/game.js` setupInput
- [+] `FUNCTION` `js/game.js` setupOverlay
- [+] `FUNCTION` `js/game.js` showBanner
- [+] `FUNCTION` `js/game.js` showEndOverlay
- [+] `FUNCTION` `js/game.js` showHelpOverlay
- [+] `FUNCTION` `js/game.js` showOverlay
- [+] `FUNCTION` `js/game.js` showPauseOverlay
- [+] `FUNCTION` `js/game.js` showStartOverlay
- [+] `FUNCTION` `js/game.js` showToast
- [+] `FUNCTION` `js/game.js` spawnBurst
- [+] `FUNCTION` `js/game.js` spawnDust
- [+] `FUNCTION` `js/game.js` startOverlayMarkup
- [+] `FUNCTION` `js/game.js` startRun
- [+] `FUNCTION` `js/game.js` syncMinimapSize
- [+] `FUNCTION` `js/game.js` toggleSound
- [+] `FUNCTION` `js/game.js` tryMove
- [+] `FUNCTION` `js/game.js` update
- [+] `FUNCTION` `js/game.js` updateBestUI
- [+] `FUNCTION` `js/game.js` updateBoardStatus
- [+] `FUNCTION` `js/game.js` updateControls
- [+] `FUNCTION` `js/game.js` updateHUD
- [+] `FUNCTION` `js/game.js` updateParticles
- [+] `FUNCTION` `js/game.js` updateSoundUI
- [+] `FUNCTION` `js/game.js` updateTimeHud
- [+] `FUNCTION` `js/game.js` worldToScreen
- [+] `FUNCTION` `js/game.js` writeBest
- [+] `FILE` `README.md` README.md
- [+] `FILE` `js/audio.js` audio.js
- [+] `CLASS` `js/audio.js` DungeonAudio
- [+] `FILE` `.gitignore` .gitignore
- [+] `FILE` `assets/fonts/OFL-Cinzel.txt` OFL-Cinzel.txt
- [+] `FILE` `js/maze.js` maze.js
- [+] `FUNCTION` `js/maze.js` carveMaze
- [+] `FUNCTION` `js/maze.js` collectFloors
- [+] `FUNCTION` `js/maze.js` computeDistances
- [+] `FUNCTION` `js/maze.js` generate
- [+] `FUNCTION` `js/maze.js` inBounds
- [+] `FUNCTION` `js/maze.js` isFloor
- [+] `FUNCTION` `js/maze.js` keyOf
- [+] `FUNCTION` `js/maze.js` makeGrid
- [+] `FUNCTION` `js/maze.js` makeRng
- [+] `FUNCTION` `js/maze.js` random
- [+] `FUNCTION` `js/maze.js` selectSpaced
- [+] `FUNCTION` `js/maze.js` selectTorches
- [+] `FUNCTION` `js/maze.js` selectTraps
- [+] `FUNCTION` `js/maze.js` shuffle
- [+] `FUNCTION` `js/maze.js` shuffleInPlace
- [+] `FILE` `package.json` package.json

## 关联风险（Risk References，共 0 条）

