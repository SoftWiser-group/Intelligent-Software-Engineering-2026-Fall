# Run Summary — run-round3-20261213-104133

- 状态：COMPLETED
- 生成时间：2026-12-13T10:53:54.892194+00:00

## 概览（Overview）

| 类别 | 新增 | 修改 | 删除 |
| --- | --- | --- | --- |
| 文件 | 6 | 11 | 0 |
| 类 | 1 | 0 | 0 |
| 方法 | 75 | 0 | 0 |

## 受影响模块（Modules）

| 模块 | 文件 +/~/- | 类 +/~/- | 方法 +/~/- | 变更数 |
| --- | --- | --- | --- | --- |
| (root) | +0/~5/-0 | +0/~0/-0 | +11/~0/-0 | 5 |
| css | +0/~1/-0 | +0/~0/-0 | +0/~0/-0 | 1 |
| js | +1/~4/-0 | +0/~0/-0 | +28/~0/-0 | 5 |
| server | +1/~0/-0 | +1/~0/-0 | +28/~0/-0 | 1 |
| tests | +4/~1/-0 | +0/~0/-0 | +8/~0/-0 | 5 |

## 关键变更（Key Changes，共 93 条）

- [~] `FILE` `js/progress.js` progress.js
- [+] `FILE` `tests/api.test.js` api.test.js
- [+] `FUNCTION` `tests/api.test.js` identity
- [+] `FUNCTION` `tests/api.test.js` json
- [+] `FUNCTION` `tests/api.test.js` startServer
- [~] `FILE` `server.js` server.js
- [+] `FUNCTION` `server.js` createServer
- [+] `FUNCTION` `server.js` fail
- [+] `FUNCTION` `server.js` handleApi
- [+] `FUNCTION` `server.js` isPublicPath
- [+] `FUNCTION` `server.js` methodNotAllowed
- [+] `FUNCTION` `server.js` queryOptions
- [+] `FUNCTION` `server.js` readJsonBody
- [+] `FUNCTION` `server.js` securityHeaders
- [+] `FUNCTION` `server.js` sendJson
- [+] `FUNCTION` `server.js` sendText
- [+] `FUNCTION` `server.js` serveStatic
- [~] `FILE` `js/entities.js` entities.js
- [+] `FUNCTION` `js/entities.js` attackTarget
- [+] `FUNCTION` `js/entities.js` extinguish
- [+] `FUNCTION` `js/entities.js` isActive
- [+] `FUNCTION` `js/entities.js` resolveAttack
- [~] `FILE` `js/game.js` game.js
- [+] `FUNCTION` `js/game.js` archiveChip
- [+] `FUNCTION` `js/game.js` ensureProfile
- [+] `FUNCTION` `js/game.js` escapeHtml
- [+] `FUNCTION` `js/game.js` fallbackIdentity
- [+] `FUNCTION` `js/game.js` formatRecordStamp
- [+] `FUNCTION` `js/game.js` loadProfile
- [+] `FUNCTION` `js/game.js` performAttack
- [+] `FUNCTION` `js/game.js` persistProfile
- [+] `FUNCTION` `js/game.js` probeArchive
- [+] `FUNCTION` `js/game.js` refreshArchivePanels
- [+] `FUNCTION` `js/game.js` renderArchiveSummary
- [+] `FUNCTION` `js/game.js` renderLeaderboard
- [+] `FUNCTION` `js/game.js` renderRecentRuns
- [+] `FUNCTION` `js/game.js` saveProfileName
- [+] `FUNCTION` `js/game.js` setArchiveNote
- [+] `FUNCTION` `js/game.js` setEndSync
- [+] `FUNCTION` `js/game.js` syncRunToServer
- [+] `FUNCTION` `js/game.js` updateArchiveStatus
- [~] `FILE` `index.html` index.html
- [+] `FILE` `tests/api-client.test.js` api-client.test.js
- [+] `FUNCTION` `tests/api-client.test.js` fakeResponse
- [~] `FILE` `tests/progress.test.js` progress.test.js
- [~] `FILE` `.gitignore` .gitignore
- [~] `FILE` `js/audio.js` audio.js
- [+] `FILE` `js/api.js` api.js
- [+] `FUNCTION` `js/api.js` createClient
- [+] `FUNCTION` `js/api.js` generateIdentity
- [+] `FUNCTION` `js/api.js` makeError
- [+] `FUNCTION` `js/api.js` randomHex
- [+] `FUNCTION` `js/api.js` request
- [+] `FUNCTION` `js/api.js` sanitizeName
- [+] `FILE` `tests/records-db.test.js` records-db.test.js
- [+] `FUNCTION` `tests/records-db.test.js` identity
- [+] `FUNCTION` `tests/records-db.test.js` run
- [+] `FUNCTION` `tests/records-db.test.js` tempDb
- [+] `FILE` `tests/combat.test.js` combat.test.js
- [+] `FUNCTION` `tests/combat.test.js` gridFrom
- [~] `FILE` `css/style.css` style.css
- [~] `FILE` `README.md` README.md
- [+] `FILE` `server/records-db.js` records-db.js
- [+] `CLASS` `server/records-db.js` RecordStoreError
- [+] `FUNCTION` `server/records-db.js` clampNumber
- [+] `FUNCTION` `server/records-db.js` compareScore
- [+] `FUNCTION` `server/records-db.js` compareTime
- [+] `FUNCTION` `server/records-db.js` createRecordStore
- [+] `FUNCTION` `server/records-db.js` emptyDatabase
- [+] `FUNCTION` `server/records-db.js` emptyPlayer
- [+] `FUNCTION` `server/records-db.js` ensureLoaded
- [+] `FUNCTION` `server/records-db.js` getPlayer
- [+] `FUNCTION` `server/records-db.js` hashToken
- [+] `FUNCTION` `server/records-db.js` isValidPlayerId
- [+] `FUNCTION` `server/records-db.js` leaderboard
- [+] `FUNCTION` `server/records-db.js` load
- [+] `FUNCTION` `server/records-db.js` now
- [+] `FUNCTION` `server/records-db.js` persist
- [+] `FUNCTION` `server/records-db.js` profile
- [+] `FUNCTION` `server/records-db.js` publicPlayer
- [+] `FUNCTION` `server/records-db.js` rankOf
- [+] `FUNCTION` `server/records-db.js` requirePlayer
- [+] `FUNCTION` `server/records-db.js` safeToken
- [+] `FUNCTION` `server/records-db.js` sanitizeDatabase
- [+] `FUNCTION` `server/records-db.js` sanitizeName
- [+] `FUNCTION` `server/records-db.js` sanitizePlayer
- [+] `FUNCTION` `server/records-db.js` sanitizeRun
- [+] `FUNCTION` `server/records-db.js` snapshot
- [+] `FUNCTION` `server/records-db.js` stats
- [+] `FUNCTION` `server/records-db.js` submitRun
- [+] `FUNCTION` `server/records-db.js` toCount
- [+] `FUNCTION` `server/records-db.js` upsertProfile
- [~] `FILE` `package.json` package.json

## 关联风险（Risk References，共 0 条）

