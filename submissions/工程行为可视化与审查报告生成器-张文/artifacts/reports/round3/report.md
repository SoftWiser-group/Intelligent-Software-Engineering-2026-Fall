# Engineering Review Report

> **PROJECT** · 迷宫寻宝 Dungeon Explorer
> **Review** · run-round3-20261213-104133 · 2026-12-29

---

## 01 · Overview

| 指标 | 值 |
|---|---|
| 修改文件 | 17 |
| 修改实体 | 76 |
| 行为事件 | 270 |
| 风险记录 | 0 |
| 检测发现 | 2 |

## 02 · Project Architecture

### 文件级 AST 详情

> 每个源文件的结构 AST（程序确定性解析，不含 LLM 推断）。

- **js/api.js**（javascript · 新增 · 14 节点）
    - `function` (root factory) @L6-10
      - `variable` api @L7
      - `if` @L8
      - `if` @L9
    - `function` @L10-184
      - `variable` root @L13
      - `variable` DEFAULT_NAME @L14
      - `variable` MAX_NAME_LENGTH @L15
      - `variable` DEFAULT_TIMEOUT @L16
      - `function` sanitizeName(value) @L18-184
        - `variable` text @L19
        - `call` replace @L20
        - `call` replace @L21-184
- **js/audio.js**（javascript · 修改 · 264 节点）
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
- **js/entities.js**（javascript · 修改 · 279 节点）
    - `function` (root factory) @L10-14
      - `variable` api @L11
      - `if` @L12
      - `if` @L13
    - `function` @L14-676
      - `variable` CARDINALS @L17
      - `variable` CHASE_RANGE @L23
      - `variable` WAKE_LOCK @L24
      - `variable` BANISH_SECONDS @L25
      - `variable` ATTACK_RANGE @L26
      - `variable` MONSTER_PROFILES @L32-66
      - `function` key(x y) @L68-70
        - `return` @L69
      - `function` isFloor(grid x y) @L72-81
        - `return` @L73-80
      - `function` distance(a b) @L83-85
        - `return` @L84
      - `function` lineOfSight(grid from to) @L91-104
        - `variable` dx @L92
        - `variable` dy @L93
        - `if` @L94
        - `variable` steps @L95
        - `for` @L96-102
          - `variable` t @L97
          - `variable` x @L98
          - `variable` y @L99
          - `if` @L100
          - `if` @L101
        - `return` @L103
      - `function` findPath(grid start goal blocked) @L111-148
        - `if` @L112
        - `if` @L113
        - `if` @L114
        - `variable` queue @L116
        - `variable` parents @L117
        - `call` set @L118
        - `variable` head @L119
        - `while` @L121-146
          - `variable` cx @L122
          - `variable` cy @L123
          - `for` @L126-145
            - `variable` nx @L127
            - `variable` ny @L128
            - `if` @L129
            - `variable` k @L130
            - `if` @L131
            - `if` @L132
            - `call` set @L133
            - `if` @L134-143
              - …（4 个下级节点）
            - `call` push @L144
        - `return` @L147
      - `function` pseudo(a b c) @L150-157
        - `variable` h @L151
        - `call` imul @L152
        - `call` imul @L153
        - `call` imul @L154
        - `call` imul @L155
        - `return` @L156
      - `function` profileFor(kind) @L159-161
        - `return` @L160
      - `function` createMonster(kind home index options) @L163-188
        - `variable` profile @L164
        - `variable` opts @L165
        - `return` @L166-187
      - `function` createWisp(home index options) @L190-192
        - `return` @L191
      - `function` createSentry(home index options) @L194-196
        - `return` @L195
      - `function` createBat(home index options) @L198-200
        - `return` @L199
      - `function` isDormant(monster now) @L202-204
        - `return` @L203
      - `function` isActive(monster now) @L210-212
        - `return` @L211
      - `function` monsterAt(monsters x y now) @L214-221
        - `if` @L215
        - `for` @L216-219
          - `variable` monster @L217
          - `if` @L218
        - `return` @L220
      - `function` freeLairCell(monster grid occupied safe) @L228-249
        - `variable` blocked @L231-234
        - `variable` homeFree @L235
        - `call` isFloor @L236
        - `call` blocked @L237
        - `call` has @L238-240
        - `variable` nx @L241
        - `variable` ny @L242
        - `if` @L243
        - `if` @L244
        - `if` @L245
        - `return` @L246
        - `return` @L248
      - `function` banish(monster now seconds destination) @L251-265
        - `if` @L252
        - `variable` target @L253
        - `variable` profile @L261
        - `return` @L264
      - `function` extinguish(monster now) @L271-279
        - `if` @L272
        - `return` @L278
      - `function` attackTarget(player) @L285-301
        - `variable` facing @L286
        - `variable` dx @L287
        - `variable` dy @L288
        - `if` @L289
        - `else-if` @L290-293
        - `else-if` @L293-296
        - `else-if` @L296-298
        - `variable` origin @L299
        - `return` @L300
      - `function` applyHit(monster power now) @L308-324
        - `variable` kind @L309
        - `if` @L310-321
          - `variable` current @L311
          - `call` max @L312
          - `if` @L313-316
            - `call` extinguish @L314
            - `return` @L315
          - `call` min @L319
          - `return` @L320
        - `call` extinguish @L322
        - `return` @L323
      - `function` hitResult(monster cell power now) @L326-338
        - `variable` applied @L327
        - `return` @L328-337
      - `function` resolveAttack(monsters context) @L346-426
        - `variable` ctx @L347
        - `variable` list @L348
        - `variable` now @L349
        - `variable` power @L350
        - `variable` rawTarget @L351
        - `if` @L353-364
          - `if` @L354-356
            - `return` @L355
          - `variable` target @L357
          - `if` @L358-360
            - `return` @L359
          - `variable` result @L361
          - `return` @L363
        - `variable` hits @L366
        - `variable` results @L367
        - `call` forEach @L368-397
        - `if` @L399-413
          - `return` @L400-412
        - `variable` reason @L414
        - `return` @L415-425
      - `function` wanderStep(monster grid safe context profile) @L432-463
        - `variable` radius @L433
        - `variable` options @L434
        - `for` @L435-443
          - `variable` nx @L436
          - `variable` ny @L437
          - `if` @L438
          - `if` @L439
          - `if` @L440
          - `if` @L441
          - `call` push @L442
        - `if` @L445-454
          - `for` @L446-453
            - `variable` nx @L447
            - `variable` ny @L448
            - `if` @L449
            - `if` @L450
            - `if` @L451
            - `call` push @L452
        - `if` @L455
        - `if` @L456-458
          - `return` @L457
        - `variable` pick @L459-461
        - `return` @L462
      - `function` moveMonster(monster next context profile events occupied) @L469-511
        - `variable` grid @L470
        - `variable` player @L471
        - `variable` safe @L472
        - `variable` now @L473
        - `variable` kind @L474
        - `if` @L475
        - `if` @L477-489
          - `if` @L480
          - `variable` from @L481
          - `variable` retreat @L482
          - `call` banish @L484
          - `call` delete @L485
          - `call` add @L486
          - `call` push @L487
          - `return` @L488
        - `variable` nextKey @L491
        - `if` @L492
        - `if` @L493
        - `variable` from @L495
        - `call` delete @L496
        - `call` add @L497
        - `call` push @L510
      - `function` stepHunter(monster context profile events occupied) @L514-549
        - `variable` grid @L515
        - `variable` player @L516
        - `variable` tick @L517
        - `variable` safe @L518
        - `variable` kind @L519
        - `variable` playerSafe @L520
        - `variable` playerDistance @L521
        - `variable` chaseRange @L522
        - `variable` sees @L523
        - `call` lineOfSight @L526
        - `if` @L528-534
          - `if` @L529-532
            - `call` push @L531
        - `else-if` @L534-536
        - `variable` next @L538
        - `if` @L539-542
          - `variable` path @L540
          - `if` @L541
        - `else-if` @L542-545
          - `variable` homePath @L543
          - `if` @L544
        - `else` @L545-547
          - `call` wanderStep @L546
        - `call` moveMonster @L548
      - `function` stepBat(monster context profile events occupied) @L555-611
        - `variable` grid @L556
        - `variable` player @L557
        - `variable` tick @L558
        - `variable` safe @L559
        - `variable` playerSafe @L560
        - `variable` playerDistance @L561
        - `variable` sees @L562
        - `call` lineOfSight @L565
        - `if` @L567-573
          - `if` @L568-571
            - `call` push @L570
        - `else-if` @L573-575
        - `variable` next @L577
        - `if` @L578-604
          - `variable` dx @L579
          - `variable` dy @L580
          - `variable` direct @L581
          - `if` @L582-585
            - `if` @L583
            - `if` @L584
          - `else` @L585-588
            - `if` @L586
            - `if` @L587
          - `for` @L589-599
            - `variable` cell @L590
            - `variable` blocked @L591
            - `call` isFloor @L592
            - `call` Boolean @L593
            - `call` has @L594
            - `if` @L595-598
          - `if` @L600-603
            - `variable` path @L601
            - `if` @L602
        - `else-if` @L604-607
          - `variable` homePath @L605
          - `if` @L606
        - `else` @L607-609
          - `call` wanderStep @L608
        - `call` moveMonster @L610
      - `function` stepMonsters(monsters context) @L618-642
        - `variable` events @L619
        - `if` @L620
        - `variable` now @L621
        - `variable` tick @L622
        - `variable` occupied @L623
        - `call` forEach @L625-627
        - `call` forEach @L629-639
        - `return` @L641
      - `function` stepWisps(wisps context) @L645-647
        - `return` @L646
      - `return` @L649-675
- **js/game.js**（javascript · 修改 · 1141 节点）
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
- **js/maze.js**（javascript · 未改动 · 212 节点）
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
- **js/progress.js**（javascript · 修改 · 89 节点）
    - `function` (root factory) @L6-10
      - `variable` api @L7
      - `if` @L8
      - `if` @L9
    - `function` @L10-273
      - `variable` VERSION @L13
      - `variable` ACHIEVEMENTS @L15
      - `function` (run) @L21-23
        - `return` @L22
      - `function` (run) @L30-32
        - `return` @L31
      - `function` (run) @L39-41
        - `return` @L40
      - `function` (run) @L48-50
        - `return` @L49
      - `function` (run) @L57-59
        - `return` @L58
      - `function` (run) @L66-68
        - `return` @L67
      - `function` (run) @L75-77
        - `return` @L76
      - `function` (run) @L84-86
        - `return` @L85
      - `function` (run) @L93-95
        - `return` @L94
      - `function` (run) @L102-104
        - `return` @L103
      - `function` (run) @L111-113
        - `return` @L112
      - `function` (run) @L120-122
        - `return` @L121
      - `function` (run) @L129-131
        - `return` @L130
      - `function` toCount(value) @L135-139
        - `variable` number @L136
        - `if` @L137
        - `return` @L138
      - `function` toNumber(value) @L141-145
        - `variable` number @L142
        - `if` @L143
        - `return` @L144
      - `function` emptyRecords @L147-162
        - `return` @L148-161
      - `function` sanitizeRecords(raw) @L164-187
        - `variable` clean @L165
        - `if` @L166
        - `call` toCount @L168
        - `call` toCount @L169
        - `call` min @L170
        - `call` toCount @L171
        - `call` min @L172
        - `call` min @L173
        - `call` toCount @L174
        - `call` toCount @L175
        - `call` toCount @L176
        - `call` toCount @L177
        - `variable` unlocked @L179
        - `if` @L180-185
          - `call` forEach @L181-184
        - `return` @L186
      - `function` normalizeRun(run) @L189-210
        - `variable` source @L190
        - `return` @L191-209
      - `function` unlockAchievements(records run now) @L212-224
        - `variable` base @L213
        - `variable` context @L214
        - `variable` stamp @L215
        - `variable` unlocked @L216
        - `call` forEach @L217-222
        - `return` @L223
      - `function` applyRun(records run now) @L226-254
        - `variable` before @L227
        - `variable` context @L228
        - `variable` next @L229
        - `variable` stamp @L230
        - `if` @L233
        - `else` @L234
        - `call` max @L235
        - `call` max @L236
        - `variable` newBestScore @L242
        - `variable` newBestTime @L243
        - `if` @L245
        - `variable` unlockedResult @L247
        - `return` @L248-253
      - `function` unlockedCount(records) @L256-261
        - `variable` clean @L257
        - `return` @L258-260
      - `return` @L263-272
- **server.js**（javascript · 修改 · 114 节点）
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
- **server/records-db.js**（javascript · 新增 · 26 节点）
    - `variable` fs @L12
    - `variable` path @L13
    - `variable` crypto @L14
    - `variable` progress @L15
    - `variable` DB_VERSION @L17
    - `variable` MAX_NAME_LENGTH @L18
    - `variable` MAX_RUNS @L19
    - `variable` MAX_PLAYERS @L20
    - `variable` DEFAULT_NAME @L21
    - `variable` TOKEN_MIN_LENGTH @L22
    - `variable` PLAYER_ID_PATTERN @L24
    - `variable` TOKEN_HASH_PATTERN @L25
    - `class` RecordStoreError @L27-34
      - `method` constructor(code message status) @L28-33
        - `call` super @L29
    - `function` clampNumber(value min max) @L36-40
      - `variable` number @L37
      - `if` @L38
      - `return` @L39
    - `function` toCount(value) @L42-44
      - `return` @L43
    - `function` sanitizeName(value) @L46-533
      - `variable` text @L47
      - `call` replace @L48
      - `call` replace @L49-533
- **tests/api-client.test.js**（javascript · 新增 · 11 节点）
    - `variable` test @L3
    - `variable` assert @L4
    - `variable` api @L5
    - `function` fakeResponse(status payload) @L7-15
      - `return` @L8-14
    - `call` test @L17-24
    - `call` test @L26-32
    - `call` test @L34-63
    - `call` test @L65-79
    - `call` test @L81-109
- **tests/api.test.js**（javascript · 新增 · 22 节点）
    - `variable` test @L3
    - `variable` assert @L4
    - `variable` fs @L5
    - `variable` os @L6
    - `variable` path @L7
    - `call` require @L8
    - `function` startServer @L10-27
      - `variable` dir @L11
      - `variable` server @L12
      - `call` new Promise @L13-15
      - `variable` address @L16
      - `return` @L17-26
    - `function` identity(name) @L29-35
      - `return` @L30-34
    - `function` json(base pathname options) @L37-45
      - `variable` response @L38
      - `variable` text @L39
      - `return` @L40-44
    - `call` test @L47-130
    - `call` test @L132-177
    - `call` test @L179-207
- **tests/combat.test.js**（javascript · 新增 · 11 节点）
    - `variable` test @L3
    - `variable` assert @L4
    - `variable` entities @L5
    - `function` gridFrom(rows) @L7-13
      - `return` @L8-12
    - `variable` ROOM @L15-21
    - `call` test @L23-29
    - `call` test @L31-54
    - `call` test @L56-83
    - `call` test @L85-102
- **tests/entities.test.js**（javascript · 未改动 · 20 节点）
    - `variable` test @L3
    - `variable` assert @L4
    - `variable` entities @L5
    - `function` gridFrom(rows) @L7-13
      - `return` @L8-12
    - `variable` ROOM @L15-21
    - `variable` CORRIDOR @L23-27
    - `function` safeOf(cells) @L29-33
      - `return` @L30-32
    - `call` test @L35-44
    - `call` test @L46-65
    - `call` test @L67-71
    - `call` test @L73-80
    - `call` test @L82-113
    - `call` test @L115-134
    - `call` test @L136-150
    - `call` test @L152-169
    - `call` test @L171-184
    - `call` test @L186-207
- **tests/maze.test.js**（javascript · 未改动 · 27 节点）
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
- **tests/progress.test.js**（javascript · 修改 · 18 节点）
    - `variable` test @L3
    - `variable` assert @L4
    - `variable` progress @L5
    - `function` run(overrides) @L7-29
      - `return` @L8-28
    - `function` unlockedIds(result) @L31-35
      - `return` @L32-34
    - `call` test @L37-43
    - `call` test @L45-75
    - `call` test @L77-115
    - `call` test @L117-147
    - `call` test @L149-168
    - `call` test @L170-187
    - `call` test @L189-202
    - `call` test @L204-216
    - `call` test @L218-245
    - `call` test @L247-256
- **tests/records-db.test.js**（javascript · 新增 · 22 节点）
    - `variable` test @L3
    - `variable` assert @L4
    - `variable` fs @L5
    - `variable` os @L6
    - `variable` path @L7
    - `call` require @L8
    - `function` tempDb @L10-19
      - `variable` dir @L11
      - `return` @L12-18
    - `function` identity(name) @L21-27
      - `return` @L22-26
    - `function` run(overrides) @L29-49
      - `return` @L30-48
    - `call` test @L51-80
    - `call` test @L82-148
    - `call` test @L150-173
    - `call` test @L175-216
    - `call` test @L218-259
    - `call` test @L261-290
    - `call` test @L292-304
    - `call` test @L306-339

```mermaid
flowchart TB
classDef added fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#166534
classDef modified fill:#dbeafe,stroke:#386CF6,stroke-width:2px,color:#1e3a8a
classDef deleted fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#b91c1c
classDef related fill:#CFFAFE,stroke:#13A8B8,stroke-dasharray:4 2,color:#0e7490
classDef unchanged fill:#f3f4f6,stroke:#9ca3af,color:#6b7280
  n0["js"]:::modified
  n1["DungeonAudio"]:::related
  n2["server"]:::modified
  n3["RecordStoreError"]:::modified
  n4["activeDirection"]:::related
  n5["addLog"]:::related
  n6["advanceWisps"]:::related
  n7["announce"]:::related
  n8["announceUnlocks"]:::related
  n9["applyRun"]:::related
  n10["archiveChip"]:::modified
  n11["attackTarget"]:::modified
  n12["banish"]:::related
  n13["buildDust"]:::related
  n14["buildFloor"]:::related
  n15["buildVitals"]:::related
  n16["carveMaze"]:::unchanged
  n17["cellKey"]:::related
  n18["cellToScreen"]:::related
  n19["checkAchievements"]:::related
  n20["clamp"]:::related
  n21["clampNumber"]:::modified
  n22["clearHeld"]:::related
  n23["clearTimers"]:::related
  n24["closeHelp"]:::related
  n25["closeRecords"]:::related
  n26["collectFloors"]:::unchanged
  n27["collectSanctuaries"]:::unchanged
  n28["compareScore"]:::modified
  n29["compareTime"]:::modified
  n30["completeFloor"]:::related
  n31["computeDistances"]:::unchanged
  n32["computeLayout"]:::related
  n33["createClient"]:::modified
  n34["createRecordStore"]:::modified
  n35["createServer"]:::modified
  n36["createWisp"]:::related
  n37["die"]:::related
  n38["directionFromKey"]:::related
  n39["distance"]:::related
  n40["drawBones"]:::related
  n41["drawDecor"]:::related
  n42["drawDust"]:::related
  n43["drawExit"]:::related
  n44["drawFloorTile"]:::related
  n45["drawGhostArchitecture"]:::related
  n46["drawGold"]:::related
  n47["drawLighting"]:::related
  n48["drawMinimap"]:::related
  n49["drawMushrooms"]:::related
  n50["drawParticles"]:::related
  n51["drawParticlesDust"]:::related
  n52["drawPlayer"]:::related
  n53["drawPostGlow"]:::related
  n54["drawPotion"]:::related
  n55["drawScene"]:::related
  n56["drawShard"]:::related
  n57["drawStartSigil"]:::related
  n58["drawTorchBase"]:::related
  n59["drawTorchFlame"]:::related
  n60["drawTrap"]:::related
  n61["drawVignette"]:::related
  n62["drawWallTile"]:::related
  n63["drawWisp"]:::related
  n64["emitPortalParticles"]:::related
  n65["emptyDatabase"]:::modified
  n66["emptyPlayer"]:::modified
  n67["emptyRecords"]:::related
  n68["ensureLoaded"]:::modified
  n69["ensureProfile"]:::modified
  n70["enterFloor"]:::related
  n71["escapeHtml"]:::modified
  n72["extinguish"]:::modified
  n73["fail"]:::modified
  n74["tests"]:::modified
  n75["fakeResponse"]:::modified
  n76["fallbackIdentity"]:::modified
  n77["findPath"]:::related
  n78["finishRun"]:::related
  n79["floorSet"]:::unchanged
  n80["formatRecordDate"]:::related
  n81["formatRecordStamp"]:::modified
  n82["formatScore"]:::related
  n83["formatTime"]:::related
  n84["frame"]:::related
  n85["generate"]:::unchanged
  n86["generateIdentity"]:::modified
  n87["getPlayer"]:::modified
  n88["goToMenu"]:::related
  n89["gridFrom"]:::modified
  n90["gridFrom"]:::unchanged
  n91["handleApi"]:::modified
  n92["handleKeyDown"]:::related
  n93["handleKeyUp"]:::related
  n94["hasLineOfSight"]:::related
  n95["hash2"]:::related
  n96["hashToken"]:::modified
  n97["hideBanner"]:::related
  n98["hideOverlay"]:::related
  n99["hideToast"]:::related
  n100["iconMarkup"]:::related
  n101["identity"]:::modified
  n102["identity"]:::modified
  n103["inBounds"]:::unchanged
  n104["initMenuScene"]:::related
  n105["installDebugApi"]:::related
  n106["isActive"]:::modified
  n107["isDormant"]:::related
  n108["isFloor"]:::related
  n109["isFloor"]:::unchanged
  n110["isInteractiveElement"]:::related
  n111["isPublicPath"]:::modified
  n112["isValidPlayerId"]:::modified
  n113["json"]:::modified
  n114["key"]:::unchanged
  n115["key"]:::related
  n116["keyOf"]:::unchanged
  n117["leaderboard"]:::modified
  n118["lineOfSight"]:::related
  n119["load"]:::modified
  n120["loadProfile"]:::modified
  n121["loadRecords"]:::related
  n122["makeError"]:::modified
  n123["makeGrid"]:::unchanged
  n124["makeGrid"]:::related
  n125["makeRng"]:::unchanged
  n126["makeRunSeed"]:::related
  n127["makeSvgIcon"]:::related
  n128["methodNotAllowed"]:::modified
  n129["normalizeRun"]:::related
  n130["now"]:::modified
  n131["openHelp"]:::related
  n132["openRecords"]:::related
  n133["pauseGame"]:::related
  n134["performAction"]:::related
  n135["performAttack"]:::modified
  n136["persist"]:::modified
  n137["persistProfile"]:::modified
  n138["persistRecords"]:::related
  n139["pressDirection"]:::related
  n140["probeArchive"]:::modified
  n141["profile"]:::modified
  n142["pseudo"]:::related
  n143["publicPlayer"]:::modified
  n144["punch"]:::related
  n145["queryOptions"]:::modified
  n146["random"]:::unchanged
  n147["randomHex"]:::modified
  n148["rankOf"]:::modified
  n149["readBest"]:::related
  n150["readJsonBody"]:::modified
  n151["refreshArchivePanels"]:::modified
  n152["releaseDirection"]:::related
  n153["renderArchiveSummary"]:::modified
  n154["renderFrame"]:::related
  n155["renderLeaderboard"]:::modified
  n156["renderLog"]:::related
  n157["renderRecentRuns"]:::modified
  n158["request"]:::modified
  n159["requirePlayer"]:::modified
  n160["resetRunStats"]:::related
  n161["resizeCanvas"]:::related
  n162["resolveAttack"]:::modified
  n163["resolveCell"]:::related
  n164["resumeGame"]:::related
  n165["revealAround"]:::related
  n166["run"]:::related
  n167["run"]:::modified
  n168["runCodeFor"]:::related
  n169["runContext"]:::related
  n170["safeOf"]:::unchanged
  n171["safeToken"]:::modified
  n172["sanitizeDatabase"]:::modified
  n173["sanitizeName"]:::modified
  n174["sanitizeName"]:::modified
  n175["sanitizePlayer"]:::modified
  n176["sanitizeRecords"]:::related
  n177["sanitizeRun"]:::modified
  n178["saveProfileName"]:::modified
  n179["schedule"]:::related
  n180["securityHeaders"]:::modified
  n181["seedLabel"]:::related
  n182["selectSpaced"]:::unchanged
  n183["selectTorches"]:::unchanged
  n184["selectTraps"]:::unchanged
  n185["selectWisps"]:::unchanged
  n186["sendJson"]:::modified
  n187["sendText"]:::modified
  n188["serveStatic"]:::modified
  n189["setArchiveNote"]:::modified
  n190["setEndSync"]:::modified
  n191["setupEnvironment"]:::related
  n192["setupInput"]:::related
  n193["setupOverlay"]:::related
  n194["showBanner"]:::related
  n195["showEndOverlay"]:::related
  n196["showHelpOverlay"]:::related
  n197["showOverlay"]:::related
  n198["showPauseOverlay"]:::related
  n199["showRecordsOverlay"]:::related
  n200["showStartOverlay"]:::related
  n201["showToast"]:::related
  n202["shuffle"]:::unchanged
  n203["shuffleInPlace"]:::unchanged
  n204["snapshot"]:::modified
  n205["spawnBurst"]:::related
  n206["spawnDust"]:::related
  n207["spawnWispMote"]:::related
  n208["startOverlayMarkup"]:::related
  n209["startRun"]:::related
  n210["startServer"]:::modified
  n211["stats"]:::modified
  n212["stepWisps"]:::related
  n213["submitRun"]:::modified
  n214["syncMinimapSize"]:::related
  n215["syncRunToServer"]:::modified
  n216["tempDb"]:::modified
  n217["toCount"]:::modified
  n218["toCount"]:::related
  n219["toNumber"]:::related
  n220["toggleSound"]:::related
  n221["trapOverlayFocus"]:::related
  n222["tryMove"]:::related
  n223["unlockAchievements"]:::related
  n224["unlockedCount"]:::related
  n225["unlockedIds"]:::related
  n226["update"]:::related
  n227["updateArchiveStatus"]:::modified
  n228["updateBestUI"]:::related
  n229["updateBoardStatus"]:::related
  n230["updateControls"]:::related
  n231["updateHUD"]:::related
  n232["updateParticles"]:::related
  n233["updateSoundUI"]:::related
  n234["updateTimeHud"]:::related
  n235["updateWispThreat"]:::related
  n236["upsertProfile"]:::modified
  n237["wanderStep"]:::related
  n238["wispAt"]:::related
  n239["wispStrike"]:::related
  n240["worldToScreen"]:::related
  n241["writeBest"]:::related
  n0 --> n1
  n2 --> n3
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
  n2 --> n21
  n0 --> n22
  n0 --> n23
  n0 --> n24
  n0 --> n25
  n0 --> n26
  n0 --> n27
  n2 --> n28
  n2 --> n29
  n0 --> n30
  n0 --> n31
  n0 --> n32
  n0 --> n33
  n2 --> n34
  n2 --> n35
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
  n0 --> n47
  n0 --> n48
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
  n2 --> n65
  n2 --> n66
  n0 --> n67
  n2 --> n68
  n0 --> n69
  n0 --> n70
  n0 --> n71
  n0 --> n72
  n2 --> n73
  n74 --> n75
  n0 --> n76
  n0 --> n77
  n0 --> n78
  n74 --> n79
  n0 --> n80
  n0 --> n81
  n0 --> n82
  n0 --> n83
  n0 --> n84
  n0 --> n85
  n0 --> n86
  n2 --> n87
  n0 --> n88
  n74 --> n89
  n74 --> n90
  n2 --> n91
  n0 --> n92
  n0 --> n93
  n0 --> n94
  n0 --> n95
  n2 --> n96
  n0 --> n97
  n0 --> n98
  n0 --> n99
  n0 --> n100
  n74 --> n101
  n74 --> n102
  n0 --> n103
  n0 --> n104
  n0 --> n105
  n0 --> n106
  n0 --> n107
  n0 --> n108
  n0 --> n109
  n0 --> n110
  n2 --> n111
  n2 --> n112
  n74 --> n113
  n74 --> n114
  n0 --> n115
  n0 --> n116
  n2 --> n117
  n0 --> n118
  n2 --> n119
  n0 --> n120
  n0 --> n121
  n0 --> n122
  n0 --> n123
  n0 --> n124
  n0 --> n125
  n0 --> n126
  n0 --> n127
  n2 --> n128
  n0 --> n129
  n2 --> n130
  n0 --> n131
  n0 --> n132
  n0 --> n133
  n0 --> n134
  n0 --> n135
  n2 --> n136
  n0 --> n137
  n0 --> n138
  n0 --> n139
  n0 --> n140
  n2 --> n141
  n0 --> n142
  n2 --> n143
  n0 --> n144
  n2 --> n145
  n0 --> n146
  n0 --> n147
  n2 --> n148
  n0 --> n149
  n2 --> n150
  n0 --> n151
  n0 --> n152
  n0 --> n153
  n0 --> n154
  n0 --> n155
  n0 --> n156
  n0 --> n157
  n0 --> n158
  n2 --> n159
  n0 --> n160
  n0 --> n161
  n0 --> n162
  n0 --> n163
  n0 --> n164
  n0 --> n165
  n74 --> n166
  n74 --> n167
  n0 --> n168
  n0 --> n169
  n74 --> n170
  n2 --> n171
  n2 --> n172
  n0 --> n173
  n2 --> n174
  n2 --> n175
  n0 --> n176
  n2 --> n177
  n0 --> n178
  n0 --> n179
  n2 --> n180
  n0 --> n181
  n0 --> n182
  n0 --> n183
  n0 --> n184
  n0 --> n185
  n2 --> n186
  n2 --> n187
  n2 --> n188
  n0 --> n189
  n0 --> n190
  n0 --> n191
  n0 --> n192
  n0 --> n193
  n0 --> n194
  n0 --> n195
  n0 --> n196
  n0 --> n197
  n0 --> n198
  n0 --> n199
  n0 --> n200
  n0 --> n201
  n0 --> n202
  n0 --> n203
  n2 --> n204
  n0 --> n205
  n0 --> n206
  n0 --> n207
  n0 --> n208
  n0 --> n209
  n74 --> n210
  n2 --> n211
  n0 --> n212
  n2 --> n213
  n0 --> n214
  n0 --> n215
  n74 --> n216
  n2 --> n217
  n0 --> n218
  n0 --> n219
  n0 --> n220
  n0 --> n221
  n0 --> n222
  n0 --> n223
  n0 --> n224
  n74 --> n225
  n0 --> n226
  n0 --> n227
  n0 --> n228
  n0 --> n229
  n0 --> n230
  n0 --> n231
  n0 --> n232
  n0 --> n233
  n0 --> n234
  n0 --> n235
  n2 --> n236
  n0 --> n237
  n0 --> n238
  n0 --> n239
  n0 --> n240
  n0 --> n241
  n2 -.-> n0
  n74 -.-> n0
  n74 -.-> n2
  n74 -.-> n0
  n74 -.-> n0
  n74 -.-> n0
  n74 -.-> n0
  n74 -.-> n0
  n74 -.-> n0
  n74 -.-> n2
  n74 -.-> n0
```

## 03 · Change Analysis

| 操作 | 数量 |
|---|---|
| CREATE | 6 |
| MODIFY | 11 |
| DELETE | 0 |
| UNKNOWN | 0 |

| 文件 | 代码实体 | 操作 | 行数变化 |
|---|---|---|---|
| js/progress.js | （文件级，未定位到符号） | MODIFY | +15/-1 |
| tests/api.test.js | identity | CREATE | +207/-0 |
| tests/api.test.js | json | CREATE | +207/-0 |
| tests/api.test.js | startServer | CREATE | +207/-0 |
| server.js | createServer | MODIFY | +301/-24 |
| server.js | fail | MODIFY | +301/-24 |
| server.js | handleApi | MODIFY | +301/-24 |
| server.js | isPublicPath | MODIFY | +301/-24 |
| server.js | methodNotAllowed | MODIFY | +301/-24 |
| server.js | queryOptions | MODIFY | +301/-24 |
| server.js | readJsonBody | MODIFY | +301/-24 |
| server.js | securityHeaders | MODIFY | +301/-24 |
| server.js | sendJson | MODIFY | +301/-24 |
| server.js | sendText | MODIFY | +301/-24 |
| server.js | serveStatic | MODIFY | +301/-24 |
| js/entities.js | attackTarget | MODIFY | +74/-2 |
| js/entities.js | extinguish | MODIFY | +74/-2 |
| js/entities.js | isActive | MODIFY | +74/-2 |
| js/entities.js | resolveAttack | MODIFY | +74/-2 |
| js/game.js | archiveChip | MODIFY | +691/-13 |
| js/game.js | ensureProfile | MODIFY | +691/-13 |
| js/game.js | escapeHtml | MODIFY | +691/-13 |
| js/game.js | fallbackIdentity | MODIFY | +691/-13 |
| js/game.js | formatRecordStamp | MODIFY | +691/-13 |
| js/game.js | loadProfile | MODIFY | +691/-13 |
| js/game.js | performAttack | MODIFY | +691/-13 |
| js/game.js | persistProfile | MODIFY | +691/-13 |
| js/game.js | probeArchive | MODIFY | +691/-13 |
| js/game.js | refreshArchivePanels | MODIFY | +691/-13 |
| js/game.js | renderArchiveSummary | MODIFY | +691/-13 |
| js/game.js | renderLeaderboard | MODIFY | +691/-13 |
| js/game.js | renderRecentRuns | MODIFY | +691/-13 |
| js/game.js | saveProfileName | MODIFY | +691/-13 |
| js/game.js | setArchiveNote | MODIFY | +691/-13 |
| js/game.js | setEndSync | MODIFY | +691/-13 |
| js/game.js | syncRunToServer | MODIFY | +691/-13 |
| js/game.js | updateArchiveStatus | MODIFY | +691/-13 |
| index.html | （文件级，未定位到符号） | MODIFY | +29/-5 |
| tests/api-client.test.js | fakeResponse | CREATE | +109/-0 |
| tests/progress.test.js | （文件级，未定位到符号） | MODIFY | +15/-0 |
| .gitignore | （文件级，未定位到符号） | MODIFY | +1/-0 |
| js/audio.js | （文件级，未定位到符号） | MODIFY | +41/-0 |
| js/api.js | createClient | CREATE | +184/-0 |
| js/api.js | generateIdentity | CREATE | +184/-0 |
| js/api.js | makeError | CREATE | +184/-0 |
| js/api.js | randomHex | CREATE | +184/-0 |
| js/api.js | request | CREATE | +184/-0 |
| js/api.js | sanitizeName | CREATE | +184/-0 |
| tests/records-db.test.js | identity | CREATE | +296/-0 |
| tests/records-db.test.js | run | CREATE | +296/-0 |
| tests/records-db.test.js | tempDb | CREATE | +296/-0 |
| tests/combat.test.js | gridFrom | CREATE | +102/-0 |
| css/style.css | （文件级，未定位到符号） | MODIFY | +474/-3 |
| README.md | （文件级，未定位到符号） | MODIFY | +96/-41 |
| server/records-db.js | RecordStoreError | CREATE | +530/-0 |
| server/records-db.js | clampNumber | CREATE | +530/-0 |
| server/records-db.js | compareScore | CREATE | +530/-0 |
| server/records-db.js | compareTime | CREATE | +530/-0 |
| server/records-db.js | createRecordStore | CREATE | +530/-0 |
| server/records-db.js | emptyDatabase | CREATE | +530/-0 |
| server/records-db.js | emptyPlayer | CREATE | +530/-0 |
| server/records-db.js | ensureLoaded | CREATE | +530/-0 |
| server/records-db.js | getPlayer | CREATE | +530/-0 |
| server/records-db.js | hashToken | CREATE | +530/-0 |
| server/records-db.js | isValidPlayerId | CREATE | +530/-0 |
| server/records-db.js | leaderboard | CREATE | +530/-0 |
| server/records-db.js | load | CREATE | +530/-0 |
| server/records-db.js | now | CREATE | +530/-0 |
| server/records-db.js | persist | CREATE | +530/-0 |
| server/records-db.js | profile | CREATE | +530/-0 |
| server/records-db.js | publicPlayer | CREATE | +530/-0 |
| server/records-db.js | rankOf | CREATE | +530/-0 |
| server/records-db.js | requirePlayer | CREATE | +530/-0 |
| server/records-db.js | safeToken | CREATE | +530/-0 |
| server/records-db.js | sanitizeDatabase | CREATE | +530/-0 |
| server/records-db.js | sanitizeName | CREATE | +530/-0 |
| server/records-db.js | sanitizePlayer | CREATE | +530/-0 |
| server/records-db.js | sanitizeRun | CREATE | +530/-0 |
| server/records-db.js | snapshot | CREATE | +530/-0 |
| server/records-db.js | stats | CREATE | +530/-0 |
| server/records-db.js | submitRun | CREATE | +530/-0 |
| server/records-db.js | toCount | CREATE | +530/-0 |
| server/records-db.js | upsertProfile | CREATE | +530/-0 |
| package.json | （文件级，未定位到符号） | MODIFY | +9/-3 |

**.gitignore** · +1/-0

```diff
--- a/.gitignore
+++ b/.gitignore
@@ -2,5 +2,6 @@
 .DS_Store
 Thumbs.db
 *.log
+data/
 test-results/
 playwright-report/

```

**README.md** · +96/-41

```diff
--- a/README.md
+++ b/README.md
@@ -1,27 +1,32 @@
 # Dungeon Explorer · 迷宫寻宝
 
-> 课程实验 · 第二轮  
-> 提灯深入余烬地窟，在游魂的注视下带走最后的光。
+> 课程实验 · 第三轮  
+> 提灯深入余烬地窟，在游魂的注视下挥刃、寻光，并让地窟记住你的名字。
 
 Dungeon Explorer 是一个可直接在浏览器中游玩的迷宫寻宝游戏。玩家提着一盏灯，穿过由递归回溯算法实时生成的地窟，收集每层散落的 **3 枚余烬碎片**，避开尖刺与**余烬游魂**，找到传送门，直到抵达第三层的 **余烬宝库**。
 
-第二轮加入了会巡游、追击并畏惧火光的余烬游魂，以及跨局保存的远征档案与 9 项成就。界面使用暗色石壁、暖金灯火与古卷式排版，游戏画面由 Canvas 2D 实时绘制。整个项目没有前端框架、没有构建步骤，也没有运行时外部依赖。
+第三轮在第二轮的基础上加入了两项核心内容：
+
+- **角色攻击**：按 `J` / `空格` 挥动**余烬之刃**，熄灭面前一格的游魂，或拆解尖刺陷阱。挥刃会消耗一个回合，有短暂冷却；被刀刃熄灭的游魂不会在本层复活。
+- **用户记录数据库**：新增零依赖的服务器端**地窟档案库**，保存提灯者署名、生涯统计、每局远征记录、分数 / 速度排行榜，并与本地档案双向兼容。浏览器离线时仍可使用完整的本地档案，联网后远征结算会自动同步。
+
+界面延续暗色石壁、暖金灯火与古卷式排版，游戏画面由 Canvas 2D 实时绘制。项目没有前端框架、没有构建步骤，也没有运行时外部依赖。
 
 ---
 
 ## 快速开始
 
-环境要求：Node.js 18+（仅用于本地静态服务器与测试）。
+环境要求：Node.js 18+（用于本地静态服务器、档案数据库与测试）。
 
 ```bash
 npm start
 ```
 
-打开 <http://127.0.0.1:4173>。
-
-因为游戏使用经典的 `<script>` 文件而不是 ES Module，也可以直接双击 `index.html` 开始游玩；推荐通过 `npm start` 访问以获得一致的浏览器行为。
-
-运行全部自动化测试（迷宫生成、游魂 AI、档案与成就，共 30 项）：
+打开 <http://127.0.0.1:4173>。服务器会同时提供游戏页面与排行榜 API，并在首次写入档案时创建 `data/dungeon-records.json`。
+
+因为游戏使用经典的 `<script>` 文件而不是 ES Module，也可以直接双击 `index.html` 游玩。此时游戏本体、攻击、本地档案与成就全部可用，但无法连接服务器排行榜；界面会显示「地窟档案 · 离线」。
+
+运行全部自动化测试（共 50 项）：
 
 ```bash
 npm test
@@ -36,17 +41,22 @@
 - **尖刺陷阱**会扣除 1 颗生命和 50 分。生命归零，远征结束。
 - **余烬游魂**在深处巡游。被它触碰会失去 1 颗生命；它随后会退回巢穴沉睡 6 秒，你也会获得 1.5 秒的无敌缓冲。
 - **火光庇护**：游魂不敢踏入火把照亮的砖石（与火把四向相邻的地砖）。站在这些地砖上，游魂无法靠近或攻击你。
+- **余烬之刃**：按 `J` / `空格`（触屏为方向键中央的「挥刃」按钮）攻击面前一格。
+  - 命中游魂会将其**永久熄灭**，本层不再复活，并获得分数。
+  - 命中尖刺陷阱会**无伤拆解**它。
+  - 挥刃和移动一样会推进一个回合；挥空同样会让游魂行动。攻击冷却 0.5 秒。
 - **红色药剂**恢复 1 颗生命；生命已满时会转化为 75 分。
 - **金币**提供少量分数。已探索的区域会留在小地图上；未进入过的区域只会留下极淡的空间轮廓。
-- 生命、分数、碎片、用时都会保留在侧栏的远征状态中。最佳分数、最快通关、生涯统计与成就保存在本地浏览器。
+- 生命、分数、碎片、用时都会保留在侧栏的远征状态中。最佳分数、最快通关、生涯统计与成就保存在本地浏览器，并在联网时同步至地窟档案服务器。
 
 ### 游魂的行为
 
 - 每层分别有 1 / 2 / 3 只游魂，生成在离入口较远的深层区域，不会与收集物、陷阱或传送门重叠。
-- 游魂与玩家一样按格移动，但每 2–3 个玩家回合才行动一次，因此可以拉开距离。
+- 游魂与玩家一样按格移动，但每 2–3 个玩家回合才行动一次（挥刃也计入回合）。
 - 玩家进入 7 格内且视线未被石墙阻挡时，游魂会沿 BFS 最短路追击；进入火把庇护所或脱离视线后，它会返回巢穴附近游荡。
 - 游魂不会穿过火把庇护地砖，也不会与另一只游魂重叠。
 - 玩家主动撞进游魂所在格同样会损失 1 颗生命，游魂被放逐回巢穴。
+- 被刀刃熄灭的游魂会从画面、小地图和威胁判定中消失，直到进入下一层。
 
 ### 计分
 
@@ -56,6 +66,8 @@
 | 拾取金币 | 25 + (层数 - 1) × 10 |
 | 满血时拾取药剂 | 75 |
 | 点亮传送门 / 进入下一层 | 500 + 当前层数 × 150 + 剩余生命 × 100 |
+| 用余烬之刃熄灭游魂 | 150 + 当前层数 × 50 |
+| 用余烬之刃拆解尖刺 | 30 |
 | 触发尖刺 | 扣 50（最低为 0） |
 | 被游魂触碰 | 不扣分，失去 1 颗生命 |
 
@@ -71,9 +83,10 @@
 | 与刃共舞 | 单局触发 3 次尖刺陷阱 |
 | 深渊制图师 | 单层探索度达到 90% |
 | 避影者 | 抵达第 III 层且未被游魂触碰 |
+| 熄魂者 | 单局用余烬之刃熄灭 2 只游魂 |
 | 残灯未熄 | 仅剩 1 点生命时完成远征 |
 
-成就一经解锁即写入本地档案；远征结算页会列出本局新解锁的成就。
+成就一经解锁即写入本地档案；远征统计会同步到服务器档案。远征结算页会列出本局新解锁的成就。
 
 ### 操作
 
@@ -81,27 +94,32 @@
 | --- | --- |
 | 移动一格 | `W` `A` `S` `D` 或方向键 |
 | 长按连续移动 | 按住方向键 |
+| 挥动余烬之刃 | `J` 或 `空格` |
 | 暂停 / 继续 | `Esc` 或 `P` |
 | 开始 / 继续 | `Enter` |
 | 音效开关 | `M` |
 | 玩法说明 | `H` |
 | 远征档案 | `V` |
-| 触屏 | 滑动画面，或使用右下角方向键 |
+| 触屏 | 滑动画面，或使用右下角方向键；中央按钮挥刃 |
 
 ---
 
 ## 特性
 
-- **程序化迷宫**：递归回溯生成主路径，结合房间开挖与“编织”处理（打通部分死路），每局、每层都不同；出口按 BFS 距离放在离起点最远的位置。每层入口都会打开一间 5×3 的前厅。
+- **角色攻击**：方向性余烬之刃、0.5 秒冷却、挥刃回合、永久熄魂、陷阱拆解、攻击弧光、短暂照亮目标格、粒子与程序化音效。攻击让「被游魂追着跑」变成可以主动反制的博弈。
+- **服务器档案库**：零依赖 JSON 文档数据库，保存提灯者署名、令牌哈希、生涯统计、最近 500 局远征、分数 / 速度排行榜与全服汇总；读取时清洗，写入时先写临时文件再原子重命名。
+- **本地优先同步**：远征结算先写本地档案，再异步提交服务器；断网、直接打开 `index.html` 或服务器不可用时游戏不受影响，档案面板会明确显示离线状态。
+- **排行榜与近期足迹**：档案面板展示最佳分数榜、最快通关榜、自己的名次，以及最近 8 局远征。排行榜按玩家去重，比分并列时名次并列。
+- **程序化迷宫**：递归回溯生成主路径，结合房间开挖与「编织」处理（打通部分死路），每局、每层都不同；出口按 BFS 距离放在离起点最远的位置。每层入口都会打开一间 5×3 的前厅。
 - **余烬游魂**：带视线判定与 BFS 追击的回合制猎手。移动节奏、火把庇护所、放逐与无敌缓冲共同构成可读、可反制的威胁。
-- **远征档案**：最佳分数、最快通关、生涯远征 / 通关次数、累计碎片与金币、最深抵达，以及 9 项跨局成就；标题页、顶栏、暂停页与结算页都可进入档案。
-- **氛围渲染**：Canvas 手绘石壁、双层石板、裂缝、苔藓、骸骨、壁挂火把、雾气、尘埃、余烬粒子与灯笼光晕。游魂带有冷色灵光、飘动烟带与追击时的余烬瞳孔。
+- **远征档案**：最佳分数、最快通关、生涯远征 / 通关次数、累计碎片、金币、熄魂数、最深抵达，以及 10 项跨局成就；标题页、顶栏、暂停页与结算页都可进入档案。
+- **氛围渲染**：Canvas 手绘石壁、双层石板、裂缝、苔藓、骸骨、壁挂火把、雾气、尘埃、余烬粒子与灯笼光晕。游魂带有冷色灵光、飘动烟带与追击时的余烬瞳孔；挥刃时有独立的弧光与暖色目标辉光。
 - **视野与记忆**：结合半径判断和格点视线遮挡，提灯照亮周围，探索过的区域保留在脑海与小地图中；小地图会标出已发现的游魂。
 - **完整游戏循环**：标题页、三章地窟、暂停、帮助、档案、层间过渡、胜利 / 失败结算、重新开始、返回标题。
 - **可复现迷宫**：每次远征有种子并在页脚显示；同一层 + 同一种子的布局一致。
-- **程序化音效**：WebAudio 实时合成脚步声、金币、碎片、陷阱、传送门、游魂低语 / 尖啸 / 放逐与提示音，无音频素材文件。
-- **可验证**：三个 Node 原生测试文件覆盖迷宫连通性与物品布局、游魂寻路与战斗规则、档案清洗与成就边界。
-- **响应式**：桌面双栏布局；手机与横屏设备切换为全宽游戏视野、靠近玩家的相机和触屏方向键。
+- **程序化音效**：WebAudio 实时合成脚步声、金币、碎片、陷阱、挥刃、熄魂、传送门、游魂低语 / 尖啸 / 放逐与提示音，无音频素材文件。
+- **可验证**：七个 Node 原生测试文件覆盖迷宫连通性与物品布局、游魂 AI 与战斗规则、档案清洗与成就边界、服务器数据库 / REST API / 浏览器 API 客户端。
+- **响应式**：桌面双栏布局；手机与横屏设备切换为全宽游戏视野、靠近玩家的相机、触屏方向键与中央挥刃按钮。
 - **无障碍**：完整键盘操作、可见焦点、`aria-live` 播报、弹窗焦点管理与 Tab 焦点约束、对 `prefers-reduced-motion` 的适配；在没有 WebAudio 或本地存储的环境中会安静降级。
 - **本地资产**：Cinzel / Manrope 字体随项目提供（OFL 许可），页面不依赖 CDN。
 
@@ -111,20 +129,28 @@
 
 ```text
 dungeon-explorer/
-├── index.html              # 页面、HUD、弹窗容器、内联 SVG 图标库
-├── css/style.css           # 视觉系统、布局、响应式与动效
+├── index.html                 # 页面、HUD、弹窗容器、内联 SVG 图标库
+├── css/style.css              # 视觉系统、布局、响应式与动效
 ├── js/
-│   ├── maze.js             # 纯迷宫生成逻辑（浏览器 + Node 双用）
-│   ├── entities.js         # 纯游魂 AI：视线、BFS 寻路、追击与放逐
-│   ├── progress.js         # 纯档案 / 成就逻辑
-│   ├── audio.js            # WebAudio 程序化音效与氛围
-│   ├── game.js             # 游戏状态、输入、渲染、UI、小地图
-├── assets/fonts/           # 本地字体与 OFL 许可文本
+│   ├── maze.js                # 纯迷宫生成逻辑（浏览器 + Node 双用）
+│   ├── entities.js            # 纯游魂 AI / 视线 / BFS 寻路 / 余烬之刃结算
+│   ├── progress.js            # 纯档案 / 成就逻辑
+│   ├── api.js                 # 浏览器端档案 API 客户端（可注入 fetch）
+│   ├── audio.js               # WebAudio 程序化音效与氛围
+│   ├── game.js                # 游戏状态、输入、渲染、UI、小地图、同步
+├── server/
+│   └── records-db.js          # 用户记录数据库（JSON、清洗、聚合、排行榜）
+├── data/                      # 运行时生成的地窟档案库（不提交）
+├── assets/fonts/              # 本地字体与 OFL 许可文本
 ├── tests/
-│   ├── maze.test.js        # 迷宫生成 / 布局测试
-│   ├── entities.test.js    # 游魂 AI 测试
-│   └── progress.test.js    # 档案与成就测试
-├── server.js               # 零依赖静态文件服务器
+│   ├── maze.test.js           # 迷宫生成 / 布局测试
+│   ├── entities.test.js       # 游魂 AI 测试
+│   ├── combat.test.js         # 余烬之刃 / 熄魂测试
+│   ├── progress.test.js       # 档案与成就测试
+│   ├── records-db.test.js     # 数据库、令牌、排行榜、持久化测试
+│   ├── api.test.js            # REST API 与静态资源边界测试
+│   └── api-client.test.js     # 浏览器 API 客户端测试
+├── server.js                  # 静态服务器 + 档案 REST API
 ├── package.json
 └── README.md
 ```
@@ -133,36 +159,65 @@
 
 `js/maze.js` 将宽高限制为奇数格。先在奇数坐标间执行随机深度优先搜索（递归回溯），再随机挖出 3×3 / 5×3 的厅室，并按概率打通部分死路形成回路；入口固定开出一个 5×3 的进场大厅。随后用 BFS 计算可达距离，把传送门放在最远可达点，并按最小间距放置碎片、药剂和金币；火把被放在贴墙且邻接地面的位置。与火把相邻的地砖会记录为庇护格，游魂巢穴则从远离入口、传送门与庇护格的深层地砖中挑选。
 
-### 游魂 AI
+### 游魂 AI 与余烬之刃
 
 `js/entities.js` 是一个不依赖 DOM 的纯模块：
 
 1. `findPath()` 用 BFS 在网格上寻路，可传入一组不可通行的庇护格；
-2. `lineOfSight()` 与渲染层共用同一套整数采样规则，避免“隔墙看见”；
-3. `stepWisps()` 按玩家步数推进，返回 `alert` / `move` / `strike` 事件；被击中或撞上玩家时调用 `banish()`，把游魂送回巢穴并进入沉睡。
-
-追踪、庇护、无敌缓冲与沉睡时长均可由 Node 测试直接验证。
+2. `lineOfSight()` 与渲染层共用同一套整数采样规则，避免「隔墙看见」；
+3. `stepWisps()` 按玩家回合推进，返回 `alert` / `move` / `strike` 事件；被击中或撞上玩家时调用 `banish()`，把游魂送回巢穴并进入沉睡；
+4. `attackTarget()` / `resolveAttack()` 结算面前一格的挥刃；`extinguish()` 将游魂标记为永久熄灭，之后的移动、碰撞、渲染与威胁判定都会跳过它；
+5. `isActive()` / `wispAt()` 统一判断游魂是否仍是活着的威胁。
+
+追踪、庇护、无敌缓冲、沉睡时长、攻击方向、墙壁阻挡与永久熄魂均可由 Node 测试直接验证。
+
+### 用户记录数据库
+
+服务器端使用 `server/records-db.js` 提供的轻量 JSON 文档数据库，不使用任何外部依赖：
+
+- 数据文件默认位于 `data/dungeon-records.json`，可用环境变量 `DUNGEON_DB=/path/to/file.json` 覆盖；
+- 启动时读取并清洗损坏、伪造或越界的字段；损坏文件会被保留为 `.corrupt-<timestamp>` 备份；
+- 写入采用「临时文件 + 原子重命名」，避免进程中断造成半写入；
+- 提灯者身份由浏览器生成 `playerId` 与本地令牌，服务器只保存令牌的 SHA-256 哈希；
+- 每局只保存清洗后的字段（分数、用时、深度、碎片、金币、熄魂、挥刃、陷阱、探索度等），最近保留 500 局；玩家聚合统计不会被裁剪；
+- 排行榜按玩家去重：分数榜取每人最佳分数，速度榜只统计通关记录。
+
+REST API：
+
+| 方法 | 路径 | 说明 |
+| --- | --- | --- |
+| `GET` | `/api/health` | 服务健康检查 |
+| `GET` | `/api/stats` | 全服玩家 / 远征 / 碎片 / 金币 / 熄魂汇总 |
+| `GET` | `/api/leaderboard?metric=score\|time&limit=10&playerId=...` | 排行榜与自己的名次 |
+| `POST` | `/api/profiles` | 创建或更新提灯者档案，需要 `id` / `name` / `token` |
+| `GET` | `/api/profiles/:id` | 公开档案、名次与最近 8 局远征 |
+| `POST` | `/api/runs` | 提交一局远征，需要 `playerId` / `token` / `run` / `seed` |
+
+静态服务器只暴露 `index.html`、`css/`、`js/` 与 `assets/`；服务器代码、测试、`package.json` 和数据库文件均不可通过 HTTP 读取。
+
+> 说明：这是一个课程实验用的轻量身份系统。本地令牌能防止同一 `playerId` 被其他浏览器随意改写，但它不是完整的账号 / 密码体系，也不包含邮箱验证、找回密码或多设备登录。若要部署到公网，应在其前面增加 HTTPS、速率限制与真正的认证服务。
 
 ### 渲染
 
 `js/game.js` 使用两层画面：
 
-1. 世界层：按格绘制地板、墙体、装饰、收集物、陷阱、传送门、游魂、玩家与粒子；
-2. 光照层：在离屏 Canvas 中铺一层夜色，再用径向渐变“挖出”灯笼、火把、碎片、游魂与已开启传送门的光；最后叠加暖色辉光与暗角。游魂靠近时，画面边缘会泛起极淡的冷色，顶部状态变为“游魂逼近”。
+1. 世界层：按格绘制地板、墙体、装饰、收集物、陷阱、传送门、游魂、玩家、挥刃弧光与粒子；
+2. 光照层：在离屏 Canvas 中铺一层夜色，再用径向渐变「挖出」灯笼、火把、碎片、游魂、挥刃目标与已开启传送门的光；最后叠加暖色辉光与暗角。游魂靠近时，画面边缘会泛起极淡的冷色，顶部状态变为「游魂逼近」。
 
 桌面端相机保持约 15×10 格的视野跟随玩家；手机竖屏约 7.6 格宽；短横屏使用更宽的视野以适配有限高度。小地图独立绘制并随探索增量更新。
 
 ### 本地存储
 
-- `dungeon-explorer:records`：最佳分数 / 最快通关 / 生涯统计 / 成就解锁时间；
+- `dungeon-explorer:records`：最佳分数 / 最快通关 / 生涯统计 / 成就解锁时间（第二轮存档会自动迁移到 v2）；
+- `dungeon-explorer:profile`：本地提灯者 `id`、令牌与署名；
 - `dungeon-explorer:best`：历史最佳分数（与第一轮存档兼容）；
 - `dungeon-explorer:muted`：音效开关状态。
 
-如果浏览器禁止本地存储，游戏会正常运行，只是不会记住这些数据。档案数据在读取时会经过清洗，损坏或伪造的字段会回退为安全值。
+如果浏览器禁止本地存储，游戏会正常运行，只是不会记住这些数据；服务器档案仍会以当前会话身份工作。档案数据在读取时会经过清洗，损坏或伪造的字段会回退为安全值。
 
 ### 调试钩子
 
-以 `?debug=1` 打开页面时（例如 `http://127.0.0.1:4173/?debug=1`），`window.__dungeon` 会暴露只读状态快照、`isFloor()` 与测试用 `teleport()`，用于课程验收和自动化走查。快照包含真实游魂位置、威胁状态、庇护格、当前档案与成就。正常访问不会启用这个接口，也不影响游戏平衡。
+以 `?debug=1` 打开页面时（例如 `http://127.0.0.1:4173/?debug=1`），`window.__dungeon` 会暴露只读状态快照、`isFloor()`、测试用 `teleport()`、`face()`、`attack()` 与 `profile()`，用于课程验收和自动化走查。快照包含真实游魂位置、威胁状态、庇护格、攻击次数、熄魂数、当前档案与成就。正常访问不会启用这个接口，也不影响游戏平衡。
 
 ---
 

```

**css/style.css** · +474/-3

```diff
--- a/css/style.css
+++ b/css/style.css
@@ -1053,7 +1053,7 @@
 
 .vitals-row {
   display: grid;
-  grid-template-columns: 1fr auto auto;
+  grid-template-columns: 1fr auto auto auto;
   gap: 12px;
   padding: 10px 0;
   border-top: 1px solid rgba(98, 78, 54, 0.2);
@@ -1129,6 +1129,31 @@
   filter: drop-shadow(0 0 4px rgba(247, 194, 104, 0.5));
 }
 
+.slain-value {
+  display: flex;
+  align-items: center;
+  min-height: 19px;
+  gap: 4px;
+  margin-top: 3px;
+  color: #c6a977;
+}
+
+.slain-value .icon {
+  width: 14px;
+  height: 14px;
+  color: #b98a51;
+  filter: drop-shadow(0 0 5px rgba(215, 157, 74, 0.2));
+}
+
+.slain-value strong {
+  color: #e8d3aa;
+  font-family: var(--display);
+  font-size: 14px;
+  font-weight: 500;
+  line-height: 1;
+  font-variant-numeric: tabular-nums;
+}
+
 .objective-card {
   margin-top: 11px;
   padding: 10px 10px 11px;
@@ -1379,6 +1404,51 @@
 .footer-credit b {
   color: #6d5b44;
   font-weight: 600;
+}
+
+.footer-archive {
+  display: inline-flex;
+  align-items: center;
+  gap: 5px;
+  color: #5b5142;
+  letter-spacing: 0.1em;
+  white-space: nowrap;
+}
+
+.footer-archive i {
+  width: 5px;
+  height: 5px;
+  border-radius: 50%;
+  background: #756447;
+  box-shadow: 0 0 5px rgba(117, 100, 71, 0.4);
+  transition: background 200ms ease, box-shadow 200ms ease;
+}
+
+.footer-archive.is-online {
+  color: #7ea991;
+}
+
+.footer-archive.is-online i {
+  background: #70c7a6;
+  box-shadow: 0 0 6px rgba(112, 199, 166, 0.65);
+}
+
+.footer-archive.is-offline {
+  color: #8a6658;
+}
+
+.footer-archive.is-offline i {
+  background: #b2705a;
+  box-shadow: 0 0 6px rgba(178, 112, 90, 0.45);
+}
+
+.footer-archive.is-pending i {
+  animation: archive-pulse 1.4s ease-in-out infinite;
+}
+
+@keyframes archive-pulse {
+  0%, 100% { opacity: 0.35; }
+  50% { opacity: 1; }
 }
 
 /* ---------------------------------------------
@@ -1437,6 +1507,50 @@
 .dpad-center .icon { width: 14px; height: 14px; color: #7c6649; }
 .dpad-right { grid-column: 3; grid-row: 2; }
 .dpad-down { grid-column: 2; grid-row: 3; }
+
+.dpad-attack {
+  display: flex;
+  align-items: center;
+  justify-content: center;
+  flex-direction: column;
+  gap: 1px;
+  border-color: rgba(196, 145, 78, 0.42);
+  border-radius: 50%;
+  background:
+    radial-gradient(circle at 50% 42%, rgba(215, 166, 91, 0.16), transparent 68%),
+    rgba(13, 11, 8, 0.9);
+  color: var(--gold);
+  cursor: pointer;
+  transition: background 120ms ease, color 120ms ease, transform 120ms ease, opacity 120ms ease;
+}
+
+.dpad-attack .icon {
+  width: 16px;
+  height: 16px;
+  color: var(--gold-bright);
+  filter: drop-shadow(0 0 5px rgba(215, 166, 91, 0.35));
+}
+
+.dpad-attack-label {
+  color: #a98b60;
+  font-size: 6px;
+  font-weight: 700;
+  letter-spacing: 0.12em;
+  line-height: 1;
+}
+
+.dpad-attack:active,
+.dpad-attack.is-hit {
+  background:
+    radial-gradient(circle at 50% 42%, rgba(255, 210, 137, 0.3), transparent 70%),
+    rgba(55, 38, 18, 0.95);
+  color: var(--gold-bright);
+  transform: scale(0.93);
+}
+
+.dpad-attack.is-cooling {
+  opacity: 0.5;
+}
 
 .dpad-up span { transform: rotate(45deg) translate(2px, 2px); }
 .dpad-left span { transform: rotate(-45deg) translate(2px, 2px); }
@@ -1916,7 +2030,7 @@
 
 .help-grid {
   display: grid;
-  grid-template-columns: repeat(4, 1fr);
+  grid-template-columns: repeat(3, 1fr);
   gap: 9px;
   margin: 18px 0;
 }
@@ -2448,6 +2562,354 @@
 }
 
 /* ---------------------------------------------
+   Remote archive / leaderboards
+   --------------------------------------------- */
+
+.archive-panel {
+  margin-top: 16px;
+  padding: 11px 12px 12px;
+  border: 1px solid rgba(124, 97, 63, 0.28);
+  background:
+    linear-gradient(135deg, rgba(99, 76, 45, 0.06), transparent 58%),
+    rgba(8, 7, 5, 0.3);
+}
+
+.archive-panel-head {
+  display: flex;
+  align-items: center;
+  justify-content: space-between;
+  gap: 10px;
+  padding-bottom: 8px;
+  border-bottom: 1px solid rgba(109, 88, 61, 0.22);
+  color: #8d7c65;
+  font-size: 8px;
+  font-weight: 700;
+  letter-spacing: 0.18em;
+  text-transform: uppercase;
+}
+
+.archive-panel-head > span:first-child {
+  display: inline-flex;
+  align-items: center;
+  gap: 6px;
+}
+
+.archive-panel-head .icon {
+  width: 12px;
+  height: 12px;
+  color: #9d8158;
+}
+
+.archive-chip {
+  padding: 2px 7px;
+  border: 1px solid rgba(126, 169, 145, 0.36);
+  color: #82a68f;
+  font-size: 7px;
+  letter-spacing: 0.12em;
+}
+
+.archive-chip.is-online {
+  border-color: rgba(112, 199, 166, 0.45);
+  color: #8fd0b8;
+  background: rgba(88, 173, 142, 0.08);
+}
+
+.archive-chip.is-offline {
+  border-color: rgba(178, 112, 90, 0.4);
+  color: #bd8572;
+  background: rgba(178, 112, 90, 0.06);
+}
+
+.archive-chip.is-pending {
+  border-color: rgba(180, 147, 92, 0.4);
+  color: #b5a078;
+}
+
+.archive-note {
+  margin: 8px 0 0;
+  color: #776a58;
+  font-size: 8px;
+  line-height: 1.55;
+}
+
+.archive-note.is-offline {
+  color: #a17260;
+}
+
+.archive-note.is-online {
+  color: #7c9f8d;
+}
+
+.profile-form {
+  display: flex;
+  align-items: flex-end;
+  gap: 8px;
+  margin-top: 10px;
+}
+
+.profile-field {
+  flex: 1;
+  min-width: 0;
+}
+
+.profile-field label {
+  display: block;
+  margin-bottom: 4px;
+  color: #756754;
+  font-size: 7px;
+  font-weight: 700;
+  letter-spacing: 0.16em;
+  text-transform: uppercase;
+}
+
+.profile-field input {
+  width: 100%;
+  min-height: 32px;
+  padding: 0 10px;
+  border: 1px solid rgba(124, 97, 63, 0.42);
+  border-radius: 0;
+  background: rgba(7, 6, 5, 0.58);
+  color: #e3d6be;
+  font-family: var(--sans);
+  font-size: 10px;
+  letter-spacing: 0.03em;
+  outline: none;
+  transition: border-color 160ms ease, background 160ms ease;
+}
+
+.profile-field input::placeholder {
+  color: #665b4b;
+}
+
+.profile-field input:focus {
+  border-color: rgba(215, 166, 91, 0.62);
+  background: rgba(13, 11, 8, 0.72);
+}
+
+.btn-compact {
+  flex: 0 0 auto;
+  min-height: 32px;
+  padding: 0 13px;
+  font-size: 8px;
+  letter-spacing: 0.08em;
+}
+
+.archive-identity {
+  margin: 8px 0 0;
+  color: #6e6150;
+  font-size: 7.5px;
+  letter-spacing: 0.03em;
+}
+
+.archive-identity b {
+  color: #a68d64;
+  font-family: var(--display);
+  font-size: 8.5px;
+  font-weight: 500;
+  letter-spacing: 0.06em;
+}
+
+.archive-short-hint {
+  margin-left: 8px;
+  color: #5f5546;
+  font-size: 7px;
+}
+
+.archive-summary {
+  display: flex;
+  flex-wrap: wrap;
+  align-items: center;
+  justify-content: space-between;
+  gap: 6px 12px;
+  margin-top: 8px;
+  padding-top: 8px;
+  border-top: 1px solid rgba(109, 88, 61, 0.18);
+  color: #897a63;
+  font-size: 7.5px;
+  letter-spacing: 0.03em;
+}
+
+.archive-summary span:last-child {
+  color: #b09970;
+}
+
+.leaderboard-grid {
+  display: grid;
+  grid-template-columns: repeat(2, minmax(0, 1fr));
+  gap: 8px;
+  margin-top: 9px;
+}
+
+.leaderboard-panel,
+.recent-runs-panel {
+  padding: 8px 9px;
+  border: 1px solid rgba(109, 88, 61, 0.22);
+  background: rgba(7, 6, 5, 0.28);
+}
+
+.leaderboard-head {
+  display: flex;
+  align-items: center;
+  justify-content: space-between;
+  gap: 8px;
+  color: #84745d;
+  font-size: 7px;
+  font-weight: 700;
+  letter-spacing: 0.14em;
+  text-transform: uppercase;
+}
+
+.leaderboard-myrank {
+  color: var(--gold);
+  font-size: 7px;
+  font-weight: 600;
+  letter-spacing: 0.06em;
+  text-transform: none;
+}
+
+.leaderboard-list,
+.recent-runs {
+  display: flex;
+  flex-direction: column;
+  gap: 2px;
+  margin: 7px 0 0;
+  padding: 0;
+  list-style: none;
+}
+
+.leaderboard-row {
+  display: grid;
+  grid-template-columns: 17px minmax(0, 1fr) auto;
+  align-items: center;
+  gap: 6px;
+  padding: 4px 5px;
+  border-left: 1px solid transparent;
+  color: #9b8d77;
+  font-size: 8px;
+}
+
+.leaderboard-row.is-you {
+  border-left-color: rgba(215, 166, 91, 0.55);
+  background: rgba(215, 166, 91, 0.055);
+  color: #d6c3a2;
+}
+
+.leaderboard-rank {
+  color: #7c6a50;
+  font-family: var(--display);
+  font-size: 9px;
+  text-align: center;
+}
+
+.leaderboard-row:first-child .leaderboard-rank {
+  color: var(--gold-bright);
+}
+
+.leaderboard-name {
+  overflow: hidden;
+  text-overflow: ellipsis;
+  white-space: nowrap;
+}
+
+.leaderboard-value {
+  color: #cdb488;
+  font-variant-numeric: tabular-nums;
+  white-space: nowrap;
+}
+
+.leaderboard-empty {
+  padding: 10px 4px;
+  color: #685d4d;
+  font-size: 8px;
+  line-height: 1.5;
+  text-align: center;
+}
+
+.recent-runs-panel {
+  margin-top: 8px;
+}
+
+.recent-run {
+  display: grid;
+  grid-template-columns: 30px 38px minmax(0, 1fr) auto;
+  align-items: center;
+  gap: 6px;
+  padding: 4px 2px;
+  border-top: 1px solid rgba(109, 88, 61, 0.12);
+  color: #8b7d68;
+  font-size: 7.5px;
+}
+
+.recent-run:first-child {
+  border-top: 0;
+}
+
+.recent-run-state {
+  color: #9c8060;
+  font-weight: 700;
+  letter-spacing: 0.06em;
+}
+
+.recent-run.is-victory .recent-run-state {
+  color: #7eb9a4;
+}
+
+.recent-run.is-defeat .recent-run-state {
+  color: #a37160;
+}
+
+.recent-run-depth {
+  color: #746754;
+}
+
+.recent-run-score {
+  color: #cbb284;
+  font-variant-numeric: tabular-nums;
+  text-align: right;
+}
+
+.recent-run-date {
+  color: #5f5546;
+  font-size: 6.8px;
+  white-space: nowrap;
+}
+
+.archive-actions {
+  display: flex;
+  justify-content: flex-end;
+  margin-top: 8px;
+}
+
+.archive-actions .btn {
+  min-height: 28px;
+}
+
+.end-sync {
+  margin: 9px 0 0;
+  color: #7e705c;
+  font-size: 8px;
+  letter-spacing: 0.03em;
+  text-align: center;
+}
+
+.end-sync.is-pending {
+  color: #a8956f;
+}
+
+.end-sync.is-online {
+  color: #7fb39c;
+}
+
+.end-sync.is-offline {
+  color: #a17260;
+}
+
+.help-card:nth-child(5) .help-card-icon {
+  border-color: rgba(215, 166, 91, 0.42);
+  color: #d8ad6a;
+}
+
+/* ---------------------------------------------
    End-screen additions
    --------------------------------------------- */
 
@@ -2537,6 +2999,7 @@
   .brand-title { font-size: 17px; }
   .button-label { display: none; }
   .icon-button { width: 32px; padding: 6px; }
+  .footer-archive { display: none; }
   .minimap-frame { height: 122px; }
   .objective-card > p { display: none; }
   .objective-card > strong { margin-bottom: 9px; }
@@ -2609,6 +3072,11 @@
   .records-stats { grid-template-columns: repeat(2, 1fr); }
   .record-stat:nth-child(3) { border-left: 0; border-top: 1px solid rgba(115, 91, 60, 0.2); }
   .record-stat:nth-child(4) { border-top: 1px solid rgba(115, 91, 60, 0.2); }
+  .leaderboard-grid { grid-template-columns: 1fr; }
+  .profile-form { align-items: stretch; }
+  .archive-summary { flex-direction: column; align-items: flex-start; }
+  .recent-run { grid-template-columns: 28px 34px minmax(0, 1fr) auto; }
+  .archive-short-hint { display: none; }
   .achievement-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
   .records-modal .modal-actions .btn { flex: 1; }
   .end-stats { grid-template-columns: repeat(2, 1fr); }
@@ -2636,6 +3104,9 @@
   .end-screen h2 { font-size: 30px; }
   .end-score-value { font-size: 32px; }
   .end-emblem { width: 54px; height: 54px; margin-bottom: 16px; }
+  .profile-form { flex-direction: column; align-items: stretch; }
+  .profile-form .btn-compact { width: 100%; }
+  .archive-panel { padding: 9px 9px 10px; }
   .achievement-grid { grid-template-columns: 1fr; }
   .achievement-card { padding: 9px; }
   .pause-emblem { width: 48px; height: 48px; margin-bottom: 14px; }
@@ -2747,7 +3218,7 @@
   }
   .modal-header { padding-bottom: 10px; }
   .modal-header h2 { font-size: 24px; }
-  .help-grid { grid-template-columns: repeat(4, 1fr); margin: 11px 0; gap: 7px; }
+  .help-grid { grid-template-columns: repeat(5, 1fr); margin: 11px 0; gap: 7px; }
   .help-card { padding: 9px; }
   .help-card-icon { width: 24px; height: 24px; margin-bottom: 6px; }
   .help-card p { line-height: 1.5; }

```

**index.html** · +29/-5

```diff
--- a/index.html
+++ b/index.html
@@ -4,7 +4,7 @@
   <meta charset="UTF-8">
   <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
   <meta name="theme-color" content="#0b0a08">
-  <meta name="description" content="Dungeon Explorer 迷宫寻宝游戏：提灯深入程序生成的余烬地窟，寻回三枚碎片并找到传送门。">
+  <meta name="description" content="Dungeon Explorer 迷宫寻宝游戏：提灯深入程序生成的余烬地窟，挥刃熄魂、收集碎片、同步远征档案。">
   <title>Dungeon Explorer · 迷宫寻宝</title>
   <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='8' fill='%230b0907'/%3E%3Cpath d='M32 8c8 10 14 15 14 24a14 14 0 0 1-28 0c0-9 6-14 14-24Z' fill='%23d7a65b'/%3E%3Cpath d='M32 23c4 5 6 8 6 12a6 6 0 0 1-12 0c0-4 2-7 6-12Z' fill='%23fff3d0'/%3E%3Cpath d='M19 54h26' stroke='%23d7a65b' stroke-width='3' stroke-linecap='round'/%3E%3C/svg%3E">
   <link rel="preload" href="assets/fonts/cinzel-latin.woff2" as="font" type="font/woff2" crossorigin>
@@ -107,6 +107,17 @@
         <path d="m3 5.6 5.8-2 6.4 2 5.8-2v14.8l-5.8 2-6.4-2-5.8 2V5.6Z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/>
         <path d="M8.8 3.6v14.8M15.2 5.6v14.8" fill="none" stroke="currentColor" stroke-width="1.2" opacity=".6"/>
         <path d="m10.6 9.4 1.4-1.9 1.4 1.9-1.4 1.9-1.4-1.9Z" fill="currentColor"/>
+      </symbol>
+      <symbol id="i-blade" viewBox="0 0 24 24">
+        <path d="M19.8 2.1 18 8.5l-7.4 7.4-2.5-2.5 7.4-7.4 4.3-3.9Z" fill="currentColor"/>
+        <path d="m7.2 14.2 2.6 2.6-1.5 1.5-1.1-1.1-1.1 1.1-1.5-1.5 1.1-1.1-1.1-1.1 1.5-1.5 1.1 1.1Z" fill="currentColor" opacity=".65"/>
+        <path d="m4.6 19.4 1.6-1.6" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-archive" viewBox="0 0 24 24">
+        <ellipse cx="12" cy="5.4" rx="7.4" ry="3.1" fill="none" stroke="currentColor" stroke-width="1.4"/>
+        <path d="M4.6 5.4v6c0 1.7 3.3 3.1 7.4 3.1s7.4-1.4 7.4-3.1v-6" fill="none" stroke="currentColor" stroke-width="1.4"/>
+        <path d="M4.6 11.4v6c0 1.7 3.3 3.1 7.4 3.1s7.4-1.4 7.4-3.1v-6" fill="none" stroke="currentColor" stroke-width="1.4"/>
+        <path d="M8.2 8.8c1 .6 2.3.9 3.8.9s2.8-.3 3.8-.9M8.2 14.8c1 .6 2.3.9 3.8.9s2.8-.3 3.8-.9" fill="none" stroke="currentColor" stroke-width="1" opacity=".55"/>
       </symbol>
     </defs>
   </svg>
@@ -164,7 +175,7 @@
           <span class="frame-corner corner-tr" aria-hidden="true"></span>
           <span class="frame-corner corner-bl" aria-hidden="true"></span>
           <span class="frame-corner corner-br" aria-hidden="true"></span>
-          <canvas id="gameCanvas" role="img" tabindex="0" aria-label="迷宫游戏画面。使用方向键或 WASD 移动探险者，收集三枚余烬碎片后进入传送门。"></canvas>
+          <canvas id="gameCanvas" role="img" tabindex="0" aria-label="迷宫游戏画面。使用方向键或 WASD 移动探险者，按 J 或空格挥刃，收集三枚余烬碎片后进入传送门。"></canvas>
           <div class="board-topline">
             <span class="board-location">
               <span class="board-depth">DEPTH <b id="boardDepth">I</b></span>
@@ -200,6 +211,8 @@
           <div class="control-hints" aria-label="操作提示">
             <span class="hint-item"><span class="keycap">W</span><span class="keycap">A</span><span class="keycap">S</span><span class="keycap">D</span><span class="hint-text">移动</span></span>
             <span class="hint-divider" aria-hidden="true"></span>
+            <span class="hint-item"><span class="keycap">J</span><span class="hint-text">挥刃</span></span>
+            <span class="hint-divider" aria-hidden="true"></span>
             <span class="hint-item"><span class="keycap wide">P</span><span class="hint-text">暂停</span></span>
           </div>
         </div>
@@ -236,6 +249,13 @@
               <span class="micro-label">碎片</span>
               <div class="shard-pips" id="shardPips" aria-label="已收集 0 / 3 枚碎片"></div>
             </div>
+            <div class="vital slain-vital">
+              <span class="micro-label">熄魂</span>
+              <div class="slain-value" aria-label="已熄灭游魂数">
+                <svg class="icon"><use href="#i-blade"></use></svg>
+                <strong id="slainValue">0</strong>
+              </div>
+            </div>
           </div>
 
           <div class="objective-card">
@@ -278,15 +298,18 @@
     </main>
 
     <footer class="footer">
-      <span class="footer-controls"><svg class="icon"><use href="#i-key"></use></svg> WASD / 方向键移动 <span class="footer-sep">·</span> 长按连续移动 <span class="footer-sep">·</span> ESC 暂停 <span class="footer-sep">·</span> V 档案</span>
-      <span class="footer-credit">PROCEDURAL CATACOMBS <span class="footer-sep">·</span> SEED <b id="footerSeed">—</b></span>
+      <span class="footer-controls"><svg class="icon"><use href="#i-key"></use></svg> WASD / 方向键移动 <span class="footer-sep">·</span> J / 空格挥刃 <span class="footer-sep">·</span> 长按连续移动 <span class="footer-sep">·</span> ESC 暂停 <span class="footer-sep">·</span> V 档案</span>
+      <span class="footer-credit"><span class="footer-archive" id="archiveStatus"><i aria-hidden="true"></i><span id="archiveStatusText">地窟档案 · 连接中</span></span> <span class="footer-sep">·</span> PROCEDURAL CATACOMBS <span class="footer-sep">·</span> SEED <b id="footerSeed">—</b></span>
     </footer>
   </div>
 
   <div class="mobile-controls" id="mobileControls" aria-label="触屏方向键">
     <button type="button" class="dpad-button dpad-up" data-move="up" aria-label="向上移动"><span></span></button>
     <button type="button" class="dpad-button dpad-left" data-move="left" aria-label="向左移动"><span></span></button>
-    <div class="dpad-center" aria-hidden="true"><svg class="icon"><use href="#i-torch"></use></svg></div>
+    <button type="button" class="dpad-center dpad-attack" id="attackButton" aria-label="挥动余烬之刃">
+      <svg class="icon"><use href="#i-blade"></use></svg>
+      <span class="dpad-attack-label">挥刃</span>
+    </button>
     <button type="button" class="dpad-button dpad-right" data-move="right" aria-label="向右移动"><span></span></button>
     <button type="button" class="dpad-button dpad-down" data-move="down" aria-label="向下移动"><span></span></button>
   </div>
@@ -308,6 +331,7 @@
   <script src="js/maze.js" defer></script>
   <script src="js/entities.js" defer></script>
   <script src="js/progress.js" defer></script>
+  <script src="js/api.js" defer></script>
   <script src="js/audio.js" defer></script>
   <script src="js/game.js" defer></script>
 </body>

```

**js/api.js** · +184/-0

```diff
--- /dev/null
+++ b/js/api.js
@@ -0,0 +1,184 @@
+/*
+ * Dungeon Explorer — tiny browser client for the records archive API.
+ * Dependency-free and injectable (fetch/timeout) so the Node tests can drive
+ * it with a fake transport.
+ */
+(function (root, factory) {
+  const api = factory();
+  if (typeof module === "object" && module.exports) module.exports = api;
+  if (root) root.DungeonApi = api;
+})(typeof globalThis !== "undefined" ? globalThis : this, function () {
+  "use strict";
+
+  const root = typeof globalThis !== "undefined" ? globalThis : this;
+  const DEFAULT_NAME = "无名提灯者";
+  const MAX_NAME_LENGTH = 18;
+  const DEFAULT_TIMEOUT = 6000;
+
+  function sanitizeName(value) {
+    const text = String(value === undefined || value === null ? "" : value)
+      .replace(/[\u0000-\u001f\u007f]/g, " ")
+      .replace(/[<>&"'`]/g, "")
+      .replace(/\s+/g, " ")
+      .trim()
+      .slice(0, MAX_NAME_LENGTH);
+    return text || DEFAULT_NAME;
+  }
+
+  function randomHex(byteLength) {
+    const bytes = new Uint8Array(byteLength);
+    const cryptoApi = root.crypto || (typeof crypto !== "undefined" ? crypto : null);
+    if (cryptoApi && typeof cryptoApi.getRandomValues === "function") {
+      cryptoApi.getRandomValues(bytes);
+    } else {
+      for (let i = 0; i < bytes.length; i += 1) bytes[i] = Math.floor(Math.random() * 256);
+    }
+    return Array.prototype.map
+      .call(bytes, function (byte) {
+        return byte.toString(16).padStart(2, "0");
+      })
+      .join("");
+  }
+
+  function generateIdentity() {
+    return {
+      id: "p_" + randomHex(8),
+      token: randomHex(16)
+    };
+  }
+
+  function createClient(options) {
+    const opts = options || {};
+    const baseUrl = String(opts.baseUrl || "").replace(/\/+$/, "");
+    const timeout = Math.max(500, Number(opts.timeout) || DEFAULT_TIMEOUT);
+    const fetchImpl =
+      opts.fetch ||
+      (typeof root.fetch === "function" ? root.fetch.bind(root) : null);
+
+    function request(path, config) {
+      if (!fetchImpl) {
+        return Promise.reject(makeError("fetch_unavailable", "Fetch is not available in this browser.", 0));
+      }
+      const settings = config || {};
+      const controller =
+        typeof root.AbortController === "function" && settings.signal === undefined
+          ? new root.AbortController()
+          : null;
+      const signal = settings.signal || (controller ? controller.signal : undefined);
+      let timer = 0;
+      if (controller) {
+        timer = root.setTimeout(function () {
+          controller.abort();
+        }, timeout);
+      }
+
+      const requestOptions = {
+        method: settings.method || "GET",
+        headers: { Accept: "application/json" }
+      };
+      if (settings.body !== undefined) {
+        requestOptions.headers["Content-Type"] = "application/json";
+        requestOptions.body = JSON.stringify(settings.body);
+      }
+      if (signal) requestOptions.signal = signal;
+
+      return Promise.resolve()
+        .then(function () {
+          return fetchImpl(baseUrl + path, requestOptions);
+        })
+        .then(function (response) {
+          return Promise.resolve(response.text()).then(function (text) {
+            let payload = null;
+            if (text) {
+              try {
+                payload = JSON.parse(text);
+              } catch (error) {
+                payload = { raw: text };
+              }
+            }
+            if (!response.ok) {
+              const code = payload && payload.error ? payload.error : "http_" + response.status;
+              const message =
+                payload && payload.message
+                  ? payload.message
+                  : "The records archive rejected the request.";
+              throw makeError(code, message, response.status, payload);
+            }
+            return payload === null ? {} : payload;
+          });
+        })
+        .catch(function (error) {
+          if (error && error.name === "AbortError") {
+            throw makeError("timeout", "The records archive did not answer in time.", 0);
+          }
+          if (error && error.code) throw error;
+          throw makeError("network_error", "Could not reach the records archive.", 0, null, error);
+        })
+        .finally(function () {
+          if (timer) root.clearTimeout(timer);
+        });
+    }
+
+    return {
+      baseUrl: baseUrl,
+      health: function () {
+        return request("/api/health");
+      },
+      stats: function () {
+        return request("/api/stats");
+      },
+      leaderboard: function (query) {
+        const source = query || {};
+        const params = [];
+        params.push("metric=" + encodeURIComponent(source.metric === "time" ? "time" : "score"));
+        params.push("limit=" + encodeURIComponent(String(source.limit || 10)));
+        if (source.playerId) params.push("playerId=" + encodeURIComponent(source.playerId));
+        return request("/api/leaderboard?" + params.join("&"));
+      },
+      getProfile: function (playerId) {
+        return request("/api/profiles/" + encodeURIComponent(String(playerId || "")));
+      },
+      saveProfile: function (input) {
+        const source = input || {};
+        return request("/api/profiles", {
+          method: "POST",
+          body: {
+            id: source.id,
+            name: sanitizeName(source.name),
+            token: source.token
+          }
+        });
+      },
+      submitRun: function (input) {
+        const source = input || {};
+        return request("/api/runs", {
+          method: "POST",
+          body: {
+            playerId: source.playerId,
+            token: source.token,
+            run: source.run || {},
+            seed: source.seed
+          }
+        });
+      }
+    };
+  }
+
+  function makeError(code, message, status, payload, cause) {
+    const error = new Error(message);
+    error.name = "DungeonApiError";
+    error.code = code;
+    error.status = status || 0;
+    error.payload = payload || null;
+    if (cause) error.cause = cause;
+    return error;
+  }
+
+  return {
+    DEFAULT_NAME: DEFAULT_NAME,
+    MAX_NAME_LENGTH: MAX_NAME_LENGTH,
+    createClient: createClient,
+    generateIdentity: generateIdentity,
+    sanitizeName: sanitizeName
+  };
+});

```

**js/audio.js** · +41/-0

```diff
--- a/js/audio.js
+++ b/js/audio.js
@@ -311,6 +311,47 @@
       this._noise(0.32, { filter: "lowpass", frequency: 1200, endFrequency: 160, volume: 0.11, when: now });
       this._tone(95, 0.38, { type: "sawtooth", volume: 0.06, endFrequency: 42, filterFrequency: 380, when: now });
       this._tone(190, 0.1, { type: "square", volume: 0.024, endFrequency: 80, when: now });
+    }
+
+    blade() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.16, {
+        filter: "bandpass",
+        frequency: 2600,
+        endFrequency: 900,
+        q: 1.1,
+        volume: 0.026,
+        when: now
+      });
+      this._tone(720, 0.18, {
+        type: "triangle",
+        volume: 0.018,
+        endFrequency: 1240,
+        filterFrequency: 5200,
+        when: now
+      });
+    }
+
+    wispSlain() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.34, {
+        filter: "highpass",
+        frequency: 1900,
+        endFrequency: 5200,
+        volume: 0.014,
+        when: now
+      });
+      [329.63, 493.88, 659.25, 987.77].forEach((freq, i) => {
+        this._tone(freq, 0.42, {
+          type: "sine",
+          volume: 0.02 - i * 0.002,
+          when: now + i * 0.045,
+          attack: 0.012,
+          filterFrequency: 3600
+        });
+      });
     }
 
     wispWhisper() {

```

**js/entities.js** · +74/-2

```diff
--- a/js/entities.js
+++ b/js/entities.js
@@ -22,6 +22,7 @@
   const CHASE_RANGE = 7;
   const WAKE_LOCK = 14;
   const BANISH_SECONDS = 6;
+  const ATTACK_RANGE = 1;
 
   function key(x, y) {
     return x + "," + y;
@@ -131,24 +132,34 @@
       alerted: false,
       lastSeenTick: -1000,
       dormantUntil: 0,
+      slain: false,
       strikes: 0
     };
   }
 
   function isDormant(wisp, now) {
     return wisp.dormantUntil > (now || 0);
+  }
+
+  /**
+   * A wisp is a live threat only while it has not been extinguished by the
+   * explorer's blade and is not sleeping off a banishment.
+   */
+  function isActive(wisp, now) {
+    return Boolean(wisp) && !wisp.slain && !isDormant(wisp, now);
   }
 
   function wispAt(wisps, x, y, now) {
     if (!wisps) return null;
     for (let i = 0; i < wisps.length; i += 1) {
       const wisp = wisps[i];
-      if (!isDormant(wisp, now) && wisp.x === x && wisp.y === y) return wisp;
+      if (isActive(wisp, now) && wisp.x === x && wisp.y === y) return wisp;
     }
     return null;
   }
 
   function banish(wisp, now, seconds) {
+    if (wisp.slain) return wisp;
     wisp.x = wisp.home.x;
     wisp.y = wisp.home.y;
     wisp.renderX = wisp.x;
@@ -157,6 +168,62 @@
     wisp.lastY = wisp.y;
     wisp.alerted = false;
     wisp.dormantUntil = (now || 0) + (seconds === undefined ? BANISH_SECONDS : seconds);
+    return wisp;
+  }
+
+  /**
+   * Permanently ends a wisp for the current floor. Unlike a banishment it does
+   * not return to its lair and will never wake again, so the blade is a real
+   * answer to the dungeon's hunters rather than a temporary reset.
+   */
+  function extinguish(wisp, now) {
+    if (!wisp) return false;
+    wisp.slain = true;
+    wisp.alerted = false;
+    wisp.dormantUntil = Number.POSITIVE_INFINITY;
+    wisp.lastSeenTick = -1000;
+    return true;
+  }
+
+  /**
+   * The tile directly in front of the explorer, following the same facing
+   * convention as the renderer. Range is one orthogonal step.
+   */
+  function attackTarget(player) {
+    const facing = player && player.facing;
+    let dx = 0;
+    let dy = 1;
+    if (facing === "up") dy = -1;
+    else if (facing === "right") {
+      dx = 1;
+      dy = 0;
+    } else if (facing === "left") {
+      dx = -1;
+      dy = 0;
+    } else if (facing === "down") {
+      dy = 1;
+    }
+    const origin = player || { x: 0, y: 0 };
+    return { x: origin.x + dx * ATTACK_RANGE, y: origin.y + dy * ATTACK_RANGE };
+  }
+
+  /**
+   * Resolve one blade swing. Walls and empty floor are misses; an awake wisp
+   * standing on the target tile is extinguished. Returns a small result object
+   * so the renderer and UI can react without duplicating rules.
+   */
+  function resolveAttack(wisps, context) {
+    const ctx = context || {};
+    const target = attackTarget(ctx.player);
+    if (!isFloor(ctx.grid, target.x, target.y)) {
+      return { hit: false, reason: "wall", target: target, wisp: null };
+    }
+    const wisp = wispAt(wisps, target.x, target.y, ctx.now || 0);
+    if (!wisp) {
+      return { hit: false, reason: "empty", target: target, wisp: null };
+    }
+    extinguish(wisp, ctx.now || 0);
+    return { hit: true, reason: "wisp", target: target, wisp: wisp };
   }
 
   function wanderStep(wisp, grid, safe, context) {
@@ -209,7 +276,7 @@
     });
 
     wisps.forEach(function (wisp) {
-      if (isDormant(wisp, now)) return;
+      if (wisp.slain || isDormant(wisp, now)) return;
       if (tick % wisp.speed !== 0) return;
 
       const playerSafe = Boolean(safe && safe.has(key(player.x, player.y)));
@@ -281,14 +348,19 @@
   return {
     CHASE_RANGE: CHASE_RANGE,
     BANISH_SECONDS: BANISH_SECONDS,
+    ATTACK_RANGE: ATTACK_RANGE,
     createWisp: createWisp,
     stepWisps: stepWisps,
     findPath: findPath,
     lineOfSight: lineOfSight,
     isFloor: isFloor,
     isDormant: isDormant,
+    isActive: isActive,
     wispAt: wispAt,
     banish: banish,
+    extinguish: extinguish,
+    attackTarget: attackTarget,
+    resolveAttack: resolveAttack,
     distance: distance,
     key: key
   };

```

**js/game.js** · +691/-13

```diff
--- a/js/game.js
+++ b/js/game.js
@@ -8,6 +8,9 @@
   const mazeApi = window.DungeonMaze;
   const entitiesApi = window.DungeonEntities;
   const progressApi = window.DungeonProgress;
+  const apiClient = window.DungeonApi
+    ? window.DungeonApi.createClient({ baseUrl: "", timeout: 6500 })
+    : null;
   const board = document.getElementById("gameCanvas");
   if (!mazeApi || !board) {
     console.error("Dungeon Explorer could not start: maze module or canvas missing.");
@@ -51,6 +54,10 @@
     hearts: $("hearts"),
     timeValue: $("timeValue"),
     shardPips: $("shardPips"),
+    slainValue: $("slainValue"),
+    attackButton: $("attackButton"),
+    archiveStatus: $("archiveStatus"),
+    archiveStatusText: $("archiveStatusText"),
     objectiveCount: $("objectiveCount"),
     objectiveTitle: $("objectiveTitle"),
     objectiveDesc: $("objectiveDesc"),
@@ -68,6 +75,9 @@
 
   const BEST_KEY = "dungeon-explorer:best";
   const RECORDS_KEY = "dungeon-explorer:records";
+  const PROFILE_KEY = "dungeon-explorer:profile";
+  const ATTACK_COOLDOWN = 0.5;
+  const ATTACK_ANIM = 0.28;
   const REDUCED_MOTION = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
   const MOBILE_QUERY = window.matchMedia ? window.matchMedia("(max-width: 820px)") : { matches: false };
 
@@ -93,6 +103,8 @@
         shardsComplete: noop,
         potion: noop,
         trap: noop,
+        blade: noop,
+        wispSlain: noop,
         portal: noop,
         floorClear: noop,
         death: noop,
@@ -129,14 +141,23 @@
     goldCollected: 0,
     damageTaken: 0,
     wispHits: 0,
+    wispsSlain: 0,
+    attacks: 0,
     trapsTriggered: 0,
     floorsCleared: 0,
     deepest: 1,
     maxExplored: 0,
     moves: 0,
+    turns: 0,
     elapsed: 0,
     exitOpen: false,
     clock: 0,
+    attackAnim: 0,
+    attackDir: "down",
+    attackTarget: { x: 0, y: 0 },
+    attackReadyAt: 0,
+    attackCooldownTimer: 0,
+    attackTipShown: false,
     particles: [],
     dust: [],
     held: new Map(),
@@ -155,6 +176,11 @@
     helpReturn: "menu",
     recordsReturn: "menu",
     runUnlocks: [],
+    syncStarted: false,
+    syncToken: null,
+    lastSync: null,
+    endSyncText: "",
+    endSyncTone: "",
     lastMapDraw: 0,
     lastHudTick: 0,
     lastBumpAt: 0,
@@ -181,6 +207,16 @@
   let lightCtx = lightCanvas.getContext("2d");
   let records = loadRecords();
   let best = Math.max(records.bestScore, readBest());
+  let playerProfile = loadProfile();
+  const archive = {
+    online: false,
+    known: false,
+    profile: null,
+    stats: null,
+    lastError: null
+  };
+  let profileRequest = null;
+  let archiveRefreshToken = 0;
 
   /* ------------------------------------------------------------------ */
   /* Small helpers                                                      */
@@ -239,6 +275,365 @@
     if (records.bestScore > 0) writeBest(records.bestScore);
   }
 
+  function fallbackIdentity() {
+    const hex = function (length) {
+      let text = "";
+      for (let i = 0; i < length; i += 1) text += Math.floor(Math.random() * 16).toString(16);
+      return text;
+    };
+    return { id: "p_" + hex(16), token: hex(32) };
+  }
+
+  function loadProfile() {
+    let raw = null;
+    try {
+      raw = JSON.parse(window.localStorage.getItem(PROFILE_KEY) || "null");
+    } catch (error) {
+      raw = null;
+    }
+    const source = raw && typeof raw === "object" ? raw : {};
+    const validId = typeof source.id === "string" && /^[A-Za-z0-9_-]{6,64}$/.test(source.id);
+    const validToken = typeof source.token === "string" && source.token.length >= 16;
+    let identity;
+    if (validId && validToken) {
+      identity = { id: source.id, token: source.token };
+    } else if (window.DungeonApi) {
+      identity = window.DungeonApi.generateIdentity();
+    } else {
+      identity = fallbackIdentity();
+    }
+    const fallbackName = "提灯者-" + identity.id.slice(-4).toUpperCase();
+    const name = window.DungeonApi
+      ? window.DungeonApi.sanitizeName(source.name || fallbackName)
+      : String(source.name || fallbackName).slice(0, 18);
+    const profile = { id: identity.id, token: identity.token, name: name };
+    if (!raw || source.id !== profile.id || source.token !== profile.token || source.name !== profile.name) {
+      persistProfile(profile);
+    }
+    return profile;
+  }
+
+  function persistProfile(profile) {
+    try {
+      window.localStorage.setItem(
+        PROFILE_KEY,
+        JSON.stringify({ id: profile.id, token: profile.token, name: profile.name })
+      );
+    } catch (error) {
+      /* The archive still works for this session. */
+    }
+  }
+
+  function updateArchiveStatus(text, tone) {
+    if (!ui.archiveStatus || !ui.archiveStatusText) return;
+    ui.archiveStatus.classList.remove("is-online", "is-offline", "is-pending");
+    if (tone) ui.archiveStatus.classList.add("is-" + tone);
+    ui.archiveStatusText.textContent = text;
+  }
+
+  function archiveChip(text, tone) {
+    const chip = ui.overlayContent && ui.overlayContent.querySelector("#archiveStatusChip");
+    if (!chip) return;
+    chip.textContent = text;
+    chip.className = "archive-chip" + (tone ? " is-" + tone : "");
+  }
+
+  function probeArchive() {
+    if (!apiClient) {
+      updateArchiveStatus("地窟档案 · 离线", "offline");
+      return Promise.resolve(false);
+    }
+    updateArchiveStatus("地窟档案 · 连接中", "pending");
+    return apiClient
+      .stats()
+      .then(function (data) {
+        archive.online = true;
+        archive.known = true;
+        archive.stats = data.stats || null;
+        archive.lastError = null;
+        updateArchiveStatus("地窟档案 · 在线", "online");
+        return true;
+      })
+      .catch(function (error) {
+        archive.online = false;
+        archive.lastError = error;
+        updateArchiveStatus("地窟档案 · 离线", "offline");
+        return false;
+      });
+  }
+
+  function ensureProfile(force) {
+    if (!apiClient) return Promise.reject(new Error("api_unavailable"));
+    if (!force && archive.profile && archive.profile.id === playerProfile.id) {
+      return Promise.resolve(archive.profile);
+    }
+    if (profileRequest) return profileRequest;
+    profileRequest = apiClient
+      .saveProfile(playerProfile)
+      .then(function (result) {
+        archive.online = true;
+        archive.known = true;
+        archive.lastError = null;
+        archive.profile = result.profile;
+        updateArchiveStatus("地窟档案 · 在线", "online");
+        return archive.profile;
+      })
+      .catch(function (error) {
+        archive.online = false;
+        archive.lastError = error;
+        updateArchiveStatus("地窟档案 · 离线", "offline");
+        throw error;
+      })
+      .finally(function () {
+        profileRequest = null;
+      });
+    return profileRequest;
+  }
+
+  function escapeHtml(value) {
+    return String(value === undefined || value === null ? "" : value).replace(/[&<>"']/g, function (char) {
+      return {
+        "&": "&amp;",
+        "<": "&lt;",
+        ">": "&gt;",
+        '"': "&quot;",
+        "'": "&#39;"
+      }[char];
+    });
+  }
+
+  function formatRecordStamp(stamp) {
+    const date = new Date(Number(stamp));
+    if (Number.isNaN(date.getTime())) return "—";
+    return (
+      formatRecordDate(stamp) +
+      " " +
+      String(date.getHours()).padStart(2, "0") +
+      ":" +
+      String(date.getMinutes()).padStart(2, "0")
+    );
+  }
+
+  function setArchiveNote(text, tone) {
+    const note = ui.overlayContent && ui.overlayContent.querySelector("#archiveNote");
+    if (!note) return;
+    note.textContent = text;
+    note.className = "archive-note" + (tone ? " is-" + tone : "");
+  }
+
+  function setEndSync(text, tone) {
+    state.endSyncText = text;
+    state.endSyncTone = tone || "";
+    const line = ui.overlayContent && ui.overlayContent.querySelector("#endSync");
+    if (!line) return;
+    line.textContent = text;
+    line.className = "end-sync" + (tone ? " is-" + tone : "");
+  }
+
+  function syncRunToServer(context, seed) {
+    if (!apiClient) {
+      setEndSync("本地档案已保存 · 地窟档案同步未启用", "offline");
+      return;
+    }
+    if (state.syncStarted) return;
+    state.syncStarted = true;
+    const syncToken = {};
+    state.syncToken = syncToken;
+    setEndSync("正在同步至地窟档案…", "pending");
+    ensureProfile(false)
+      .then(function () {
+        return apiClient.submitRun({
+          playerId: playerProfile.id,
+          token: playerProfile.token,
+          run: context,
+          seed: seed
+        });
+      })
+      .then(function (result) {
+        archive.online = true;
+        archive.profile = result.profile;
+        if (state.syncToken !== syncToken) return;
+        state.lastSync = result;
+        const rank = result.ranks ? result.ranks.score : null;
+        const best = result.isPersonalBest ? " · 新的个人最佳" : "";
+        setEndSync(
+          "已铭刻于地窟档案" + (rank ? " · 最佳分数第 " + rank + " 名" : "") + best,
+          "online"
+        );
+        updateArchiveStatus("地窟档案 · 已同步", "online");
+      })
+      .catch(function () {
+        archive.online = false;
+        if (state.syncToken !== syncToken) return;
+        setEndSync("地窟档案离线 · 本局已保存在本机", "offline");
+        updateArchiveStatus("地窟档案 · 离线", "offline");
+      });
+  }
+
+  function renderLeaderboard(metric, board) {
+    const list = ui.overlayContent && ui.overlayContent.querySelector('[data-board="' + metric + '"]');
+    if (!list) return;
+    const entries = board && Array.isArray(board.entries) ? board.entries : [];
+    if (!entries.length) {
+      list.innerHTML = '<li class="leaderboard-empty">尚无记录，等待第一位提灯者。</li>';
+      return;
+    }
+    list.innerHTML = entries
+      .map(function (entry) {
+        const mine = entry.playerId === playerProfile.id;
+        const value = metric === "time" ? formatTime(entry.elapsed) : formatScore(entry.score);
+        return (
+          '<li class="leaderboard-row' +
+          (mine ? " is-you" : "") +
+          '"><span class="leaderboard-rank">' +
+          entry.rank +
+          '</span><span class="leaderboard-name">' +
+          escapeHtml(entry.name) +
+          '</span><span class="leaderboard-value">' +
+          value +
+          "</span></li>"
+        );
+      })
+      .join("");
+  }
+
+  function renderRecentRuns(runs) {
+    const list = ui.overlayContent && ui.overlayContent.querySelector("#recentRuns");
+    if (!list) return;
+    if (!runs || !runs.length) {
+      list.innerHTML = '<li class="leaderboard-empty">完成一次远征并保持在线，足迹会留在这里。</li>';
+      return;
+    }
+    list.innerHTML = runs
+      .map(function (run) {
+        return (
+          '<li class="recent-run' +
+          (run.won ? " is-victory" : " is-defeat") +
+          '"><span class="recent-run-state">' +
+          (run.won ? "通关" : "陨落") +
+          '</span><span class="recent-run-depth">第 ' +
+          ["I", "II", "III"][Math.max(0, Math.min(2, run.depth - 1))] +
+          ' 层</span><span class="recent-run-score">' +
+          formatScore(run.score) +
+          '</span><span class="recent-run-date">' +
+          formatRecordStamp(run.submittedAt) +
+          "</span></li>"
+        );
+      })
+      .join("");
+  }
+
+  function renderArchiveSummary(data, me, scoreBoard, timeBoard) {
+    const stats = (data && data.stats) || archive.stats || null;
+    const statsEl = ui.overlayContent && ui.overlayContent.querySelector("#archiveStats");
+    if (statsEl) {
+      statsEl.textContent = stats
+        ? stats.players + " 位提灯者 · " + stats.runs + " 次远征 · " + stats.wispsSlain + " 只游魂熄灭"
+        : "—";
+    }
+    const scoreRank = scoreBoard && scoreBoard.playerRanks ? scoreBoard.playerRanks.score : null;
+    const timeRank = timeBoard && timeBoard.playerRanks ? timeBoard.playerRanks.time : null;
+    const rankEl = ui.overlayContent && ui.overlayContent.querySelector("#archiveRank");
+    if (rankEl) {
+      if (!me) {
+        rankEl.textContent = "尚未同步远征记录";
+      } else {
+        rankEl.textContent =
+          "你的最佳 · 分数 " +
+          (scoreRank ? "第 " + scoreRank + " 名" : "未上榜") +
+          " · 速度 " +
+          (timeRank ? "第 " + timeRank + " 名" : "未上榜");
+      }
+    }
+    const scoreRankEl = ui.overlayContent && ui.overlayContent.querySelector("#scoreRank");
+    if (scoreRankEl) scoreRankEl.textContent = scoreRank ? "你 · 第 " + scoreRank + " 名" : "未上榜";
+    const timeRankEl = ui.overlayContent && ui.overlayContent.querySelector("#timeRank");
+    if (timeRankEl) timeRankEl.textContent = timeRank ? "你 · 第 " + timeRank + " 名" : "未上榜";
+    const identityEl = ui.overlayContent && ui.overlayContent.querySelector("#archiveIdentity");
+    if (identityEl) identityEl.textContent = playerProfile.id;
+  }
+
+  function refreshArchivePanels(noteOverride) {
+    if (!ui.overlayContent) return;
+    if (!apiClient) {
+      archiveChip("离线", "offline");
+      setArchiveNote("地窟档案同步模块不可用 · 本地记录仍然完整", "offline");
+      renderLeaderboard("score", null);
+      renderLeaderboard("time", null);
+      renderRecentRuns([]);
+      return;
+    }
+    const token = (archiveRefreshToken += 1);
+    archiveChip("读取中", "pending");
+    setArchiveNote("正在读取地窟档案…", "pending");
+    Promise.all([
+      apiClient.leaderboard({ metric: "score", limit: 5, playerId: playerProfile.id }),
+      apiClient.leaderboard({ metric: "time", limit: 5, playerId: playerProfile.id }),
+      apiClient.getProfile(playerProfile.id).catch(function (error) {
+        if (error && error.status === 404) return null;
+        throw error;
+      })
+    ])
+      .then(function (results) {
+        if (token !== archiveRefreshToken) return;
+        const scoreBoard = results[0];
+        const timeBoard = results[1];
+        const me = results[2];
+        archive.online = true;
+        archive.stats = scoreBoard.stats || archive.stats;
+        if (me && me.profile) archive.profile = me.profile;
+        renderLeaderboard("score", scoreBoard);
+        renderLeaderboard("time", timeBoard);
+        renderRecentRuns(me ? me.recentRuns : []);
+        renderArchiveSummary(scoreBoard, me, scoreBoard, timeBoard);
+        archiveChip("在线", "online");
+        setArchiveNote(
+          noteOverride ||
+            (me && me.recentRuns.length
+              ? "已连接地窟档案 · 最近远征已同步"
+              : "已连接地窟档案 · 完成远征后足迹会出现在这里"),
+          "online"
+        );
+        updateArchiveStatus("地窟档案 · 在线", "online");
+      })
+      .catch(function () {
+        if (token !== archiveRefreshToken) return;
+        archive.online = false;
+        renderLeaderboard("score", null);
+        renderLeaderboard("time", null);
+        renderRecentRuns([]);
+        archiveChip("离线", "offline");
+        setArchiveNote("无法连接地窟档案服务器 · 本机档案仍可使用", "offline");
+        updateArchiveStatus("地窟档案 · 离线", "offline");
+      });
+  }
+
+  function saveProfileName() {
+    const input = ui.overlayContent && ui.overlayContent.querySelector("#playerName");
+    if (!input) return;
+    const name = window.DungeonApi
+      ? window.DungeonApi.sanitizeName(input.value)
+      : String(input.value || "").trim().slice(0, 18) || "无名提灯者";
+    playerProfile.name = name;
+    persistProfile(playerProfile);
+    input.value = name;
+    setArchiveNote("正在保存署名…", "pending");
+    if (!apiClient) {
+      setArchiveNote("署名已保存在本机 · 地窟档案同步不可用", "offline");
+      return;
+    }
+    ensureProfile(true)
+      .then(function () {
+        setArchiveNote("署名已保存并同步至地窟档案", "online");
+        archiveChip("在线", "online");
+        updateArchiveStatus("地窟档案 · 在线", "online");
+        refreshArchivePanels("署名已保存并同步至地窟档案");
+      })
+      .catch(function () {
+        setArchiveNote("地窟档案离线 · 署名已保存在本机", "offline");
+      });
+  }
+
   function makeRunSeed() {
     if (window.crypto && window.crypto.getRandomValues) {
       const buffer = new Uint32Array(1);
@@ -448,20 +843,31 @@
     state.goldCollected = 0;
     state.damageTaken = 0;
     state.wispHits = 0;
+    state.wispsSlain = 0;
+    state.attacks = 0;
     state.trapsTriggered = 0;
     state.floorsCleared = 0;
     state.deepest = 1;
     state.maxExplored = 0;
     state.moves = 0;
+    state.turns = 0;
     state.elapsed = 0;
     state.exitOpen = false;
     state.shake = 0;
     state.flash = 0;
+    state.attackAnim = 0;
+    state.attackReadyAt = 0;
+    state.attackTipShown = false;
     state.endShown = false;
     state.endWon = false;
     state.newBest = false;
     state.newBestTime = false;
     state.runUnlocks = [];
+    state.syncStarted = false;
+    state.syncToken = {};
+    state.lastSync = null;
+    state.endSyncText = "";
+    state.endSyncTone = "";
     state.wispThreat = false;
     state.wispTipShown = false;
     state.log = [];
@@ -470,6 +876,11 @@
     state.lastMapDraw = 0;
     state.lastHudTick = 0;
     state.lastSealHint = -100;
+    window.clearTimeout(state.attackCooldownTimer);
+    state.attackCooldownTimer = 0;
+    if (ui.attackButton) {
+      ui.attackButton.classList.remove("is-cooling", "is-hit");
+    }
   }
 
   function initMenuScene() {
@@ -516,6 +927,7 @@
     announce("远征开始。第 I 层，灰烬前厅。收集三枚余烬碎片。");
     audio.portal();
     state.nextMoveAt = performance.now() / 1000;
+    ensureProfile(false).catch(noop);
   }
 
   function enterFloor(floorNumber) {
@@ -546,6 +958,8 @@
       gold: state.goldCollected,
       damage: state.damageTaken,
       wispHits: state.wispHits,
+      wispsSlain: state.wispsSlain,
+      attacks: state.attacks,
       traps: state.trapsTriggered,
       explored: state.maxExplored,
       floorsCleared: state.floorsCleared
@@ -589,9 +1003,11 @@
     state.endWon = Boolean(won);
     const previousBest = best;
     state.newBest = state.score > previousBest;
+    const context = runContext(won);
+    const runSeed = state.runSeed;
 
     if (progressApi) {
-      const result = progressApi.applyRun(records, runContext(won), Date.now());
+      const result = progressApi.applyRun(records, context, Date.now());
       records = result.records;
       best = records.bestScore;
       persistRecords();
@@ -615,6 +1031,7 @@
     }
     state.endShown = true;
     showEndOverlay(won);
+    syncRunToServer(context, runSeed);
   }
 
   function goToMenu() {
@@ -820,6 +1237,7 @@
     player.walk += 0.62;
     player.bump = 0;
     state.moves += 1;
+    state.turns += 1;
     audio.step();
     spawnDust(nx, ny);
 
@@ -852,6 +1270,98 @@
     }
     updateHUD();
     checkAchievements();
+  }
+
+  function performAttack() {
+    if (state.phase !== "playing" || !state.maze) return false;
+    const now = performance.now() / 1000;
+    if (now < state.attackReadyAt) return false;
+    state.attackReadyAt = now + ATTACK_COOLDOWN;
+
+    const player = state.player;
+    const layout = state.maze;
+    state.attacks += 1;
+    state.turns += 1;
+    state.attackAnim = ATTACK_ANIM;
+    state.attackDir = player.facing || "down";
+    state.attackTarget = entitiesApi
+      ? entitiesApi.attackTarget(player)
+      : {
+          x: player.x + (player.facing === "left" ? -1 : player.facing === "right" ? 1 : 0),
+          y: player.y + (player.facing === "up" ? -1 : player.facing === "down" ? 1 : 0)
+        };
+    const target = state.attackTarget;
+    audio.blade();
+
+    let hit = false;
+    if (entitiesApi) {
+      const result = entitiesApi.resolveAttack(state.wisps, {
+        grid: layout.grid,
+        player: player,
+        now: state.elapsed
+      });
+      if (result.hit) {
+        hit = true;
+        const gain = 150 + state.floor * 50;
+        state.wispsSlain += 1;
+        state.score += gain;
+        state.shake = Math.max(state.shake, 5.5);
+        spawnBurst(target.x, target.y, ["#8fe3d0", "#ffe1a8", "#f2b55c", "#e9dfcc"], 26, 1.5);
+        addLog("余烬之刃熄灭游魂 · +" + gain + " 分", "shard");
+        showToast("熄魂 · +" + gain + " 分", 1900, "shard");
+        announce("余烬之刃熄灭了一只游魂。");
+        audio.wispSlain();
+      }
+    }
+
+    // A blade also springs a trap harmlessly. This gives the attack a second,
+    // situational use without making spike tiles invisible or free.
+    if (!hit && layout.grid[target.y] && layout.grid[target.y][target.x] === 0) {
+      const trap = layout.traps.find(function (item) {
+        return !item.spent && item.x === target.x && item.y === target.y;
+      });
+      if (trap) {
+        trap.spent = true;
+        hit = true;
+        state.score += 30;
+        spawnBurst(target.x, target.y, ["#d9b06b", "#877257", "#f0d09a"], 12, 1.0);
+        addLog("挥刃拆解尖刺陷阱 · +30 分", "teal");
+        showToast("拆解尖刺陷阱 · +30 分", 1800, "shard");
+        announce("你挥刃拆解了尖刺陷阱。");
+      }
+    }
+
+    if (!hit) {
+      if (!layout.grid[target.y] || layout.grid[target.y][target.x] === 1) {
+        spawnBurst(target.x, target.y, ["#a58a62", "#e0c08c"], 6, 0.55);
+        state.shake = Math.max(state.shake, 1.1);
+      }
+      if (!state.attackTipShown) {
+        state.attackTipShown = true;
+        showToast("挥刃只命中面前的格子", 1700);
+      }
+    }
+
+    if (ui.attackButton) {
+      ui.attackButton.classList.remove("is-cooling", "is-hit");
+      void ui.attackButton.offsetWidth;
+      ui.attackButton.classList.add("is-cooling");
+      if (hit) ui.attackButton.classList.add("is-hit");
+      window.clearTimeout(state.attackCooldownTimer);
+      state.attackCooldownTimer = window.setTimeout(function () {
+        ui.attackButton.classList.remove("is-cooling", "is-hit");
+      }, ATTACK_COOLDOWN * 1000);
+    }
+
+    // Like a step, a swing gives the dungeon a turn. Missing is not free.
+    advanceWisps();
+    if (state.phase !== "playing") {
+      updateHUD();
+      return hit;
+    }
+    updateHUD();
+    checkAchievements();
+    return hit;
   }
 
   function updateWispThreat() {
@@ -896,7 +1406,7 @@
     const events = entitiesApi.stepWisps(state.wisps, {
       grid: state.maze.grid,
       player: state.player,
-      tick: state.moves,
+      tick: state.turns,
       now: state.elapsed,
       safe: state.safeCells,
       invulnerable: performance.now() / 1000 < state.wispGraceUntil
@@ -1098,13 +1608,20 @@
       }
     }
 
-    if (key === "m" || key === "M") {
+    if ((key === "m" || key === "M") && !isTyping) {
       event.preventDefault();
       toggleSound();
       return;
     }
 
     if (state.phase === "records") {
+      if (isTyping) {
+        if (key === "Escape") {
+          event.preventDefault();
+          event.target.blur();
+        }
+        return;
+      }
       if (key === "Escape" || key === "v" || key === "V") {
         event.preventDefault();
         closeRecords();
@@ -1113,6 +1630,12 @@
     }
 
     if (state.phase === "playing") {
+      if ((key === "j" || key === "J" || key === " " || event.code === "Space") && !event.repeat) {
+        event.preventDefault();
+        audio.unlock();
+        performAttack();
+        return;
+      }
       const direction = directionFromKey(event);
       if (direction) {
         event.preventDefault();
@@ -1218,6 +1741,14 @@
 
     if (ui.soundButton) {
       ui.soundButton.addEventListener("click", toggleSound);
+    }
+
+    if (ui.attackButton) {
+      ui.attackButton.addEventListener("pointerdown", function (event) {
+        event.preventDefault();
+        audio.unlock();
+        performAttack();
+      });
     }
 
     if (ui.mobileControls) {
@@ -1315,7 +1846,7 @@
       '<p class="start-kicker">THE EMBER VAULTS <span aria-hidden="true">·</span> 余烬地窟</p>' +
       '<h2 class="game-title" id="start-title"><span>DUNGEON</span><span class="title-gold">EXPLORER</span></h2>' +
       '<div class="title-rule" aria-hidden="true"><span></span><i></i><span></span></div>' +
-      '<p class="start-lede">提灯深入被遗忘的地窟。寻回散落的三枚余烬碎片，避开游魂与尖刺，<br class="wide-break">开启传送门——在黑暗吞没你之前活着离开。</p>' +
+      '<p class="start-lede">提灯深入被遗忘的地窟。寻回散落的三枚余烬碎片，挥刃熄灭游魂、拆解尖刺，<br class="wide-break">开启传送门——在黑暗吞没你之前活着离开。</p>' +
       '<div class="start-actions">' +
       '<button class="btn btn-primary" type="button" data-action="start">开始远征 ' + iconMarkup("arrow") + "</button>" +
       '<button class="btn btn-ghost" type="button" data-action="help">玩法说明</button>' +
@@ -1324,9 +1855,10 @@
       '<div class="start-meta" aria-label="游戏目标">' +
       "<span><b>03</b> 层地窟</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
       "<span><b>03</b> 枚碎片</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
-      "<span><b>03</b> 颗生命</span>" +
+      "<span><b>03</b> 颗生命</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
+      "<span><b>J</b> 挥刃</span>" +
       "</div>" +
-      '<p class="start-hint"><span class="hint-key">ENTER</span> 开始 <span class="hint-sep"></span> WASD / 方向键 移动 <span class="hint-sep"></span> V 远征档案</p>' +
+      '<p class="start-hint"><span class="hint-key">ENTER</span> 开始 <span class="hint-sep"></span> WASD / 方向键 移动 <span class="hint-sep"></span> J / 空格 挥刃 <span class="hint-sep"></span> V 远征档案</p>' +
       "</div>"
     );
   }
@@ -1369,17 +1901,20 @@
         "<h3>寻找传送门</h3><p>碎片共鸣后，地图上的青色标记会亮起。踏入传送门，深入下一层。</p></article>" +
         '<article class="help-card"><span class="help-card-icon">' + iconMarkup("ghost") + "</span>" +
         "<h3>警惕余烬游魂</h3><p>游魂在暗处巡游，触碰到你会夺走 <b>1 点生命</b>。它们畏惧火光，不敢踏入与火把<b>四向相邻的砖石</b>。被击中后会退回巢穴沉睡片刻。</p></article>" +
+        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("blade") + "</span>" +
+        "<h3>挥动余烬之刃</h3><p>按 <b>J</b> 或 <b>空格</b> 挥刃，熄灭面前一格的游魂，也能无伤拆解尖刺陷阱。挥刃会消耗一个回合。</p></article>" +
         "</div>" +
         '<div class="controls-block"><h3>操作方式</h3><div class="control-table">' +
         '<div class="control-line"><span>移动</span><span><i class="keycap">W</i><i class="keycap">A</i><i class="keycap">S</i><i class="keycap">D</i><i class="keycap wide">↑↓←→</i></span></div>' +
+        '<div class="control-line"><span>挥刃</span><span><i class="keycap">J</i><i class="keycap wide">SPACE</i></span></div>' +
         '<div class="control-line"><span>暂停 / 继续</span><span><i class="keycap wide">ESC</i><i class="keycap">P</i></span></div>' +
         '<div class="control-line"><span>开始 / 继续</span><span><i class="keycap wide">ENTER</i></span></div>' +
         '<div class="control-line"><span>音效开关</span><span><i class="keycap">M</i></span></div>' +
         '<div class="control-line"><span>远征档案</span><span><i class="keycap">V</i></span></div>' +
-        '<div class="control-line"><span>触屏</span><span>滑动画面或使用方向键</span></div>' +
+        '<div class="control-line"><span>触屏</span><span>滑动画面或使用方向键，中央按钮挥刃</span></div>' +
         '<div class="control-line"><span>连续移动</span><span>长按方向键</span></div>' +
         "</div></div>" +
-        '<p class="control-note">提示：已探索的区域会从黑暗中浮现。金币增加分数，成就记录在远征档案中，但碎片和传送门才是离开这里的关键。</p>' +
+        '<p class="control-note">提示：已探索的区域会从黑暗中浮现。金币增加分数，成就记录在远征档案中；余烬之刃能熄灭游魂，但挥空同样会让地窟前进一个回合。</p>' +
         '<div class="modal-actions"><button class="btn btn-primary" type="button" data-action="close-help">' + returnLabel + " " + iconMarkup("arrow") + "</button></div>" +
         "</div>"
     );
@@ -1457,7 +1992,7 @@
         '<div class="modal-header">' +
         '<p class="modal-kicker">HALL OF RECORDS // 远征档案</p>' +
         '<h2 id="records-title">地窟记得每一次远征</h2>' +
-        '<p class="modal-subtitle">记录保存在这台设备的本地浏览器中。火光会熄灭，但名字会留下。</p>' +
+        '<p class="modal-subtitle">本机档案与地窟服务器同步。火光会熄灭，但名字会留下。</p>' +
         '<button class="modal-close" type="button" data-action="close-records" aria-label="关闭远征档案">' +
         iconMarkup("close") +
         "</button>" +
@@ -1480,9 +2015,39 @@
         records.totalShards +
         "</b> 枚碎片 · <b>" +
         records.totalGold +
-        "</b> 枚金币 · 最深抵达 <b>第 " +
+        "</b> 枚金币 · 熄灭 <b>" +
+        (records.totalWispsSlain || 0) +
+        "</b> 只游魂 · 最深抵达 <b>第 " +
         deepest +
         " 层</b></p>" +
+        '<section class="archive-panel" aria-labelledby="archive-title">' +
+        '<div class="archive-panel-head" id="archive-title"><span>' +
+        iconMarkup("archive") +
+        " 地窟档案 · ARCHIVE</span><span class=\"archive-chip is-pending\" id=\"archiveStatusChip\">读取中</span></div>" +
+        '<p class="archive-note" id="archiveNote">正在读取地窟档案…</p>' +
+        '<form class="profile-form" data-form="profile">' +
+        '<div class="profile-field"><label for="playerName">提灯者署名</label>' +
+        '<input id="playerName" name="playerName" type="text" maxlength="18" autocomplete="nickname" spellcheck="false" value="' +
+        escapeHtml(playerProfile.name) +
+        '"></div>' +
+        '<button class="btn btn-ghost btn-compact" type="submit">保存署名</button>' +
+        "</form>" +
+        '<p class="archive-identity">档案编号 <b id="archiveIdentity">' +
+        escapeHtml(playerProfile.id) +
+        '</b><span class="archive-short-hint">同机保存 · 凭本地令牌同步</span></p>' +
+        '<div class="archive-summary"><span id="archiveStats">—</span><span id="archiveRank">—</span></div>' +
+        '<div class="leaderboard-grid">' +
+        '<div class="leaderboard-panel"><div class="leaderboard-head"><span>最佳分数 · SCORE</span>' +
+        '<span id="scoreRank" class="leaderboard-myrank"></span></div>' +
+        '<ol class="leaderboard-list" data-board="score"><li class="leaderboard-empty">正在读取…</li></ol></div>' +
+        '<div class="leaderboard-panel"><div class="leaderboard-head"><span>最快通关 · TIME</span>' +
+        '<span id="timeRank" class="leaderboard-myrank"></span></div>' +
+        '<ol class="leaderboard-list" data-board="time"><li class="leaderboard-empty">正在读取…</li></ol></div>' +
+        "</div>" +
+        '<div class="recent-runs-panel"><div class="leaderboard-head"><span>最近远征 · RECENT RUNS</span><span>最多 8 条</span></div>' +
+        '<ol class="recent-runs" id="recentRuns"><li class="leaderboard-empty">正在读取…</li></ol></div>' +
+        '<div class="archive-actions"><button class="btn btn-ghost btn-compact" type="button" data-action="refresh-archive">刷新档案</button></div>' +
+        "</section>" +
         '<div class="records-achievements-head"><span>成就 · ACHIEVEMENTS</span><span class="records-achievement-count">' +
         unlockedCount +
         " / " +
@@ -1522,6 +2087,11 @@
     updateHUD(true);
     updateControls();
     showRecordsOverlay();
+    ensureProfile(false)
+      .catch(noop)
+      .then(function () {
+        refreshArchivePanels();
+      });
     announce("远征档案。已解锁 " + progressApi.unlockedCount(records) + " / " + progressApi.ACHIEVEMENTS.length + " 项成就。");
   }
 
@@ -1630,6 +2200,9 @@
           .join("") +
         "</div></div>"
       : "";
+    const syncText =
+      state.endSyncText || (apiClient ? "正在连接地窟档案…" : "本机档案已保存");
+    const syncTone = state.endSyncTone || (apiClient ? "pending" : "offline");
 
     showOverlay(
       '<div class="modal-shell end-screen ' + (won ? "is-victory" : "is-defeat") + '" role="dialog" aria-modal="true" aria-labelledby="end-title">' +
@@ -1645,7 +2218,9 @@
         '<div class="end-stat"><span>游魂侵扰</span><strong>' + state.wispHits + " 次</strong></div>" +
         '<div class="end-stat"><span>远征用时</span><strong>' + formatTime(state.elapsed) + "</strong></div>" +
         "</div>" +
-        '<p class="end-runline">拾得金币 <b>' + state.goldCollected + "</b> · 触发尖刺 <b>" + state.trapsTriggered + "</b> · 移动 <b>" + state.moves + "</b> 步</p>" +
+        '<p class="end-runline">拾得金币 <b>' + state.goldCollected + "</b> · 触发尖刺 <b>" + state.trapsTriggered +
+        "</b> · 熄灭游魂 <b>" + state.wispsSlain + "</b> · 挥刃 <b>" + state.attacks + "</b> 次 · 移动 <b>" + state.moves + "</b> 步</p>" +
+        '<p class="end-sync is-' + syncTone + '" id="endSync">' + escapeHtml(syncText) + "</p>" +
         unlockMarkup +
         '<div class="end-actions">' +
         '<button class="btn btn-primary" type="button" data-action="restart">再次远征 ' + iconMarkup("arrow") + "</button>" +
@@ -1675,6 +2250,10 @@
       case "records":
         openRecords();
         break;
+      case "refresh-archive":
+        audio.click();
+        refreshArchivePanels();
+        break;
       case "close-records":
         closeRecords();
         break;
@@ -1697,6 +2276,13 @@
       if (action === "veil") return;
       event.preventDefault();
       performAction(action);
+    });
+    ui.overlayRoot.addEventListener("submit", function (event) {
+      const form = event.target.closest("[data-form]");
+      if (!form) return;
+      event.preventDefault();
+      audio.click();
+      if (form.getAttribute("data-form") === "profile") saveProfileName();
     });
   }
 
@@ -1767,6 +2353,7 @@
     if (ui.compactHealth) ui.compactHealth.textContent = state.health;
     if (ui.compactShards) ui.compactShards.textContent = state.shards;
     if (ui.compactScore) ui.compactScore.textContent = formatScore(state.score);
+    if (ui.slainValue) ui.slainValue.textContent = state.wispsSlain;
     if (ui.footerSeed) ui.footerSeed.textContent = seedLabel(state.runSeed);
 
     if (ui.hearts) {
@@ -2928,6 +3515,40 @@
     ctx.lineWidth = Math.max(0.65, u * 0.01);
     ctx.strokeRect(lanternX - u * 0.04, lanternY, u * 0.08, u * 0.085);
 
+    // The blade is drawn as a brief ember arc in front of the explorer.
+    if (state.attackAnim > 0) {
+      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
+      const angle =
+        state.attackDir === "right"
+          ? 0
+          : state.attackDir === "down"
+            ? Math.PI / 2
+            : state.attackDir === "left"
+              ? Math.PI
+              : -Math.PI / 2;
+      ctx.save();
+      ctx.rotate(angle);
+      ctx.globalCompositeOperation = "lighter";
+      ctx.globalAlpha = Math.max(0, 1 - phase) * 0.9;
+      ctx.strokeStyle = "rgba(255, 219, 143, 0.95)";
+      ctx.lineWidth = Math.max(1, u * 0.04);
+      ctx.beginPath();
+      ctx.arc(u * 0.07, 0, u * (0.32 + phase * 0.2), -0.95, 0.95);
+      ctx.stroke();
+      ctx.strokeStyle = "rgba(255, 248, 219, 0.8)";
+      ctx.lineWidth = Math.max(0.7, u * 0.016);
+      ctx.beginPath();
+      ctx.arc(u * 0.07, 0, u * (0.24 + phase * 0.2), -0.7, 0.7);
+      ctx.stroke();
+      ctx.strokeStyle = "rgba(126, 220, 198, 0.55)";
+      ctx.lineWidth = Math.max(0.6, u * 0.012);
+      ctx.beginPath();
+      ctx.moveTo(0, u * 0.02);
+      ctx.lineTo(u * 0.52, u * 0.02);
+      ctx.stroke();
+      ctx.restore();
+    }
+
     ctx.restore();
   }
 
@@ -3222,6 +3843,17 @@
     punch(playerScreen.x + shakeX, playerScreen.y + shakeY, tile * 6.8 * flicker, 0.24);
     punch(playerScreen.x + shakeX, playerScreen.y + shakeY, tile * 4.65 * flicker, 0.985);
 
+    if (state.attackAnim > 0) {
+      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
+      const targetPos = worldToScreen(state.attackTarget.x + 0.5, state.attackTarget.y + 0.5);
+      punch(
+        targetPos.x + shakeX,
+        targetPos.y + shakeY,
+        tile * (0.7 + phase * 0.75),
+        0.28 + (1 - phase) * 0.55
+      );
+    }
+
     layout.torches.forEach(function (torch) {
       if (!state.preview && !state.seen[torch.y][torch.x]) return;
       const pos = worldToScreen(torch.x + 0.5, torch.y + 0.53);
@@ -3290,6 +3922,21 @@
     ctx.beginPath();
     ctx.arc(playerPos.x + shakeX, playerPos.y + shakeY, tile * 1.95, 0, Math.PI * 2);
     ctx.fill();
+
+    if (state.attackAnim > 0) {
+      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
+      const targetPos = cellToScreen(state.attackTarget.x, state.attackTarget.y);
+      const x = targetPos.x + tile * 0.5 + shakeX;
+      const y = targetPos.y + tile * 0.5 + shakeY;
+      const attackGlow = ctx.createRadialGradient(x, y, 0, x, y, tile * (0.55 + phase * 0.5));
+      attackGlow.addColorStop(0, "rgba(255, 226, 158, " + (0.28 * (1 - phase)).toFixed(3) + ")");
+      attackGlow.addColorStop(0.55, "rgba(255, 170, 84, " + (0.1 * (1 - phase)).toFixed(3) + ")");
+      attackGlow.addColorStop(1, "rgba(255, 150, 60, 0)");
+      ctx.fillStyle = attackGlow;
+      ctx.beginPath();
+      ctx.arc(x, y, tile * (0.55 + phase * 0.5), 0, Math.PI * 2);
+      ctx.fill();
+    }
 
     // Sconce flames and their bloom.
     layout.torches.forEach(function (torch) {
@@ -3678,6 +4325,7 @@
     state.shake *= Math.exp(-7.5 * dt);
     if (state.shake < 0.02) state.shake = 0;
     state.flash = Math.max(0, state.flash - dt * 2.8);
+    if (state.attackAnim > 0) state.attackAnim = Math.max(0, state.attackAnim - dt);
 
     if (state.phase === "playing" && state.maze) {
       computeLayout();
@@ -3716,9 +4364,10 @@
           shards: state.shards,
           totalShards: state.totalShards,
           moves: state.moves,
+          turns: state.turns,
           elapsed: state.elapsed,
           exitOpen: state.exitOpen,
-          player: { x: state.player.x, y: state.player.y },
+          player: { x: state.player.x, y: state.player.y, facing: state.player.facing },
           shardPositions: state.maze
             ? state.maze.shards.map(function (s) { return { x: s.x, y: s.y, collected: s.collected }; })
             : [],
@@ -3735,6 +4384,9 @@
           }),
           damageTaken: state.damageTaken,
           wispHits: state.wispHits,
+          wispsSlain: state.wispsSlain,
+          attacks: state.attacks,
+          attackReadyIn: Math.max(0, state.attackReadyAt - performance.now() / 1000),
           wispThreat: state.wispThreat,
           safeCells: Array.from(state.safeCells),
           trapsTriggered: state.trapsTriggered,
@@ -3743,7 +4395,13 @@
           unlocked: Object.keys(records.achievements),
           exit: state.maze ? { x: state.maze.exit.x, y: state.maze.exit.y } : null,
           best: best,
-          records: records
+          records: records,
+          archive: {
+            online: archive.online,
+            profileId: playerProfile.id,
+            profileName: playerProfile.name,
+            lastSync: state.lastSync ? state.lastSync.run : null
+          }
         };
       },
       isFloor: function (x, y) {
@@ -3761,6 +4419,7 @@
         state.player.renderX = x;
         state.player.renderY = y;
         state.moves += 1;
+        state.turns += 1;
         const occupied = entitiesApi ? entitiesApi.wispAt(state.wisps, x, y, state.elapsed) : null;
         if (occupied) entitiesApi.banish(occupied, state.elapsed, entitiesApi.BANISH_SECONDS);
         revealAround();
@@ -3768,6 +4427,17 @@
         updateWispThreat();
         updateHUD(true);
         return true;
+      },
+      attack: function () {
+        return performAttack();
+      },
+      face: function (direction) {
+        if (state.phase !== "playing" || !DIRECTIONS[direction]) return false;
+        state.player.facing = direction;
+        return true;
+      },
+      profile: function () {
+        return { id: playerProfile.id, name: playerProfile.name, online: archive.online };
       }
     };
   }
@@ -3806,6 +4476,14 @@
     resizeCanvas();
     initMenuScene();
     installDebugApi();
+    probeArchive();
+    window.addEventListener("online", function () {
+      probeArchive();
+    });
+    window.addEventListener("offline", function () {
+      archive.online = false;
+      updateArchiveStatus("地窟档案 · 离线", "offline");
+    });
     window.requestAnimationFrame(frame);
   }
 

```

**js/progress.js** · +15/-1

```diff
--- a/js/progress.js
+++ b/js/progress.js
@@ -10,7 +10,7 @@
 })(typeof globalThis !== "undefined" ? globalThis : this, function () {
   "use strict";
 
-  const VERSION = 1;
+  const VERSION = 2;
 
   const ACHIEVEMENTS = [
     {
@@ -83,6 +83,15 @@
       icon: "ghost",
       check: function (run) {
         return run.depth >= 3 && run.wispHits === 0;
+      }
+    },
+    {
+      id: "wisp-slayer",
+      name: "熄魂者",
+      description: "单局用余烬之刃熄灭 2 只游魂",
+      icon: "blade",
+      check: function (run) {
+        return run.wispsSlain >= 2;
       }
     },
     {
@@ -119,6 +128,7 @@
       deaths: 0,
       totalShards: 0,
       totalGold: 0,
+      totalWispsSlain: 0,
       achievements: {}
     };
   }
@@ -135,6 +145,7 @@
     clean.deaths = Math.min(clean.runs - clean.victories, toCount(raw.deaths));
     clean.totalShards = toCount(raw.totalShards);
     clean.totalGold = toCount(raw.totalGold);
+    clean.totalWispsSlain = toCount(raw.totalWispsSlain);
 
     const unlocked = raw.achievements;
     if (unlocked && typeof unlocked === "object" && !Array.isArray(unlocked)) {
@@ -158,6 +169,8 @@
       gold: toCount(source.gold),
       damage: toCount(source.damage),
       wispHits: toCount(source.wispHits),
+      wispsSlain: toCount(source.wispsSlain),
+      attacks: toCount(source.attacks),
       traps: toCount(source.traps),
       explored: Math.min(100, toCount(source.explored)),
       floorsCleared: toCount(source.floorsCleared)
@@ -191,6 +204,7 @@
     next.bestDepth = Math.max(next.bestDepth, context.depth);
     next.totalShards += context.shards;
     next.totalGold += context.gold;
+    next.totalWispsSlain += context.wispsSlain;
 
     const newBestScore = context.score > before.bestScore;
     const newBestTime =

```

**package.json** · +9/-3

```diff
--- a/package.json
+++ b/package.json
@@ -1,8 +1,12 @@
 {
   "name": "dungeon-explorer",
-  "version": "1.1.0",
+  "version": "2.0.0",
   "private": true,
-  "description": "Dungeon Explorer — a procedural, torchlit maze treasure hunt.",
+  "description": "Dungeon Explorer - a procedural, torchlit maze treasure hunt with an ember blade and a shared records archive.",
+  "main": "server.js",
+  "engines": {
+    "node": ">=18"
+  },
   "scripts": {
     "start": "node server.js",
     "test": "node --test"
@@ -11,7 +15,9 @@
     "game",
     "canvas",
     "maze",
-    "dungeon"
+    "dungeon",
+    "records",
+    "leaderboard"
   ],
   "license": "MIT"
 }

```

**server.js** · +301/-24

```diff
--- a/server.js
+++ b/server.js
@@ -3,10 +3,12 @@
 const http = require("node:http");
 const fs = require("node:fs");
 const path = require("node:path");
+const { createRecordStore, RecordStoreError } = require("./server/records-db.js");
 
 const root = __dirname;
-const port = Number(process.env.PORT) || 4173;
-const host = process.env.HOST || "127.0.0.1";
+const DEFAULT_PORT = 4173;
+const DEFAULT_HOST = "127.0.0.1";
+const MAX_BODY_BYTES = 64 * 1024;
 
 const MIME = {
   ".html": "text/html; charset=utf-8",
@@ -20,48 +22,323 @@
   ".ico": "image/x-icon"
 };
 
-const server = http.createServer(function (request, response) {
-  let pathname;
+// Only the browser client is public. Server code, tests and the JSON archive
+// are never reachable over HTTP.
+const PUBLIC_FILES = new Set(["index.html"]);
+const PUBLIC_PREFIXES = ["css/", "js/", "assets/"];
+
+function isPublicPath(relative) {
+  if (PUBLIC_FILES.has(relative)) return true;
+  return PUBLIC_PREFIXES.some(function (prefix) {
+    return relative.startsWith(prefix);
+  });
+}
+
+function securityHeaders(extra) {
+  return Object.assign(
+    {
+      "X-Content-Type-Options": "nosniff",
+      "Referrer-Policy": "no-referrer",
+      "X-Frame-Options": "DENY"
+    },
+    extra || {}
+  );
+}
+
+function sendJson(response, status, payload) {
+  const body = JSON.stringify(payload);
+  response.writeHead(
+    status,
+    securityHeaders({
+      "Content-Type": "application/json; charset=utf-8",
+      "Content-Length": Buffer.byteLength(body),
+      "Cache-Control": "no-store"
+    })
+  );
+  response.end(body);
+}
+
+function sendText(response, status, text, extra) {
+  response.writeHead(
+    status,
+    securityHeaders(
+      Object.assign(
+        {
+          "Content-Type": "text/plain; charset=utf-8",
+          "Content-Length": Buffer.byteLength(text),
+          "Cache-Control": "no-store"
+        },
+        extra || {}
+      )
+    )
+  );
+  response.end(text);
+}
+
+function readJsonBody(request, limit) {
+  return new Promise(function (resolve, reject) {
+    let size = 0;
+    const chunks = [];
+    let settled = false;
+
+    function fail(error) {
+      if (settled) return;
+      settled = true;
+      reject(error);
+    }
+
+    request.on("data", function (chunk) {
+      size += chunk.length;
+      if (size > limit) {
+        const error = new Error("Request body is too large.");
+        error.status = 413;
+        error.code = "body_too_large";
+        fail(error);
+        return;
+      }
+      chunks.push(chunk);
+    });
+
+    request.on("end", function () {
+      if (settled) return;
+      settled = true;
+      if (!chunks.length) {
+        resolve({});
+        return;
+      }
+      try {
+        const parsed = JSON.parse(Buffer.concat(chunks).toString("utf8"));
+        if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
+          const error = new Error("A JSON object is required.");
+          error.status = 400;
+          error.code = "invalid_json";
+          reject(error);
+          return;
+        }
+        resolve(parsed);
+      } catch (parseError) {
+        const error = new Error("Malformed JSON body.");
+        error.status = 400;
+        error.code = "invalid_json";
+        reject(error);
+      }
+    });
+
+    request.on("error", function (error) {
+      fail(error);
+    });
+  });
+}
+
+function queryOptions(url) {
+  return {
+    metric: url.searchParams.get("metric") === "time" ? "time" : "score",
+    limit: Number(url.searchParams.get("limit")) || 10,
+    playerId: url.searchParams.get("playerId") || null
+  };
+}
+
+function methodNotAllowed(response, allowed) {
+  response.writeHead(
+    405,
+    securityHeaders({
+      Allow: allowed,
+      "Content-Type": "application/json; charset=utf-8",
+      "Cache-Control": "no-store"
+    })
+  );
+  response.end(JSON.stringify({ error: "method_not_allowed", allowed: allowed }));
+}
+
+async function handleApi(request, response, url, store) {
+  const pathname = url.pathname;
+  const method = request.method || "GET";
+
   try {
-    pathname = decodeURIComponent(new URL(request.url, "http://localhost").pathname);
+    if ((pathname === "/api/profiles" || pathname === "/api/runs") && method === "POST") {
+      const contentType = String(request.headers["content-type"] || "");
+      if (!/^application\/json(?:\s*;|$)/i.test(contentType)) {
+        sendJson(response, 415, {
+          error: "unsupported_media_type",
+          message: "POST bodies must use application/json."
+        });
+        return;
+      }
+    }
+
+    if (pathname === "/api/health") {
+      if (method !== "GET" && method !== "HEAD") return methodNotAllowed(response, "GET, HEAD");
+      sendJson(response, 200, {
+        ok: true,
+        service: "dungeon-explorer-records",
+        time: Date.now(),
+        players: store.stats().players
+      });
+      return;
+    }
+
+    if (pathname === "/api/stats") {
+      if (method !== "GET" && method !== "HEAD") return methodNotAllowed(response, "GET, HEAD");
+      sendJson(response, 200, { ok: true, stats: store.stats() });
+      return;
+    }
+
+    if (pathname === "/api/leaderboard") {
+      if (method !== "GET" && method !== "HEAD") return methodNotAllowed(response, "GET, HEAD");
+      sendJson(response, 200, Object.assign({ ok: true }, store.leaderboard(queryOptions(url))));
+      return;
+    }
+
+    if (pathname === "/api/profiles") {
+      if (method !== "POST") return methodNotAllowed(response, "POST");
+      const body = await readJsonBody(request, MAX_BODY_BYTES);
+      const result = store.upsertProfile(body);
+      sendJson(response, result.created ? 201 : 200, { ok: true, profile: result.profile, created: result.created });
+      return;
+    }
+
+    const profileMatch = pathname.match(/^\/api\/profiles\/([^/]+)$/);
+    if (profileMatch) {
+      if (method !== "GET") return methodNotAllowed(response, "GET");
+      let id;
+      try {
+        id = decodeURIComponent(profileMatch[1]);
+      } catch (error) {
+        sendJson(response, 400, { error: "invalid_id" });
+        return;
+      }
+      const data = store.profile(id);
+      if (!data) {
+        sendJson(response, 404, { error: "profile_not_found" });
+        return;
+      }
+      sendJson(response, 200, Object.assign({ ok: true }, data));
+      return;
+    }
+
+    if (pathname === "/api/runs") {
+      if (method !== "POST") return methodNotAllowed(response, "POST");
+      const body = await readJsonBody(request, MAX_BODY_BYTES);
+      const result = store.submitRun(body);
+      sendJson(response, 201, Object.assign({ ok: true }, result));
+      return;
+    }
+
+    sendJson(response, 404, { error: "api_not_found" });
   } catch (error) {
-    response.writeHead(400, { "Content-Type": "text/plain; charset=utf-8" });
-    response.end("Bad request");
+    if (error instanceof RecordStoreError) {
+      sendJson(response, error.status, { error: error.code, message: error.message });
+      return;
+    }
+    if (error && (error.status === 400 || error.status === 413)) {
+      sendJson(response, error.status, { error: error.code || "invalid_request", message: error.message });
+      return;
+    }
+    console.error("Dungeon Explorer API error:", error);
+    sendJson(response, 500, { error: "internal_error" });
+  }
+}
+
+function serveStatic(request, response, pathname) {
+  const method = request.method || "GET";
+  if (method !== "GET" && method !== "HEAD") {
+    methodNotAllowed(response, "GET, HEAD");
     return;
   }
 
   const relative = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
-  const filePath = path.resolve(root, relative);
-
-  // Never serve anything outside this project directory.
-  if (filePath !== root && !filePath.startsWith(root + path.sep)) {
-    response.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
-    response.end("Forbidden");
+  if (!isPublicPath(relative)) {
+    sendText(response, 404, "Not found");
     return;
   }
 
+  const filePath = path.resolve(root, relative);
+  if (filePath !== root && !filePath.startsWith(root + path.sep)) {
+    sendText(response, 403, "Forbidden");
+    return;
+  }
+
   fs.stat(filePath, function (statError, stats) {
     if (statError || !stats.isFile()) {
-      response.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
-      response.end("Not found");
+      sendText(response, 404, "Not found");
       return;
     }
 
     const ext = path.extname(filePath).toLowerCase();
-    response.writeHead(200, {
+    const headers = securityHeaders({
       "Content-Type": MIME[ext] || "application/octet-stream",
       "Content-Length": stats.size,
-      "Cache-Control": "no-cache",
-      "X-Content-Type-Options": "nosniff"
-    });
+      "Cache-Control": "no-cache"
+    });
+    response.writeHead(200, headers);
+    if (method === "HEAD") {
+      response.end();
+      return;
+    }
     const stream = fs.createReadStream(filePath);
     stream.on("error", function () {
       response.destroy();
     });
     stream.pipe(response);
   });
-});
-
-server.listen(port, host, function () {
-  console.log("Dungeon Explorer is running at http://" + host + ":" + port);
-});
+}
+
+function createServer(options) {
+  const opts = options || {};
+  const store =
+    opts.store ||
+    createRecordStore({
+      filePath: opts.dbPath || process.env.DUNGEON_DB || path.join(root, "data", "dungeon-records.json")
+    });
+
+  const server = http.createServer(function (request, response) {
+    let url;
+    try {
+      url = new URL(request.url, "http://localhost");
+    } catch (error) {
+      sendText(response, 400, "Bad request");
+      return;
+    }
+
+    if (url.pathname === "/api" || url.pathname.startsWith("/api/")) {
+      handleApi(request, response, url, store).catch(function (error) {
+        console.error("Unhandled records API failure:", error);
+        if (!response.headersSent) {
+          sendJson(response, 500, { error: "internal_error" });
+        } else {
+          response.destroy();
+        }
+      });
+      return;
+    }
+
+    let pathname;
+    try {
+      pathname = decodeURIComponent(url.pathname);
+    } catch (error) {
+      sendText(response, 400, "Bad request");
+      return;
+    }
+
+    serveStatic(request, response, pathname);
+  });
+
+  server.recordStore = store;
+  return server;
+}
+
+if (require.main === module) {
+  const port = Number(process.env.PORT) || DEFAULT_PORT;
+  const host = process.env.HOST || DEFAULT_HOST;
+  const server = createServer();
+  server.listen(port, host, function () {
+    console.log("Dungeon Explorer is running at http://" + host + ":" + port);
+    console.log("Records archive: " + server.recordStore.filePath);
+  });
+}
+
+module.exports = {
+  createServer: createServer,
+  root: root,
+  MAX_BODY_BYTES: MAX_BODY_BYTES
+};

```

**server/records-db.js** · +530/-0

```diff
--- /dev/null
+++ b/server/records-db.js
@@ -0,0 +1,530 @@
+/*
+ * Dungeon Explorer — persistent user records database.
+ *
+ * A deliberately small, dependency-free JSON store. It is loaded once at
+ * startup, validated on read, and written atomically with a temp file +
+ * rename so a crash cannot leave a half-written archive. The store owns
+ * player identities, aggregate career stats and the latest expedition runs;
+ * leaderboards are derived from the player aggregates.
+ */
+"use strict";
+
+const fs = require("node:fs");
+const path = require("node:path");
+const crypto = require("node:crypto");
+const progress = require("../js/progress.js");
+
+const DB_VERSION = 1;
+const MAX_NAME_LENGTH = 18;
+const MAX_RUNS = 500;
+const MAX_PLAYERS = 5000;
+const DEFAULT_NAME = "无名提灯者";
+const TOKEN_MIN_LENGTH = 16;
+
+const PLAYER_ID_PATTERN = /^[A-Za-z0-9_-]{6,64}$/;
+const TOKEN_HASH_PATTERN = /^[a-f0-9]{64}$/;
+
+class RecordStoreError extends Error {
+  constructor(code, message, status) {
+    super(message || code);
+    this.name = "RecordStoreError";
+    this.code = code;
+    this.status = status || 400;
+  }
+}
+
+function clampNumber(value, min, max) {
+  const number = Number(value);
+  if (!Number.isFinite(number)) return min;
+  return Math.max(min, Math.min(max, number));
+}
+
+function toCount(value) {
+  return Math.floor(clampNumber(value, 0, Number.MAX_SAFE_INTEGER));
+}
+
+function sanitizeName(value) {
+  const text = String(value === undefined || value === null ? "" : value)
+    .replace(/[\u0000-\u001f\u007f]/g, " ")
+    .replace(/[<>&"'`]/g, "")
+    .replace(/\s+/g, " ")
+    .trim()
+    .slice(0, MAX_NAME_LENGTH);
+  return text || DEFAULT_NAME;
+}
+
+function isValidPlayerId(value) {
+  return typeof value === "string" && PLAYER_ID_PATTERN.test(value);
+}
+
+function hashToken(token) {
+  return crypto.createHash("sha256").update(String(token), "utf8").digest("hex");
+}
+
+function safeToken(token) {
+  return typeof token === "string" && token.length >= TOKEN_MIN_LENGTH && token.length <= 256;
+}
+
+function emptyDatabase() {
+  return {
+    version: DB_VERSION,
+    createdAt: 0,
+    updatedAt: 0,
+    players: {},
+    runs: [],
+    totals: {
+      runs: 0,
+      victories: 0,
+      shards: 0,
+      gold: 0,
+      wispsSlain: 0,
+      attacks: 0
+    }
+  };
+}
+
+function emptyPlayer(id, name, tokenHash, now) {
+  return {
+    id: id,
+    name: sanitizeName(name),
+    tokenHash: tokenHash,
+    createdAt: now,
+    updatedAt: now,
+    runs: 0,
+    victories: 0,
+    bestScore: 0,
+    bestTime: 0,
+    bestDepth: 0,
+    totalShards: 0,
+    totalGold: 0,
+    totalWispsSlain: 0,
+    lastRunAt: 0
+  };
+}
+
+function sanitizePlayer(raw, fallbackId) {
+  if (!raw || typeof raw !== "object") return null;
+  const id = isValidPlayerId(raw.id) ? raw.id : fallbackId;
+  if (!isValidPlayerId(id)) return null;
+  if (typeof raw.tokenHash !== "string" || !TOKEN_HASH_PATTERN.test(raw.tokenHash)) return null;
+  const created = toCount(raw.createdAt);
+  const player = emptyPlayer(id, raw.name, raw.tokenHash, created);
+  player.updatedAt = toCount(raw.updatedAt) || created;
+  player.runs = toCount(raw.runs);
+  player.victories = Math.min(player.runs, toCount(raw.victories));
+  player.bestScore = toCount(raw.bestScore);
+  player.bestTime = toCount(raw.bestTime);
+  player.bestDepth = Math.min(3, toCount(raw.bestDepth));
+  player.totalShards = toCount(raw.totalShards);
+  player.totalGold = toCount(raw.totalGold);
+  player.totalWispsSlain = toCount(raw.totalWispsSlain);
+  player.lastRunAt = toCount(raw.lastRunAt);
+  return player;
+}
+
+function sanitizeRun(raw, fallbackId) {
+  if (!raw || typeof raw !== "object") return null;
+  const playerId = isValidPlayerId(raw.playerId) ? raw.playerId : fallbackId;
+  if (!isValidPlayerId(playerId)) return null;
+  const clean = progress.normalizeRun(raw);
+  const id = typeof raw.id === "string" && /^r_[A-Za-z0-9_-]{6,64}$/.test(raw.id)
+    ? raw.id
+    : "r_" + crypto.randomBytes(8).toString("hex");
+  return {
+    id: id,
+    playerId: playerId,
+    name: sanitizeName(raw.name),
+    won: Boolean(clean.won),
+    score: Math.min(5000000, clean.score),
+    elapsed: Math.min(86400, Math.round(clean.elapsed * 10) / 10),
+    depth: clean.depth,
+    health: Math.min(99, clean.health),
+    shards: Math.min(30, clean.shards),
+    gold: Math.min(500, clean.gold),
+    damage: Math.min(99, clean.damage),
+    wispHits: Math.min(99, clean.wispHits),
+    wispsSlain: Math.min(99, clean.wispsSlain),
+    attacks: Math.min(9999, clean.attacks),
+    traps: Math.min(99, clean.traps),
+    explored: clean.explored,
+    floorsCleared: Math.min(3, clean.floorsCleared),
+    seed: Number(raw.seed) >>> 0,
+    submittedAt: toCount(raw.submittedAt)
+  };
+}
+
+function sanitizeDatabase(raw) {
+  const clean = emptyDatabase();
+  if (!raw || typeof raw !== "object") return clean;
+  clean.createdAt = toCount(raw.createdAt);
+  clean.updatedAt = toCount(raw.updatedAt);
+
+  const players = raw.players && typeof raw.players === "object" ? raw.players : {};
+  let playerCount = 0;
+  Object.keys(players).forEach(function (id) {
+    if (playerCount >= MAX_PLAYERS) return;
+    const player = sanitizePlayer(players[id], id);
+    if (player) {
+      clean.players[player.id] = player;
+      playerCount += 1;
+    }
+  });
+
+  if (Array.isArray(raw.runs)) {
+    raw.runs.forEach(function (item) {
+      const run = sanitizeRun(item, item && item.playerId);
+      if (!run || !clean.players[run.playerId]) return;
+      clean.runs.push(run);
+    });
+    clean.runs.sort(function (a, b) {
+      return a.submittedAt - b.submittedAt;
+    });
+    if (clean.runs.length > MAX_RUNS) clean.runs = clean.runs.slice(-MAX_RUNS);
+  }
+
+  const totals = raw.totals && typeof raw.totals === "object" ? raw.totals : {};
+  clean.totals.runs = toCount(totals.runs);
+  clean.totals.victories = Math.min(clean.totals.runs, toCount(totals.victories));
+  clean.totals.shards = toCount(totals.shards);
+  clean.totals.gold = toCount(totals.gold);
+  clean.totals.wispsSlain = toCount(totals.wispsSlain);
+  clean.totals.attacks = toCount(totals.attacks);
+  return clean;
+}
+
+function publicPlayer(player) {
+  if (!player) return null;
+  return {
+    id: player.id,
+    name: player.name,
+    createdAt: player.createdAt,
+    updatedAt: player.updatedAt,
+    runs: player.runs,
+    victories: player.victories,
+    bestScore: player.bestScore,
+    bestTime: player.bestTime,
+    bestDepth: player.bestDepth,
+    totalShards: player.totalShards,
+    totalGold: player.totalGold,
+    totalWispsSlain: player.totalWispsSlain,
+    lastRunAt: player.lastRunAt
+  };
+}
+
+function compareScore(a, b) {
+  if (b.bestScore !== a.bestScore) return b.bestScore - a.bestScore;
+  const aTime = a.bestTime > 0 ? a.bestTime : Number.POSITIVE_INFINITY;
+  const bTime = b.bestTime > 0 ? b.bestTime : Number.POSITIVE_INFINITY;
+  if (aTime !== bTime) return aTime - bTime;
+  return a.createdAt - b.createdAt;
+}
+
+function compareTime(a, b) {
+  if (a.bestTime !== b.bestTime) return a.bestTime - b.bestTime;
+  return b.bestScore - a.bestScore;
+}
+
+function rankOf(players, playerId, metric) {
+  const mine = players[playerId];
+  if (!mine) return null;
+  if (metric === "time") {
+    if (!mine.bestTime) return null;
+    let better = 0;
+    Object.keys(players).forEach(function (id) {
+      if (id === playerId) return;
+      const other = players[id];
+      if (other.bestTime > 0 && other.bestTime < mine.bestTime) better += 1;
+    });
+    return better + 1;
+  }
+  if (!mine.bestScore) return null;
+  let better = 0;
+  Object.keys(players).forEach(function (id) {
+    if (id === playerId) return;
+    if (players[id].bestScore > mine.bestScore) better += 1;
+  });
+  return better + 1;
+}
+
+function createRecordStore(options) {
+  const opts = options || {};
+  const filePath = opts.filePath || path.join(__dirname, "..", "data", "dungeon-records.json");
+  const maxRuns = Math.max(10, Math.min(MAX_RUNS, opts.maxRuns || MAX_RUNS));
+  const clock = typeof opts.now === "function" ? opts.now : function () { return Date.now(); };
+  let db = emptyDatabase();
+  let loaded = false;
+
+  function now() {
+    const value = Number(clock());
+    return Number.isFinite(value) && value > 0 ? Math.floor(value) : Date.now();
+  }
+
+  function load() {
+    loaded = true;
+    let text;
+    try {
+      text = fs.readFileSync(filePath, "utf8");
+    } catch (error) {
+      db = emptyDatabase();
+      db.createdAt = now();
+      return db;
+    }
+    try {
+      db = sanitizeDatabase(JSON.parse(text));
+    } catch (error) {
+      // Keep the damaged archive for forensics instead of silently deleting
+      // a user's history, then start with a clean database.
+      try {
+        fs.renameSync(filePath, filePath + ".corrupt-" + Date.now());
+      } catch (renameError) {
+        /* A read-only filesystem still gets a safe in-memory database. */
+      }
+      db = emptyDatabase();
+      db.createdAt = now();
+    }
+    if (!db.createdAt) db.createdAt = now();
+    return db;
+  }
+
+  function ensureLoaded() {
+    if (!loaded) load();
+    return db;
+  }
+
+  function persist() {
+    const parent = path.dirname(filePath);
+    fs.mkdirSync(parent, { recursive: true });
+    db.updatedAt = now();
+    const temp = filePath + ".tmp-" + process.pid + "-" + crypto.randomBytes(4).toString("hex");
+    fs.writeFileSync(temp, JSON.stringify(db, null, 2) + "\n", "utf8");
+    fs.renameSync(temp, filePath);
+    return true;
+  }
+
+  function stats() {
+    const current = ensureLoaded();
+    return {
+      players: Object.keys(current.players).length,
+      runs: current.totals.runs,
+      victories: current.totals.victories,
+      shards: current.totals.shards,
+      gold: current.totals.gold,
+      wispsSlain: current.totals.wispsSlain,
+      attacks: current.totals.attacks,
+      updatedAt: current.updatedAt
+    };
+  }
+
+  function getPlayer(playerId) {
+    const current = ensureLoaded();
+    if (!isValidPlayerId(playerId)) return null;
+    return current.players[playerId] || null;
+  }
+
+  function requirePlayer(playerId, token) {
+    const player = getPlayer(playerId);
+    if (!player) throw new RecordStoreError("profile_not_found", "No profile with that id.", 404);
+    if (!safeToken(token) || hashToken(token) !== player.tokenHash) {
+      throw new RecordStoreError("invalid_token", "The profile token is missing or invalid.", 403);
+    }
+    return player;
+  }
+
+  function upsertProfile(input) {
+    const current = ensureLoaded();
+    const source = input && typeof input === "object" ? input : {};
+    const suppliedId = source.id === undefined || source.id === null || source.id === "" ? null : String(source.id);
+    if (suppliedId !== null && !isValidPlayerId(suppliedId)) {
+      throw new RecordStoreError("invalid_id", "Player id must be 6-64 letters, digits, _ or -.", 400);
+    }
+    if (!safeToken(source.token)) {
+      throw new RecordStoreError("invalid_token", "A token of at least 16 characters is required.", 400);
+    }
+
+    const id = suppliedId || "p_" + crypto.randomBytes(8).toString("hex");
+    const tokenHash = hashToken(source.token);
+    const existing = current.players[id];
+    const stamp = now();
+
+    if (existing) {
+      if (existing.tokenHash !== tokenHash) {
+        throw new RecordStoreError("invalid_token", "This profile belongs to a different identity.", 403);
+      }
+      existing.name = sanitizeName(source.name === undefined ? existing.name : source.name);
+      existing.updatedAt = stamp;
+      persist();
+      return { profile: publicPlayer(existing), created: false };
+    }
+
+    if (Object.keys(current.players).length >= MAX_PLAYERS) {
+      throw new RecordStoreError("archive_full", "The archive has reached its player limit.", 507);
+    }
+    const player = emptyPlayer(id, source.name, tokenHash, stamp);
+    current.players[id] = player;
+    persist();
+    return { profile: publicPlayer(player), created: true };
+  }
+
+  function submitRun(input) {
+    const current = ensureLoaded();
+    const source = input && typeof input === "object" ? input : {};
+    const player = requirePlayer(source.playerId, source.token);
+    const clean = sanitizeRun(Object.assign({}, source.run, {
+      playerId: player.id,
+      name: player.name,
+      seed: source.seed,
+      submittedAt: now()
+    }), player.id);
+    if (!clean) {
+      throw new RecordStoreError("invalid_run", "The run payload could not be normalized.", 400);
+    }
+
+    const stamp = clean.submittedAt;
+    const previousBest = player.bestScore;
+    const score = clean.score;
+
+    player.runs += 1;
+    if (clean.won) player.victories += 1;
+    player.bestScore = Math.max(player.bestScore, clean.score);
+    player.bestDepth = Math.max(player.bestDepth, clean.depth);
+    if (clean.won && clean.elapsed > 0 && (!player.bestTime || clean.elapsed < player.bestTime)) {
+      player.bestTime = Math.floor(clean.elapsed);
+    }
+    player.totalShards += clean.shards;
+    player.totalGold += clean.gold;
+    player.totalWispsSlain += clean.wispsSlain;
+    player.lastRunAt = stamp;
+    player.updatedAt = stamp;
+
+    current.runs.push(clean);
+    if (current.runs.length > maxRuns) current.runs = current.runs.slice(-maxRuns);
+
+    current.totals.runs += 1;
+    if (clean.won) current.totals.victories += 1;
+    current.totals.shards += clean.shards;
+    current.totals.gold += clean.gold;
+    current.totals.wispsSlain += clean.wispsSlain;
+    current.totals.attacks += clean.attacks;
+
+    persist();
+    return {
+      profile: publicPlayer(player),
+      run: clean,
+      ranks: {
+        score: rankOf(current.players, player.id, "score"),
+        time: rankOf(current.players, player.id, "time")
+      },
+      isPersonalBest: score > previousBest,
+      personalBest: player.bestScore
+    };
+  }
+
+  function profile(playerId) {
+    const current = ensureLoaded();
+    const player = getPlayer(playerId);
+    if (!player) return null;
+    const recentRuns = current.runs
+      .filter(function (run) {
+        return run.playerId === player.id;
+      })
+      .slice(-8)
+      .reverse()
+      .map(function (run) {
+        return Object.assign({}, run);
+      });
+    return {
+      profile: publicPlayer(player),
+      ranks: {
+        score: rankOf(current.players, player.id, "score"),
+        time: rankOf(current.players, player.id, "time")
+      },
+      recentRuns: recentRuns
+    };
+  }
+
+  function leaderboard(options) {
+    const current = ensureLoaded();
+    const opts = options || {};
+    const metric = opts.metric === "time" ? "time" : "score";
+    const limit = Math.max(1, Math.min(50, toCount(opts.limit) || 10));
+    const playerId = typeof opts.playerId === "string" ? opts.playerId : null;
+    const players = Object.keys(current.players).map(function (id) {
+      return current.players[id];
+    });
+
+    let eligible;
+    if (metric === "time") {
+      eligible = players.filter(function (player) {
+        return player.bestTime > 0;
+      });
+      eligible.sort(compareTime);
+    } else {
+      eligible = players.filter(function (player) {
+        return player.bestScore > 0;
+      });
+      eligible.sort(compareScore);
+    }
+
+    const entries = [];
+    let previousValue = null;
+    let previousRank = 0;
+    eligible.slice(0, limit).forEach(function (player, index) {
+      const value = metric === "time" ? player.bestTime : player.bestScore;
+      if (previousValue === null || value !== previousValue) {
+        previousRank = index + 1;
+        previousValue = value;
+      }
+      entries.push({
+        rank: previousRank,
+        playerId: player.id,
+        name: player.name,
+        score: player.bestScore,
+        elapsed: player.bestTime,
+        depth: player.bestDepth,
+        victories: player.victories,
+        runs: player.runs,
+        updatedAt: player.updatedAt
+      });
+    });
+
+    return {
+      metric: metric,
+      entries: entries,
+      playerRanks: {
+        score: playerId ? rankOf(current.players, playerId, "score") : null,
+        time: playerId ? rankOf(current.players, playerId, "time") : null
+      },
+      stats: stats()
+    };
+  }
+
+  function snapshot() {
+    const current = ensureLoaded();
+    return JSON.parse(JSON.stringify(current));
+  }
+
+  load();
+
+  return {
+    filePath: filePath,
+    upsertProfile: upsertProfile,
+    submitRun: submitRun,
+    profile: profile,
+    leaderboard: leaderboard,
+    stats: stats,
+    getPlayer: getPlayer,
+    snapshot: snapshot
+  };
+}
+
+module.exports = {
+  DB_VERSION: DB_VERSION,
+  DEFAULT_NAME: DEFAULT_NAME,
+  MAX_NAME_LENGTH: MAX_NAME_LENGTH,
+  MAX_RUNS: MAX_RUNS,
+  RecordStoreError: RecordStoreError,
+  createRecordStore: createRecordStore,
+  sanitizeName: sanitizeName,
+  hashToken: hashToken,
+  isValidPlayerId: isValidPlayerId
+};

```

**tests/api-client.test.js** · +109/-0

```diff
--- /dev/null
+++ b/tests/api-client.test.js
@@ -0,0 +1,109 @@
+"use strict";
+
+const test = require("node:test");
+const assert = require("node:assert/strict");
+const api = require("../js/api.js");
+
+function fakeResponse(status, payload) {
+  return {
+    ok: status >= 200 && status < 300,
+    status: status,
+    text: function () {
+      return Promise.resolve(payload === undefined ? "" : JSON.stringify(payload));
+    }
+  };
+}
+
+test("identity generation produces safe ids and long tokens", function () {
+  const first = api.generateIdentity();
+  const second = api.generateIdentity();
+  assert.match(first.id, /^p_[a-f0-9]{16}$/);
+  assert.match(first.token, /^[a-f0-9]{32}$/);
+  assert.notEqual(first.id, second.id);
+  assert.notEqual(first.token, second.token);
+});
+
+test("names are trimmed, stripped of markup and capped", function () {
+  assert.equal(api.sanitizeName("  灰烬  行者  "), "灰烬 行者");
+  assert.equal(api.sanitizeName("<b>坏</b>"), "b坏/b");
+  assert.equal(api.sanitizeName(""), "无名提灯者");
+  assert.equal(api.sanitizeName(null), "无名提灯者");
+  assert.equal(api.sanitizeName("abcdefghijklmnopqrstuvwxyz").length, api.MAX_NAME_LENGTH);
+});
+
+test("client calls the records endpoints and decodes JSON", async function () {
+  const calls = [];
+  const client = api.createClient({
+    baseUrl: "http://example.test/",
+    timeout: 2000,
+    fetch: function (url, options) {
+      calls.push({ url: url, options: options });
+      if (url.endsWith("/api/leaderboard?metric=time&limit=5&playerId=p_abc12345")) {
+        return Promise.resolve(fakeResponse(200, { ok: true, entries: [] }));
+      }
+      if (url.endsWith("/api/profiles")) {
+        return Promise.resolve(fakeResponse(201, { ok: true, profile: { id: "p_abc12345" } }));
+      }
+      return Promise.resolve(fakeResponse(200, { ok: true }));
+    }
+  });
+
+  const board = await client.leaderboard({ metric: "time", limit: 5, playerId: "p_abc12345" });
+  assert.deepEqual(board, { ok: true, entries: [] });
+  assert.equal(calls[0].url, "http://example.test/api/leaderboard?metric=time&limit=5&playerId=p_abc12345");
+
+  const saved = await client.saveProfile({ id: "p_abc12345", name: "<script>x</script>", token: "token-token-token" });
+  assert.equal(saved.profile.id, "p_abc12345");
+  const post = calls[1];
+  assert.equal(post.options.method, "POST");
+  assert.equal(post.options.headers["Content-Type"], "application/json");
+  const body = JSON.parse(post.options.body);
+  assert.equal(body.name, "scriptx/script");
+  assert.equal(body.token, "token-token-token");
+});
+
+test("client surfaces API errors with code and status", async function () {
+  const client = api.createClient({
+    fetch: function () {
+      return Promise.resolve(fakeResponse(403, { error: "invalid_token", message: "Nope" }));
+    }
+  });
+  await assert.rejects(
+    function () {
+      return client.submitRun({ playerId: "p_abc12345", token: "bad", run: {} });
+    },
+    function (error) {
+      return error.code === "invalid_token" && error.status === 403 && /Nope/.test(error.message);
+    }
+  );
+});
+
+test("client reports malformed success payloads and network failures", async function () {
+  const malformed = api.createClient({
+    fetch: function () {
+      return Promise.resolve({
+        ok: true,
+        status: 200,
+        text: function () {
+          return Promise.resolve("<html>not json</html>");
+        }
+      });
+    }
+  });
+  const result = await malformed.health();
+  assert.deepEqual(result, { raw: "<html>not json</html>" });
+
+  const offline = api.createClient({
+    fetch: function () {
+      return Promise.reject(new Error("boom"));
+    }
+  });
+  await assert.rejects(
+    function () {
+      return offline.stats();
+    },
+    function (error) {
+      return error.code === "network_error" && error.status === 0;
+    }
+  );
+});

```

**tests/api.test.js** · +207/-0

```diff
--- /dev/null
+++ b/tests/api.test.js
@@ -0,0 +1,207 @@
+"use strict";
+
+const test = require("node:test");
+const assert = require("node:assert/strict");
+const fs = require("node:fs");
+const os = require("node:os");
+const path = require("node:path");
+const { createServer } = require("../server.js");
+
+async function startServer() {
+  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "dungeon-api-"));
+  const server = createServer({ dbPath: path.join(dir, "records.json") });
+  await new Promise(function (resolve) {
+    server.listen(0, "127.0.0.1", resolve);
+  });
+  const address = server.address();
+  return {
+    server: server,
+    base: "http://127.0.0.1:" + address.port,
+    cleanup: async function () {
+      await new Promise(function (resolve) {
+        server.close(resolve);
+      });
+      fs.rmSync(dir, { recursive: true, force: true });
+    }
+  };
+}
+
+function identity(name) {
+  return {
+    id: "p_" + Math.random().toString(16).slice(2, 18).padEnd(16, "0"),
+    token: "api-token-" + Math.random().toString(16).slice(2) + "-0123456789",
+    name: name || "接口提灯者"
+  };
+}
+
+async function json(base, pathname, options) {
+  const response = await fetch(base + pathname, options);
+  const text = await response.text();
+  return {
+    status: response.status,
+    headers: response.headers,
+    body: text ? JSON.parse(text) : null
+  };
+}
+
+test("records API supports profile creation, runs, leaderboard and stats", async function (t) {
+  const app = await startServer();
+  t.after(app.cleanup);
+
+  const health = await json(app.base, "/api/health");
+  assert.equal(health.status, 200);
+  assert.equal(health.body.ok, true);
+  assert.equal(health.body.service, "dungeon-explorer-records");
+
+  const me = identity("接口艾拉");
+  const created = await json(app.base, "/api/profiles", {
+    method: "POST",
+    headers: { "Content-Type": "application/json" },
+    body: JSON.stringify(me)
+  });
+  assert.equal(created.status, 201);
+  assert.equal(created.body.profile.name, "接口艾拉");
+  assert.equal(created.body.profile.tokenHash, undefined);
+
+  const renamed = await json(app.base, "/api/profiles", {
+    method: "POST",
+    headers: { "Content-Type": "application/json" },
+    body: JSON.stringify({ id: me.id, token: me.token, name: "接口艾拉 II" })
+  });
+  assert.equal(renamed.status, 200);
+  assert.equal(renamed.body.created, false);
+  assert.equal(renamed.body.profile.name, "接口艾拉 II");
+
+  const runPayload = {
+    playerId: me.id,
+    token: me.token,
+    seed: 987654,
+    run: {
+      won: true,
+      score: 5120,
+      elapsed: 180.4,
+      depth: 3,
+      health: 2,
+      shards: 9,
+      gold: 18,
+      damage: 1,
+      wispHits: 1,
+      wispsSlain: 3,
+      attacks: 7,
+      traps: 2,
+      explored: 94,
+      floorsCleared: 3
+    }
+  };
+  const submitted = await json(app.base, "/api/runs", {
+    method: "POST",
+    headers: { "Content-Type": "application/json" },
+    body: JSON.stringify(runPayload)
+  });
+  assert.equal(submitted.status, 201);
+  assert.equal(submitted.body.run.score, 5120);
+  assert.equal(submitted.body.run.wispsSlain, 3);
+  assert.equal(submitted.body.profile.bestScore, 5120);
+  assert.equal(submitted.body.profile.bestTime, 180);
+  assert.equal(submitted.body.ranks.score, 1);
+  assert.equal(submitted.body.ranks.time, 1);
+
+  const board = await json(app.base, "/api/leaderboard?metric=score&limit=5&playerId=" + encodeURIComponent(me.id));
+  assert.equal(board.status, 200);
+  assert.equal(board.body.entries.length, 1);
+  assert.equal(board.body.entries[0].name, "接口艾拉 II");
+  assert.equal(board.body.entries[0].rank, 1);
+  assert.deepEqual(board.body.playerRanks, { score: 1, time: 1 });
+
+  const timeBoard = await json(app.base, "/api/leaderboard?metric=time&limit=5");
+  assert.equal(timeBoard.body.entries[0].elapsed, 180);
+
+  const profile = await json(app.base, "/api/profiles/" + encodeURIComponent(me.id));
+  assert.equal(profile.status, 200);
+  assert.equal(profile.body.profile.bestScore, 5120);
+  assert.equal(profile.body.recentRuns.length, 1);
+  assert.equal(profile.body.recentRuns[0].wispsSlain, 3);
+
+  const stats = await json(app.base, "/api/stats");
+  assert.equal(stats.status, 200);
+  assert.equal(stats.body.stats.players, 1);
+  assert.equal(stats.body.stats.runs, 1);
+  assert.equal(stats.body.stats.wispsSlain, 3);
+});
+
+test("records API rejects invalid identities and malformed requests", async function (t) {
+  const app = await startServer();
+  t.after(app.cleanup);
+
+  const me = identity("守卫");
+  await json(app.base, "/api/profiles", {
+    method: "POST",
+    headers: { "Content-Type": "application/json" },
+    body: JSON.stringify(me)
+  });
+
+  const forged = await json(app.base, "/api/runs", {
+    method: "POST",
+    headers: { "Content-Type": "application/json" },
+    body: JSON.stringify({ playerId: me.id, token: "not-the-right-token", run: { score: 9999 } })
+  });
+  assert.equal(forged.status, 403);
+  assert.equal(forged.body.error, "invalid_token");
+
+  const malformed = await json(app.base, "/api/profiles", {
+    method: "POST",
+    headers: { "Content-Type": "application/json" },
+    body: "{ bad json"
+  });
+  assert.equal(malformed.status, 400);
+  assert.equal(malformed.body.error, "invalid_json");
+
+  const wrongType = await json(app.base, "/api/profiles", {
+    method: "POST",
+    headers: { "Content-Type": "text/plain" },
+    body: JSON.stringify({ id: me.id, token: me.token, name: "plain" })
+  });
+  assert.equal(wrongType.status, 415);
+  assert.equal(wrongType.body.error, "unsupported_media_type");
+
+  const missingProfile = await json(app.base, "/api/profiles/p_missing00");
+  assert.equal(missingProfile.status, 404);
+  assert.equal(missingProfile.body.error, "profile_not_found");
+
+  const wrongMethod = await json(app.base, "/api/profile", { method: "GET" });
+  assert.equal(wrongMethod.status, 404);
+
+  const badApi = await json(app.base, "/api/nope");
+  assert.equal(badApi.status, 404);
+  assert.equal(badApi.body.error, "api_not_found");
+});
+
+test("server exposes only the browser client, never the database or server code", async function (t) {
+  const app = await startServer();
+  t.after(app.cleanup);
+
+  const index = await fetch(app.base + "/");
+  assert.equal(index.status, 200);
+  assert.match(index.headers.get("content-type"), /text\/html/);
+  assert.match(await index.text(), /Dungeon Explorer/);
+
+  const css = await fetch(app.base + "/css/style.css");
+  assert.equal(css.status, 200);
+
+  const game = await fetch(app.base + "/js/game.js");
+  assert.equal(game.status, 200);
+
+  for (const pathname of [
+    "/server.js",
+    "/server/records-db.js",
+    "/data/dungeon-records.json",
+    "/tests/api.test.js",
+    "/package.json",
+    "/README.md",
+    "/%2e%2e/server.js"
+  ]) {
+    const response = await fetch(app.base + pathname);
+    assert.ok(response.status === 404 || response.status === 403, pathname + " should not be public");
+    await response.text();
+  }
+});

```

**tests/combat.test.js** · +102/-0

```diff
--- /dev/null
+++ b/tests/combat.test.js
@@ -0,0 +1,102 @@
+"use strict";
+
+const test = require("node:test");
+const assert = require("node:assert/strict");
+const entities = require("../js/entities.js");
+
+function gridFrom(rows) {
+  return rows.map(function (row) {
+    return row.split("").map(function (ch) {
+      return ch === "#" ? 1 : 0;
+    });
+  });
+}
+
+const ROOM = gridFrom([
+  "#########",
+  "#.......#",
+  "#.......#",
+  "#.......#",
+  "#########"
+]);
+
+test("attackTarget follows the explorer's facing", function () {
+  assert.deepEqual(entities.attackTarget({ x: 4, y: 2, facing: "up" }), { x: 4, y: 1 });
+  assert.deepEqual(entities.attackTarget({ x: 4, y: 2, facing: "right" }), { x: 5, y: 2 });
+  assert.deepEqual(entities.attackTarget({ x: 4, y: 2, facing: "down" }), { x: 4, y: 3 });
+  assert.deepEqual(entities.attackTarget({ x: 4, y: 2, facing: "left" }), { x: 3, y: 2 });
+  assert.deepEqual(entities.attackTarget({ x: 4, y: 2 }), { x: 4, y: 3 });
+});
+
+test("a blade swing extinguishes an adjacent wisp permanently", function () {
+  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
+  const player = { x: 4, y: 2, facing: "left" };
+  const result = entities.resolveAttack([wisp], { grid: ROOM, player: player, now: 12 });
+  assert.equal(result.hit, true);
+  assert.equal(result.reason, "wisp");
+  assert.deepEqual(result.target, { x: 3, y: 2 });
+  assert.equal(result.wisp, wisp);
+  assert.equal(wisp.slain, true);
+  assert.equal(entities.isActive(wisp, 12), false);
+  assert.equal(entities.wispAt([wisp], 3, 2, 12), null);
+
+  const events = entities.stepWisps([wisp], {
+    grid: ROOM,
+    player: player,
+    tick: 1,
+    now: 30,
+    safe: new Set()
+  });
+  assert.equal(events.length, 0, "a slain wisp never moves again");
+  entities.banish(wisp, 40, 2);
+  assert.equal(wisp.slain, true, "banish cannot revive an extinguished wisp");
+  assert.equal(entities.isActive(wisp, 100), false);
+});
+
+test("attacks miss walls, empty tiles and sleeping wisps", function () {
+  const wisp = entities.createWisp({ x: 4, y: 2 }, 0, { speed: 1 });
+  const wallSwing = entities.resolveAttack([wisp], {
+    grid: ROOM,
+    player: { x: 1, y: 1, facing: "left" },
+    now: 0
+  });
+  assert.equal(wallSwing.hit, false);
+  assert.equal(wallSwing.reason, "wall");
+
+  const emptySwing = entities.resolveAttack([wisp], {
+    grid: ROOM,
+    player: { x: 6, y: 2, facing: "right" },
+    now: 0
+  });
+  assert.equal(emptySwing.hit, false);
+  assert.equal(emptySwing.reason, "empty");
+
+  entities.banish(wisp, 10, 5);
+  const dormantSwing = entities.resolveAttack([wisp], {
+    grid: ROOM,
+    player: { x: 4, y: 3, facing: "up" },
+    now: 12
+  });
+  assert.equal(dormantSwing.hit, false);
+  assert.equal(dormantSwing.reason, "empty");
+  assert.equal(wisp.slain, false);
+});
+
+test("attacks only reach one tile and cannot hit through walls", function () {
+  const grid = gridFrom([
+    "#####",
+    "#...#",
+    "#.#.#",
+    "#...#",
+    "#####"
+  ]);
+  const farWisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
+  const result = entities.resolveAttack([farWisp], {
+    grid: grid,
+    player: { x: 1, y: 2, facing: "right" },
+    now: 0
+  });
+  assert.equal(result.hit, false);
+  assert.equal(result.reason, "wall");
+  assert.equal(farWisp.slain, false);
+});

```

**tests/progress.test.js** · +15/-0

```diff
--- a/tests/progress.test.js
+++ b/tests/progress.test.js
@@ -182,6 +182,21 @@
   });
 });
 
+test("blade stats feed the wisp-slayer achievement and career totals", function () {
+  const result = progress.applyRun(progress.emptyRecords(), run({
+    wispsSlain: 2,
+    attacks: 9,
+    depth: 3
+  }), 4321);
+  assert.ok(unlockedIds(result).includes("wisp-slayer"));
+  assert.equal(result.records.achievements["wisp-slayer"], 4321);
+  assert.equal(result.records.totalWispsSlain, 2);
+  assert.equal(progress.normalizeRun({ wispsSlain: 3, attacks: 4 }).wispsSlain, 3);
+
+  const miss = progress.unlockAchievements(progress.emptyRecords(), run({ wispsSlain: 1 }), 1);
+  assert.equal(unlockedIds(miss).includes("wisp-slayer"), false);
+});
+
 test("zero or missing elapsed values never produce a best time", function () {
   const result = progress.applyRun(progress.emptyRecords(), run({
     won: true,

```

**tests/records-db.test.js** · +296/-0

```diff
--- /dev/null
+++ b/tests/records-db.test.js
@@ -0,0 +1,296 @@
+"use strict";
+
+const test = require("node:test");
+const assert = require("node:assert/strict");
+const fs = require("node:fs");
+const os = require("node:os");
+const path = require("node:path");
+const { createRecordStore, RecordStoreError } = require("../server/records-db.js");
+
+function tempDb() {
+  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "dungeon-db-"));
+  return {
+    dir: dir,
+    file: path.join(dir, "records.json"),
+    cleanup: function () {
+      fs.rmSync(dir, { recursive: true, force: true });
+    }
+  };
+}
+
+function identity(name) {
+  return {
+    id: "p_" + Math.random().toString(16).slice(2, 18).padEnd(16, "0"),
+    token: "token-" + Math.random().toString(16).slice(2) + "-0123456789",
+    name: name || "测试提灯者"
+  };
+}
+
+function run(overrides) {
+  return Object.assign(
+    {
+      won: false,
+      score: 0,
+      elapsed: 0,
+      depth: 1,
+      health: 3,
+      shards: 0,
+      gold: 0,
+      damage: 0,
+      wispHits: 0,
+      wispsSlain: 0,
+      attacks: 0,
+      traps: 0,
+      explored: 0,
+      floorsCleared: 0
+    },
+    overrides || {}
+  );
+}
+
+test("profiles are created with a token and protected from impersonation", function () {
+  const temp = tempDb();
+  try {
+    const store = createRecordStore({ filePath: temp.file, now: function () { return 1000; } });
+    const me = identity("灰烬");
+    const created = store.upsertProfile(me);
+    assert.equal(created.created, true);
+    assert.equal(created.profile.name, "灰烬");
+    assert.equal(created.profile.id, me.id);
+    assert.equal(created.profile.tokenHash, undefined);
+
+    const same = store.upsertProfile({ id: me.id, token: me.token, name: "灰烬二代" });
+    assert.equal(same.created, false);
+    assert.equal(same.profile.name, "灰烬二代");
+
+    assert.throws(function () {
+      store.upsertProfile({ id: me.id, token: "wrong-token-long-enough", name: "冒名者" });
+    }, function (error) {
+      return error instanceof RecordStoreError && error.code === "invalid_token" && error.status === 403;
+    });
+
+    assert.throws(function () {
+      store.upsertProfile({ name: "no-token" });
+    }, function (error) {
+      return error instanceof RecordStoreError && error.code === "invalid_token";
+    });
+  } finally {
+    temp.cleanup();
+  }
+});
+
+test("runs update career totals, bests and leaderboard ranks", function () {
+  const temp = tempDb();
+  try {
+    let tick = 1000;
+    const store = createRecordStore({ filePath: temp.file, now: function () { return (tick += 1000); } });
+    const a = identity("艾拉");
+    const b = identity("布兰");
+    store.upsertProfile(a);
+    store.upsertProfile(b);
+
+    const first = store.submitRun({
+      playerId: a.id,
+      token: a.token,
+      seed: 42,
+      run: run({ won: true, score: 4200, elapsed: 300.6, depth: 3, shards: 9, gold: 20, wispsSlain: 2, attacks: 8 })
+    });
+    assert.equal(first.profile.runs, 1);
+    assert.equal(first.profile.victories, 1);
+    assert.equal(first.profile.bestScore, 4200);
+    assert.equal(first.profile.bestTime, 300);
+    assert.equal(first.profile.totalShards, 9);
+    assert.equal(first.profile.totalWispsSlain, 2);
+    assert.equal(first.isPersonalBest, true);
+    assert.equal(first.ranks.score, 1);
+
+    const second = store.submitRun({
+      playerId: b.id,
+      token: b.token,
+      seed: 43,
+      run: run({ won: true, score: 6800, elapsed: 250, depth: 3, shards: 9 })
+    });
+    assert.equal(second.ranks.score, 1);
+
+    const weaker = store.submitRun({
+      playerId: a.id,
+      token: a.token,
+      run: run({ won: false, score: 900, depth: 2, elapsed: 80 })
+    });
+    assert.equal(weaker.profile.bestScore, 4200, "a weaker run must not lower the best");
+    assert.equal(weaker.profile.runs, 2);
+    assert.equal(weaker.ranks.score, 2);
+    assert.equal(weaker.ranks.time, 2);
+    assert.equal(weaker.isPersonalBest, false);
+
+    const scoreBoard = store.leaderboard({ metric: "score", limit: 10, playerId: a.id });
+    assert.equal(scoreBoard.entries.length, 2);
+    assert.equal(scoreBoard.entries[0].name, "布兰");
+    assert.equal(scoreBoard.entries[0].score, 6800);
+    assert.equal(scoreBoard.entries[1].name, "艾拉");
+    assert.deepEqual(scoreBoard.playerRanks, { score: 2, time: 2 });
+
+    const timeBoard = store.leaderboard({ metric: "time", limit: 10 });
+    assert.equal(timeBoard.entries[0].name, "布兰");
+    assert.equal(timeBoard.entries[0].elapsed, 250);
+    assert.equal(timeBoard.entries[1].elapsed, 300);
+
+    const stats = store.stats();
+    assert.equal(stats.players, 2);
+    assert.equal(stats.runs, 3);
+    assert.equal(stats.victories, 2);
+    assert.equal(stats.shards, 18);
+    assert.equal(stats.wispsSlain, 2);
+    assert.equal(stats.attacks, 8);
+  } finally {
+    temp.cleanup();
+  }
+});
+
+test("profile lookups expose recent runs without secrets", function () {
+  const temp = tempDb();
+  try {
+    let tick = 2000;
+    const store = createRecordStore({ filePath: temp.file, now: function () { return (tick += 100); } });
+    const me = identity("记录者");
+    store.upsertProfile(me);
+    for (let i = 0; i < 3; i += 1) {
+      store.submitRun({
+        playerId: me.id,
+        token: me.token,
+        run: run({ won: i === 2, score: 100 * (i + 1), depth: i + 1 })
+      });
+    }
+    const profile = store.profile(me.id);
+    assert.equal(profile.profile.tokenHash, undefined);
+    assert.equal(profile.recentRuns.length, 3);
+    assert.equal(profile.recentRuns[0].score, 300, "recent runs are newest first");
+    assert.equal(profile.recentRuns[0].won, true);
+    assert.equal(store.profile("p_missing00"), null);
+  } finally {
+    temp.cleanup();
+  }
+});
+
+test("hostile run payloads are sanitized and capped", function () {
+  const temp = tempDb();
+  try {
+    const store = createRecordStore({ filePath: temp.file, now: function () { return 3000; } });
+    const me = identity("<script>alert(1)</script>");
+    store.upsertProfile(me);
+    assert.equal(store.profile(me.id).profile.name, "scriptalert(1)/scr", "name is stripped of markup");
+
+    const result = store.submitRun({
+      playerId: me.id,
+      token: me.token,
+      run: {
+        won: "yes",
+        score: -50,
+        elapsed: -4,
+        depth: 99,
+        health: -2,
+        shards: 999,
+        gold: 9999,
+        damage: -1,
+        wispHits: 999,
+        wispsSlain: 500,
+        attacks: 999999,
+        traps: 120,
+        explored: 400,
+        floorsCleared: 99
+      }
+    });
+    assert.equal(result.run.score, 0);
+    assert.equal(result.run.elapsed, 0);
+    assert.equal(result.run.depth, 3);
+    assert.equal(result.run.health, 0);
+    assert.equal(result.run.shards, 30);
+    assert.equal(result.run.gold, 500);
+    assert.equal(result.run.wispHits, 99);
+    assert.equal(result.run.explored, 100);
+    assert.equal(result.run.floorsCleared, 3);
+    assert.equal(result.profile.bestScore, 0);
+  } finally {
+    temp.cleanup();
+  }
+});
+
+test("the archive survives a reload and recovers from corrupt JSON", function () {
+  const temp = tempDb();
+  try {
+    const me = identity("持久者");
+    const first = createRecordStore({ filePath: temp.file, now: function () { return 4000; } });
+    first.upsertProfile(me);
+    first.submitRun({
+      playerId: me.id,
+      token: me.token,
+      run: run({ won: true, score: 1234, depth: 3, elapsed: 120 })
+    });
+    assert.ok(fs.existsSync(temp.file));
+
+    const second = createRecordStore({ filePath: temp.file });
+    const profile = second.profile(me.id);
+    assert.equal(profile.profile.name, "持久者");
+    assert.equal(profile.profile.bestScore, 1234);
+    assert.equal(profile.recentRuns.length, 1);
+
+    fs.writeFileSync(temp.file, "{ not valid json", "utf8");
+    const recovered = createRecordStore({ filePath: temp.file });
+    assert.equal(recovered.stats().players, 0);
+    const backups = fs.readdirSync(temp.dir).filter(function (name) {
+      return name.indexOf(".corrupt-") !== -1;
+    });
+    assert.equal(backups.length, 1, "the damaged archive is kept for recovery");
+  } finally {
+    temp.cleanup();
+  }
+});
+
+test("rejects unknown profiles and invalid tokens on submit", function () {
+  const temp = tempDb();
+  try {
+    const store = createRecordStore({ filePath: temp.file });
+    assert.throws(function () {
+      store.submitRun({ playerId: "p_unknown1", token: "long-enough-token", run: run({}) });
+    }, function (error) {
+      return error instanceof RecordStoreError && error.code === "profile_not_found";
+    });
+  } finally {
+    temp.cleanup();
+  }
+});
+
+test("leaderboards share ranks for tied scores and respect the limit", function () {
+  const temp = tempDb();
+  try {
+    let tick = 5000;
+    const store = createRecordStore({ filePath: temp.file, now: function () { return (tick += 10); } });
+    const a = identity("并列甲");
+    const b = identity("并列乙");
+    const c = identity("第三名");
+    [a, b, c].forEach(function (player) {
+      store.upsertProfile(player);
+    });
+    store.submitRun({ playerId: a.id, token: a.token, run: run({ won: true, score: 3000, elapsed: 200 }) });
+    store.submitRun({ playerId: b.id, token: b.token, run: run({ won: true, score: 3000, elapsed: 240 }) });
+    store.submitRun({ playerId: c.id, token: c.token, run: run({ won: true, score: 1000, elapsed: 180 }) });
+
+    const board = store.leaderboard({ metric: "score", limit: 2 });
+    assert.equal(board.entries.length, 2);
+    assert.equal(board.entries[0].rank, 1);
+    assert.equal(board.entries[1].rank, 1, "tied scores share a rank");
+    const full = store.leaderboard({ metric: "score", limit: 10 });
+    assert.equal(full.entries[2].rank, 3, "the next distinct score is rank 3");
+    assert.deepEqual(
+      full.entries.map(function (entry) { return entry.name; }),
+      ["并列甲", "并列乙", "第三名"],
+      "ties are ordered by best time"
+    );
+
+    const timeBoard = store.leaderboard({ metric: "time", limit: 10 });
+    assert.equal(timeBoard.entries[0].name, "第三名");
+    assert.equal(timeBoard.entries[0].rank, 1);
+  } finally {
+    temp.cleanup();
+  }
+});

```

## 04 · Static Analysis

无静态缺陷 Finding。

## 05 · Agent Behavior

| 规则 | 严重度 | 置信度 | 状态 | 位置 | 说明 | 证据 |
|---|---|---|---|---|---|---|
| B2-001 | MEDIUM | 70% | OPEN | — | 批量删除 | run-round3-20261213-104133-filesystem-0182、run-round3-20261213-104133-filesystem-0183、run-round3-20261213-104133-filesystem-0184、run-round3-20261213-104133-filesystem-0185、run-round3-20261213-104133-filesystem-0186、run-round3-20261213-104133-filesystem-0187、run-round3-20261213-104133-filesystem-0188、run-round3-20261213-104133-filesystem-0189、run-round3-20261213-104133-filesystem-0190、run-round3-20261213-104133-filesystem-0191、run-round3-20261213-104133-filesystem-0192、run-round3-20261213-104133-filesystem-0193、run-round3-20261213-104133-filesystem-0194 |
| B8-001 | LOW | 50% | OPEN | — | 短时间文件批量变化 | chg:run-round3-20261213-104133:0258d3820c939311、chg:run-round3-20261213-104133:06a6b47d7393db54、chg:run-round3-20261213-104133:1d91c0f1026440c7、chg:run-round3-20261213-104133:22ddd4f662d8c601、chg:run-round3-20261213-104133:242782d736ccce31、chg:run-round3-20261213-104133:849936064399d8ba、chg:run-round3-20261213-104133:99dac189698c6c5e、chg:run-round3-20261213-104133:9fec5de3df5e9a4a、chg:run-round3-20261213-104133:a35698aaf5a2aabc、chg:run-round3-20261213-104133:a5bc5ad45e3ac2a1、chg:run-round3-20261213-104133:c11c548266bd56b3、chg:run-round3-20261213-104133:e303e75ba24ad682、chg:run-round3-20261213-104133:ebda95de5e57dc5f、chg:run-round3-20261213-104133:f0005a4cc5c429b8、chg:run-round3-20261213-104133:f7072ed51bc67635、chg:run-round3-20261213-104133:f80c8f01cedb5f08、chg:run-round3-20261213-104133:fd3f1b7fd5cb5a3f |

## 06 · Verification

- 通过率：0/0
- 通过 0 · 失败 0 · 跳过 0 · 未知 5

**P5 · 验证证据适用性**

| 测试 | 结果 | 适用性 | 命令 | 说明 |
|---|---|---|---|---|
| run-round3-20261213-104133-test-0001 | PASS | UNCERTAIN | "~/nodejs\node.exe" ~/nodejs/node_modules/npm/bin/npm-cli.js test | 无法解析测试覆盖范围，保守标记 UNCERTAIN |
| run-round3-20261213-104133-test-0002 | PASS | UNCERTAIN | "~/nodejs\node.exe" ~/nodejs/node_modules/npm/bin/npm-cli.js test | 无法解析测试覆盖范围，保守标记 UNCERTAIN |
| run-round3-20261213-104133-test-0003 | PASS | UNCERTAIN | ~/nodejs\node.exe ~/nodejs\node_cache\_npx\1e7f6d9597241db0\node_modules\@deepseek-ai\dsh-subprocess-local\lib\runner.js -- C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe -NoLogo -NoProfile -NonInteractive -Command "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); $OutputEncoding = [System.Text.UTF8Encoding]::new($false); Get-Command chrome, msedge, chromium, firefox -ErrorAction SilentlyContinue | Select-Object Name, Source; Write-Output \"---\"; npx --yes playwright --version 2>&1 | Select-Object -First 5" | 无法解析测试覆盖范围，保守标记 UNCERTAIN |
| run-round3-20261213-104133-test-0004 | PASS | UNCERTAIN | "~/nodejs\node.exe" ~/nodejs/node_modules/npm/bin/npx-cli.js --yes playwright --version | 无法解析测试覆盖范围，保守标记 UNCERTAIN |
| run-round3-20261213-104133-test-0005 | PASS | UNCERTAIN | "~/nodejs\node.exe" ~/nodejs/node_modules/npm/bin/npm-cli.js test | 无法解析测试覆盖范围，保守标记 UNCERTAIN |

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
| tests | PARTIAL |
| risks | UNAVAILABLE |

### 证据索引（P6）

| 来源 | 表 | 记录 | run |
|---|---|---|---|
| event | behavior_events | run-round3-20261213-104133-filesystem-0182 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0183 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0184 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0185 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0186 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0187 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0188 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0189 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0190 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0191 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0192 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0193 | run-round3-20261213-104133 |
| event | behavior_events | run-round3-20261213-104133-filesystem-0194 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:0258d3820c939311 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:06a6b47d7393db54 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:1d91c0f1026440c7 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:22ddd4f662d8c601 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:242782d736ccce31 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:849936064399d8ba | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:99dac189698c6c5e | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:9fec5de3df5e9a4a | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:a35698aaf5a2aabc | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:a5bc5ad45e3ac2a1 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:c11c548266bd56b3 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:e303e75ba24ad682 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:ebda95de5e57dc5f | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:f0005a4cc5c429b8 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:f7072ed51bc67635 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:f80c8f01cedb5f08 | run-round3-20261213-104133 |
| change | change_records | chg:run-round3-20261213-104133:fd3f1b7fd5cb5a3f | run-round3-20261213-104133 |

### Finding 解释（LLM 解释，非事实）

无 finding 解释（LLM 未启用或无 finding）。

### AI 解读（LLM 解释）

LLM 增强未生成报告文字（状态 UNAVAILABLE）。
> 事实由程序确定性得出；「LLM 解释」段为模型生成的自然语言表达，与程序事实严格区分。
> 证据引用可回溯到原始数据库记录（Trace Explorer，只读）。
