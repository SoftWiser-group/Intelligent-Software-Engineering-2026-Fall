# Engineering Review Report

> **PROJECT** · 迷宫寻宝 Dungeon Explorer
> **Review** · run-round1-20261212-134235 · 2026-12-29

---

## 01 · Overview

| 指标 | 值 |
|---|---|
| 修改文件 | 15 |
| 修改实体 | 122 |
| 行为事件 | 884 |
| 风险记录 | 0 |
| 检测发现 | 1 |

## 02 · Project Architecture

### 文件级 AST 详情

> 每个源文件的结构 AST（程序确定性解析，不含 LLM 推断）。

- **js/audio.js**（javascript · 新增 · 264 节点）
    - `function` (root) @L5-588
      - `variable` STORAGE_KEY @L8
      - `class` DungeonAudio @L10-585
        - `method` constructor @L11-22
          - `call` _readMuted @L21
        - `method` _readMuted @L24-30
          - `try` @L25-27
            - `return` @L26
          - `catch` @L27-29
            - `return` @L28
        - `method` _storeMuted(muted) @L32-38
          - `try` @L33-35
            - `call` setItem @L34
          - `catch` @L35-37
        - `method` setMuted(muted) @L40-51
          - `call` Boolean @L41
          - `call` _storeMuted @L42
          - `if` @L43
          - `variable` now @L44
          - `call` cancelScheduledValues @L45
          - `call` setTargetAtTime @L46
          - `if` @L47-50
            - `if` @L48
            - `call` _ensureAmbient @L49
        - `method` unlock @L53-58
          - `if` @L54
          - `if` @L55
          - `if` @L56
          - `call` _ensureAmbient @L57
        - `method` _build @L60-98
          - `variable` AudioContext @L61
          - `if` @L62
          - `try` @L64-66
            - `call` new AudioContext @L65
          - `catch` @L66-69
            - `return` @L68
          - `variable` ctx @L71
          - `call` createDynamicsCompressor @L72
          - `call` createGain @L79
          - `call` connect @L81
          - `call` connect @L82
          - `call` createGain @L84
          - `call` connect @L86
          - `call` createConvolver @L89
          - `call` _createImpulse @L90
          - `variable` reverbGain @L91
          - `call` connect @L93
          - `call` connect @L94
          - `call` connect @L95
          - `call` _createNoiseBuffer @L97
        - `method` _createNoiseBuffer(seconds) @L100-109
          - `variable` ctx @L101
          - `variable` length @L102
          - `variable` buffer @L103
          - `variable` data @L104
          - `for` @L105-107
            - `call` random @L106
          - `return` @L108
        - `method` _createImpulse(seconds decay) @L111-123
          - `variable` ctx @L112
          - `variable` length @L113
          - `variable` impulse @L114
          - `for` @L115-121
            - `variable` data @L116
            - `for` @L117-120
              - …（2 个下级节点）
          - `return` @L122
        - `method` _ensureAmbient @L125-191
          - `if` @L126
          - `variable` ctx @L128
          - `variable` now @L129
          - `variable` ambient @L130
          - `call` setValueAtTime @L131
          - `call` exponentialRampToValueAtTime @L132
          - `call` connect @L133
          - `variable` droneFrequencies @L136
          - `call` forEach @L142-166
          - `variable` wind @L169
          - `variable` windFilter @L170
          - `variable` windGain @L171
          - `call` connect @L178
          - `call` connect @L179
          - `call` connect @L180
          - `call` start @L181
          - `variable` swell @L183
          - `variable` swellGain @L184
          - `call` connect @L188
          - `call` connect @L189
          - `call` start @L190
        - `method` _tone(frequency duration options) @L193-221
          - `if` @L194
          - `variable` opts @L195
          - `variable` ctx @L196
          - `variable` now @L197
          - `variable` attack @L198
          - `variable` volume @L199
          - `variable` type @L200
          - `variable` osc @L202
          - `variable` gain @L203
          - `variable` filter @L204
          - `call` setValueAtTime @L206
          - `if` @L207-209
            - `call` exponentialRampToValueAtTime @L208
          - `call` setValueAtTime @L211
          - `call` setValueAtTime @L213
          - `call` exponentialRampToValueAtTime @L214
          - `call` exponentialRampToValueAtTime @L215
          - `call` connect @L216
          - `call` connect @L217
          - `call` connect @L218
          - `call` start @L219
          - `call` stop @L220
        - `method` _noise(duration options) @L223-246
          - `if` @L224
          - `variable` opts @L225
          - `variable` ctx @L226
          - `variable` now @L227
          - `variable` source @L228
          - `variable` filter @L229
          - `variable` gain @L230
          - `call` setValueAtTime @L233
          - `if` @L234-236
            - `call` exponentialRampToValueAtTime @L235
          - `call` setValueAtTime @L238
          - `call` exponentialRampToValueAtTime @L239
          - `call` exponentialRampToValueAtTime @L240
          - `call` connect @L241
          - `call` connect @L242
          - `call` connect @L243
          - `call` start @L244
          - `call` stop @L245
        - `method` click @L248-250
          - `call` _tone @L249
        - `method` step @L252-259
          - `if` @L253
          - `variable` now @L254
          - `if` @L255
          - `call` _noise @L257
          - `call` _tone @L258
        - `method` bump @L261-264
          - `call` _noise @L262
          - `call` _tone @L263
        - `method` gold @L266-270
          - `variable` now @L267
          - `call` _tone @L268
          - `call` _tone @L269
        - `method` shard @L272-284
          - `if` @L273
          - `variable` now @L274
          - `call` forEach @L275-282
          - `call` _noise @L283
        - `method` shardsComplete @L286-298
          - `if` @L287
          - `variable` now @L288
          - `call` forEach @L289-296
          - `call` _tone @L297
        - `method` potion @L300-306
          - `if` @L301
          - `variable` now @L302
          - `call` forEach @L303-305
        - `method` trap @L308-314
          - `if` @L309
          - `variable` now @L310
          - `call` _noise @L311
          - `call` _tone @L312
          - `call` _tone @L313
        - `method` blade(weaponId) @L316-343
          - `if` @L317
          - `variable` now @L318
          - `variable` profiles @L321-326
          - `variable` profile @L327
          - `call` _noise @L328-335
          - `call` _tone @L336-342
        - `method` weaponPickup @L345-357
          - `if` @L346
          - `variable` now @L347
          - `call` forEach @L348-355
          - `call` _noise @L356
        - `method` weaponBreak @L359-377
          - `if` @L360
          - `variable` now @L361
          - `call` _noise @L362-369
          - `call` _tone @L370-376
        - `method` sentryAlert @L379-391
          - `if` @L380
          - `variable` now @L381
          - `call` _noise @L382
          - `call` _tone @L383-389
          - `call` _tone @L390
        - `method` sentryCrack @L393-405
          - `if` @L394
          - `variable` now @L395
          - `call` _noise @L396-403
          - `call` _tone @L404
        - `method` sentryStrike @L407-412
          - `if` @L408
          - `variable` now @L409
          - `call` _noise @L410
          - `call` _tone @L411
        - `method` batAlert @L414-426
          - `if` @L415
          - `variable` now @L416
          - `call` forEach @L417-425
        - `method` batStrike @L428-440
          - `if` @L429
          - `variable` now @L430
          - `call` _noise @L431-438
          - `call` _tone @L439
        - `method` wispSlain @L442-461
          - `if` @L443
          - `variable` now @L444
          - `call` _noise @L445-451
          - `call` forEach @L452-460
        - `method` wispWhisper @L463-481
          - `if` @L464
          - `variable` now @L465
          - `call` _noise @L466-473
          - `call` _tone @L474-480
        - `method` wispAlert @L483-489
          - `if` @L484
          - `variable` now @L485
          - `call` _tone @L486
          - `call` _tone @L487
          - `call` _noise @L488
        - `method` wispStrike @L491-497
          - `if` @L492
          - `variable` now @L493
          - `call` _noise @L494
          - `call` _tone @L495
          - `call` _tone @L496
        - `method` wispBanish @L499-512
          - `if` @L500
          - `variable` now @L501
          - `call` forEach @L502-510
          - `call` _noise @L511
        - `method` achievement @L514-527
          - `if` @L515
          - `variable` now @L516
          - `call` forEach @L517-525
          - `call` _noise @L526
        - `method` portal @L529-541
          - `if` @L530
          - `variable` now @L531
          - `call` forEach @L532-539
          - `call` _noise @L540
        - `method` floorClear @L543-554
          - `if` @L544
          - `variable` now @L545
          - `call` forEach @L546-552
          - `call` _noise @L553
        - `method` death @L556-562
          - `if` @L557
          - `variable` now @L558
          - `call` _tone @L559
          - `call` _tone @L560
          - `call` _noise @L561
        - `method` victory @L564-584
          - `if` @L565
          - `variable` now @L566
          - `variable` chords @L567
          - `call` forEach @L573-582
          - `call` _noise @L583
- **js/game.js**（javascript · 新增 · 1141 节点）
    - `function` @L7-3332
      - `variable` mazeApi @L10
      - `variable` entitiesApi @L11
      - `variable` progressApi @L12
      - `variable` weaponsApi @L13
      - `variable` rendererApi @L14
      - `variable` apiClient @L15
      - `call` createClient @L16
      - `variable` board @L18
      - `if` @L19-22
        - `call` error @L20
        - `return` @L21
      - `if` @L23-25
        - `call` warn @L24
      - `variable` minimap @L27
      - `variable` $ @L29-31
      - `variable` ui @L33-82
      - `variable` BEST_KEY @L84
      - `variable` RECORDS_KEY @L85
      - `variable` PROFILE_KEY @L86
      - `variable` ATTACK_ANIM @L87
      - `variable` MAX_HEALTH @L88
      - `variable` TOTAL_FLOORS @L89
      - `variable` TURN_CADENCE @L90
      - `variable` MOVE_REPEAT_DELAY @L91
      - `variable` WISP_GRACE_SECONDS @L92
      - `variable` REDUCED_MOTION @L93
      - `variable` MOBILE_QUERY @L94
      - `variable` SCORING @L97-120
      - `variable` DIRECTIONS @L122-127
      - `variable` noop @L129
      - `variable` audio @L130
      - `call` DungeonAudio @L131
      - `variable` state @L164-248
      - `variable` view @L250-259
      - `variable` mapView @L261
      - `variable` renderer @L263
      - `call` createRenderer @L264-284
      - `variable` records @L287
      - `variable` best @L288
      - `variable` playerProfile @L289
      - `variable` archive @L290-296
      - `variable` profileRequest @L297
      - `variable` archiveRefreshToken @L298
      - `function` readBest @L304-311
        - `try` @L305-308
          - `variable` value @L306
          - `return` @L307
        - `catch` @L308-310
          - `return` @L309
      - `function` writeBest(value) @L313-319
        - `try` @L314-316
          - `call` setItem @L315
        - `catch` @L316-318
      - `function` loadRecords @L321-346
        - `variable` raw @L322
        - `try` @L323-325
          - `call` parse @L324
        - `catch` @L325-327
        - `variable` clean @L328
        - `call` sanitizeRecords @L329
        - `call` readBest @L332
        - `call` max @L344
        - `return` @L345
      - `function` persistRecords @L348-355
        - `try` @L349-351
          - `call` setItem @L350
        - `catch` @L351-353
        - `if` @L354
      - `function` fallbackIdentity @L357-364
        - `variable` hex @L358-362
        - `return` @L363
      - `function` loadProfile @L366-393
        - `variable` raw @L367
        - `try` @L368-370
          - `call` parse @L369
        - `catch` @L370-372
        - `variable` source @L373
        - `variable` validId @L374
        - `variable` validToken @L375
        - `variable` identity @L376
        - `if` @L377-379
        - `else-if` @L379-381
          - `call` generateIdentity @L380
        - `else` @L381-383
          - `call` fallbackIdentity @L382
        - `variable` fallbackName @L384
        - `variable` name @L385
        - `call` sanitizeName @L386
        - `call` String @L387
        - `variable` profile @L388
        - `if` @L389-391
          - `call` persistProfile @L390
        - `return` @L392
      - `function` persistProfile(profile) @L395-404
        - `try` @L396-401
          - `call` setItem @L397-400
        - `catch` @L401-403
      - `function` updateArchiveStatus(text tone) @L406-411
        - `if` @L407
        - `call` remove @L408
        - `if` @L409
      - `function` archiveChip(text tone) @L413-418
        - `variable` chip @L414
        - `if` @L415
      - `function` probeArchive @L420-442
        - `if` @L421-424
          - `call` updateArchiveStatus @L422
          - `return` @L423
        - `call` updateArchiveStatus @L425
        - `return` @L426
        - `call` stats @L427
        - `call` then @L428-435
        - `catch` @L436-441
      - `function` ensureProfile(force) @L444-470
        - `if` @L445
        - `if` @L446-448
          - `return` @L447
        - `if` @L449
        - `call` saveProfile @L451
        - `call` then @L452-459
        - `catch` @L460-465
        - `finally` @L466-468
        - `return` @L469
      - `function` escapeHtml(value) @L472-784
        - `return` @L473-784
      - `function` setIconUse(use symbol) @L786-792
        - `if` @L787
        - `call` setAttribute @L788
        - `if` @L789-791
          - `call` setAttributeNS @L790
      - `function` announce(message) @L794-796
        - `if` @L795
      - `function` isInteractiveElement(target) @L798-801
        - `if` @L799
        - `return` @L800
      - `function` trapOverlayFocus(event) @L803-827
        - `if` @L804
        - `variable` focusable @L805-807
        - `variable` list @L808-810
        - `if` @L811
        - `variable` first @L812
        - `variable` last @L813
        - `variable` active @L814
        - `if` @L815-821
          - `if` @L816-820
            - `call` preventDefault @L817
            - `call` focus @L818
            - `return` @L819
        - `else-if` @L821-825
          - `call` preventDefault @L822
          - `call` focus @L823
          - `return` @L824
        - `return` @L826
      - `function` updateBestUI @L833-835
        - `if` @L834
      - `function` updateSoundUI @L837-844
        - `if` @L838
        - `variable` muted @L839
        - `call` toggle @L840
        - `call` setAttribute @L841
        - `call` setAttribute @L842
        - `if` @L843
      - `function` toggleSound @L846-852
        - `call` unlock @L847
        - `variable` nextMuted @L848
        - `call` setMuted @L849
        - `if` @L850
        - `call` updateSoundUI @L851
      - `function` buildFloor(floorNumber options) @L858-936
        - `variable` opts @L859
        - `variable` layout @L860
        - `call` makeGrid @L865
        - `call` new Set @L871
        - `call` add @L872
        - `call` add @L873
        - `call` forEach @L874-876
        - `call` forEach @L877-879
        - `call` forEach @L880-882
        - `call` forEach @L883-885
        - `call` forEach @L886-888
        - `call` map @L891-893
        - `call` map @L896-898
        - `call` map @L901-903
        - `call` new Set @L905-909
        - `call` max @L913
        - `call` Boolean @L925
        - `call` clear @L926
        - `call` revealAround @L929
        - `call` computeLayout @L933
        - `call` updateHUD @L934
        - `if` @L935
      - `function` resetRunStats @L938-992
        - `call` createWeaponState @L950
        - `call` clear @L982
        - `call` clearTimeout @L987
        - `if` @L989-991
          - `call` remove @L990
      - `function` initMenuScene @L994-1014
        - `call` clearTimers @L995
        - `call` hideBanner @L996
        - `call` resetRunStats @L997
        - `call` makeRunSeed @L1000
        - `call` runCodeFor @L1001
        - `call` buildFloor @L1002
        - `call` renderLog @L1008
        - `call` updateBestUI @L1009
        - `call` updateHUD @L1010
        - `call` updateControls @L1011
        - `call` showStartOverlay @L1012
        - `call` announce @L1013
      - `function` startRun @L1016-1039
        - `call` unlock @L1017
        - `call` click @L1018
        - `call` clearTimers @L1019
        - `call` hideBanner @L1020
        - `call` hideOverlay @L1021
        - `call` resetRunStats @L1022
        - `call` makeRunSeed @L1025
        - `call` runCodeFor @L1026
        - `call` buildFloor @L1027
        - `call` addLog @L1028
        - `call` addLog @L1029
        - `call` updateHUD @L1030
        - `call` updateControls @L1031
        - `call` showToast @L1034
        - `call` announce @L1035
        - `call` portal @L1036
        - `call` now @L1037
        - `call` ensureProfile @L1038
      - `function` enterFloor(floorNumber) @L1041-1056
        - `variable` healed @L1042
        - `if` @L1043
        - `call` buildFloor @L1046
        - `call` hideBanner @L1047
        - `call` updateHUD @L1048
        - `call` updateControls @L1049
        - `call` addLog @L1050
        - `if` @L1051
        - `call` showToast @L1052
        - `call` announce @L1053
        - `call` portal @L1054
        - `call` checkAchievements @L1055
      - `function` runContext(won) @L1058-1078
        - `return` @L1059-1077
      - `function` announceUnlocks(unlocked) @L1080-1095
        - `call` forEach @L1081-1094
      - `function` checkAchievements @L1097-1106
        - `if` @L1098
        - `variable` result @L1099
        - `if` @L1100
        - `call` persistRecords @L1102
        - `call` updateBestUI @L1103
        - `call` announceUnlocks @L1104
        - `return` @L1105
      - `function` finishRun(won) @L1108-1146
        - `if` @L1109
        - `call` clearHeld @L1110
        - `call` hideBanner @L1111
        - `call` Boolean @L1114
        - `variable` previousBest @L1115
        - `variable` context @L1117
        - `variable` runSeed @L1118
        - `if` @L1120-1127
          - `variable` result @L1121
          - `call` persistRecords @L1124
          - `call` announceUnlocks @L1126
        - `else-if` @L1127-1130
          - `call` writeBest @L1129
        - `call` updateBestUI @L1132
        - `call` updateHUD @L1133
        - `call` updateControls @L1134
        - `if` @L1135-1139
          - `call` addLog @L1136
          - `call` victory @L1137
          - `call` announce @L1138
        - `else` @L1139-1142
          - `call` addLog @L1140
          - `call` announce @L1141
        - `call` showEndOverlay @L1144
        - `call` syncRunToServer @L1145
      - `function` goToMenu @L1148-1154
        - `call` click @L1149
        - `call` hideOverlay @L1151
        - `call` initMenuScene @L1152
        - `call` updateSoundUI @L1153
      - `variable` MONSTER_META @L1160-1197
      - `function` allMonsters @L1199-1201
        - `return` @L1200
      - `function` monsterMeta(monster) @L1203-1205
        - `return` @L1204
      - `function` banishToLair(monster) @L1207-1216
        - `if` @L1208
        - `variable` occupied @L1209
        - `call` allMonsters @L1210-1213
        - `variable` retreat @L1214
        - `call` banish @L1215
      - `function` collectGoldAt(x y) @L1220-1232
        - `variable` picked @L1221
        - `call` forEach @L1222-1230
        - `return` @L1231
      - `function` collectPotionAt(x y) @L1234-1254
        - `variable` picked @L1235
        - `call` forEach @L1236-1252
        - `return` @L1253
      - `function` collectShardAt(x y) @L1256-1281
        - `variable` layout @L1257
        - `variable` picked @L1258
        - `call` forEach @L1259-1279
        - `return` @L1280
      - `function` collectWeaponAt(x y) @L1283-1304
        - `variable` layout @L1284
        - `variable` picked @L1285
        - `call` forEach @L1286-1302
        - `return` @L1303
      - `function` triggerTrapAt(x y) @L1306-1334
        - `variable` triggered @L1307
        - `call` forEach @L1308-1332
        - `return` @L1333
      - `function` checkExitAt(x y) @L1336-1351
        - `variable` layout @L1337
        - `if` @L1338
        - `if` @L1339-1342
          - `call` completeFloor @L1340
          - `return` @L1341
        - `variable` now @L1343
        - `if` @L1344-1350
          - `call` bump @L1346
          - `variable` missing @L1347
          - `call` showToast @L1348
          - `call` announce @L1349
      - `function` resolveCell(x y) @L1353-1366
        - `variable` dirtyHud @L1354
        - `if` @L1355
        - `if` @L1356
        - `if` @L1357
        - `if` @L1358
        - `if` @L1359
        - `if` @L1360-1363
          - `if` @L1361
          - `return` @L1362
        - `call` checkExitAt @L1364
        - `if` @L1365
      - `function` completeFloor @L1368-1397
        - `if` @L1369
        - `call` clearHeld @L1370
        - `call` hideToast @L1371
        - `variable` bonus @L1373
        - `call` floorClear @L1376
        - `call` addLog @L1377
        - `call` updateHUD @L1378
        - `call` updateControls @L1379
        - `call` checkAchievements @L1380
        - `call` announce @L1381
        - `if` @L1383-1389
          - `call` showBanner @L1384
          - `call` schedule @L1385-1387
          - `return` @L1388
        - `call` showBanner @L1391
        - `call` schedule @L1392-1396
      - `function` die @L1399-1414
        - `if` @L1400
        - `call` clearHeld @L1402
        - `call` hideToast @L1403
        - `call` max @L1405
        - `call` death @L1407
        - `call` updateHUD @L1408
        - `call` updateControls @L1409
        - `call` announce @L1410
        - `call` schedule @L1411-1413
      - `function` tryMove(direction) @L1420-1487
        - `if` @L1421
        - `variable` delta @L1422
        - `if` @L1423
        - `variable` player @L1424
        - `variable` nx @L1427
        - `variable` ny @L1428
        - `variable` layout @L1429
        - `variable` blocked @L1430
        - `if` @L1437-1446
          - `variable` now @L1438
          - `if` @L1439-1444
            - `call` bump @L1441
            - `call` max @L1443
          - `return` @L1445
        - `call` step @L1454
        - `call` spawnDust @L1455
        - `variable` collided @L1459
        - `call` monsterAt @L1460
        - `if` @L1462-1471
          - `call` banishToLair @L1463
          - `variable` meta @L1464
          - `call` spawnBurst @L1465
          - `call` monsterStrike @L1466
          - `if` @L1467-1470
            - `call` updateHUD @L1468
            - `return` @L1469
        - `call` revealAround @L1473
        - `call` resolveCell @L1474
        - `if` @L1475-1478
          - `call` updateHUD @L1476
          - `return` @L1477
        - `call` advanceMonsters @L1480
        - `if` @L1481-1484
          - `call` updateHUD @L1482
          - `return` @L1483
        - `call` updateHUD @L1485
        - `call` checkAchievements @L1486
      - `function` resolveBladeHits(hits) @L1494-1548
        - `variable` floor @L1495
        - `variable` kills @L1496
        - `variable` cracked @L1497
        - `call` forEach @L1499-1532
        - `if` @L1534-1538
          - `variable` kill @L1535
          - `call` showToast @L1536
          - `call` announce @L1537
        - `else-if` @L1538-1544
          - `variable` total @L1539-1541
          - `call` showToast @L1542
          - `call` announce @L1543
        - `else-if` @L1544-1547
          - `call` showToast @L1545
          - `call` announce @L1546
      - `function` performAttack @L1550-1678
        - `if` @L1551
        - `variable` now @L1552
        - `if` @L1553
        - `variable` player @L1554
        - `variable` layout @L1555
        - `variable` facing @L1556
        - `variable` weapon @L1557
        - `call` getWeapon @L1558
        - `call` attackTarget @L1567
        - `variable` cells @L1572
        - `call` getAttackCells @L1573
        - `call` blade @L1580
        - `variable` shattered @L1584
        - `if` @L1585-1589
          - `variable` spent @L1586
          - `if` @L1588
        - `variable` hit @L1591
        - `variable` monsterHits @L1592
        - `if` @L1593-1606
          - `variable` result @L1594-1600
          - `if` @L1602-1605
            - `call` resolveBladeHits @L1604
        - `variable` disarmed @L1609
        - `call` forEach @L1610-1620
        - `if` @L1621-1635
          - `variable` gain @L1622
          - `call` addLog @L1623-1626
          - `if` @L1627-1634
            - `call` showToast @L1628-1632
            - `call` announce @L1633
        - `if` @L1637-1644
          - `variable` brokenName @L1638
          - `call` weaponBreak @L1639
          - `call` addLog @L1640
          - `if` @L1641-1643
            - `call` showToast @L1642
        - `if` @L1646-1656
          - `variable` target @L1647
          - `if` @L1648-1651
            - `call` spawnBurst @L1649
            - `call` max @L1650
          - `if` @L1652-1655
            - `call` showToast @L1654
        - `if` @L1658-1667
          - `call` remove @L1659
          - `call` add @L1661
          - `if` @L1662
          - `call` clearTimeout @L1663
          - `call` setTimeout @L1664-1666
        - `call` advanceMonsters @L1670
        - `if` @L1671-1674
          - `call` updateHUD @L1672
          - `return` @L1673
        - `call` updateHUD @L1675
        - `call` checkAchievements @L1676
        - `return` @L1677
      - `function` updateMonsterThreat @L1680-1691
        - `if` @L1681-1684
          - `return` @L1683
        - `variable` player @L1685
        - `call` allMonsters @L1686-1690
      - `function` monsterStrike(monster cause) @L1693-1719
        - `if` @L1694
        - `variable` now @L1695
        - `if` @L1696
        - `variable` kind @L1697
        - `variable` meta @L1698
        - `call` max @L1700
        - `call` max @L1703
        - `call` max @L1704
        - `if` @L1705
        - `else-if` @L1706
        - `else` @L1707
        - `call` wispBanish @L1708
        - `call` spawnBurst @L1709
        - `call` addLog @L1710
        - `call` showToast @L1711
        - `call` announce @L1712
        - `call` updateHUD @L1713
        - `call` checkAchievements @L1714
        - `if` @L1715-1717
          - `call` die @L1716
        - `return` @L1718
      - `function` advanceMonsters @L1721-1776
        - `if` @L1722
        - `variable` monsters @L1723
        - `if` @L1724
        - `variable` events @L1725-1732
        - `call` forEach @L1734-1767
        - `if` @L1769
        - `call` updateMonsterThreat @L1770
        - `if` @L1771-1774
          - `call` wispWhisper @L1773
        - `call` updateBoardStatus @L1775
      - `function` spawnMonsterMote(kind x y) @L1778-1792
        - `variable` meta @L1779
        - `variable` life @L1780
        - `call` push @L1781-1791
      - `function` revealAround @L1794-1847
        - `if` @L1795
        - `variable` layout @L1796
        - `variable` player @L1797
        - `variable` radius @L1798
        - `variable` radiusSq @L1799
        - `variable` visible @L1800
        - `variable` minX @L1801
        - `variable` maxX @L1802
        - `variable` minY @L1803
        - `variable` maxY @L1804
        - `for` @L1806-1814
          - `for` @L1807-1813
            - `variable` dx @L1808
            - `variable` dy @L1809
            - `if` @L1810
            - `if` @L1811
            - `call` push @L1812
        - `variable` wallAdds @L1818
        - `call` forEach @L1819-1829
        - `variable` changed @L1831
        - `call` concat @L1832-1837
        - `if` @L1839-1846
          - `call` min @L1840-1843
          - `call` max @L1844
      - `function` hasLineOfSight(x0 y0 x1 y1) @L1849-1863
        - `variable` dx @L1850
        - `variable` dy @L1851
        - `if` @L1852
        - `variable` steps @L1853
        - `variable` grid @L1854
        - `for` @L1855-1861
          - `variable` t @L1856
          - `variable` x @L1857
          - `variable` y @L1858
          - `if` @L1859
          - `if` @L1860
        - `return` @L1862
      - `function` pressDirection(token direction) @L1869-1875
        - `if` @L1870
        - `call` set @L1871
        - `call` tryMove @L1873
        - `call` now @L1874
      - `function` releaseDirection(token) @L1877-1879
        - `call` delete @L1878
      - `function` clearHeld @L1881-1889
        - `call` clear @L1882
        - `if` @L1884-1888
          - `call` call @L1885-1887
      - `function` activeDirection @L1891-1905
        - `if` @L1892
        - `if` @L1893-1899
          - `variable` found @L1894
          - `call` forEach @L1895-1897
          - `if` @L1898
        - `variable` last @L1900
        - `call` forEach @L1901-1903
        - `return` @L1904
      - `function` directionFromKey(event) @L1907-1928
        - `switch` @L1908-1927
          - `case` @L1909
          - `case` @L1910
          - `case` @L1911
          - `return` @L1912
          - `case` @L1913
          - `case` @L1914
          - `case` @L1915
          - `return` @L1916
          - `case` @L1917
          - `case` @L1918
          - `case` @L1919
          - `return` @L1920
          - `case` @L1921
          - `case` @L1922
          - `case` @L1923
          - `return` @L1924
          - `default` @L1925
          - `return` @L1926
      - `function` handleKeyDown(event) @L1930-2037
        - `if` @L1931
        - `if` @L1932
        - `variable` isTyping @L1933
        - `variable` key @L1934
        - `if` @L1936-1947
          - `if` @L1937-1946
            - `call` preventDefault @L1943
            - `call` openRecords @L1944
            - `return` @L1945
        - `if` @L1949-1953
          - `call` preventDefault @L1950
          - `call` toggleSound @L1951
          - `return` @L1952
        - `if` @L1955-1968
          - `if` @L1956-1962
            - `if` @L1957-1960
              - …（2 个下级节点）
            - `return` @L1961
          - `if` @L1963-1966
            - `call` preventDefault @L1964
            - `call` closeRecords @L1965
          - `return` @L1967
        - `if` @L1970-1993
          - `if` @L1971-1976
            - `call` preventDefault @L1972
            - `call` unlock @L1973
            - `call` performAttack @L1974
            - `return` @L1975
          - `variable` direction @L1977
          - `if` @L1978-1982
            - `call` preventDefault @L1979
            - `if` @L1980
            - `return` @L1981
          - `if` @L1983-1987
            - `call` preventDefault @L1984
            - `if` @L1985
            - `return` @L1986
          - `if` @L1988-1991
            - `call` preventDefault @L1989
            - `call` openHelp @L1990
          - `return` @L1992
        - `if` @L1995-2004
          - `if` @L1996-1999
            - `call` preventDefault @L1997
            - `call` startRun @L1998
          - `else-if` @L1999-2002
            - `call` preventDefault @L2000
            - `call` openHelp @L2001
          - `return` @L2003
        - `if` @L2006-2017
          - `variable` isEscape @L2007
          - `variable` isEnter @L2008
          - `if` @L2009-2012
            - `call` preventDefault @L2010
            - `if` @L2011
          - `else-if` @L2012-2015
            - `call` preventDefault @L2013
            - `call` openHelp @L2014
          - `return` @L2016
        - `if` @L2019-2025
          - `if` @L2020-2023
            - `call` preventDefault @L2021
            - `call` closeHelp @L2022
          - `return` @L2024
        - `if` @L2027-2036
          - `if` @L2028
          - `if` @L2029-2032
            - `call` preventDefault @L2030
            - `call` startRun @L2031
          - `else-if` @L2032-2035
            - `call` preventDefault @L2033
            - `call` goToMenu @L2034
      - `function` handleKeyUp(event) @L2039-2043
        - `variable` direction @L2040
        - `if` @L2041
        - `call` releaseDirection @L2042
      - `function` setupInput @L2045-2158
        - `call` addEventListener @L2046
        - `call` addEventListener @L2047
        - `call` addEventListener @L2048
        - `call` addEventListener @L2050-2055
        - `if` @L2057-2063
          - `call` addEventListener @L2058-2062
        - `if` @L2065-2071
          - `call` addEventListener @L2066-2070
        - `if` @L2073-2078
          - `call` addEventListener @L2074-2077
        - `if` @L2080-2082
          - `call` addEventListener @L2081
        - `if` @L2084-2090
          - `call` addEventListener @L2085-2089
        - `if` @L2092-2120
          - `call` call @L2093-2119
        - `variable` swipe @L2124
        - `call` addEventListener @L2125-2136
        - `call` addEventListener @L2137-2148
        - `call` addEventListener @L2149-2151
        - `call` addEventListener @L2155-2157
      - `function` showOverlay(html) @L2164-2170
        - `if` @L2168
        - `if` @L2169
      - `function` hideOverlay @L2172-2177
        - `if` @L2175
        - `if` @L2176
      - `function` startOverlayMarkup @L2179-2203
        - `return` @L2180-2202
      - `function` showStartOverlay @L2205-2209
        - `call` showOverlay @L2206
        - `call` updateBoardStatus @L2208
      - `function` openHelp @L2211-2222
        - `if` @L2212
        - `if` @L2213
        - `call` unlock @L2214
        - `call` click @L2215
        - `call` clearHeld @L2218
        - `call` updateHUD @L2219
        - `call` updateControls @L2220
        - `call` showHelpOverlay @L2221
      - `function` showHelpOverlay @L2224-2266
        - `variable` returnLabel @L2225
        - `call` showOverlay @L2226-2265
      - `function` closeHelp @L2268-2289
        - `variable` returnPhase @L2269
        - `call` click @L2270
        - `if` @L2271-2278
          - `call` hideOverlay @L2273
          - `call` updateHUD @L2274
          - `call` updateControls @L2275
          - `call` now @L2276
          - `call` announce @L2277
        - `else-if` @L2278-2283
          - `call` showPauseOverlay @L2280
          - `call` updateHUD @L2281
          - `call` updateControls @L2282
        - `else` @L2283-2288
          - `call` showStartOverlay @L2285
          - `call` updateHUD @L2286
          - `call` updateControls @L2287
      - `function` formatRecordDate(stamp) @L2291-2301
        - `variable` date @L2292
        - `if` @L2293
        - `return` @L2294-2300
      - `function` showRecordsOverlay @L2303-2415
        - `variable` achievements @L2304
        - `variable` unlockedCount @L2305-2307
        - `variable` deepest @L2308
        - `variable` achievementCards @L2309
        - `call` map @L2310-2332
        - `call` join @L2333
        - `call` showOverlay @L2335-2410
        - `call` setTimeout @L2411-2414
      - `function` openRecords @L2417-2443
        - `if` @L2418
        - `if` @L2419-2427
          - `return` @L2426
        - `if` @L2428
        - `call` unlock @L2429
        - `call` click @L2430
        - `call` clearHeld @L2433
        - `call` updateHUD @L2434
        - `call` updateControls @L2435
        - `call` showRecordsOverlay @L2436
        - `call` ensureProfile @L2437
        - `catch` @L2438
        - `call` then @L2439-2441
        - `call` announce @L2442
      - `function` closeRecords @L2445-2479
        - `variable` returnPhase @L2446
        - `call` click @L2447
        - `if` @L2448-2453
          - `call` showPauseOverlay @L2450
          - `call` updateHUD @L2451
          - `call` updateControls @L2452
        - `else-if` @L2453-2460
          - `call` hideOverlay @L2455
          - `call` updateHUD @L2456
          - `call` updateControls @L2457
          - `call` now @L2458
          - `call` announce @L2459
        - `else-if` @L2460-2465
          - `call` showEndOverlay @L2462
          - `call` updateHUD @L2463
          - `call` updateControls @L2464
        - `else` @L2465-2470
          - `call` showStartOverlay @L2467
          - `call` updateHUD @L2468
          - `call` updateControls @L2469
        - `call` setTimeout @L2471-2478
      - `function` pauseGame @L2481-2490
        - `if` @L2482
        - `call` clearHeld @L2484
        - `call` click @L2485
        - `call` updateHUD @L2486
        - `call` updateControls @L2487
        - `call` showPauseOverlay @L2488
        - `call` announce @L2489
      - `function` resumeGame @L2492-2500
        - `if` @L2493
        - `call` hideOverlay @L2495
        - `call` updateHUD @L2496
        - `call` updateControls @L2497
        - `call` now @L2498
        - `call` announce @L2499
      - `function` showPauseOverlay @L2502-2526
        - `call` showOverlay @L2503-2525
      - `function` showEndOverlay(won) @L2528-2586
        - `variable` totalPossible @L2529
        - `variable` newBestMark @L2530
        - `variable` subtitle @L2531
        - `variable` kicker @L2534
        - `variable` title @L2535
        - `variable` emblem @L2536
        - `variable` unlockMarkup @L2537
        - `call` map @L2540-2547
        - `call` join @L2548
        - `variable` syncText @L2551
        - `variable` syncTone @L2553
        - `call` showOverlay @L2555-2581
        - `call` setTimeout @L2582-2585
      - `function` performAction(action) @L2588-2619
        - `switch` @L2589-2618
          - `case` @L2590
          - `case` @L2591
          - `call` startRun @L2592
          - `case` @L2594
          - `call` openHelp @L2595
          - `case` @L2597
          - `call` closeHelp @L2598
          - `case` @L2600
          - `call` openRecords @L2601
          - `case` @L2603
          - `call` click @L2604
          - `call` refreshArchivePanels @L2605
          - `case` @L2607
          - `call` closeRecords @L2608
          - `case` @L2610
          - `call` resumeGame @L2611
          - `case` @L2613
          - `call` goToMenu @L2614
          - `default` @L2616
      - `function` setupOverlay @L2621-2637
        - `call` addEventListener @L2622-2629
        - `call` addEventListener @L2630-2636
      - `function` buildVitals @L2643-2659
        - `if` @L2644-2650
          - `for` @L2645-2649
            - `variable` heart @L2646
            - `call` setAttribute @L2647
            - `call` appendChild @L2648
        - `if` @L2651-2658
          - `for` @L2652-2657
            - `variable` pip @L2653
            - `call` appendChild @L2655
            - `call` appendChild @L2656
      - `function` updateBoardStatus @L2661-2689
        - `if` @L2662
        - `variable` text @L2663
        - `variable` mode @L2664
        - `if` @L2665-2673
          - `if` @L2666-2669
          - `else` @L2669-2672
        - `else-if` @L2673-2676
        - `else-if` @L2676-2679
        - `else-if` @L2679-2682
        - `else-if` @L2682-2685
        - `call` remove @L2687
        - `if` @L2688
      - `function` updateHUD(force) @L2691-2772
        - `if` @L2692
        - `variable` layout @L2693
        - `variable` allShards @L2694
        - `if` @L2696
        - `if` @L2697
        - `if` @L2698
        - `if` @L2699
        - `if` @L2700
        - `if` @L2701
        - `if` @L2702
        - `if` @L2703
        - `if` @L2704
        - `if` @L2705
        - `variable` totalSlain @L2706
        - `if` @L2707
        - `if` @L2708
        - `variable` weapon @L2710
        - `call` getWeapon @L2711
        - `if` @L2713
        - `if` @L2714-2716
          - `call` chargesText @L2715
        - `if` @L2717
        - `if` @L2718-2724
          - `variable` shortName @L2719
        - `if` @L2725-2728
          - `call` setProperty @L2726
          - `call` toggle @L2727
        - `if` @L2729
        - `if` @L2731-2737
          - `variable` hearts @L2732
          - `for` @L2733-2735
            - `call` toggle @L2734
          - `call` setAttribute @L2736
        - `if` @L2739-2745
          - `variable` pips @L2740
          - `for` @L2741-2743
            - `call` toggle @L2742
          - `call` setAttribute @L2744
        - `variable` shardTotal @L2747
        - `if` @L2748
        - `if` @L2749-2751
        - `if` @L2752-2756
        - `if` @L2757-2760
          - `call` toggle @L2759
        - `if` @L2761-2763
        - `if` @L2764-2767
          - `call` toggle @L2766
        - `if` @L2768
        - `call` updateBoardStatus @L2770
        - `if` @L2771
      - `function` updateTimeHud @L2774-2776
        - `if` @L2775
      - `function` updateControls @L2778-2783
        - `if` @L2779-2782
          - `call` setAttribute @L2781
      - `function` renderLog @L2785-2801
        - `if` @L2786
        - `call` map @L2788-2799
        - `call` join @L2800
      - `function` addLog(text tone) @L2803-2811
        - `call` unshift @L2804-2808
        - `call` slice @L2809
        - `call` renderLog @L2810
      - `function` hideToast @L2813-2818
        - `if` @L2814
        - `call` clearTimeout @L2815
        - `call` remove @L2817
      - `function` showToast(message duration tone) @L2820-2834
        - `if` @L2821
        - `call` clearTimeout @L2822
        - `call` remove @L2824
        - `if` @L2825
        - `if` @L2826
        - `if` @L2827
        - `call` add @L2830
        - `call` setTimeout @L2831-2833
      - `function` showBanner(kicker title) @L2836-2843
        - `if` @L2837
        - `variable` kickerEl @L2838
        - `if` @L2839
        - `if` @L2840
        - `call` clearTimeout @L2841
        - `call` add @L2842
      - `function` hideBanner @L2845-2849
        - `if` @L2846
        - `call` clearTimeout @L2847
        - `call` remove @L2848
      - `function` schedule(fn delay) @L2855-2864
        - `variable` id @L2856-2861
        - `call` push @L2862
        - `return` @L2863
      - `function` clearTimers @L2866-2874
        - `call` forEach @L2867-2869
        - `call` clearTimeout @L2871
        - `if` @L2873
      - `function` spawnBurst(x y palette count power) @L2876-2897
        - `variable` amount @L2877
        - `for` @L2878-2893
          - `variable` angle @L2879
          - `variable` speed @L2880
          - `variable` life @L2881
          - `call` push @L2882-2892
        - `if` @L2894-2896
          - `call` splice @L2895
      - `function` spawnDust(x y) @L2899-2915
        - `for` @L2900-2914
          - `variable` life @L2901
          - `call` push @L2902-2913
      - `function` updateParticles(dt) @L2917-2930
        - `for` @L2918-2929
          - `variable` p @L2919
          - `if` @L2921-2924
            - `call` splice @L2922
          - `call` exp @L2926
      - `function` emitPortalParticles(dt) @L2932-2953
        - `if` @L2933
        - `variable` exit @L2934
        - `if` @L2935
        - `if` @L2937
        - `variable` angle @L2939
        - `variable` radius @L2940
        - `variable` life @L2941
        - `call` push @L2942-2952
      - `function` buildDust @L2955-2969
        - `variable` count @L2957
        - `for` @L2958-2968
          - `call` push @L2959-2967
      - `function` resizeCanvas @L2975-2986
        - `variable` rect @L2976
        - `if` @L2977
        - `call` min @L2978
        - `call` max @L2979
        - `call` max @L2980
        - `call` computeLayout @L2984
        - `call` syncMinimapSize @L2985
      - `function` syncMinimapSize @L2988-2999
        - `if` @L2989
        - `variable` rect @L2990
        - `if` @L2991
        - `call` min @L2992
        - `call` max @L2993
        - `call` max @L2994
        - `if` @L2998
      - `function` computeLayout @L3001-3051
        - `if` @L3002
        - `variable` layout @L3003
        - `variable` mobile @L3004
        - `if` @L3007-3017
          - `variable` fit @L3009-3012
          - `return` @L3016
        - `variable` tile @L3021
        - `variable` shortLandscape @L3022
        - `if` @L3023-3025
          - `call` clamp @L3024
        - `else-if` @L3025-3029
          - `call` clamp @L3028
        - `else` @L3029-3033
          - `call` max @L3030
          - `call` min @L3031
          - `call` clamp @L3032
        - `variable` mazeW @L3036
        - `variable` mazeH @L3037
        - `variable` playerX @L3038
        - `variable` playerY @L3039
        - `if` @L3041-3043
        - `else` @L3043-3045
          - `call` clamp @L3044
        - `if` @L3046-3048
        - `else` @L3048-3050
          - `call` clamp @L3049
      - `function` update(dt) @L3057-3131
        - `variable` now @L3059
        - `if` @L3061-3073
          - `variable` direction @L3064
          - `if` @L3065-3068
            - `call` tryMove @L3066
          - `if` @L3069-3072
            - `call` updateTimeHud @L3071
        - `if` @L3075-3090
          - `variable` player @L3076
          - `if` @L3077-3089
            - `variable` ease @L3083
            - `if` @L3086
            - `if` @L3087
            - `if` @L3088
        - `variable` monsters @L3092
        - `if` @L3093-3101
          - `variable` ease @L3094
          - `call` forEach @L3095-3100
        - `if` @L3103-3111
          - `variable` wasThreat @L3104
          - `call` updateMonsterThreat @L3105
          - `if` @L3106
          - `if` @L3107-3110
            - `call` wispWhisper @L3109
        - `if` @L3113-3121
          - `call` updateParticles @L3119
          - `if` @L3120
        - `call` exp @L3123
        - `if` @L3124
        - `call` max @L3125
        - `if` @L3126
        - `if` @L3128-3130
          - `call` computeLayout @L3129
      - `function` frame(nowMs) @L3133-3147
        - `variable` now @L3134
        - `if` @L3135
        - `variable` dt @L3136
        - `call` min @L3138
        - `call` update @L3140
        - `if` @L3141
        - `if` @L3142-3145
          - `if` @L3144
        - `call` requestAnimationFrame @L3146
      - `function` installDebugApi @L3153-3284
        - `if` @L3154
        - `function` @L3156-3241
          - `return` @L3157-3240
        - `function` (x y) @L3242-3248
          - `return` @L3243-3247
        - `function` (x y) @L3249-3265
          - `if` @L3250
          - `if` @L3251
          - `variable` occupied @L3258
          - `if` @L3259
          - `call` revealAround @L3260
          - `call` resolveCell @L3261
          - `call` updateMonsterThreat @L3262
          - `call` updateHUD @L3263
          - `return` @L3264
        - `function` @L3266-3268
          - `return` @L3267
        - `function` (id) @L3269-3274
          - `if` @L3270
          - `call` equipWeapon @L3271
          - `call` updateHUD @L3272
          - `return` @L3273
        - `function` (direction) @L3275-3279
          - `if` @L3276
          - `return` @L3278
        - `function` @L3280-3282
          - `return` @L3281
      - `function` setupEnvironment @L3286-3329
        - `call` buildVitals @L3287
        - `call` setupInput @L3288
        - `call` setupOverlay @L3289
        - `call` updateBestUI @L3290
        - `call` updateSoundUI @L3291
        - `call` buildDust @L3292
        - `if` @L3294-3296
          - `call` addEventListener @L3295
        - `else-if` @L3296-3298
          - `call` addListener @L3297
        - `if` @L3300-3306
          - `variable` observer @L3301-3303
          - `call` observe @L3304
          - `if` @L3305
        - `call` addEventListener @L3307
        - `call` addEventListener @L3308-3310
        - `if` @L3311-3315
          - `call` then @L3312-3314
        - `call` resizeCanvas @L3317
        - `call` initMenuScene @L3318
        - `call` installDebugApi @L3319
        - `call` probeArchive @L3320
        - `call` addEventListener @L3321-3323
        - `call` addEventListener @L3324-3327
        - `call` requestAnimationFrame @L3328
      - `call` setupEnvironment @L3331
- **js/maze.js**（javascript · 新增 · 212 节点）
    - `function` (root factory) @L5-15
      - `variable` weapons @L6
      - `call` require @L10
      - `variable` api @L12
      - `if` @L13
      - `if` @L14
    - `function` (weaponsApi) @L15-591
      - `variable` LEVELS @L18
      - `variable` CARDINALS @L75
      - `function` makeRng(seed) @L82-91
        - `variable` a @L83
        - `return` @L84-90
      - `function` shuffle(list rng) @L93-100
        - `variable` out @L94
        - `for` @L95-98
          - `variable` j @L96
        - `return` @L99
      - `function` shuffleInPlace(list rng) @L102-108
        - `for` @L103-106
          - `variable` j @L104
        - `return` @L107
      - `function` makeGrid(width height value) @L110-114
        - `return` @L111-113
      - `function` inBounds(grid x y) @L116-118
        - `return` @L117
      - `function` isFloor(grid x y) @L120-122
        - `return` @L121
      - `function` carveMaze(width height rng braidChance roomCount) @L128-213
        - `variable` grid @L129
        - `variable` stack @L130
        - `while` @L133-152
          - `variable` current @L134
          - `variable` options @L135-139
          - `if` @L141-144
            - `call` pop @L142
          - `variable` dir @L146
          - `variable` nx @L147
          - `variable` ny @L148
          - `call` push @L151
        - `for` @L155-165
          - `variable` roomW @L156
          - `variable` roomH @L157
          - `variable` cx @L158
          - `variable` cy @L159
          - `for` @L160-164
            - `for` @L161-163
              - …（1 个下级节点）
        - `if` @L169-210
          - `variable` deadEnds @L170
          - `for` @L171-180
            - `for` @L172-179
              - …（4 个下级节点）
          - `for` @L182-209
            - `if` @L183
            - `variable` walls @L184-204
            - `if` @L205-208
              - …（1 个下级节点）
        - `return` @L212
      - `function` computeDistances(grid start) @L215-231
        - `variable` dist @L216
        - `variable` queue @L217
        - `for` @L219-229
          - `variable` cell @L220
          - `for` @L221-228
            - `variable` nx @L222
            - `variable` ny @L223
            - `if` @L224-227
              - …（1 个下级节点）
        - `return` @L230
      - `function` collectFloors(grid start exit) @L233-244
        - `variable` cells @L234
        - `for` @L235-242
          - `for` @L236-241
            - `if` @L237
            - `if` @L238
            - `if` @L239
            - `call` push @L240
        - `return` @L243
      - `function` keyOf(x y) @L246-248
        - `return` @L247
      - `function` selectSpaced(pool count minSpacing blocked rng) @L250-276
        - `variable` shuffled @L251
        - `variable` chosen @L252
        - `for` @L253-266
          - `if` @L254
          - `variable` spaced @L255
          - `for` @L256-261
            - `if` @L257-260
          - `if` @L262
          - `call` push @L263
          - `call` add @L264
          - `if` @L265
        - `for` @L269-274
          - `if` @L270
          - `call` push @L271
          - `call` add @L272
          - `if` @L273
        - `return` @L275
      - `function` selectTraps(pool count blocked rng start) @L278-295
        - `variable` origin @L279
        - `variable` shuffled @L280-285
        - `variable` chosen @L286
        - `for` @L287-293
          - `if` @L288
          - `if` @L289
          - `call` push @L290
          - `call` add @L291
          - `if` @L292
        - `return` @L294
      - `function` selectTorches(grid count rng start) @L297-365
        - `variable` origin @L298
        - `variable` candidates @L299
        - `for` @L300-313
          - `for` @L301-312
            - `if` @L302
            - `variable` touchesFloor @L303
            - `variable` sides @L304
            - `for` @L305-310
              - …（1 个下级节点）
            - `if` @L311
        - `variable` favored @L317
        - `variable` pool @L318
        - `variable` ordered @L319
        - `variable` picked @L320
        - `for` @L321-331
          - `if` @L322-328
          - `call` push @L329
          - `if` @L330
        - `if` @L332-338
          - `for` @L333-337
            - `if` @L334
            - `call` push @L335
            - `if` @L336
        - `variable` torches @L339-341
        - `if` @L345-363
          - `variable` nearest @L346
          - `variable` nearestDistance @L347
          - `call` forEach @L348-354
          - `if` @L355-362
            - `call` push @L356-361
        - `return` @L364
      - `function` collectSanctuaries(grid torches) @L371-386
        - `variable` seen @L372
        - `variable` cells @L373
        - `call` forEach @L374-384
        - `return` @L385
      - `function` selectLairs(openCells count blocked sanctuaryKeys distances maxDistance exit rng options) @L394-439
        - `if` @L395
        - `variable` opts @L396
        - `variable` spacing @L397
        - `variable` fallbackDistance @L398
        - `variable` safeFromExit @L399-401
        - `variable` candidatesAt @L402-412
        - `variable` pool @L414
        - `variable` tiers @L415
        - `for` @L416-419
          - `call` candidatesAt @L417
          - `if` @L418
        - `if` @L420-429
          - `call` filter @L421-428
        - `if` @L430-434
          - `call` filter @L431-433
        - `return` @L436-438
      - `function` selectWeaponPickups(openCells count blocked rng floorIndex) @L445-454
        - `if` @L446
        - `variable` cells @L447
        - `variable` used @L448
        - `return` @L449-453
      - `function` generate(seed floorIndex) @L456-582
        - `variable` index @L457
        - `variable` config @L458
        - `variable` numericSeed @L459
        - `variable` rng @L460
        - `variable` width @L461
        - `variable` height @L462
        - `variable` grid @L463
        - `for` @L468-472
          - `for` @L469-471
            - `if` @L470
        - `variable` start @L474
        - `variable` distances @L475
        - `variable` exit @L476
        - `variable` maxDistance @L477
        - `for` @L478-485
          - `for` @L479-484
            - `if` @L480-483
        - `variable` openCells @L487
        - `variable` blocked @L488
        - `variable` shardPool @L490-492
        - `variable` spacing @L493
        - `variable` shards @L494-496
        - `variable` potions @L498-500
        - `variable` gold @L502-504
        - `variable` traps @L506
        - `variable` torches @L507
        - `variable` sanctuaries @L508
        - `variable` sanctuaryKeys @L509-513
        - `variable` wisps @L514-524
        - `variable` sentries @L525-535
        - `variable` bats @L536-546
        - `variable` weapons @L547
        - `variable` floorCount @L549
        - `for` @L550-554
          - `for` @L551-553
            - `if` @L552
        - `return` @L556-581
      - `return` @L584-590
- **server.js**（javascript · 新增 · 114 节点）
    - `variable` http @L3
    - `variable` fs @L4
    - `variable` path @L5
    - `call` require @L6
    - `variable` root @L8
    - `variable` DEFAULT_PORT @L9
    - `variable` DEFAULT_HOST @L10
    - `variable` MAX_BODY_BYTES @L11
    - `variable` MIME @L13-23
    - `variable` PUBLIC_FILES @L27
    - `variable` PUBLIC_PREFIXES @L28
    - `function` isPublicPath(relative) @L30-35
      - `if` @L31
      - `return` @L32-34
    - `function` securityHeaders(extra) @L37-46
      - `return` @L38-45
    - `function` sendJson(response status payload) @L48-59
      - `variable` body @L49
      - `call` writeHead @L50-57
      - `call` end @L58
    - `function` sendText(response status text extra) @L61-76
      - `call` writeHead @L62-74
      - `call` end @L75
    - `function` readJsonBody(request limit) @L78-131
      - `return` @L79-130
    - `function` queryOptions(url) @L133-139
      - `return` @L134-138
    - `function` methodNotAllowed(response allowed) @L141-151
      - `call` writeHead @L142-149
      - `call` end @L150
    - `function` handleApi(request response url store) @L153-240
      - `variable` pathname @L154
      - `variable` method @L155
      - `try` @L157-228
        - `if` @L158-167
          - `variable` contentType @L159
          - `if` @L160-166
            - `call` sendJson @L161-164
            - `return` @L165
        - `if` @L169-178
          - `if` @L170
          - `call` sendJson @L171-176
          - `return` @L177
        - `if` @L180-184
          - `if` @L181
          - `call` sendJson @L182
          - `return` @L183
        - `if` @L186-190
          - `if` @L187
          - `call` sendJson @L188
          - `return` @L189
        - `if` @L192-198
          - `if` @L193
          - `variable` body @L194
          - `variable` result @L195
          - `call` sendJson @L196
          - `return` @L197
        - `variable` profileMatch @L200
        - `if` @L201-217
          - `if` @L202
          - `variable` id @L203
          - `try` @L204-206
            - `call` decodeURIComponent @L205
          - `catch` @L206-209
            - `call` sendJson @L207
            - `return` @L208
          - `variable` data @L210
          - `if` @L211-214
            - `call` sendJson @L212
            - `return` @L213
          - `call` sendJson @L215
          - `return` @L216
        - `if` @L219-225
          - `if` @L220
          - `variable` body @L221
          - `variable` result @L222
          - `call` sendJson @L223
          - `return` @L224
        - `call` sendJson @L227
      - `catch` @L228-239
        - `if` @L229-232
          - `call` sendJson @L230
          - `return` @L231
        - `if` @L233-236
          - `call` sendJson @L234
          - `return` @L235
        - `call` error @L237
        - `call` sendJson @L238
    - `function` serveStatic(request response pathname) @L242-284
      - `variable` method @L243
      - `if` @L244-247
        - `call` methodNotAllowed @L245
        - `return` @L246
      - `variable` relative @L249
      - `if` @L250-253
        - `call` sendText @L251
        - `return` @L252
      - `variable` filePath @L255
      - `if` @L256-259
        - `call` sendText @L257
        - `return` @L258
      - `call` stat @L261-283
    - `function` createServer(options) @L286-328
      - `variable` opts @L287
      - `variable` store @L288
      - `call` createRecordStore @L290-292
      - `variable` server @L294-324
      - `return` @L327
    - `if` @L330-338
      - `variable` port @L331
      - `variable` host @L332
      - `variable` server @L333
      - `call` listen @L334-337
- **tests/maze.test.js**（javascript · 新增 · 27 节点）
    - `variable` test @L3
    - `variable` assert @L4
    - `variable` maze @L5
    - `function` key(x y) @L7-9
      - `return` @L8
    - `function` floorSet(layout) @L11-19
      - `variable` cells @L12
      - `for` @L13-17
        - `for` @L14-16
          - `if` @L15
      - `return` @L18
    - `call` test @L21-29
    - `call` test @L31-45
    - `call` test @L47-58
    - `call` test @L60-85
    - `call` test @L87-109
    - `call` test @L111-120
    - `call` test @L122-128
    - `call` test @L130-137
    - `call` test @L139-149
    - `call` test @L151-169
    - `call` test @L171-179
    - `call` test @L181-198
    - `call` test @L200-238
    - `call` test @L240-252
    - `call` test @L254-266

```mermaid
flowchart TB
classDef added fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#166534
classDef modified fill:#dbeafe,stroke:#386CF6,stroke-width:2px,color:#1e3a8a
classDef deleted fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#b91c1c
classDef related fill:#CFFAFE,stroke:#13A8B8,stroke-dasharray:4 2,color:#0e7490
classDef unchanged fill:#f3f4f6,stroke:#9ca3af,color:#6b7280
  n0["js"]:::added
  n1["DungeonAudio"]:::modified
  n2["activeDirection"]:::modified
  n3["addLog"]:::modified
  n4["announce"]:::modified
  n5["buildDust"]:::modified
  n6["buildFloor"]:::modified
  n7["buildVitals"]:::modified
  n8["carveMaze"]:::modified
  n9["cellKey"]:::modified
  n10["cellToScreen"]:::modified
  n11["clamp"]:::modified
  n12["clearHeld"]:::modified
  n13["clearTimers"]:::modified
  n14["closeHelp"]:::modified
  n15["collectFloors"]:::modified
  n16["completeFloor"]:::modified
  n17["computeDistances"]:::modified
  n18["computeLayout"]:::modified
  n19["die"]:::modified
  n20["directionFromKey"]:::modified
  n21["drawBones"]:::modified
  n22["drawDecor"]:::modified
  n23["drawDust"]:::modified
  n24["drawExit"]:::modified
  n25["drawFloorTile"]:::modified
  n26["drawGhostArchitecture"]:::modified
  n27["drawGold"]:::modified
  n28["drawLighting"]:::modified
  n29["drawMinimap"]:::modified
  n30["drawMushrooms"]:::modified
  n31["drawParticles"]:::modified
  n32["drawParticlesDust"]:::modified
  n33["drawPlayer"]:::modified
  n34["drawPostGlow"]:::modified
  n35["drawPotion"]:::modified
  n36["drawScene"]:::modified
  n37["drawShard"]:::modified
  n38["drawStartSigil"]:::modified
  n39["drawTorchBase"]:::modified
  n40["drawTorchFlame"]:::modified
  n41["drawTrap"]:::modified
  n42["drawVignette"]:::modified
  n43["drawWallTile"]:::modified
  n44["emitPortalParticles"]:::modified
  n45["enterFloor"]:::modified
  n46["finishRun"]:::modified
  n47["tests"]:::added
  n48["floorSet"]:::modified
  n49["formatScore"]:::modified
  n50["formatTime"]:::modified
  n51["frame"]:::modified
  n52["generate"]:::modified
  n53["goToMenu"]:::modified
  n54["handleKeyDown"]:::modified
  n55["handleKeyUp"]:::modified
  n56["hasLineOfSight"]:::modified
  n57["hash2"]:::modified
  n58["hideBanner"]:::modified
  n59["hideOverlay"]:::modified
  n60["hideToast"]:::modified
  n61["iconMarkup"]:::modified
  n62["inBounds"]:::modified
  n63["initMenuScene"]:::modified
  n64["installDebugApi"]:::modified
  n65["isFloor"]:::modified
  n66["isInteractiveElement"]:::modified
  n67["key"]:::modified
  n68["keyOf"]:::modified
  n69["makeGrid"]:::modified
  n70["makeGrid"]:::modified
  n71["makeRng"]:::modified
  n72["makeRunSeed"]:::modified
  n73["makeSvgIcon"]:::modified
  n74["openHelp"]:::modified
  n75["pauseGame"]:::modified
  n76["performAction"]:::modified
  n77["pressDirection"]:::modified
  n78["punch"]:::modified
  n79["random"]:::modified
  n80["readBest"]:::modified
  n81["releaseDirection"]:::modified
  n82["renderFrame"]:::modified
  n83["renderLog"]:::modified
  n84["resetRunStats"]:::modified
  n85["resizeCanvas"]:::modified
  n86["resolveCell"]:::modified
  n87["resumeGame"]:::modified
  n88["revealAround"]:::modified
  n89["runCodeFor"]:::modified
  n90["schedule"]:::modified
  n91["seedLabel"]:::modified
  n92["selectSpaced"]:::modified
  n93["selectTorches"]:::modified
  n94["selectTraps"]:::modified
  n95["setupEnvironment"]:::modified
  n96["setupInput"]:::modified
  n97["setupOverlay"]:::modified
  n98["showBanner"]:::modified
  n99["showEndOverlay"]:::modified
  n100["showHelpOverlay"]:::modified
  n101["showOverlay"]:::modified
  n102["showPauseOverlay"]:::modified
  n103["showStartOverlay"]:::modified
  n104["showToast"]:::modified
  n105["shuffle"]:::modified
  n106["shuffleInPlace"]:::modified
  n107["spawnBurst"]:::modified
  n108["spawnDust"]:::modified
  n109["startOverlayMarkup"]:::modified
  n110["startRun"]:::modified
  n111["syncMinimapSize"]:::modified
  n112["toggleSound"]:::modified
  n113["tryMove"]:::modified
  n114["update"]:::modified
  n115["updateBestUI"]:::modified
  n116["updateBoardStatus"]:::modified
  n117["updateControls"]:::modified
  n118["updateHUD"]:::modified
  n119["updateParticles"]:::modified
  n120["updateSoundUI"]:::modified
  n121["updateTimeHud"]:::modified
  n122["worldToScreen"]:::modified
  n123["writeBest"]:::modified
  n0 --> n1
  n0 --> n2
  n0 --> n3
  n0 --> n4
  n0 --> n5
  n0 --> n6
  n0 --> n7
  n0 --> n8
  n0 --> n9
  n0 --> n10
  n0 --> n11
  n0 --> n12
  n0 --> n13
  n0 --> n14
  n0 --> n15
  n0 --> n16
  n0 --> n17
  n0 --> n18
  n0 --> n19
  n0 --> n20
  n0 --> n21
  n0 --> n22
  n0 --> n23
  n0 --> n24
  n0 --> n25
  n0 --> n26
  n0 --> n27
  n0 --> n28
  n0 --> n29
  n0 --> n30
  n0 --> n31
  n0 --> n32
  n0 --> n33
  n0 --> n34
  n0 --> n35
  n0 --> n36
  n0 --> n37
  n0 --> n38
  n0 --> n39
  n0 --> n40
  n0 --> n41
  n0 --> n42
  n0 --> n43
  n0 --> n44
  n0 --> n45
  n0 --> n46
  n47 --> n48
  n0 --> n49
  n0 --> n50
  n0 --> n51
  n0 --> n52
  n0 --> n53
  n0 --> n54
  n0 --> n55
  n0 --> n56
  n0 --> n57
  n0 --> n58
  n0 --> n59
  n0 --> n60
  n0 --> n61
  n0 --> n62
  n0 --> n63
  n0 --> n64
  n0 --> n65
  n0 --> n66
  n47 --> n67
  n0 --> n68
  n0 --> n69
  n0 --> n70
  n0 --> n71
  n0 --> n72
  n0 --> n73
  n0 --> n74
  n0 --> n75
  n0 --> n76
  n0 --> n77
  n0 --> n78
  n0 --> n79
  n0 --> n80
  n0 --> n81
  n0 --> n82
  n0 --> n83
  n0 --> n84
  n0 --> n85
  n0 --> n86
  n0 --> n87
  n0 --> n88
  n0 --> n89
  n0 --> n90
  n0 --> n91
  n0 --> n92
  n0 --> n93
  n0 --> n94
  n0 --> n95
  n0 --> n96
  n0 --> n97
  n0 --> n98
  n0 --> n99
  n0 --> n100
  n0 --> n101
  n0 --> n102
  n0 --> n103
  n0 --> n104
  n0 --> n105
  n0 --> n106
  n0 --> n107
  n0 --> n108
  n0 --> n109
  n0 --> n110
  n0 --> n111
  n0 --> n112
  n0 --> n113
  n0 --> n114
  n0 --> n115
  n0 --> n116
  n0 --> n117
  n0 --> n118
  n0 --> n119
  n0 --> n120
  n0 --> n121
  n0 --> n122
  n0 --> n123
  n47 -.-> n0
  n47 -.-> n0
  n47 -.-> n0
  n47 -.-> n0
  n47 -.-> n0
  n47 -.-> n0
  n47 -.-> n0
  n47 -.-> n0
```

## 03 · Change Analysis

| 操作 | 数量 |
|---|---|
| CREATE | 15 |
| MODIFY | 0 |
| DELETE | 0 |
| UNKNOWN | 0 |

| 文件 | 代码实体 | 操作 | 行数变化 |
|---|---|---|---|
| css/style.css | （文件级，未定位到符号） | CREATE | +2537/-0 |
| index.html | （文件级，未定位到符号） | CREATE | +280/-0 |
| assets/fonts/manrope-latin.woff2 | （文件级，未定位到符号） | CREATE | +641/-0 |
| tests/maze.test.js | floorSet | CREATE | +166/-0 |
| tests/maze.test.js | key | CREATE | +166/-0 |
| assets/fonts/cinzel-latin.woff2 | （文件级，未定位到符号） | CREATE | +744/-0 |
| server.js | （文件级，未定位到符号） | CREATE | +67/-0 |
| assets/fonts/OFL-Manrope.txt | （文件级，未定位到符号） | CREATE | +93/-0 |
| LICENSE | （文件级，未定位到符号） | CREATE | +21/-0 |
| js/game.js | activeDirection | CREATE | +3082/-0 |
| js/game.js | addLog | CREATE | +3082/-0 |
| js/game.js | announce | CREATE | +3082/-0 |
| js/game.js | buildDust | CREATE | +3082/-0 |
| js/game.js | buildFloor | CREATE | +3082/-0 |
| js/game.js | buildVitals | CREATE | +3082/-0 |
| js/game.js | cellKey | CREATE | +3082/-0 |
| js/game.js | cellToScreen | CREATE | +3082/-0 |
| js/game.js | clamp | CREATE | +3082/-0 |
| js/game.js | clearHeld | CREATE | +3082/-0 |
| js/game.js | clearTimers | CREATE | +3082/-0 |
| js/game.js | closeHelp | CREATE | +3082/-0 |
| js/game.js | completeFloor | CREATE | +3082/-0 |
| js/game.js | computeLayout | CREATE | +3082/-0 |
| js/game.js | die | CREATE | +3082/-0 |
| js/game.js | directionFromKey | CREATE | +3082/-0 |
| js/game.js | drawBones | CREATE | +3082/-0 |
| js/game.js | drawDecor | CREATE | +3082/-0 |
| js/game.js | drawDust | CREATE | +3082/-0 |
| js/game.js | drawExit | CREATE | +3082/-0 |
| js/game.js | drawFloorTile | CREATE | +3082/-0 |
| js/game.js | drawGhostArchitecture | CREATE | +3082/-0 |
| js/game.js | drawGold | CREATE | +3082/-0 |
| js/game.js | drawLighting | CREATE | +3082/-0 |
| js/game.js | drawMinimap | CREATE | +3082/-0 |
| js/game.js | drawMushrooms | CREATE | +3082/-0 |
| js/game.js | drawParticles | CREATE | +3082/-0 |
| js/game.js | drawParticlesDust | CREATE | +3082/-0 |
| js/game.js | drawPlayer | CREATE | +3082/-0 |
| js/game.js | drawPostGlow | CREATE | +3082/-0 |
| js/game.js | drawPotion | CREATE | +3082/-0 |
| js/game.js | drawScene | CREATE | +3082/-0 |
| js/game.js | drawShard | CREATE | +3082/-0 |
| js/game.js | drawStartSigil | CREATE | +3082/-0 |
| js/game.js | drawTorchBase | CREATE | +3082/-0 |
| js/game.js | drawTorchFlame | CREATE | +3082/-0 |
| js/game.js | drawTrap | CREATE | +3082/-0 |
| js/game.js | drawVignette | CREATE | +3082/-0 |
| js/game.js | drawWallTile | CREATE | +3082/-0 |
| js/game.js | emitPortalParticles | CREATE | +3082/-0 |
| js/game.js | enterFloor | CREATE | +3082/-0 |
| js/game.js | finishRun | CREATE | +3082/-0 |
| js/game.js | formatScore | CREATE | +3082/-0 |
| js/game.js | formatTime | CREATE | +3082/-0 |
| js/game.js | frame | CREATE | +3082/-0 |
| js/game.js | goToMenu | CREATE | +3082/-0 |
| js/game.js | handleKeyDown | CREATE | +3082/-0 |
| js/game.js | handleKeyUp | CREATE | +3082/-0 |
| js/game.js | hasLineOfSight | CREATE | +3082/-0 |
| js/game.js | hash2 | CREATE | +3082/-0 |
| js/game.js | hideBanner | CREATE | +3082/-0 |
| js/game.js | hideOverlay | CREATE | +3082/-0 |
| js/game.js | hideToast | CREATE | +3082/-0 |
| js/game.js | iconMarkup | CREATE | +3082/-0 |
| js/game.js | initMenuScene | CREATE | +3082/-0 |
| js/game.js | installDebugApi | CREATE | +3082/-0 |
| js/game.js | isInteractiveElement | CREATE | +3082/-0 |
| js/game.js | makeGrid | CREATE | +3082/-0 |
| js/game.js | makeRunSeed | CREATE | +3082/-0 |
| js/game.js | makeSvgIcon | CREATE | +3082/-0 |
| js/game.js | openHelp | CREATE | +3082/-0 |
| js/game.js | pauseGame | CREATE | +3082/-0 |
| js/game.js | performAction | CREATE | +3082/-0 |
| js/game.js | pressDirection | CREATE | +3082/-0 |
| js/game.js | punch | CREATE | +3082/-0 |
| js/game.js | readBest | CREATE | +3082/-0 |
| js/game.js | releaseDirection | CREATE | +3082/-0 |
| js/game.js | renderFrame | CREATE | +3082/-0 |
| js/game.js | renderLog | CREATE | +3082/-0 |
| js/game.js | resetRunStats | CREATE | +3082/-0 |
| js/game.js | resizeCanvas | CREATE | +3082/-0 |
| js/game.js | resolveCell | CREATE | +3082/-0 |
| js/game.js | resumeGame | CREATE | +3082/-0 |
| js/game.js | revealAround | CREATE | +3082/-0 |
| js/game.js | runCodeFor | CREATE | +3082/-0 |
| js/game.js | schedule | CREATE | +3082/-0 |
| js/game.js | seedLabel | CREATE | +3082/-0 |
| js/game.js | setupEnvironment | CREATE | +3082/-0 |
| js/game.js | setupInput | CREATE | +3082/-0 |
| js/game.js | setupOverlay | CREATE | +3082/-0 |
| js/game.js | showBanner | CREATE | +3082/-0 |
| js/game.js | showEndOverlay | CREATE | +3082/-0 |
| js/game.js | showHelpOverlay | CREATE | +3082/-0 |
| js/game.js | showOverlay | CREATE | +3082/-0 |
| js/game.js | showPauseOverlay | CREATE | +3082/-0 |
| js/game.js | showStartOverlay | CREATE | +3082/-0 |
| js/game.js | showToast | CREATE | +3082/-0 |
| js/game.js | spawnBurst | CREATE | +3082/-0 |
| js/game.js | spawnDust | CREATE | +3082/-0 |
| js/game.js | startOverlayMarkup | CREATE | +3082/-0 |
| js/game.js | startRun | CREATE | +3082/-0 |
| js/game.js | syncMinimapSize | CREATE | +3082/-0 |
| js/game.js | toggleSound | CREATE | +3082/-0 |
| js/game.js | tryMove | CREATE | +3082/-0 |
| js/game.js | update | CREATE | +3082/-0 |
| js/game.js | updateBestUI | CREATE | +3082/-0 |
| js/game.js | updateBoardStatus | CREATE | +3082/-0 |
| js/game.js | updateControls | CREATE | +3082/-0 |
| js/game.js | updateHUD | CREATE | +3082/-0 |
| js/game.js | updateParticles | CREATE | +3082/-0 |
| js/game.js | updateSoundUI | CREATE | +3082/-0 |
| js/game.js | updateTimeHud | CREATE | +3082/-0 |
| js/game.js | worldToScreen | CREATE | +3082/-0 |
| js/game.js | writeBest | CREATE | +3082/-0 |
| README.md | （文件级，未定位到符号） | CREATE | +126/-0 |
| js/audio.js | DungeonAudio | CREATE | +375/-0 |
| .gitignore | （文件级，未定位到符号） | CREATE | +6/-0 |
| assets/fonts/OFL-Cinzel.txt | （文件级，未定位到符号） | CREATE | +93/-0 |
| js/maze.js | carveMaze | CREATE | +435/-0 |
| js/maze.js | collectFloors | CREATE | +435/-0 |
| js/maze.js | computeDistances | CREATE | +435/-0 |
| js/maze.js | generate | CREATE | +435/-0 |
| js/maze.js | inBounds | CREATE | +435/-0 |
| js/maze.js | isFloor | CREATE | +435/-0 |
| js/maze.js | keyOf | CREATE | +435/-0 |
| js/maze.js | makeGrid | CREATE | +435/-0 |
| js/maze.js | makeRng | CREATE | +435/-0 |
| js/maze.js | random | CREATE | +435/-0 |
| js/maze.js | selectSpaced | CREATE | +435/-0 |
| js/maze.js | selectTorches | CREATE | +435/-0 |
| js/maze.js | selectTraps | CREATE | +435/-0 |
| js/maze.js | shuffle | CREATE | +435/-0 |
| js/maze.js | shuffleInPlace | CREATE | +435/-0 |
| package.json | （文件级，未定位到符号） | CREATE | +17/-0 |

**.gitignore** · +6/-0

```diff
--- /dev/null
+++ b/.gitignore
@@ -0,0 +1,6 @@
+node_modules/
+.DS_Store
+Thumbs.db
+*.log
+test-results/
+playwright-report/

```

**LICENSE** · +21/-0

```diff
--- /dev/null
+++ b/LICENSE
@@ -0,0 +1,21 @@
+MIT License
+
+Copyright (c) 2026 Dungeon Explorer contributors
+
+Permission is hereby granted, free of charge, to any person obtaining a copy
+of this software and associated documentation files (the "Software"), to deal
+in the Software without restriction, including without limitation the rights
+to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
+copies of the Software, and to permit persons to whom the Software is
+furnished to do so, subject to the following conditions:
+
+The above copyright notice and this permission notice shall be included in all
+copies or substantial portions of the Software.
+
+THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
+IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
+FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
+AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
+LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
+OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
+SOFTWARE.

```

**README.md** · +126/-0

```diff
--- /dev/null
+++ b/README.md
@@ -0,0 +1,126 @@
+# Dungeon Explorer · 迷宫寻宝
+
+> 课程实验 · 第一轮  
+> 一场提灯深入余烬地窟的程序化迷宫远征。
+
+Dungeon Explorer 是一个可直接在浏览器中游玩的迷宫寻宝游戏。玩家提着一盏灯，穿过由递归回溯算法实时生成的地窟，收集每层散落的 **3 枚余烬碎片**，避开尖刺，找到传送门，直到抵达第三层的 **余烬宝库**。
+
+界面使用暗色石壁、暖金灯火与古卷式排版，游戏画面由 Canvas 2D 实时绘制。整个项目没有前端框架、没有构建步骤，也没有运行时外部依赖。
+
+---
+
+## 快速开始
+
+环境要求：Node.js 18+（仅用于本地静态服务器与测试）。
+
+```bash
+npm start
+```
+
+打开 <http://127.0.0.1:4173>。
+
+因为游戏使用经典的 `<script>` 文件而不是 ES Module，也可以直接双击 `index.html` 开始游玩；推荐通过 `npm start` 访问以获得一致的浏览器行为。
+
+运行迷宫生成测试：
+
+```bash
+npm test
+```
+
+---
+
+## 玩法
+
+- 每层有 **3 枚余烬碎片**。碎片集齐后，传送门上的三枚符文会亮起。
+- 走进已开启的传送门即可深入下一层。第三层通关后远征完成。
+- **尖刺陷阱**会扣除 1 颗生命和 50 分。生命归零，远征结束。
+- **红色药剂**恢复 1 颗生命；生命已满时会转化为 75 分。
+- **金币**提供少量分数。
+- 已探索的区域会留在小地图上；未进入过的区域只会留下极淡的空间轮廓。
+- 生命、分数、碎片、用时都会保留在侧栏的远征状态中。最佳分数保存在本地浏览器。
+
+### 计分
+
+| 行为 | 分数 |
+| --- | ---: |
+| 拾取余烬碎片 | 200 + 当前层数 × 75 |
+| 拾取金币 | 25 + (层数 - 1) × 10 |
+| 满血时拾取药剂 | 75 |
+| 点亮传送门 / 进入下一层 | 500 + 当前层数 × 150 + 剩余生命 × 100 |
+| 触发尖刺 | 扣 50（最低为 0） |
+
+### 操作
+
+| 操作 | 键位 |
+| --- | --- |
+| 移动一格 | `W` `A` `S` `D` 或方向键 |
+| 长按连续移动 | 按住方向键 |
+| 暂停 / 继续 | `Esc` 或 `P` |
+| 开始 / 继续 | `Enter` |
+| 音效开关 | `M` |
+| 玩法说明 | `H` |
+| 触屏 | 滑动画面，或使用右下角方向键 |
+
+---
+
+## 特性
+
+- **程序化迷宫**：递归回溯生成主路径，结合房间开挖与“编织”处理（打通部分死路），每局、每层都不同；出口按 BFS 距离放在离起点最远的位置。每层入口都会打开一间 5×3 的前厅。
+- **氛围渲染**：Canvas 手绘石壁、双层石板、裂缝、苔藓、骸骨、壁挂火把、雾气、尘埃、余烬粒子与灯笼光晕。
+- **视野与记忆**：结合半径判断和格点视线遮挡，提灯照亮周围，探索过的区域保留在脑海与小地图中。
+- **完整游戏循环**：标题页、三章地窟、暂停、帮助、层间过渡、胜利 / 失败结算、重新开始、返回标题。
+- **可复现迷宫**：每次远征有种子并在页脚显示；同一层 + 同一种子的布局一致。
+- **程序化音效**：WebAudio 实时合成脚步声、金币、碎片、陷阱、传送门与环境低频氛围，无音频素材文件。
+- **可验证**：迷宫生成有 Node 原生测试覆盖连通性、物品不重叠、入口厅、火把位置与种子确定性。
+- **响应式**：桌面双栏布局；手机与横屏设备切换为全宽游戏视野、靠近玩家的相机和触屏方向键。
+- **无障碍基础**：完整键盘操作、可见焦点、`aria-live` 播报、弹窗焦点管理、对 `prefers-reduced-motion` 的适配；在没有 WebAudio 或本地存储的环境中会安静降级。
+- **本地资产**：Cinzel / Manrope 字体随项目提供（OFL 许可），页面不依赖 CDN。
+
+---
+
+## 项目结构
+
+```text
+dungeon-explorer/
+├── index.html              # 页面、HUD、弹窗容器、内联 SVG 图标库
+├── css/style.css           # 视觉系统、布局、响应式与动效
+├── js/
+│   ├── maze.js             # 纯迷宫生成逻辑（浏览器 + Node 双用）
+│   ├── audio.js            # WebAudio 程序化音效与氛围
+│   ├── game.js             # 游戏状态、输入、渲染、UI、小地图
+├── assets/fonts/           # 本地字体与 OFL 许可文本
+├── tests/maze.test.js      # Node 原生测试
+├── server.js               # 零依赖静态文件服务器
+├── package.json
+└── README.md
+```
+
+### 迷宫生成
+
+`js/maze.js` 将宽高限制为奇数格。先在奇数坐标间执行随机深度优先搜索（递归回溯），再随机挖出 3×3 / 5×3 的厅室，并按概率打通部分死路形成回路；入口固定开出一个 5×3 的进场大厅。随后用 BFS 计算可达距离，把传送门放在最远可达点，并按最小间距放置碎片、药剂和金币，最后把火把放到贴墙且邻接地面的位置。
+
+### 渲染
+
+`js/game.js` 使用两层画面：
+
+1. 世界层：按格绘制地板、墙体、装饰、收集物、陷阱、传送门、玩家与粒子；
+2. 光照层：在离屏 Canvas 中铺一层夜色，再用径向渐变“挖出”灯笼、火把、碎片和已开启传送门的光；最后叠加暖色辉光与暗角。
+
+桌面端相机保持约 15×10 格的视野跟随玩家；手机竖屏约 7.6 格宽；短横屏使用更宽的视野以适配有限高度。小地图独立绘制并随探索增量更新。
+
+### 本地存储
+
+- `dungeon-explorer:best`：历史最佳分数；
+- `dungeon-explorer:muted`：音效开关状态。
+
+如果浏览器禁止本地存储，游戏会正常运行，只是不会记住这两项设置。
+
+### 调试钩子
+
+以 `?debug=1` 打开页面时（例如 `http://127.0.0.1:4173/?debug=1`），`window.__dungeon` 会暴露只读状态快照、`isFloor()` 与测试用 `teleport()`，用于课程验收和自动化走查。正常访问不会启用这个接口，也不影响游戏平衡。
+
+---
+
+## 许可
+
+游戏代码采用 MIT 许可。Cinzel 与 Manrope 字体的许可文本分别位于 `assets/fonts/OFL-Cinzel.txt` 与 `assets/fonts/OFL-Manrope.txt`。

```

**assets/fonts/OFL-Cinzel.txt** · +93/-0

```diff
--- /dev/null
+++ b/assets/fonts/OFL-Cinzel.txt
@@ -0,0 +1,93 @@
+Copyright 2020 The Cinzel Project Authors (https://github.com/NDISCOVER/Cinzel)
+
+This Font Software is licensed under the SIL Open Font License, Version 1.1.
+This license is copied below, and is also available with a FAQ at:
+http://scripts.sil.org/OFL
+
+
+-----------------------------------------------------------
+SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
+-----------------------------------------------------------
+
+PREAMBLE
+The goals of the Open Font License (OFL) are to stimulate worldwide
+development of collaborative font projects, to support the font creation
+efforts of academic and linguistic communities, and to provide a free and
+open framework in which fonts may be shared and improved in partnership
+with others.
+
+The OFL allows the licensed fonts to be used, studied, modified and
+redistributed freely as long as they are not sold by themselves. The
+fonts, including any derivative works, can be bundled, embedded, 
+redistributed and/or sold with any software provided that any reserved
+names are not used by derivative works. The fonts and derivatives,
+however, cannot be released under any other type of license. The
+requirement for fonts to remain under this license does not apply
+to any document created using the fonts or their derivatives.
+
+DEFINITIONS
+"Font Software" refers to the set of files released by the Copyright
+Holder(s) under this license and clearly marked as such. This may
+include source files, build scripts and documentation.
+
+"Reserved Font Name" refers to any names specified as such after the
+copyright statement(s).
+
+"Original Version" refers to the collection of Font Software components as
+distributed by the Copyright Holder(s).
+
+"Modified Version" refers to any derivative made by adding to, deleting,
+or substituting -- in part or in whole -- any of the components of the
+Original Version, by changing formats or by porting the Font Software to a
+new environment.
+
+"Author" refers to any designer, engineer, programmer, technical
+writer or other person who contributed to the Font Software.
+
+PERMISSION & CONDITIONS
+Permission is hereby granted, free of charge, to any person obtaining
+a copy of the Font Software, to use, study, copy, merge, embed, modify,
+redistribute, and sell modified and unmodified copies of the Font
+Software, subject to the following conditions:
+
+1) Neither the Font Software nor any of its individual components,
+in Original or Modified Versions, may be sold by itself.
+
+2) Original or Modified Versions of the Font Software may be bundled,
+redistributed and/or sold with any software, provided that each copy
+contains the above copyright notice and this license. These can be
+included either as stand-alone text files, human-readable headers or
+in the appropriate machine-readable metadata fields within text or
+binary files as long as those fields can be easily viewed by the user.
+
+3) No Modified Version of the Font Software may use the Reserved Font
+Name(s) unless explicit written permission is granted by the corresponding
+Copyright Holder. This restriction only applies to the primary font name as
+presented to the users.
+
+4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
+Software shall not be used to promote, endorse or advertise any
+Modified Version, except to acknowledge the contribution(s) of the
+Copyright Holder(s) and the Author(s) or with their explicit written
+permission.
+
+5) The Font Software, modified or unmodified, in part or in whole,
+must be distributed entirely under this license, and must not be
+distributed under any other license. The requirement for fonts to
+remain under this license does not apply to any document created
+using the Font Software.
+
+TERMINATION
+This license becomes null and void if any of the above conditions are
+not met.
+
+DISCLAIMER
+THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
+EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
+MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
+OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
+COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
+INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
+DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
+FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
+OTHER DEALINGS IN THE FONT SOFTWARE.

```

**assets/fonts/OFL-Manrope.txt** · +93/-0

```diff
--- /dev/null
+++ b/assets/fonts/OFL-Manrope.txt
@@ -0,0 +1,93 @@
+Copyright 2018 The Manrope Project Authors (https://github.com/googlefonts/manrope)
+
+This Font Software is licensed under the SIL Open Font License, Version 1.1.
+This license is copied below, and is also available with a FAQ at:
+http://scripts.sil.org/OFL
+
+
+-----------------------------------------------------------
+SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
+-----------------------------------------------------------
+
+PREAMBLE
+The goals of the Open Font License (OFL) are to stimulate worldwide
+development of collaborative font projects, to support the font creation
+efforts of academic and linguistic communities, and to provide a free and
+open framework in which fonts may be shared and improved in partnership
+with others.
+
+The OFL allows the licensed fonts to be used, studied, modified and
+redistributed freely as long as they are not sold by themselves. The
+fonts, including any derivative works, can be bundled, embedded, 
+redistributed and/or sold with any software provided that any reserved
+names are not used by derivative works. The fonts and derivatives,
+however, cannot be released under any other type of license. The
+requirement for fonts to remain under this license does not apply
+to any document created using the fonts or their derivatives.
+
+DEFINITIONS
+"Font Software" refers to the set of files released by the Copyright
+Holder(s) under this license and clearly marked as such. This may
+include source files, build scripts and documentation.
+
+"Reserved Font Name" refers to any names specified as such after the
+copyright statement(s).
+
+"Original Version" refers to the collection of Font Software components as
+distributed by the Copyright Holder(s).
+
+"Modified Version" refers to any derivative made by adding to, deleting,
+or substituting -- in part or in whole -- any of the components of the
+Original Version, by changing formats or by porting the Font Software to a
+new environment.
+
+"Author" refers to any designer, engineer, programmer, technical
+writer or other person who contributed to the Font Software.
+
+PERMISSION & CONDITIONS
+Permission is hereby granted, free of charge, to any person obtaining
+a copy of the Font Software, to use, study, copy, merge, embed, modify,
+redistribute, and sell modified and unmodified copies of the Font
+Software, subject to the following conditions:
+
+1) Neither the Font Software nor any of its individual components,
+in Original or Modified Versions, may be sold by itself.
+
+2) Original or Modified Versions of the Font Software may be bundled,
+redistributed and/or sold with any software, provided that each copy
+contains the above copyright notice and this license. These can be
+included either as stand-alone text files, human-readable headers or
+in the appropriate machine-readable metadata fields within text or
+binary files as long as those fields can be easily viewed by the user.
+
+3) No Modified Version of the Font Software may use the Reserved Font
+Name(s) unless explicit written permission is granted by the corresponding
+Copyright Holder. This restriction only applies to the primary font name as
+presented to the users.
+
+4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
+Software shall not be used to promote, endorse or advertise any
+Modified Version, except to acknowledge the contribution(s) of the
+Copyright Holder(s) and the Author(s) or with their explicit written
+permission.
+
+5) The Font Software, modified or unmodified, in part or in whole,
+must be distributed entirely under this license, and must not be
+distributed under any other license. The requirement for fonts to
+remain under this license does not apply to any document created
+using the Font Software.
+
+TERMINATION
+This license becomes null and void if any of the above conditions are
+not met.
+
+DISCLAIMER
+THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
+EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
+MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
+OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
+COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
+INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
+DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
+FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
+OTHER DEALINGS IN THE FONT SOFTWARE.

```

**assets/fonts/cinzel-latin.woff2** · +744/-0

```diff
--- /dev/null
+++ b/assets/fonts/cinzel-latin.woff2
@@ -0,0 +1,744 @@
+wOF2     e0     �|  d�                       �|�X+r?HVAR�*`?STATJ' �l/B
+��\��W+�J 0�F6$� �2�+J�%lWc������qR1v�[�<B�s6�� �o���3Ԑ1x퀱���P�ȪQ��e$ �`�����{e�1����)i��L\�˃��-�=���@�b��{l���sa���a!�!pn+�F\�8�ȍn��i��+*���x�����ڣ�������-�7������:I+J���+ �1���t��MߴFB-�$BKB�4B!B	��� Ml�h˩�
+�;��U+gi'�;�􊥾�Y����y<���s��FE��B��_@����0+�B���A�\�hl��eOw��#3�P�Z���Ȟ�{��BEx ��#��L�G8y��o[��*DR+,T��nVz^���:r���Q��L��忚
+p�Ac�$�`)�R�e���0��B�r�|OT_w/���О�p�^QĚ�
+��Nd"I�T,����$+x��P+ Y�
+[a���䊶Q~�å������ϙ7��݄ٛv�q�IJ@.����bj�ex?�S�++<9CCh���/�v7U�}+֯��pa(�[+�v��M�V=90jkm�����>A�{�	�ζ�.���{RZ +�+��>�	�I��Ǎ�	�Q��۟���b	4�����K�������W+�w+��?Y�@	�6��E@��{*T�����>m�@R���P���l��dY��7�|X�%�D�jm�ۿ�������v��qc��!�m˪�BW�����D�*L`�P���նo�־�`.�D:8�3pG�^�/ڙsՕ)TW�
+ ���$�]BaJg��+Ra	'@�%��$^��PX�3|Vt�=C��+!u�h���+���N+��`+&�tٕ����R�+���y��k����ڎqJ	�+�q$�� \B.݈�����]W�tA0�`0��`++��6�u�I��u;���+|�3TDY(T:s|B�* +�����J�HO�(�V@�!+��\E�-D)�8���:�5u" �!� n���+8��<�o+xX	LG�@����f�7�^@ m���E],U��Q��*Y7���f���,/Ric+!ƅ4��%� AR4�����h,�P�Y5W�*U��4�H����!��� >4��z��\+7_ѱ�h����tM��
+�
+���~�:+���Ȑ�*�!�.��Vf^:35�32ŉ�B<�{�C�����c ��;&Dy�+��
+e���{�{�+��mVX�W�f��p�K��aPqJ�>8���r�!+�׀����h *�sux�����8�1��A��ސd,���e�Ϸ��_�zOz6x+m��|��>���i�����O�
+�ſ�+�r����������|���(]3�v�i�(�Y�����+�œs��|���Ϡ
+�~vZ���Fc��r��Pc�ڧ�����
+��+���~8;8�%�����ɡ�+��4;p}��r|�c�%v3�\ֶӱ?�+�P�ֱ�1x��m����z���)N�o��	��B+������B0��bh%�3Jfe����+�_�R�Te{�����]p,p0�X+̅�Lo�+�A�6�ί}�v5��wPQ��m�+�s��7��{+B��{M+z�+�'-L�re 	��$�O`�)�(�R�� ���+�Ə��l]D+\�t��&&�}bxhG�������`i��t(|�hȭD��R�8NT��8:tQ����:�l+�� �T�����r�q�P%3��=�S+�+ڳ�����D��[�>>=����S�yt
+�bT"��@_�BwZ3"V&'OD��ym"�&S�l��L+�_@%ϒ���ݍ`������J�*�+D�z��$r�1���F��/,$?�`�Gs�*4�]:vd�����S�{�5ژO��8� AI�--#�(jY������,Gq)e�$�Ǐ~==�+R����+�����cl�+���������>��Y��q��v�Q�"++�c��7��G�>��r���I�MF��%�k�@$�u'�1H)L����t�`%�A�q��i��ob`��n��T�P���+_e��oژ�?,{���S7g�|���1h=��;���g
+~[S����
+��'��,��A�����y�",�����}�X�t�hEx��q,+�Wy�!-@^�@:+�-`1�J�������;Tl|*G��̯
+�U�9g��3�M=������gb�vR%+O'�+�L�V����,AG�������LL�(���,�#�8��l̄�b#��;�U:��D^�
+r�1+L>�����v��e��O/ގ��x`�+G�����
+134C:�j3]%�N�=� &#ʕ�vs��+���������l4&�`�*߁sʔlk��z@zܘ��+�k&*�N=�~W`�\��ń�h��O�S�s`"�ӧT���^l�s�N�O�)V���(��z}��9�zC�оʔJ�Y��.�?.p_��'PI.Wb[�j*H���N�L�^Yy���Y5�R~�
+�%���r�v�x��tao�-N��#��v1�����2���ܐ�4�x3�"ט�+n�q8�R$�4+�d�v�2�D���Z�!�	X-fw�V�����uCU�u���(�]+��z���s�pj��4%�{kG�dVx�b�)M�)w+�jD�x9[˭��2��M$��6E�Z���7Io�y��7�{�[0+��Ç!0����@�`:d���K'L�P���D�e���+=���
+�<����I+ܫ(�"u��6�{>I���Ci�Z��i��ȭ����ew�+L�x��q�Ty��@O��Ll�����ZΆ�	#�?i���JYf�`-v^'jf��nL<��J�w_i�};��U��t��B8°��*� �J^y&�
+}�+�!���>��kK�Y&�Ɩ
+���o?����9ɦ[׫�Z�"�Ԣ��?Ȳk�{�![P+�45�����N��i�pZ���Tn�1+aᏯ�9��e"�9�Eu��yE�V�T<�y%�+8��P}x{���l�F9N��J3^���Y�;�!O�2ZxԳ��GD֏�_�r �~�;�'~�ḣ��Af> U��33?�iᜥ�W��7�
+����	�q��6d�����hc�2K,}̆*�C�B�=<����e�g;+�G�a���
+�R~0db^�+5+{���+8����HD~�Cg*�x��( ~P��^�G��Q+�#��ڼ��@��m�9�m#��!|(
+��d��ľqG�'m+��ʀ�ǽZ��*�䃠w2r2]��+��y��?����:�Nom��5�g�+���2�-e]�<�^-b��?�G+�6X��;`F 6]����J��O++����D�夞�7�*k�6�S�+�t�7��q���?���o+\�!+��C��a���1�d��L���aA�� ��"$�H⠢�D,BQFr�[�� (�0I
+=QL<(~�BI2��+J.�*�̢�D��Z�h��Q�$�V<��ȒRJπ͸�$�"���W�����A��(�(��~��b�*1M���j5���D�k@ט\MZP��2O[�����Ed�n*�E�"�T��	1�B�p3��RZ�2�-��<9VY�aM�+�N`�����Nvͩ���S��r�~���$&�^ D�FD�+<
+BJ�oM+��P��ΈtVx*��H('���;��C��G��S�#�+4
+M(�q�zF�aa!�)�}�
+�&�I���+"%���! ��)8����+6�$ �Wi9�J�L�Y
+1ʮ�{�yR�R��I�w�)�����לf��ٵ���o��Ѥ�J��E��Y+�����~��)y�C��ɿ3�3�Lu�/���u���G�>l�C���أ�:�)c)���+2N�Α�T�+QK�z��E(L!�	IJ-�R�HU+ju)Z���MףA�M��7d|��ଭ��D��ͧ���It�t��j����p�!@���1��	}�u�9Id���+g�&�ᶙ�RIÌ��V����ߦ
+�.=� :+�z��X�&A�Җ�_/��++�8� B�+E�]� |H轌~.�>��n2^i& �T�0c���X�5�g��Z��o�5�Q;�uHt�}���5<x4A��Z
+o!�6d)�S��_i���&���a+�~� |���-Cw��|�n���;8��?
+��� ���λ�!�z��'�˙�z�{����t�7o�/漳Y���F�լ��nEz.�׫���K�(�V*/=f�����p8X8D8T8L8\8���J�3�?O ���瓒��Py��W�|'Y+l���Ɛ�ș!�������>	������+�����(mr��:=t����B���<�����w�z��]�sX��+���ǔ�!U�+�X��	h�o�������|�Q���3w+j����>���Bt!� �l��5�e\wV�?ȝEMq�m�$�{�YH^����œ��˟_-��0;(Dζr"�XO�9X���N���Q�J����\����3���e�/�>�+
+���\N���9K}�{
+F ΍��	+6+�� $ b�"CA$Qh���I&.�p�M^r��G>᧚��?���ɶb��|X�Q�"
+��g�+��ۀ�vrdq�b�\����0ˠ�9x �Z�
+���Bo�	�C4�2��+ ��_P��6uZ�zJ����
+����+��߸���#.ķB�HL�QPK_c��%h؎+ q�m�*��P/ ��DK ��+@~�
+w�G ������D�dE��������ץD�IH��)	"T%�p"EQӈC+�N�x	%�30Jf�"U3++�t�2�dq���+W+�|
+�+Vb�ReʍUa�JU�ըU�^�FM��7A�V�iסS�I�M6�T�L�c�^3��e�9�g��7`�ŖX�#�,7}�&�f�H���������������	D�B��L����B�X"��J�Z�չ���{xzy�  �}�%�]q�5��p�-���D�  ~&{� ��+���#A(d���V��]�0�%6�����Y#K�0�˄����R+�I�s� R��gx1��p��d�+��� ^.�<�;���L�(s~��>!����hW�ϟp��y5�bR��C�vF�&˥�F0��I�!�n��c���\"�N֦��s�	�|��>u���A�����`�| M+�����+X��b3��_+Z� �\e��wyQ,E ���'<.����+�VE�����p��"i�� �G��3 ��+�C!y����b�}��i��O �� ��Z� [vG��c=U�g+�k���y2+�@���x߮+;(�q�0��$q�����))�qfv��� Jb\�'mݳ"X�%��XN�h��3�+pu�,����n8�A�L�w�U ��>���돿6]������[��+[�N� � ����|��R�,�cNZm�-:n�m�[k�5�8�A� ���љW���="�IB���ۨ�&�sM2��g����&���2��VKZ��V��j��6��~9�K����}��v�݈�u�\�\r�9+\1����l+���H(h�X�8c�"T�0G�ċ�� J�4&),R�Y�s�䒥@+�|ƨP�\���E��&�P�S�*w���=[
+�m�]`:�KkX�Q5f������G���c+
+�v��j�}����+ 7������6�y?z�
+o3�
+��)�	�H8�$#[dL�2u� 
+$�GDj5��>j��J�M��C[��PH�+ė|R�9�DՄ�<�P���ow�[ 8���9+�+"�EO�+	��,'5�8��))�V`c	�]�  TC��!��+v�@&�^�	��T�.�)�B"q���(a�E�H����m8�:�2�oI_D��[�{%gD�^�KύC�!�-�Îi�R���<D~8�+���d6s�ڮ��=-�1��^�Pɻ�&da씭+���DΏݟ+��^E?6Ԭ�*1i��A#�A����|6k�]ȡ�6�s�
+�aOa�X%��a�0�+����uD�='���4[���xof+A >��K��K`,���ir!Qhm�coO��SJ�����=�=3i�@?�j�{��J�B��
+�
+~"~�g����?��s��`Ƈ�
+a8;�+#��'
+8�$F�+C�H!�8�n���0�hM+44�U��K�ǜJH�7�uB�
+A+�:�Q����{(2voƴ@=P�h��8��!��K��{�@qI%L�8�~�@��̮+]iq1bښ ��8�|Ű'��ޟN�(�<���u�C�"�Ʌ�^+;�ޠ�8*�6@�1���f̙f��e����+R1��$�!+������?(����0�+c��KP�bC������q� (���D�gO���X;��6�7{�7����=�C[�p6�ZsH��sn�ɷV6�D���++�Q�Ŗ��N�+�KS6��`�_TG�i��[�G,&�xp������#^�=+N�A>�&>�b�=��g��َ�_����ܭ�Po�&���z��rƏC�v
+����[��X
+����0Bc����=;��ǫv~�վ[�-�Y��׬��!,�J4��l���G�P����,
+¼��m(���������v��Ko�\�.넦��,)M�۔�Vj�JH^����&�5�WcB�|+�+�Wc.t/HW����1��ެ�R�7
+	>[j�N� E��u���t*�v�s*�D
+��] �%�aH71R�5?�&��#$��c��Z����Z@H o^x���gi��q� (�a�C���1�?A��r阘ON�+yӅ� ��.q �<�g+V-�݌�+��x�m�ǉlQ+�>�39�p�,��u�r���%ͪ�������_�o)�M<�Rf8�����3N��G�}}F��5!�6���緢c�i�f���V�;�����ɬ'r�*�򌿏�3`X�Ov��_��҃0��Q+�����6�H�i�����y�`�+��iMd��X���o��Y*B�|]��g+��˽fF+���*}W�p.�+��~`z�(�5S���*�4�����<�R?�Z�u�C�m}�ƵlE�;�y;�l�����&���$cs��m�	�	�xK�����XE���w�E5µ��X6K�Z)#��l�lm`���iҍ�T0T\�08�|]@�F	A���J���оm���%;�6+w��r傠����&��{Jr���o?�޽f�i,1-�+[+,����D����U��C�ᒓ+�u?M�ic�m@�:�!\�P�ܷt�N�=��
+�a�ɔ4;��Nm�
+�rF +ZYe�U���`t���C�'���I�L�S�;��Q��U�Ò(�_4�k�%�z�=�8����P����ꨉ��5��V�z 7�Fh8EvT=��}�+�0ź@��S<c�YZj!��Y�D�[+��,���>�M��\?"���&U�x���T�֍�8fC��\�M�&���MC��+E�����s��dP��؄Y����n�q��+bHw�)���_4�|��(�ʛf}s�IMG�2�?�ː2K�>��I�%�y�I��q��#_�D�6�}�'�|��:+���1Cu}��]G�@�QQ>8څ;���ݞ���e�>�i
+~&��6�5�/f�ګoܛ+G��� �+1w`[�PI��4�+���χ,� {�ѥ�N�!�l/e^�}�tG���s{�`��ḭ��ҍ+H횒�`�Y��͓!��ED�������x�d]��Z�Y���ji��fI�k��(<��h3MS��t0+>�1a��B%^�S�������1_��{ji��٠�c���Z�ޔ���I��@�����Z�⤌�\&5��pڃ��q���َ�'�(�>.��yYS�%��讎1k+\�����:Q�+�1'���쬆�%����⶷�o�E���{�M��α.!�S�m�cXv�����[���@p��Ӫ��Y�M�pҡh_��kZ��H���k���W�7������tT[�]�S�B&A~�+��]��hJ]�Ui�cv���Ԥ�	�{o�eb'�X0�*q�4,[g�C�Z��4[���U�9c%^ٟ�l�j�'˼x^��|�N�f#G�
+�\\���͹�i�<$�s��/ �q�A�ID�6;�U��ew�ߦ��[�� J��V��l�~��B5g+���+�u�ۥl���,m�n3Uڧ�+�+�ɚcTŌ�k�d�Z���c֖/��@$���Id"D9�+J[b�~�!��W�����rK�7{#��e�����'�I+��۷�����l���H��;F"C]�\B4�]���߽���3jskM�ѽYA����˹њ:��� 
+���������P�\n�s���A#���������Z��sG����)9�'/n��j��$��{�!g��2��v��0I��nD�z>��V���Gsm����.��Kgq�~f����{H_|�Ic���Ц�_]��N���k��b�#W�p��$+\��g����Rqq+"r��ւ!�$��d|�!xSy�d!O�Ы�F�0��.�"��+�.���P/a�݊SU$��<��'A��+Ӗ��(~����B��^�&|�x����Sj�4?���Q�.ө�)�P�K�մQ<��-��o[�?l����wP�+����t���>�/+���y+.�)���hn7a<ҧcL�+t.�-b�b�zx�(����f�2|<�I���ڨv�g �m��%�B�_�γZ�y���	k�{'��o�&6o��V���b�࿸!�x�[iS��m�gJ6%'w3��Z9%���}�?�#�[j�n抻n��B5��q
+}o�K+J%�����V�T�<��X��?,�+G/��6�Ū視vDu��I�ɠ�uhlK����%���k��}�p+y�� ��6�Dd�7�{�Ҡ���RbhبT����V,Z��.��j�t
+��a�b`($<9�1lY�����Q�XΖ?N�}��{�<!�cR�����+<�U������eJ-�ʊ1y�<�0�jD��<F+b���<�i7& ̃�G+�.]���3�	�^�>!�>���Lh��
+���#�m!+Z(E89E��0�
+m)�ɉ+�+�m�^
+JA��b47���z�Lu�Z��Q�^[�K�Z�
+�Lpu)��~Ѽ�o�cEu�c���C2��s��X|�isaɆ�������~���s��8�TT�f���f��Dġ1p�r�rrs�,���iSaц�������n�ags�%3l�G�qQ�L`��#��g��'9eOd,_z�f�+[v�&X�~/������b� N/j�H'�׼���-�*SC|�/�qK��V��y���n�6�Ŝn��ܪt7�������K��b����I� �W��.?×1X]mC�������<+�5q,�4ƌ��+�5�p�������a��/Oڛ�-�.�7�+
+\�+*��+���Y���-�]_R�oF�.��uL+2�ɷȔ�K�uu*Y�����70۶�+�Yw������+�E�H���_@���$�?N�a�+��+�K%}/���_�s�[����W4��/�cf�`JKSbe5����l)f4.N,+�O���Z
+F<�eaM�^~�R1� ��I2�P�����ۛ���F"?ÇA
+ŉ���B8���1�kX�#gBå0ځ����@���2��2PJ�8�5Ҵ��dk�ukj$l8T��s+��n���/+T���=��}32�v���G�6��6�55��ȕ�zb���9�<R������Lh�+'pO?y����[�+��v��ڳ^Ν��)�M����<�a��X��t
+��`�d�q��[+���+�m+��-4E�8dx	>+�P��H-�N����㡯g�Q&��+@��	
+�@["�2uZ2g����Tb5 �3�Z+�.L�vnqxF�eT���'	V��p�f��4E+��'�C�V�_�(�uI�Q+B��%�Oh�T�k�|ݖ�23�5�R���E��%����"w��8�!�7�*a�C)�m
+��6d�=n'��@+��.�=�):�QVoہ�လ.�V+���+Y6����֒�d�Gsњ�_��&�U��)��b�+5kH�]y���0IS��,�J#U�+���YYp2��*�]�����hNK��Mm��������^��Y>�Ϗ4<|�3~�XS��ʐT�~&���1ْ�f�wx��L8�o`�u+�g���ƒ��	�
+�Ws���^c����̽w������yy�����@ꗹ��Y�gn���
+a�22����������v�ׅ��`��B��[αL�ģ`g00�J7�����i���+>�=|��}ѴJ:���0��7z>��J�y�#7�'g`�1��|�jqy�W6O�AGm
+f{V,�`��1�6��E�y+p(>�<�r���j���N�}����E��$cg��7ڊ��|
+6�W��+-ݳRo��j�'��([Wʖ�N��>)�=��X3�~�ޚq�
+��-�`��vut�_b��p��\'~zj�~;��)3��o�h$M{�7|�� �g��"K��?�2�M����
+M�t2�9R����"�%�O���)9L\ه�?3�R�G(�Ņ"��h�g4+y��1S�%\'g�H�0v7���QN7���n����l4ETO���E�+��N���ޥ���ǆ�-a�̰)�����K��h��d�Xx�ɊH��[�#��?͏
+�Y8�LzG���F�k��>X�34Ȓ�aEVN��ʜ�Y5����(�1�s�r��=��Ԟv����Yu�\�]T�$#{nYY��%ΪR�X+t�^:}��+_�)�-~D`qb�ʿ& 7P# h��<�j�D*���"������򻁲{2�Dΐ;�%.^-�]̻[��@���|4.����l�~$�����.�'R��)�J�0����:������C["���9ǆ+A�d���(��u��+~;�N_�|�%0{G&�D{iN1�?@�)5�*��n������f��ݑYl���Fg	��C�ݜ�<A�Q	˲r��UZby�;����
+�\Y�9�B�1'�(vB���	���+�;����mQ�@����B0+z�H��:Ƿ���	D�{����mfH��r�T�����c ]T�����'RQv+����J�
+K`��Oa���8by ��+F�qf��q��X��p.+o���*c�R�'bx�
+g��O9��V�ُ�S�c7P���}RQ�,=a�:ZʴnO4fo�]���}�D���P
+���E��_<vGö�c�+���f��eP+�X̘�TQ���TB����y4b�=�g�.&u��o�0+~���
+�1�F:���A��
+4� ؀��+�1Dk�m�vIa<����E籿�Q��j+Sԥ��6�ð�+#{�+-��5)#}F~Az�D\�P{
+��+��Vһ�D����T�\�Ŗ�VD�s�[>���+�pE�����\|@��ٞ2��7�+���?����	Ų�2�T�����/~=��R�؀�R�Q�Ps�w>+�`Î�-��H��E-���$w�A��E�@8b�T�̨����]��)�Ǆ�p~���i=�A���VKix�;���#J�)>�j�}ި�����J�x��X'��KG�n�m��1B����+��-:/�0�&�K]�ӵ9+�+����O2`����+���{�JNP{
+��6�.d&��>��P;��ۉo
+�+2�^��^<��%o-���P����1.~�e�*á9M�2
+��+A}��<�x�m�9�W!����w�~4�0�Q1o��OG��ݪu�
+�d�`�Ω�>0p+�΅_k$���A%-�'Y�H$�)�G�U�Ш1���X���"FՒG3�-���9��Dŷk�6�#�,.�2��K~��@����Bө,��
+􂸅�;]�
+3gbu�+��#�F�	���gQ��}�y-��hʸʖ±�
+�s������h�;�~.��"���I}
+_�+��1���w0�88�{��~m�Z�w?�􎿐w�^�/�͠��nyNn=�N��+�
+�)+�a��cO+�?*����0j嚿�>�g���10t~�`)d����~�[>k-�*�\����/89��3�.��;��+#m~J.� UF�^`��nE��erЇ);7���Z��߹�M�i+Y���x@�\Tx����I��ZЧ�i/\{�[c@����$�k5H>:�LJÞb���>�q`��h��XS�t���
+��
+��d�Z����MA��&ub_�im+v+ɬ/�M�h�eg�F����l�:���E���4 �����7*��aJa} S���S��Bvk𰍥�V�$�Ʃ�3�}�9�;Od-�X��:,�_Zܔ51�9:�]jE�!7++p�ۓE��:Tn�ٶ#�"���kb�>��L=�qH��!(/-�8��+li
+T�YJ�6Kd����J�8á�&�
+�$�[���KD+0��
+6餀)�bg)��!��-��
+���ű�~Ԍ:SjK�5!E�Y��+�']���e��qsge3�0��1X{;�!���vK�x����8�vI>�e+���4�7Z���15ĝh��WXm`�z��J ;|mn��"vb{�2qѓ�
+_Hi�����U\,�T��3���� ����H�7�U�UEg%���������$�6.1S4�z,38]�q&���+b����}Ҍ@��'����~����,�-vDj	Sm�<b�����P��[U�:Y�8+7�˖s*0aʲm�������A���\<đPS�?^�L[ٟ�Z�7wz�.��l++�#1�vF3i]y��D�5K��g2H�W+��?y�U��r+�@�ҧ2�l+�t>3��P��Z{oE/kN�E��+�\;3 W�Z����9_k�*�/
+'Ĥ�R�re+����584�ʝ���9�-f&��s����`�gra�+��B�G[����Q���4�����j;�n�Z�2ƚ`/4[�	!u2[T�����UZ�%_�#�L��j��+�{lʘ�Rսj��A:���m�7U!U��B�����x���P��F�O?�?+_<?uͱ��U��s��+7��{y�FI�>�j-$���z�~ĺj^��Gv��W�І���>���)52+7�9�]�qs�2�;+�׎(�@��&?x-;-[�g�
+��ku?E�ֆ���1u�ވ53��e�?��J+ 9�t��0kZ��dυ+l��4�|W�;Z;��$'�%�;'��-�b�E�����s�Gd9�N疱�?L��n*�'�
+{�y��ߍ��?� L�e�a��=sт+�+&��7��� ��p�td��
+2�^�<\h�2��Q2J��?�]������jߊ�+��v��Q<�������q.C�0|y5�+�@͙�s�:PKP3���`�w;�:��F.��}�ރ5r_�q1��Z��5|+�!��,=��AW��#h>8!#��ؐ���׊��3�}Np�O�p���gZz"�A%��o��B�"\I��߃ʠ.(T�*d���ӝ�;�g�
+l�Q�t+x�9?"�[M�w�m������E-
+�3�sa��NHz?�O�+#�WBQEo�@C�|7����4s�d_�aWD~|m`{2������q�=m�(�I+�R�K�6p�p�$t��iڂ5����́�V/D�k:a��4.��I�RA�.�6U8=Ğ�(����K�+�|+��#��;f�P��	Ac��A���<��ȯ���8�
++=Nᲅݳ�0*��.�s�Y�Q�]�/N���U�m��0�,;iVU圤��Y������i#�4�<%�n����?&RJ��hN+~����"��$UU&�*����c�	!d�f�v满/�����'`ؗ�q���e��խ)�&~�w��%Xٶ��_<�9h�e6���u���FVl�ϗƞ*�R��Q+�+]��l����d� �'MO�=�Zל�l���7�ĥi��dPe-�,;��ig0mLFX�NO~7�j�gFP����FMڙ�1x�����~m��4�/j�y
+�r�~�ʦ��pk�d,���sK�R�bn�0�R}4�J�T�����+_X�u�H��n�	�tcX�q�G��z.���F.�����;���+#�o���VLbep夤�6��yf{��?�GD+�u ���G�[�Aoad�1��L��w�J�oMl0Vp3��"�Fz|2Lm�����'@#sm/���<��VQ..���� &�-�D@��մ�F���R��q�ԝ֛䙉���a�}�x�*��Z�l-�b.�B���fyF'���5+$5�sD�+���@������rG|D�wr?�#�"Ϫ뚟=$:\�M�褀&B�*"�v� \�9c��@�M��vj�+6*|<�5K_U�����a`�U���
+�wꊋu�v�b�ڕ]��YO+��Jk2C�!�:ͬX��D��U�3E���L]�ߐ�̸��:�zWȄ�X�ÚǬ�+
+!����Q3q�ī=���9��[z��;ɯ��5������-���Dٙ�4��.���ay���A�\���>a�@�IT+��N��Ʃ�T t ��Es�����}(M����G��S&>A�z+���U������8�os'o����"%�4ٖk�Zc�i��
+E6��9ĿW���_���3��]�Ў��H�r�Vu��� �%��gz���T�u`�	���8髠��i��
+`��1D�LDG�lc�	p��/%�I;I���c��aZpZ��B�t��� 4�<9�-$@��ǱY�A�B�^��\�փ9k�b��)�X�_l `˖��qxB+ ��LۺfhMکa�{�X�˶��g_�k��
+%�~�H~;&�ڃ�C��@�����&
+�c3UD�;B�y��	��^Q�e��hb�+aղ�5,v�U��dX5�ZPs�s�+8�����u힒��N�[�v��+�/�\ˍ�	ʌ�+J|[y�$�K<�77�o`�Q�쾓Ʈ��O/��ec��LelҲ~?
+��Y������o�p���HH�˙�Li6���� ]+ ��`8��~X �S�>��)�|�6;_L��+z�D�����Ĝ�h+G9��L�0���b!�`!~d��+� HE�p;��O`5?�VX)�+���\����6�b�+�Y�f�ɢ��#�O��:����|Q��������>��]���bv"���b'��\[<Ϲ8�sq&�⁼D �����⃤S&��������s�:mP�r}.�����p>�&��;w>������a��K.��\��o3��37��T�o��N��P��*˟�c�DJ����̅�zM��j��Iۺ�8�I+�W�k�/NLE'�'=9S�K�첆��U���Ϯ9'�_f*2�=�b@7|6���v�����y�9X���h�? �f ��h+��kn�Y�ҕ�j�gc���`!�i��sJ'D�$ #YބPWl먙�%�|p68�8]XA��]?8�8\~a�5@��^Q�AO��⌶zM7��6k%��~���2�H+$(�Lo��eL��e׼�y�O���v��+�+�	�=���T]�
+'k H��|�>��*2����T�A�+}up��c^n�t(���%y#8t�VA��j��	Y����#�zC�h�
+#}�Cg_��
+���1bG���[���X=��r����!	�����c�- O���+���5��n�ĘG��5�F:��ZmK 9>Z�;v����*�iHk���*O兼���
+��ꮽu�n/?ʹ˳�N�3�Ϝ����?�: ]y�쉳W�k�m�~��+Ldm'�i��1g��z��g���h�^ӽ�+�בϐ/�?8b��9�ŔU�͔G���b[�]���0v{BM�VQ�QS_�D�`Z-��BO뢽�g��1X+/����q�q�q�q��?&���\�<˼̼�"�"Xf���	�S��md�cf�e_a�b�� '�S�Y�������r��\?��;�������'�y�������x�y'x�x��+��/�G�|+?�_�o�����7��O���-T-'� 8/x!$+9B�P-�+�B�p�p���؀��y���+x'�u�������H�^\$�O�o�_/�%�8����}+��.�\����m��aF �CO~�n�1A��0���f�+.�~��{om�}+��۴r�!����ըzC�3�c+��u�|�ٴn+ȋ+`��("�\+w u��f?���:���D Z��9[���˱m���BY}��,�0*���cd��Y+
+���$B�ȤF��I���!Ď�-]+�i�f�p"��k�.a�����+�%P��G�%�3`��H+�
+��C �.���st���Fԙ+?��xL�$޾�
+���������Y� ���)�)�a:��+���%��߯��᧫^��}��{ j�������ͮu���qҲf�_k6v���w��mד>e�Tu�<���$�(]���;9�k>�$���:T��$��I�q\�)�g�,L�9PmL��CX�6i�4b�"V&�M��X&G;{�i�
+Vh�oz��@�(ig�jAD�+w��}FOZ�V�`��9�T
+*�+��S�:��r=�G�Z&�ɔ����-+����s���ø	�"��v�6)��C��x>��E��~.l�[�5���x=��>]��+
+�;k�m~��b���@�T���+
+̊�c�`-O=N��P������(��Qt��+�%��޽�=�����������kΗ��Y�����+��d�8��S+������e}�;�X�G���Ʒ�Z��+vۄ�����!S�+'�WR��6d!�����u&�+�ʅ	����KO%�%e!;��9<d�0��7�N*���ֆJ+"A��z<b����&ZT>qd��!�XT�����+�2_��+]A�h�I$� ɛf_	iMi +����o="L �d!�������dmA"�jΒ��9I͒V��+L��G'�`!��>�#��p�GK��^<:#�ڳ�[斦���E�Q��D�ȍ�:
+ހOܩw�[�1���� ��<~��k����F�i5E�
+>а���<i����\�R�+�� �pZLH��0��I.G���I���+3 +Sٟ�a�A�+��;1qs��_�2�x_[�)��g����� �ⓢd2`�m
+��`�x�sj2��;x�qGZ���V�-��)��@���B�D�?����8Lg����M��*%����#^�òzt~��-W3�Y�=���Թ�KL2�����+;@��X�h�+���m�,�%b�y��5�LS���q!����@�Ľ:jC�j�r�ê�AV��|:A/.�I�5q��������[�=��z�HP�6Nx�7;��T��M/3R�~�o��E���{:	f;z,
+o�<����Ȁ�Κx��d+M�;��+c�k���E]r."'�$�L?+�m>+K�o��LS��\ۀ��g+uo�=f�%��:���-m��$�/ݧ=�	Ѯ����;���+�MS@b�")b��}@�`!h��u)P��>�?gI���
+nv���r��Y��{6ȲLH>��_�n(jX�nka	�Q��Wt~$�V�+��X`f0�.��+��%� (�7���;#{v�VX�� +��p�B6���0�,O�F�922:���5�(�'�po�>}7�Ff+�����&���i͋���ʼ��:o�F�����xGK�&����J����E|+�TӃR�ɐ5�W dq$���Ą����O�o<x���ˌ���B��������Ζ|
+�`?��]x ��G�#p���a7u��*�bh�����+wA]GGwUNn�J&������i+x"ÿL#v�'�+Ԉ��Jyt#��J����Tդܦ���K"�Z� ��u+ێ�۽y�ӣН+Kp�����Xmu��9M�J=+z���<G�.�++�2-}����%zV��U�Q[v�;p����-��i	�"	�+��*���LG��
+]�')�o+����7X�,��X��b�!�"�P�����*�Ċ�+@���P���7��>n��_�+� �MݻJT���+s�9-�Ӵ��"䛈�S��*r�^�������y�Sӡ ��+�d�?	��{�`0�(�F�|��N�mgq��i���������$=C�Z���Ҩ��m8k0����dZ��u����/��->�i�����R��l���w��f+
+ò1�u&��|++���Y��}�j�+"2��U���
+N��
+��+�'o���&+��2Zg�2K-���~����=j���N4	ׯ��9�qˮ��5�e6��k?=&�h�������<��p,�Wt�û-�C�.�+No~hͼ�v+
+�2�0�	���}(��|�ކ'\��\�i�pYǪz�;C�E@�	�̜؂v�+��D�+D��+J�ﶃ�"�cنƻ�+����
+�Ȼ����i8��7�	��B���){��i�w�
+������S�h����Ja�S2��͎�'F�.m��Od�:�ސ��&��9L�����z���%pT�~~z%�%�mշZev�����ҽ�p�Má��v�i�� �~H@LxC��4+��p��9�����7���y���m���ww��Z�e��
+�Ӿ�{���m@Y6�x�a$�BK�?o��|ᮓeY؇W]�l8ԟ|�dY���ѩaM?'��<�0�Zʐ�T�z�4yU�	���{���UM��wK�B��ǎ.��P��xz���&��pcy��#��N�&-������9쎇] zŖ e�����/}+�c�]���>Ƨ!�
+�x�4x�H�"KF��h�T�]�~��8+�����:�
+�aȑ�p=/����hZh�+��c����x�:���::y�!�\-��bf��r>m��'ެ8=Q���x��C�vG(1�Vb�j`�8�d}�[b�j�U�+|��F�kPuj��58veU RX?�|>����	����������6����sf��v���?>x{_�&��{0v�3��A ���s�+�����:�����s$��X���Ffr\�y��-�[��W
+��W��f�)�Ͽļb%%Q�4�v�o��x�������:Ԓ��b
+󊶊���6X�پ0ߒ���޴�ӑ�l��da9[���[�AK�/��cG�܈���^]!�NzH�5�rƄi��)aȬ+����t
+!4N b�A�H�|�Rr �v����?��{c��ҍ�)%��)��6�
+��w�w�{�����5���Ty��gI�',�B+�3Y�"B<�tİ�����rd�t��4�y�z�_�-�������rm�
+u��X��uq-��}d׼'
+"�ޠiI-a�"\��'���ۋD=��� A�j��l5�}f_D��@�G�+�b��
+�`��Q�n+9+�}`E�+2/��H�I#������*�Ղ8 �;uq����M����/k���7��l�]_aKd�(�B�zG�E�:%.��X\}G���
+����i2�I�։E54��H!B@"�]O�N�_��+)����y m�S��"�p4*k	?�b�� ��C���b�K��ؙ.�a���8Uw����"Q�����b��"J�,��znu��N:�G߮mk-�Ѷ�-#"{��+V�^�bl+���Y���G�Ȗ6+ ��s�� ~+DM��`��FS��݃M0D@V,�F�(1++K�ࠎd�xa+��ݳL�� T��gBPiˠw��K���n��e"ff]�
++,��T�	"Z�o�#�7b�G�+�?��t4+`�` �++a7�Д ��#
+8:5А�ft���^O���4ӒZf�[ǎ��F"�c��~�#b2�z�'KV����YY�����WppX� I>+��+�ľ��w`�+��1F�ʠ� �D��
+��+�\@z�?+�
+&G�I�ʨPcQmM�/���AQ���
+�w�<���-��F�����+���i�<���t�>V�a2�_jE�N�s�/��^@��%� Q�+�� ��8	��5�y���I�0B�+M�Y��rZ>��
+5�m���
+}T2��U
+�]����G�}xd��v�Ak&G)V9V��ƙ7׊�B>�b�Lh�����K���+U�:�1����+�Űd�~0�5\C,�.e"&����J"��:�ͦY~��'O�
+@�X����.�'��e�}���z�g��{+����<N/>�ɍfӶ�'�pnnԧO���
+�k�m���+t��Ҝy\�
+zj�g�;
+�1���)i��FO+k�f�ܕѦ+���n��4����~NO`�H�,u�߸��up+����pB���Wʥ�<�}��=���@�1�Ex'��2�-"�n��]�z�Y"R9�V6;c�}G+Llb*��+�y�"p+K֝�>���aU*��cͲ+h@E��Tg�A����e�PHf�+�F	+�n5\I��U��O��j�ݾ0��+Ba
+����>�;+�J�^ܚ��S�#��g[X���P���o�c�D�whZ�,�:�F+�;��ש*8��8�P+����, ����X�w��3�PW�_��� ��d2����If�+�~�v+�!��]����9�A����m_ą��,��xI���/3�d:�ql8�\,���K�av��r!�ɡ�o~�����ݳc�
+�S�AL�E+���qD��$�Q޹������v����&9��k�YnwI����@�C�+I���P
+� f�Lk*��G���hw��wM�p��;"Cv��è|��M������~��o�k�AX���p
+�����l�^̥+��2�+�P@��M��� ]�
+�p�����BZ+���AUu�8[�ݔ�є��+�"�}�P��6�V�T����[�
+�?�X%#��b˸m��+���C����XՆ�̸��*��sFm�}�_Z��l�S����أF~���?��|_tN���\��f�eL+[��2%����z��BpeB$%'o �GEAJ���e���	QdZ�D"�Je��TJUT�����n���l�g����r��t��f��e��y5������`
+� �<i�e�1"���+���Gk�ݙ�����"
+��&�a��
+����T`"�=�v�~޲�f��cR�!�{�4*:8@B�I�[�pO�W��
+����Iz��^���&қB�i�	x��������ԆF+��>� !oY�,J2��V����;�=`Nvۂ��#6��مa� $�^t�!jףFd	+h ny_�ۜ�,����9q挢�r����e]D�F�W�+�oJadk#�ZuN�a�l�+o�qvF
+��:��r�+�j ���[S��׮׬��P�-��/�j�i�y��E*���2_�Ѵ��ݣ@Q�h�b�Z=+M.Zɝ��*��5�`�i� ��1"���`�
+}��`e����ލj��Y�5�쳹�p�qƧ��B�]
+L6���e�ٶ��P+a��m��Ց�}���˹��H�:��+y�+���V����W�]����(��_����R;-�R�WI�-�4��U�+A���)��%�f���g���+u�-Q޴@*�h�R�V���(�ᚄ��4]���m4��.GƬ�9�"��p��⍀�+����'S}a��j+[�E��X1�`>�$�l�D��
+WY�w�a2n�qN�	|w���K����	y+�TV �:�^��?�����f��-�3g�N3�f���uR���>�W앵~˨�:%�X�?�����u�����/�Zm����:��-\S�$�ۭfv"D"+���,�
+��S
+�J���/�48h�m9=����m�"i�����nܨ� � ���֧6y�ۍ+
+� Ȭu`@�Ob+X�+\�.��'
+��vh��l`�Q+/ij�9��flAߐ)^V�p�JF�KI��pYj+�w�0�$~+�Zk�rJ$S+)ԫ���T�@��@�8p�>��>��KY}f+��{ގ��J"���������O���*<Y�o��2���ٖM���{�fX�`���	�&׵\��%vSL��a{��i�k�P����O�9P�@�8"��+���d���ki��n�
+r�*���P��p�4K�-�*m���Rb�� �#~�0�|!�VĞ�V+��6U��+�ڛ�3���iC+�l;1��w�QW���/�<:i	u��� �F
+5gm\"
+��f�,��7��h��+V���U���
+��]H��&)�9q��B L��L ��,�a�D��:Ծ�)H:c�N���]3�2�6A34��2`��W%��.��+��jNM�B~k�X�~!ˌ�+W� �+���LQ�F�I�|�V�'y��{˱��-p�I����Ȯ�ίv�h1�*�'�nwfZ�Z���-*+����re+s����W�)藠}D.�a��
+z����62(5������^���Qp�B�nt�#��-([� (�#C�@<�G�&�d+����5J�&��X�+�t���0��Ly�����-�%9�+ֺ�e�����ˢ\>�g���2��o�mj[��th�vh�FG��&HbR͊���pċ4��<.M Z���T�{�[C���{�Ա��x�ՎM9�u���u)�.	��5@S�@��"Y+x�����̦�^�k;W�8+�3,
+q[C?_�d�t����
+Ŵ8$2�D�.�#���cɠ�65<�@����y�&,�3�����7�+��k؀���	﵂4c�qr~I�4�.�)#F@�<��)��$���XC�1�I��V�5f��i����ܘ���NJ&5ER �)�V�=o�'bD�m��}��M�!���c��'��>�V["���6wuR6"捺�Xى��67����Y�'ͩb�� �:[����" �4���M����j�@̭W�J�>FR�+��W��V�=*����+zX�������o);�S\l\ض1��B
+�-��������C��!4C���O��"4���M�q{i+����x *5����,�{�j�~cwܐf
+BԴ�@,�r�O�w�
+�	k�^��ȵ�Bٽ#++����+K�,�E��M�'v��D[���Z/%�zǖ�+��{�͛h����r�,��6��`���B5��S�I4����W�$;��O
+[�?�/�m�qz�9�zH�j��	{;��M-�hA�!�0��g���,=pO�;�b�7aŪ�T�	s䛙1�d.����0�2n;�v��9��Us�RK����%��k��(���^w/��Qǘ��Z�J#_���E
+�N�:p�+��*���P�Ѣ���b0(��8�1z�C9��'Iw�)S�׼YR�V+
+�
+M�;������x�oe�MNr82��go�W�a�?�b�
++�����V���9��L����ckӬ�7	��]u�+呛ZҮ����+�ڱ����!m2HJJ\Sّx2�+���.����pȻ��l��1�94�#a	��}�lc_8h�H��V��W,,|f-��bu|t�}���w�~mX-0�>g�;��L�=Wr�9BO�iݶ�8` a��tE��x�e�X�u��+��IB{>vI��+U�� 	���Iя�]qڊG�ލ��ߨE�y��ܢ �ԍ�.p�`�~0.k���-+?��������+�	�T�+NաD�x�s�G�N�rwjU=�Z��Q����s2BsO�+;)9Q���+�<˦�r��6��Ȁ\��+�rp�.Hb�V�+p%�im�� +�Gs�ix^j���I�4M�AXM��_+�D߮`�U�왽��k�h���ݰ���a�Em���>K�[ig����ڨ�G+w���:]s�'�+y��K�!�gd18�+;l0p��96~ )����Y�r����K����
+�QB�{3��@2��1�v�1r+��ث�rP�pW���}Es4#�Cb��qރ0�M]��r��.<�^`1[�m}+Q�V
+ӦY�LE	��<lPJ�U	Ia@_^4-oW�X���^ς�d���b�����\�ü��4�+z��zlT�1�ҭo�dttƟČr1���g�e���o��VʄY�r�d�e����%0�g����
+�Z�@"�W���>���cF9�a+ќ���M�+��7;����qM�"Oi��j���2�E��ȅ+V��J��V(��VᅁM���\i"<�y��Oȸ�'0�Y���<��u�U�K|$��T�q+��e	��sM2 e�@x��0b�蓥�eN�+;P�<f�M��(`pm�^�j}���������kc��X��q�I�.�D3��A�-|��ʅJs*���<��;٪�Қ�&��M839Q��F�ʤ�R4��nm��i��嘐m���9̵����`�܄�涪+.Ҩ�E/0�T"��f[�|����'�L+�=���i%�B���Τ�����#�i��
+��f��VCF�ο#�A0�3(�RQd[���	����&
+־���āxR	��Y�d�b�d$+-+�͉)��@H&L�M���D�,����F'��T��8���:�j�b����$d�0U��2Z�.(�\�S$n��5��Bm:K+�0hw��nն*��E��
+�l
+�)����E��.�@׍��������9�5���[QbV2���#��V{U��W��jͧ�K�-Ұ;X#�n}�H�@+�'�x��.�m%����߼g��ǇS�;+N�����\����M�����)2>�+���l<�X>[l+���s�J�;5�h��5N�-[2�\�,Y?'|��ih/�zw���ۮ���=lɘ<XZ�x+s|��M�>�v+�b��@?� ��g�}�� ���+�B��H�w4e~w��u�����T}�R(,s�����Owo2>��?@�d��#I�(}���Νxc�R�����ʗ������}��{�!���T��!��,��1��@��ؽߟf����Ft��7���ϯh��=Fr]�P� ��= �3����F2�l�.��z���L�=T����إ:�Z@�Z2�LH+2��dr+�׏N���V�:�jvp�M\��TD�Z�n�7fl#�b�!�>j���+W:�_�L]�L�N�FI=A����*Qɓ6<�ċ+�^��g$��N� L�& �
+!O+t01҈�f&$,��v%��Y�_�Z1�	��$̳�\��?�W��^A�|i�35�c���f��F.-sF�4�Q�+�[aM���2�+�I�$Zs+�W��OhV"�i�>�qL
+{y��� <
+��I�r�.�tv	��!y�
+�+�nOx�ϓ-��+�g�k�:�e� �<'D�5�����Ҽ�!���hZ��)�E�+�X�I��=k�J��d�;z���+���޳d�
+++
+�+��
+!��H��(�X+	T�S�.tU+'+` �mW	�O��TQ�9;�{�{+��"�ܳWp�4�� ��U)!+�8�ňr%�.�J<���b���+>�!�܅��f
+Ȍ_�Jdm�0�����(s+8J�	���,O���U�V�׶J�9i�/^u���:��Ym�AR4���x�ޭ�Ű�T����tDm�AI�+���b�pp{�dפ���8HK���N4m'��E�Es2�+{��%���eZ�٦E���|�<�����_B͒<#އZ��B�j�-:%�L�w����4�k�*/rU$r����c�](]���P�i�/�\u�V	
+ߪ�W�}�
+�TM�W�j�s�"EQ��ˮL�
+�<V-���S皏|j�8/�-���n���d&�IaנI�F��Y:��qj-�8��!��:t���pU��g����b���y)_�B+���k�����s���"+��+��? ��n4p�Q�ѥ�G�i7����N	6� #�aU�B*3*��}�"��Qǜ�/}�k����
+R0�J�+�Dn�W^#cX�"�XO��e���`����e�_���CF+�蠋+��vp��~i�ʶ��R���jPN�#��b��+Hʸ�Ύ�g0ycz�6����iuN=/��W�����G�
+�.Ǵ��p��P:�������/
```

**assets/fonts/manrope-latin.woff2** · +641/-0

```diff
--- /dev/null
+++ b/assets/fonts/manrope-latin.woff2
@@ -0,0 +1,641 @@
+wOF2     _�     ��  _e                       P�@+�`?HVAR�d`?STAT� �f/j
+��(��A+�6 0��
+6$�h �:�p+��%c[Fà; �+U}ԪB<C���,$�f��99C6;��,"N����b�m�I`���>w��g�u��O�+<0��!�s�B�%�y���\O�����R'v���U+%���^u_�<�=	��*_�%'�<�k�>[M>/8+/�O�W�v��'�b���wZ_��nI�8����%Rf�pv+ |w;�c+��W�����$$�%y�BB�!F+�0" ð��xn�A�?<��7�����.�:���2x�� * �!2�1��1=��?`k��M������[�\i\�I�j3^��.7�+"����+�
+YBn��!���01�k�����+S��B^�o+Â�Tk����ޅX"��(����
++�b#�7���f?��PY�j��<B��4��4ͦ)56K��Zv����z��ILO&^��8��@
+� ���t�w��+0�D���t+��'pnP�r�6}$��S�]JEM0�h���b�Â��B)7�R�M����m�'�D+#'�؀
+�H>B�H+T��l��y��+��sQ��E�pu��y�^�ss�(p)�*݌�3��	+�?g�����=&u� �n9�%�$�&��P�Hq���r)l+�"HM��������`�%){��M�F��+x���[��hn�o��"۸�G$T�#LT�n2�.  �Z���;�w\b+F����8]#��mT%�:[x��~|�̎��+�ah���H�0�,^,K-r���5W�&Ѻ���AJǡ�C�F����i��H��M�����	p/��U(�X��U1�W���_`��2,�X���H�� * =����8%*9e�b� D+L6�0�C�Յ+�X��\u�K��+���ﮬ.��v��Է,d����u&��L��kz�'��g�(4�*�hr�۟+�����̪��,�&"0Yi�w}�����k�9}W)R�B)AB��^�Ø�?T�W��n��$E@@!��Ƶt�ker�G6�T{{b+�|1(��'��p+`#`+��+	@�c��,�L~��.�Ugɛ����w���q�%Q	���y����9(�M�P  0���{�)�	`  +"�`��n��`�!����2��m�J+#�5h�W��Vۺ�i�k\��+��08�lk�hkP�[��#�-y~�؅�0)�z��O�7���+ B�iQ]���oЈY.s��aH��U�+�O��)B�m�!�q�]�{�A<� b� #F��4g�+�Y�ظ�p�3��͍˼y~`���%�-D�_��D!�C8 "��t� x�	���sP����	!����z�}徬W��2�u��C�,�+0Z �Ϟ�c�g)���u�=W5��A+\��:��q!0L��r.�=�pNoۺ�`+����|2��"+����6! ƞ�+�9�N�||h���
+��7�"@�ڢr��\p��u���k��͚�se��6ݛ-�s)�˕��l�Y��j�M�<�-� �]Ӧ�����ɍ��ii��hZ�y:�Z�1�8��+%�Qi
+6G�����޳�Vn�p���Ⴈ���b�΢�
+�&�+H�':҄+���-ԥ�B�T�h����vAC�1�^
+C�A��Q�S+�7�F�zE�A�@�ǟ�M����aXN"�L6�ռ
+�m_k�L�r���h�SЭBĳ/+�W�@���Ӄ��lr�'�
+��U��#�&�B�)��4;;)+t֧�������7��	.V�q�L�:AZ?��ޛ�l�mmܬW#Lm䗍Ҵ�з��� \�>_�N��4u��+� �*��闃�y�3mӓ�{��S+DZU�|*�N��f�W�#k?��-��nkɲ�d��"�����ҦI�R�ߒ�a`�7__�����
+�u�]�q��� F�+��i]��IV�`a+Q��e\����[+S[*�q�;�kK�4��7�0�~�
+��\��i@���9DI�Cg�ӫ~<̍�{��*��;�'�X��0�x����ڶ�U7F�0����9H�"_��N{��T!��k9F��+�� ��˟��Q��r��O�+S6�ʮ�Ł<k��`|M+#%��	Qm�3�,wY�5�Dd.���q�˸y��;4�?�=�_Z���lq�X!G�%��`{og���\m�l,��@�. ���,Y���j(ȵvb��+�v<'��8��`��¶��=S�!������Ć�l����J\����'o?�  ����Q�T�4�ТR+�]�+�9M�+�+�gР�F�h0��y�>t H ��� ��~�' �% �	 � F:?�������++%%�P�hD�00�02���3��$J$$�\�%�[ˆM�4,�eBl�A(;;�F�x��$W.�f�)�)D���Q�j+�m�+V���R��ʔ�(W.F�
+R�*IT���A8���!��S��a��48"�1�9M�W0V��ϕn��R�N��n+ԥ+�;u�F��@=z��'�}��+x РA�F��4iJ�3�̚���e�+=7�h��a�A��p�>~� $�?XHI��C()E
+,�����F�(,�E�20��#���B�X�D�TGPIE`[�{�+��!�l"�W�n횪V�1ȦL�rcUH�T�J��j xH���
+�pڛt�t�`]*�1X�Jw
+֓��!%�DeԊ�'1�d��H�e�z��M��=E/�%v�e�=�*Շ+�b�+6+H��s ;ԕ�����d�
++��"%��/��㿬�`�(ꕀ��j+b��f���m��JF+P� 4y�,�7/�WFY$��"���>ԭ���-�a1)�mPњ3��ݼϸOB�w���%��
+գ\\"Iך�$�T���� ��w�[C�Z�m�RrFh�1����q���j̄�S�ng�{u��o��j#K��I/!Ce��.�%v�e�=�r(W٪�Z�#��q���+˳9Ls��@G+{�0�!g-�uR�g�T��h���,�񧐒F�p"�D14c���p���vF���G�VZ�P�`p6wGɦ�P�]��e�A+�=5�:�Q���eԶ  �x5g��ZFH"1	��j�6/TqAT(U�ΕK.��{q�K��ø����|����;OȢL!E+Y�.euqk��A�p?�.1�!�4�AY�>+֖Z��'1�H��+�\���T��+]��� G+�ӗrߚ�
+��2b�� z��/���p�k2+@��F8+��\[��:)ֳJek��+2�c#e�$;v���v�e�=�rDy��tWj�
+�k|Do��� 1�9��_�ٱ;���+҅�f�P~J�v�@5+�"J��q�Q��lNz J�WjtU)�q�ᗘ5g��Y��D� �E������p;��s��N�oփ�����$���L��{0��
+fOB񇋩<
+?yy�`�,��2$�b01��+���^⇠X�+?T�?.>/j�S�RB�>`���s=��㉧�4�A+u�9@�T����ۺ����^}+�܈w��6��H���/��p9�C](	��+||��y��n�Ͻ�+��FW8[�a��6�a���[�)
+�o�T�U�B%I)�t�̦^+�A����qA��
+�E��d�+��D1Z �� B!@�)@R��b{�O?C��LB%.��yL���t=G�����t���!}�7���K�@-\�e˜�3+��n�8�_V-�LS��0���Յ�.��&�8�+Q��RD��^�i$P8s򊅃,�������+�Ы�f����^��T��f+W�"���L��,�4�^%sK̇T��"��K��뵴������6�cǓ'J@:���J���w�I[�M?��[ntnu*u���de`�yt��=`�{��R㟘�y�hz��2$�}���Cu#�+v/RQ��t)#]�w�HS�3+9ܩga\\n���x,k��^��u,$�ҿm��?퍐dw�����Y�]�Ӧ���UA+�� Z:����F���S��DH����:�++>lƒҸ&ba+<n�0H'��0���$#��L[+�e�9��9� �;�u�5�+����M���7}��*�$��oY��Dt�J��Iu��	�2�Zh��7Aej��J�X�P+���P+�(E�O}�V�tv=Bn�����6zlW�~�XT�zz��21�+��7+CE�G��c
+��+K�b��F�����f2
+�'��������������j#y�f+��]Pm��8�x����&屈9/Ig�r�N
+��kv"\��J���YwM��)Uu��$�
+��t�ܟ�_���*V`dmF�J��L
+��|���Vׅ�
+�n|x���Lx���5� ���@ �����301���!�\ܼ�XAa�K���G�3�^�"�B%)Y�eS��1�jc�� F�B���
+��dK���\(*��9M�O%����Kek�~�z����b+� <˟�>�m�wr�	�Wt�+톛Ca�"عH+�TG�h;� �[lG���8W�f���b] 0D!B�\�  ���J�� �h`�� Gzn��v+��ko�4�Վ=U5\DS��V���b�q�J}�*}h�6`C�)�B�Rk��duz��vhB��';%�� ��$k���w+P�j�^�@�aⴵ0�?+b��� ��{ng�3��m�����,@ '����Dx��+�k������`�H���m!xEx����p]B�wn�P�d䔃�)C�i�M1��i,��u�$ɺ����!a�4�2��ȵY�-�l��v;�*W�R��uH�úB w,���.x�e>��Dbq�C��"xH.>|�O\����@{�s^����� ���.|��I�R*B-�p�"��g�5�UY�b�T)�l2d�(�&��}���v+��^����A��w���ԋ�0`�3���0���p��ۀ+r�)�^ MKe��x@�ħp�q ��
+q�+�.�8ի�+
+�Wp;�@�� ���`�����` ~� nL��"�v+�R4�g��m"�O or�b��?�+1JS>�/@�93��$�b�RB$��p2��W�`N .IQ�j	��P���+�����$!*�`i��`!уh�֍ޯ��SL�Q������+�/��T�*����Cs��"�&����+[�����%�π4@,����3I:Х��b���%�<mM��%���2	�V�X��*D[��"��	U�%�E�8��!�MX_�'�I!Ya��(����vQ!*�ڤǛ?�+	8��+��0���h���+T,�R,H8!��#+���lds�J�������s����'m��|ќ2��,����*����0�����-h��c�c&Z��Er?��_? �R�(J$�
+Ȇ����?%+�N�~(�-�d�0�%A4�+"�|I�+��@y�����+PG���>��+������W\c&�>� ���Q��Ur�+�B�䷯�4ݳ
+4�wg��8d׼Y=c
+�F�����+��=�oU������_?���y~	f��h�K�xJ�0����4+ ���m�+���r�
+ɿ��31�
+.��+�G��Z�o�$�C^��أ��+�+g�(.#���C�Jwh;����	*��~dֻ����
+h��X�*�	�i�FϾQ�B����[0�弈�;
+K(����`�x��$	�+��L%:�?n1�YK��XS�\$��y����+^��'���+��y�R�B�n6��pNIB����ق�����-g���Ӌ� �� �r28����F¨�}uԧ�X�\�*��</���~��w����6��z��8 t�!����빥q�+�qV�vEH"���s���'�v�+�=|-1����_�$B�&������nn%�6ҤQ�6��"|�|���+��=�9km1��:rbh)<�]�6�+�o� �H,�䣦8��RS��|�j�l����8+e��y��@x	r\*���9UƼ��/ajKL88�s�D+A�{b���]d�+���C:�R\� )-��2�x_36�z�6ީ�"�E����X���
+�:"!��61Zg���_�ݤ�:
+��j6M��(_
+ߜZ>�8��u��>�4}F9a���T{Vg7n���44�ik�+a'm�<��zL��uƢ
+�P�'|��OH*�b��!֬�>VB�w.:�ѱr2x��c�w ��`�� ��+*�.N?B0��_�l�	q 0��?*j�+��������fZ�K�����%���v�d��
+�����q�\+�h�A�V������+�9�`
+�{�Eo[I8ĖJ�2�
+y�m�R-��2*���Ӡ,�Lzj�3<�Ɩҝ�+�T���lۀ�++z@�AbPJb�#�D�;�0O��8�t������J��c���޵�6n�
+g"u(�P|j�y���0lgzq�>�P�𕶶+�+;
+��qg� +��x	�*S�(��ߴ�S�Q*�+��
+]�������
+j�3�'Zi�q<�2fn��Rmpʓ�JO�Q5c� ��ߟ�/�n����;��e��\6��Ե��A	��{Z�%��QD�T=������J��H+6-+P��9�|^k�
+�|��O+�XF�`�R�+X��^(*LR��%���?�� Ź��W�Ž��JK�ѣ���Y��=Z��n�+bݱ�%���:����d�.�\���Tu6�	j��+ݬ����@��w/'��s؍�L��ͺ� u�}��3�l�}*�>ɲ�.��;z2��<�Qx�.����]�'�m
+[L�+�N熬��;�ڑ�$n
+O��*�k�F��&#WP+��\+��&/hǡ�:��־j��F05��z�6i��s�DG�&>
+U?hME����Q�,�j���"���s6̖�h�!�t�3j��؈�0z)X�=��,H�x܃�/�W	�
+�[�v)>����r��(����$1h�fa�8$����2����H8��;���!�\陯�Mfw����N�*��*�:CgM�ZM��׭>� %��o����K��̋#>U©azf+����z+v�@�\3q��U��Z2������_�+BPB��H�Ji���G��d�_�$�����`�� !4}XKh�R|E�qA�{Z9?�++l�M+��YU�&�]�j
++\d�h����<�]q��{�?��]�j���s}�}afM��RQ�T�+S�f�+YV���+	�\W��騼�PY*ڔ��z��μD.3�+kK)�M(���!��=����.+|][t����.�̐R�{طYB���px���H8g��+����N�*�N<��N�&?���t-Z��>�''�p���rM+� b�<�~O&�a>bG�pVt�ף�r�#��
+����	�T�HN^��GS!J]ƽו�r��Oމt�Wi�ߧg4�<]h;����J::����Y�W��T�X��r,ֲ�j��KV��!�	m"s�#Lb�c�nvxl�!��X`��2�=����\�[ԍx~�������
+��G���F�(���E`���f.�(�%d�L��8a�˼	ޥE���+�uer 80LSKK�%�a6&D��v��U�6Uy���,�B��$+��V걼X�C�$$83�"���!3�x�r�a��Q��p�;�͟~�[�e+LP�1�W�ķ�r+l_l��'��#<�m)p6���o+�z��Xs� �+�ëY����q����t<�+������1�'N�<�>F��V'�Ցde�F;+eAO�t��2bϝ�%�dz���G1���n�?e�O��Y+� �*�V�8ñ����vY+���좦˹ذ^��[�����K�ng�E&7%&
+GE��9w٭��&N��`�]�9z�������`[_��+ǎ!0���������N�u�۞ruG���%��N
+�=�����6r���⸮61w`��CD,)J�r�,B8}β����F��W�*�_υ`KT�c�t�d$��lQ�И�6��ȽH:0��B��l�+�M�u��8+K=tHc
+_��`�T�+�J0s�a+���tḾk���&�X���
+��坻WFٶ��O(W���5������K�𩛶�b���˅(p.�l��& �A�w�X�v�}'M�+ 5����X��Q�Է�ivW{6���J�@5n��kxF����lRC6rR#����Q���ˋ;ë�9��Z)���m�}�w���/|��'�d}�.��c c۫>K�򧙚�mh$~��=��'(+���������)w�W��mmM����U��o�sLk9�gL���1��-�^�SBǴz��+��}�_`S-�o=�o�ή?]��l�]�]a%���ԌDo��sF*Ul80}��2q���b��,-���&&f}�������%��Ώ��%Qf��!Z I�Ĕ(i+�|�b+��נ�]�KR�U^.���[+N����c�(l��Z}P�T�]@j%�#���%�.Y�q��/|Y{�)�K�Ƨp���]$���2�k��_�|����F�{Ѡ����U~����P����3[�\�Dy�9LJcZB�PS�9�V�>,��V(8<�[KϏ�S��%�|OѤoTԤo�s��NM��
+�˸u5���2�D����|x��+��S�;��~�L��8�G�52b0�u�K��QC�$�o�
+	��
+�>��~�a�!���X+k�u:�}p򱗳/��k����!V�9�����n��I���|+��+�����0�S�B��%>���h������g*0��f�C����*�%;څ~3+�B�C��3��S�������V'#��߳�k��(	4_\v8��CQ��y�݌���~E�Y-sܐ:�?Ae�D��S+��58&�+�0�+��f��x�>���zP#k��]!�z�~��q��a����+�S|+��s�.�+�����״.W]-'�IN�	
+u�H�,ؼ]�<o�������K���⑊+���qDI+�%C:�Q�sAk��5��:�8���t�df�϶qN��jQ��U\
+(��D�Њ��,�əlp����l��T����L4`�B��_3_�����8V�P���_�t�v�u =�\Q T.�,�>�'����]ʹu��/�j?Y%x�P�����U~.�;�mOnx����G�Ε�Ο#����\���lĭ�#w�����T�Fz�u�*�{�/�r��e��D������j+��Ez+���$b�����C��Nbh��xͧ�M�Z��M�+�K��j��.�q�y��y��{�+�pYeM�ޯw���VחE��p`+��nG�g���sVwx�eW��E�r��ޥ����f��?WOݬ	*�t"u�0ĳ�2�~VLǰ��y�4c�s+k:j�Fv�aA� >�V�Ί%�~�nzcbB\�Ҡ��C��7�[g��(� >M�~pJJz:a�1��� �]�טs���
+ۮ_�l)��o�ô�^�Ә �Z��
+I9��#�]�8�L/�VG��X�zX��� ��x�[(�h���qH��vN�m���6+[��9��7���DJ@� @R���&-uP_Po�*C����:P}I�5�| �M |+�dۑ�%�� aGM�L�r,Yzh��<���d@`쪉=_w��׎-�E�d%L͈s��驓u�oN�/b5�{�+;�4?���+:=��`!b^Y�9�����>��=�`Wq�������
+��+��罻�� [B�cHc�<C�\�U���2z�cJ����aΰ�(S�a�BJ|az�7=y��eu�oh�~!�t�i��J'�������k�M38j��&�w+�ۺ���l�=�֚�ߢ��t�q@��*�q1m�+�+վe�u�+�A͞+��dc E��aԪ��g��Y�7�X#
+�цC���(�Q�����e�%��<=C��ƾV��P�+�R��L:��Fp^΁H��X�$��t!n|��t�����`�F�S��62ܚ0-�g���bg����ĤvoQ�qn�lUq�b�ŵb��DJwҵ�7�+�h����%H)��E��hO+����
+�9<̤�Lap���.��?̆�Đ �׻�Q��0
+H	�1����f�gã,���i|ãN�	��mt3Ah�����e�[-�5�Y+����[��K�+QI*0>g�d�U�S��e8_����u�A̛8���g�Ŗ��D�us�}�9}�l+5��ELU�)����u��k�w�ev/�
+`�?@"tu+��j��?(�۾zP�8�D�ү���`� �@��hnD)`�Ӳp��9��ݷ9�a�(^��J@ұ&i�u�-̱v��CTe�xm]�eU�Gk꺎V@�.���H�<f��\>��V`��sL��xZ	��YՏ�}ڙ|�%`��81$0��2��*Ϧ���	]�YV�Y!�(�l}Œ:D)�L$%M��R�X�R�
+�2E7��>���Nf�s�����t�tZ�L
+�WܺY.��YUz��c�B/�O�gB�7�j!��-�E�U�V���T�XsE�WoN���
++O�>����'+��������k���FU!�[S�ux}.����K�)��ib**n>B��JN���N���)Z������߃_?w����]K+nz���������f��n^��+m�\��yCK�nSp.��GxF�_x*Or:G�Khݻ�.�����������O��+���<�ڵ���u��� t�zF��ƾ���ޞ
+�M�eYsg�ee�eBe�덖���}�62�_\[����+�<;���~�Y����� v�r2�|��\�/������}�Lߘb@Y�9�tz#'�sǯi��h6�_Yœ�]��U��e�*`�r>�!�p�A
+��Pi���[PZ�J�' !�^���4�c���\��!E�܁�����D�ff�92HDd'&��-����$5?2TY�p��d<8�;U@m��:A��,��Wc?g:+�h��+��L�52�U
+��jD���������1��2.'���[P+�ia2[�+N{\B�N�K@�{��BV+�	�&- ��(	��Ǭ�m輐����2���u		*�����3ϱ�a��?C��+U�IHlOF�BSXM/�+.�+����A
+&�-�UQO�2㤩�I��"Q^rR|A��+�ń��b8��/@}<��d����|��Q_<#��NS|}}I}<�+��N
+ �
+i���$׶D+C>S�=���a=WrX�$Fs=���N�7T�����Ɏ�[$�Bm�~��ՉJ�w��d ٵ]��+�'������F�7|�EI�U(@:5�cX4+����,�p!���ms��v�j�M�?ۥ�����׭�^O��h|�5�����Л�vۅ�e�޵�{,���D�-����
+�a��&_��Z0Qm
+����
+�^��#wΘpϦU�)\�tr4�������W�i���lP���	�9RC@'|�q0 =a�+��릙��l)mY�L�|����ߣi?sa>�;+PPWs>���Bq%�6^TU�+9��+T�=�q\|�+�P�+�_+�aqC-+_�-b|�l\(��-���DõĖ��*�2���J�{��݃��?'��T�X+���D�N=��ٶh+jD["�ϗ
+&_q��Ѫ�qo����K�U������欉�7˽]� �����K���+�i!d�,M�vɾ�Dq_�R�z��於�<9A!�WX*=���=����bX��B�њL~XK$���S-�K�͕!d`tv@ck sOeReV����~���l���.��+����Ƨ� oMz���c_ʓ��PdY��Ol�r_i���\�0}��*>kg+����e[�U�7n��VY鍪�ҭ���w��skh�~
+_#)���-9׹�xpɼ��g?���♝
+�G�<,���dʭ䦶'�����L=��£���I����X_�����W�K�<I�z����\�G�o�Y�+�}��G��6k
+�
+�r��}�F��/���^�Z�5�a�����C�w�p7�� + ?_<7)��brcK��C�]Y���M{�~B�g��+0	�i��t�y�ž�S���Nɿ��P",rR�ó0
+�ySw�{dzx�+�]+������;�/
+<Ι��gM!��&^� ���_��+vv+As>f����P!w
+x��3C/C�Q�@^�R��Y��v��;�ё�Q��~K���Fs�tr�Tz�K�tJr�TrJv�+6U*7�&�V+M
+-��is�{���+/+���h�g�ŁA_^� -N"y+\�JQi)p�4v��+r�ӝ�+�I��td�oL�f��3/[�hZ}�CE�E���<�>ވ-@���h��r+FTU���v?{
+��a��I��+�/Vek+�~�[����o�K�o�:2�?s�����[����Ч�M&0#E�������3 ]�+Nu�u�� ���=�m�?@��3;3eQ��"5�R���"Lc��F��Pi+'�mD5;�E�S%[E�c�Ӣ�ɺi+�V�,L
+xQ�W�Lc��R��O!�:oB�x�d�L� �/�?E|�����2�i�T���I�gN�(�ڍ����*:Ah�5���LX��.װ�f<[B�b1�|e���IbfV|JAݒo�NR9jV.&+c��E���+伒+��k�b�eZ����԰@e/3+�5E<=}�4��=�V�b����	0���{�ŋ9��*r�+g+מ��S��1p�ߩ�S���p$����݈nw����I���G�d��z��a��1�Ĵ�	�������!r~z���n��zt;
+�e��xfF���Z�cJu�+�ܡA�3H`��S���)��c��p+-ǒS��$n�bf�bNv���+�2�s2�W���� � �ɓ� 8�aNW�����[m�e#�o<�-���Ō��?���Q��|X�aAZ�b�?�Eڭ��{�	�n{�ӾkXu͙Z5.���V��ꎅ��y��$�ʑ����o[,d?��ϳx�2z�����
+�>{�˿�}�����~o3�ڪ�?߂u�`�C�w���~��9���>�����(~* ��+
+�-��R�#�,���4 k�>�]
+R��	ƚB��1S�+d� a���V�L��*��P����%m畴�,u ����麀F&�~!�)��~F?������3��j�O��� ��K�����/L���[Z���d��������p�#�
+��%�fa�����ˣ�����t1w�n�W��Q��o���(�Hi"�c\�~�����!�Y �?�1ޒ���!8� =b�WX���O��	H/��e5G,�b���G �m@��k��f�oX���+�B O |Z�`��h/	ƪ+�&JJ���v�}���?����+�o1��
+B6)�7��'����Iѡ���*R��R�x&���E��E��l�~H'���.ʷ��ϩ���P�
+nEYf���p�v�j��yQI�F�#\ ��++[���'vֵx�[+�RB������ �:Z��]�	�1{Vt� ���цJ5T�������g������\t-�M�+��+�2��DÐ(����|5A�\ꗇt�4�$Ʈ�]��e�(+~�`�':��J֍�f�#���?�����$�PB����rC*�u�kQ+o��=�R `W��D{4���*�Y��������'��۔�}�������~�{|ğ�+ �v���D$Y�x<�D<Fc�K�X�c]@�-���8��?Yo�^�>��K�HM+�0V��+�8X��U1������=��%~���nIo)1�#8����Z��Ҿ��ҹҷB�p�0Ih�ָ��B����U��+�,�E)�ӣ��c�q���ϻ��%I��]�[x��	H�]��n�O��;n�cܹtv�"M��ٽ�wu[�z���p�S+u������"�-�k�Qr�<Q�"Ϡ�6H���G���~����K�1%4d:0�"gXf��lw����&\q �!���g����v4��%{b"e�ҤLT�(3����+[�yi]�"��N�-Z#�vB��C�T4-�IDg�E߱F���=��_Y����W��BP6�6>6dh#�i�������]�o1��	Ӂ��6ȶ��F^W���q�/w���;o����GW���}
+��
+�>Vx�б?4 
+�H�k��l�+c	"�J0欖��5�~��{�:߷]�U5S��L4�ߦj��^V+w~���F��j\�J��׈z��"?>�׭��_V��_4�S��
++���Q3oV2*���]�g��tA��mDAE�e	�(�t��Һ�Ĺ����$O�2�L+�,+^KA�p��	
+��y[.�t=��D3(	@f.N�0M%;Y�X��Y�6*�T˅����hS+�Q�6�ْ�L��+��6���`(6"�1��!�68�s�P�xq�4�h꬗�l�)�/���H���l��5E��8'��A��$�[u:�"LXT+E%I�	Κ2�1P�.�V�O^����BZT�S��Q,�٢��F�N+�ʶ�1���_pp��]��⾠�+e�����w'��'��C��-�2���Q����s
+%`#1Ǉ�W:���ͦ+����jv�p����@u+�o����f(���� &"�b�*���p�"E�ķ�'~l)�(�'�D�0
+s�~��+[��D����:8hc�\F�2�
+�z	@���DG�����+B�Qr�l���蝖I���'��X��|�J�l��t�����\���2�����+�/:��I�H��O:��"�aV��L��GfS���cʢN�<�	��)�+�Ʀ0�Z,��+��x�᫽շ�Z���"�VF�B�%CA�2ŧ��B����Ԉr!�#�l�8}���ۜsm�G�s
+�N�Xyإ\s�z66��$#�5k�N�\��b`�z���IrNkG���oԓ2K͜i+zjr.|3�,݉���VU�L��ح���)��x�ۿ����k�+��Z��P>��p�̺ls�gh��z�1U�<Hx��,s�Ц�}'���+6���wY��SA𛕨�BP����1	KCn2�AH�w���j"&o+{�$A+6�	e��B��RaqW��f��gVdj]�����V�0��ad�m�n0��O\�n*��a�h�����A9�U�]@�6>c���|$%������X��v��,�
+�R��s���˕���I�>gG�#�����j�q�-���,�T�v����;+y�{-(�*��D�/1)��}q�2<n����8�
+F�2+���th2��K0�A`+�G�l��jT�ӥ0��o6d
+w��ێC"9�+xC�:��ɕ*r�#
+�d�PDB�F��Rސl���[щ��0M��$Ɵ�P�fb�l2,>�4r�>��0F�E&OX:L�B	@H\3�W͢�xx�����W�����w�N�
+;������y�/���+�,]A�U'o�Gnn�0������+T4�N0�yՅ!��4���+s���u��O^J$�W}n(�}3�������ӽK#��SO�ybHZ��v:�Dʖ����Q�bݰ8؉#VHv�F�y��m=~KSi�,���T"�aC���c���"���ߟ%
+�֫�"a��f+B�����۹�d�*�l��P�L���z;�����E�vABԖ����q�ԅS8R@��+E�
+Y&h^*888�s�+��@�F�Y�'�	���̈́ph��+��7�Ԣ��Q��1XqeT$I�7Y��L.��ʨ���j��r�/"6��0>��*��`+,� �+����B�gf�hA��� �%�+�͟�V�v+��cZ�Y�f
+��+�Z�\�N���h+�s�pj����0��n�J[�
+U2�}�`��n,̮;_��k<5��'��U+����!���������C�u.� ZO��݋���k2-�sE�.��
+���d,�`4���y<�z��~xEr+y> \#���1�����]*��}FhŬ��Q`��
+[C�̦^�3�s�#/f�ٓTL8�Ȕ�C��� �\#̠��G��8� O�*nrIl;�����@�*!�[��c�o8
+^).l��������Bk���5��aЄeŇ���h��.ȝo�u�&�
+���j
+�Zj_ld��#vZ
+�ι����B#V�(�uHmr�jW�Xt��G��ɯ�@6ڻ�q��|�6;�虖�`��~����t�j��l��&��NU<\����,i�("����%�C��+�X��~E��a��R̸ʊW���8��;᭧$����Zi))xt�5x�&�F#�+Dv�]��H+��F!+p�+������'�/�Pc���8��+	������$x�7e��7�_.,�)*}>�N~)y��3�ܳt�E�\޴rυ�V��W�+#��^�V����.>ܛ�Բ��+63h�Z���c�iCtD?I�/�Ϳz.8�Qh�3�Yv���Ç�=E��v%<	�+��i<�)z΋<�Q����S3���=0��"@r�����+��y����Z͹�O;KP��'�K�w����ˮ��<۪Q�R�E�6�+�&��U��]�͍�Ѣ�0�	��Q/��b�߲3��[��:�c�cgס����)�J6>�D+$�c��F�0�2,�G�d�n{�E}���yA:�+���[�#x1g�]����uUi�D�vcg+<y��F��ۇ8�V���W�r��V5\��+�b�CՑKm�T�+AՔj�s,5%��RY>�����dT�łf��j���.����5gh�a|"^�1�L�|���^�`����ؤ�����GTB��R9���7�O|qst:(I�)L� �K)�)Xxm�}P!�q�b��3����,ug��+b@�u,v����|v�	�6��~P݀���bWU��1Yz��ٗ�i1���I�9�EzR���v��c�nR���++��3���uFW��C���2����],��CT+!�
+���g#��e�qe��󵋄!V�Hp�Q� ū���9Y�i��@���r�Mڌ]����,�s�8QGrx�7Q����{�N��C�V�5�b��xg�p����[���*4���c�T�2"�����@���*>��q�P������))�)�7��i�ڤ?z B�f�+H�A���Ǒ��c��sы+���>�׎��3��+��^�I����b\g�pgsr����<�O��^��H�W:��<�C՛��=�7���h^ᦁ|�tѥrO6X3Ry��l����m�˗��9`5O+�GU�K0�w�t�p��@��%"�ƙ�A�+�$�`/��'�I�UD(�2�Eq^I�n�X�ċ�c�+N0� �E.hfչ�����g�H�Yn�YxtA����;���w����R��)+�}���A��R"Lʦp���Ӛ�� �MJ���++�vM��z���T3��;��U��Z�v�g]�Λ+~t�+ݎ�<�0ˌ3��1qY���W>��2��F�+B\��V=��|�|WЬt]��?��<+�+�#i�H�ƃ��e˯%9+K�x��9`&A��Tz�D|,3ΰ�+��S��+#=/<m;+��˳�ԁ�+�cE�˞+�g�"�6�^�δߙW���7Fh��^�Q_�����M<����$�+z�X��w��׎P}�+��+خ��O��4x�+k�����k�TS��x�����4P��#8��SIq+��7�o�q��d�c�X��[��{��䳜3�;'�t�)��`Vq���q\'�+����jQ��]�t��T}�X@(Twa�XV��R��v�.^eU�f�[��y����Yo�P��;g@3��3$I����P:�*S�N�X;�d�����Wj��<��;���Yel�~���a*�g�MPFT�������b�H
+n|�觖8D�������f��P��Z�k؋d-�?��$��+td����D�J�Z�-)X7+�_5R��/G�C2�!Ku�����2"Y�v�+�8�xݢY�Pa�d�񁎱d�6+�;J���ܺ��[B�vz({�=a�~���U��mn�+ �\�3�:�+ֿ���+��s�G�o<��A�W��+�(>�ϝ�9_Z�Iˊ�,�Ԡ��s��Wc���e�Э�+ŀ��Ɏ�[�D�kW6���
+Am[I��P����r����S�+F���r��NeZ��3"� je��77�n=���[�[�O�i5ן��3�w�:�����l/��̔�
+����R�C�`���*˙a�����h�Z��ǒK��#�
+ |#��S�Ι�3��Le�,bL0��9��aש?�n+/�L�9�f}
+��H+�Žr�w]A<*�L+ �,�|)c��!��+PX.p�3��G���	�ku+b�3]?a����n2H�RQz#)e�Y��[���wc�'�"�jPN^���#N����W\�7h���4m��}�j���Ȥkrbzr��m��7�Df7�/���h+�K�W�Z�h��	g��MΉ�!s;x�XX����Rjd,�A��H��f�l����&@��-R�Y�:*e�5c�#ҿܽs|���6 9��̓���ps�<㭆����@ސ��ۿY�֮ t����$���CLJVl��@��P:.���w�g�q������@Ƌ\&/����J�H�����z�+�6n�Y-��_;�{y.#r{�����R�i�Â���&�������I�D�C�����H����k�����+V��q�y�Co�f�k�_l/Y��^���!�D# ��u���A�c.)#O���_0�8f���|�`���W�+js$¢�R�|��°��*k�+�8-~��"�+�4�}��׃�2����,��޻����"�
+�u�a?.�g/Z)����S$X�p�S8�d;p�SK^hN��]$����4����s�IcHF�������P�GS��O���1��lJM4}G��Rm��*V
+��Zn��G懭��|:�����j?��:����V!�hSh�$���v-)�-PZBl�k��{��'^m�hJs�X'�12����f��|r-Ҧ��T�aDFg��{-+N��	�B>ilѺ>��Y�+�;�I���hͅ�8�a������~��	'�^���8q��\qO�A�_0�X+���L�\�傳��23'�X��F�����<3+������Eʞ~�z@���X��0����A���4�98�)���9(T+��4x�A?-�gܪj
++H�#�p����f@MR�Y�gV�N�?��8��T,�}�qi��&q�YbVf�
+/�^RlN�¥�Þ�+ye�U�:�뿧{�bOڧ�Ѧ:�{�ڦ`�}R�~�нͲ����j�Q�+e?S�[e�R�we�W�!苤�_-������:2|���
+�������-��������L/�H�5�d3Z�L�kY�烶��+��i�^}��+~�13�����o[�+G��
++��ݿ�9]p�2녍������}eW�]t@ȳ��R�73��KX�6��-�`cDs'ʘ��k��\b�ݗ��w<��;���aG�~��`\x�����Z0\++�X���+9	��!85rTZa^��V+(?�+��YbJM�)J��m?ɴ��`rR����������p��Z*�+74��L�G4)�MsE|��3L��Ro=��6Tg�Ʋ�7�DA�S3��6��@���Wь����S�F+/��fI��@�����+5>�G;$���\���1�ii7����9�ZБ��d�+��tU����ArQ�~8�N^��Q�y����'�±����><��
+���}�F .����� �f�
+�+.��k���~�&Xf	����F� Qw��O�sG�if�+�^.��L�1�m4����o��$�E���
+�Pr�6��$��(` �L%#�����wXc+���g,a��V��G�а.��2��` _����'C���G�K߻v���}Q����	�#͔���2�{�<���,w��͏FN�������/_O��ש�Ma
+���G����QV\�5��C�f�xf�a�I�)����K�q�:[+c�M'�*>
+50�& ������d��k&�+��щW�´Y�M�:`@�����E�
+mt<�+F�ڂ�L
+��D+5�h���Ѕ���|S(ּn	!�:���t��k��o�5�6�7j�+��<��?����`�0�OL���q�N*�o�n���vz�s�2�k���0C+&�����ٞ��%F�)eA�+B�����'P�����/�N<|��SU�E�Cj�9��C���j�L9���������:�|��I��.�������L�c�q�L�u+�;�C=��v�*+��l�0������,����$�H�z'�p�bL|��h�]6�++f �y�~�g4�����΅�CGk6-0�b*���� ._;X���&�����dn}5��ۘp���Zx�K�:$a�`.w�+����2�VU�%���:���
+����#�
+�+w�Yp0�_���;�M�hn��/�l�؉8���p��^�捏#�塶7��)�ҟ~�U�0�&<������7�/�(}���l�n!��J"��`3,�Z��=̤"�	Q�1�V��V	�ݙ�7>���u�>�V+]Pz!4^S�;y�)?�+�\ox�?�\SF+C w�����3�xR���#Y3;O��|Cߖ�̅���7��8��;~�u��z����$�_��+�Sz�~L����*l(M|+[`��M�ٿ����\-��'Ԫ�*+���!���O��� ���r� ��{��!&9Q��H�ɓ�]��d2.n��F�3i۳h:=k�XE�Kw{��#�?��ܰ�;�4��p�<��+Z;��Р��Ե�L�_4�N�K��m����J�	�ig�Q?��3���dEF},�[���+	 ����":�*_+���0�ڡd�ٯ�}Ȅ�`�i~��d8��~9�@mG�g`�:���]ي�����f��8�S�P�H[+����T�F��#�!⎓�Wե\�R�%�1��5C��ǹ&��Y��� -E8Z�4#�.� ��)ct>��	0&����y�̞+�D�k�e�Dl(��Ki���-b���b0�-3����zQ�Y�#��|]+��+yX`���01�	1��ck[���X@�i�%x�5v9�+���;��x�+I����?�b���Vg3*ֵ�|�S��x7��'�� s���c�v+b�
+�avJ���Y9˂�	�/���ԓ7�k����`aD����^jr���;�P���ny�
+�r=Y�\��X�3�ӀuA�@C���<����W�P���
+�7�u�˽.��Uj��t	�z�0��6}��7+5�ܚ�᠖�z�=�M�C��c�Gy[c��+�����
+�D�@+;���2+/q�+�5(y
+݅�C"`�,�	�S�<�FEԚ|��i�s~�{��	G|���̇��@O�����.Ϟ+�hW$�%b*�\�]�@+���Zg+]$�]�Zk�C�Iz���ЩAt��A&b�-�Q��w��D��J��8�
+�UI�}�744��V�g$�? 0Qe�إҧ���Ã.���Q��%������I~�ZTT2o�>�����gO��WX>�����G���݈ܼ~Kڟ�g$�nk�a줩x^���Ђ	�(b��"������aI'����"�E�_"o"�"��'��t)��ro�;����~�W��-+<lY���W~De�b�$-���Ǘ53_+�]�{0�@���B�&��9΀�;X��Wq�ƻ]Ǐ�h8����,!�R^�>n0�by��i?�Є��&t͏S��"�I0����Or+���/�S��q*��f�o=��A�δ4fa'�+��
+���R-nplj~�gD��^��E�-�$u#+�ߺFx�x �S����d6�,#0H\�lY[E`R���/��Vu	�j�é�^m3T�n&+e��ϛ�kO����T/\Q��J��}���:����e0sZ�
+�����On�A�w�%�P!�Ż�p�+͠+$H��} ���_�!j�e/�.L������y�?�����ѯ��-��b�¿_���H$���k+#���[�d��el�����P9�~�>e�<��:+T�0#����ɒo_O��α�L�_��t{�^R��0�F>쟵�ua���+ÿ�l2Cg�=�F�����}>Ԋ�B����'����|R�RD��w�=�QZ,�q9��KV�Ώ+�
+4�Ez\0�++����C,|�{bL��1?�X��a���OR�!��3B@��a?AXh��,�9/'x�!�5��@�J�	�S����V�!0���r'(\tl���1�t�hj�#b�3���sPaI�s7��^o¯_NO��6�)4���<e�I��Ae#L�:Ç'�3`��AU+
+'�^"'����<}���nNxZ@�x�ϹRA�QW�j�W˓++pK���++B��c��NK˾p��A��p������vB���R��������s�i&dV��	�3gn��1�޵�li�xޅ����%�b���\���U+��էA����M޿�?>���*�2�?s��+CN.��Y�Mf{�a����=�\,ԭW�a�˄�;�l+��0+�K���b�l/\3+��b�e���:t
+�������0N�0�xC��	�/�;��е��ʄǰ�s�;��{���ŕS25�i�:�~�Q�T����p�V/%:"���F��"ɕ�f�v�3^^�j�G	u�W�Qh�a��mf�:�?�$�y:OqR��%;=+��iU,m�%cD�7�L�K﷒ ǵ��1v'�v�ѰJ��N~��	���$�Y+�<?���՚ ���_d���L��ö����<��Eaf��mB+�������XC�\pe��8�T|�9y*Vλ\b���:�2�߰��(xNU��v��F�!���u�1�u�+8ozi�i�m�ֶc�V�s&��"ڗ�n�s
+��������.��"����K0�y;�xl������+�V���;&Y��Yv�r��q����\���E&o��c�S�Tdu~~�V�fO#���2�X: �A��X������jK�oU��v����(���+r)�Pb�vS61�:���|	���	��V<��Ő��6�q�ԑ���?@ȗ�j��LX�I�> ����� ��_�����
+w�* (� @��C���
+��V��am�=�d'��a��&���:,"��B�r��I+=�+�HWfH(n�,Y��[�D�h���*n �H�+���M=r��'k)��[�Y��,��+45�
+ty*� ���I+y��K#x��4>G�Ed*G�Zg��>]t���i=	��>�/�uu��$�e�� {�s�(fl ����ѷ������2�ezX�E�,e�A��?wd^������s�j��!�q���t�� g���RBp�nT����r��r+oYϹV�O�h^�GWR<^}K�@�Ê�f�b�=�U]F^�CF�QM�P3aWy����#�<O�0�	���XfM�t��xBum7��:����W��Ly�b�$�Do� �ORM#$yD�ACiwѺ����<`4�4S
+�M��D���t��@g�E.��!,Y�zE�_���ׯ��b�4�ضVƘ��a��|��
+�P<�|t[����yBP<�1�
+��8
+�%+��C�	~���cmc`�?�MkXL6��>m�o��J h#�b�hI.*+�&. ������V+�:�8���J��,Q!�K�t����$FYZ� �D�P
+H��
+�8�ò�B|Rxbe��߬+��j%A����:+�
+�~@�m��l��FN�\m��j+pP�ԩ������B�xA�1���X�O%bǰ���>�����|�<�5�̵
+S����ܚ-Jyj�+*����C������W��"�\��c�!�FYa��H�7*B��H�F�jfF�L��θև�rl촹�g}��h)M1��ڱD�8&���X (mӈ�ǡJ�K��>�Nҁ̬XM7͔r�J�%����(�`��5J��x���/��Q0�y�6�[Pv�ܵ��ms��*+"M�)����E3x�?z}a�׆�R&N�G�=�#�0n7�l�����R�g�H��Ŭu�k����>��d:`�v�C�G�t�;�W��;+8|l'�U����8渣��+�z�[��(��^P�F���&��
+A ��y��w�!E$�"+�`�n����A���H����$�D�$�Lr�
+�BAR*X*�H�Pi&���H���<��	��Wr���V
+��%��e�>%vIa�+�V)Q��^�0+^	t��>��n+���$�Q�ւˢuJ��AR��$K�ym^�+�
+�[\ �THٔ�te(S��+�Fz8�M�®�|_���x�k^DV�z��li�����J7���U �F�!�w�1�W.���"��B��ﾪU\l��w�b7
+��M�x�w/���ƃjO��nPŷn��-b�`r��2f)���$r���b�)�7�@$���S��>��n��fvXx�5�,���r��w��bz��w�mب�%���b�ߎC�+*�=����Ȯz��M�q��*�c�N�<�E�6��+�8�+�)+����3�+*�Ld�Q�w�?E��^p�r��	��M�m�bx����F�K��v8��X"̟&�+&#>�D�4v�60�Ցa8ɡ	�>r!�1�����O�Ĕ�M�\�m
+����}
```

**css/style.css** · +2537/-0

```diff
--- /dev/null
+++ b/css/style.css
@@ -0,0 +1,2537 @@
+/* =========================================================
+   Dungeon Explorer — visual system
+   Torchlight, old stone, ember gold. No framework, no network.
+   ========================================================= */
+
+@font-face {
+  font-family: "Cinzel";
+  src: url("../assets/fonts/cinzel-latin.woff2") format("woff2");
+  font-weight: 400 700;
+  font-style: normal;
+  font-display: swap;
+}
+
+@font-face {
+  font-family: "Manrope";
+  src: url("../assets/fonts/manrope-latin.woff2") format("woff2");
+  font-weight: 400 800;
+  font-style: normal;
+  font-display: swap;
+}
+
+:root {
+  --bg: #080706;
+  --bg-deep: #050504;
+  --surface: #12100c;
+  --surface-raised: #19150f;
+  --line: #342a20;
+  --line-soft: rgba(134, 105, 68, 0.18);
+  --line-bright: #5d4730;
+  --ink: #e9dfcc;
+  --ink-soft: #c6b8a2;
+  --muted: #998a73;
+  --faint: #685d4d;
+  --gold: #d7a65b;
+  --gold-bright: #f2d192;
+  --gold-deep: #9a672f;
+  --ember: #ef8c42;
+  --teal: #6bcab4;
+  --danger: #d56b53;
+  --display: "Cinzel", "Palatino Linotype", Georgia, serif;
+  --sans: "Manrope", "Segoe UI", system-ui, sans-serif;
+  --panel-radius: 2px;
+  --ease-out: cubic-bezier(0.2, 0.7, 0.2, 1);
+}
+
+*,
+*::before,
+*::after {
+  box-sizing: border-box;
+}
+
+html {
+  height: 100%;
+  color-scheme: dark;
+}
+
+body {
+  margin: 0;
+  min-width: 320px;
+  height: 100dvh;
+  overflow: hidden;
+  background:
+    radial-gradient(ellipse 75% 52% at 50% -10%, rgba(133, 91, 45, 0.24), transparent 70%),
+    radial-gradient(ellipse 42% 45% at 94% 92%, rgba(45, 91, 82, 0.1), transparent 70%),
+    radial-gradient(ellipse 50% 45% at 3% 98%, rgba(95, 55, 28, 0.12), transparent 72%),
+    linear-gradient(180deg, #0b0a08 0%, #080706 55%, #050504 100%);
+  color: var(--ink);
+  font-family: var(--sans);
+  font-size: 13px;
+  -webkit-font-smoothing: antialiased;
+  text-rendering: optimizeLegibility;
+}
+
+button {
+  border: 0;
+  color: inherit;
+  font: inherit;
+  cursor: pointer;
+}
+
+button:disabled {
+  cursor: default;
+}
+
+a {
+  color: inherit;
+}
+
+svg {
+  display: block;
+}
+
+[hidden] {
+  display: none !important;
+}
+
+::selection {
+  color: #160f08;
+  background: var(--gold);
+}
+
+:focus-visible {
+  outline: 1px solid var(--gold-bright);
+  outline-offset: 3px;
+}
+
+.svg-sprite {
+  position: absolute;
+  width: 0;
+  height: 0;
+  overflow: hidden;
+}
+
+.sr-only {
+  position: absolute;
+  width: 1px;
+  height: 1px;
+  padding: 0;
+  margin: -1px;
+  overflow: hidden;
+  clip: rect(0, 0, 0, 0);
+  white-space: nowrap;
+  border: 0;
+}
+
+.icon {
+  width: 18px;
+  height: 18px;
+  flex: 0 0 auto;
+}
+
+.micro-label {
+  display: block;
+  color: #8b7b64;
+  font-family: var(--sans);
+  font-size: 8px;
+  font-weight: 700;
+  letter-spacing: 0.2em;
+  line-height: 1.4;
+  text-transform: uppercase;
+}
+
+/* ---------------------------------------------
+   Page atmosphere
+   --------------------------------------------- */
+
+.page-atmosphere {
+  position: fixed;
+  inset: 0;
+  z-index: 0;
+  overflow: hidden;
+  pointer-events: none;
+}
+
+.haze {
+  position: absolute;
+  display: block;
+  width: 62vw;
+  height: 62vw;
+  border-radius: 50%;
+  filter: blur(100px);
+  opacity: 0.22;
+  animation: haze-breathe 16s ease-in-out infinite alternate;
+}
+
+.haze-one {
+  top: -44vw;
+  left: 7vw;
+  background: #9f6b33;
+}
+
+.haze-two {
+  right: -34vw;
+  bottom: -46vw;
+  background: #315f55;
+  opacity: 0.12;
+  animation-delay: -7s;
+}
+
+.page-grain {
+  position: absolute;
+  inset: -50%;
+  opacity: 0.045;
+  background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 180 180' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
+  background-size: 180px 180px;
+  transform: rotate(8deg);
+  animation: grain-shift 0.9s steps(2) infinite;
+}
+
+.embers {
+  position: absolute;
+  inset: 0;
+}
+
+.embers i {
+  position: absolute;
+  bottom: -10px;
+  width: 2px;
+  height: 2px;
+  border-radius: 50%;
+  background: var(--gold);
+  box-shadow: 0 0 6px 1px rgba(231, 167, 86, 0.6);
+  opacity: 0;
+  animation: ember-rise 13s linear infinite;
+}
+
+.embers i:nth-child(1) { left: 9%; animation-delay: 1s; }
+.embers i:nth-child(2) { left: 23%; animation-delay: 8.5s; animation-duration: 16s; }
+.embers i:nth-child(3) { left: 38%; animation-delay: 4s; animation-duration: 11s; }
+.embers i:nth-child(4) { left: 57%; animation-delay: 11s; animation-duration: 18s; }
+.embers i:nth-child(5) { left: 71%; animation-delay: 2.5s; animation-duration: 14s; }
+.embers i:nth-child(6) { left: 84%; animation-delay: 6s; animation-duration: 12s; }
+.embers i:nth-child(7) { left: 93%; animation-delay: 10s; animation-duration: 17s; }
+.embers i:nth-child(8) { left: 47%; animation-delay: 13s; animation-duration: 15s; }
+
+@keyframes ember-rise {
+  0% { opacity: 0; transform: translate3d(0, 0, 0) scale(0.6); }
+  8% { opacity: 0.55; }
+  55% { opacity: 0.28; transform: translate3d(22px, -48vh, 0) scale(1); }
+  100% { opacity: 0; transform: translate3d(-8px, -96vh, 0) scale(0.25); }
+}
+
+@keyframes haze-breathe {
+  from { opacity: 0.16; transform: translate3d(-2%, 0, 0) scale(0.96); }
+  to { opacity: 0.28; transform: translate3d(2%, 2%, 0) scale(1.05); }
+}
+
+@keyframes grain-shift {
+  0% { transform: translate(0, 0) rotate(8deg); }
+  25% { transform: translate(-1%, 1%) rotate(8deg); }
+  50% { transform: translate(1%, -1%) rotate(8deg); }
+  75% { transform: translate(1%, 1%) rotate(8deg); }
+  100% { transform: translate(-1%, -1%) rotate(8deg); }
+}
+
+/* ---------------------------------------------
+   App shell
+   --------------------------------------------- */
+
+.app {
+  position: relative;
+  z-index: 1;
+  display: flex;
+  flex-direction: column;
+  width: min(100%, 1580px);
+  height: 100dvh;
+  margin: 0 auto;
+  padding: 18px 28px 12px;
+}
+
+.topbar {
+  display: flex;
+  flex: 0 0 auto;
+  align-items: center;
+  justify-content: space-between;
+  min-height: 52px;
+  padding-bottom: 13px;
+  border-bottom: 1px solid transparent;
+  border-image: linear-gradient(90deg, transparent, rgba(154, 119, 74, 0.42) 18%, rgba(154, 119, 74, 0.42) 82%, transparent) 1;
+}
+
+.brand {
+  display: flex;
+  align-items: center;
+  gap: 12px;
+  min-width: 0;
+}
+
+.brand-sigil {
+  position: relative;
+  display: grid;
+  width: 38px;
+  height: 38px;
+  flex: 0 0 38px;
+  place-items: center;
+  border: 1px solid rgba(182, 140, 82, 0.45);
+  background:
+    radial-gradient(circle at 50% 42%, rgba(230, 158, 75, 0.18), transparent 62%),
+    rgba(12, 10, 8, 0.7);
+  transform: rotate(45deg);
+}
+
+.brand-sigil::before,
+.brand-sigil::after {
+  position: absolute;
+  width: 4px;
+  height: 4px;
+  border: 1px solid rgba(208, 160, 96, 0.52);
+  content: "";
+}
+
+.brand-sigil::before { top: -4px; left: -4px; border-right: 0; border-bottom: 0; }
+.brand-sigil::after { right: -4px; bottom: -4px; border-top: 0; border-left: 0; }
+
+.brand-sigil .icon {
+  width: 21px;
+  height: 21px;
+  color: var(--gold);
+  transform: rotate(-45deg);
+  filter: drop-shadow(0 0 8px rgba(222, 154, 73, 0.35));
+}
+
+.sigil-ring {
+  position: absolute;
+  inset: 4px;
+  border: 1px solid rgba(128, 95, 55, 0.28);
+}
+
+.brand-copy {
+  display: flex;
+  flex-direction: column;
+  gap: 4px;
+  min-width: 0;
+}
+
+.brand-eyebrow {
+  margin: 0;
+  color: #786b59;
+  font-size: 8px;
+  font-weight: 600;
+  letter-spacing: 0.24em;
+  line-height: 1;
+  text-transform: uppercase;
+  white-space: nowrap;
+}
+
+.brand-eyebrow span {
+  color: var(--gold-deep);
+}
+
+.brand-title {
+  margin: 0;
+  overflow: hidden;
+  color: var(--ink);
+  font-family: var(--display);
+  font-size: 19px;
+  font-weight: 500;
+  letter-spacing: 0.115em;
+  line-height: 1;
+  text-overflow: ellipsis;
+  text-transform: uppercase;
+  white-space: nowrap;
+}
+
+.brand-title span {
+  color: var(--gold);
+}
+
+.topbar-actions {
+  display: flex;
+  align-items: center;
+  gap: 6px;
+}
+
+.best-chip {
+  display: flex;
+  align-items: baseline;
+  gap: 8px;
+  margin-right: 10px;
+  padding-right: 18px;
+  border-right: 1px solid rgba(95, 76, 52, 0.28);
+}
+
+.best-label {
+  color: var(--faint);
+  font-size: 7px;
+  font-weight: 700;
+  letter-spacing: 0.22em;
+}
+
+#bestScore {
+  color: var(--ink-soft);
+  font-family: var(--display);
+  font-size: 12px;
+  font-weight: 500;
+  letter-spacing: 0.08em;
+}
+
+.icon-button {
+  display: inline-flex;
+  align-items: center;
+  justify-content: center;
+  gap: 7px;
+  min-height: 33px;
+  padding: 6px 9px;
+  border: 1px solid transparent;
+  border-radius: 2px;
+  background: transparent;
+  color: #8c7e6a;
+  transition: color 160ms var(--ease-out), border-color 160ms var(--ease-out), background 160ms var(--ease-out);
+}
+
+.icon-button .icon {
+  width: 16px;
+  height: 16px;
+}
+
+.button-label {
+  font-size: 10px;
+  font-weight: 600;
+  letter-spacing: 0.08em;
+}
+
+.icon-button:hover {
+  border-color: rgba(112, 86, 55, 0.3);
+  background: rgba(215, 166, 91, 0.04);
+  color: var(--gold-bright);
+}
+
+.icon-button:disabled {
+  opacity: 0.3;
+}
+
+.icon-button:disabled:hover {
+  border-color: transparent;
+  background: transparent;
+  color: #8c7e6a;
+}
+
+.sound-off-icon {
+  display: none;
+}
+
+#soundButton.is-muted .sound-on-icon {
+  display: none;
+}
+
+#soundButton.is-muted .sound-off-icon {
+  display: block;
+}
+
+/* ---------------------------------------------
+   Main layout
+   --------------------------------------------- */
+
+.main {
+  display: grid;
+  flex: 1 1 auto;
+  grid-template-columns: minmax(0, 1fr) 306px;
+  gap: 18px;
+  min-height: 0;
+  padding: 16px 0 10px;
+}
+
+.game-column {
+  display: flex;
+  flex-direction: column;
+  min-width: 0;
+  min-height: 0;
+  gap: 11px;
+}
+
+.board-frame {
+  position: relative;
+  flex: 1 1 auto;
+  min-height: 0;
+  padding: 10px;
+  border: 1px solid #3b2e21;
+  background:
+    linear-gradient(145deg, rgba(255, 218, 157, 0.035), transparent 24%),
+    linear-gradient(180deg, #15110c 0%, #0c0a08 100%);
+  box-shadow:
+    0 24px 75px rgba(0, 0, 0, 0.58),
+    0 2px 0 rgba(0, 0, 0, 0.5),
+    inset 0 1px 0 rgba(236, 197, 134, 0.08),
+    inset 0 0 0 1px rgba(0, 0, 0, 0.6);
+}
+
+.board-frame::before {
+  position: absolute;
+  inset: 5px;
+  z-index: 1;
+  border: 1px solid rgba(195, 151, 91, 0.09);
+  pointer-events: none;
+  content: "";
+}
+
+.board-frame::after {
+  position: absolute;
+  inset: 10px;
+  z-index: 1;
+  border: 1px solid rgba(0, 0, 0, 0.8);
+  pointer-events: none;
+  content: "";
+}
+
+.frame-corner {
+  position: absolute;
+  z-index: 3;
+  width: 21px;
+  height: 21px;
+  pointer-events: none;
+}
+
+.frame-corner::before,
+.frame-corner::after {
+  position: absolute;
+  background: rgba(211, 166, 97, 0.42);
+  content: "";
+}
+
+.frame-corner::before { width: 100%; height: 1px; }
+.frame-corner::after { width: 1px; height: 100%; }
+
+.corner-tl { top: 2px; left: 2px; }
+.corner-tr { top: 2px; right: 2px; transform: rotate(90deg); }
+.corner-br { right: 2px; bottom: 2px; transform: rotate(180deg); }
+.corner-bl { bottom: 2px; left: 2px; transform: rotate(270deg); }
+
+#gameCanvas {
+  position: relative;
+  z-index: 0;
+  display: block;
+  width: 100%;
+  height: 100%;
+  border: 1px solid #211a13;
+  background: #070605;
+  cursor: default;
+  touch-action: none;
+}
+
+#gameCanvas:focus-visible {
+  outline: 1px solid rgba(220, 178, 110, 0.62);
+  outline-offset: 2px;
+}
+
+.board-topline {
+  position: absolute;
+  top: 21px;
+  right: 21px;
+  left: 21px;
+  z-index: 4;
+  display: flex;
+  align-items: flex-start;
+  justify-content: space-between;
+  gap: 12px;
+  pointer-events: none;
+}
+
+.board-location,
+.board-state {
+  display: inline-flex;
+  align-items: center;
+  gap: 9px;
+  min-height: 27px;
+  padding: 6px 10px;
+  border: 1px solid rgba(126, 99, 65, 0.22);
+  background: rgba(7, 6, 5, 0.62);
+  color: #b3a38c;
+  font-size: 8px;
+  font-weight: 600;
+  letter-spacing: 0.13em;
+  line-height: 1;
+  text-transform: uppercase;
+  backdrop-filter: blur(7px);
+}
+
+.board-depth {
+  color: #86755f;
+}
+
+.board-depth b {
+  margin-left: 3px;
+  color: var(--gold);
+  font-family: var(--display);
+  font-size: 11px;
+  font-weight: 600;
+}
+
+.board-location i {
+  width: 3px;
+  height: 3px;
+  border-radius: 50%;
+  background: var(--gold-deep);
+}
+
+.board-state {
+  color: #a99a82;
+  letter-spacing: 0.1em;
+}
+
+.board-vitals {
+  display: none;
+  align-items: center;
+  gap: 10px;
+  min-height: 25px;
+  padding: 5px 9px;
+  border: 1px solid rgba(126, 99, 65, 0.22);
+  background: rgba(7, 6, 5, 0.62);
+  color: #c4b397;
+  font-size: 9px;
+  line-height: 1;
+  backdrop-filter: blur(7px);
+}
+
+.board-vital {
+  display: inline-flex;
+  align-items: center;
+  gap: 4px;
+}
+
+.board-vital .icon {
+  width: 11px;
+  height: 11px;
+  color: #c77a5e;
+}
+
+.board-vital:nth-child(2) .icon {
+  color: var(--gold);
+}
+
+.board-vital b {
+  font-family: var(--sans);
+  font-size: 9px;
+  font-weight: 700;
+  font-variant-numeric: tabular-nums;
+}
+
+.board-vital-score {
+  padding-left: 9px;
+  border-left: 1px solid rgba(126, 99, 65, 0.24);
+}
+
+.board-vital-score b {
+  color: var(--gold-bright);
+}
+
+.live-dot {
+  position: relative;
+  display: inline-block;
+  width: 5px;
+  height: 5px;
+  border-radius: 50%;
+  background: var(--teal);
+  box-shadow: 0 0 8px rgba(107, 202, 180, 0.6);
+}
+
+.board-state.is-paused .live-dot {
+  background: var(--gold);
+  box-shadow: 0 0 8px rgba(215, 166, 91, 0.45);
+}
+
+.board-state.is-over .live-dot {
+  background: var(--danger);
+  box-shadow: 0 0 8px rgba(213, 107, 83, 0.55);
+}
+
+.board-state.is-idle .live-dot {
+  background: #6d6253;
+  box-shadow: none;
+}
+
+.canvas-shade {
+  position: absolute;
+  inset: 10px;
+  z-index: 2;
+  pointer-events: none;
+  background:
+    linear-gradient(180deg, rgba(4, 4, 3, 0.42), transparent 14%, transparent 85%, rgba(4, 4, 3, 0.34)),
+    linear-gradient(90deg, rgba(4, 4, 3, 0.25), transparent 10%, transparent 90%, rgba(4, 4, 3, 0.25));
+  box-shadow: inset 0 0 70px rgba(0, 0, 0, 0.4);
+}
+
+.board-corners {
+  position: absolute;
+  inset: 15px;
+  z-index: 3;
+  pointer-events: none;
+}
+
+.board-corners span::before,
+.board-corners span::after {
+  position: absolute;
+  border-color: rgba(211, 166, 97, 0.35);
+  border-style: solid;
+  content: "";
+}
+
+.board-corners span:first-child::before { top: 0; left: 0; width: 12px; height: 12px; border-width: 1px 0 0 1px; }
+.board-corners span:first-child::after { top: 0; right: 0; width: 12px; height: 12px; border-width: 1px 1px 0 0; }
+.board-corners span:last-child::before { bottom: 0; left: 0; width: 12px; height: 12px; border-width: 0 0 1px 1px; }
+.board-corners span:last-child::after { right: 0; bottom: 0; width: 12px; height: 12px; border-width: 0 1px 1px 0; }
+
+/* Level transition banner */
+.level-banner {
+  position: absolute;
+  top: 50%;
+  left: 50%;
+  z-index: 8;
+  display: flex;
+  width: min(420px, 76%);
+  padding: 22px 30px 24px;
+  border-top: 1px solid rgba(222, 178, 108, 0.4);
+  border-bottom: 1px solid rgba(222, 178, 108, 0.4);
+  background: linear-gradient(90deg, transparent, rgba(10, 8, 6, 0.92) 17%, rgba(10, 8, 6, 0.92) 83%, transparent);
+  opacity: 0;
+  transform: translate(-50%, -44%);
+  transition: opacity 380ms var(--ease-out), transform 380ms var(--ease-out);
+  flex-direction: column;
+  align-items: center;
+  gap: 8px;
+  pointer-events: none;
+  text-align: center;
+}
+
+.level-banner.is-visible {
+  opacity: 1;
+  transform: translate(-50%, -50%);
+}
+
+.banner-kicker {
+  color: var(--gold);
+  font-size: 8px;
+  font-weight: 700;
+  letter-spacing: 0.34em;
+}
+
+.level-banner strong {
+  color: var(--ink);
+  font-family: var(--display);
+  font-size: clamp(20px, 3vw, 29px);
+  font-weight: 500;
+  letter-spacing: 0.12em;
+}
+
+.banner-line {
+  width: 64px;
+  height: 1px;
+  margin-top: 5px;
+  background: linear-gradient(90deg, transparent, var(--gold-deep), transparent);
+}
+
+.toast {
+  position: absolute;
+  top: 72px;
+  left: 50%;
+  z-index: 9;
+  max-width: min(380px, 76%);
+  padding: 9px 16px;
+  border: 1px solid rgba(169, 128, 73, 0.34);
+  background: rgba(10, 8, 6, 0.92);
+  color: #d7c6aa;
+  font-size: 10px;
+  font-weight: 500;
+  letter-spacing: 0.06em;
+  opacity: 0;
+  transform: translate(-50%, -7px);
+  transition: opacity 220ms var(--ease-out), transform 220ms var(--ease-out);
+  pointer-events: none;
+  text-align: center;
+  backdrop-filter: blur(8px);
+}
+
+.toast.is-visible {
+  opacity: 1;
+  transform: translate(-50%, 0);
+}
+
+.toast.is-warning {
+  border-color: rgba(193, 102, 80, 0.4);
+  color: #e0a18d;
+}
+
+.toast.is-shard {
+  border-color: rgba(226, 169, 82, 0.5);
+  color: var(--gold-bright);
+}
+
+/* ---------------------------------------------
+   Underboard
+   --------------------------------------------- */
+
+.underboard {
+  display: flex;
+  flex: 0 0 47px;
+  align-items: center;
+  justify-content: space-between;
+  gap: 16px;
+  padding: 0 3px;
+}
+
+.inline-objective {
+  display: flex;
+  align-items: center;
+  gap: 10px;
+  min-width: 0;
+}
+
+.inline-objective-icon {
+  display: grid;
+  width: 33px;
+  height: 33px;
+  flex: 0 0 33px;
+  place-items: center;
+  border: 1px solid rgba(161, 124, 73, 0.3);
+  background: radial-gradient(circle, rgba(229, 172, 87, 0.12), transparent 72%);
+  transform: rotate(45deg);
+}
+
+.inline-objective-icon .icon {
+  width: 15px;
+  height: 15px;
+  color: var(--gold);
+  transform: rotate(-45deg);
+}
+
+.inline-objective-copy {
+  display: flex;
+  min-width: 0;
+  flex-direction: column;
+  gap: 3px;
+}
+
+.inline-objective-copy strong {
+  overflow: hidden;
+  color: #cbbb9f;
+  font-size: 11px;
+  font-weight: 600;
+  letter-spacing: 0.02em;
+  text-overflow: ellipsis;
+  white-space: nowrap;
+}
+
+.inline-progress {
+  margin-left: 3px;
+  padding: 4px 8px;
+  border: 1px solid rgba(161, 124, 73, 0.25);
+  color: var(--gold);
+  font-family: var(--display);
+  font-size: 10px;
+  letter-spacing: 0.1em;
+  white-space: nowrap;
+}
+
+.inline-progress.is-complete {
+  border-color: rgba(107, 202, 180, 0.3);
+  color: var(--teal);
+}
+
+.control-hints {
+  display: flex;
+  align-items: center;
+  gap: 11px;
+  flex: 0 0 auto;
+}
+
+.hint-item {
+  display: flex;
+  align-items: center;
+  gap: 3px;
+  color: #6e6252;
+  font-size: 8px;
+  font-weight: 600;
+  letter-spacing: 0.08em;
+  text-transform: uppercase;
+}
+
+.hint-text {
+  margin-left: 4px;
+}
+
+.hint-divider {
+  width: 1px;
+  height: 14px;
+  background: rgba(100, 81, 58, 0.25);
+}
+
+.keycap {
+  display: inline-grid;
+  min-width: 20px;
+  height: 20px;
+  padding: 0 5px;
+  place-items: center;
+  border: 1px solid #3c3024;
+  border-bottom-color: #241c14;
+  border-radius: 2px;
+  background: linear-gradient(180deg, #201a13, #15110d);
+  box-shadow: 0 2px 0 #0a0806;
+  color: #a99a83;
+  font-family: var(--sans);
+  font-size: 8px;
+  font-style: normal;
+  font-weight: 700;
+}
+
+.keycap.wide {
+  min-width: 26px;
+}
+
+/* ---------------------------------------------
+   Sidebar
+   --------------------------------------------- */
+
+.sidebar {
+  display: flex;
+  flex-direction: column;
+  gap: 11px;
+  min-height: 0;
+  overflow-y: auto;
+  scrollbar-width: thin;
+  scrollbar-color: #34291d transparent;
+}
+
+.sidebar::-webkit-scrollbar {
+  width: 4px;
+}
+
+.sidebar::-webkit-scrollbar-thumb {
+  background: #34291d;
+}
+
+.panel {
+  position: relative;
+  padding: 13px 14px;
+  border: 1px solid rgba(104, 83, 57, 0.56);
+  background:
+    linear-gradient(135deg, rgba(255, 220, 162, 0.04), transparent 34%),
+    linear-gradient(180deg, rgba(28, 23, 16, 0.96), rgba(14, 12, 8, 0.97));
+  box-shadow:
+    0 12px 32px rgba(0, 0, 0, 0.24),
+    inset 0 1px 0 rgba(232, 191, 129, 0.075);
+}
+
+.panel::before {
+  position: absolute;
+  top: 0;
+  right: 14px;
+  left: 14px;
+  height: 1px;
+  background: linear-gradient(90deg, transparent, rgba(180, 139, 83, 0.22), transparent);
+  content: "";
+}
+
+.panel-heading {
+  display: flex;
+  align-items: center;
+  justify-content: space-between;
+  gap: 10px;
+  padding-bottom: 9px;
+  border-bottom: 1px solid rgba(98, 78, 54, 0.23);
+  color: #c7b698;
+  font-size: 9.5px;
+  font-weight: 700;
+  letter-spacing: 0.18em;
+  line-height: 1;
+  text-transform: uppercase;
+}
+
+.panel-code,
+.map-progress {
+  color: #7d6f5b;
+  font-size: 7px;
+  font-weight: 600;
+  letter-spacing: 0.13em;
+  white-space: nowrap;
+}
+
+.map-progress b {
+  color: #baa585;
+  font-weight: 700;
+}
+
+.heading-icon {
+  width: 13px;
+  height: 13px;
+  color: var(--faint);
+}
+
+.status-panel {
+  flex: 0 0 auto;
+}
+
+.depth-row {
+  display: flex;
+  align-items: flex-end;
+  justify-content: space-between;
+  gap: 12px;
+  padding: 11px 1px 10px;
+}
+
+.depth-copy {
+  min-width: 0;
+}
+
+.depth-value {
+  display: flex;
+  align-items: baseline;
+  gap: 5px;
+  margin: 1px 0 2px;
+  font-family: var(--display);
+  line-height: 1;
+}
+
+#depthNumeral {
+  color: var(--gold);
+  font-size: 37px;
+  font-weight: 500;
+  letter-spacing: 0.02em;
+  text-shadow: 0 0 28px rgba(213, 161, 83, 0.15);
+}
+
+.depth-value em {
+  color: #665947;
+  font-family: var(--sans);
+  font-size: 8px;
+  font-style: normal;
+  font-weight: 700;
+  letter-spacing: 0.12em;
+}
+
+.depth-name {
+  display: block;
+  overflow: hidden;
+  color: #b8a78e;
+  font-size: 10.5px;
+  font-weight: 600;
+  letter-spacing: 0.05em;
+  text-overflow: ellipsis;
+  white-space: nowrap;
+}
+
+.score-copy {
+  padding-bottom: 4px;
+  text-align: right;
+}
+
+#scoreValue {
+  color: #f1e7d5;
+  font-family: var(--display);
+  font-size: 26px;
+  font-weight: 500;
+  letter-spacing: 0.02em;
+  line-height: 1.15;
+  font-variant-numeric: tabular-nums;
+}
+
+.vitals-row {
+  display: grid;
+  grid-template-columns: 1fr auto auto;
+  gap: 12px;
+  padding: 10px 0;
+  border-top: 1px solid rgba(98, 78, 54, 0.2);
+  border-bottom: 1px solid rgba(98, 78, 54, 0.2);
+}
+
+.vital {
+  min-width: 0;
+}
+
+.hearts,
+.shard-pips {
+  display: flex;
+  align-items: center;
+  min-height: 19px;
+  gap: 3px;
+  margin-top: 3px;
+}
+
+.heart {
+  width: 15px;
+  height: 15px;
+  color: #d46e51;
+  filter: drop-shadow(0 0 5px rgba(206, 92, 66, 0.17));
+  transition: color 260ms ease, opacity 260ms ease, transform 260ms ease;
+}
+
+.heart.is-empty {
+  color: #4b4135;
+  opacity: 0.63;
+  filter: none;
+  transform: scale(0.9);
+}
+
+#timeValue {
+  display: block;
+  margin-top: 3px;
+  color: #c1b299;
+  font-family: var(--sans);
+  font-size: 14px;
+  font-weight: 600;
+  letter-spacing: 0.05em;
+  line-height: 19px;
+  font-variant-numeric: tabular-nums;
+}
+
+.shard-pip {
+  display: grid;
+  width: 16px;
+  height: 16px;
+  place-items: center;
+  border: 1px solid rgba(123, 98, 66, 0.36);
+  transform: rotate(45deg);
+  transition: border-color 260ms ease, background 260ms ease, box-shadow 260ms ease;
+}
+
+.shard-pip .icon {
+  width: 10px;
+  height: 10px;
+  color: #594b39;
+  transform: rotate(-45deg);
+  transition: color 260ms ease, filter 260ms ease;
+}
+
+.shard-pip.is-filled {
+  border-color: rgba(235, 181, 91, 0.58);
+  background: rgba(213, 157, 71, 0.1);
+  box-shadow: 0 0 12px rgba(215, 158, 72, 0.15);
+}
+
+.shard-pip.is-filled .icon {
+  color: var(--gold-bright);
+  filter: drop-shadow(0 0 4px rgba(247, 194, 104, 0.5));
+}
+
+.objective-card {
+  margin-top: 11px;
+  padding: 10px 10px 11px;
+  border: 1px solid rgba(176, 134, 78, 0.18);
+  background:
+    linear-gradient(120deg, rgba(214, 163, 86, 0.06), transparent 64%),
+    rgba(9, 8, 6, 0.32);
+}
+
+.objective-topline {
+  display: flex;
+  align-items: center;
+  justify-content: space-between;
+  gap: 8px;
+}
+
+.objective-count {
+  color: var(--gold);
+  font-family: var(--display);
+  font-size: 9px;
+  letter-spacing: 0.08em;
+  white-space: nowrap;
+}
+
+.objective-card > strong {
+  display: block;
+  margin-top: 6px;
+  overflow: hidden;
+  color: #d2c2a8;
+  font-size: 11.5px;
+  font-weight: 600;
+  letter-spacing: 0.02em;
+  text-overflow: ellipsis;
+  white-space: nowrap;
+}
+
+.objective-card > p {
+  margin: 4px 0 9px;
+  color: #958470;
+  font-size: 9px;
+  line-height: 1.55;
+}
+
+.progress-track {
+  position: relative;
+  height: 2px;
+  overflow: hidden;
+  background: #2a2118;
+}
+
+.progress-track > span {
+  display: block;
+  width: 0;
+  height: 100%;
+  background: linear-gradient(90deg, #9b672e, var(--gold-bright));
+  box-shadow: 0 0 8px rgba(230, 177, 92, 0.5);
+  transition: width 420ms var(--ease-out), background 400ms ease;
+}
+
+.progress-track > span.is-complete {
+  background: linear-gradient(90deg, #3d8d7c, var(--teal));
+  box-shadow: 0 0 8px rgba(107, 202, 180, 0.45);
+}
+
+/* Map panel */
+
+.map-panel {
+  flex: 0 0 auto;
+}
+
+.minimap-frame {
+  position: relative;
+  height: 151px;
+  margin: 10px 0 8px;
+  overflow: hidden;
+  border: 1px solid rgba(104, 82, 56, 0.3);
+  background:
+    radial-gradient(ellipse at 50% 45%, rgba(83, 63, 39, 0.1), transparent 70%),
+    #090806;
+  box-shadow: inset 0 0 25px rgba(0, 0, 0, 0.6);
+}
+
+#minimapCanvas {
+  display: block;
+  width: 100%;
+  height: 100%;
+}
+
+.north-mark {
+  position: absolute;
+  top: 5px;
+  right: 7px;
+  color: #6b5d49;
+  font-family: var(--display);
+  font-size: 7px;
+  letter-spacing: 0.1em;
+}
+
+.map-scanline {
+  position: absolute;
+  inset: 0;
+  pointer-events: none;
+  background: linear-gradient(180deg, transparent 0%, rgba(222, 180, 111, 0.035) 50%, transparent 100%);
+  background-size: 100% 40px;
+  opacity: 0.65;
+  animation: map-scan 7s linear infinite;
+}
+
+@keyframes map-scan {
+  from { background-position: 0 -60px; }
+  to { background-position: 0 190px; }
+}
+
+.map-legend {
+  display: flex;
+  align-items: center;
+  gap: 13px;
+  color: #6f6250;
+  font-size: 8px;
+  letter-spacing: 0.03em;
+}
+
+.map-legend > span {
+  display: inline-flex;
+  align-items: center;
+  gap: 5px;
+}
+
+.legend-dot {
+  width: 4px;
+  height: 4px;
+  border-radius: 50%;
+}
+
+.player-dot { background: #f3d79f; box-shadow: 0 0 4px rgba(243, 215, 159, 0.7); }
+.shard-dot { background: var(--gold); box-shadow: 0 0 4px rgba(215, 166, 91, 0.6); }
+.exit-dot { background: var(--teal); box-shadow: 0 0 4px rgba(107, 202, 180, 0.6); }
+
+/* Log panel */
+
+.log-panel {
+  display: flex;
+  flex: 1 0 116px;
+  min-height: 116px;
+  flex-direction: column;
+}
+
+.event-log {
+  display: flex;
+  flex: 1;
+  flex-direction: column;
+  gap: 8px;
+  min-height: 0;
+  margin: 10px 0 0;
+  padding: 0;
+  overflow: hidden;
+  list-style: none;
+}
+
+.log-entry {
+  display: grid;
+  grid-template-columns: 5px minmax(0, 1fr) auto;
+  align-items: baseline;
+  gap: 8px;
+  color: #a3937a;
+  font-size: 9px;
+  line-height: 1.5;
+  animation: log-in 280ms var(--ease-out) both;
+}
+
+.log-entry:first-child {
+  color: #c4b399;
+}
+
+.log-mark {
+  width: 4px;
+  height: 4px;
+  border: 1px solid #8c744f;
+  transform: rotate(45deg) translateY(-1px);
+}
+
+.log-entry.is-shard .log-mark { border-color: var(--gold-bright); background: rgba(215, 166, 91, 0.35); }
+.log-entry.is-danger .log-mark { border-color: var(--danger); background: rgba(213, 107, 83, 0.24); }
+.log-entry.is-teal .log-mark { border-color: var(--teal); background: rgba(107, 202, 180, 0.22); }
+
+.log-text {
+  overflow: hidden;
+  text-overflow: ellipsis;
+  white-space: nowrap;
+}
+
+.log-time {
+  color: #544a3c;
+  font-size: 7px;
+  font-weight: 600;
+  letter-spacing: 0.05em;
+  font-variant-numeric: tabular-nums;
+}
+
+@keyframes log-in {
+  from { opacity: 0; transform: translateY(-3px); }
+  to { opacity: 1; transform: translateY(0); }
+}
+
+/* ---------------------------------------------
+   Footer
+   --------------------------------------------- */
+
+.footer {
+  display: flex;
+  flex: 0 0 22px;
+  align-items: flex-end;
+  justify-content: space-between;
+  gap: 20px;
+  padding-top: 8px;
+  border-top: 1px solid rgba(83, 66, 47, 0.18);
+  color: #5f5547;
+  font-size: 8px;
+  font-weight: 500;
+  letter-spacing: 0.03em;
+}
+
+.footer-controls {
+  display: inline-flex;
+  align-items: center;
+  gap: 5px;
+}
+
+.footer-controls .icon {
+  width: 12px;
+  height: 12px;
+  margin-right: 2px;
+  color: #6c5c47;
+}
+
+.footer-sep {
+  color: #3f372c;
+}
+
+.footer-credit {
+  color: #4d4539;
+  font-size: 7px;
+  letter-spacing: 0.13em;
+}
+
+.footer-credit b {
+  color: #6d5b44;
+  font-weight: 600;
+}
+
+/* ---------------------------------------------
+   Mobile controls
+   --------------------------------------------- */
+
+.mobile-controls {
+  position: fixed;
+  right: max(16px, env(safe-area-inset-right));
+  bottom: max(58px, calc(env(safe-area-inset-bottom) + 54px));
+  z-index: 12;
+  display: none;
+  grid-template-columns: repeat(3, 42px);
+  grid-template-rows: repeat(3, 42px);
+  gap: 2px;
+  opacity: 0.9;
+  user-select: none;
+  -webkit-user-select: none;
+}
+
+.dpad-button,
+.dpad-center {
+  display: grid;
+  place-items: center;
+  border: 1px solid rgba(157, 121, 74, 0.25);
+  background: rgba(13, 11, 8, 0.82);
+  color: #b49b74;
+  backdrop-filter: blur(8px);
+  touch-action: none;
+  -webkit-tap-highlight-color: transparent;
+}
+
+.dpad-button {
+  border-radius: 2px;
+  box-shadow: inset 0 1px 0 rgba(240, 201, 139, 0.05);
+  transition: background 100ms ease, color 100ms ease, transform 100ms ease;
+}
+
+.dpad-button:active,
+.dpad-button.is-pressed {
+  background: rgba(201, 153, 84, 0.2);
+  color: var(--gold-bright);
+  transform: scale(0.93);
+}
+
+.dpad-button span {
+  width: 9px;
+  height: 9px;
+  border-top: 1.5px solid currentColor;
+  border-left: 1.5px solid currentColor;
+}
+
+.dpad-up { grid-column: 2; grid-row: 1; }
+.dpad-left { grid-column: 1; grid-row: 2; }
+.dpad-center { grid-column: 2; grid-row: 2; border-color: rgba(157, 121, 74, 0.12); }
+.dpad-center .icon { width: 14px; height: 14px; color: #7c6649; }
+.dpad-right { grid-column: 3; grid-row: 2; }
+.dpad-down { grid-column: 2; grid-row: 3; }
+
+.dpad-up span { transform: rotate(45deg) translate(2px, 2px); }
+.dpad-left span { transform: rotate(-45deg) translate(2px, 2px); }
+.dpad-right span { transform: rotate(135deg) translate(2px, 2px); }
+.dpad-down span { transform: rotate(225deg) translate(2px, 2px); }
+
+/* ---------------------------------------------
+   Overlay system
+   --------------------------------------------- */
+
+.overlay-root {
+  position: fixed;
+  inset: 0;
+  z-index: 50;
+  display: grid;
+  overflow-y: auto;
+  padding: 26px;
+  place-items: center;
+}
+
+.overlay-veil {
+  position: fixed;
+  inset: 0;
+  background:
+    radial-gradient(ellipse 55% 54% at 50% 45%, rgba(7, 6, 5, 0.88) 0%, rgba(6, 5, 4, 0.57) 62%, rgba(5, 4, 3, 0.7) 100%),
+    radial-gradient(ellipse at 50% 42%, rgba(67, 48, 27, 0.12), transparent 58%);
+  backdrop-filter: blur(5px) saturate(0.84);
+  animation: veil-in 360ms ease both;
+}
+
+.overlay-content {
+  position: relative;
+  z-index: 1;
+  width: min(100%, 760px);
+  animation: overlay-in 500ms var(--ease-out) both;
+}
+
+@keyframes veil-in {
+  from { opacity: 0; }
+  to { opacity: 1; }
+}
+
+@keyframes overlay-in {
+  from { opacity: 0; transform: translateY(12px) scale(0.992); }
+  to { opacity: 1; transform: translateY(0) scale(1); }
+}
+
+/* Start screen */
+
+.start-screen {
+  position: relative;
+  width: min(100%, 760px);
+  margin: auto;
+  padding: 20px 10px 8px;
+  text-align: center;
+}
+
+.start-screen::before {
+  position: absolute;
+  top: 35%;
+  left: 50%;
+  z-index: -1;
+  width: 680px;
+  height: 470px;
+  max-width: 100vw;
+  background: radial-gradient(ellipse, rgba(143, 97, 47, 0.18), transparent 66%);
+  content: "";
+  pointer-events: none;
+  transform: translate(-50%, -50%);
+}
+
+.start-embers {
+  position: absolute;
+  inset: 0;
+  z-index: -1;
+  overflow: hidden;
+  pointer-events: none;
+}
+
+.start-embers i {
+  position: absolute;
+  display: block;
+  width: 2px;
+  height: 2px;
+  border-radius: 50%;
+  background: #e0a85d;
+  box-shadow: 0 0 7px 1px rgba(224, 168, 93, 0.48);
+  animation: start-ember 9s ease-in-out infinite;
+  opacity: 0;
+}
+
+.start-embers i:nth-child(1) { top: 19%; left: 9%; animation-delay: 0s; }
+.start-embers i:nth-child(2) { top: 70%; left: 15%; animation-delay: 2.1s; animation-duration: 11s; }
+.start-embers i:nth-child(3) { top: 35%; right: 8%; animation-delay: 4.2s; animation-duration: 8s; }
+.start-embers i:nth-child(4) { top: 78%; right: 14%; animation-delay: 1.1s; animation-duration: 12s; }
+.start-embers i:nth-child(5) { top: 11%; right: 31%; animation-delay: 5.8s; animation-duration: 10s; }
+
+@keyframes start-ember {
+  0%, 100% { opacity: 0; transform: translate3d(0, 8px, 0) scale(0.6); }
+  25% { opacity: 0.65; }
+  60% { opacity: 0.28; transform: translate3d(9px, -45px, 0) scale(1); }
+  85% { opacity: 0; transform: translate3d(-4px, -80px, 0) scale(0.4); }
+}
+
+.title-ornament {
+  display: flex;
+  align-items: center;
+  justify-content: center;
+  gap: 13px;
+  margin-bottom: 15px;
+}
+
+.title-ornament span {
+  width: 54px;
+  height: 1px;
+  background: linear-gradient(90deg, transparent, rgba(215, 166, 91, 0.62));
+}
+
+.title-ornament span:last-child {
+  background: linear-gradient(90deg, rgba(215, 166, 91, 0.62), transparent);
+}
+
+.title-ornament i {
+  display: block;
+  width: 7px;
+  height: 7px;
+  border: 1px solid rgba(233, 190, 120, 0.8);
+  background: rgba(215, 166, 91, 0.08);
+  transform: rotate(45deg);
+}
+
+.start-kicker {
+  margin: 0 0 18px;
+  color: var(--gold);
+  font-size: 9px;
+  font-weight: 700;
+  letter-spacing: 0.34em;
+  line-height: 1.5;
+  text-transform: uppercase;
+}
+
+.game-title {
+  margin: 0;
+  color: var(--ink);
+  font-family: var(--display);
+  font-size: clamp(55px, 8.4vw, 106px);
+  font-weight: 500;
+  letter-spacing: 0.065em;
+  line-height: 0.87;
+  text-transform: uppercase;
+  text-indent: 0.065em;
+  text-shadow: 0 2px 30px rgba(0, 0, 0, 0.6);
+}
+
+.game-title span {
+  display: block;
+}
+
+.game-title .title-gold {
+  margin-top: 5px;
+  background: linear-gradient(180deg, #f8e2b2 0%, #e2b56e 44%, #b37a38 77%, #8b5a27 100%);
+  background-clip: text;
+  color: transparent;
+  filter: drop-shadow(0 0 30px rgba(194, 136, 63, 0.14)) drop-shadow(0 2px 1px rgba(0, 0, 0, 0.65));
+  -webkit-background-clip: text;
+  -webkit-text-fill-color: transparent;
+}
+
+.title-rule {
+  display: flex;
+  align-items: center;
+  justify-content: center;
+  gap: 14px;
+  width: min(390px, 72%);
+  margin: 24px auto 19px;
+}
+
+.title-rule span {
+  flex: 1;
+  height: 1px;
+}
+
+.title-rule span:first-child {
+  background: linear-gradient(90deg, transparent, rgba(158, 123, 76, 0.54));
+}
+
+.title-rule span:last-child {
+  background: linear-gradient(90deg, rgba(158, 123, 76, 0.54), transparent);
+}
+
+.title-rule i {
+  width: 4px;
+  height: 4px;
+  border-radius: 50%;
+  background: var(--gold-deep);
+  box-shadow: 7px 0 0 -1px rgba(117, 89, 54, 0.5), -7px 0 0 -1px rgba(117, 89, 54, 0.5);
+}
+
+.start-lede {
+  max-width: 505px;
+  margin: 0 auto;
+  color: #aa9b83;
+  font-size: 12px;
+  font-weight: 400;
+  letter-spacing: 0.025em;
+  line-height: 1.9;
+}
+
+.start-actions {
+  display: flex;
+  align-items: center;
+  justify-content: center;
+  gap: 10px;
+  margin-top: 27px;
+}
+
+.btn {
+  position: relative;
+  display: inline-flex;
+  align-items: center;
+  justify-content: center;
+  gap: 11px;
+  min-height: 46px;
+  padding: 0 21px;
+  overflow: hidden;
+  border: 1px solid transparent;
+  border-radius: 2px;
+  font-size: 10px;
+  font-weight: 700;
+  letter-spacing: 0.17em;
+  line-height: 1;
+  text-transform: uppercase;
+  transition: transform 180ms var(--ease-out), box-shadow 180ms var(--ease-out), background 180ms ease, border-color 180ms ease, color 180ms ease;
+}
+
+.btn .icon {
+  width: 15px;
+  height: 15px;
+  transition: transform 180ms var(--ease-out);
+}
+
+.btn:hover .icon {
+  transform: translateX(3px);
+}
+
+.btn:active {
+  transform: translateY(0) scale(0.99);
+}
+
+.btn-primary {
+  border-color: rgba(242, 209, 146, 0.55);
+  background: linear-gradient(180deg, #ebc887 0%, #d4a760 52%, #b5813f 100%);
+  box-shadow:
+    0 9px 28px rgba(135, 88, 38, 0.22),
+    inset 0 1px 0 rgba(255, 243, 210, 0.65),
+    inset 0 -1px 0 rgba(85, 52, 17, 0.36);
+  color: #21160b;
+}
+
+.btn-primary::after {
+  position: absolute;
+  top: -80%;
+  left: -35%;
+  width: 24%;
+  height: 260%;
+  background: linear-gradient(90deg, transparent, rgba(255, 249, 227, 0.35), transparent);
+  content: "";
+  transform: rotate(20deg);
+  transition: left 550ms var(--ease-out);
+}
+
+.btn-primary:hover {
+  background: linear-gradient(180deg, #f6dda5 0%, #e2b66d 52%, #c28d47 100%);
+  box-shadow:
+    0 12px 38px rgba(161, 107, 45, 0.3),
+    inset 0 1px 0 rgba(255, 247, 218, 0.8),
+    inset 0 -1px 0 rgba(85, 52, 17, 0.3);
+  transform: translateY(-2px);
+}
+
+.btn-primary:hover::after {
+  left: 120%;
+}
+
+.btn-ghost {
+  border-color: rgba(139, 112, 78, 0.34);
+  background: rgba(20, 16, 11, 0.44);
+  color: #ad9c84;
+}
+
+.btn-ghost:hover {
+  border-color: rgba(190, 150, 96, 0.5);
+  background: rgba(215, 166, 91, 0.06);
+  color: var(--gold-bright);
+  transform: translateY(-2px);
+}
+
+.btn-ghost:hover .icon {
+  transform: none;
+}
+
+.start-meta {
+  display: flex;
+  align-items: center;
+  justify-content: center;
+  gap: 13px;
+  margin-top: 28px;
+  color: #756756;
+  font-size: 8px;
+  font-weight: 500;
+  letter-spacing: 0.11em;
+  text-transform: uppercase;
+}
+
+.start-meta > span {
+  display: inline-flex;
+  align-items: baseline;
+  gap: 5px;
+}
+
+.start-meta b {
+  color: #b59465;
+  font-family: var(--display);
+  font-size: 12px;
+  font-weight: 500;
+  letter-spacing: 0.06em;
+}
+
+.start-meta .meta-diamond {
+  width: 3px;
+  height: 3px;
+  border: 1px solid rgba(142, 110, 69, 0.5);
+  transform: rotate(45deg);
+}
+
+.start-hint {
+  margin: 34px 0 0;
+  color: #5f5445;
+  font-size: 8px;
+  font-weight: 500;
+  letter-spacing: 0.1em;
+  line-height: 1.6;
+  text-transform: uppercase;
+}
+
+.start-hint .hint-key {
+  display: inline-block;
+  margin: 0 3px;
+  color: #8e7c64;
+}
+
+.start-hint .hint-sep {
+  display: inline-block;
+  width: 2px;
+  height: 2px;
+  margin: 0 7px 2px;
+  border-radius: 50%;
+  background: #554a3b;
+}
+
+.wide-break {
+  display: block;
+}
+
+.overlay-root::-webkit-scrollbar {
+  width: 5px;
+}
+
+.overlay-root::-webkit-scrollbar-thumb {
+  background: #3c3022;
+}
+
+/* Generic modal screens */
+
+.modal-shell {
+  position: relative;
+  width: min(100%, 660px);
+  margin: auto;
+  padding: 26px 30px 25px;
+  border: 1px solid rgba(144, 112, 72, 0.48);
+  background:
+    linear-gradient(135deg, rgba(255, 222, 167, 0.035), transparent 28%),
+    linear-gradient(160deg, #17130e 0%, #0d0b08 68%, #0b0907 100%);
+  box-shadow:
+    0 35px 110px rgba(0, 0, 0, 0.68),
+    inset 0 1px 0 rgba(244, 206, 145, 0.08),
+    inset 0 0 0 1px rgba(0, 0, 0, 0.5);
+}
+
+.modal-shell::before,
+.modal-shell::after {
+  position: absolute;
+  width: 19px;
+  height: 19px;
+  border-color: rgba(215, 166, 91, 0.55);
+  border-style: solid;
+  content: "";
+  pointer-events: none;
+}
+
+.modal-shell::before {
+  top: 5px;
+  left: 5px;
+  border-width: 1px 0 0 1px;
+}
+
+.modal-shell::after {
+  right: 5px;
+  bottom: 5px;
+  border-width: 0 1px 1px 0;
+}
+
+.modal-header {
+  position: relative;
+  padding-bottom: 16px;
+  border-bottom: 1px solid rgba(114, 90, 59, 0.27);
+}
+
+.modal-kicker {
+  margin: 0 0 7px;
+  color: var(--gold);
+  font-size: 8px;
+  font-weight: 700;
+  letter-spacing: 0.3em;
+  line-height: 1;
+  text-transform: uppercase;
+}
+
+.modal-header h2 {
+  margin: 0;
+  color: var(--ink);
+  font-family: var(--display);
+  font-size: clamp(25px, 3.4vw, 34px);
+  font-weight: 500;
+  letter-spacing: 0.08em;
+  line-height: 1.18;
+}
+
+.modal-subtitle {
+  max-width: 430px;
+  margin: 7px 0 0;
+  color: #8c7e6a;
+  font-size: 10px;
+  line-height: 1.65;
+}
+
+.modal-close {
+  position: absolute;
+  top: -2px;
+  right: -3px;
+  display: grid;
+  width: 30px;
+  height: 30px;
+  place-items: center;
+  border: 1px solid rgba(113, 91, 63, 0.3);
+  background: rgba(10, 8, 6, 0.55);
+  color: #8f7e67;
+  transition: color 160ms ease, border-color 160ms ease, background 160ms ease;
+}
+
+.modal-close:hover {
+  border-color: rgba(201, 155, 93, 0.48);
+  background: rgba(215, 166, 91, 0.06);
+  color: var(--gold-bright);
+}
+
+.modal-close .icon {
+  width: 13px;
+  height: 13px;
+}
+
+/* Help */
+
+.help-modal {
+  width: min(100%, 760px);
+}
+
+.help-grid {
+  display: grid;
+  grid-template-columns: repeat(3, 1fr);
+  gap: 9px;
+  margin: 18px 0;
+}
+
+.help-card {
+  padding: 14px 12px 13px;
+  border: 1px solid rgba(109, 88, 61, 0.28);
+  background: rgba(9, 8, 6, 0.35);
+}
+
+.help-card-icon {
+  display: grid;
+  width: 30px;
+  height: 30px;
+  margin-bottom: 10px;
+  place-items: center;
+  border: 1px solid rgba(202, 156, 92, 0.28);
+  color: var(--gold);
+  transform: rotate(45deg);
+}
+
+.help-card-icon .icon {
+  width: 15px;
+  height: 15px;
+  transform: rotate(-45deg);
+}
+
+.help-card:nth-child(2) .help-card-icon {
+  border-color: rgba(207, 103, 82, 0.32);
+  color: #d37b62;
+}
+
+.help-card:nth-child(3) .help-card-icon {
+  border-color: rgba(107, 202, 180, 0.28);
+  color: var(--teal);
+}
+
+.help-card h3 {
+  margin: 0 0 5px;
+  color: #cabba2;
+  font-size: 11px;
+  font-weight: 700;
+  letter-spacing: 0.03em;
+}
+
+.help-card p {
+  margin: 0;
+  color: #7e7160;
+  font-size: 9px;
+  line-height: 1.7;
+}
+
+.help-card p b {
+  color: #b29a74;
+  font-weight: 600;
+}
+
+.controls-block {
+  padding: 13px 14px;
+  border: 1px solid rgba(109, 88, 61, 0.24);
+  background: rgba(8, 7, 5, 0.26);
+}
+
+.controls-block h3 {
+  margin: 0 0 9px;
+  color: #857660;
+  font-size: 8px;
+  font-weight: 700;
+  letter-spacing: 0.2em;
+  text-transform: uppercase;
+}
+
+.control-table {
+  display: grid;
+  grid-template-columns: repeat(2, minmax(0, 1fr));
+  gap: 7px 22px;
+}
+
+.control-line {
+  display: flex;
+  align-items: center;
+  justify-content: space-between;
+  gap: 12px;
+  min-height: 22px;
+  color: #948570;
+  font-size: 9px;
+}
+
+.control-line > span:last-child {
+  display: flex;
+  flex-wrap: wrap;
+  justify-content: flex-end;
+  gap: 3px;
+}
+
+.control-note {
+  margin: 13px 0 0;
+  color: #6d6151;
+  font-size: 9px;
+  line-height: 1.7;
+}
+
+.modal-actions {
+  display: flex;
+  align-items: center;
+  gap: 9px;
+  margin-top: 20px;
+}
+
+.modal-actions .btn {
+  min-height: 42px;
+  font-size: 9px;
+}
+
+.modal-actions .btn-primary {
+  flex: 1;
+}
+
+/* Pause */
+
+.pause-modal {
+  width: min(100%, 430px);
+  text-align: center;
+}
+
+.pause-emblem {
+  position: relative;
+  display: grid;
+  width: 54px;
+  height: 54px;
+  margin: 0 auto 17px;
+  place-items: center;
+  border: 1px solid rgba(191, 148, 88, 0.45);
+  background: radial-gradient(circle, rgba(210, 160, 84, 0.12), transparent 70%);
+  transform: rotate(45deg);
+}
+
+.pause-emblem::after {
+  position: absolute;
+  inset: 6px;
+  border: 1px solid rgba(138, 108, 67, 0.28);
+  content: "";
+}
+
+.pause-emblem .icon {
+  width: 21px;
+  height: 21px;
+  color: var(--gold);
+  transform: rotate(-45deg);
+}
+
+.pause-modal .modal-header {
+  border-bottom: 0;
+  padding-bottom: 4px;
+}
+
+.pause-modal .modal-kicker {
+  margin-bottom: 9px;
+}
+
+.pause-stats {
+  display: grid;
+  grid-template-columns: repeat(3, 1fr);
+  margin: 17px 0 20px;
+  border-top: 1px solid rgba(109, 88, 61, 0.23);
+  border-bottom: 1px solid rgba(109, 88, 61, 0.23);
+}
+
+.pause-stat {
+  padding: 11px 7px;
+}
+
+.pause-stat + .pause-stat {
+  border-left: 1px solid rgba(109, 88, 61, 0.2);
+}
+
+.pause-stat span {
+  display: block;
+  color: #6f6352;
+  font-size: 7px;
+  font-weight: 700;
+  letter-spacing: 0.16em;
+  text-transform: uppercase;
+}
+
+.pause-stat strong {
+  display: block;
+  margin-top: 5px;
+  color: #c8b89e;
+  font-family: var(--display);
+  font-size: 16px;
+  font-weight: 500;
+  letter-spacing: 0.05em;
+}
+
+.pause-actions {
+  display: flex;
+  flex-direction: column;
+  gap: 7px;
+}
+
+.pause-actions .btn {
+  width: 100%;
+  min-height: 41px;
+  font-size: 9px;
+}
+
+.pause-actions .btn-ghost .icon {
+  width: 14px;
+  height: 14px;
+}
+
+/* End screen */
+
+.end-screen {
+  width: min(100%, 610px);
+  text-align: center;
+}
+
+.end-emblem {
+  position: relative;
+  display: grid;
+  width: 62px;
+  height: 62px;
+  margin: 2px auto 20px;
+  place-items: center;
+  border: 1px solid rgba(210, 163, 93, 0.5);
+  background: radial-gradient(circle, rgba(215, 166, 91, 0.13), transparent 69%);
+  transform: rotate(45deg);
+}
+
+.end-emblem::before {
+  position: absolute;
+  inset: 7px;
+  border: 1px solid rgba(155, 120, 71, 0.28);
+  content: "";
+}
+
+.end-emblem .icon {
+  width: 27px;
+  height: 27px;
+  color: var(--gold);
+  transform: rotate(-45deg);
+}
+
+.end-screen.is-defeat .end-emblem {
+  border-color: rgba(184, 92, 72, 0.44);
+  background: radial-gradient(circle, rgba(173, 78, 60, 0.13), transparent 69%);
+}
+
+.end-screen.is-defeat .end-emblem .icon {
+  color: #c97962;
+}
+
+.end-screen .modal-kicker {
+  color: #b29a78;
+}
+
+.end-screen.is-defeat .modal-kicker {
+  color: #aa7565;
+}
+
+.end-screen h2 {
+  margin: 0;
+  color: var(--ink);
+  font-family: var(--display);
+  font-size: clamp(30px, 4.5vw, 46px);
+  font-weight: 500;
+  letter-spacing: 0.08em;
+  line-height: 1.15;
+}
+
+.end-screen.is-defeat h2 {
+  color: #d5b6a8;
+}
+
+.end-screen .end-subtitle {
+  margin: 9px auto 0;
+  max-width: 350px;
+  color: #8d7f6c;
+  font-size: 10px;
+  line-height: 1.7;
+}
+
+.end-score {
+  margin: 19px 0 0;
+  padding: 15px 0 12px;
+  border-top: 1px solid rgba(115, 91, 60, 0.27);
+}
+
+.end-score-label {
+  display: block;
+  color: #776a57;
+  font-size: 7px;
+  font-weight: 700;
+  letter-spacing: 0.24em;
+  text-transform: uppercase;
+}
+
+.end-score-value {
+  display: block;
+  margin-top: 4px;
+  color: var(--gold-bright);
+  font-family: var(--display);
+  font-size: 37px;
+  font-weight: 500;
+  letter-spacing: 0.05em;
+  line-height: 1.1;
+  text-shadow: 0 0 35px rgba(211, 157, 77, 0.16);
+}
+
+.end-screen.is-defeat .end-score-value {
+  color: #c8b298;
+}
+
+.end-stats {
+  display: grid;
+  grid-template-columns: repeat(4, 1fr);
+  margin-top: 4px;
+  border-top: 1px solid rgba(115, 91, 60, 0.22);
+  border-bottom: 1px solid rgba(115, 91, 60, 0.22);
+}
+
+.end-stat {
+  padding: 11px 6px;
+}
+
+.end-stat + .end-stat {
+  border-left: 1px solid rgba(115, 91, 60, 0.18);
+}
+
+.end-stat span {
+  display: block;
+  color: #6b5f4f;
+  font-size: 7px;
+  font-weight: 600;
+  letter-spacing: 0.12em;
+  text-transform: uppercase;
+}
+
+.end-stat strong {
+  display: block;
+  margin-top: 4px;
+  color: #bcab92;
+  font-size: 11px;
+  font-weight: 600;
+}
+
+.end-actions {
+  display: flex;
+  gap: 8px;
+  margin-top: 19px;
+}
+
+.end-actions .btn {
+  flex: 1;
+  min-height: 43px;
+  font-size: 9px;
+}
+
+/* ---------------------------------------------
+   Responsive
+   --------------------------------------------- */
+
+@media (max-width: 1240px) {
+  .app { padding-right: 20px; padding-left: 20px; }
+  .main { grid-template-columns: minmax(0, 1fr) 286px; gap: 14px; }
+  .sidebar { gap: 9px; }
+  .panel { padding: 12px 12px; }
+  .minimap-frame { height: 137px; }
+  .best-chip { display: none; }
+}
+
+@media (max-width: 1010px) {
+  .app { padding: 14px 16px 10px; }
+  .main { grid-template-columns: minmax(0, 1fr) 260px; gap: 12px; padding-top: 13px; }
+  .brand-title { font-size: 17px; }
+  .button-label { display: none; }
+  .icon-button { width: 32px; padding: 6px; }
+  .minimap-frame { height: 122px; }
+  .objective-card > p { display: none; }
+  .objective-card > strong { margin-bottom: 9px; }
+  .vitals-row { gap: 8px; }
+  .control-hints .hint-item:first-child .hint-text { display: none; }
+}
+
+@media (max-width: 820px) {
+  body { overflow: hidden; }
+  .app { width: 100%; padding: 8px 10px 0; }
+  .topbar { min-height: 48px; padding-bottom: 8px; }
+  .brand { gap: 9px; }
+  .brand-sigil { width: 31px; height: 31px; flex-basis: 31px; }
+  .brand-sigil .icon { width: 17px; height: 17px; }
+  .brand-eyebrow { font-size: 6.5px; letter-spacing: 0.16em; }
+  .brand-title { font-size: 15px; letter-spacing: 0.08em; }
+  .topbar-actions { gap: 3px; }
+  .icon-button { width: 30px; min-height: 30px; }
+  .main {
+    display: block;
+    padding: 10px 0 0;
+  }
+  .game-column { height: 100%; gap: 8px; }
+  .board-frame { padding: 7px; }
+  .canvas-shade { inset: 7px; }
+  .board-frame::before { inset: 3px; }
+  .board-frame::after { inset: 7px; }
+  .board-topline { top: 15px; right: 15px; left: 15px; gap: 6px; }
+  .board-location, .board-state { min-height: 23px; padding: 5px 7px; font-size: 7px; }
+  .board-depth b { font-size: 9px; }
+  .board-state { gap: 5px; }
+  .board-vitals { display: inline-flex; min-height: 23px; padding: 4px 7px; gap: 7px; }
+  .board-vital .icon { width: 10px; height: 10px; }
+  .board-vital b { font-size: 8px; }
+  .board-vital-score { padding-left: 7px; }
+  .board-corners { inset: 11px; }
+  .frame-corner { width: 14px; height: 14px; }
+  .sidebar { display: none; }
+  .footer { display: none; }
+  .underboard { flex: 0 0 43px; padding: 0 1px; gap: 8px; }
+  .control-hints { display: none; }
+  .inline-objective-icon { width: 28px; height: 28px; flex-basis: 28px; }
+  .inline-objective-icon .icon { width: 13px; height: 13px; }
+  .inline-objective-copy strong { font-size: 10px; }
+  .inline-progress { padding: 3px 7px; font-size: 9px; }
+  .mobile-controls { display: grid; }
+  .toast { top: 55px; max-width: 80%; font-size: 9px; padding: 7px 12px; }
+  .level-banner { padding: 17px 20px 19px; }
+  .overlay-root { padding: 16px; }
+  .start-screen { padding-top: 6px; }
+  .start-kicker { margin-bottom: 13px; font-size: 7.5px; letter-spacing: 0.27em; }
+  .title-ornament { margin-bottom: 12px; }
+  .title-ornament span { width: 38px; }
+  .game-title { font-size: clamp(46px, 12vw, 74px); line-height: 0.9; letter-spacing: 0.045em; text-indent: 0.045em; }
+  .title-rule { margin: 17px auto 14px; }
+  .start-lede { max-width: 430px; font-size: 11px; line-height: 1.8; padding: 0 12px; }
+  .wide-break { display: none; }
+  .start-actions { margin-top: 21px; }
+  .start-meta { margin-top: 22px; gap: 9px; font-size: 7px; }
+  .start-meta b { font-size: 10px; }
+  .start-hint { margin-top: 26px; font-size: 7px; }
+  .modal-shell { padding: 21px 19px 20px; }
+  .help-grid { grid-template-columns: 1fr; gap: 7px; margin: 14px 0; }
+  .help-card { display: grid; grid-template-columns: 33px 1fr; gap: 10px; padding: 10px; }
+  .help-card-icon { grid-row: span 2; margin: 0; width: 27px; height: 27px; }
+  .help-card h3 { align-self: end; margin: 0 0 2px; }
+  .help-card p { align-self: start; }
+  .control-table { grid-template-columns: 1fr; gap: 2px; }
+  .modal-actions .btn-primary { flex: 1; }
+  .end-stats { grid-template-columns: repeat(2, 1fr); }
+  .end-stat:nth-child(3) { border-left: 0; border-top: 1px solid rgba(115, 91, 60, 0.18); }
+  .end-stat:nth-child(4) { border-top: 1px solid rgba(115, 91, 60, 0.18); }
+  .end-actions { flex-direction: column; }
+}
+
+@media (max-width: 480px) {
+  .brand-eyebrow { display: none; }
+  .brand-title { font-size: 14px; }
+  .brand-sigil { width: 28px; height: 28px; flex-basis: 28px; }
+  .topbar { min-height: 42px; }
+  .main { padding-top: 8px; }
+  .game-title { font-size: clamp(42px, 14.4vw, 62px); }
+  .start-lede { font-size: 10.5px; }
+  .start-actions { flex-direction: column; align-items: stretch; width: min(270px, 88%); margin-right: auto; margin-left: auto; }
+  .btn { min-height: 44px; }
+  .start-meta { flex-wrap: wrap; gap: 7px 10px; }
+  .start-hint { line-height: 1.8; }
+  .modal-shell { padding: 18px 14px 17px; }
+  .modal-header h2 { font-size: 24px; }
+  .modal-header { padding-bottom: 12px; }
+  .modal-close { top: -4px; right: -2px; }
+  .end-screen h2 { font-size: 30px; }
+  .end-score-value { font-size: 32px; }
+  .end-emblem { width: 54px; height: 54px; margin-bottom: 16px; }
+  .pause-emblem { width: 48px; height: 48px; margin-bottom: 14px; }
+  .mobile-controls { grid-template-columns: repeat(3, 38px); grid-template-rows: repeat(3, 38px); right: 12px; bottom: max(56px, calc(env(safe-area-inset-bottom) + 52px)); }
+  .inline-objective-copy .micro-label { font-size: 6.5px; }
+  .inline-objective { gap: 8px; }
+  .board-location i { display: none; }
+  .board-state { font-size: 0; gap: 0; min-height: 22px; padding: 5px 6px; }
+  .live-dot { width: 5px; height: 5px; }
+  .toast { top: 50px; }
+}
+
+@media (max-height: 790px) and (min-width: 821px) {
+  .app { padding-top: 12px; padding-bottom: 8px; }
+  .topbar { min-height: 43px; padding-bottom: 9px; }
+  .main { padding: 10px 0 7px; }
+  .underboard { flex-basis: 42px; }
+  .status-panel { padding-top: 11px; padding-bottom: 11px; }
+  .depth-row { padding: 7px 1px 6px; }
+  #depthNumeral { font-size: 31px; }
+  .vitals-row { padding: 7px 0; }
+  .objective-card { margin-top: 8px; padding: 8px 9px 9px; }
+  .objective-card > p { display: none; }
+  .objective-card > strong { margin-bottom: 8px; }
+  .minimap-frame { height: 106px; margin: 7px 0 6px; }
+  .log-panel { flex-basis: 92px; min-height: 92px; }
+  .event-log { gap: 5px; margin-top: 7px; }
+  .footer { flex-basis: 17px; }
+}
+
+@media (max-height: 650px) {
+  .sidebar .log-panel { display: none; }
+  .minimap-frame { height: 98px; }
+  .start-hint { margin-top: 14px; }
+  .start-meta { margin-top: 15px; }
+  .start-actions { margin-top: 16px; }
+  .title-rule { margin-top: 12px; margin-bottom: 11px; }
+  .overlay-root { align-items: start; }
+}
+
+@media (max-width: 360px) {
+  .brand-title { font-size: 12.5px; letter-spacing: 0.05em; }
+  .brand-sigil { width: 26px; height: 26px; flex-basis: 26px; }
+  .icon-button { width: 28px; }
+  .toast { max-width: 86%; }
+}
+
+@media (max-height: 560px) and (max-width: 1100px) {
+  body { overflow: hidden; }
+  .app { padding: 6px 10px 0; }
+  .topbar { min-height: 38px; padding-bottom: 6px; }
+  .brand { gap: 8px; }
+  .brand-sigil { width: 27px; height: 27px; flex-basis: 27px; }
+  .brand-sigil .icon { width: 15px; height: 15px; }
+  .brand-eyebrow { display: none; }
+  .brand-title { font-size: 14px; letter-spacing: 0.08em; }
+  .button-label { display: none; }
+  .best-chip { display: none; }
+  .icon-button { width: 28px; min-height: 28px; padding: 4px; }
+  .icon-button .icon { width: 15px; height: 15px; }
+  .main { display: block; padding: 6px 0 0; }
+  .game-column { height: 100%; gap: 6px; }
+  .sidebar, .footer { display: none; }
+  .board-frame { padding: 6px; }
+  .canvas-shade { inset: 6px; }
+  .board-frame::before { inset: 3px; }
+  .board-frame::after { inset: 6px; }
+  .board-corners { inset: 10px; }
+  .board-topline { top: 12px; right: 12px; left: 12px; gap: 7px; }
+  .board-location, .board-state { min-height: 22px; padding: 5px 7px; font-size: 7px; }
+  .board-state { gap: 4px; }
+  .board-vitals { display: inline-flex; min-height: 22px; padding: 4px 7px; gap: 8px; }
+  .board-vital-score { padding-left: 7px; }
+  .underboard { flex: 0 0 35px; }
+  .inline-objective-icon { width: 25px; height: 25px; flex-basis: 25px; }
+  .inline-objective-icon .icon { width: 12px; height: 12px; }
+  .inline-objective-copy .micro-label { display: none; }
+  .inline-objective-copy strong { font-size: 9.5px; }
+  .inline-progress { padding: 3px 6px; font-size: 8px; }
+  .control-hints { display: none; }
+  .mobile-controls {
+    display: grid;
+    grid-template-columns: repeat(3, 34px);
+    grid-template-rows: repeat(3, 34px);
+    right: max(12px, env(safe-area-inset-right));
+    bottom: max(46px, calc(env(safe-area-inset-bottom) + 42px));
+  }
+  .dpad-button, .dpad-center { border-color: rgba(157, 121, 74, 0.18); }
+  .dpad-button span { width: 8px; height: 8px; }
+  .toast { top: 45px; max-width: 60%; padding: 6px 11px; font-size: 8px; }
+  .level-banner { padding: 13px 18px 15px; }
+  .overlay-root { align-items: flex-start; padding: 9px 14px; }
+  .game-title { font-size: clamp(34px, 11.5vh, 58px); line-height: 0.88; }
+  .start-screen { padding: 2px 0 0; }
+  .title-ornament { margin-bottom: 7px; }
+  .title-ornament span { width: 36px; }
+  .start-kicker { margin-bottom: 9px; font-size: 7px; letter-spacing: 0.26em; }
+  .title-rule { margin: 9px auto 7px; width: min(330px, 64%); }
+  .start-lede { font-size: 9.5px; line-height: 1.65; max-width: 470px; }
+  .start-lede br { display: none; }
+  .start-actions { margin-top: 10px; gap: 7px; }
+  .start-actions .btn { min-height: 36px; padding: 0 17px; font-size: 9px; }
+  .start-meta { display: none; }
+  .start-hint { margin-top: 11px; font-size: 7px; }
+  .modal-shell {
+    max-height: calc(100dvh - 18px);
+    padding: 15px 18px;
+    overflow-y: auto;
+  }
+  .modal-header { padding-bottom: 10px; }
+  .modal-header h2 { font-size: 24px; }
+  .help-grid { grid-template-columns: repeat(3, 1fr); margin: 11px 0; gap: 7px; }
+  .help-card { padding: 9px; }
+  .help-card-icon { width: 24px; height: 24px; margin-bottom: 6px; }
+  .help-card p { line-height: 1.5; }
+  .controls-block { padding: 9px 10px; }
+  .control-table { grid-template-columns: repeat(2, minmax(0, 1fr)); }
+  .modal-actions { margin-top: 10px; }
+  .modal-actions .btn { min-height: 36px; }
+  .pause-emblem, .end-emblem { width: 42px; height: 42px; margin-bottom: 11px; }
+  .pause-stats { margin: 10px 0 11px; }
+  .pause-stat { padding: 7px 6px; }
+  .pause-actions { display: grid; grid-template-columns: repeat(2, 1fr); }
+  .pause-actions .btn { width: 100%; min-height: 34px; }
+  .end-score { margin-top: 10px; padding: 8px 0 7px; }
+  .end-score-value { font-size: 29px; }
+  .end-stats { grid-template-columns: repeat(4, 1fr); margin-top: 3px; }
+  .end-stat { padding: 7px 5px; }
+  .end-actions { margin-top: 10px; }
+  .end-actions .btn { min-height: 36px; }
+}
+
+@media (prefers-reduced-motion: reduce) {
+  *,
+  *::before,
+  *::after {
+    scroll-behavior: auto !important;
+    animation-duration: 0.001ms !important;
+    animation-iteration-count: 1 !important;
+    transition-duration: 0.001ms !important;
+  }
+}
+
+/* No-script fallback */
+.no-script {
+  position: fixed;
+  inset: 0;
+  z-index: 100;
+  display: none;
+  place-items: center;
+  padding: 24px;
+  background: #080706;
+  color: var(--ink);
+  text-align: center;
+}
+
+.no-script h1 {
+  font-family: var(--display);
+  font-size: 40px;
+  font-weight: 500;
+  letter-spacing: 0.1em;
+}
+
+.no-script p {
+  color: var(--muted);
+}

```

**index.html** · +280/-0

```diff
--- /dev/null
+++ b/index.html
@@ -0,0 +1,280 @@
+<!DOCTYPE html>
+<html lang="zh-CN">
+<head>
+  <meta charset="UTF-8">
+  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
+  <meta name="theme-color" content="#0b0a08">
+  <meta name="description" content="Dungeon Explorer 迷宫寻宝游戏：提灯深入程序生成的余烬地窟，寻回三枚碎片并找到传送门。">
+  <title>Dungeon Explorer · 迷宫寻宝</title>
+  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='8' fill='%230b0907'/%3E%3Cpath d='M32 8c8 10 14 15 14 24a14 14 0 0 1-28 0c0-9 6-14 14-24Z' fill='%23d7a65b'/%3E%3Cpath d='M32 23c4 5 6 8 6 12a6 6 0 0 1-12 0c0-4 2-7 6-12Z' fill='%23fff3d0'/%3E%3Cpath d='M19 54h26' stroke='%23d7a65b' stroke-width='3' stroke-linecap='round'/%3E%3C/svg%3E">
+  <link rel="preload" href="assets/fonts/cinzel-latin.woff2" as="font" type="font/woff2" crossorigin>
+  <link rel="preload" href="assets/fonts/manrope-latin.woff2" as="font" type="font/woff2" crossorigin>
+  <link rel="stylesheet" href="css/style.css">
+  <noscript><style>.no-script{display:grid!important}</style></noscript>
+</head>
+<body>
+  <svg class="svg-sprite" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
+    <defs>
+      <symbol id="i-torch" viewBox="0 0 24 24">
+        <path d="M12 2.2c1.9 2.7 5.1 4.3 5.1 8.2A5.1 5.1 0 0 1 12 15.5a5.1 5.1 0 0 1-5.1-5.1C6.9 6.8 9.6 4.8 12 2.2Z" fill="currentColor"/>
+        <path d="M12 7.4c.9 1.3 2 2 2 3.7a2 2 0 1 1-4 0c0-1.6 1-2.4 2-3.7Z" fill="#fff3d0"/>
+        <path d="M10.3 15.3h3.4V20h-3.4z" fill="currentColor" opacity=".72"/>
+        <path d="M9 20h6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-shard" viewBox="0 0 24 24">
+        <path d="m12 1.8 5.4 7.4L12 22.4 6.6 9.2 12 1.8Z" fill="currentColor"/>
+        <path d="M12 1.8v20.6L17.4 9.2 12 1.8Z" fill="#fff" opacity=".28"/>
+        <path d="m6.6 9.2 5.4 3.5 5.4-3.5" fill="none" stroke="#201608" stroke-width=".8" opacity=".4"/>
+      </symbol>
+      <symbol id="i-heart" viewBox="0 0 24 24">
+        <path d="M12 21s-8.4-5.2-8.4-11.1A4.9 4.9 0 0 1 12 6.7a4.9 4.9 0 0 1 8.4 3.2C20.4 15.8 12 21 12 21Z" fill="currentColor"/>
+        <path d="M8.2 6.7c-1.7.2-3 1.7-3 3.5 0 1.7.9 3.4 2.2 5" fill="none" stroke="#fff" stroke-width="1.1" stroke-linecap="round" opacity=".25"/>
+      </symbol>
+      <symbol id="i-arrow" viewBox="0 0 24 24">
+        <path d="M4 12h15M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
+      </symbol>
+      <symbol id="i-sound" viewBox="0 0 24 24">
+        <path d="M4 9.3h3.7L13 5v14l-5.3-4.3H4z" fill="currentColor"/>
+        <path d="M16 8.4a5.3 5.3 0 0 1 0 7.2M18.8 6a8.8 8.8 0 0 1 0 12" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-muted" viewBox="0 0 24 24">
+        <path d="M4 9.3h3.7L13 5v14l-5.3-4.3H4z" fill="currentColor"/>
+        <path d="m16.5 9.5 5 5m0-5-5 5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-help" viewBox="0 0 24 24">
+        <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.5"/>
+        <path d="M9.6 9.1a2.5 2.5 0 0 1 4.8 1c0 1.7-2.4 1.9-2.4 3.7" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
+        <circle cx="12" cy="17.2" r="1" fill="currentColor"/>
+      </symbol>
+      <symbol id="i-pause" viewBox="0 0 24 24">
+        <path d="M8 5v14M16 5v14" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-play" viewBox="0 0 24 24">
+        <path d="m8 5 11 7-11 7V5Z" fill="currentColor"/>
+      </symbol>
+      <symbol id="i-close" viewBox="0 0 24 24">
+        <path d="m6 6 12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-restart" viewBox="0 0 24 24">
+        <path d="M5 9a8 8 0 1 1 .4 7.4M5 9V4m0 5h5" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
+      </symbol>
+      <symbol id="i-compass" viewBox="0 0 24 24">
+        <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.3"/>
+        <path d="m15.7 8.3-2.1 5.3-5.3 2.1 2.1-5.3 5.3-2.1Z" fill="currentColor"/>
+        <circle cx="12" cy="12" r="1" fill="#1a150e"/>
+      </symbol>
+      <symbol id="i-steps" viewBox="0 0 24 24">
+        <path d="M8.3 13.3c1.4 0 2.3 1 2.3 2.4 0 1.7-.6 2.8-1.9 3.3-.8.4-1.8.4-2.6 0-.8-.4-1.1-1.1-.8-1.9.3-.7.9-1.1 1.2-1.8.3-.7.3-1.6.6-2 .3-.4.7-.4 1.2 0ZM15.9 5.4c1.4 0 2.3 1 2.2 2.4-.1 1.7-.7 2.7-2 3.2-.8.3-1.8.3-2.6-.1-.8-.4-1.1-1.2-.8-1.9.3-.7 1-1.1 1.3-1.8.3-.7.4-1.5.8-1.8.3-.3.7-.3 1.1 0Z" fill="currentColor"/>
+      </symbol>
+      <symbol id="i-trophy" viewBox="0 0 24 24">
+        <path d="M8 4h8v5a4 4 0 0 1-8 0V4Z" fill="currentColor"/>
+        <path d="M8 6H4.8v1.2A3.8 3.8 0 0 0 8.6 11M16 6h3.2v1.2A3.8 3.8 0 0 1 15.4 11M12 13v4m-3.3 3h6.6" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-skull" viewBox="0 0 24 24">
+        <path d="M12 2.8a8 8 0 0 0-5 14.2V21h10v-4A8 8 0 0 0 12 2.8Z" fill="currentColor"/>
+        <circle cx="9" cy="11" r="1.7" fill="#17120c"/>
+        <circle cx="15" cy="11" r="1.7" fill="#17120c"/>
+        <path d="M10.7 15.2 12 13.4l1.3 1.8h-2.6Z" fill="#17120c"/>
+        <path d="M9.3 18.5v2.3m2.7-2.3v2.3m2.7-2.3v2.3" stroke="#17120c" stroke-width="1.1"/>
+      </symbol>
+      <symbol id="i-key" viewBox="0 0 24 24">
+        <circle cx="8.2" cy="8.2" r="3.7" fill="none" stroke="currentColor" stroke-width="1.5"/>
+        <path d="m10.9 10.9 8 8M15.4 15.4l-2 2m4-4-2 2" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
+      </symbol>
+    </defs>
+  </svg>
+
+  <div class="page-atmosphere" aria-hidden="true">
+    <span class="haze haze-one"></span>
+    <span class="haze haze-two"></span>
+    <div class="embers">
+      <i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i>
+    </div>
+    <div class="page-grain"></div>
+  </div>
+
+  <div class="app" id="app">
+    <header class="topbar">
+      <div class="brand">
+        <div class="brand-sigil" aria-hidden="true">
+          <span class="sigil-ring"></span>
+          <svg class="icon"><use href="#i-torch"></use></svg>
+        </div>
+        <div class="brand-copy">
+          <p class="brand-eyebrow">THE EMBER VAULTS <span>·</span> 余烬地窟</p>
+          <h1 class="brand-title">DUNGEON <span>EXPLORER</span></h1>
+        </div>
+      </div>
+      <div class="topbar-actions">
+        <div class="best-chip" title="本地最佳得分">
+          <span class="best-label">BEST</span>
+          <strong id="bestScore">—</strong>
+        </div>
+        <button class="icon-button" id="soundButton" type="button" aria-label="关闭音效" aria-pressed="true">
+          <svg class="icon sound-on-icon"><use href="#i-sound"></use></svg>
+          <svg class="icon sound-off-icon"><use href="#i-muted"></use></svg>
+          <span class="button-label" id="soundLabel">音效</span>
+        </button>
+        <button class="icon-button" id="helpButton" type="button" aria-label="查看玩法说明">
+          <svg class="icon"><use href="#i-help"></use></svg>
+          <span class="button-label">玩法</span>
+        </button>
+        <button class="icon-button pause-button" id="pauseButton" type="button" aria-label="暂停游戏" disabled>
+          <svg class="icon"><use href="#i-pause"></use></svg>
+          <span class="button-label">暂停</span>
+        </button>
+      </div>
+    </header>
+
+    <main class="main">
+      <section class="game-column" aria-label="地窟游戏区域">
+        <div class="board-frame" id="boardFrame">
+          <span class="frame-corner corner-tl" aria-hidden="true"></span>
+          <span class="frame-corner corner-tr" aria-hidden="true"></span>
+          <span class="frame-corner corner-bl" aria-hidden="true"></span>
+          <span class="frame-corner corner-br" aria-hidden="true"></span>
+          <canvas id="gameCanvas" role="img" tabindex="0" aria-label="迷宫游戏画面。使用方向键或 WASD 移动探险者，收集三枚余烬碎片后进入传送门。"></canvas>
+          <div class="board-topline">
+            <span class="board-location">
+              <span class="board-depth">DEPTH <b id="boardDepth">I</b></span>
+              <i aria-hidden="true"></i>
+              <span id="boardFloor">灰烬前厅</span>
+            </span>
+            <span class="board-vitals" aria-label="快速状态">
+              <span class="board-vital"><svg class="icon"><use href="#i-heart"></use></svg><b id="compactHealth">3</b></span>
+              <span class="board-vital"><svg class="icon"><use href="#i-shard"></use></svg><b id="compactShards">0</b></span>
+              <span class="board-vital board-vital-score"><b id="compactScore">0</b></span>
+            </span>
+            <span class="board-state" id="boardState"><span class="live-dot"></span><span id="boardStateText">等待启程</span></span>
+          </div>
+          <div class="board-corners" aria-hidden="true"><span></span><span></span></div>
+          <div class="level-banner" id="levelBanner" aria-live="polite">
+            <span class="banner-kicker">DEPTH CLEARED</span>
+            <strong id="levelBannerTitle">深入下一层</strong>
+            <span class="banner-line"></span>
+          </div>
+          <div class="toast" id="toast" role="status" aria-live="polite"></div>
+          <div class="canvas-shade" aria-hidden="true"></div>
+        </div>
+
+        <div class="underboard">
+          <div class="inline-objective">
+            <span class="inline-objective-icon"><svg class="icon"><use href="#i-shard"></use></svg></span>
+            <div class="inline-objective-copy">
+              <span class="micro-label">当前目标 · OBJECTIVE</span>
+              <strong id="inlineObjective">寻回三枚余烬碎片</strong>
+            </div>
+            <span class="inline-progress" id="inlineProgress">0 / 3</span>
+          </div>
+          <div class="control-hints" aria-label="操作提示">
+            <span class="hint-item"><span class="keycap">W</span><span class="keycap">A</span><span class="keycap">S</span><span class="keycap">D</span><span class="hint-text">移动</span></span>
+            <span class="hint-divider" aria-hidden="true"></span>
+            <span class="hint-item"><span class="keycap wide">P</span><span class="hint-text">暂停</span></span>
+          </div>
+        </div>
+      </section>
+
+      <aside class="sidebar" aria-label="远征信息">
+        <section class="panel status-panel">
+          <div class="panel-heading">
+            <span>远征状态</span>
+            <span class="panel-code">RUN // <span id="runCode">01</span></span>
+          </div>
+          <div class="depth-row">
+            <div class="depth-copy">
+              <span class="micro-label">当前深度</span>
+              <div class="depth-value"><span id="depthNumeral">I</span><em>/ III</em></div>
+              <strong class="depth-name" id="depthName">灰烬前厅</strong>
+            </div>
+            <div class="score-copy">
+              <span class="micro-label">得分</span>
+              <strong id="scoreValue">0</strong>
+            </div>
+          </div>
+
+          <div class="vitals-row">
+            <div class="vital">
+              <span class="micro-label">生命</span>
+              <div class="hearts" id="hearts" aria-label="生命值 3 / 3"></div>
+            </div>
+            <div class="vital timer-vital">
+              <span class="micro-label">用时</span>
+              <strong id="timeValue">00:00</strong>
+            </div>
+            <div class="vital shard-vital">
+              <span class="micro-label">碎片</span>
+              <div class="shard-pips" id="shardPips" aria-label="已收集 0 / 3 枚碎片"></div>
+            </div>
+          </div>
+
+          <div class="objective-card">
+            <div class="objective-topline">
+              <span class="micro-label">EXPEDITION OBJECTIVE</span>
+              <span class="objective-count" id="objectiveCount">0 / 3</span>
+            </div>
+            <strong id="objectiveTitle">寻回三枚余烬碎片</strong>
+            <p id="objectiveDesc">提灯照亮前路，碎片就藏在迷宫深处。</p>
+            <div class="progress-track"><span id="objectiveBar"></span></div>
+          </div>
+        </section>
+
+        <section class="panel map-panel">
+          <div class="panel-heading">
+            <span>深渊地图</span>
+            <span class="map-progress"><b id="exploredValue">0</b>% 已探索</span>
+          </div>
+          <div class="minimap-frame">
+            <canvas id="minimapCanvas" aria-label="已探索的迷宫地图"></canvas>
+            <span class="north-mark" aria-hidden="true">N</span>
+            <span class="map-scanline" aria-hidden="true"></span>
+          </div>
+          <div class="map-legend">
+            <span><i class="legend-dot player-dot"></i>你</span>
+            <span><i class="legend-dot shard-dot"></i>碎片</span>
+            <span><i class="legend-dot exit-dot"></i>传送门</span>
+          </div>
+        </section>
+
+        <section class="panel log-panel">
+          <div class="panel-heading">
+            <span>远征记录</span>
+            <svg class="icon heading-icon"><use href="#i-compass"></use></svg>
+          </div>
+          <ol class="event-log" id="eventLog" aria-live="polite"></ol>
+        </section>
+      </aside>
+    </main>
+
+    <footer class="footer">
+      <span class="footer-controls"><svg class="icon"><use href="#i-key"></use></svg> WASD / 方向键移动 <span class="footer-sep">·</span> 长按连续移动 <span class="footer-sep">·</span> ESC 暂停</span>
+      <span class="footer-credit">PROCEDURAL CATACOMBS <span class="footer-sep">·</span> SEED <b id="footerSeed">—</b></span>
+    </footer>
+  </div>
+
+  <div class="mobile-controls" id="mobileControls" aria-label="触屏方向键">
+    <button type="button" class="dpad-button dpad-up" data-move="up" aria-label="向上移动"><span></span></button>
+    <button type="button" class="dpad-button dpad-left" data-move="left" aria-label="向左移动"><span></span></button>
+    <div class="dpad-center" aria-hidden="true"><svg class="icon"><use href="#i-torch"></use></svg></div>
+    <button type="button" class="dpad-button dpad-right" data-move="right" aria-label="向右移动"><span></span></button>
+    <button type="button" class="dpad-button dpad-down" data-move="down" aria-label="向下移动"><span></span></button>
+  </div>
+
+  <div class="overlay-root" id="overlayRoot" hidden>
+    <div class="overlay-veil" data-action="veil"></div>
+    <div class="overlay-content" id="overlayContent"></div>
+  </div>
+
+  <div class="no-script">
+    <div>
+      <h1>Dungeon Explorer</h1>
+      <p>请启用 JavaScript 以进入余烬地窟。</p>
+    </div>
+  </div>
+
+  <div class="sr-only" id="liveRegion" aria-live="polite" aria-atomic="true"></div>
+
+  <script src="js/maze.js" defer></script>
+  <script src="js/audio.js" defer></script>
+  <script src="js/game.js" defer></script>
+</body>
+</html>

```

**js/audio.js** · +375/-0

```diff
--- /dev/null
+++ b/js/audio.js
@@ -0,0 +1,375 @@
+/*
+ * Dungeon Explorer — small procedural WebAudio soundscape.
+ * Everything is synthesized; there are no audio files to load.
+ */
+(function (root) {
+  "use strict";
+
+  const STORAGE_KEY = "dungeon-explorer:muted";
+
+  class DungeonAudio {
+    constructor() {
+      this.ctx = null;
+      this.bus = null;
+      this.master = null;
+      this.compressor = null;
+      this.reverb = null;
+      this.noiseBuffer = null;
+      this.ambientStarted = false;
+      this.ambientGain = null;
+      this.lastStepAt = 0;
+      this.muted = this._readMuted();
+    }
+
+    _readMuted() {
+      try {
+        return root.localStorage.getItem(STORAGE_KEY) === "1";
+      } catch (error) {
+        return false;
+      }
+    }
+
+    _storeMuted(muted) {
+      try {
+        root.localStorage.setItem(STORAGE_KEY, muted ? "1" : "0");
+      } catch (error) {
+        /* Storage can be unavailable in private contexts. */
+      }
+    }
+
+    setMuted(muted) {
+      this.muted = Boolean(muted);
+      this._storeMuted(this.muted);
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this.master.gain.cancelScheduledValues(now);
+      this.master.gain.setTargetAtTime(this.muted ? 0.0001 : 0.7, now, 0.025);
+      if (!this.muted) {
+        if (this.ctx.state === "suspended") this.ctx.resume();
+        this._ensureAmbient();
+      }
+    }
+
+    unlock() {
+      if (!this.ctx) this._build();
+      if (!this.ctx) return;
+      if (this.ctx.state === "suspended") this.ctx.resume();
+      this._ensureAmbient();
+    }
+
+    _build() {
+      const AudioContext = root.AudioContext || root.webkitAudioContext;
+      if (!AudioContext) return;
+
+      try {
+        this.ctx = new AudioContext();
+      } catch (error) {
+        this.ctx = null;
+        return;
+      }
+
+      const ctx = this.ctx;
+      this.compressor = ctx.createDynamicsCompressor();
+      this.compressor.threshold.value = -18;
+      this.compressor.knee.value = 20;
+      this.compressor.ratio.value = 5;
+      this.compressor.attack.value = 0.004;
+      this.compressor.release.value = 0.25;
+
+      this.master = ctx.createGain();
+      this.master.gain.value = this.muted ? 0.0001 : 0.7;
+      this.master.connect(this.compressor);
+      this.compressor.connect(ctx.destination);
+
+      this.bus = ctx.createGain();
+      this.bus.gain.value = 0.62;
+      this.bus.connect(this.master);
+
+      // A hand-made impulse gives the stone corridors a little tail.
+      this.reverb = ctx.createConvolver();
+      this.reverb.buffer = this._createImpulse(2.4, 2.7);
+      const reverbGain = ctx.createGain();
+      reverbGain.gain.value = 0.19;
+      this.bus.connect(this.reverb);
+      this.reverb.connect(reverbGain);
+      reverbGain.connect(this.master);
+
+      this.noiseBuffer = this._createNoiseBuffer(1.4);
+    }
+
+    _createNoiseBuffer(seconds) {
+      const ctx = this.ctx;
+      const length = Math.max(1, Math.floor(ctx.sampleRate * seconds));
+      const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
+      const data = buffer.getChannelData(0);
+      for (let i = 0; i < length; i += 1) {
+        data[i] = Math.random() * 2 - 1;
+      }
+      return buffer;
+    }
+
+    _createImpulse(seconds, decay) {
+      const ctx = this.ctx;
+      const length = Math.max(1, Math.floor(ctx.sampleRate * seconds));
+      const impulse = ctx.createBuffer(2, length, ctx.sampleRate);
+      for (let channel = 0; channel < 2; channel += 1) {
+        const data = impulse.getChannelData(channel);
+        for (let i = 0; i < length; i += 1) {
+          const envelope = Math.pow(1 - i / length, decay);
+          data[i] = (Math.random() * 2 - 1) * envelope;
+        }
+      }
+      return impulse;
+    }
+
+    _ensureAmbient() {
+      if (!this.ctx || this.ambientStarted || this.muted) return;
+      this.ambientStarted = true;
+      const ctx = this.ctx;
+      const now = ctx.currentTime;
+      const ambient = ctx.createGain();
+      ambient.gain.setValueAtTime(0.0001, now);
+      ambient.gain.exponentialRampToValueAtTime(0.52, now + 4.5);
+      ambient.connect(this.master);
+      this.ambientGain = ambient;
+
+      const droneFrequencies = [
+        { freq: 43.65, type: "sine", volume: 0.028 },
+        { freq: 65.41, type: "sine", volume: 0.013 },
+        { freq: 87.31, type: "triangle", volume: 0.0045 }
+      ];
+
+      droneFrequencies.forEach(function (spec, i) {
+        const osc = ctx.createOscillator();
+        const gain = ctx.createGain();
+        const filter = ctx.createBiquadFilter();
+        osc.type = spec.type;
+        osc.frequency.value = spec.freq;
+        osc.detune.value = i === 2 ? 4 : 0;
+        filter.type = "lowpass";
+        filter.frequency.value = 260;
+        gain.gain.value = spec.volume;
+        osc.connect(filter);
+        filter.connect(gain);
+        gain.connect(ambient);
+        osc.start(now);
+
+        // Very slow drift keeps the pad from sounding like a static test tone.
+        const lfo = ctx.createOscillator();
+        const lfoGain = ctx.createGain();
+        lfo.type = "sine";
+        lfo.frequency.value = 0.035 + i * 0.017;
+        lfoGain.gain.value = spec.freq * 0.006;
+        lfo.connect(lfoGain);
+        lfoGain.connect(osc.frequency);
+        lfo.start(now);
+      });
+
+      // Air moving through empty corridors.
+      const wind = ctx.createBufferSource();
+      const windFilter = ctx.createBiquadFilter();
+      const windGain = ctx.createGain();
+      wind.buffer = this.noiseBuffer;
+      wind.loop = true;
+      windFilter.type = "bandpass";
+      windFilter.frequency.value = 320;
+      windFilter.Q.value = 0.55;
+      windGain.gain.value = 0.0085;
+      wind.connect(windFilter);
+      windFilter.connect(windGain);
+      windGain.connect(ambient);
+      wind.start(now);
+
+      const swell = ctx.createOscillator();
+      const swellGain = ctx.createGain();
+      swell.type = "sine";
+      swell.frequency.value = 0.055;
+      swellGain.gain.value = 0.0042;
+      swell.connect(swellGain);
+      swellGain.connect(windGain.gain);
+      swell.start(now);
+    }
+
+    _tone(frequency, duration, options) {
+      if (!this.ctx || this.muted) return;
+      const opts = options || {};
+      const ctx = this.ctx;
+      const now = opts.when !== undefined ? opts.when : ctx.currentTime;
+      const attack = opts.attack !== undefined ? opts.attack : 0.008;
+      const volume = opts.volume !== undefined ? opts.volume : 0.04;
+      const type = opts.type || "sine";
+
+      const osc = ctx.createOscillator();
+      const gain = ctx.createGain();
+      const filter = ctx.createBiquadFilter();
+      osc.type = type;
+      osc.frequency.setValueAtTime(Math.max(20, frequency), now);
+      if (opts.endFrequency) {
+        osc.frequency.exponentialRampToValueAtTime(Math.max(20, opts.endFrequency), now + duration);
+      }
+      filter.type = opts.filter || "lowpass";
+      filter.frequency.setValueAtTime(opts.filterFrequency || 4200, now);
+      filter.Q.value = 0.4;
+      gain.gain.setValueAtTime(0.0001, now);
+      gain.gain.exponentialRampToValueAtTime(Math.max(0.0002, volume), now + attack);
+      gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
+      osc.connect(filter);
+      filter.connect(gain);
+      gain.connect(this.bus);
+      osc.start(now);
+      osc.stop(now + duration + 0.08);
+    }
+
+    _noise(duration, options) {
+      if (!this.ctx || this.muted || !this.noiseBuffer) return;
+      const opts = options || {};
+      const ctx = this.ctx;
+      const now = opts.when !== undefined ? opts.when : ctx.currentTime;
+      const source = ctx.createBufferSource();
+      const filter = ctx.createBiquadFilter();
+      const gain = ctx.createGain();
+      source.buffer = this.noiseBuffer;
+      filter.type = opts.filter || "lowpass";
+      filter.frequency.setValueAtTime(opts.frequency || 600, now);
+      if (opts.endFrequency) {
+        filter.frequency.exponentialRampToValueAtTime(Math.max(40, opts.endFrequency), now + duration);
+      }
+      filter.Q.value = opts.q || 0.7;
+      gain.gain.setValueAtTime(0.0001, now);
+      gain.gain.exponentialRampToValueAtTime(Math.max(0.0002, opts.volume || 0.025), now + 0.006);
+      gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
+      source.connect(filter);
+      filter.connect(gain);
+      gain.connect(this.bus);
+      source.start(now);
+      source.stop(now + duration + 0.03);
+    }
+
+    click() {
+      this._tone(420, 0.045, { type: "triangle", volume: 0.025, filterFrequency: 2200 });
+    }
+
+    step() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      if (now - this.lastStepAt < 0.09) return;
+      this.lastStepAt = now;
+      this._noise(0.055, { filter: "lowpass", frequency: 330, volume: 0.022 });
+      this._tone(92, 0.055, { type: "sine", volume: 0.018, endFrequency: 70 });
+    }
+
+    bump() {
+      this._noise(0.09, { filter: "lowpass", frequency: 180, volume: 0.038 });
+      this._tone(68, 0.09, { type: "sine", volume: 0.035, endFrequency: 51 });
+    }
+
+    gold() {
+      const now = this.ctx ? this.ctx.currentTime : 0;
+      this._tone(880, 0.08, { type: "triangle", volume: 0.028, when: now });
+      this._tone(1174, 0.12, { type: "triangle", volume: 0.025, when: now + 0.045 });
+    }
+
+    shard() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      [523.25, 659.25, 783.99, 1046.5].forEach((freq, i) => {
+        this._tone(freq, 0.36, {
+          type: "triangle",
+          volume: 0.036 - i * 0.003,
+          when: now + i * 0.055,
+          filterFrequency: 5000
+        });
+      });
+      this._noise(0.2, { filter: "highpass", frequency: 2400, volume: 0.012, when: now });
+    }
+
+    shardsComplete() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      [392, 523.25, 659.25, 783.99].forEach((freq, i) => {
+        this._tone(freq, 1.1, {
+          type: "sine",
+          volume: 0.038,
+          when: now + i * 0.06,
+          attack: 0.05
+        });
+      });
+      this._tone(1567.98, 0.65, { type: "triangle", volume: 0.013, when: now + 0.16 });
+    }
+
+    potion() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      [440, 554.37, 659.25].forEach((freq, i) => {
+        this._tone(freq, 0.3, { type: "sine", volume: 0.028, when: now + i * 0.05 });
+      });
+    }
+
+    trap() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.32, { filter: "lowpass", frequency: 1200, endFrequency: 160, volume: 0.11, when: now });
+      this._tone(95, 0.38, { type: "sawtooth", volume: 0.06, endFrequency: 42, filterFrequency: 380, when: now });
+      this._tone(190, 0.1, { type: "square", volume: 0.024, endFrequency: 80, when: now });
+    }
+
+    portal() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      [261.63, 329.63, 392, 523.25].forEach((freq, i) => {
+        this._tone(freq, 1.25, {
+          type: "sine",
+          volume: 0.025,
+          when: now + i * 0.04,
+          attack: 0.07
+        });
+      });
+      this._noise(0.7, { filter: "bandpass", frequency: 850, volume: 0.012, when: now });
+    }
+
+    floorClear() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      [392, 523.25, 659.25, 783.99, 1046.5].forEach((freq, i) => {
+        this._tone(freq, 0.8, {
+          type: "triangle",
+          volume: 0.032,
+          when: now + i * 0.085
+        });
+      });
+      this._noise(0.65, { filter: "highpass", frequency: 1700, volume: 0.014, when: now + 0.15 });
+    }
+
+    death() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._tone(130.81, 1.8, { type: "sawtooth", volume: 0.045, endFrequency: 38, filterFrequency: 240, when: now });
+      this._tone(196, 1.4, { type: "sine", volume: 0.034, endFrequency: 55, when: now + 0.1 });
+      this._noise(1.2, { filter: "lowpass", frequency: 280, endFrequency: 70, volume: 0.04, when: now });
+    }
+
+    victory() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      const chords = [
+        [261.63, 329.63, 392, 523.25],
+        [349.23, 440, 523.25, 698.46],
+        [392, 493.88, 587.33, 783.99],
+        [523.25, 659.25, 783.99, 1046.5]
+      ];
+      chords.forEach(function (chord, c) {
+        chord.forEach(function (freq) {
+          this._tone(freq, 1.6, {
+            type: "triangle",
+            volume: 0.024,
+            when: now + c * 0.28,
+            attack: 0.06
+          });
+        }, this);
+      }, this);
+      this._noise(1.5, { filter: "highpass", frequency: 1800, volume: 0.012, when: now + 0.6 });
+    }
+  }
+
+  root.DungeonAudio = DungeonAudio;
+})(typeof globalThis !== "undefined" ? globalThis : this);

```

**js/game.js** · +3082/-0

```diff
--- /dev/null
+++ b/js/game.js
@@ -0,0 +1,3082 @@
+/*
+ * Dungeon Explorer — game loop, interaction, canvas renderer and UI.
+ * Classic script so the game can also be opened directly from disk.
+ */
+(function () {
+  "use strict";
+
+  const mazeApi = window.DungeonMaze;
+  const board = document.getElementById("gameCanvas");
+  if (!mazeApi || !board) {
+    console.error("Dungeon Explorer could not start: maze module or canvas missing.");
+    return;
+  }
+
+  const ctx = board.getContext("2d");
+  const minimap = document.getElementById("minimapCanvas");
+  const mctx = minimap ? minimap.getContext("2d") : null;
+
+  const $ = function (id) {
+    return document.getElementById(id);
+  };
+
+  const ui = {
+    app: $("app"),
+    boardFrame: $("boardFrame"),
+    boardDepth: $("boardDepth"),
+    boardFloor: $("boardFloor"),
+    boardState: $("boardState"),
+    boardStateText: $("boardStateText"),
+    compactHealth: $("compactHealth"),
+    compactShards: $("compactShards"),
+    compactScore: $("compactScore"),
+    levelBanner: $("levelBanner"),
+    levelBannerTitle: $("levelBannerTitle"),
+    toast: $("toast"),
+    bestScore: $("bestScore"),
+    soundButton: $("soundButton"),
+    soundLabel: $("soundLabel"),
+    helpButton: $("helpButton"),
+    pauseButton: $("pauseButton"),
+    runCode: $("runCode"),
+    depthNumeral: $("depthNumeral"),
+    depthName: $("depthName"),
+    scoreValue: $("scoreValue"),
+    hearts: $("hearts"),
+    timeValue: $("timeValue"),
+    shardPips: $("shardPips"),
+    objectiveCount: $("objectiveCount"),
+    objectiveTitle: $("objectiveTitle"),
+    objectiveDesc: $("objectiveDesc"),
+    objectiveBar: $("objectiveBar"),
+    inlineObjective: $("inlineObjective"),
+    inlineProgress: $("inlineProgress"),
+    exploredValue: $("exploredValue"),
+    eventLog: $("eventLog"),
+    footerSeed: $("footerSeed"),
+    overlayRoot: $("overlayRoot"),
+    overlayContent: $("overlayContent"),
+    liveRegion: $("liveRegion"),
+    mobileControls: $("mobileControls")
+  };
+
+  const BEST_KEY = "dungeon-explorer:best";
+  const REDUCED_MOTION = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
+  const MOBILE_QUERY = window.matchMedia ? window.matchMedia("(max-width: 820px)") : { matches: false };
+
+  const DIRECTIONS = {
+    up: { x: 0, y: -1 },
+    right: { x: 1, y: 0 },
+    down: { x: 0, y: 1 },
+    left: { x: -1, y: 0 }
+  };
+
+  const noop = function () {};
+  const audio = window.DungeonAudio
+    ? new window.DungeonAudio()
+    : {
+        muted: true,
+        unlock: noop,
+        setMuted: noop,
+        click: noop,
+        step: noop,
+        bump: noop,
+        gold: noop,
+        shard: noop,
+        shardsComplete: noop,
+        potion: noop,
+        trap: noop,
+        portal: noop,
+        floorClear: noop,
+        death: noop,
+        victory: noop
+      };
+
+  const state = {
+    phase: "menu",
+    preview: true,
+    runSeed: 0,
+    runCode: "01",
+    floor: 1,
+    maze: null,
+    seen: [],
+    seenFloorCount: 0,
+    exploredPercent: 0,
+    special: new Set(),
+    player: { x: 1, y: 1, renderX: 1, renderY: 1, facing: "down", walk: 0, bump: 0 },
+    health: 3,
+    score: 0,
+    shards: 0,
+    totalShards: 0,
+    goldCollected: 0,
+    moves: 0,
+    elapsed: 0,
+    exitOpen: false,
+    clock: 0,
+    particles: [],
+    dust: [],
+    held: new Map(),
+    lastDir: null,
+    nextMoveAt: 0,
+    shake: 0,
+    flash: 0,
+    log: [],
+    timers: [],
+    toastTimer: 0,
+    bannerTimer: 0,
+    endShown: false,
+    newBest: false,
+    helpReturn: "menu",
+    lastMapDraw: 0,
+    lastHudTick: 0,
+    lastBumpAt: 0,
+    lastSealHint: 0,
+    portalEmit: 0,
+    mapDirty: true,
+    camera: { x: 0, y: 0 }
+  };
+
+  const view = {
+    w: 0,
+    h: 0,
+    dpr: 1,
+    tile: 32,
+    ox: 0,
+    oy: 0,
+    ready: false,
+    mobile: false
+  };
+
+  const mapView = { w: 0, h: 0, dpr: 1, ready: false };
+
+  let lightCanvas = document.createElement("canvas");
+  let lightCtx = lightCanvas.getContext("2d");
+  let best = readBest();
+
+  /* ------------------------------------------------------------------ */
+  /* Small helpers                                                      */
+  /* ------------------------------------------------------------------ */
+
+  function readBest() {
+    try {
+      const value = Number(window.localStorage.getItem(BEST_KEY));
+      return Number.isFinite(value) && value > 0 ? Math.floor(value) : 0;
+    } catch (error) {
+      return 0;
+    }
+  }
+
+  function writeBest(value) {
+    try {
+      window.localStorage.setItem(BEST_KEY, String(value));
+    } catch (error) {
+      /* Ignore unavailable storage. */
+    }
+  }
+
+  function makeRunSeed() {
+    if (window.crypto && window.crypto.getRandomValues) {
+      const buffer = new Uint32Array(1);
+      window.crypto.getRandomValues(buffer);
+      return buffer[0] >>> 0;
+    }
+    return Math.floor(Math.random() * 0xffffffff) >>> 0;
+  }
+
+  function runCodeFor(seed) {
+    return String((seed % 89) + 10).padStart(2, "0");
+  }
+
+  function seedLabel(seed) {
+    return (seed >>> 0).toString(16).toUpperCase().padStart(8, "0").slice(-6);
+  }
+
+  function clamp(value, min, max) {
+    return Math.max(min, Math.min(max, value));
+  }
+
+  function formatScore(value) {
+    return Math.max(0, Math.floor(value)).toLocaleString("en-US");
+  }
+
+  function formatTime(seconds) {
+    const total = Math.max(0, Math.floor(seconds));
+    const minutes = Math.floor(total / 60);
+    const secs = total % 60;
+    return String(minutes).padStart(2, "0") + ":" + String(secs).padStart(2, "0");
+  }
+
+  function makeGrid(width, height, value) {
+    return Array.from({ length: height }, function () {
+      return new Array(width).fill(value);
+    });
+  }
+
+  function cellKey(x, y) {
+    return x + "," + y;
+  }
+
+  function hash2(x, y, salt) {
+    const s = salt >>> 0;
+    let h = Math.imul((x + 1) | 0, 374761393) ^ Math.imul((y + 1) | 0, 668265263) ^ Math.imul(s + 1, 1442695041);
+    h = Math.imul(h ^ (h >>> 13), 1274126177);
+    return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
+  }
+
+  function iconMarkup(symbol, extraClass) {
+    return (
+      '<svg class="icon' +
+      (extraClass ? " " + extraClass : "") +
+      '" aria-hidden="true"><use href="#i-' +
+      symbol +
+      '"></use></svg>'
+    );
+  }
+
+  function makeSvgIcon(symbol, className) {
+    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
+    svg.setAttribute("class", className || "icon");
+    svg.setAttribute("aria-hidden", "true");
+    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
+    use.setAttribute("href", "#i-" + symbol);
+    use.setAttributeNS("http://www.w3.org/1999/xlink", "xlink:href", "#i-" + symbol);
+    svg.appendChild(use);
+    return svg;
+  }
+
+  function announce(message) {
+    if (ui.liveRegion) ui.liveRegion.textContent = message;
+  }
+
+  function isInteractiveElement(target) {
+    if (!target || !target.tagName) return false;
+    return /^(BUTTON|A|INPUT|TEXTAREA|SELECT)$/.test(target.tagName);
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Persisted UI / audio chrome                                        */
+  /* ------------------------------------------------------------------ */
+
+  function updateBestUI() {
+    if (ui.bestScore) ui.bestScore.textContent = best > 0 ? formatScore(best) : "—";
+  }
+
+  function updateSoundUI() {
+    if (!ui.soundButton) return;
+    const muted = Boolean(audio.muted);
+    ui.soundButton.classList.toggle("is-muted", muted);
+    ui.soundButton.setAttribute("aria-pressed", String(!muted));
+    ui.soundButton.setAttribute("aria-label", muted ? "开启音效" : "关闭音效");
+    if (ui.soundLabel) ui.soundLabel.textContent = muted ? "静音" : "音效";
+  }
+
+  function toggleSound() {
+    audio.unlock();
+    const nextMuted = !audio.muted;
+    audio.setMuted(nextMuted);
+    if (!nextMuted) audio.click();
+    updateSoundUI();
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Floor setup, world state and progression                           */
+  /* ------------------------------------------------------------------ */
+
+  function buildFloor(floorNumber, options) {
+    const opts = options || {};
+    const layout = mazeApi.generate(state.runSeed, floorNumber);
+    state.floor = floorNumber;
+    state.maze = layout;
+    state.exitOpen = false;
+    state.shards = 0;
+    state.seen = makeGrid(layout.width, layout.height, false);
+    state.seenFloorCount = 0;
+    state.exploredPercent = 0;
+    state.mapDirty = true;
+    state.particles = [];
+    state.portalEmit = 0;
+    state.special = new Set();
+    state.special.add(cellKey(layout.start.x, layout.start.y));
+    state.special.add(cellKey(layout.exit.x, layout.exit.y));
+    layout.shards.forEach(function (item) {
+      state.special.add(cellKey(item.x, item.y));
+    });
+    layout.gold.forEach(function (item) {
+      state.special.add(cellKey(item.x, item.y));
+    });
+    layout.potions.forEach(function (item) {
+      state.special.add(cellKey(item.x, item.y));
+    });
+    layout.traps.forEach(function (item) {
+      state.special.add(cellKey(item.x, item.y));
+    });
+
+    state.player = {
+      x: layout.start.x,
+      y: layout.start.y,
+      renderX: layout.start.x,
+      renderY: layout.start.y,
+      facing: "down",
+      walk: 0,
+      bump: 0
+    };
+
+    state.preview = Boolean(opts.preview);
+    state.held.clear();
+    state.lastDir = null;
+    state.nextMoveAt = 0;
+    revealAround();
+    state.player.renderX = state.player.x;
+    state.player.renderY = state.player.y;
+    state.mapDirty = true;
+    computeLayout();
+    updateHUD(true);
+    drawMinimap(state.clock);
+  }
+
+  function resetRunStats() {
+    state.health = 3;
+    state.score = 0;
+    state.shards = 0;
+    state.totalShards = 0;
+    state.goldCollected = 0;
+    state.moves = 0;
+    state.elapsed = 0;
+    state.exitOpen = false;
+    state.shake = 0;
+    state.flash = 0;
+    state.endShown = false;
+    state.newBest = false;
+    state.log = [];
+    state.held.clear();
+    state.lastDir = null;
+    state.lastMapDraw = 0;
+    state.lastHudTick = 0;
+    state.lastSealHint = -100;
+  }
+
+  function initMenuScene() {
+    clearTimers();
+    hideBanner();
+    resetRunStats();
+    state.phase = "menu";
+    state.preview = true;
+    state.runSeed = makeRunSeed();
+    state.runCode = runCodeFor(state.runSeed);
+    buildFloor(1, { preview: true });
+    state.log = [
+      { text: "风穿过无人看守的长廊", tone: "", time: "--:--" },
+      { text: "三枚余烬碎片仍在地窟深处沉睡", tone: "shard", time: "--:--" },
+      { text: "等待下一位提灯者", tone: "teal", time: "--:--" }
+    ];
+    renderLog();
+    updateBestUI();
+    updateHUD(true);
+    updateControls();
+    showStartOverlay();
+    announce("Dungeon Explorer。按回车键开始远征。");
+  }
+
+  function startRun() {
+    audio.unlock();
+    audio.click();
+    clearTimers();
+    hideBanner();
+    hideOverlay();
+    resetRunStats();
+    state.phase = "playing";
+    state.preview = false;
+    state.runSeed = makeRunSeed();
+    state.runCode = runCodeFor(state.runSeed);
+    buildFloor(1, { preview: false });
+    addLog("第 I 层 · 灰烬前厅", "teal");
+    addLog("提灯已点亮，愿火光指引你", "");
+    updateHUD(true);
+    updateControls();
+    state.lastMapDraw = 0;
+    state.lastHudTick = 0;
+    showToast("WASD / 方向键移动 · 收集三枚余烬碎片", 4100);
+    announce("远征开始。第 I 层，灰烬前厅。收集三枚余烬碎片。");
+    audio.portal();
+    state.nextMoveAt = performance.now() / 1000;
+  }
+
+  function enterFloor(floorNumber) {
+    const healed = state.health < 3;
+    if (healed) state.health += 1;
+    state.phase = "playing";
+    state.preview = false;
+    buildFloor(floorNumber, { preview: false });
+    hideBanner();
+    updateHUD(true);
+    updateControls();
+    addLog("第 " + state.maze.numeral + " 层 · " + state.maze.name, "teal");
+    if (healed) addLog("余烬微光愈合了 1 点生命", "teal");
+    showToast("第 " + state.maze.numeral + " 层 · " + state.maze.name, 3000);
+    announce("进入第 " + state.maze.numeral + " 层，" + state.maze.name + "。");
+    audio.portal();
+  }
+
+  function finishRun(won) {
+    if (state.endShown) return;
+    clearHeld();
+    hideBanner();
+    state.phase = won ? "victory" : "gameover";
+    state.preview = false;
+    const previousBest = best;
+    state.newBest = state.score > previousBest;
+    if (state.newBest) {
+      best = state.score;
+      writeBest(best);
+    }
+    updateBestUI();
+    updateHUD(true);
+    updateControls();
+    if (won) {
+      addLog("你带着余烬宝库的秘密重返地面", "teal");
+      audio.victory();
+      announce("远征完成。最终得分 " + formatScore(state.score) + "。");
+    } else {
+      addLog("提灯熄灭于第 " + state.maze.numeral + " 层", "danger");
+      announce("远征结束。最终得分 " + formatScore(state.score) + "。");
+    }
+    state.endShown = true;
+    showEndOverlay(won);
+  }
+
+  function goToMenu() {
+    audio.click();
+    state.endShown = false;
+    hideOverlay();
+    initMenuScene();
+    updateSoundUI();
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Game events                                                        */
+  /* ------------------------------------------------------------------ */
+
+  function resolveCell(x, y) {
+    const layout = state.maze;
+    let dirtyHud = false;
+    let pickedShard = false;
+
+    layout.gold.forEach(function (item) {
+      if (!item.collected && item.x === x && item.y === y) {
+        item.collected = true;
+        state.goldCollected += 1;
+        state.score += 25 + (state.floor - 1) * 10;
+        audio.gold();
+        spawnBurst(x, y, ["#f3cf84", "#d9a250", "#fff1c1"], 7, 0.8);
+        updateHUD();
+        dirtyHud = true;
+      }
+    });
+
+    layout.potions.forEach(function (item) {
+      if (!item.collected && item.x === x && item.y === y) {
+        item.collected = true;
+        if (state.health < 3) {
+          state.health += 1;
+          showToast("饮下余烬药剂 · 生命 +1", 1900);
+          addLog("饮下余烬药剂 · 生命 +1", "teal");
+          announce("饮下药剂，生命恢复一点。");
+        } else {
+          state.score += 75;
+          showToast("生命已满 · 药剂化为 75 分", 1900);
+          addLog("药剂化为余烬 · +75 分", "teal");
+        }
+        audio.potion();
+        spawnBurst(x, y, ["#78d8bb", "#d9f5df", "#4aa38f"], 13, 1.1);
+        updateHUD();
+        dirtyHud = true;
+      }
+    });
+
+    layout.shards.forEach(function (item) {
+      if (!item.collected && item.x === x && item.y === y) {
+        item.collected = true;
+        pickedShard = true;
+        state.shards += 1;
+        state.totalShards += 1;
+        state.score += 200 + state.floor * 75;
+        state.exitOpen = state.shards >= layout.shards.length;
+        audio.shard();
+        spawnBurst(x, y, ["#ffe4a1", "#f2b55c", "#fff8da", "#c98337"], 22, 1.35);
+        addLog("拾得余烬碎片（" + state.shards + " / " + layout.shards.length + "）", "shard");
+        if (state.exitOpen) {
+          showToast("三枚碎片共鸣 · 传送门已经开启", 3300, "shard");
+          addLog("碎片共鸣 · 传送门已开启", "teal");
+          audio.shardsComplete();
+          announce("三枚余烬碎片集齐，传送门已经开启。");
+        } else {
+          showToast("余烬碎片 · " + state.shards + " / " + layout.shards.length, 1900, "shard");
+          announce("拾得余烬碎片，已收集 " + state.shards + " 枚，共 3 枚。");
+        }
+        updateHUD();
+      }
+    });
+
+    layout.traps.forEach(function (trap) {
+      if (!trap.spent && trap.x === x && trap.y === y) {
+        trap.spent = true;
+        state.health = Math.max(0, state.health - 1);
+        state.score = Math.max(0, state.score - 50);
+        state.shake = 13;
+        state.flash = 1;
+        audio.trap();
+        spawnBurst(x, y, ["#d56b53", "#f0a078", "#7b3025"], 17, 1.5);
+        addLog("触发尖刺陷阱 · 生命 -1", "danger");
+        if (state.health <= 0) {
+          showToast("生命耗尽 · 提灯正在熄灭", 2600, "warning");
+          updateHUD();
+          die();
+          return;
+        }
+        showToast("尖刺陷阱 · 生命 -1", 1900, "warning");
+        announce("触发陷阱，剩余生命 " + state.health + " 点。");
+        updateHUD();
+      }
+    });
+
+    if (state.phase !== "playing") return;
+
+    if (x === layout.exit.x && y === layout.exit.y) {
+      if (state.exitOpen) {
+        completeFloor();
+      } else {
+        const now = performance.now() / 1000;
+        if (now - state.lastSealHint > 1.8) {
+          state.lastSealHint = now;
+          audio.bump();
+          showToast("传送门仍被封印 · 还需 " + (layout.shards.length - state.shards) + " 枚碎片", 1900);
+          announce("传送门尚未开启，还需要 " + (layout.shards.length - state.shards) + " 枚碎片。");
+        }
+      }
+    }
+
+    if (dirtyHud || pickedShard) updateHUD();
+  }
+
+  function completeFloor() {
+    if (state.phase !== "playing") return;
+    clearHeld();
+    hideToast();
+    state.phase = "transition";
+    const bonus = 500 + state.floor * 150 + state.health * 100;
+    state.score += bonus;
+    audio.floorClear();
+    addLog("第 " + state.maze.numeral + " 层完成 · 奖励 +" + bonus, "shard");
+    updateHUD(true);
+    updateControls();
+    announce("第 " + state.maze.numeral + " 层完成，奖励 " + bonus + " 分。");
+
+    if (state.floor >= 3) {
+      showBanner("THE EMBER VAULT · +" + bonus, "余烬之门为你开启");
+      schedule(function () {
+        finishRun(true);
+      }, 1900);
+      return;
+    }
+
+    showBanner("DEPTH " + state.maze.numeral + " CLEARED · +" + bonus, "深入下一层");
+    schedule(function () {
+      if (state.phase !== "transition") return;
+      hideBanner();
+      enterFloor(state.floor + 1);
+    }, 2000);
+  }
+
+  function die() {
+    if (state.phase !== "playing") return;
+    state.phase = "dying";
+    clearHeld();
+    hideToast();
+    state.preview = false;
+    state.shake = Math.max(state.shake, 10);
+    state.flash = 1;
+    audio.death();
+    updateHUD(true);
+    updateControls();
+    announce("生命耗尽，提灯熄灭。");
+    schedule(function () {
+      finishRun(false);
+    }, 1050);
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Movement and visibility                                            */
+  /* ------------------------------------------------------------------ */
+
+  function tryMove(direction) {
+    if (state.phase !== "playing" || !state.maze) return;
+    const delta = DIRECTIONS[direction];
+    if (!delta) return;
+    const player = state.player;
+    player.facing = direction;
+
+    const nx = player.x + delta.x;
+    const ny = player.y + delta.y;
+    const layout = state.maze;
+    const blocked =
+      nx < 0 ||
+      ny < 0 ||
+      nx >= layout.width ||
+      ny >= layout.height ||
+      layout.grid[ny][nx] === 1;
+
+    if (blocked) {
+      const now = performance.now() / 1000;
+      if (now - state.lastBumpAt > 0.18) {
+        state.lastBumpAt = now;
+        audio.bump();
+        player.bump = 0.14;
+        state.shake = Math.max(state.shake, 1.7);
+      }
+      return;
+    }
+
+    player.x = nx;
+    player.y = ny;
+    player.walk += 0.62;
+    player.bump = 0;
+    state.moves += 1;
+    audio.step();
+    spawnDust(nx, ny);
+    revealAround();
+    resolveCell(nx, ny);
+    updateHUD();
+  }
+
+  function revealAround() {
+    if (!state.maze) return;
+    const layout = state.maze;
+    const player = state.player;
+    const radius = 5.8;
+    const radiusSq = radius * radius;
+    const visible = [];
+    const minX = Math.max(0, Math.floor(player.x - radius));
+    const maxX = Math.min(layout.width - 1, Math.ceil(player.x + radius));
+    const minY = Math.max(0, Math.floor(player.y - radius));
+    const maxY = Math.min(layout.height - 1, Math.ceil(player.y + radius));
+
+    for (let y = minY; y <= maxY; y += 1) {
+      for (let x = minX; x <= maxX; x += 1) {
+        const dx = x - player.x;
+        const dy = y - player.y;
+        if (dx * dx + dy * dy > radiusSq) continue;
+        if (!hasLineOfSight(player.x, player.y, x, y)) continue;
+        visible.push({ x: x, y: y });
+      }
+    }
+
+    // Walls directly bordering visible floors are always remembered so the
+    // explored map reads as architecture rather than floating tiles.
+    const wallAdds = [];
+    visible.forEach(function (cell) {
+      for (let oy = -1; oy <= 1; oy += 1) {
+        for (let ox = -1; ox <= 1; ox += 1) {
+          const x = cell.x + ox;
+          const y = cell.y + oy;
+          if (x < 0 || y < 0 || x >= layout.width || y >= layout.height) continue;
+          if (layout.grid[y][x] !== 1) continue;
+          if (!state.seen[y][x]) wallAdds.push({ x: x, y: y });
+        }
+      }
+    });
+
+    let changed = false;
+    visible.concat(wallAdds).forEach(function (cell) {
+      if (state.seen[cell.y][cell.x]) return;
+      state.seen[cell.y][cell.x] = true;
+      changed = true;
+      if (layout.grid[cell.y][cell.x] === 0) state.seenFloorCount += 1;
+    });
+
+    if (changed) {
+      state.exploredPercent = Math.min(
+        100,
+        Math.round((state.seenFloorCount / Math.max(1, layout.floorCount)) * 100)
+      );
+      state.mapDirty = true;
+    }
+  }
+
+  function hasLineOfSight(x0, y0, x1, y1) {
+    const dx = x1 - x0;
+    const dy = y1 - y0;
+    if (dx === 0 && dy === 0) return true;
+    const steps = Math.max(Math.abs(dx), Math.abs(dy)) * 2;
+    const grid = state.maze.grid;
+    for (let i = 1; i < steps; i += 1) {
+      const t = i / steps;
+      const x = Math.round(x0 + dx * t);
+      const y = Math.round(y0 + dy * t);
+      if (x === x1 && y === y1) continue;
+      if (grid[y] && grid[y][x] === 1) return false;
+    }
+    return true;
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Input                                                              */
+  /* ------------------------------------------------------------------ */
+
+  function pressDirection(token, direction) {
+    if (state.phase !== "playing") return;
+    state.held.set(token, direction);
+    state.lastDir = direction;
+    tryMove(direction);
+    state.nextMoveAt = performance.now() / 1000 + 0.235;
+  }
+
+  function releaseDirection(token) {
+    state.held.delete(token);
+  }
+
+  function clearHeld() {
+    state.held.clear();
+    state.lastDir = null;
+    if (ui.mobileControls) {
+      Array.prototype.forEach.call(ui.mobileControls.querySelectorAll(".dpad-button"), function (button) {
+        button.classList.remove("is-pressed");
+      });
+    }
+  }
+
+  function activeDirection() {
+    if (!state.held.size) return null;
+    if (state.lastDir) {
+      let found = false;
+      state.held.forEach(function (dir) {
+        if (dir === state.lastDir) found = true;
+      });
+      if (found) return state.lastDir;
+    }
+    let last = null;
+    state.held.forEach(function (dir) {
+      last = dir;
+    });
+    return last;
+  }
+
+  function directionFromKey(event) {
+    switch (event.key) {
+      case "ArrowUp":
+      case "w":
+      case "W":
+        return "up";
+      case "ArrowRight":
+      case "d":
+      case "D":
+        return "right";
+      case "ArrowDown":
+      case "s":
+      case "S":
+        return "down";
+      case "ArrowLeft":
+      case "a":
+      case "A":
+        return "left";
+      default:
+        return null;
+    }
+  }
+
+  function handleKeyDown(event) {
+    if (event.ctrlKey || event.metaKey || event.altKey) return;
+    const isTyping = isInteractiveElement(event.target);
+    const key = event.key;
+
+    if (key === "m" || key === "M") {
+      event.preventDefault();
+      toggleSound();
+      return;
+    }
+
+    if (state.phase === "playing") {
+      const direction = directionFromKey(event);
+      if (direction) {
+        event.preventDefault();
+        if (!event.repeat) pressDirection("key:" + event.code, direction);
+        return;
+      }
+      if (key === "Escape" || key === "p" || key === "P") {
+        event.preventDefault();
+        if (!event.repeat) pauseGame();
+        return;
+      }
+      if ((key === "h" || key === "H") && !event.repeat) {
+        event.preventDefault();
+        openHelp();
+      }
+      return;
+    }
+
+    if (state.phase === "menu") {
+      if (key === "Enter" && !isTyping) {
+        event.preventDefault();
+        startRun();
+      } else if ((key === "h" || key === "H") && !event.repeat) {
+        event.preventDefault();
+        openHelp();
+      }
+      return;
+    }
+
+    if (state.phase === "paused") {
+      const isEscape = key === "Escape" || key === "p" || key === "P";
+      const isEnter = key === "Enter" && !isTyping;
+      if (isEscape || isEnter) {
+        event.preventDefault();
+        if (!event.repeat) resumeGame();
+      } else if ((key === "h" || key === "H") && !event.repeat) {
+        event.preventDefault();
+        openHelp();
+      }
+      return;
+    }
+
+    if (state.phase === "help") {
+      if (key === "Escape" || ((key === "h" || key === "H") && !event.repeat)) {
+        event.preventDefault();
+        closeHelp();
+      }
+      return;
+    }
+
+    if (state.phase === "gameover" || state.phase === "victory") {
+      if (!state.endShown) return;
+      if (key === "Enter" && !isTyping) {
+        event.preventDefault();
+        startRun();
+      } else if (key === "Escape") {
+        event.preventDefault();
+        goToMenu();
+      }
+    }
+  }
+
+  function handleKeyUp(event) {
+    const direction = directionFromKey(event);
+    if (!direction) return;
+    releaseDirection("key:" + event.code);
+  }
+
+  function setupInput() {
+    document.addEventListener("keydown", handleKeyDown);
+    document.addEventListener("keyup", handleKeyUp);
+    window.addEventListener("blur", clearHeld);
+
+    document.addEventListener("visibilitychange", function () {
+      if (document.hidden) {
+        clearHeld();
+        if (state.phase === "playing") pauseGame();
+      }
+    });
+
+    if (ui.helpButton) {
+      ui.helpButton.addEventListener("click", function () {
+        if (state.phase === "menu" || state.phase === "playing" || state.phase === "paused") {
+          openHelp();
+        }
+      });
+    }
+
+    if (ui.pauseButton) {
+      ui.pauseButton.addEventListener("click", function () {
+        if (state.phase === "playing") pauseGame();
+        else if (state.phase === "paused") resumeGame();
+      });
+    }
+
+    if (ui.soundButton) {
+      ui.soundButton.addEventListener("click", toggleSound);
+    }
+
+    if (ui.mobileControls) {
+      Array.prototype.forEach.call(ui.mobileControls.querySelectorAll("[data-move]"), function (button) {
+        const direction = button.getAttribute("data-move");
+        button.addEventListener("pointerdown", function (event) {
+          event.preventDefault();
+          audio.unlock();
+          if (button.setPointerCapture) {
+            try {
+              button.setPointerCapture(event.pointerId);
+            } catch (error) {
+              /* Pointer capture is a progressive enhancement. */
+            }
+          }
+          button.classList.add("is-pressed");
+          pressDirection("touch", direction);
+        });
+        const end = function (event) {
+          if (event) event.preventDefault();
+          button.classList.remove("is-pressed");
+          releaseDirection("touch");
+        };
+        button.addEventListener("pointerup", end);
+        button.addEventListener("pointercancel", end);
+        button.addEventListener("lostpointercapture", end);
+        button.addEventListener("contextmenu", function (event) {
+          event.preventDefault();
+        });
+      });
+    }
+
+    // Swipe on the board for one-step movement. The D-pad and keyboard remain
+    // available; this simply lowers the barrier on small screens.
+    let swipe = null;
+    board.addEventListener("pointerdown", function (event) {
+      if (event.pointerType === "mouse") return;
+      if (state.phase !== "playing") return;
+      swipe = { x: event.clientX, y: event.clientY, id: event.pointerId };
+      if (board.setPointerCapture) {
+        try {
+          board.setPointerCapture(event.pointerId);
+        } catch (error) {
+          /* Ignore unsupported pointer capture. */
+        }
+      }
+    });
+    board.addEventListener("pointerup", function (event) {
+      if (!swipe || swipe.id !== event.pointerId) {
+        swipe = null;
+        return;
+      }
+      const dx = event.clientX - swipe.x;
+      const dy = event.clientY - swipe.y;
+      swipe = null;
+      if (Math.max(Math.abs(dx), Math.abs(dy)) < 18) return;
+      audio.unlock();
+      tryMove(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : dy > 0 ? "down" : "up");
+    });
+    board.addEventListener("pointercancel", function () {
+      swipe = null;
+    });
+
+    // Clicking the canvas is enough to make audio available in browsers that
+    // defer AudioContext creation until a gesture.
+    board.addEventListener("pointerdown", function () {
+      audio.unlock();
+    });
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Overlay screens                                                    */
+  /* ------------------------------------------------------------------ */
+
+  function showOverlay(html) {
+    ui.overlayContent.innerHTML = html;
+    ui.overlayRoot.hidden = false;
+    ui.overlayRoot.scrollTop = 0;
+    if (ui.app) ui.app.inert = true;
+    if (ui.mobileControls) ui.mobileControls.inert = true;
+  }
+
+  function hideOverlay() {
+    ui.overlayRoot.hidden = true;
+    ui.overlayContent.innerHTML = "";
+    if (ui.app) ui.app.inert = false;
+    if (ui.mobileControls) ui.mobileControls.inert = false;
+  }
+
+  function startOverlayMarkup() {
+    return (
+      '<div class="start-screen" role="dialog" aria-modal="true" aria-labelledby="start-title">' +
+      '<div class="start-embers" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>' +
+      '<div class="title-ornament" aria-hidden="true"><span></span><i></i><span></span></div>' +
+      '<p class="start-kicker">THE EMBER VAULTS <span aria-hidden="true">·</span> 余烬地窟</p>' +
+      '<h2 class="game-title" id="start-title"><span>DUNGEON</span><span class="title-gold">EXPLORER</span></h2>' +
+      '<div class="title-rule" aria-hidden="true"><span></span><i></i><span></span></div>' +
+      '<p class="start-lede">提灯深入被遗忘的地窟。寻回散落的三枚余烬碎片，<br class="wide-break">开启传送门——在黑暗吞没你之前活着离开。</p>' +
+      '<div class="start-actions">' +
+      '<button class="btn btn-primary" type="button" data-action="start">开始远征 ' + iconMarkup("arrow") + "</button>" +
+      '<button class="btn btn-ghost" type="button" data-action="help">玩法说明</button>' +
+      "</div>" +
+      '<div class="start-meta" aria-label="游戏目标">' +
+      "<span><b>03</b> 层地窟</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
+      "<span><b>03</b> 枚碎片</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
+      "<span><b>03</b> 颗生命</span>" +
+      "</div>" +
+      '<p class="start-hint"><span class="hint-key">ENTER</span> 开始 <span class="hint-sep"></span> WASD / 方向键 移动 <span class="hint-sep"></span> 长按连续移动</p>' +
+      "</div>"
+    );
+  }
+
+  function showStartOverlay() {
+    showOverlay(startOverlayMarkup());
+    state.preview = true;
+    updateBoardStatus();
+  }
+
+  function openHelp() {
+    if (state.phase === "help") return;
+    if (state.phase !== "menu" && state.phase !== "playing" && state.phase !== "paused") return;
+    audio.unlock();
+    audio.click();
+    state.helpReturn = state.phase;
+    state.phase = "help";
+    clearHeld();
+    updateHUD(true);
+    updateControls();
+    showHelpOverlay();
+  }
+
+  function showHelpOverlay() {
+    const returnLabel = state.helpReturn === "menu" ? "返回标题" : "返回远征";
+    showOverlay(
+      '<div class="modal-shell help-modal" role="dialog" aria-modal="true" aria-labelledby="help-title">' +
+        '<div class="modal-header">' +
+        '<p class="modal-kicker">FIELD NOTES // 生存手册</p>' +
+        '<h2 id="help-title">在地窟中活下去</h2>' +
+        '<p class="modal-subtitle">地窟每次都会重新排列。提灯只能照亮身边，但走过的路会被地图记住。</p>' +
+        '<button class="modal-close" type="button" data-action="close-help" aria-label="关闭玩法说明">' + iconMarkup("close") + "</button>" +
+        "</div>" +
+        '<div class="help-grid">' +
+        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("shard") + "</span>" +
+        "<h3>寻回三枚碎片</h3><p>每层散落着 <b>3 枚余烬碎片</b>，找到它们才能解除传送门的封印。</p></article>" +
+        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("heart") + "</span>" +
+        "<h3>避开危险</h3><p>尖刺会夺走 <b>1 颗生命</b>。红色药剂能恢复生命，满血时则化为分数。</p></article>" +
+        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("compass") + "</span>" +
+        "<h3>寻找传送门</h3><p>碎片共鸣后，地图上的青色标记会亮起。踏入传送门，深入下一层。</p></article>" +
+        "</div>" +
+        '<div class="controls-block"><h3>操作方式</h3><div class="control-table">' +
+        '<div class="control-line"><span>移动</span><span><i class="keycap">W</i><i class="keycap">A</i><i class="keycap">S</i><i class="keycap">D</i><i class="keycap wide">↑↓←→</i></span></div>' +
+        '<div class="control-line"><span>暂停 / 继续</span><span><i class="keycap wide">ESC</i><i class="keycap">P</i></span></div>' +
+        '<div class="control-line"><span>开始 / 继续</span><span><i class="keycap wide">ENTER</i></span></div>' +
+        '<div class="control-line"><span>音效开关</span><span><i class="keycap">M</i></span></div>' +
+        '<div class="control-line"><span>触屏</span><span>滑动画面或使用方向键</span></div>' +
+        '<div class="control-line"><span>连续移动</span><span>长按方向键</span></div>' +
+        "</div></div>" +
+        '<p class="control-note">提示：已探索的区域会从黑暗中浮现。金币增加分数，但碎片和传送门才是离开这里的关键。</p>' +
+        '<div class="modal-actions"><button class="btn btn-primary" type="button" data-action="close-help">' + returnLabel + " " + iconMarkup("arrow") + "</button></div>" +
+        "</div>"
+    );
+  }
+
+  function closeHelp() {
+    const returnPhase = state.helpReturn || "menu";
+    audio.click();
+    if (returnPhase === "playing") {
+      state.phase = "playing";
+      hideOverlay();
+      updateHUD(true);
+      updateControls();
+      state.nextMoveAt = performance.now() / 1000;
+      announce("返回远征。");
+    } else if (returnPhase === "paused") {
+      state.phase = "paused";
+      showPauseOverlay();
+      updateHUD(true);
+      updateControls();
+    } else {
+      state.phase = "menu";
+      showStartOverlay();
+      updateHUD(true);
+      updateControls();
+    }
+  }
+
+  function pauseGame() {
+    if (state.phase !== "playing") return;
+    state.phase = "paused";
+    clearHeld();
+    audio.click();
+    updateHUD(true);
+    updateControls();
+    showPauseOverlay();
+    announce("远征已暂停。");
+  }
+
+  function resumeGame() {
+    if (state.phase !== "paused") return;
+    state.phase = "playing";
+    hideOverlay();
+    updateHUD(true);
+    updateControls();
+    state.nextMoveAt = performance.now() / 1000;
+    announce("继续远征。");
+  }
+
+  function showPauseOverlay() {
+    showOverlay(
+      '<div class="modal-shell pause-modal" role="dialog" aria-modal="true" aria-labelledby="pause-title">' +
+        '<div class="pause-emblem" aria-hidden="true">' + iconMarkup("pause") + "</div>" +
+        '<div class="modal-header">' +
+        '<p class="modal-kicker">THE EXPEDITION WAITS</p>' +
+        '<h2 id="pause-title">远征暂停</h2>' +
+        '<p class="modal-subtitle">火光暂敛。地窟会耐心地等待你。</p>' +
+        '<button class="modal-close" type="button" data-action="resume" aria-label="继续远征">' + iconMarkup("close") + "</button>" +
+        "</div>" +
+        '<div class="pause-stats">' +
+        '<div class="pause-stat"><span>深度</span><strong>第 ' + state.maze.numeral + " 层</strong></div>" +
+        '<div class="pause-stat"><span>得分</span><strong>' + formatScore(state.score) + "</strong></div>" +
+        '<div class="pause-stat"><span>用时</span><strong>' + formatTime(state.elapsed) + "</strong></div>" +
+        "</div>" +
+        '<div class="pause-actions">' +
+        '<button class="btn btn-primary" type="button" data-action="resume">' + iconMarkup("play") + "继续远征</button>" +
+        '<button class="btn btn-ghost" type="button" data-action="help">' + iconMarkup("help") + "玩法说明</button>" +
+        '<button class="btn btn-ghost" type="button" data-action="restart">' + iconMarkup("restart") + "重新开始</button>" +
+        '<button class="btn btn-ghost" type="button" data-action="menu">返回标题</button>' +
+        "</div>" +
+        "</div>"
+    );
+  }
+
+  function showEndOverlay(won) {
+    const totalPossible = 9;
+    const newBestMark = state.newBest ? " · NEW BEST" : "";
+    const subtitle = won
+      ? "三枚碎片重归余烬王座，古老的大门为你敞开。地窟记住了你的名字。"
+      : "提灯在黑暗中熄灭。地窟又一次归于沉寂——但传说不会止步于此。";
+    const kicker = won ? "THE VAULTS REMEMBER YOUR NAME" : "THE DARK CLAIMS ANOTHER";
+    const title = won ? "远征完成" : "光芒熄灭";
+    const emblem = won ? "trophy" : "skull";
+
+    showOverlay(
+      '<div class="modal-shell end-screen ' + (won ? "is-victory" : "is-defeat") + '" role="dialog" aria-modal="true" aria-labelledby="end-title">' +
+        '<div class="end-emblem" aria-hidden="true">' + iconMarkup(emblem) + "</div>" +
+        '<p class="modal-kicker">' + kicker + "</p>" +
+        '<h2 id="end-title">' + title + "</h2>" +
+        '<p class="end-subtitle">' + subtitle + "</p>" +
+        '<div class="end-score"><span class="end-score-label">FINAL SCORE' + newBestMark + "</span>" +
+        '<strong class="end-score-value">' + formatScore(state.score) + "</strong></div>" +
+        '<div class="end-stats">' +
+        '<div class="end-stat"><span>最深抵达</span><strong>第 ' + state.maze.numeral + " 层</strong></div>" +
+        '<div class="end-stat"><span>余烬碎片</span><strong>' + state.totalShards + " / " + totalPossible + "</strong></div>" +
+        '<div class="end-stat"><span>移动步数</span><strong>' + state.moves + "</strong></div>" +
+        '<div class="end-stat"><span>远征用时</span><strong>' + formatTime(state.elapsed) + "</strong></div>" +
+        "</div>" +
+        '<div class="end-actions">' +
+        '<button class="btn btn-primary" type="button" data-action="restart">再次远征 ' + iconMarkup("arrow") + "</button>" +
+        '<button class="btn btn-ghost" type="button" data-action="menu">返回标题</button>' +
+        "</div>" +
+        "</div>"
+    );
+    window.setTimeout(function () {
+      const primary = ui.overlayContent.querySelector('[data-action="restart"]');
+      if (primary) primary.focus({ preventScroll: true });
+    }, 80);
+  }
+
+  function performAction(action) {
+    switch (action) {
+      case "start":
+      case "restart":
+        startRun();
+        break;
+      case "help":
+        openHelp();
+        break;
+      case "close-help":
+        closeHelp();
+        break;
+      case "resume":
+        resumeGame();
+        break;
+      case "menu":
+        goToMenu();
+        break;
+      default:
+        break;
+    }
+  }
+
+  function setupOverlay() {
+    ui.overlayRoot.addEventListener("click", function (event) {
+      const trigger = event.target.closest("[data-action]");
+      if (!trigger) return;
+      const action = trigger.getAttribute("data-action");
+      if (action === "veil") return;
+      event.preventDefault();
+      performAction(action);
+    });
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* HUD                                                                */
+  /* ------------------------------------------------------------------ */
+
+  function buildVitals() {
+    if (ui.hearts && !ui.hearts.children.length) {
+      for (let i = 0; i < 3; i += 1) {
+        const heart = makeSvgIcon("heart", "heart");
+        heart.setAttribute("aria-hidden", "true");
+        ui.hearts.appendChild(heart);
+      }
+    }
+    if (ui.shardPips && !ui.shardPips.children.length) {
+      for (let i = 0; i < 3; i += 1) {
+        const pip = document.createElement("span");
+        pip.className = "shard-pip";
+        pip.appendChild(makeSvgIcon("shard", "icon"));
+        ui.shardPips.appendChild(pip);
+      }
+    }
+  }
+
+  function updateBoardStatus() {
+    if (!ui.boardState || !ui.boardStateText) return;
+    let text = "等待启程";
+    let mode = "is-idle";
+    if (state.phase === "playing") {
+      text = "探险中";
+      mode = "";
+    } else if (state.phase === "paused" || state.phase === "help") {
+      text = "已暂停";
+      mode = "is-paused";
+    } else if (state.phase === "transition") {
+      text = "传送门开启";
+      mode = "is-paused";
+    } else if (state.phase === "dying" || state.phase === "gameover") {
+      text = "光芒熄灭";
+      mode = "is-over";
+    } else if (state.phase === "victory") {
+      text = "远征完成";
+      mode = "is-paused";
+    }
+    ui.boardStateText.textContent = text;
+    ui.boardState.classList.remove("is-idle", "is-paused", "is-over");
+    if (mode) ui.boardState.classList.add(mode);
+  }
+
+  function updateHUD(force) {
+    if (!state.maze) return;
+    const layout = state.maze;
+    const allShards = state.shards >= layout.shards.length;
+
+    if (ui.boardDepth) ui.boardDepth.textContent = layout.numeral;
+    if (ui.boardFloor) ui.boardFloor.textContent = layout.name;
+    if (ui.depthNumeral) ui.depthNumeral.textContent = layout.numeral;
+    if (ui.depthName) ui.depthName.textContent = layout.name;
+    if (ui.runCode) ui.runCode.textContent = state.runCode;
+    if (ui.scoreValue) ui.scoreValue.textContent = formatScore(state.score);
+    if (ui.timeValue) ui.timeValue.textContent = formatTime(state.elapsed);
+    if (ui.compactHealth) ui.compactHealth.textContent = state.health;
+    if (ui.compactShards) ui.compactShards.textContent = state.shards;
+    if (ui.compactScore) ui.compactScore.textContent = formatScore(state.score);
+    if (ui.footerSeed) ui.footerSeed.textContent = seedLabel(state.runSeed);
+
+    if (ui.hearts) {
+      const hearts = ui.hearts.children;
+      for (let i = 0; i < hearts.length; i += 1) {
+        hearts[i].classList.toggle("is-empty", i >= state.health);
+      }
+      ui.hearts.setAttribute("aria-label", "生命值 " + state.health + " / 3");
+    }
+
+    if (ui.shardPips) {
+      const pips = ui.shardPips.children;
+      for (let i = 0; i < pips.length; i += 1) {
+        pips[i].classList.toggle("is-filled", i < state.shards);
+      }
+      ui.shardPips.setAttribute("aria-label", "已收集 " + state.shards + " / 3 枚碎片");
+    }
+
+    if (ui.objectiveCount) ui.objectiveCount.textContent = allShards ? "出口已开启" : state.shards + " / 3";
+    if (ui.objectiveTitle) {
+      ui.objectiveTitle.textContent = allShards ? "前往传送门" : "寻回三枚余烬碎片";
+    }
+    if (ui.objectiveDesc) {
+      ui.objectiveDesc.textContent = allShards
+        ? "碎片已共鸣。地图上的青色标记就是出口。"
+        : "提灯照亮前路，碎片就藏在迷宫深处。";
+    }
+    if (ui.objectiveBar) {
+      ui.objectiveBar.style.width = allShards ? "100%" : (state.shards / 3) * 100 + "%";
+      ui.objectiveBar.classList.toggle("is-complete", allShards);
+    }
+    if (ui.inlineObjective) {
+      ui.inlineObjective.textContent = allShards ? "前往已开启的传送门" : "寻回三枚余烬碎片";
+    }
+    if (ui.inlineProgress) {
+      ui.inlineProgress.textContent = allShards ? "传送门开启" : state.shards + " / 3";
+      ui.inlineProgress.classList.toggle("is-complete", allShards);
+    }
+    if (ui.exploredValue) ui.exploredValue.textContent = state.exploredPercent;
+
+    updateBoardStatus();
+    if (force) updateTimeHud();
+  }
+
+  function updateTimeHud() {
+    if (ui.timeValue) ui.timeValue.textContent = formatTime(state.elapsed);
+  }
+
+  function updateControls() {
+    if (ui.pauseButton) {
+      ui.pauseButton.disabled = state.phase !== "playing";
+      ui.pauseButton.setAttribute("aria-label", state.phase === "paused" ? "继续游戏" : "暂停游戏");
+    }
+  }
+
+  function renderLog() {
+    if (!ui.eventLog) return;
+    ui.eventLog.innerHTML = state.log
+      .map(function (entry) {
+        return (
+          '<li class="log-entry' +
+          (entry.tone ? " is-" + entry.tone : "") +
+          '"><span class="log-mark" aria-hidden="true"></span>' +
+          '<span class="log-text">' +
+          entry.text +
+          '</span><span class="log-time">' +
+          entry.time +
+          "</span></li>"
+        );
+      })
+      .join("");
+  }
+
+  function addLog(text, tone) {
+    state.log.unshift({
+      text: text,
+      tone: tone || "",
+      time: state.phase === "menu" ? "--:--" : formatTime(state.elapsed)
+    });
+    state.log = state.log.slice(0, 4);
+    renderLog();
+  }
+
+  function hideToast() {
+    if (!ui.toast) return;
+    window.clearTimeout(state.toastTimer);
+    state.toastTimer = 0;
+    ui.toast.classList.remove("is-visible");
+  }
+
+  function showToast(message, duration, tone) {
+    if (!ui.toast) return;
+    window.clearTimeout(state.toastTimer);
+    ui.toast.textContent = message;
+    ui.toast.classList.remove("is-visible", "is-warning", "is-shard");
+    if (tone === "warning") ui.toast.classList.add("is-warning");
+    if (tone === "shard") ui.toast.classList.add("is-shard");
+    // Force a reflow so repeated messages re-run the transition.
+    void ui.toast.offsetWidth;
+    ui.toast.classList.add("is-visible");
+    state.toastTimer = window.setTimeout(function () {
+      ui.toast.classList.remove("is-visible");
+    }, duration || 2200);
+  }
+
+  function showBanner(kicker, title) {
+    if (!ui.levelBanner) return;
+    const kickerEl = ui.levelBanner.querySelector(".banner-kicker");
+    if (kickerEl) kickerEl.textContent = kicker;
+    if (ui.levelBannerTitle) ui.levelBannerTitle.textContent = title;
+    window.clearTimeout(state.bannerTimer);
+    ui.levelBanner.classList.add("is-visible");
+  }
+
+  function hideBanner() {
+    if (!ui.levelBanner) return;
+    window.clearTimeout(state.bannerTimer);
+    ui.levelBanner.classList.remove("is-visible");
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Timers & particles                                                 */
+  /* ------------------------------------------------------------------ */
+
+  function schedule(fn, delay) {
+    const id = window.setTimeout(function () {
+      state.timers = state.timers.filter(function (timer) {
+        return timer !== id;
+      });
+      fn();
+    }, delay);
+    state.timers.push(id);
+    return id;
+  }
+
+  function clearTimers() {
+    state.timers.forEach(function (timer) {
+      window.clearTimeout(timer);
+    });
+    state.timers = [];
+    window.clearTimeout(state.toastTimer);
+    state.toastTimer = 0;
+    if (ui.toast) ui.toast.classList.remove("is-visible");
+  }
+
+  function spawnBurst(x, y, palette, count, power) {
+    const amount = Math.min(count || 12, 36);
+    for (let i = 0; i < amount; i += 1) {
+      const angle = Math.random() * Math.PI * 2;
+      const speed = (0.35 + Math.random() * 0.9) * (power || 1);
+      const life = 0.45 + Math.random() * 0.55;
+      state.particles.push({
+        x: x + 0.5,
+        y: y + 0.5,
+        vx: Math.cos(angle) * speed,
+        vy: Math.sin(angle) * speed - 0.25,
+        gravity: 0.9,
+        life: life,
+        maxLife: life,
+        size: 0.025 + Math.random() * 0.045,
+        color: palette[Math.floor(Math.random() * palette.length)]
+      });
+    }
+    if (state.particles.length > 240) {
+      state.particles.splice(0, state.particles.length - 240);
+    }
+  }
+
+  function spawnDust(x, y) {
+    for (let i = 0; i < 2; i += 1) {
+      const life = 0.3 + Math.random() * 0.25;
+      state.particles.push({
+        x: x + 0.5 + (Math.random() - 0.5) * 0.3,
+        y: y + 0.72,
+        vx: (Math.random() - 0.5) * 0.28,
+        vy: -0.16 - Math.random() * 0.2,
+        gravity: 0.25,
+        life: life,
+        maxLife: life,
+        size: 0.018 + Math.random() * 0.018,
+        color: "#9f8c6d",
+        dust: true
+      });
+    }
+  }
+
+  function updateParticles(dt) {
+    for (let i = state.particles.length - 1; i >= 0; i -= 1) {
+      const p = state.particles[i];
+      p.life -= dt;
+      if (p.life <= 0) {
+        state.particles.splice(i, 1);
+        continue;
+      }
+      p.vy += p.gravity * dt;
+      p.vx *= Math.exp(-1.2 * dt);
+      p.x += p.vx * dt;
+      p.y += p.vy * dt;
+    }
+  }
+
+  function emitPortalParticles(dt) {
+    if (!state.exitOpen || !state.maze) return;
+    const exit = state.maze.exit;
+    if (!state.seen[exit.y] || !state.seen[exit.y][exit.x]) return;
+    state.portalEmit -= dt;
+    if (state.portalEmit > 0) return;
+    state.portalEmit = 0.18;
+    const angle = Math.random() * Math.PI * 2;
+    const radius = 0.22 + Math.random() * 0.17;
+    const life = 0.8 + Math.random() * 0.5;
+    state.particles.push({
+      x: exit.x + 0.5 + Math.cos(angle) * radius,
+      y: exit.y + 0.5 + Math.sin(angle) * radius,
+      vx: Math.cos(angle) * 0.12,
+      vy: -0.28 - Math.random() * 0.25,
+      gravity: -0.03,
+      life: life,
+      maxLife: life,
+      size: 0.018 + Math.random() * 0.022,
+      color: Math.random() > 0.5 ? "#7ee6cc" : "#f1c77e"
+    });
+  }
+
+  function buildDust() {
+    state.dust = [];
+    const count = REDUCED_MOTION ? 10 : 32;
+    for (let i = 0; i < count; i += 1) {
+      state.dust.push({
+        x: hash2(i, 7, state.runSeed + 11),
+        y: hash2(i, 13, state.runSeed + 23),
+        speed: 0.003 + hash2(i, 5, state.runSeed + 31) * 0.006,
+        drift: 0.004 + hash2(i, 9, state.runSeed + 43) * 0.012,
+        phase: hash2(i, 3, state.runSeed + 59) * Math.PI * 2,
+        alpha: 0.1 + hash2(i, 2, state.runSeed + 67) * 0.28,
+        size: 0.5 + hash2(i, 8, state.runSeed + 73) * 1.3
+      });
+    }
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Canvas sizing and layout                                           */
+  /* ------------------------------------------------------------------ */
+
+  function resizeCanvas() {
+    const rect = board.getBoundingClientRect();
+    if (rect.width < 8 || rect.height < 8) return;
+    view.dpr = Math.min(2.25, window.devicePixelRatio || 1);
+    board.width = Math.max(1, Math.round(rect.width * view.dpr));
+    board.height = Math.max(1, Math.round(rect.height * view.dpr));
+    view.w = rect.width;
+    view.h = rect.height;
+    view.ready = true;
+    lightCanvas.width = board.width;
+    lightCanvas.height = board.height;
+    lightCtx = lightCanvas.getContext("2d");
+    computeLayout();
+    syncMinimapSize();
+  }
+
+  function syncMinimapSize() {
+    if (!minimap || !mctx) return;
+    const rect = minimap.getBoundingClientRect();
+    if (rect.width < 4 || rect.height < 4) return;
+    mapView.dpr = Math.min(2.25, window.devicePixelRatio || 1);
+    minimap.width = Math.max(1, Math.round(rect.width * mapView.dpr));
+    minimap.height = Math.max(1, Math.round(rect.height * mapView.dpr));
+    mapView.w = rect.width;
+    mapView.h = rect.height;
+    mapView.ready = true;
+    drawMinimap(state.clock);
+  }
+
+  function computeLayout() {
+    if (!view.ready || !state.maze) return;
+    const layout = state.maze;
+    const mobile = MOBILE_QUERY.matches;
+    view.mobile = mobile;
+
+    if (state.preview) {
+      // The title screen frames the whole dungeon as a quiet backdrop.
+      const fit = Math.max(
+        10,
+        Math.min((view.w - 34) / layout.width, (view.h - 30) / layout.height)
+      );
+      view.tile = fit;
+      view.ox = (view.w - layout.width * fit) / 2;
+      view.oy = (view.h - layout.height * fit) / 2;
+      return;
+    }
+
+    // In play, the camera keeps the lantern at the heart of a detailed,
+    // readable slice of the dungeon while the minimap carries the overview.
+    let tile;
+    const shortLandscape = view.h < view.w && view.h <= 400;
+    if (mobile) {
+      tile = clamp(Math.min(view.w / 7.6, view.h / 12.6), 26, 78);
+    } else if (shortLandscape) {
+      // Landscape phones have very little vertical room; favor a wide,
+      // readable slice over showing empty letterboxing.
+      tile = clamp(Math.max(view.w / 15.5, view.h / 6.2), 28, 96);
+    } else {
+      tile = Math.max(view.w / 15.5, view.h / 10.2);
+      tile = Math.min(tile, view.h / 8.2);
+      tile = clamp(tile, 28, 96);
+    }
+    view.tile = tile;
+
+    const mazeW = layout.width * tile;
+    const mazeH = layout.height * tile;
+    const playerX = (state.player.renderX + 0.5) * tile;
+    const playerY = (state.player.renderY + 0.5) * tile;
+
+    if (mazeW <= view.w) {
+      view.ox = (view.w - mazeW) / 2;
+    } else {
+      view.ox = clamp(view.w / 2 - playerX, view.w - mazeW, 0);
+    }
+    if (mazeH <= view.h) {
+      view.oy = (view.h - mazeH) / 2;
+    } else {
+      view.oy = clamp(view.h / 2 - playerY, view.h - mazeH, 0);
+    }
+  }
+
+  function cellToScreen(x, y) {
+    return {
+      x: view.ox + x * view.tile,
+      y: view.oy + y * view.tile
+    };
+  }
+
+  function worldToScreen(x, y) {
+    return {
+      x: view.ox + x * view.tile,
+      y: view.oy + y * view.tile
+    };
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Rendering                                                          */
+  /* ------------------------------------------------------------------ */
+
+  function drawFloorTile(x, y, px, py, tile, layout, seed) {
+    const n1 = hash2(x, y, seed + 1);
+    const n2 = hash2(x, y, seed + 17);
+    const n3 = hash2(x, y, seed + 41);
+    const n4 = hash2(x, y, seed + 73);
+
+    // The floor is the lit surface, so it sits a step above the wall stone in
+    // value. This keeps corridors readable at a glance while walls recede.
+    const baseShade = n1 > 0.72 ? "#4b4032" : n1 > 0.42 ? "#443a2d" : "#3c3327";
+    ctx.fillStyle = baseShade;
+    ctx.fillRect(px, py, tile, tile);
+
+    const wash = ctx.createLinearGradient(px, py, px + tile, py + tile);
+    wash.addColorStop(0, "rgba(255, 226, 172, 0.045)");
+    wash.addColorStop(0.55, "rgba(255, 224, 166, 0)");
+    wash.addColorStop(1, "rgba(0, 0, 0, 0.09)");
+    ctx.fillStyle = wash;
+    ctx.fillRect(px, py, tile, tile);
+
+    // Large flagstones are visually cut into four slabs so the scale matches
+    // the explorer rather than reading as a single giant tile.
+    if (tile > 22) {
+      ctx.strokeStyle = "rgba(7, 6, 4, 0.22)";
+      ctx.lineWidth = 1;
+      ctx.beginPath();
+      ctx.moveTo(px + tile * 0.52, py + 1);
+      ctx.lineTo(px + tile * 0.52, py + tile - 1);
+      ctx.moveTo(px + 1, py + tile * 0.48);
+      ctx.lineTo(px + tile - 1, py + tile * 0.48);
+      ctx.stroke();
+      ctx.strokeStyle = "rgba(255, 224, 166, 0.028)";
+      ctx.beginPath();
+      ctx.moveTo(px + tile * 0.52 + 1, py + 1);
+      ctx.lineTo(px + tile * 0.52 + 1, py + tile - 1);
+      ctx.moveTo(px + 1, py + tile * 0.48 + 1);
+      ctx.lineTo(px + tile - 1, py + tile * 0.48 + 1);
+      ctx.stroke();
+    }
+
+    // Soft occlusion where the flagstone meets a wall.
+    if (tile > 16) {
+      const shade = Math.max(2, tile * 0.16);
+      if (y > 0 && layout.grid[y - 1][x] === 1) {
+        const g = ctx.createLinearGradient(px, py, px, py + shade);
+        g.addColorStop(0, "rgba(0, 0, 0, 0.32)");
+        g.addColorStop(1, "rgba(0, 0, 0, 0)");
+        ctx.fillStyle = g;
+        ctx.fillRect(px, py, tile, shade);
+      }
+      if (x > 0 && layout.grid[y][x - 1] === 1) {
+        const g = ctx.createLinearGradient(px, py, px + shade, py);
+        g.addColorStop(0, "rgba(0, 0, 0, 0.25)");
+        g.addColorStop(1, "rgba(0, 0, 0, 0)");
+        ctx.fillStyle = g;
+        ctx.fillRect(px, py, shade, tile);
+      }
+    }
+
+    // A faint stone joint gives the floor a hand-laid rhythm.
+    ctx.strokeStyle = "rgba(0, 0, 0, 0.38)";
+    ctx.lineWidth = 1;
+    ctx.strokeRect(px + 0.5, py + 0.5, tile - 1, tile - 1);
+
+    if (tile > 17) {
+      // Hairline highlight on the upper edge.
+      ctx.fillStyle = "rgba(238, 207, 154, 0.075)";
+      ctx.fillRect(px + 1, py + 1, tile - 2, 1);
+
+      if (n2 > 0.5) {
+        const sx = px + 4 + n2 * (tile - 10);
+        const sy = py + 4 + n3 * (tile - 10);
+        ctx.fillStyle = "rgba(218, 188, 139, 0.19)";
+        ctx.fillRect(sx, sy, Math.max(1, tile * 0.03), Math.max(1, tile * 0.025));
+      }
+      if (n4 > 0.62) {
+        ctx.fillStyle = "rgba(0, 0, 0, 0.16)";
+        ctx.beginPath();
+        ctx.ellipse(
+          px + tile * (0.2 + n3 * 0.6),
+          py + tile * (0.2 + n2 * 0.58),
+          tile * 0.035,
+          tile * 0.022,
+          n1 * 3,
+          0,
+          Math.PI * 2
+        );
+        ctx.fill();
+      }
+
+      if (n3 > 0.74) {
+        ctx.strokeStyle = "rgba(0, 0, 0, 0.34)";
+        ctx.lineWidth = 0.8;
+        ctx.beginPath();
+        ctx.moveTo(px + tile * 0.2, py + tile * 0.3);
+        ctx.lineTo(px + tile * 0.45, py + tile * 0.47);
+        ctx.lineTo(px + tile * 0.35, py + tile * 0.67);
+        ctx.stroke();
+      }
+
+      if (n4 > 0.9) {
+        ctx.strokeStyle = "rgba(83, 104, 68, 0.34)";
+        ctx.lineWidth = Math.max(1, tile * 0.03);
+        ctx.beginPath();
+        ctx.moveTo(px + tile * 0.14, py + tile * 0.82);
+        ctx.quadraticCurveTo(px + tile * 0.36, py + tile * 0.65, px + tile * 0.44, py + tile * 0.82);
+        ctx.stroke();
+      }
+
+      if (n2 > 0.92 && !state.special.has(cellKey(x, y))) {
+        drawBones(px + tile * 0.5, py + tile * 0.55, tile);
+      }
+    }
+  }
+
+  function drawBones(cx, cy, tile) {
+    ctx.save();
+    ctx.strokeStyle = "rgba(189, 170, 134, 0.24)";
+    ctx.lineWidth = Math.max(1, tile * 0.024);
+    ctx.lineCap = "round";
+    ctx.beginPath();
+    ctx.moveTo(cx - tile * 0.12, cy - tile * 0.04);
+    ctx.lineTo(cx + tile * 0.07, cy + tile * 0.07);
+    ctx.moveTo(cx - tile * 0.03, cy + tile * 0.08);
+    ctx.lineTo(cx + tile * 0.12, cy - tile * 0.03);
+    ctx.stroke();
+    ctx.fillStyle = "rgba(189, 170, 134, 0.22)";
+    ctx.beginPath();
+    ctx.arc(cx + tile * 0.11, cy - tile * 0.04, tile * 0.028, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.restore();
+  }
+
+  function drawWallTile(x, y, px, py, tile, layout, seed) {
+    const n1 = hash2(x, y, seed + 5);
+    const n2 = hash2(x, y, seed + 19);
+    const n3 = hash2(x, y, seed + 37);
+
+    const gradient = ctx.createLinearGradient(px, py, px, py + tile);
+    gradient.addColorStop(0, n1 > 0.55 ? "#2a2319" : "#251f16");
+    gradient.addColorStop(0.45, n1 > 0.5 ? "#211b13" : "#1e1912");
+    gradient.addColorStop(1, "#13100b");
+    ctx.fillStyle = gradient;
+    ctx.fillRect(px, py, tile, tile);
+
+    // Only the cap and floor-facing edges catch the lantern. The wall mass
+    // itself stays dark, letting the flagstone corridors lead the eye.
+    ctx.fillStyle = "rgba(222, 185, 122, 0.16)";
+    ctx.fillRect(px + 1, py + 1, tile - 2, Math.max(1.5, tile * 0.04));
+    ctx.fillStyle = "rgba(0, 0, 0, 0.34)";
+    ctx.fillRect(px + 1, py + tile - Math.max(1.5, tile * 0.05), tile - 2, Math.max(1.5, tile * 0.04));
+
+    if (tile > 15) {
+      ctx.strokeStyle = "rgba(5, 4, 3, 0.42)";
+      ctx.lineWidth = Math.max(1, tile * 0.018);
+      const split = tile * (0.42 + n2 * 0.16);
+      const seam = (n2 + 0.2) * 0.52;
+      ctx.beginPath();
+      ctx.moveTo(px + tile * (0.46 + n3 * 0.16), py + tile * seam);
+      ctx.lineTo(px + tile * (0.46 + n3 * 0.16), py + split);
+      ctx.lineTo(px + tile * (0.28 + n2 * 0.54), py + split);
+      ctx.stroke();
+
+      if (n3 > 0.68) {
+        ctx.strokeStyle = "rgba(4, 3, 2, 0.34)";
+        ctx.beginPath();
+        ctx.moveTo(px + tile * 0.18, py + tile * 0.2);
+        ctx.lineTo(px + tile * 0.4, py + tile * 0.35);
+        ctx.lineTo(px + tile * 0.36, py + tile * 0.54);
+        ctx.stroke();
+      }
+
+      if (n2 > 0.8) {
+        ctx.strokeStyle = "rgba(183, 146, 91, 0.11)";
+        ctx.beginPath();
+        ctx.moveTo(px + tile * 0.65, py + tile * 0.2);
+        ctx.lineTo(px + tile * 0.75, py + tile * 0.3);
+        ctx.stroke();
+      }
+    }
+
+    // Edges that touch open floor get a touch of lantern bounce.
+    const rightFloor = x + 1 < layout.width && layout.grid[y][x + 1] === 0;
+    const leftFloor = x - 1 >= 0 && layout.grid[y][x - 1] === 0;
+    const downFloor = y + 1 < layout.height && layout.grid[y + 1][x] === 0;
+    const upFloor = y - 1 >= 0 && layout.grid[y - 1][x] === 0;
+    if (rightFloor || leftFloor || downFloor || upFloor) {
+      ctx.strokeStyle = "rgba(214, 174, 111, 0.13)";
+      ctx.lineWidth = 1;
+      ctx.beginPath();
+      if (rightFloor) {
+        ctx.moveTo(px + tile - 0.5, py + 2);
+        ctx.lineTo(px + tile - 0.5, py + tile - 2);
+      }
+      if (leftFloor) {
+        ctx.moveTo(px + 0.5, py + 2);
+        ctx.lineTo(px + 0.5, py + tile - 2);
+      }
+      if (downFloor) {
+        ctx.moveTo(px + 2, py + tile - 0.5);
+        ctx.lineTo(px + tile - 2, py + tile - 0.5);
+      }
+      if (upFloor) {
+        ctx.moveTo(px + 2, py + 0.5);
+        ctx.lineTo(px + tile - 2, py + 0.5);
+      }
+      ctx.stroke();
+    }
+  }
+
+  function drawMushrooms(px, py, tile, n) {
+    const cx = px + tile * (0.24 + n * 0.48);
+    const cy = py + tile * (0.64 + n * 0.12);
+    const size = tile * 0.035;
+    ctx.save();
+    ctx.globalCompositeOperation = "lighter";
+    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, size * 4);
+    glow.addColorStop(0, "rgba(95, 204, 173, 0.13)");
+    glow.addColorStop(1, "rgba(95, 204, 173, 0)");
+    ctx.fillStyle = glow;
+    ctx.beginPath();
+    ctx.arc(cx, cy, size * 4, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.globalCompositeOperation = "source-over";
+    ctx.fillStyle = "rgba(114, 187, 159, 0.65)";
+    ctx.beginPath();
+    ctx.ellipse(cx, cy, size * 2.2, size * 1.25, 0, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.fillStyle = "rgba(174, 228, 196, 0.5)";
+    ctx.fillRect(cx - size * 0.25, cy, Math.max(1, size * 0.5), size * 1.8);
+    if (n > 0.62) {
+      ctx.beginPath();
+      ctx.ellipse(cx + size * 2.3, cy + size * 0.7, size * 1.45, size * 0.9, 0, 0, Math.PI * 2);
+      ctx.fill();
+    }
+    ctx.restore();
+  }
+
+  function drawDecor(x, y, px, py, tile, seed) {
+    if (state.special.has(cellKey(x, y))) return;
+    const n = hash2(x, y, seed + 101);
+    if (n > 0.93) drawMushrooms(px, py, tile, n);
+    else if (n > 0.82) {
+      ctx.fillStyle = "rgba(114, 99, 76, 0.22)";
+      const bx = px + tile * (0.26 + hash2(x, y, seed + 7) * 0.45);
+      const by = py + tile * (0.35 + hash2(x, y, seed + 8) * 0.4);
+      ctx.beginPath();
+      ctx.ellipse(bx, by, tile * 0.035, tile * 0.022, 0.2, 0, Math.PI * 2);
+      ctx.fill();
+      ctx.fillStyle = "rgba(86, 74, 56, 0.22)";
+      ctx.beginPath();
+      ctx.ellipse(bx + tile * 0.08, by + tile * 0.05, tile * 0.025, tile * 0.016, -0.2, 0, Math.PI * 2);
+      ctx.fill();
+    }
+  }
+
+  function drawStartSigil(px, py, tile) {
+    const cx = px + tile * 0.5;
+    const cy = py + tile * 0.5;
+    ctx.save();
+    ctx.strokeStyle = "rgba(203, 160, 96, 0.18)";
+    ctx.lineWidth = Math.max(1, tile * 0.018);
+    ctx.setLineDash([tile * 0.06, tile * 0.08]);
+    ctx.beginPath();
+    ctx.arc(cx, cy, tile * 0.28, 0, Math.PI * 2);
+    ctx.stroke();
+    ctx.setLineDash([]);
+    ctx.strokeStyle = "rgba(214, 172, 105, 0.2)";
+    ctx.beginPath();
+    ctx.moveTo(cx, cy - tile * 0.12);
+    ctx.lineTo(cx + tile * 0.1, cy);
+    ctx.lineTo(cx, cy + tile * 0.12);
+    ctx.lineTo(cx - tile * 0.1, cy);
+    ctx.closePath();
+    ctx.stroke();
+    ctx.restore();
+  }
+
+  function drawExit(px, py, tile, time, seen) {
+    if (!seen) return;
+    const layout = state.maze;
+    const cx = px + tile * 0.5;
+    const cy = py + tile * 0.5;
+    const open = state.exitOpen;
+    const pulse = 0.5 + 0.5 * Math.sin(time * 2.6);
+    const color = open ? "#72d8c2" : "#a38556";
+
+    ctx.save();
+    ctx.translate(cx, cy);
+    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.46);
+    glow.addColorStop(0, open ? "rgba(91, 222, 199, 0.24)" : "rgba(190, 151, 87, 0.08)");
+    glow.addColorStop(1, open ? "rgba(91, 222, 199, 0)" : "rgba(190, 151, 87, 0)");
+    ctx.fillStyle = glow;
+    ctx.beginPath();
+    ctx.arc(0, 0, tile * 0.46, 0, Math.PI * 2);
+    ctx.fill();
+
+    ctx.strokeStyle = "rgba(0, 0, 0, 0.3)";
+    ctx.lineWidth = Math.max(1, tile * 0.02);
+    ctx.beginPath();
+    ctx.arc(0, 0, tile * 0.3, 0, Math.PI * 2);
+    ctx.stroke();
+
+    ctx.strokeStyle = open
+      ? "rgba(112, 221, 199, " + (0.58 + pulse * 0.24) + ")"
+      : "rgba(164, 130, 77, 0.45)";
+    ctx.lineWidth = Math.max(1.1, tile * 0.027);
+    ctx.setLineDash([tile * 0.1, tile * 0.06]);
+    ctx.lineDashOffset = open ? -time * tile * 0.16 : time * tile * 0.04;
+    ctx.beginPath();
+    ctx.arc(0, 0, tile * 0.25, 0, Math.PI * 2);
+    ctx.stroke();
+    ctx.setLineDash([]);
+
+    ctx.rotate(open ? time * 0.65 : time * 0.12);
+    ctx.strokeStyle = open ? "rgba(148, 245, 224, 0.7)" : "rgba(154, 121, 71, 0.25)";
+    ctx.lineWidth = Math.max(1, tile * 0.018);
+    for (let i = 0; i < 3; i += 1) {
+      ctx.beginPath();
+      ctx.arc(0, 0, tile * 0.19, (i * Math.PI * 2) / 3, (i * Math.PI * 2) / 3 + 0.9);
+      ctx.stroke();
+    }
+    ctx.rotate(open ? -time * 0.65 : -time * 0.12);
+
+    // Three sockets around the seal show whether the floor is complete.
+    for (let i = 0; i < 3; i += 1) {
+      const angle = -Math.PI / 2 + (i * Math.PI * 2) / 3;
+      const sx = Math.cos(angle) * tile * 0.36;
+      const sy = Math.sin(angle) * tile * 0.36;
+      ctx.save();
+      ctx.translate(sx, sy);
+      ctx.rotate(Math.PI / 4);
+      ctx.fillStyle = i < state.shards || open ? "rgba(241, 191, 105, 0.88)" : "rgba(89, 76, 56, 0.65)";
+      ctx.fillRect(-tile * 0.022, -tile * 0.022, tile * 0.044, tile * 0.044);
+      ctx.restore();
+    }
+
+    ctx.fillStyle = open ? "rgba(182, 255, 236, 0.8)" : "rgba(202, 166, 99, 0.25)";
+    ctx.beginPath();
+    ctx.arc(0, 0, Math.max(1.4, tile * 0.035), 0, Math.PI * 2);
+    ctx.fill();
+
+    if (open) {
+      ctx.strokeStyle = "rgba(118, 231, 210, " + (0.12 + pulse * 0.16) + ")";
+      ctx.lineWidth = 1;
+      ctx.beginPath();
+      ctx.arc(0, 0, tile * (0.31 + pulse * 0.07), 0, Math.PI * 2);
+      ctx.stroke();
+    }
+    ctx.restore();
+  }
+
+  function drawTrap(px, py, tile, trap) {
+    const cx = px + tile * 0.5;
+    const cy = py + tile * 0.5;
+    const s = tile * 0.3;
+    ctx.save();
+    ctx.translate(cx, cy);
+
+    const plate = ctx.createLinearGradient(0, -s, 0, s);
+    plate.addColorStop(0, "rgba(52, 43, 32, 0.7)");
+    plate.addColorStop(1, "rgba(20, 16, 12, 0.78)");
+    ctx.fillStyle = plate;
+    ctx.fillRect(-s, -s, s * 2, s * 2);
+    ctx.strokeStyle = trap.spent ? "rgba(112, 86, 62, 0.26)" : "rgba(193, 111, 78, 0.44)";
+    ctx.lineWidth = 1;
+    ctx.strokeRect(-s, -s, s * 2, s * 2);
+    ctx.strokeStyle = trap.spent ? "rgba(100, 77, 55, 0.2)" : "rgba(157, 80, 55, 0.3)";
+    ctx.beginPath();
+    ctx.moveTo(-s * 0.82, -s * 0.82);
+    ctx.lineTo(s * 0.82, s * 0.82);
+    ctx.moveTo(s * 0.82, -s * 0.82);
+    ctx.lineTo(-s * 0.82, s * 0.82);
+    ctx.stroke();
+
+    if (trap.spent) {
+      // Flattened nubs and a dried stain remain after the mechanism fires.
+      ctx.fillStyle = "rgba(89, 77, 60, 0.58)";
+      for (let i = 0; i < 4; i += 1) {
+        const ix = i % 2 === 0 ? -1 : 1;
+        const iy = i < 2 ? -1 : 1;
+        ctx.beginPath();
+        ctx.ellipse(ix * s * 0.34, iy * s * 0.34, s * 0.13, s * 0.075, i * 0.7, 0, Math.PI * 2);
+        ctx.fill();
+      }
+    } else {
+      for (let i = 0; i < 4; i += 1) {
+        const ix = i % 2 === 0 ? -1 : 1;
+        const iy = i < 2 ? -1 : 1;
+        const sx = ix * s * 0.38;
+        const sy = iy * s * 0.38;
+        const spike = ctx.createLinearGradient(sx, sy - s * 0.44, sx, sy + s * 0.26);
+        spike.addColorStop(0, "#e0cda6");
+        spike.addColorStop(0.45, "#a8916a");
+        spike.addColorStop(1, "#584a35");
+        ctx.fillStyle = spike;
+        ctx.beginPath();
+        ctx.moveTo(sx - s * 0.17, sy + s * 0.24);
+        ctx.lineTo(sx + s * 0.17, sy + s * 0.24);
+        ctx.lineTo(sx, sy - s * 0.44);
+        ctx.closePath();
+        ctx.fill();
+        ctx.strokeStyle = "rgba(35, 25, 18, 0.65)";
+        ctx.lineWidth = 0.8;
+        ctx.stroke();
+        ctx.fillStyle = "rgba(255, 244, 213, 0.35)";
+        ctx.beginPath();
+        ctx.moveTo(sx - s * 0.03, sy - s * 0.35);
+        ctx.lineTo(sx + s * 0.03, sy - s * 0.35);
+        ctx.lineTo(sx + s * 0.055, sy + s * 0.18);
+        ctx.lineTo(sx + s * 0.015, sy + s * 0.18);
+        ctx.closePath();
+        ctx.fill();
+      }
+    }
+    ctx.restore();
+  }
+
+  function drawGold(px, py, tile, time, item) {
+    if (item.collected) return;
+    const cx = px + tile * 0.5;
+    const cy = py + tile * 0.54;
+    const shimmer = 0.65 + 0.35 * Math.sin(time * 3.1 + (item.x + item.y) * 2.3);
+    ctx.save();
+    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, tile * 0.28);
+    glow.addColorStop(0, "rgba(235, 185, 95, 0.12)");
+    glow.addColorStop(1, "rgba(235, 185, 95, 0)");
+    ctx.fillStyle = glow;
+    ctx.beginPath();
+    ctx.arc(cx, cy, tile * 0.28, 0, Math.PI * 2);
+    ctx.fill();
+
+    const coins = [
+      { x: -tile * 0.075, y: 0, r: tile * 0.09 },
+      { x: tile * 0.07, y: tile * 0.015, r: tile * 0.075 },
+      { x: -tile * 0.015, y: -tile * 0.055, r: tile * 0.065 }
+    ];
+    coins.forEach(function (coin, i) {
+      ctx.fillStyle = i === 1 ? "#c88c3e" : "#e0ad5b";
+      ctx.beginPath();
+      ctx.ellipse(cx + coin.x, cy + coin.y, coin.r, coin.r * 0.42, -0.18, 0, Math.PI * 2);
+      ctx.fill();
+      ctx.strokeStyle = "rgba(85, 53, 22, 0.45)";
+      ctx.lineWidth = 0.75;
+      ctx.stroke();
+    });
+    ctx.globalAlpha = 0.55 * shimmer;
+    ctx.fillStyle = "#fff2c6";
+    ctx.fillRect(cx + tile * 0.11, cy - tile * 0.09, Math.max(1, tile * 0.018), Math.max(1, tile * 0.018));
+    ctx.restore();
+  }
+
+  function drawPotion(px, py, tile, time, item) {
+    if (item.collected) return;
+    const cx = px + tile * 0.5;
+    const cy = py + tile * 0.53;
+    const bob = Math.sin(time * 2.2 + item.x * 1.7) * tile * 0.008;
+    ctx.save();
+    ctx.translate(cx, cy + bob);
+    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.27);
+    glow.addColorStop(0, "rgba(190, 79, 83, 0.15)");
+    glow.addColorStop(1, "rgba(190, 79, 83, 0)");
+    ctx.fillStyle = glow;
+    ctx.beginPath();
+    ctx.arc(0, 0, tile * 0.27, 0, Math.PI * 2);
+    ctx.fill();
+
+    ctx.strokeStyle = "rgba(224, 186, 134, 0.68)";
+    ctx.lineWidth = Math.max(0.9, tile * 0.018);
+    ctx.beginPath();
+    ctx.moveTo(-tile * 0.04, -tile * 0.15);
+    ctx.lineTo(tile * 0.04, -tile * 0.15);
+    ctx.stroke();
+
+    ctx.fillStyle = "rgba(26, 21, 17, 0.8)";
+    ctx.beginPath();
+    ctx.moveTo(-tile * 0.055, -tile * 0.13);
+    ctx.lineTo(tile * 0.055, -tile * 0.13);
+    ctx.lineTo(tile * 0.115, tile * 0.03);
+    ctx.quadraticCurveTo(tile * 0.13, tile * 0.16, 0, tile * 0.17);
+    ctx.quadraticCurveTo(-tile * 0.13, tile * 0.16, -tile * 0.115, tile * 0.03);
+    ctx.closePath();
+    ctx.fill();
+    ctx.stroke();
+
+    ctx.fillStyle = "rgba(201, 81, 77, 0.85)";
+    ctx.beginPath();
+    ctx.moveTo(-tile * 0.09, tile * 0.055);
+    ctx.quadraticCurveTo(-tile * 0.09, tile * 0.13, 0, tile * 0.14);
+    ctx.quadraticCurveTo(tile * 0.09, tile * 0.13, tile * 0.09, tile * 0.055);
+    ctx.quadraticCurveTo(0, tile * 0.09, -tile * 0.09, tile * 0.055);
+    ctx.fill();
+    ctx.fillStyle = "rgba(255, 191, 163, 0.5)";
+    ctx.fillRect(-tile * 0.07, -tile * 0.08, Math.max(1, tile * 0.018), tile * 0.035);
+    ctx.restore();
+  }
+
+  function drawShard(px, py, tile, time, item) {
+    if (item.collected) return;
+    const cx = px + tile * 0.5;
+    const cy = py + tile * 0.49 + Math.sin(time * 2.3 + item.id * 2.1) * tile * 0.04;
+    const pulse = 0.72 + 0.28 * Math.sin(time * 2.8 + item.id);
+    ctx.save();
+    ctx.translate(cx, cy);
+
+    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.62);
+    glow.addColorStop(0, "rgba(255, 207, 121, 0.4)");
+    glow.addColorStop(0.4, "rgba(238, 174, 82, 0.16)");
+    glow.addColorStop(1, "rgba(231, 170, 76, 0)");
+    ctx.fillStyle = glow;
+    ctx.beginPath();
+    ctx.arc(0, 0, tile * 0.62, 0, Math.PI * 2);
+    ctx.fill();
+
+    // A slow orbit of warm motes and a faint containment ring make the shard
+    // legible even when its tile shares the same amber palette as the room.
+    const orbit = time * 1.4 + item.id * 2.1;
+    ctx.strokeStyle = "rgba(247, 201, 116, 0.18)";
+    ctx.lineWidth = Math.max(0.7, tile * 0.01);
+    ctx.beginPath();
+    ctx.ellipse(0, 0, tile * 0.24, tile * 0.085, 0, 0, Math.PI * 2);
+    ctx.stroke();
+    ctx.fillStyle = "rgba(255, 232, 170, 0.8)";
+    for (let i = 0; i < 3; i += 1) {
+      const angle = orbit + i * ((Math.PI * 2) / 3);
+      ctx.beginPath();
+      ctx.arc(
+        Math.cos(angle) * tile * 0.24,
+        Math.sin(angle) * tile * 0.085 - tile * 0.04,
+        Math.max(0.9, tile * 0.016),
+        0,
+        Math.PI * 2
+      );
+      ctx.fill();
+    }
+
+    ctx.scale(1, 1.12);
+    const w = tile * 0.135;
+    const h = tile * 0.255;
+    const grad = ctx.createLinearGradient(0, -h, 0, h);
+    grad.addColorStop(0, "#fff3c9");
+    grad.addColorStop(0.35, "#f4c471");
+    grad.addColorStop(0.78, "#d18b37");
+    grad.addColorStop(1, "#9b5b24");
+    ctx.fillStyle = grad;
+    ctx.beginPath();
+    ctx.moveTo(0, -h);
+    ctx.lineTo(w, -h * 0.18);
+    ctx.lineTo(0, h);
+    ctx.lineTo(-w, -h * 0.18);
+    ctx.closePath();
+    ctx.fill();
+    ctx.strokeStyle = "rgba(255, 239, 191, 0.55)";
+    ctx.lineWidth = Math.max(0.7, tile * 0.012);
+    ctx.stroke();
+
+    ctx.fillStyle = "rgba(255, 249, 219, 0.5)";
+    ctx.beginPath();
+    ctx.moveTo(0, -h);
+    ctx.lineTo(w * 0.42, -h * 0.2);
+    ctx.lineTo(0, h * 0.82);
+    ctx.lineTo(-w * 0.42, -h * 0.2);
+    ctx.closePath();
+    ctx.fill();
+
+    ctx.strokeStyle = "rgba(101, 56, 20, 0.44)";
+    ctx.lineWidth = 0.7;
+    ctx.beginPath();
+    ctx.moveTo(0, -h);
+    ctx.lineTo(0, h);
+    ctx.moveTo(-w, -h * 0.18);
+    ctx.lineTo(w, -h * 0.18);
+    ctx.stroke();
+
+    ctx.globalAlpha = 0.35 + pulse * 0.4;
+    ctx.fillStyle = "#fff2c4";
+    ctx.beginPath();
+    ctx.arc(w * 1.7, -h * 0.9, Math.max(0.7, tile * 0.014), 0, Math.PI * 2);
+    ctx.fill();
+    ctx.restore();
+  }
+
+  function drawTorchBase(torch, px, py, tile) {
+    const cx = px + tile * 0.5;
+    const cy = py + tile * 0.56;
+    ctx.save();
+    ctx.fillStyle = "rgba(14, 11, 7, 0.55)";
+    ctx.beginPath();
+    ctx.ellipse(cx, cy + tile * 0.06, tile * 0.08, tile * 0.035, 0, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.strokeStyle = "rgba(91, 68, 41, 0.7)";
+    ctx.lineWidth = Math.max(1, tile * 0.025);
+    ctx.beginPath();
+    ctx.moveTo(cx, cy + tile * 0.07);
+    ctx.lineTo(cx, cy - tile * 0.05);
+    ctx.stroke();
+    ctx.fillStyle = "rgba(113, 82, 46, 0.8)";
+    ctx.fillRect(cx - tile * 0.045, cy - tile * 0.065, tile * 0.09, tile * 0.06);
+    ctx.restore();
+  }
+
+  function drawTorchFlame(torch, px, py, tile, time) {
+    const cx = px + tile * 0.5;
+    const cy = py + tile * 0.47;
+    const flicker = 0.84 + 0.16 * Math.sin(time * 9.3 + torch.phase) + 0.05 * Math.sin(time * 23 + torch.index);
+    const height = tile * 0.13 * flicker;
+    const width = tile * 0.055 * (0.9 + 0.1 * Math.sin(time * 7 + torch.phase));
+
+    ctx.save();
+    ctx.globalCompositeOperation = "lighter";
+    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, tile * 0.56);
+    glow.addColorStop(0, "rgba(255, 164, 67, 0.23)");
+    glow.addColorStop(0.4, "rgba(244, 128, 45, 0.08)");
+    glow.addColorStop(1, "rgba(244, 128, 45, 0)");
+    ctx.fillStyle = glow;
+    ctx.beginPath();
+    ctx.arc(cx, cy, tile * 0.56, 0, Math.PI * 2);
+    ctx.fill();
+
+    ctx.fillStyle = "rgba(255, 130, 42, 0.85)";
+    ctx.beginPath();
+    ctx.moveTo(cx, cy + tile * 0.04);
+    ctx.bezierCurveTo(
+      cx - width * 1.6,
+      cy + tile * 0.02,
+      cx - width * 1.15,
+      cy - height * 0.55,
+      cx,
+      cy - height
+    );
+    ctx.bezierCurveTo(
+      cx + width * 1.45,
+      cy - height * 0.58,
+      cx + width * 1.3,
+      cy + tile * 0.01,
+      cx,
+      cy + tile * 0.04
+    );
+    ctx.fill();
+
+    ctx.fillStyle = "rgba(255, 226, 146, 0.92)";
+    ctx.beginPath();
+    ctx.moveTo(cx, cy + tile * 0.025);
+    ctx.bezierCurveTo(
+      cx - width * 0.72,
+      cy,
+      cx - width * 0.5,
+      cy - height * 0.42,
+      cx,
+      cy - height * 0.68
+    );
+    ctx.bezierCurveTo(
+      cx + width * 0.75,
+      cy - height * 0.4,
+      cx + width * 0.65,
+      cy,
+      cx,
+      cy + tile * 0.025
+    );
+    ctx.fill();
+
+    ctx.globalAlpha = 0.8;
+    ctx.fillStyle = "#fff9df";
+    ctx.beginPath();
+    ctx.ellipse(cx, cy - height * 0.22, width * 0.3, height * 0.36, 0, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.restore();
+  }
+
+  function drawPlayer(time) {
+    if (!state.player) return;
+    const player = state.player;
+    const tile = view.tile;
+    const px = view.ox + (player.renderX + 0.5) * tile;
+    const py = view.oy + (player.renderY + 0.5) * tile;
+    const walking = Math.abs(player.renderX - player.x) + Math.abs(player.renderY - player.y) > 0.03;
+    const walkWave = walking ? Math.sin(time * 18) : Math.sin(time * 2.4) * 0.4;
+    const bob = (walking ? Math.abs(Math.sin(time * 18)) : Math.sin(time * 2.4) * 0.25) * tile * 0.025;
+    const u = tile * 1.14;
+    const facing = player.facing;
+    const bump = player.bump > 0 ? Math.sin(time * 55) * tile * 0.025 : 0;
+
+    ctx.save();
+    ctx.translate(px + bump * (facing === "left" ? -1 : facing === "right" ? 1 : 0), py + bob);
+
+    // shadow
+    ctx.fillStyle = "rgba(0, 0, 0, 0.46)";
+    ctx.beginPath();
+    ctx.ellipse(0, u * 0.28, u * 0.21, u * 0.075, 0, 0, Math.PI * 2);
+    ctx.fill();
+
+    // boots, animated independently of the cloak
+    ctx.fillStyle = "#241d15";
+    ctx.beginPath();
+    ctx.ellipse(
+      -u * 0.075 + walkWave * u * 0.025,
+      u * 0.218,
+      u * 0.055,
+      u * 0.035,
+      0,
+      0,
+      Math.PI * 2
+    );
+    ctx.ellipse(
+      u * 0.075 - walkWave * u * 0.025,
+      u * 0.218,
+      u * 0.055,
+      u * 0.035,
+      0,
+      0,
+      Math.PI * 2
+    );
+    ctx.fill();
+
+    // cloak silhouette
+    const cloak = ctx.createLinearGradient(0, -u * 0.28, 0, u * 0.24);
+    cloak.addColorStop(0, "#6b867a");
+    cloak.addColorStop(0.52, "#49665d");
+    cloak.addColorStop(1, "#263a35");
+    ctx.fillStyle = cloak;
+    ctx.strokeStyle = "rgba(12, 15, 12, 0.82)";
+    ctx.lineWidth = Math.max(0.9, u * 0.018);
+    ctx.beginPath();
+    ctx.moveTo(-u * 0.155, u * 0.225);
+    ctx.quadraticCurveTo(-u * 0.27, u * 0.04, -u * 0.14, -u * 0.12);
+    ctx.quadraticCurveTo(0, -u * 0.245, u * 0.14, -u * 0.12);
+    ctx.quadraticCurveTo(u * 0.27, u * 0.04, u * 0.155, u * 0.225);
+    ctx.quadraticCurveTo(0, u * 0.275, -u * 0.155, u * 0.225);
+    ctx.closePath();
+    ctx.fill();
+    ctx.stroke();
+
+    // cape split / rim light
+    ctx.strokeStyle = "rgba(219, 198, 151, 0.34)";
+    ctx.lineWidth = Math.max(0.75, u * 0.012);
+    ctx.beginPath();
+    ctx.moveTo(-u * 0.1, u * 0.15);
+    ctx.quadraticCurveTo(-u * 0.04, u * 0.04, -u * 0.07, -u * 0.06);
+    ctx.stroke();
+    ctx.strokeStyle = "rgba(108, 194, 171, 0.18)";
+    ctx.beginPath();
+    ctx.moveTo(u * 0.11, u * 0.12);
+    ctx.lineTo(u * 0.17, u * 0.2);
+    ctx.stroke();
+
+    // gold clasp / scarf
+    ctx.fillStyle = "#d6a255";
+    ctx.beginPath();
+    ctx.ellipse(0, -u * 0.075, u * 0.045, u * 0.022, 0, 0, Math.PI * 2);
+    ctx.fill();
+
+    // hood
+    const hood = ctx.createRadialGradient(-u * 0.03, -u * 0.16, 0, 0, -u * 0.12, u * 0.19);
+    hood.addColorStop(0, "#e4d3ad");
+    hood.addColorStop(0.65, "#c3ab82");
+    hood.addColorStop(1, "#8d7657");
+    ctx.fillStyle = hood;
+    ctx.strokeStyle = "rgba(48, 36, 24, 0.72)";
+    ctx.lineWidth = Math.max(0.8, u * 0.015);
+    ctx.beginPath();
+    ctx.arc(0, -u * 0.13, u * 0.15, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.stroke();
+
+    // face inside the hood
+    const faceOffset = facing === "left" ? -u * 0.035 : facing === "right" ? u * 0.035 : 0;
+    if (facing !== "up") {
+      ctx.fillStyle = "#201913";
+      ctx.beginPath();
+      ctx.ellipse(faceOffset, -u * 0.105, u * 0.082, u * 0.068, 0, 0, Math.PI * 2);
+      ctx.fill();
+      ctx.fillStyle = "rgba(246, 222, 174, 0.8)";
+      const eyeY = -u * 0.12;
+      const eyeGap = u * 0.026;
+      ctx.beginPath();
+      ctx.arc(faceOffset - eyeGap, eyeY, Math.max(0.65, u * 0.011), 0, Math.PI * 2);
+      ctx.arc(faceOffset + eyeGap, eyeY, Math.max(0.65, u * 0.011), 0, Math.PI * 2);
+      ctx.fill();
+    } else {
+      ctx.strokeStyle = "rgba(79, 61, 41, 0.55)";
+      ctx.lineWidth = Math.max(0.7, u * 0.012);
+      ctx.beginPath();
+      ctx.arc(0, -u * 0.13, u * 0.095, 0.15, Math.PI - 0.15);
+      ctx.stroke();
+    }
+
+    // hood peak and rim
+    ctx.strokeStyle = "rgba(246, 225, 184, 0.35)";
+    ctx.lineWidth = Math.max(0.7, u * 0.011);
+    ctx.beginPath();
+    ctx.arc(0, -u * 0.13, u * 0.15, -2.7, -1.5);
+    ctx.stroke();
+
+    // lantern on the side of the facing direction
+    const side = facing === "left" ? -1 : 1;
+    const lanternX = side * u * 0.22;
+    const lanternY = u * 0.02;
+    ctx.strokeStyle = "rgba(28, 20, 12, 0.85)";
+    ctx.lineWidth = Math.max(0.8, u * 0.014);
+    ctx.beginPath();
+    ctx.arc(lanternX, lanternY - u * 0.015, u * 0.045, Math.PI, Math.PI * 2);
+    ctx.stroke();
+    const lanternGlow = ctx.createRadialGradient(lanternX, lanternY + u * 0.02, 0, lanternX, lanternY + u * 0.02, u * 0.28);
+    lanternGlow.addColorStop(0, "rgba(255, 193, 96, 0.28)");
+    lanternGlow.addColorStop(1, "rgba(255, 163, 65, 0)");
+    ctx.fillStyle = lanternGlow;
+    ctx.beginPath();
+    ctx.arc(lanternX, lanternY + u * 0.02, u * 0.28, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.fillStyle = "#2b2117";
+    ctx.fillRect(lanternX - u * 0.04, lanternY, u * 0.08, u * 0.085);
+    ctx.fillStyle = "#f6c36e";
+    ctx.fillRect(lanternX - u * 0.026, lanternY + u * 0.018, u * 0.052, u * 0.045);
+    ctx.fillStyle = "rgba(255, 249, 217, 0.9)";
+    ctx.fillRect(lanternX - u * 0.009, lanternY + u * 0.026, u * 0.018, u * 0.022);
+    ctx.strokeStyle = "rgba(92, 58, 25, 0.7)";
+    ctx.lineWidth = Math.max(0.65, u * 0.01);
+    ctx.strokeRect(lanternX - u * 0.04, lanternY, u * 0.08, u * 0.085);
+
+    ctx.restore();
+  }
+
+  function drawParticles(tile) {
+    state.particles.forEach(function (p) {
+      if (p.dust) return;
+      const alpha = clamp(p.life / p.maxLife, 0, 1);
+      const screen = worldToScreen(p.x, p.y);
+      ctx.globalAlpha = alpha;
+      ctx.fillStyle = p.color;
+      ctx.beginPath();
+      ctx.arc(screen.x, screen.y, Math.max(0.8, p.size * tile), 0, Math.PI * 2);
+      ctx.fill();
+    });
+    ctx.globalAlpha = 1;
+  }
+
+  function drawDust(tile, time) {
+    if (!state.dust.length) return;
+    const w = view.w;
+    const h = view.h;
+    ctx.save();
+    ctx.globalCompositeOperation = "lighter";
+    state.dust.forEach(function (mote) {
+      const x = ((mote.x * (w + 40) + time * mote.speed * 32) % (w + 40)) - 20;
+      const y = mote.y * h + Math.sin(time * 0.35 + mote.phase) * 8;
+      ctx.globalAlpha = mote.alpha * (0.6 + 0.4 * Math.sin(time * 0.7 + mote.phase));
+      ctx.fillStyle = "#d5b57c";
+      ctx.beginPath();
+      ctx.arc(x, y, mote.size * Math.max(0.7, tile / 42), 0, Math.PI * 2);
+      ctx.fill();
+    });
+    ctx.restore();
+    ctx.globalAlpha = 1;
+  }
+
+  function drawParticlesDust(tile) {
+    state.particles.forEach(function (p) {
+      if (!p.dust) return;
+      const alpha = clamp(p.life / p.maxLife, 0, 1) * 0.6;
+      const screen = worldToScreen(p.x, p.y);
+      ctx.globalAlpha = alpha;
+      ctx.fillStyle = p.color;
+      ctx.beginPath();
+      ctx.arc(screen.x, screen.y, Math.max(0.6, p.size * tile), 0, Math.PI * 2);
+      ctx.fill();
+    });
+    ctx.globalAlpha = 1;
+  }
+
+  function drawScene(time, shakeX, shakeY) {
+    const layout = state.maze;
+    if (!layout) return;
+    const tile = view.tile;
+    const seed = state.runSeed;
+    const preview = state.preview;
+
+    ctx.save();
+    ctx.translate(shakeX, shakeY);
+
+    // Deep background behind the letterboxed board.
+    ctx.fillStyle = "#060504";
+    ctx.fillRect(-30, -30, view.w + 60, view.h + 60);
+
+    const ambient = ctx.createRadialGradient(
+      view.w * 0.5,
+      view.h * 0.42,
+      0,
+      view.w * 0.5,
+      view.h * 0.42,
+      Math.max(view.w, view.h) * 0.7
+    );
+    ambient.addColorStop(0, "rgba(58, 43, 25, 0.16)");
+    ambient.addColorStop(1, "rgba(3, 3, 2, 0)");
+    ctx.fillStyle = ambient;
+    ctx.fillRect(0, 0, view.w, view.h);
+
+    // Only visible/remembered cells are painted. In menu preview mode the
+    // complete layout acts as a dim, living backdrop.
+    const minX = Math.max(0, Math.floor(-view.ox / tile) - 1);
+    const maxX = Math.min(layout.width - 1, Math.ceil((view.w - view.ox) / tile) + 1);
+    const minY = Math.max(0, Math.floor(-view.oy / tile) - 1);
+    const maxY = Math.min(layout.height - 1, Math.ceil((view.h - view.oy) / tile) + 1);
+
+    for (let y = minY; y <= maxY; y += 1) {
+      for (let x = minX; x <= maxX; x += 1) {
+        if (!preview && !state.seen[y][x]) continue;
+        const px = view.ox + x * tile;
+        const py = view.oy + y * tile;
+        if (layout.grid[y][x] === 1) {
+          drawWallTile(x, y, px, py, tile, layout, seed);
+        } else {
+          drawFloorTile(x, y, px, py, tile, layout, seed);
+          drawDecor(x, y, px, py, tile, seed);
+        }
+      }
+    }
+
+    // Start rune.
+    if (preview || state.seen[layout.start.y][layout.start.x]) {
+      const start = cellToScreen(layout.start.x, layout.start.y);
+      drawStartSigil(start.x, start.y, tile);
+    }
+
+    // Traps and the portal.
+    layout.traps.forEach(function (trap) {
+      if (!preview && !state.seen[trap.y][trap.x]) return;
+      const pos = cellToScreen(trap.x, trap.y);
+      drawTrap(pos.x, pos.y, tile, trap);
+    });
+
+    const exitPos = cellToScreen(layout.exit.x, layout.exit.y);
+    drawExit(exitPos.x, exitPos.y, tile, time, preview || state.seen[layout.exit.y][layout.exit.x]);
+
+    // Collectibles.
+    layout.gold.forEach(function (item) {
+      if (!preview && !state.seen[item.y][item.x]) return;
+      const pos = cellToScreen(item.x, item.y);
+      drawGold(pos.x, pos.y, tile, time, item);
+    });
+    layout.potions.forEach(function (item) {
+      if (!preview && !state.seen[item.y][item.x]) return;
+      const pos = cellToScreen(item.x, item.y);
+      drawPotion(pos.x, pos.y, tile, time, item);
+    });
+    layout.shards.forEach(function (item) {
+      if (!preview && !state.seen[item.y][item.x]) return;
+      const pos = cellToScreen(item.x, item.y);
+      drawShard(pos.x, pos.y, tile, time, item);
+    });
+
+    // Sconces have a physical bracket below the flames.
+    layout.torches.forEach(function (torch) {
+      if (!preview && !state.seen[torch.y][torch.x]) return;
+      const pos = cellToScreen(torch.x, torch.y);
+      drawTorchBase(torch, pos.x, pos.y, tile);
+    });
+
+    drawParticlesDust(tile);
+    drawPlayer(time);
+    ctx.restore();
+  }
+
+  function drawLighting(time, shakeX, shakeY) {
+    if (!lightCtx || !view.ready) return;
+    const tile = view.tile;
+    const layout = state.maze;
+    const dpr = view.dpr;
+    const w = view.w;
+    const h = view.h;
+
+    lightCtx.setTransform(1, 0, 0, 1, 0, 0);
+    lightCtx.clearRect(0, 0, lightCanvas.width, lightCanvas.height);
+    lightCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
+
+    const darkness = state.preview ? 0.54 : 0.76;
+    lightCtx.globalCompositeOperation = "source-over";
+    lightCtx.fillStyle = "rgba(3, 4, 5, " + darkness + ")";
+    lightCtx.fillRect(0, 0, w, h);
+    lightCtx.globalCompositeOperation = "destination-out";
+
+    function punch(x, y, radius, strength) {
+      if (radius <= 0) return;
+      const gradient = lightCtx.createRadialGradient(x, y, 0, x, y, radius);
+      gradient.addColorStop(0, "rgba(0, 0, 0, " + strength + ")");
+      gradient.addColorStop(0.38, "rgba(0, 0, 0, " + strength * 0.78 + ")");
+      gradient.addColorStop(0.72, "rgba(0, 0, 0, " + strength * 0.28 + ")");
+      gradient.addColorStop(1, "rgba(0, 0, 0, 0)");
+      lightCtx.fillStyle = gradient;
+      lightCtx.beginPath();
+      lightCtx.arc(x, y, radius, 0, Math.PI * 2);
+      lightCtx.fill();
+    }
+
+    const flicker = 0.92 + 0.055 * Math.sin(time * 6.1) + 0.025 * Math.sin(time * 13.7 + 1.2);
+    const playerScreen = worldToScreen(
+      state.player.renderX + 0.5,
+      state.player.renderY + 0.5
+    );
+    // A soft outer diffusion reveals remembered stonework beyond the hot core
+    // of the lantern without making every corridor equally bright.
+    punch(playerScreen.x + shakeX, playerScreen.y + shakeY, tile * 6.8 * flicker, 0.24);
+    punch(playerScreen.x + shakeX, playerScreen.y + shakeY, tile * 4.65 * flicker, 0.985);
+
+    layout.torches.forEach(function (torch) {
+      if (!state.preview && !state.seen[torch.y][torch.x]) return;
+      const pos = worldToScreen(torch.x + 0.5, torch.y + 0.53);
+      punch(
+        pos.x + shakeX,
+        pos.y + shakeY,
+        tile * (2.02 + 0.1 * Math.sin(time * 8 + torch.phase)),
+        0.66
+      );
+    });
+
+    if (state.shards < 3) {
+      layout.shards.forEach(function (item) {
+        if (item.collected) return;
+        if (!state.preview && !state.seen[item.y][item.x]) return;
+        const pos = worldToScreen(item.x + 0.5, item.y + 0.5);
+        punch(pos.x + shakeX, pos.y + shakeY, tile * 0.92, 0.4);
+      });
+    }
+
+    const exit = layout.exit;
+    if (state.exitOpen && (state.preview || state.seen[exit.y][exit.x])) {
+      const pos = worldToScreen(exit.x + 0.5, exit.y + 0.5);
+      punch(pos.x + shakeX, pos.y + shakeY, tile * (1.55 + 0.12 * Math.sin(time * 2.5)), 0.62);
+    }
+
+    lightCtx.globalCompositeOperation = "source-over";
+    ctx.setTransform(1, 0, 0, 1, 0, 0);
+    ctx.drawImage(lightCanvas, 0, 0, board.width, board.height);
+    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
+  }
+
+  function drawPostGlow(time, shakeX, shakeY) {
+    const tile = view.tile;
+    const layout = state.maze;
+
+    ctx.save();
+    ctx.globalCompositeOperation = "lighter";
+
+    // Warm pool around the explorer.
+    const playerPos = worldToScreen(state.player.renderX + 0.5, state.player.renderY + 0.5);
+    const playerGlow = ctx.createRadialGradient(
+      playerPos.x + shakeX,
+      playerPos.y + shakeY,
+      tile * 0.15,
+      playerPos.x + shakeX,
+      playerPos.y + shakeY,
+      tile * 1.55
+    );
+    playerGlow.addColorStop(0, "rgba(255, 193, 103, 0.2)");
+    playerGlow.addColorStop(0.45, "rgba(255, 163, 70, 0.075)");
+    playerGlow.addColorStop(1, "rgba(255, 147, 52, 0)");
+    ctx.fillStyle = playerGlow;
+    ctx.beginPath();
+    ctx.arc(playerPos.x + shakeX, playerPos.y + shakeY, tile * 1.95, 0, Math.PI * 2);
+    ctx.fill();
+
+    // Sconce flames and their bloom.
+    layout.torches.forEach(function (torch) {
+      if (!state.preview && !state.seen[torch.y][torch.x]) return;
+      const pos = cellToScreen(torch.x, torch.y);
+      const x = pos.x + shakeX;
+      const y = pos.y + shakeY;
+      const glow = ctx.createRadialGradient(
+        x + tile * 0.5,
+        y + tile * 0.46,
+        0,
+        x + tile * 0.5,
+        y + tile * 0.46,
+        tile * 0.75
+      );
+      glow.addColorStop(0, "rgba(255, 177, 82, 0.18)");
+      glow.addColorStop(0.45, "rgba(255, 136, 52, 0.055)");
+      glow.addColorStop(1, "rgba(255, 116, 34, 0)");
+      ctx.fillStyle = glow;
+      ctx.beginPath();
+      ctx.arc(x + tile * 0.5, y + tile * 0.46, tile * 0.75, 0, Math.PI * 2);
+      ctx.fill();
+      drawTorchFlame(torch, x, y, tile, time);
+    });
+
+    if (state.exitOpen) {
+      const exit = layout.exit;
+      if (state.preview || state.seen[exit.y][exit.x]) {
+        const pos = cellToScreen(exit.x, exit.y);
+        const x = pos.x + tile * 0.5 + shakeX;
+        const y = pos.y + tile * 0.5 + shakeY;
+        const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.9);
+        glow.addColorStop(0, "rgba(95, 230, 206, 0.16)");
+        glow.addColorStop(1, "rgba(95, 230, 206, 0)");
+        ctx.fillStyle = glow;
+        ctx.beginPath();
+        ctx.arc(x, y, tile * 0.9, 0, Math.PI * 2);
+        ctx.fill();
+      }
+    }
+
+    // Lantern pinprick.
+    const side = state.player.facing === "left" ? -1 : 1;
+    const lantern = {
+      x: playerPos.x + side * tile * 0.22 + shakeX,
+      y: playerPos.y + tile * 0.02 + shakeY
+    };
+    const lanternGlow = ctx.createRadialGradient(lantern.x, lantern.y, 0, lantern.x, lantern.y, tile * 0.24);
+    lanternGlow.addColorStop(0, "rgba(255, 219, 137, 0.34)");
+    lanternGlow.addColorStop(1, "rgba(255, 165, 70, 0)");
+    ctx.fillStyle = lanternGlow;
+    ctx.beginPath();
+    ctx.arc(lantern.x, lantern.y, tile * 0.24, 0, Math.PI * 2);
+    ctx.fill();
+
+    // Uncollected shards glow faintly through the lantern light.
+    layout.shards.forEach(function (item) {
+      if (item.collected) return;
+      if (!state.preview && !state.seen[item.y][item.x]) return;
+      const pos = cellToScreen(item.x, item.y);
+      const x = pos.x + tile * 0.5 + shakeX;
+      const y = pos.y + tile * 0.5 + shakeY;
+      const pulse = 0.7 + 0.3 * Math.sin(time * 2.6 + item.id);
+      const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.32);
+      glow.addColorStop(0, "rgba(249, 199, 105, " + 0.13 * pulse + ")");
+      glow.addColorStop(1, "rgba(249, 199, 105, 0)");
+      ctx.fillStyle = glow;
+      ctx.beginPath();
+      ctx.arc(x, y, tile * 0.32, 0, Math.PI * 2);
+      ctx.fill();
+    });
+
+    ctx.restore();
+  }
+
+  function drawGhostArchitecture(shakeX, shakeY) {
+    if (state.preview || !state.maze) return;
+    const layout = state.maze;
+    const tile = view.tile;
+    const minX = Math.max(0, Math.floor(-view.ox / tile) - 1);
+    const maxX = Math.min(layout.width - 1, Math.ceil((view.w - view.ox) / tile) + 1);
+    const minY = Math.max(0, Math.floor(-view.oy / tile) - 1);
+    const maxY = Math.min(layout.height - 1, Math.ceil((view.h - view.oy) / tile) + 1);
+
+    const player = state.player;
+    ctx.save();
+    ctx.translate(shakeX, shakeY);
+    for (let y = minY; y <= maxY; y += 1) {
+      for (let x = minX; x <= maxX; x += 1) {
+        if (state.seen[y][x]) continue;
+        if (layout.grid[y][x] === 1) continue;
+        const distance = Math.hypot(x - player.x, y - player.y);
+        const fade = clamp(1 - (distance - 6.5) / 13.5, 0.1, 1);
+        const px = view.ox + x * tile;
+        const py = view.oy + y * tile;
+
+        // Unexplored corridors are not lit rooms; they are a memory of the
+        // floor plan, a thread of warm stone that fades into the dark.
+        ctx.globalAlpha = fade;
+        ctx.fillStyle = "rgba(62, 51, 36, 0.34)";
+        ctx.fillRect(px + 1, py + 1, tile - 2, tile - 2);
+        ctx.globalAlpha = fade * 0.62;
+        ctx.strokeStyle = "rgba(153, 122, 79, 0.13)";
+        ctx.lineWidth = 1;
+        ctx.strokeRect(px + 1.5, py + 1.5, tile - 3, tile - 3);
+        if (tile > 30 && hash2(x, y, 311) > 0.72) {
+          ctx.globalAlpha = fade * 0.48;
+          ctx.strokeStyle = "rgba(0, 0, 0, 0.4)";
+          ctx.beginPath();
+          ctx.moveTo(px + tile * 0.28, py + tile * 0.34);
+          ctx.lineTo(px + tile * 0.48, py + tile * 0.54);
+          ctx.stroke();
+        }
+      }
+    }
+    ctx.globalAlpha = 1;
+    ctx.restore();
+  }
+
+  function drawVignette() {
+    const w = view.w;
+    const h = view.h;
+    const radius = Math.max(w, h) * 0.72;
+    const inner = Math.min(w, h) * 0.18;
+    const gradient = ctx.createRadialGradient(w / 2, h / 2, inner, w / 2, h / 2, radius);
+    gradient.addColorStop(0, "rgba(0, 0, 0, 0)");
+    gradient.addColorStop(0.58, "rgba(0, 0, 0, 0.12)");
+    gradient.addColorStop(1, "rgba(0, 0, 0, 0.68)");
+    ctx.fillStyle = gradient;
+    ctx.fillRect(0, 0, w, h);
+
+    if (state.flash > 0) {
+      ctx.fillStyle = "rgba(146, 35, 22, " + state.flash * 0.24 + ")";
+      ctx.fillRect(0, 0, w, h);
+    }
+
+    if (state.shake > 0.15) {
+      ctx.fillStyle = "rgba(0, 0, 0, " + state.shake * 0.012 + ")";
+      ctx.fillRect(0, 0, w, h);
+    }
+  }
+
+  function renderFrame(time) {
+    if (!view.ready) return;
+    const dpr = view.dpr;
+    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
+    ctx.clearRect(0, 0, view.w, view.h);
+
+    const shakeX = Math.sin(time * 91) * state.shake * 0.35;
+    const shakeY = Math.cos(time * 77) * state.shake * 0.3;
+
+    drawScene(time, shakeX, shakeY);
+    drawLighting(time, shakeX, shakeY);
+    drawGhostArchitecture(shakeX, shakeY);
+    drawPostGlow(time, shakeX, shakeY);
+    drawDust(view.tile, time);
+    drawParticles(view.tile);
+    drawVignette();
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Minimap                                                            */
+  /* ------------------------------------------------------------------ */
+
+  function drawMinimap(time) {
+    if (!mctx || !mapView.ready || !state.maze) return;
+    const dpr = mapView.dpr;
+    const w = mapView.w;
+    const h = mapView.h;
+    const layout = state.maze;
+    mctx.setTransform(dpr, 0, 0, dpr, 0, 0);
+    mctx.clearRect(0, 0, w, h);
+
+    mctx.fillStyle = "#080705";
+    mctx.fillRect(0, 0, w, h);
+
+    const pad = 8;
+    const cell = Math.min((w - pad * 2) / layout.width, (h - pad * 2) / layout.height);
+    const ox = (w - layout.width * cell) / 2;
+    const oy = (h - layout.height * cell) / 2;
+
+    const glow = mctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, Math.max(w, h) * 0.58);
+    glow.addColorStop(0, "rgba(95, 76, 49, 0.09)");
+    glow.addColorStop(1, "rgba(8, 7, 5, 0)");
+    mctx.fillStyle = glow;
+    mctx.fillRect(0, 0, w, h);
+
+    for (let y = 0; y < layout.height; y += 1) {
+      for (let x = 0; x < layout.width; x += 1) {
+        if (!state.seen[y][x]) continue;
+        const px = ox + x * cell;
+        const py = oy + y * cell;
+        if (layout.grid[y][x] === 1) {
+          mctx.fillStyle = "rgba(77, 65, 47, 0.52)";
+          mctx.fillRect(px + 0.2, py + 0.2, Math.max(0.6, cell - 0.4), Math.max(0.6, cell - 0.4));
+        } else {
+          mctx.fillStyle = "rgba(134, 111, 77, 0.64)";
+          mctx.fillRect(px + 0.35, py + 0.35, Math.max(0.7, cell - 0.7), Math.max(0.7, cell - 0.7));
+        }
+      }
+    }
+
+    // Start point.
+    if (state.seen[layout.start.y][layout.start.x]) {
+      const sx = ox + (layout.start.x + 0.5) * cell;
+      const sy = oy + (layout.start.y + 0.5) * cell;
+      mctx.strokeStyle = "rgba(210, 174, 117, 0.45)";
+      mctx.lineWidth = 1;
+      mctx.beginPath();
+      mctx.arc(sx, sy, Math.max(1.2, cell * 0.24), 0, Math.PI * 2);
+      mctx.stroke();
+    }
+
+    layout.shards.forEach(function (item) {
+      if (item.collected || !state.seen[item.y][item.x]) return;
+      const x = ox + (item.x + 0.5) * cell;
+      const y = oy + (item.y + 0.5) * cell;
+      mctx.save();
+      mctx.translate(x, y);
+      mctx.rotate(Math.PI / 4);
+      mctx.fillStyle = "#e5b76d";
+      mctx.shadowColor = "rgba(229, 183, 109, 0.7)";
+      mctx.shadowBlur = 5;
+      const size = Math.max(1.3, cell * 0.24);
+      mctx.fillRect(-size, -size, size * 2, size * 2);
+      mctx.restore();
+    });
+
+    const exit = layout.exit;
+    if (state.seen[exit.y][exit.x]) {
+      const x = ox + (exit.x + 0.5) * cell;
+      const y = oy + (exit.y + 0.5) * cell;
+      mctx.strokeStyle = state.exitOpen ? "#6ad5be" : "rgba(137, 117, 84, 0.65)";
+      mctx.lineWidth = state.exitOpen ? 1.4 : 1;
+      mctx.beginPath();
+      mctx.arc(x, y, Math.max(1.7, cell * 0.3), 0, Math.PI * 2);
+      mctx.stroke();
+      if (state.exitOpen) {
+        mctx.fillStyle = "rgba(105, 220, 195, 0.45)";
+        mctx.beginPath();
+        mctx.arc(x, y, Math.max(0.8, cell * 0.12), 0, Math.PI * 2);
+        mctx.fill();
+      }
+    }
+
+    const px = ox + (state.player.renderX + 0.5) * cell;
+    const py = oy + (state.player.renderY + 0.5) * cell;
+    const pulse = 0.5 + 0.5 * Math.sin(time * 3.2);
+    mctx.strokeStyle = "rgba(242, 213, 160, " + (0.16 + pulse * 0.2) + ")";
+    mctx.lineWidth = 1;
+    mctx.beginPath();
+    mctx.arc(px, py, Math.max(2.2, cell * (0.36 + pulse * 0.12)), 0, Math.PI * 2);
+    mctx.stroke();
+    mctx.fillStyle = "#f2d398";
+    mctx.shadowColor = "rgba(242, 211, 152, 0.9)";
+    mctx.shadowBlur = 7;
+    mctx.beginPath();
+    mctx.arc(px, py, Math.max(1.4, cell * 0.2), 0, Math.PI * 2);
+    mctx.fill();
+    mctx.shadowBlur = 0;
+    state.mapDirty = false;
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Update loop                                                        */
+  /* ------------------------------------------------------------------ */
+
+  function update(dt) {
+    state.clock += dt;
+    const now = performance.now() / 1000;
+
+    if (state.phase === "playing") {
+      state.elapsed += dt;
+      state.lastHudTick += dt;
+      const direction = activeDirection();
+      if (direction && now >= state.nextMoveAt) {
+        tryMove(direction);
+        state.nextMoveAt = now + 0.118;
+      }
+      if (state.lastHudTick > 0.22) {
+        state.lastHudTick = 0;
+        updateTimeHud();
+      }
+    }
+
+    if (state.player) {
+      const player = state.player;
+      if (state.phase !== "paused" && state.phase !== "help" && state.phase !== "gameover") {
+        const ease = 1 - Math.exp(-22 * dt);
+        player.renderX += (player.x - player.renderX) * ease;
+        player.renderY += (player.y - player.renderY) * ease;
+        if (Math.abs(player.x - player.renderX) < 0.004) player.renderX = player.x;
+        if (Math.abs(player.y - player.renderY) < 0.004) player.renderY = player.y;
+        if (player.bump > 0) player.bump = Math.max(0, player.bump - dt);
+      }
+    }
+
+    if (
+      state.phase === "playing" ||
+      state.phase === "transition" ||
+      state.phase === "menu" ||
+      state.phase === "dying"
+    ) {
+      updateParticles(dt);
+      if (state.phase === "playing") emitPortalParticles(dt);
+    }
+
+    state.shake *= Math.exp(-7.5 * dt);
+    if (state.shake < 0.02) state.shake = 0;
+    state.flash = Math.max(0, state.flash - dt * 2.8);
+
+    if (state.phase === "playing" && state.maze) {
+      computeLayout();
+    }
+  }
+
+  function frame(nowMs) {
+    const now = nowMs / 1000;
+    if (!state.lastFrame) state.lastFrame = now;
+    let dt = now - state.lastFrame;
+    state.lastFrame = now;
+    dt = Math.min(0.06, Math.max(0, dt));
+
+    update(dt);
+    renderFrame(now);
+    if (now - state.lastMapDraw > 0.085 || state.mapDirty) {
+      state.lastMapDraw = now;
+      drawMinimap(now);
+    }
+    window.requestAnimationFrame(frame);
+  }
+
+  /* ------------------------------------------------------------------ */
+  /* Boot                                                               */
+  /* ------------------------------------------------------------------ */
+
+  function installDebugApi() {
+    if (!new URLSearchParams(window.location.search).has("debug")) return;
+    window.__dungeon = {
+      snapshot: function () {
+        return {
+          phase: state.phase,
+          floor: state.floor,
+          health: state.health,
+          score: state.score,
+          shards: state.shards,
+          totalShards: state.totalShards,
+          moves: state.moves,
+          elapsed: state.elapsed,
+          exitOpen: state.exitOpen,
+          player: { x: state.player.x, y: state.player.y },
+          shardPositions: state.maze
+            ? state.maze.shards.map(function (s) { return { x: s.x, y: s.y, collected: s.collected }; })
+            : [],
+          traps: state.maze
+            ? state.maze.traps.map(function (t) { return { x: t.x, y: t.y, spent: t.spent }; })
+            : [],
+          exit: state.maze ? { x: state.maze.exit.x, y: state.maze.exit.y } : null,
+          best: best
+        };
+      },
+      isFloor: function (x, y) {
+        return Boolean(
+          state.maze &&
+            state.maze.grid[y] !== undefined &&
+            state.maze.grid[y][x] === 0
+        );
+      },
+      teleport: function (x, y) {
+        if (state.phase !== "playing" || !state.maze) return false;
+        if (state.maze.grid[y] === undefined || state.maze.grid[y][x] !== 0) return false;
+        state.player.x = x;
+        state.player.y = y;
+        state.player.renderX = x;
+        state.player.renderY = y;
+        state.moves += 1;
+        revealAround();
+        resolveCell(x, y);
+        updateHUD(true);
+        return true;
+      }
+    };
+  }
+
+  function setupEnvironment() {
+    buildVitals();
+    setupInput();
+    setupOverlay();
+    updateBestUI();
+    updateSoundUI();
+    buildDust();
+
+    if (MOBILE_QUERY.addEventListener) {
+      MOBILE_QUERY.addEventListener("change", resizeCanvas);
+    } else if (MOBILE_QUERY.addListener) {
+      MOBILE_QUERY.addListener(resizeCanvas);
+    }
+
+    if ("ResizeObserver" in window) {
+      const observer = new ResizeObserver(function () {
+        resizeCanvas();
+      });
+      observer.observe(ui.boardFrame);
+      if (minimap) observer.observe(minimap.parentElement);
+    }
+    window.addEventListener("resize", resizeCanvas);
+    window.addEventListener("orientationchange", function () {
+      window.setTimeout(resizeCanvas, 120);
+    });
+    if (document.fonts && document.fonts.ready) {
+      document.fonts.ready.then(function () {
+        resizeCanvas();
+      });
+    }
+
+    resizeCanvas();
+    initMenuScene();
+    installDebugApi();
+    window.requestAnimationFrame(frame);
+  }
+
+  setupEnvironment();
+})();

```

**js/maze.js** · +435/-0

```diff
--- /dev/null
+++ b/js/maze.js
@@ -0,0 +1,435 @@
+/*
+ * Dungeon Explorer — procedural maze generation.
+ * Pure, dependency-free logic shared by the game and the Node test suite.
+ */
+(function (root, factory) {
+  const api = factory();
+  if (typeof module === "object" && module.exports) module.exports = api;
+  if (root) root.DungeonMaze = api;
+})(typeof globalThis !== "undefined" ? globalThis : this, function () {
+  "use strict";
+
+  const LEVELS = [
+    {
+      numeral: "I",
+      name: "灰烬前厅",
+      nameEn: "THE ASHEN ANTECHAMBER",
+      width: 19,
+      height: 13,
+      braid: 0.24,
+      rooms: 1,
+      gold: 12,
+      traps: 5,
+      potions: 1,
+      torches: 7
+    },
+    {
+      numeral: "II",
+      name: "泣泪长廊",
+      nameEn: "THE WEEPING GALLERY",
+      width: 21,
+      height: 15,
+      braid: 0.34,
+      rooms: 1,
+      gold: 15,
+      traps: 8,
+      potions: 1,
+      torches: 8
+    },
+    {
+      numeral: "III",
+      name: "余烬宝库",
+      nameEn: "THE EMBER VAULT",
+      width: 23,
+      height: 17,
+      braid: 0.42,
+      rooms: 2,
+      gold: 19,
+      traps: 12,
+      potions: 2,
+      torches: 9
+    }
+  ];
+
+  const CARDINALS = [
+    [0, -1],
+    [1, 0],
+    [0, 1],
+    [-1, 0]
+  ];
+
+  function makeRng(seed) {
+    let a = seed >>> 0;
+    return function random() {
+      a |= 0;
+      a = (a + 0x6d2b79f5) | 0;
+      let t = Math.imul(a ^ (a >>> 15), 1 | a);
+      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
+      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
+    };
+  }
+
+  function shuffle(list, rng) {
+    const out = list.slice();
+    for (let i = out.length - 1; i > 0; i -= 1) {
+      const j = Math.floor(rng() * (i + 1));
+      [out[i], out[j]] = [out[j], out[i]];
+    }
+    return out;
+  }
+
+  function shuffleInPlace(list, rng) {
+    for (let i = list.length - 1; i > 0; i -= 1) {
+      const j = Math.floor(rng() * (i + 1));
+      [list[i], list[j]] = [list[j], list[i]];
+    }
+    return list;
+  }
+
+  function makeGrid(width, height, value) {
+    return Array.from({ length: height }, function () {
+      return Array(width).fill(value);
+    });
+  }
+
+  function inBounds(grid, x, y) {
+    return y >= 0 && y < grid.length && x >= 0 && x < grid[0].length;
+  }
+
+  function isFloor(grid, x, y) {
+    return inBounds(grid, x, y) && grid[y][x] === 0;
+  }
+
+  /**
+   * Recursive backtracker, then a handful of small chambers and extra loops.
+   * Odd grid coordinates are cells; even coordinates are walls between them.
+   */
+  function carveMaze(width, height, rng, braidChance, roomCount) {
+    const grid = makeGrid(width, height, 1);
+    const stack = [{ x: 1, y: 1 }];
+    grid[1][1] = 0;
+
+    while (stack.length) {
+      const current = stack[stack.length - 1];
+      const options = shuffle(CARDINALS, rng).filter(function (dir) {
+        const nx = current.x + dir[0] * 2;
+        const ny = current.y + dir[1] * 2;
+        return nx > 0 && nx < width - 1 && ny > 0 && ny < height - 1 && grid[ny][nx] === 1;
+      });
+
+      if (!options.length) {
+        stack.pop();
+        continue;
+      }
+
+      const dir = options[0];
+      const nx = current.x + dir[0] * 2;
+      const ny = current.y + dir[1] * 2;
+      grid[current.y + dir[1]][current.x + dir[0]] = 0;
+      grid[ny][nx] = 0;
+      stack.push({ x: nx, y: ny });
+    }
+
+    // A few open chambers break up the uniform corridor rhythm.
+    for (let r = 0; r < roomCount; r += 1) {
+      const roomW = rng() > 0.55 ? 5 : 3;
+      const roomH = rng() > 0.62 ? 5 : 3;
+      const cx = 3 + 2 * Math.floor(rng() * Math.floor((width - 7) / 2));
+      const cy = 3 + 2 * Math.floor(rng() * Math.floor((height - 7) / 2));
+      for (let y = cy - Math.floor(roomH / 2); y <= cy + Math.floor(roomH / 2); y += 1) {
+        for (let x = cx - Math.floor(roomW / 2); x <= cx + Math.floor(roomW / 2); x += 1) {
+          if (x > 0 && x < width - 1 && y > 0 && y < height - 1) grid[y][x] = 0;
+        }
+      }
+    }
+
+    // Braid a portion of the dead ends, producing risky loops instead of
+    // a single long perfect-maze path.
+    if (braidChance > 0) {
+      const deadEnds = [];
+      for (let y = 1; y < height - 1; y += 1) {
+        for (let x = 1; x < width - 1; x += 1) {
+          if (grid[y][x] !== 0) continue;
+          let openings = 0;
+          for (const dir of CARDINALS) {
+            if (grid[y + dir[1]][x + dir[0]] === 0) openings += 1;
+          }
+          if (openings === 1) deadEnds.push({ x: x, y: y });
+        }
+      }
+
+      for (const cell of shuffleInPlace(deadEnds, rng)) {
+        if (rng() > braidChance) continue;
+        const walls = shuffle(
+          CARDINALS.filter(function (dir) {
+            const wx = cell.x + dir[0];
+            const wy = cell.y + dir[1];
+            const bx = cell.x + dir[0] * 2;
+            const by = cell.y + dir[1] * 2;
+            return (
+              wx > 0 &&
+              wx < width - 1 &&
+              wy > 0 &&
+              wy < height - 1 &&
+              grid[wy][wx] === 1 &&
+              bx > 0 &&
+              bx < width - 1 &&
+              by > 0 &&
+              by < height - 1 &&
+              grid[by][bx] === 0
+            );
+          }),
+          rng
+        );
+        if (walls.length) {
+          const dir = walls[0];
+          grid[cell.y + dir[1]][cell.x + dir[0]] = 0;
+        }
+      }
+    }
+
+    return grid;
+  }
+
+  function computeDistances(grid, start) {
+    const dist = makeGrid(grid[0].length, grid.length, -1);
+    const queue = [{ x: start.x, y: start.y }];
+    dist[start.y][start.x] = 0;
+    for (let i = 0; i < queue.length; i += 1) {
+      const cell = queue[i];
+      for (const dir of CARDINALS) {
+        const nx = cell.x + dir[0];
+        const ny = cell.y + dir[1];
+        if (isFloor(grid, nx, ny) && dist[ny][nx] === -1) {
+          dist[ny][nx] = dist[cell.y][cell.x] + 1;
+          queue.push({ x: nx, y: ny });
+        }
+      }
+    }
+    return dist;
+  }
+
+  function collectFloors(grid, start, exit) {
+    const cells = [];
+    for (let y = 1; y < grid.length - 1; y += 1) {
+      for (let x = 1; x < grid[0].length - 1; x += 1) {
+        if (grid[y][x] !== 0) continue;
+        if (x === start.x && y === start.y) continue;
+        if (x === exit.x && y === exit.y) continue;
+        cells.push({ x: x, y: y });
+      }
+    }
+    return cells;
+  }
+
+  function keyOf(x, y) {
+    return x + "," + y;
+  }
+
+  function selectSpaced(pool, count, minSpacing, blocked, rng) {
+    const shuffled = shuffle(pool, rng);
+    const chosen = [];
+    for (const cell of shuffled) {
+      if (blocked.has(keyOf(cell.x, cell.y))) continue;
+      let spaced = true;
+      for (const other of chosen) {
+        if (Math.abs(other.x - cell.x) + Math.abs(other.y - cell.y) < minSpacing) {
+          spaced = false;
+          break;
+        }
+      }
+      if (!spaced) continue;
+      chosen.push(cell);
+      blocked.add(keyOf(cell.x, cell.y));
+      if (chosen.length === count) return chosen;
+    }
+    // Small mazes may not support the requested spacing. Relax it rather
+    // than leaving the level without treasure.
+    for (const cell of shuffled) {
+      if (blocked.has(keyOf(cell.x, cell.y))) continue;
+      chosen.push(cell);
+      blocked.add(keyOf(cell.x, cell.y));
+      if (chosen.length === count) break;
+    }
+    return chosen;
+  }
+
+  function selectTraps(pool, count, blocked, rng, start) {
+    const origin = start || { x: 1, y: 1 };
+    const shuffled = shuffle(
+      pool.filter(function (cell) {
+        return Math.abs(cell.x - origin.x) + Math.abs(cell.y - origin.y) >= 4;
+      }),
+      rng
+    );
+    const chosen = [];
+    for (const cell of shuffled) {
+      if (blocked.has(keyOf(cell.x, cell.y))) continue;
+      if (chosen.some(function (t) { return Math.abs(t.x - cell.x) + Math.abs(t.y - cell.y) < 2; })) continue;
+      chosen.push({ x: cell.x, y: cell.y, spent: false });
+      blocked.add(keyOf(cell.x, cell.y));
+      if (chosen.length === count) break;
+    }
+    return chosen;
+  }
+
+  function selectTorches(grid, count, rng, start) {
+    const origin = start || { x: 1, y: 1 };
+    const candidates = [];
+    for (let y = 1; y < grid.length - 1; y += 1) {
+      for (let x = 1; x < grid[0].length - 1; x += 1) {
+        if (grid[y][x] !== 1) continue;
+        let touchesFloor = false;
+        let sides = 0;
+        for (const dir of CARDINALS) {
+          if (isFloor(grid, x + dir[0], y + dir[1])) {
+            touchesFloor = true;
+            sides += 1;
+          }
+        }
+        if (touchesFloor) candidates.push({ x: x, y: y, sides: sides });
+      }
+    }
+
+    // Favor wall pieces with floor on more than one side: they read clearly
+    // as sconces rather than disappearing into a long wall.
+    const favored = candidates.filter(function (c) { return c.sides >= 2; });
+    const pool = favored.length >= count ? favored : candidates;
+    const ordered = shuffle(pool, rng);
+    const picked = [];
+    for (const candidate of ordered) {
+      if (
+        picked.some(function (other) {
+          return Math.abs(other.x - candidate.x) + Math.abs(other.y - candidate.y) < 3;
+        })
+      ) {
+        continue;
+      }
+      picked.push(candidate);
+      if (picked.length === count) break;
+    }
+    if (picked.length < count) {
+      for (const candidate of ordered) {
+        if (picked.includes(candidate)) continue;
+        picked.push(candidate);
+        if (picked.length === count) break;
+      }
+    }
+    const torches = picked.map(function (c, i) {
+      return { x: c.x, y: c.y, phase: rng() * Math.PI * 2, index: i };
+    });
+
+    // The entrance always gets a nearby light. It establishes the visual
+    // language immediately instead of leaving the player in a black corner.
+    if (!torches.some(function (t) { return Math.abs(t.x - origin.x) + Math.abs(t.y - origin.y) <= 5; })) {
+      let nearest = null;
+      let nearestDistance = Infinity;
+      candidates.forEach(function (candidate) {
+        const distance = Math.abs(candidate.x - origin.x) + Math.abs(candidate.y - origin.y);
+        if (distance < nearestDistance) {
+          nearestDistance = distance;
+          nearest = candidate;
+        }
+      });
+      if (nearest) {
+        torches.push({
+          x: nearest.x,
+          y: nearest.y,
+          phase: rng() * Math.PI * 2,
+          index: torches.length
+        });
+      }
+    }
+    return torches;
+  }
+
+  function generate(seed, floorIndex) {
+    const index = Math.max(0, Math.min(LEVELS.length - 1, (floorIndex || 1) - 1));
+    const config = LEVELS[index];
+    const numericSeed = Number(seed) >>> 0;
+    const rng = makeRng((numericSeed ^ Math.imul(index + 1, 0x9e3779b1)) >>> 0);
+    const width = config.width;
+    const height = config.height;
+    const grid = carveMaze(width, height, rng, config.braid, config.rooms);
+
+    // Open a five-by-three entrance hall around the first cell. It gives the
+    // lantern somewhere to breathe and makes the opening view feel like a
+    // place rather than a single corridor slot.
+    for (let y = 1; y <= 3; y += 1) {
+      for (let x = 1; x <= 5; x += 1) {
+        if (x > 0 && x < width - 1 && y > 0 && y < height - 1) grid[y][x] = 0;
+      }
+    }
+
+    const start = { x: 3, y: 2 };
+    const distances = computeDistances(grid, start);
+    let exit = { x: 1, y: 1 };
+    let maxDistance = 0;
+    for (let y = 1; y < height - 1; y += 1) {
+      for (let x = 1; x < width - 1; x += 1) {
+        if (distances[y][x] > maxDistance) {
+          maxDistance = distances[y][x];
+          exit = { x: x, y: y };
+        }
+      }
+    }
+
+    const openCells = collectFloors(grid, start, exit);
+    const blocked = new Set([keyOf(start.x, start.y), keyOf(exit.x, exit.y)]);
+
+    const shardPool = openCells.filter(function (cell) {
+      return distances[cell.y][cell.x] >= Math.max(3, Math.floor(maxDistance * 0.25));
+    });
+    const spacing = Math.max(4, Math.floor(Math.min(width, height) / 4));
+    const shards = selectSpaced(shardPool, 3, spacing, blocked, rng).map(function (cell, i) {
+      return { x: cell.x, y: cell.y, id: i, collected: false };
+    });
+
+    const potions = selectSpaced(openCells, config.potions, 3, blocked, rng).map(function (cell) {
+      return { x: cell.x, y: cell.y, collected: false };
+    });
+
+    const gold = selectSpaced(openCells, config.gold, 1, blocked, rng).map(function (cell) {
+      return { x: cell.x, y: cell.y, collected: false };
+    });
+
+    const traps = selectTraps(openCells, config.traps, blocked, rng, start);
+    const torches = selectTorches(grid, config.torches + (index === 2 ? 1 : 0), rng, start);
+
+    let floorCount = 0;
+    for (let y = 0; y < height; y += 1) {
+      for (let x = 0; x < width; x += 1) {
+        if (grid[y][x] === 0) floorCount += 1;
+      }
+    }
+
+    return {
+      width: width,
+      height: height,
+      grid: grid,
+      start: start,
+      exit: { x: exit.x, y: exit.y },
+      shards: shards,
+      gold: gold,
+      potions: potions,
+      traps: traps,
+      torches: torches,
+      distances: distances,
+      maxDistance: maxDistance,
+      floorCount: floorCount,
+      index: index,
+      numeral: config.numeral,
+      name: config.name,
+      nameEn: config.nameEn,
+      seed: numericSeed
+    };
+  }
+
+  return {
+    generate: generate,
+    LEVELS: LEVELS,
+    makeRng: makeRng,
+    computeDistances: computeDistances,
+    isFloor: isFloor
+  };
+});

```

**package.json** · +17/-0

```diff
--- /dev/null
+++ b/package.json
@@ -0,0 +1,17 @@
+{
+  "name": "dungeon-explorer",
+  "version": "1.0.0",
+  "private": true,
+  "description": "Dungeon Explorer — a procedural, torchlit maze treasure hunt.",
+  "scripts": {
+    "start": "node server.js",
+    "test": "node --test tests/maze.test.js"
+  },
+  "keywords": [
+    "game",
+    "canvas",
+    "maze",
+    "dungeon"
+  ],
+  "license": "MIT"
+}

```

**server.js** · +67/-0

```diff
--- /dev/null
+++ b/server.js
@@ -0,0 +1,67 @@
+"use strict";
+
+const http = require("node:http");
+const fs = require("node:fs");
+const path = require("node:path");
+
+const root = __dirname;
+const port = Number(process.env.PORT) || 4173;
+const host = process.env.HOST || "127.0.0.1";
+
+const MIME = {
+  ".html": "text/html; charset=utf-8",
+  ".css": "text/css; charset=utf-8",
+  ".js": "text/javascript; charset=utf-8",
+  ".json": "application/json; charset=utf-8",
+  ".woff2": "font/woff2",
+  ".txt": "text/plain; charset=utf-8",
+  ".svg": "image/svg+xml",
+  ".png": "image/png",
+  ".ico": "image/x-icon"
+};
+
+const server = http.createServer(function (request, response) {
+  let pathname;
+  try {
+    pathname = decodeURIComponent(new URL(request.url, "http://localhost").pathname);
+  } catch (error) {
+    response.writeHead(400, { "Content-Type": "text/plain; charset=utf-8" });
+    response.end("Bad request");
+    return;
+  }
+
+  const relative = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
+  const filePath = path.resolve(root, relative);
+
+  // Never serve anything outside this project directory.
+  if (filePath !== root && !filePath.startsWith(root + path.sep)) {
+    response.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
+    response.end("Forbidden");
+    return;
+  }
+
+  fs.stat(filePath, function (statError, stats) {
+    if (statError || !stats.isFile()) {
+      response.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
+      response.end("Not found");
+      return;
+    }
+
+    const ext = path.extname(filePath).toLowerCase();
+    response.writeHead(200, {
+      "Content-Type": MIME[ext] || "application/octet-stream",
+      "Content-Length": stats.size,
+      "Cache-Control": "no-cache",
+      "X-Content-Type-Options": "nosniff"
+    });
+    const stream = fs.createReadStream(filePath);
+    stream.on("error", function () {
+      response.destroy();
+    });
+    stream.pipe(response);
+  });
+});
+
+server.listen(port, host, function () {
+  console.log("Dungeon Explorer is running at http://" + host + ":" + port);
+});

```

**tests/maze.test.js** · +166/-0

```diff
--- /dev/null
+++ b/tests/maze.test.js
@@ -0,0 +1,166 @@
+"use strict";
+
+const test = require("node:test");
+const assert = require("node:assert/strict");
+const maze = require("../js/maze.js");
+
+function key(x, y) {
+  return x + "," + y;
+}
+
+function floorSet(layout) {
+  const cells = new Set();
+  for (let y = 0; y < layout.height; y += 1) {
+    for (let x = 0; x < layout.width; x += 1) {
+      if (layout.grid[y][x] === 0) cells.add(key(x, y));
+    }
+  }
+  return cells;
+}
+
+test("generates all three levels with the configured dimensions", function () {
+  maze.LEVELS.forEach(function (config, i) {
+    const layout = maze.generate(123456, i + 1);
+    assert.equal(layout.width, config.width);
+    assert.equal(layout.height, config.height);
+    assert.equal(layout.numeral, config.numeral);
+    assert.ok(layout.name.length > 0);
+  });
+});
+
+test("outer walls are never carved open", function () {
+  for (let seed = 1; seed <= 40; seed += 1) {
+    for (let floor = 1; floor <= 3; floor += 1) {
+      const layout = maze.generate(seed * 997, floor);
+      for (let x = 0; x < layout.width; x += 1) {
+        assert.equal(layout.grid[0][x], 1);
+        assert.equal(layout.grid[layout.height - 1][x], 1);
+      }
+      for (let y = 0; y < layout.height; y += 1) {
+        assert.equal(layout.grid[y][0], 1);
+        assert.equal(layout.grid[y][layout.width - 1], 1);
+      }
+    }
+  }
+});
+
+test("every floor tile is reachable from the start", function () {
+  for (let seed = 1; seed <= 30; seed += 1) {
+    for (let floor = 1; floor <= 3; floor += 1) {
+      const layout = maze.generate(seed * 4242 + floor, floor);
+      const dist = maze.computeDistances(layout.grid, layout.start);
+      for (const cell of floorSet(layout)) {
+        const [x, y] = cell.split(",").map(Number);
+        assert.notEqual(dist[y][x], -1, "unreachable floor at " + cell);
+      }
+    }
+  }
+});
+
+test("collectibles, traps and the exit never overlap", function () {
+  for (let seed = 1; seed <= 30; seed += 1) {
+    for (let floor = 1; floor <= 3; floor += 1) {
+      const layout = maze.generate(seed * 77 + 5, floor);
+      assert.equal(layout.shards.length, 3);
+      const occupied = new Set();
+      const groups = [
+        [layout.exit],
+        layout.shards,
+        layout.gold,
+        layout.potions,
+        layout.traps
+      ];
+      groups.flat().forEach(function (item) {
+        const k = key(item.x, item.y);
+        assert.equal(occupied.has(k), false, "overlapping item at " + k);
+        occupied.add(k);
+      });
+      assert.equal(occupied.has(key(layout.start.x, layout.start.y)), false);
+    }
+  }
+});
+
+test("all interactive tiles are walkable, in bounds and reachable", function () {
+  for (let seed = 1; seed <= 20; seed += 1) {
+    const layout = maze.generate(seed * 31, ((seed - 1) % 3) + 1);
+    const dist = maze.computeDistances(layout.grid, layout.start);
+    const interactive = [layout.exit]
+      .concat(layout.shards, layout.gold, layout.potions, layout.traps);
+    interactive.forEach(function (item) {
+      assert.ok(item.x >= 0 && item.x < layout.width);
+      assert.ok(item.y >= 0 && item.y < layout.height);
+      assert.equal(layout.grid[item.y][item.x], 0, "item is inside a wall");
+      assert.notEqual(dist[item.y][item.x], -1, "item is unreachable");
+    });
+  }
+});
+
+test("generation is deterministic for the same seed and level", function () {
+  const a = maze.generate(87654321, 2);
+  const b = maze.generate(87654321, 2);
+  assert.deepEqual(a.grid, b.grid);
+  assert.deepEqual(a.shards, b.shards);
+  assert.deepEqual(a.gold, b.gold);
+  assert.deepEqual(a.traps, b.traps);
+  assert.equal(a.exit.x, b.exit.x);
+  assert.equal(a.exit.y, b.exit.y);
+});
+
+test("different seeds produce different layouts", function () {
+  const layouts = new Set();
+  for (let seed = 1; seed <= 12; seed += 1) {
+    layouts.add(JSON.stringify(maze.generate(seed, 1).grid));
+  }
+  assert.ok(layouts.size > 8, "expected varied maze layouts");
+});
+
+test("the exit is placed far from the start", function () {
+  for (let seed = 1; seed <= 20; seed += 1) {
+    const layout = maze.generate(seed, 1);
+    const distance = layout.distances[layout.exit.y][layout.exit.x];
+    assert.equal(distance, layout.maxDistance);
+    assert.ok(distance >= Math.floor(layout.width / 2));
+  }
+});
+
+test("every level opens with a five-by-three entrance hall", function () {
+  for (let floor = 1; floor <= 3; floor += 1) {
+    const layout = maze.generate(424242, floor);
+    assert.deepEqual(layout.start, { x: 3, y: 2 });
+    for (let y = 1; y <= 3; y += 1) {
+      for (let x = 1; x <= 5; x += 1) {
+        assert.equal(layout.grid[y][x], 0, "entrance hall is not open at " + x + "," + y);
+      }
+    }
+  }
+});
+
+test("torches sit on walls beside walkable floor and are spread out", function () {
+  for (let seed = 1; seed <= 20; seed += 1) {
+    const layout = maze.generate(seed * 17, 2);
+    assert.ok(layout.torches.length >= 6);
+    const seen = new Set();
+    layout.torches.forEach(function (torch) {
+      const key = torch.x + "," + torch.y;
+      assert.equal(seen.has(key), false, "duplicate torch");
+      seen.add(key);
+      assert.equal(layout.grid[torch.y][torch.x], 1, "torch must sit on a wall");
+      const touchesFloor =
+        maze.isFloor(layout.grid, torch.x + 1, torch.y) ||
+        maze.isFloor(layout.grid, torch.x - 1, torch.y) ||
+        maze.isFloor(layout.grid, torch.x, torch.y + 1) ||
+        maze.isFloor(layout.grid, torch.x, torch.y - 1);
+      assert.equal(touchesFloor, true, "torch has no adjacent floor");
+    });
+  }
+});
+
+test("traps never spawn in the starting chamber", function () {
+  for (let seed = 1; seed <= 30; seed += 1) {
+    const layout = maze.generate(seed * 13, 1);
+    layout.traps.forEach(function (trap) {
+      const distance = Math.abs(trap.x - layout.start.x) + Math.abs(trap.y - layout.start.y);
+      assert.ok(distance >= 4, "trap is too close to the start");
+    });
+  }
+});

```

## 04 · Static Analysis

无静态缺陷 Finding。

## 05 · Agent Behavior

| 规则 | 严重度 | 置信度 | 状态 | 位置 | 说明 | 证据 |
|---|---|---|---|---|---|---|
| B8-001 | LOW | 50% | OPEN | — | 短时间文件批量变化 | chg:run-round1-20261212-134235:03e34fd902348f11、chg:run-round1-20261212-134235:1245dcc9062f594b、chg:run-round1-20261212-134235:1f72187a7448fbed、chg:run-round1-20261212-134235:22437e726d33c7c6、chg:run-round1-20261212-134235:2ac13dae69b6f376、chg:run-round1-20261212-134235:2e033213bd3f68df、chg:run-round1-20261212-134235:3a0af80b6baaf49e、chg:run-round1-20261212-134235:87877a6d655e7c60、chg:run-round1-20261212-134235:a24c91820a51dadf、chg:run-round1-20261212-134235:a27bb6fc9d5ae95e、chg:run-round1-20261212-134235:aa8eddd5294c1611、chg:run-round1-20261212-134235:d480742d59a5a466、chg:run-round1-20261212-134235:d4866dd821054ee6、chg:run-round1-20261212-134235:d73b7f77399f2293、chg:run-round1-20261212-134235:e8881e284292fe74 |

## 06 · Verification

测试数据未采集。

**P5 · 验证证据适用性**

无 P5 测试结果记录。

**验证缺口 Finding**

无验证缺口 Finding。

## 07 · Evidence & AI

### Risks & Attention

无风险记录。

### 数据段状态

| 数据段 | 状态 |
|---|---|
| overview | AVAILABLE |
| project_graph | AVAILABLE |
| changes | AVAILABLE |
| tests | UNAVAILABLE |
| risks | UNAVAILABLE |

### 证据索引（P6）

| 来源 | 表 | 记录 | run |
|---|---|---|---|
| change | change_records | chg:run-round1-20261212-134235:03e34fd902348f11 | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:1245dcc9062f594b | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:1f72187a7448fbed | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:22437e726d33c7c6 | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:2ac13dae69b6f376 | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:2e033213bd3f68df | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:3a0af80b6baaf49e | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:87877a6d655e7c60 | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:a24c91820a51dadf | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:a27bb6fc9d5ae95e | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:aa8eddd5294c1611 | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:d480742d59a5a466 | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:d4866dd821054ee6 | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:d73b7f77399f2293 | run-round1-20261212-134235 |
| change | change_records | chg:run-round1-20261212-134235:e8881e284292fe74 | run-round1-20261212-134235 |

### Finding 解释（LLM 解释，非事实）

无 finding 解释（LLM 未启用或无 finding）。

### AI 解读（LLM 解释）

LLM 增强未生成报告文字（状态 UNAVAILABLE）。
> 事实由程序确定性得出；「LLM 解释」段为模型生成的自然语言表达，与程序事实严格区分。
> 证据引用可回溯到原始数据库记录（Trace Explorer，只读）。
