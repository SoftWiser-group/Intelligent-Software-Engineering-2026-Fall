# Engineering Review Report

> **PROJECT** · 迷宫寻宝 Dungeon Explorer
> **Review** · run-round4-20261214-093317 · 2026-12-29

---

## 01 · Overview

| 指标 | 值 |
|---|---|
| 修改文件 | 18 |
| 修改实体 | 90 |
| 行为事件 | 396 |
| 风险记录 | 2 |
| 检测发现 | 7 |

## 02 · Project Architecture

### 文件级 AST 详情

> 每个源文件的结构 AST（程序确定性解析，不含 LLM 推断）。

- **js/api.js**（javascript · 未改动 · 14 节点）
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
- **js/maze.js**（javascript · 修改 · 212 节点）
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
- **js/renderer.js**（javascript · 新增 · 1206 节点）
    - `function` (root) @L6-2152
      - `function` createRenderer(options) @L9-2149
        - `variable` opts @L10
        - `variable` canvas @L11
        - `variable` ctx @L12
        - `variable` minimap @L13
        - `variable` mctx @L14
        - `variable` state @L15
        - `variable` view @L16
        - `variable` mapView @L17
        - `variable` entitiesApi @L18
        - `variable` weaponsApi @L19
        - `variable` clamp @L20
        - `variable` hash2 @L21
        - `variable` cellKey @L22
        - `variable` ATTACK_ANIM @L23
        - `variable` lightCanvas @L25
        - `variable` lightCtx @L26
        - `function` cellToScreen(x y) @L28-33
          - `return` @L29-32
        - `function` worldToScreen(x y) @L35-37
          - `return` @L36
        - `function` drawFloorTile(x y px py tile layout seed) @L39-151
          - `variable` n1 @L40
          - `variable` n2 @L41
          - `variable` n3 @L42
          - `variable` n4 @L43
          - `variable` baseShade @L47
          - `call` fillRect @L49
          - `variable` wash @L51
          - `call` addColorStop @L52
          - `call` addColorStop @L53
          - `call` addColorStop @L54
          - `call` fillRect @L56
          - `if` @L60-76
            - `call` beginPath @L63
            - `call` moveTo @L64
            - `call` lineTo @L65
            - `call` moveTo @L66
            - `call` lineTo @L67
            - `call` stroke @L68
            - `call` beginPath @L70
            - `call` moveTo @L71
            - `call` lineTo @L72
            - `call` moveTo @L73
            - `call` lineTo @L74
            - `call` stroke @L75
          - `if` @L79-95
            - `variable` shade @L80
            - `if` @L81-87
              - …（4 个下级节点）
            - `if` @L88-94
              - …（4 个下级节点）
          - `call` strokeRect @L100
          - `if` @L102-150
            - `call` fillRect @L105
            - `if` @L107-112
              - …（3 个下级节点）
            - `if` @L113-126
              - …（3 个下级节点）
            - `if` @L128-136
              - …（5 个下级节点）
            - `if` @L138-145
              - …（5 个下级节点）
            - `if` @L147-149
              - …（1 个下级节点）
        - `function` drawBones(cx cy tile) @L153-169
          - `call` save @L154
          - `call` max @L156
          - `call` beginPath @L158
          - `call` moveTo @L159
          - `call` lineTo @L160
          - `call` moveTo @L161
          - `call` lineTo @L162
          - `call` stroke @L163
          - `call` beginPath @L165
          - `call` arc @L166
          - `call` fill @L167
          - `call` restore @L168
        - `function` drawWallTile(x y px py tile layout seed) @L171-246
          - `variable` n1 @L172
          - `variable` n2 @L173
          - `variable` n3 @L174
          - `variable` gradient @L176
          - `call` addColorStop @L177
          - `call` addColorStop @L178
          - `call` addColorStop @L179
          - `call` fillRect @L181
          - `call` fillRect @L186
          - `call` fillRect @L188
          - `if` @L190-217
            - `call` max @L192
            - `variable` split @L193
            - `variable` seam @L194
            - `call` beginPath @L195
            - `call` moveTo @L196
            - `call` lineTo @L197
            - `call` lineTo @L198
            - `call` stroke @L199
            - `if` @L201-208
              - …（5 个下级节点）
            - `if` @L210-216
              - …（4 个下级节点）
          - `variable` rightFloor @L220
          - `variable` leftFloor @L221
          - `variable` downFloor @L222
          - `variable` upFloor @L223
          - `if` @L224-245
            - `call` beginPath @L227
            - `if` @L228-231
              - …（2 个下级节点）
            - `if` @L232-235
              - …（2 个下级节点）
            - `if` @L236-239
              - …（2 个下级节点）
            - `if` @L240-243
              - …（2 个下级节点）
            - `call` stroke @L244
        - `function` drawMushrooms(px py tile n) @L248-274
          - `variable` cx @L249
          - `variable` cy @L250
          - `variable` size @L251
          - `call` save @L252
          - `variable` glow @L254
          - `call` addColorStop @L255
          - `call` addColorStop @L256
          - `call` beginPath @L258
          - `call` arc @L259
          - `call` fill @L260
          - `call` beginPath @L263
          - `call` ellipse @L264
          - `call` fill @L265
          - `call` fillRect @L267
          - `if` @L268-272
            - `call` beginPath @L269
            - `call` ellipse @L270
            - `call` fill @L271
          - `call` restore @L273
        - `function` drawDecor(x y px py tile seed) @L276-292
          - `if` @L277
          - `variable` n @L278
          - `if` @L279
          - `else-if` @L280-291
            - `variable` bx @L282
            - `variable` by @L283
            - `call` beginPath @L284
            - `call` ellipse @L285
            - `call` fill @L286
            - `call` beginPath @L288
            - `call` ellipse @L289
            - `call` fill @L290
        - `function` drawStartSigil(px py tile) @L294-314
          - `variable` cx @L295
          - `variable` cy @L296
          - `call` save @L297
          - `call` max @L299
          - `call` setLineDash @L300
          - `call` beginPath @L301
          - `call` arc @L302
          - `call` stroke @L303
          - `call` setLineDash @L304
          - `call` beginPath @L306
          - `call` moveTo @L307
          - `call` lineTo @L308
          - `call` lineTo @L309
          - `call` lineTo @L310
          - `call` closePath @L311
          - `call` stroke @L312
          - `call` restore @L313
        - `function` drawExit(px py tile time seen) @L316-388
          - `if` @L317
          - `variable` layout @L318
          - `variable` cx @L319
          - `variable` cy @L320
          - `variable` open @L321
          - `variable` pulse @L322
          - `variable` color @L323
          - `call` save @L325
          - `call` translate @L326
          - `variable` glow @L327
          - `call` addColorStop @L328
          - `call` addColorStop @L329
          - `call` beginPath @L331
          - `call` arc @L332
          - `call` fill @L333
          - `call` max @L336
          - `call` beginPath @L337
          - `call` arc @L338
          - `call` stroke @L339
          - `call` max @L344
          - `call` setLineDash @L345
          - `call` beginPath @L347
          - `call` arc @L348
          - `call` stroke @L349
          - `call` setLineDash @L350
          - `call` rotate @L352
          - `call` max @L354
          - `for` @L355-359
            - `call` beginPath @L356
            - `call` arc @L357
            - `call` stroke @L358
          - `call` rotate @L360
          - `for` @L363-373
            - `variable` angle @L364
            - `variable` sx @L365
            - `variable` sy @L366
            - `call` save @L367
            - `call` translate @L368
            - `call` rotate @L369
            - `call` fillRect @L371
            - `call` restore @L372
          - `call` beginPath @L376
          - `call` arc @L377
          - `call` fill @L378
          - `if` @L380-386
            - `call` beginPath @L383
            - `call` arc @L384
            - `call` stroke @L385
          - `call` restore @L387
        - `function` drawTrap(px py tile trap) @L390-454
          - `variable` cx @L391
          - `variable` cy @L392
          - `variable` s @L393
          - `call` save @L394
          - `call` translate @L395
          - `variable` plate @L397
          - `call` addColorStop @L398
          - `call` addColorStop @L399
          - `call` fillRect @L401
          - `call` strokeRect @L404
          - `call` beginPath @L406
          - `call` moveTo @L407
          - `call` lineTo @L408
          - `call` moveTo @L409
          - `call` lineTo @L410
          - `call` stroke @L411
          - `if` @L413-423
            - `for` @L416-422
              - …（5 个下级节点）
          - `else` @L423-452
            - `for` @L424-451
              - …（22 个下级节点）
          - `call` restore @L453
        - `function` drawGold(px py tile time item) @L456-488
          - `if` @L457
          - `variable` cx @L458
          - `variable` cy @L459
          - `variable` shimmer @L460
          - `call` save @L461
          - `variable` glow @L462
          - `call` addColorStop @L463
          - `call` addColorStop @L464
          - `call` beginPath @L466
          - `call` arc @L467
          - `call` fill @L468
          - `variable` coins @L470
          - `call` forEach @L475-483
          - `call` fillRect @L486
          - `call` restore @L487
        - `function` drawPotion(px py tile time item) @L490-533
          - `if` @L491
          - `variable` cx @L492
          - `variable` cy @L493
          - `variable` bob @L494
          - `call` save @L495
          - `call` translate @L496
          - `variable` glow @L497
          - `call` addColorStop @L498
          - `call` addColorStop @L499
          - `call` beginPath @L501
          - `call` arc @L502
          - `call` fill @L503
          - `call` max @L506
          - `call` beginPath @L507
          - `call` moveTo @L508
          - `call` lineTo @L509
          - `call` stroke @L510
          - `call` beginPath @L513
          - `call` moveTo @L514
          - `call` lineTo @L515
          - `call` lineTo @L516
          - `call` quadraticCurveTo @L517
          - `call` quadraticCurveTo @L518
          - `call` closePath @L519
          - `call` fill @L520
          - `call` stroke @L521
          - `call` beginPath @L524
          - `call` moveTo @L525
          - `call` quadraticCurveTo @L526
          - `call` quadraticCurveTo @L527
          - `call` quadraticCurveTo @L528
          - `call` fill @L529
          - `call` fillRect @L531
          - `call` restore @L532
        - `function` drawShard(px py tile time item) @L535-618
          - `if` @L536
          - `variable` cx @L537
          - `variable` cy @L538
          - `variable` pulse @L539
          - `call` save @L540
          - `call` translate @L541
          - `variable` glow @L543
          - `call` addColorStop @L544
          - `call` addColorStop @L545
          - `call` addColorStop @L546
          - `call` beginPath @L548
          - `call` arc @L549
          - `call` fill @L550
          - `variable` orbit @L554
          - `call` max @L556
          - `call` beginPath @L557
          - `call` ellipse @L558
          - `call` stroke @L559
          - `for` @L561-572
            - `variable` angle @L562
            - `call` beginPath @L563
            - `call` arc @L564-570
            - `call` fill @L571
          - `call` scale @L574
          - `variable` w @L575
          - `variable` h @L576
          - `variable` grad @L577
          - `call` addColorStop @L578
          - `call` addColorStop @L579
          - `call` addColorStop @L580
          - `call` addColorStop @L581
          - `call` beginPath @L583
          - `call` moveTo @L584
          - `call` lineTo @L585
          - `call` lineTo @L586
          - `call` lineTo @L587
          - `call` closePath @L588
          - `call` fill @L589
          - `call` max @L591
          - `call` stroke @L592
          - `call` beginPath @L595
          - `call` moveTo @L596
          - `call` lineTo @L597
          - `call` lineTo @L598
          - `call` lineTo @L599
          - `call` closePath @L600
          - `call` fill @L601
          - `call` beginPath @L605
          - `call` moveTo @L606
          - `call` lineTo @L607
          - `call` moveTo @L608
          - `call` lineTo @L609
          - `call` stroke @L610
          - `call` beginPath @L614
          - `call` arc @L615
          - `call` fill @L616
          - `call` restore @L617
        - `function` drawTorchBase(torch px py tile) @L620-637
          - `variable` cx @L621
          - `variable` cy @L622
          - `call` save @L623
          - `call` beginPath @L625
          - `call` ellipse @L626
          - `call` fill @L627
          - `call` max @L629
          - `call` beginPath @L630
          - `call` moveTo @L631
          - `call` lineTo @L632
          - `call` stroke @L633
          - `call` fillRect @L635
          - `call` restore @L636
        - `function` drawTorchFlame(torch px py tile time) @L639-705
          - `variable` cx @L640
          - `variable` cy @L641
          - `variable` flicker @L642
          - `variable` height @L643
          - `variable` width @L644
          - `call` save @L646
          - `variable` glow @L648
          - `call` addColorStop @L649
          - `call` addColorStop @L650
          - `call` addColorStop @L651
          - `call` beginPath @L653
          - `call` arc @L654
          - `call` fill @L655
          - `call` beginPath @L658
          - `call` moveTo @L659
          - `call` bezierCurveTo @L660-667
          - `call` bezierCurveTo @L668-675
          - `call` fill @L676
          - `call` beginPath @L679
          - `call` moveTo @L680
          - `call` bezierCurveTo @L681-688
          - `call` bezierCurveTo @L689-696
          - `call` fill @L697
          - `call` beginPath @L701
          - `call` ellipse @L702
          - `call` fill @L703
          - `call` restore @L704
        - `function` drawPlayer(time) @L707-901
          - `if` @L708
          - `variable` player @L709
          - `variable` tile @L710
          - `variable` px @L711
          - `variable` py @L712
          - `variable` walking @L713
          - `variable` walkWave @L714
          - `variable` bob @L715
          - `variable` u @L716
          - `variable` facing @L717
          - `variable` bump @L718
          - `call` save @L720
          - `call` translate @L721
          - `call` beginPath @L725
          - `call` ellipse @L726
          - `call` fill @L727
          - `call` beginPath @L731
          - `call` ellipse @L732-740
          - `call` ellipse @L741-749
          - `call` fill @L750
          - `variable` cloak @L753
          - `call` addColorStop @L754
          - `call` addColorStop @L755
          - `call` addColorStop @L756
          - `call` max @L759
          - `call` beginPath @L760
          - `call` moveTo @L761
          - `call` quadraticCurveTo @L762
          - `call` quadraticCurveTo @L763
          - `call` quadraticCurveTo @L764
          - `call` quadraticCurveTo @L765
          - `call` closePath @L766
          - `call` fill @L767
          - `call` stroke @L768
          - `call` max @L772
          - `call` beginPath @L773
          - `call` moveTo @L774
          - `call` quadraticCurveTo @L775
          - `call` stroke @L776
          - `call` beginPath @L778
          - `call` moveTo @L779
          - `call` lineTo @L780
          - `call` stroke @L781
          - `call` beginPath @L785
          - `call` ellipse @L786
          - `call` fill @L787
          - `variable` hood @L790
          - `call` addColorStop @L791
          - `call` addColorStop @L792
          - `call` addColorStop @L793
          - `call` max @L796
          - `call` beginPath @L797
          - `call` arc @L798
          - `call` fill @L799
          - `call` stroke @L800
          - `variable` faceOffset @L803
          - `if` @L804-816
            - `call` beginPath @L806
            - `call` ellipse @L807
            - `call` fill @L808
            - `variable` eyeY @L810
            - `variable` eyeGap @L811
            - `call` beginPath @L812
            - `call` arc @L813
            - `call` arc @L814
            - `call` fill @L815
          - `else` @L816-822
            - `call` max @L818
            - `call` beginPath @L819
            - `call` arc @L820
            - `call` stroke @L821
          - `call` max @L826
          - `call` beginPath @L827
          - `call` arc @L828
          - `call` stroke @L829
          - `variable` side @L832
          - `variable` lanternX @L833
          - `variable` lanternY @L834
          - `call` max @L836
          - `call` beginPath @L837
          - `call` arc @L838
          - `call` stroke @L839
          - `variable` lanternGlow @L840
          - `call` addColorStop @L841
          - `call` addColorStop @L842
          - `call` beginPath @L844
          - `call` arc @L845
          - `call` fill @L846
          - `call` fillRect @L848
          - `call` fillRect @L850
          - `call` fillRect @L852
          - `call` max @L854
          - `call` strokeRect @L855
          - `if` @L858-898
            - `variable` phase @L859
            - `variable` weapon @L860
            - `call` getWeapon @L861
            - `variable` rgb @L863
            - `variable` pattern @L864
            - `variable` angle @L865
            - `variable` reach @L873
            - `variable` spread @L874
            - `call` save @L875
            - `call` rotate @L876
            - `call` max @L878
            - `call` max @L880
            - `call` beginPath @L881
            - `call` arc @L882
            - `call` stroke @L883
            - `call` max @L885
            - `call` beginPath @L886
            - `call` arc @L887
            - `call` stroke @L888
            - `call` max @L892
            - `call` beginPath @L893
            - `call` moveTo @L894
            - `call` lineTo @L895
            - `call` stroke @L896
            - `call` restore @L897
          - `call` restore @L900
        - `function` drawWisp(wisp time) @L903-1005
          - `if` @L904
          - `variable` tile @L905
          - `variable` cx @L906
          - `variable` cy @L907
          - `variable` chasing @L908
          - `variable` bob @L909
          - `variable` flicker @L910
          - `variable` accent @L911
          - `variable` bodyW @L912
          - `call` save @L914
          - `call` translate @L915
          - `variable` aura @L918
          - `call` addColorStop @L919
          - `call` addColorStop @L920
          - `call` addColorStop @L921
          - `call` beginPath @L923
          - `call` arc @L924
          - `call` fill @L925
          - `call` max @L930
          - `for` @L932-946
            - `variable` drift @L933
            - `variable` origin @L934
            - `call` beginPath @L935
            - `call` moveTo @L936
            - `call` bezierCurveTo @L937-944
            - `call` stroke @L945
          - `variable` body @L949
          - `call` addColorStop @L950
          - `call` addColorStop @L951
          - `call` addColorStop @L952
          - `call` max @L955
          - `call` beginPath @L956
          - `call` moveTo @L957
          - `call` quadraticCurveTo @L958
          - `call` quadraticCurveTo @L959
          - `call` lineTo @L960
          - `call` lineTo @L961
          - `call` lineTo @L962
          - `call` lineTo @L963
          - `call` lineTo @L964
          - `call` lineTo @L965
          - `call` lineTo @L966
          - `call` closePath @L967
          - `call` fill @L968
          - `call` stroke @L969
          - `call` beginPath @L973
          - `call` ellipse @L974
          - `call` fill @L975
          - `variable` eyeColor @L976
          - `variable` eyeY @L980
          - `variable` eyeX @L981
          - `call` beginPath @L982
          - `call` arc @L983
          - `call` arc @L984
          - `call` fill @L985
          - `if` @L989-998
            - `call` sin @L990
            - `call` max @L992
            - `call` beginPath @L993
            - `call` moveTo @L994
            - `call` quadraticCurveTo @L995
            - `call` stroke @L996
          - `call` beginPath @L1001
          - `call` arc @L1002
          - `call` fill @L1003
          - `call` restore @L1004
        - `function` drawParticles(tile) @L1007-1019
          - `call` forEach @L1008-1017
        - `function` drawDust(tile time) @L1021-1038
          - `if` @L1022
          - `variable` w @L1023
          - `variable` h @L1024
          - `call` save @L1025
          - `call` forEach @L1027-1035
          - `call` restore @L1036
        - `function` drawParticlesDust(tile) @L1040-1052
          - `call` forEach @L1041-1050
        - `function` allMonsters @L1058-1060
          - `return` @L1059
        - `function` isMonsterAwake(monster) @L1062-1066
          - `if` @L1063
          - `if` @L1064
          - `return` @L1065
        - `function` visibleMonsters(preview) @L1068-1074
          - `return` @L1069-1073
        - `function` monsterGlowRgb(monster) @L1076-1085
          - `variable` kind @L1077
          - `if` @L1078-1080
            - `return` @L1079
          - `if` @L1081-1083
            - `return` @L1082
          - `return` @L1084
        - `function` drawMonster(monster time) @L1087-1092
          - `variable` kind @L1088
          - `if` @L1089
          - `else-if` @L1090
          - `else` @L1091
        - `function` drawWeaponPickup(px py tile time item) @L1094-1234
          - `if` @L1095
          - `variable` weapon @L1096
          - `variable` accent @L1097
          - `variable` rgb @L1098
          - `variable` icon @L1099
          - `variable` cx @L1100
          - `variable` cy @L1101
          - `variable` pointer @L1102
          - `call` save @L1104
          - `call` translate @L1105
          - `variable` glow @L1107
          - `call` addColorStop @L1108
          - `call` addColorStop @L1109
          - `call` addColorStop @L1110
          - `call` beginPath @L1112
          - `call` arc @L1113
          - `call` fill @L1114
          - `call` max @L1118
          - `call` beginPath @L1119
          - `call` ellipse @L1120
          - `call` stroke @L1121
          - `call` beginPath @L1123
          - `call` ellipse @L1124
          - `call` fill @L1125
          - `call` rotate @L1127
          - `if` @L1130-1156
            - `call` max @L1133
            - `call` beginPath @L1134
            - `call` moveTo @L1135
            - `call` lineTo @L1136
            - `call` stroke @L1137
            - `variable` head @L1138
            - `call` addColorStop @L1139
            - `call` addColorStop @L1140
            - `call` addColorStop @L1141
            - `call` max @L1144
            - `call` beginPath @L1145
            - `call` moveTo @L1146
            - `call` arcTo @L1147
            - `call` arcTo @L1148
            - `call` arcTo @L1149
            - `call` arcTo @L1150
            - `call` closePath @L1151
            - `call` fill @L1152
            - `call` stroke @L1153
            - `call` fillRect @L1155
          - `else-if` @L1156-1179
            - `call` max @L1159
            - `call` beginPath @L1160
            - `call` moveTo @L1161
            - `call` lineTo @L1162
            - `call` stroke @L1163
            - `variable` blade @L1164
            - `call` addColorStop @L1165
            - `call` addColorStop @L1166
            - `call` addColorStop @L1167
            - `call` max @L1170
            - `call` beginPath @L1171
            - `call` moveTo @L1172
            - `call` quadraticCurveTo @L1173
            - `call` lineTo @L1174
            - `call` quadraticCurveTo @L1175
            - `call` closePath @L1176
            - `call` fill @L1177
            - `call` stroke @L1178
          - `else-if` @L1179-1207
            - `for` @L1181-1206
              - …（21 个下级节点）
          - `else` @L1207-1223
            - `call` max @L1210
            - `call` beginPath @L1211
            - `call` moveTo @L1212
            - `call` lineTo @L1213
            - `call` stroke @L1214
            - `call` beginPath @L1216
            - `call` moveTo @L1217
            - `call` lineTo @L1218
            - `call` lineTo @L1219
            - `call` lineTo @L1220
            - `call` closePath @L1221
            - `call` fill @L1222
          - `variable` glint @L1226
          - `call` beginPath @L1229
          - `call` arc @L1230
          - `call` fill @L1231
          - `call` restore @L1233
        - `function` drawSentry(sentry time) @L1236-1379
          - `if` @L1237
          - `variable` tile @L1238
          - `variable` cx @L1239
          - `variable` cy @L1240
          - `variable` alert @L1241
          - `variable` enraged @L1242
          - `variable` accent @L1243
          - `variable` u @L1244
          - `variable` bob @L1245
          - `variable` sway @L1246
          - `call` save @L1248
          - `call` translate @L1249
          - `variable` aura @L1253
          - `call` addColorStop @L1254
          - `call` addColorStop @L1255
          - `call` addColorStop @L1256
          - `call` beginPath @L1258
          - `call` arc @L1259
          - `call` fill @L1260
          - `call` beginPath @L1265
          - `call` ellipse @L1266
          - `call` fill @L1267
          - `call` fillRect @L1271
          - `call` fillRect @L1272
          - `variable` tabard @L1273
          - `call` addColorStop @L1274
          - `call` addColorStop @L1275
          - `call` max @L1278
          - `call` beginPath @L1279
          - `call` moveTo @L1280
          - `call` lineTo @L1281
          - `call` lineTo @L1282
          - `call` lineTo @L1283
          - `call` lineTo @L1284
          - `call` lineTo @L1285
          - `call` lineTo @L1286
          - `call` closePath @L1287
          - `call` fill @L1288
          - `call` stroke @L1289
          - `call` max @L1293
          - `for` @L1294-1300
            - `variable` yy @L1295
            - `call` beginPath @L1296
            - `call` moveTo @L1297
            - `call` quadraticCurveTo @L1298
            - `call` stroke @L1299
          - `call` max @L1305
          - `call` beginPath @L1306
          - `call` ellipse @L1307
          - `call` fill @L1308
          - `call` stroke @L1309
          - `call` beginPath @L1310
          - `call` ellipse @L1311
          - `call` fill @L1312
          - `call` stroke @L1313
          - `variable` helm @L1316
          - `call` addColorStop @L1317
          - `call` addColorStop @L1318
          - `call` addColorStop @L1319
          - `call` max @L1322
          - `call` beginPath @L1323
          - `call` arc @L1324
          - `call` fill @L1325
          - `call` stroke @L1326
          - `call` beginPath @L1330
          - `call` ellipse @L1331
          - `call` ellipse @L1332
          - `call` fill @L1333
          - `variable` eyeColor @L1334
          - `call` beginPath @L1338
          - `call` arc @L1339
          - `call` arc @L1340
          - `call` fill @L1341
          - `call` max @L1346
          - `call` beginPath @L1347
          - `call` moveTo @L1348
          - `call` lineTo @L1349
          - `call` stroke @L1350
          - `if` @L1353-1362
            - `call` max @L1355
            - `call` beginPath @L1356
            - `call` moveTo @L1357
            - `call` lineTo @L1358
            - `call` lineTo @L1359
            - `call` lineTo @L1360
            - `call` stroke @L1361
          - `call` max @L1366
          - `call` beginPath @L1367
          - `call` moveTo @L1368
          - `call` lineTo @L1369
          - `call` stroke @L1370
          - `call` max @L1372
          - `call` beginPath @L1373
          - `call` moveTo @L1374
          - `call` lineTo @L1375
          - `call` stroke @L1376
          - `call` restore @L1378
        - `function` drawBat(bat time) @L1381-1498
          - `if` @L1382
          - `variable` tile @L1383
          - `variable` cx @L1384
          - `variable` cy @L1385
          - `variable` alert @L1386
          - `variable` accent @L1387
          - `variable` flap @L1388
          - `variable` bob @L1389
          - `variable` u @L1390
          - `call` save @L1392
          - `call` translate @L1393
          - `call` beginPath @L1397
          - `call` ellipse @L1398
          - `call` fill @L1399
          - `variable` aura @L1402
          - `call` addColorStop @L1403
          - `call` addColorStop @L1404
          - `call` addColorStop @L1405
          - `call` beginPath @L1407
          - `call` arc @L1408
          - `call` fill @L1409
          - `variable` lift @L1413
          - `variable` wingOut @L1414
          - `for` @L1415-1441
            - `call` save @L1416
            - `call` scale @L1417
            - `variable` wing @L1418
            - `call` addColorStop @L1419
            - `call` addColorStop @L1420
            - `call` addColorStop @L1421
            - `call` max @L1424
            - `call` beginPath @L1425
            - `call` moveTo @L1426
            - `call` quadraticCurveTo @L1427
            - `call` quadraticCurveTo @L1428
            - `call` quadraticCurveTo @L1429
            - `call` closePath @L1430
            - `call` fill @L1431
            - `call` stroke @L1432
            - `call` max @L1435
            - `call` beginPath @L1436
            - `call` moveTo @L1437
            - `call` lineTo @L1438
            - `call` stroke @L1439
            - `call` restore @L1440
          - `variable` body @L1444
          - `call` addColorStop @L1445
          - `call` addColorStop @L1446
          - `call` addColorStop @L1447
          - `call` max @L1450
          - `call` beginPath @L1451
          - `call` ellipse @L1452
          - `call` fill @L1453
          - `call` stroke @L1454
          - `call` beginPath @L1458
          - `call` moveTo @L1459
          - `call` lineTo @L1460
          - `call` lineTo @L1461
          - `call` closePath @L1462
          - `call` fill @L1463
          - `call` beginPath @L1464
          - `call` moveTo @L1465
          - `call` lineTo @L1466
          - `call` lineTo @L1467
          - `call` closePath @L1468
          - `call` fill @L1469
          - `variable` eyeColor @L1472
          - `call` beginPath @L1476
          - `call` arc @L1477
          - `call` arc @L1478
          - `call` fill @L1479
          - `call` beginPath @L1484
          - `call` moveTo @L1485
          - `call` lineTo @L1486
          - `call` lineTo @L1487
          - `call` closePath @L1488
          - `call` fill @L1489
          - `call` beginPath @L1490
          - `call` moveTo @L1491
          - `call` lineTo @L1492
          - `call` lineTo @L1493
          - `call` closePath @L1494
          - `call` fill @L1495
          - `call` restore @L1497
        - `function` drawScene(time shakeX shakeY) @L1500-1601
          - `variable` layout @L1501
          - `if` @L1502
          - `variable` tile @L1503
          - `variable` seed @L1504
          - `variable` preview @L1505
          - `call` save @L1507
          - `call` translate @L1508
          - `call` fillRect @L1512
          - `variable` ambient @L1514-1521
          - `call` addColorStop @L1522
          - `call` addColorStop @L1523
          - `call` fillRect @L1525
          - `variable` minX @L1529
          - `variable` maxX @L1530
          - `variable` minY @L1531
          - `variable` maxY @L1532
          - `for` @L1534-1546
            - `for` @L1535-1545
              - …（5 个下级节点）
          - `if` @L1549-1552
            - `variable` start @L1550
            - `call` drawStartSigil @L1551
          - `call` forEach @L1555-1559
          - `variable` exitPos @L1561
          - `call` drawExit @L1562
          - `call` forEach @L1565-1569
          - `call` forEach @L1570-1574
          - `call` forEach @L1575-1579
          - `call` forEach @L1580-1585
          - `call` forEach @L1588-1592
          - `call` visibleMonsters @L1594-1596
          - `call` drawParticlesDust @L1598
          - `call` drawPlayer @L1599
          - `call` restore @L1600
        - `function` drawLighting(time shakeX shakeY) @L1603-1714
          - `if` @L1604
          - `variable` tile @L1605
          - `variable` layout @L1606
          - `variable` dpr @L1607
          - `variable` w @L1608
          - `variable` h @L1609
          - `if` @L1610-1613
          - `call` setTransform @L1615
          - `call` clearRect @L1616
          - `call` setTransform @L1617
          - `variable` darkness @L1619
          - `call` fillRect @L1622
          - `function` punch(x y radius strength) @L1625-1636
            - `if` @L1626
            - `variable` gradient @L1627
            - `call` addColorStop @L1628
            - `call` addColorStop @L1629
            - `call` addColorStop @L1630
            - `call` addColorStop @L1631
            - `call` beginPath @L1633
            - `call` arc @L1634
            - `call` fill @L1635
          - `variable` flicker @L1638
          - `variable` playerScreen @L1639-1642
          - `call` punch @L1645
          - `call` punch @L1646
          - `if` @L1648-1663
            - `variable` phase @L1649
            - `variable` cells @L1650
            - `call` isArray @L1651
            - `call` forEach @L1654-1662
          - `call` forEach @L1665-1674
          - `call` visibleMonsters @L1676-1686
          - `if` @L1688-1695
            - `call` forEach @L1689-1694
          - `call` forEach @L1697-1702
          - `variable` exit @L1704
          - `if` @L1705-1708
            - `variable` pos @L1706
            - `call` punch @L1707
          - `call` setTransform @L1711
          - `call` drawImage @L1712
          - `call` setTransform @L1713
        - `function` drawPostGlow(time shakeX shakeY) @L1716-1877
          - `variable` tile @L1717
          - `variable` layout @L1718
          - `call` save @L1720
          - `variable` playerPos @L1724
          - `variable` playerGlow @L1725-1732
          - `call` addColorStop @L1733
          - `call` addColorStop @L1734
          - `call` addColorStop @L1735
          - `call` beginPath @L1737
          - `call` arc @L1738
          - `call` fill @L1739
          - `if` @L1741-1765
            - `variable` phase @L1742
            - `variable` weapon @L1743
            - `call` getWeapon @L1744
            - `variable` rgb @L1746
            - `variable` cells @L1747
            - `call` isArray @L1748
            - `call` forEach @L1751-1764
          - `call` forEach @L1768-1789
          - `call` visibleMonsters @L1791-1808
          - `call` forEach @L1811-1827
          - `if` @L1829-1843
            - `variable` exit @L1830
            - `if` @L1831-1842
              - …（9 个下级节点）
          - `variable` side @L1846
          - `variable` lantern @L1847-1850
          - `variable` lanternGlow @L1851
          - `call` addColorStop @L1852
          - `call` addColorStop @L1853
          - `call` beginPath @L1855
          - `call` arc @L1856
          - `call` fill @L1857
          - `call` forEach @L1860-1874
          - `call` restore @L1876
        - `function` drawGhostArchitecture(shakeX shakeY) @L1879-1921
          - `if` @L1880
          - `variable` layout @L1881
          - `variable` tile @L1882
          - `variable` minX @L1883
          - `variable` maxX @L1884
          - `variable` minY @L1885
          - `variable` maxY @L1886
          - `variable` player @L1888
          - `call` save @L1889
          - `call` translate @L1890
          - `for` @L1891-1918
            - `for` @L1892-1917
              - …（9 个下级节点）
          - `call` restore @L1920
        - `function` drawVignette @L1923-1960
          - `variable` w @L1924
          - `variable` h @L1925
          - `variable` radius @L1926
          - `variable` inner @L1927
          - `variable` gradient @L1928
          - `call` addColorStop @L1929
          - `call` addColorStop @L1930
          - `call` addColorStop @L1931
          - `call` fillRect @L1933
          - `if` @L1935-1949
            - `variable` threat @L1936-1943
            - `call` addColorStop @L1944
            - `call` addColorStop @L1945
            - `call` addColorStop @L1946
            - `call` fillRect @L1948
          - `if` @L1951-1954
            - `call` fillRect @L1953
          - `if` @L1956-1959
            - `call` fillRect @L1958
        - `function` renderFrame(time) @L1962-1978
          - `if` @L1963
          - `variable` dpr @L1964
          - `call` setTransform @L1965
          - `call` clearRect @L1966
          - `variable` shakeX @L1968
          - `variable` shakeY @L1969
          - `call` drawScene @L1971
          - `call` drawLighting @L1972
          - `call` drawGhostArchitecture @L1973
          - `call` drawPostGlow @L1974
          - `call` drawDust @L1975
          - `call` drawParticles @L1976
          - `call` drawVignette @L1977
        - `function` drawMinimap(time) @L1984-2143
          - `if` @L1985
          - `variable` dpr @L1986
          - `variable` w @L1987
          - `variable` h @L1988
          - `variable` layout @L1989
          - `call` setTransform @L1990
          - `call` clearRect @L1991
          - `call` fillRect @L1994
          - `variable` pad @L1996
          - `variable` cell @L1997
          - `variable` ox @L1998
          - `variable` oy @L1999
          - `variable` glow @L2001
          - `call` addColorStop @L2002
          - `call` addColorStop @L2003
          - `call` fillRect @L2005
          - `for` @L2007-2020
            - `for` @L2008-2019
              - …（5 个下级节点）
          - `if` @L2023-2031
            - `variable` sx @L2024
            - `variable` sy @L2025
            - `call` beginPath @L2028
            - `call` arc @L2029
            - `call` stroke @L2030
          - `call` forEach @L2033-2046
          - `call` forEach @L2048-2066
          - `call` allMonsters @L2068-2108
          - `variable` exit @L2110
          - `if` @L2111-2125
            - `variable` x @L2112
            - `variable` y @L2113
            - `call` beginPath @L2116
            - `call` arc @L2117
            - `call` stroke @L2118
            - `if` @L2119-2124
              - …（3 个下级节点）
          - `variable` px @L2127
          - `variable` py @L2128
          - `variable` pulse @L2129
          - `call` beginPath @L2132
          - `call` arc @L2133
          - `call` stroke @L2134
          - `call` beginPath @L2138
          - `call` arc @L2139
          - `call` fill @L2140
        - `return` @L2145-2148
- **js/weapons.js**（javascript · 新增 · 78 节点）
    - `function` (root factory) @L6-10
      - `variable` api @L7
      - `if` @L8
      - `if` @L9
    - `function` @L10-259
      - `variable` DEFAULT_WEAPON @L13
      - `variable` FACING @L15-20
      - `variable` WEAPONS @L31-100
      - `variable` WEAPON_IDS @L102
      - `variable` PICKUP_POOLS @L106
      - `function` isWeaponId(id) @L112-114
        - `return` @L113
      - `function` getWeapon(id) @L116-118
        - `return` @L117
      - `function` createWeaponState @L120-122
        - `return` @L121
      - `function` equipWeapon(state id) @L128-134
        - `variable` current @L129
        - `if` @L130
        - `variable` weapon @L131
        - `if` @L132
        - `return` @L133
      - `function` spendCharge(state) @L140-153
        - `variable` current @L141
        - `if` @L142-144
          - `return` @L143
        - `variable` remaining @L145
        - `if` @L146-148
          - `return` @L147
        - `return` @L149-152
      - `function` chargesText(state) @L155-161
        - `variable` weapon @L156
        - `if` @L157-159
          - `return` @L158
        - `return` @L160
      - `function` facingVector(facing) @L163-165
        - `return` @L164
      - `function` getAttackArea(origin facing weaponId) @L172-190
        - `variable` weapon @L173
        - `variable` dir @L174
        - `variable` point @L175
        - `variable` cells @L176
        - `if` @L177-181
          - `for` @L178-180
            - `call` push @L179
        - `else-if` @L181-186
          - `variable` perp @L182
          - `call` push @L183
          - `call` push @L184
          - `call` push @L185
        - `else` @L186-188
          - `call` push @L187
        - `return` @L189
      - `function` isFloor(grid x y) @L192-201
        - `return` @L193-200
      - `function` getAttackCells(origin facing grid weaponId) @L208-224
        - `variable` weapon @L209
        - `variable` area @L210
        - `if` @L211-219
          - `variable` cells @L212
          - `for` @L213-217
            - `variable` cell @L214
            - `if` @L215
            - `call` push @L216
          - `return` @L218
        - `if` @L220
        - `return` @L221-223
      - `function` pickWeaponId(floorIndex rng used) @L231-242
        - `variable` index @L232
        - `variable` pool @L233
        - `variable` taken @L234
        - `variable` fresh @L235-237
        - `variable` source @L238
        - `variable` roll @L239
        - `variable` pick @L240
        - `return` @L241
      - `return` @L244-258
- **server.js**（javascript · 未改动 · 114 节点）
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
- **server/records-db.js**（javascript · 修改 · 26 节点）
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
- **tests/api-client.test.js**（javascript · 未改动 · 11 节点）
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
- **tests/api.test.js**（javascript · 未改动 · 22 节点）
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
- **tests/combat.test.js**（javascript · 未改动 · 11 节点）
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
- **tests/maze.test.js**（javascript · 修改 · 27 节点）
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
- **tests/monsters.test.js**（javascript · 新增 · 19 节点）
    - `variable` test @L3
    - `variable` assert @L4
    - `variable` entities @L5
    - `function` gridFrom(rows) @L7-13
      - `return` @L8-12
    - `variable` ROOM @L15-21
    - `variable` CORRIDOR @L23-27
    - `function` safeOf(cells) @L29-33
      - `return` @L30-32
    - `call` test @L35-51
    - `call` test @L53-74
    - `call` test @L76-90
    - `call` test @L92-124
    - `call` test @L126-148
    - `call` test @L150-180
    - `call` test @L182-210
    - `call` test @L212-231
    - `call` test @L233-248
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
- **tests/records-db.test.js**（javascript · 修改 · 22 节点）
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
- **tests/weapons.test.js**（javascript · 新增 · 13 节点）
    - `variable` test @L3
    - `variable` assert @L4
    - `variable` weapons @L5
    - `function` gridFrom(rows) @L7-13
      - `return` @L8-12
    - `variable` ROOM @L15-21
    - `call` test @L23-47
    - `call` test @L49-59
    - `call` test @L61-86
    - `call` test @L88-113
    - `call` test @L115-145
    - `call` test @L147-168

```mermaid
flowchart TB
classDef added fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#166534
classDef modified fill:#dbeafe,stroke:#386CF6,stroke-width:2px,color:#1e3a8a
classDef deleted fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#b91c1c
classDef related fill:#CFFAFE,stroke:#13A8B8,stroke-dasharray:4 2,color:#0e7490
classDef unchanged fill:#f3f4f6,stroke:#9ca3af,color:#6b7280
  n0["js"]:::modified
  n1["DungeonAudio"]:::related
  n2["server"]:::related
  n3["RecordStoreError"]:::related
  n4["activeDirection"]:::related
  n5["addLog"]:::related
  n6["advanceMonsters"]:::modified
  n7["allMonsters"]:::modified
  n8["allMonsters"]:::modified
  n9["announce"]:::related
  n10["announceUnlocks"]:::related
  n11["applyHit"]:::modified
  n12["applyRun"]:::related
  n13["archiveChip"]:::related
  n14["attackTarget"]:::related
  n15["banish"]:::modified
  n16["banishToLair"]:::modified
  n17["buildDust"]:::related
  n18["buildFloor"]:::related
  n19["buildVitals"]:::related
  n20["carveMaze"]:::related
  n21["cellKey"]:::related
  n22["cellToScreen"]:::modified
  n23["chargesText"]:::modified
  n24["checkAchievements"]:::related
  n25["checkExitAt"]:::modified
  n26["clamp"]:::related
  n27["clampNumber"]:::related
  n28["clearHeld"]:::related
  n29["clearTimers"]:::related
  n30["closeHelp"]:::related
  n31["closeRecords"]:::related
  n32["collectFloors"]:::related
  n33["collectGoldAt"]:::modified
  n34["collectPotionAt"]:::modified
  n35["collectSanctuaries"]:::related
  n36["collectShardAt"]:::modified
  n37["collectWeaponAt"]:::modified
  n38["compareScore"]:::related
  n39["compareTime"]:::related
  n40["completeFloor"]:::related
  n41["computeDistances"]:::related
  n42["computeLayout"]:::related
  n43["createBat"]:::modified
  n44["createClient"]:::unchanged
  n45["createMonster"]:::modified
  n46["createRecordStore"]:::related
  n47["createRenderer"]:::modified
  n48["createSentry"]:::modified
  n49["createServer"]:::unchanged
  n50["createWeaponState"]:::modified
  n51["createWisp"]:::modified
  n52["die"]:::related
  n53["directionFromKey"]:::related
  n54["distance"]:::related
  n55["drawBat"]:::modified
  n56["drawBones"]:::modified
  n57["drawDecor"]:::modified
  n58["drawDust"]:::modified
  n59["drawExit"]:::modified
  n60["drawFloorTile"]:::modified
  n61["drawGhostArchitecture"]:::modified
  n62["drawGold"]:::modified
  n63["drawLighting"]:::modified
  n64["drawMinimap"]:::modified
  n65["drawMonster"]:::modified
  n66["drawMushrooms"]:::modified
  n67["drawParticles"]:::modified
  n68["drawParticlesDust"]:::modified
  n69["drawPlayer"]:::modified
  n70["drawPostGlow"]:::modified
  n71["drawPotion"]:::modified
  n72["drawScene"]:::modified
  n73["drawSentry"]:::modified
  n74["drawShard"]:::modified
  n75["drawStartSigil"]:::modified
  n76["drawTorchBase"]:::modified
  n77["drawTorchFlame"]:::modified
  n78["drawTrap"]:::modified
  n79["drawVignette"]:::modified
  n80["drawWallTile"]:::modified
  n81["drawWeaponPickup"]:::modified
  n82["drawWisp"]:::modified
  n83["emitPortalParticles"]:::related
  n84["emptyDatabase"]:::related
  n85["emptyPlayer"]:::related
  n86["emptyRecords"]:::related
  n87["ensureLoaded"]:::related
  n88["ensureProfile"]:::related
  n89["enterFloor"]:::related
  n90["equipWeapon"]:::modified
  n91["escapeHtml"]:::related
  n92["extinguish"]:::modified
  n93["facingVector"]:::modified
  n94["fail"]:::unchanged
  n95["tests"]:::modified
  n96["fakeResponse"]:::unchanged
  n97["fallbackIdentity"]:::related
  n98["findPath"]:::related
  n99["finishRun"]:::related
  n100["floorSet"]:::related
  n101["formatRecordDate"]:::related
  n102["formatRecordStamp"]:::related
  n103["formatScore"]:::related
  n104["formatTime"]:::related
  n105["frame"]:::related
  n106["freeLairCell"]:::modified
  n107["generate"]:::related
  n108["generateIdentity"]:::unchanged
  n109["getAttackArea"]:::modified
  n110["getAttackCells"]:::modified
  n111["getPlayer"]:::related
  n112["getWeapon"]:::modified
  n113["goToMenu"]:::related
  n114["gridFrom"]:::unchanged
  n115["gridFrom"]:::unchanged
  n116["gridFrom"]:::modified
  n117["gridFrom"]:::modified
  n118["handleApi"]:::unchanged
  n119["handleKeyDown"]:::related
  n120["handleKeyUp"]:::related
  n121["hasLineOfSight"]:::related
  n122["hash2"]:::related
  n123["hashToken"]:::related
  n124["hideBanner"]:::related
  n125["hideOverlay"]:::related
  n126["hideToast"]:::related
  n127["hitResult"]:::modified
  n128["iconMarkup"]:::related
  n129["identity"]:::related
  n130["identity"]:::unchanged
  n131["inBounds"]:::related
  n132["initMenuScene"]:::related
  n133["installDebugApi"]:::related
  n134["isActive"]:::modified
  n135["isDormant"]:::modified
  n136["isFloor"]:::related
  n137["isFloor"]:::related
  n138["isFloor"]:::modified
  n139["isInteractiveElement"]:::related
  n140["isMonsterAwake"]:::modified
  n141["isPublicPath"]:::unchanged
  n142["isValidPlayerId"]:::related
  n143["isWeaponId"]:::modified
  n144["json"]:::unchanged
  n145["key"]:::related
  n146["key"]:::related
  n147["keyOf"]:::related
  n148["leaderboard"]:::related
  n149["lineOfSight"]:::related
  n150["load"]:::related
  n151["loadProfile"]:::related
  n152["loadRecords"]:::related
  n153["makeError"]:::unchanged
  n154["makeGrid"]:::related
  n155["makeGrid"]:::related
  n156["makeRng"]:::related
  n157["makeRunSeed"]:::related
  n158["makeSvgIcon"]:::related
  n159["methodNotAllowed"]:::unchanged
  n160["monsterAt"]:::modified
  n161["monsterGlowRgb"]:::modified
  n162["monsterMeta"]:::modified
  n163["monsterStrike"]:::modified
  n164["moveMonster"]:::modified
  n165["normalizeRun"]:::related
  n166["now"]:::related
  n167["openHelp"]:::related
  n168["openRecords"]:::related
  n169["pauseGame"]:::modified
  n170["performAction"]:::related
  n171["performAttack"]:::related
  n172["persist"]:::related
  n173["persistProfile"]:::related
  n174["persistRecords"]:::related
  n175["pickWeaponId"]:::modified
  n176["pressDirection"]:::related
  n177["probeArchive"]:::related
  n178["profile"]:::related
  n179["profileFor"]:::modified
  n180["pseudo"]:::related
  n181["publicPlayer"]:::related
  n182["punch"]:::modified
  n183["queryOptions"]:::unchanged
  n184["random"]:::related
  n185["randomHex"]:::unchanged
  n186["rankOf"]:::related
  n187["readBest"]:::related
  n188["readJsonBody"]:::unchanged
  n189["refreshArchivePanels"]:::related
  n190["releaseDirection"]:::related
  n191["renderArchiveSummary"]:::related
  n192["renderFrame"]:::modified
  n193["renderLeaderboard"]:::related
  n194["renderLog"]:::related
  n195["renderRecentRuns"]:::related
  n196["request"]:::unchanged
  n197["requirePlayer"]:::related
  n198["resetRunStats"]:::related
  n199["resizeCanvas"]:::related
  n200["resolveAttack"]:::modified
  n201["resolveBladeHits"]:::modified
  n202["resolveCell"]:::modified
  n203["resumeGame"]:::related
  n204["revealAround"]:::related
  n205["run"]:::related
  n206["run"]:::related
  n207["runCodeFor"]:::related
  n208["runContext"]:::related
  n209["safeOf"]:::unchanged
  n210["safeOf"]:::modified
  n211["safeToken"]:::related
  n212["sanitizeDatabase"]:::related
  n213["sanitizeName"]:::unchanged
  n214["sanitizeName"]:::related
  n215["sanitizePlayer"]:::related
  n216["sanitizeRecords"]:::related
  n217["sanitizeRun"]:::related
  n218["saveProfileName"]:::related
  n219["schedule"]:::related
  n220["securityHeaders"]:::unchanged
  n221["seedLabel"]:::related
  n222["selectLairs"]:::modified
  n223["selectSpaced"]:::related
  n224["selectTorches"]:::related
  n225["selectTraps"]:::related
  n226["selectWeaponPickups"]:::modified
  n227["sendJson"]:::unchanged
  n228["sendText"]:::unchanged
  n229["serveStatic"]:::unchanged
  n230["setArchiveNote"]:::related
  n231["setEndSync"]:::related
  n232["setIconUse"]:::modified
  n233["setupEnvironment"]:::related
  n234["setupInput"]:::related
  n235["setupOverlay"]:::related
  n236["showBanner"]:::related
  n237["showEndOverlay"]:::related
  n238["showHelpOverlay"]:::related
  n239["showOverlay"]:::related
  n240["showPauseOverlay"]:::related
  n241["showRecordsOverlay"]:::related
  n242["showStartOverlay"]:::related
  n243["showToast"]:::related
  n244["shuffle"]:::related
  n245["shuffleInPlace"]:::related
  n246["snapshot"]:::related
  n247["spawnBurst"]:::related
  n248["spawnDust"]:::related
  n249["spawnMonsterMote"]:::modified
  n250["spendCharge"]:::modified
  n251["startOverlayMarkup"]:::related
  n252["startRun"]:::related
  n253["startServer"]:::unchanged
  n254["stats"]:::related
  n255["stepBat"]:::modified
  n256["stepHunter"]:::modified
  n257["stepMonsters"]:::modified
  n258["stepWisps"]:::modified
  n259["submitRun"]:::related
  n260["syncMinimapSize"]:::related
  n261["syncRunToServer"]:::related
  n262["tempDb"]:::related
  n263["toCount"]:::related
  n264["toCount"]:::related
  n265["toNumber"]:::related
  n266["toggleSound"]:::related
  n267["trapOverlayFocus"]:::related
  n268["triggerTrapAt"]:::modified
  n269["tryMove"]:::related
  n270["unlockAchievements"]:::related
  n271["unlockedCount"]:::related
  n272["unlockedIds"]:::related
  n273["update"]:::related
  n274["updateArchiveStatus"]:::related
  n275["updateBestUI"]:::related
  n276["updateBoardStatus"]:::related
  n277["updateControls"]:::related
  n278["updateHUD"]:::related
  n279["updateMonsterThreat"]:::modified
  n280["updateParticles"]:::related
  n281["updateSoundUI"]:::related
  n282["updateTimeHud"]:::related
  n283["upsertProfile"]:::related
  n284["visibleMonsters"]:::modified
  n285["wanderStep"]:::modified
  n286["worldToScreen"]:::modified
  n287["writeBest"]:::related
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
  n0 --> n21
  n0 --> n22
  n0 --> n23
  n0 --> n24
  n0 --> n25
  n0 --> n26
  n2 --> n27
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
  n2 --> n38
  n2 --> n39
  n0 --> n40
  n0 --> n41
  n0 --> n42
  n0 --> n43
  n0 --> n44
  n0 --> n45
  n2 --> n46
  n0 --> n47
  n0 --> n48
  n2 --> n49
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
  n0 --> n67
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
  n2 --> n84
  n2 --> n85
  n0 --> n86
  n2 --> n87
  n0 --> n88
  n0 --> n89
  n0 --> n90
  n0 --> n91
  n0 --> n92
  n0 --> n93
  n2 --> n94
  n95 --> n96
  n0 --> n97
  n0 --> n98
  n0 --> n99
  n95 --> n100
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
  n2 --> n111
  n0 --> n112
  n0 --> n113
  n95 --> n114
  n95 --> n115
  n95 --> n116
  n95 --> n117
  n2 --> n118
  n0 --> n119
  n0 --> n120
  n0 --> n121
  n0 --> n122
  n2 --> n123
  n0 --> n124
  n0 --> n125
  n0 --> n126
  n0 --> n127
  n0 --> n128
  n95 --> n129
  n95 --> n130
  n0 --> n131
  n0 --> n132
  n0 --> n133
  n0 --> n134
  n0 --> n135
  n0 --> n136
  n0 --> n137
  n0 --> n138
  n0 --> n139
  n0 --> n140
  n2 --> n141
  n2 --> n142
  n0 --> n143
  n95 --> n144
  n95 --> n145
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
  n2 --> n166
  n0 --> n167
  n0 --> n168
  n0 --> n169
  n0 --> n170
  n0 --> n171
  n2 --> n172
  n0 --> n173
  n0 --> n174
  n0 --> n175
  n0 --> n176
  n0 --> n177
  n2 --> n178
  n0 --> n179
  n0 --> n180
  n2 --> n181
  n0 --> n182
  n2 --> n183
  n0 --> n184
  n0 --> n185
  n2 --> n186
  n0 --> n187
  n2 --> n188
  n0 --> n189
  n0 --> n190
  n0 --> n191
  n0 --> n192
  n0 --> n193
  n0 --> n194
  n0 --> n195
  n0 --> n196
  n2 --> n197
  n0 --> n198
  n0 --> n199
  n0 --> n200
  n0 --> n201
  n0 --> n202
  n0 --> n203
  n0 --> n204
  n95 --> n205
  n95 --> n206
  n0 --> n207
  n0 --> n208
  n95 --> n209
  n95 --> n210
  n2 --> n211
  n2 --> n212
  n0 --> n213
  n2 --> n214
  n2 --> n215
  n0 --> n216
  n2 --> n217
  n0 --> n218
  n0 --> n219
  n2 --> n220
  n0 --> n221
  n0 --> n222
  n0 --> n223
  n0 --> n224
  n0 --> n225
  n0 --> n226
  n2 --> n227
  n2 --> n228
  n2 --> n229
  n0 --> n230
  n0 --> n231
  n0 --> n232
  n0 --> n233
  n0 --> n234
  n0 --> n235
  n0 --> n236
  n0 --> n237
  n0 --> n238
  n0 --> n239
  n0 --> n240
  n0 --> n241
  n0 --> n242
  n0 --> n243
  n0 --> n244
  n0 --> n245
  n2 --> n246
  n0 --> n247
  n0 --> n248
  n0 --> n249
  n0 --> n250
  n0 --> n251
  n0 --> n252
  n95 --> n253
  n2 --> n254
  n0 --> n255
  n0 --> n256
  n0 --> n257
  n0 --> n258
  n2 --> n259
  n0 --> n260
  n0 --> n261
  n95 --> n262
  n2 --> n263
  n0 --> n264
  n0 --> n265
  n0 --> n266
  n0 --> n267
  n0 --> n268
  n0 --> n269
  n0 --> n270
  n0 --> n271
  n95 --> n272
  n0 --> n273
  n0 --> n274
  n0 --> n275
  n0 --> n276
  n0 --> n277
  n0 --> n278
  n0 --> n279
  n0 --> n280
  n0 --> n281
  n0 --> n282
  n2 --> n283
  n0 --> n284
  n0 --> n285
  n0 --> n286
  n0 --> n287
  n2 -.-> n0
  n95 -.-> n0
  n95 -.-> n2
  n95 -.-> n0
  n95 -.-> n0
  n95 -.-> n0
  n95 -.-> n0
  n95 -.-> n0
  n95 -.-> n0
  n95 -.-> n2
  n95 -.-> n0
```

## 03 · Change Analysis

| 操作 | 数量 |
|---|---|
| CREATE | 4 |
| MODIFY | 14 |
| DELETE | 0 |
| UNKNOWN | 0 |

| 文件 | 代码实体 | 操作 | 行数变化 |
|---|---|---|---|
| tests/monsters.test.js | gridFrom | CREATE | +248/-0 |
| tests/monsters.test.js | safeOf | CREATE | +248/-0 |
| README.md | （文件级，未定位到符号） | MODIFY | +111/-71 |
| css/style.css | （文件级，未定位到符号） | MODIFY | +105/-0 |
| tests/maze.test.js | （文件级，未定位到符号） | MODIFY | +68/-2 |
| server/records-db.js | （文件级，未定位到符号） | MODIFY | +3/-0 |
| tests/weapons.test.js | gridFrom | CREATE | +168/-0 |
| js/progress.js | （文件级，未定位到符号） | MODIFY | +36/-3 |
| js/entities.js | applyHit | MODIFY | +461/-152 |
| js/entities.js | banish | MODIFY | +461/-152 |
| js/entities.js | createBat | MODIFY | +461/-152 |
| js/entities.js | createMonster | MODIFY | +461/-152 |
| js/entities.js | createSentry | MODIFY | +461/-152 |
| js/entities.js | createWisp | MODIFY | +461/-152 |
| js/entities.js | extinguish | MODIFY | +461/-152 |
| js/entities.js | freeLairCell | MODIFY | +461/-152 |
| js/entities.js | hitResult | MODIFY | +461/-152 |
| js/entities.js | isActive | MODIFY | +461/-152 |
| js/entities.js | isDormant | MODIFY | +461/-152 |
| js/entities.js | monsterAt | MODIFY | +461/-152 |
| js/entities.js | moveMonster | MODIFY | +461/-152 |
| js/entities.js | profileFor | MODIFY | +461/-152 |
| js/entities.js | resolveAttack | MODIFY | +461/-152 |
| js/entities.js | stepBat | MODIFY | +461/-152 |
| js/entities.js | stepHunter | MODIFY | +461/-152 |
| js/entities.js | stepMonsters | MODIFY | +461/-152 |
| js/entities.js | stepWisps | MODIFY | +461/-152 |
| js/entities.js | wanderStep | MODIFY | +461/-152 |
| data/dungeon-records.json | （文件级，未定位到符号） | MODIFY | +4/-1 |
| js/weapons.js | chargesText | CREATE | +259/-0 |
| js/weapons.js | createWeaponState | CREATE | +259/-0 |
| js/weapons.js | equipWeapon | CREATE | +259/-0 |
| js/weapons.js | facingVector | CREATE | +259/-0 |
| js/weapons.js | getAttackArea | CREATE | +259/-0 |
| js/weapons.js | getAttackCells | CREATE | +259/-0 |
| js/weapons.js | getWeapon | CREATE | +259/-0 |
| js/weapons.js | isFloor | CREATE | +259/-0 |
| js/weapons.js | isWeaponId | CREATE | +259/-0 |
| js/weapons.js | pickWeaponId | CREATE | +259/-0 |
| js/weapons.js | spendCharge | CREATE | +259/-0 |
| js/game.js | advanceMonsters | MODIFY | +643/-1802 |
| js/game.js | allMonsters | MODIFY | +643/-1802 |
| js/game.js | banishToLair | MODIFY | +643/-1802 |
| js/game.js | checkExitAt | MODIFY | +643/-1802 |
| js/game.js | collectGoldAt | MODIFY | +643/-1802 |
| js/game.js | collectPotionAt | MODIFY | +643/-1802 |
| js/game.js | collectShardAt | MODIFY | +643/-1802 |
| js/game.js | collectWeaponAt | MODIFY | +643/-1802 |
| js/game.js | monsterMeta | MODIFY | +643/-1802 |
| js/game.js | monsterStrike | MODIFY | +643/-1802 |
| js/game.js | pauseGame | MODIFY | +643/-1802 |
| js/game.js | resolveBladeHits | MODIFY | +643/-1802 |
| js/game.js | resolveCell | MODIFY | +643/-1802 |
| js/game.js | setIconUse | MODIFY | +643/-1802 |
| js/game.js | spawnMonsterMote | MODIFY | +643/-1802 |
| js/game.js | triggerTrapAt | MODIFY | +643/-1802 |
| js/game.js | updateMonsterThreat | MODIFY | +643/-1802 |
| js/audio.js | （文件级，未定位到符号） | MODIFY | +122/-16 |
| index.html | （文件级，未定位到符号） | MODIFY | +42/-5 |
| tests/records-db.test.js | （文件级，未定位到符号） | MODIFY | +43/-0 |
| js/maze.js | selectLairs | MODIFY | +71/-10 |
| js/maze.js | selectWeaponPickups | MODIFY | +71/-10 |
| tests/progress.test.js | （文件级，未定位到符号） | MODIFY | +47/-0 |
| package.json | （文件级，未定位到符号） | MODIFY | +4/-2 |
| js/renderer.js | allMonsters | CREATE | +2152/-0 |
| js/renderer.js | cellToScreen | CREATE | +2152/-0 |
| js/renderer.js | createRenderer | CREATE | +2152/-0 |
| js/renderer.js | drawBat | CREATE | +2152/-0 |
| js/renderer.js | drawBones | CREATE | +2152/-0 |
| js/renderer.js | drawDecor | CREATE | +2152/-0 |
| js/renderer.js | drawDust | CREATE | +2152/-0 |
| js/renderer.js | drawExit | CREATE | +2152/-0 |
| js/renderer.js | drawFloorTile | CREATE | +2152/-0 |
| js/renderer.js | drawGhostArchitecture | CREATE | +2152/-0 |
| js/renderer.js | drawGold | CREATE | +2152/-0 |
| js/renderer.js | drawLighting | CREATE | +2152/-0 |
| js/renderer.js | drawMinimap | CREATE | +2152/-0 |
| js/renderer.js | drawMonster | CREATE | +2152/-0 |
| js/renderer.js | drawMushrooms | CREATE | +2152/-0 |
| js/renderer.js | drawParticles | CREATE | +2152/-0 |
| js/renderer.js | drawParticlesDust | CREATE | +2152/-0 |
| js/renderer.js | drawPlayer | CREATE | +2152/-0 |
| js/renderer.js | drawPostGlow | CREATE | +2152/-0 |
| js/renderer.js | drawPotion | CREATE | +2152/-0 |
| js/renderer.js | drawScene | CREATE | +2152/-0 |
| js/renderer.js | drawSentry | CREATE | +2152/-0 |
| js/renderer.js | drawShard | CREATE | +2152/-0 |
| js/renderer.js | drawStartSigil | CREATE | +2152/-0 |
| js/renderer.js | drawTorchBase | CREATE | +2152/-0 |
| js/renderer.js | drawTorchFlame | CREATE | +2152/-0 |
| js/renderer.js | drawTrap | CREATE | +2152/-0 |
| js/renderer.js | drawVignette | CREATE | +2152/-0 |
| js/renderer.js | drawWallTile | CREATE | +2152/-0 |
| js/renderer.js | drawWeaponPickup | CREATE | +2152/-0 |
| js/renderer.js | drawWisp | CREATE | +2152/-0 |
| js/renderer.js | isMonsterAwake | CREATE | +2152/-0 |
| js/renderer.js | monsterGlowRgb | CREATE | +2152/-0 |
| js/renderer.js | punch | CREATE | +2152/-0 |
| js/renderer.js | renderFrame | CREATE | +2152/-0 |
| js/renderer.js | visibleMonsters | CREATE | +2152/-0 |
| js/renderer.js | worldToScreen | CREATE | +2152/-0 |

**README.md** · +111/-71

```diff
--- a/README.md
+++ b/README.md
@@ -1,14 +1,15 @@
 # Dungeon Explorer · 迷宫寻宝
 
-> 课程实验 · 第三轮  
-> 提灯深入余烬地窟，在游魂的注视下挥刃、寻光，并让地窟记住你的名字。
-
-Dungeon Explorer 是一个可直接在浏览器中游玩的迷宫寻宝游戏。玩家提着一盏灯，穿过由递归回溯算法实时生成的地窟，收集每层散落的 **3 枚余烬碎片**，避开尖刺与**余烬游魂**，找到传送门，直到抵达第三层的 **余烬宝库**。
-
-第三轮在第二轮的基础上加入了两项核心内容：
-
-- **角色攻击**：按 `J` / `空格` 挥动**余烬之刃**，熄灭面前一格的游魂，或拆解尖刺陷阱。挥刃会消耗一个回合，有短暂冷却；被刀刃熄灭的游魂不会在本层复活。
-- **用户记录数据库**：新增零依赖的服务器端**地窟档案库**，保存提灯者署名、生涯统计、每局远征记录、分数 / 速度排行榜，并与本地档案双向兼容。浏览器离线时仍可使用完整的本地档案，联网后远征结算会自动同步。
+> 课程实验 · 第四轮  
+> 提灯深入余烬地窟，拾起遗落的兵刃，在游魂、骨卫与余烬蝠的注视下挥刃、寻光，并让地窟记住你的名字。
+
+Dungeon Explorer 是一个可直接在浏览器中游玩的迷宫寻宝游戏。玩家提着一盏灯，穿过由递归回溯算法实时生成的地窟，收集每层散落的 **3 枚余烬碎片**，避开尖刺与地窟怪物，拾取并驾驭不同的**可拾取武器**，找到传送门，直到抵达第三层的 **余烬宝库**。
+
+第四轮在第三轮的基础上完成了三项核心工作：
+
+- **可拾取武器**：地窟深处散落着 **双子短匕、余烬长戟、碎骨重锤** 三种可拾取的武器，各自拥有独立的攻击形状、冷却、威力与耐久次数。走过即可拾取并替换当前武器；耐久耗尽后兵刃碎裂，自动换回无限耐久的初始 **余烬之刃**。武器状态会显示在侧栏与移动端顶栏。
+- **更多怪物**：在余烬游魂之外新增 **骸骨守卫** 与 **余烬蝠**。骸骨守卫披甲、行动缓慢，需要两次斩击才能击碎，被击裂后会暴怒加速（碎骨重锤可一击碎甲）；余烬蝠每回合都能行动，会沿视线方向直线俯冲，但只有 1 点生命。每层怪物总数由原来的 1 / 2 / 3 只提升为 2 / 4 / 7 只，并新增对应成就。
+- **重构可读性**：把原本集中在 `game.js` 中的绘制逻辑拆分到独立的 `js/renderer.js`，把武器规则抽成纯模块 `js/weapons.js`，把多种怪物的 AI 统一重构到 `js/entities.js` 的同一套怪物框架中；`game.js` 只保留状态、输入、HUD、流程与档案同步，同时整理出统一的计分表、收集/陷阱/怪物事件处理与架构说明。所有规则模块仍然是零依赖的 UMD 脚本，浏览器与 Node 测试共用同一份代码。
 
 界面延续暗色石壁、暖金灯火与古卷式排版，游戏画面由 Canvas 2D 实时绘制。项目没有前端框架、没有构建步骤，也没有运行时外部依赖。
 
@@ -24,9 +25,9 @@
 
 打开 <http://127.0.0.1:4173>。服务器会同时提供游戏页面与排行榜 API，并在首次写入档案时创建 `data/dungeon-records.json`。
 
-因为游戏使用经典的 `<script>` 文件而不是 ES Module，也可以直接双击 `index.html` 游玩。此时游戏本体、攻击、本地档案与成就全部可用，但无法连接服务器排行榜；界面会显示「地窟档案 · 离线」。
-
-运行全部自动化测试（共 50 项）：
+因为游戏使用经典的 `<script>` 文件而不是 ES Module，也可以直接双击 `index.html` 游玩。此时游戏本体、武器、怪物、本地档案与成就全部可用，但无法连接服务器排行榜；界面会显示「地窟档案 · 离线」。
+
+运行全部自动化测试（共 70 项，分布于 9 个测试文件）：
 
 ```bash
 npm test
@@ -39,24 +40,43 @@
 - 每层有 **3 枚余烬碎片**。碎片集齐后，传送门上的三枚符文会亮起。
 - 走进已开启的传送门即可深入下一层。第三层通关后远征完成。
 - **尖刺陷阱**会扣除 1 颗生命和 50 分。生命归零，远征结束。
-- **余烬游魂**在深处巡游。被它触碰会失去 1 颗生命；它随后会退回巢穴沉睡 6 秒，你也会获得 1.5 秒的无敌缓冲。
-- **火光庇护**：游魂不敢踏入火把照亮的砖石（与火把四向相邻的地砖）。站在这些地砖上，游魂无法靠近或攻击你。
-- **余烬之刃**：按 `J` / `空格`（触屏为方向键中央的「挥刃」按钮）攻击面前一格。
-  - 命中游魂会将其**永久熄灭**，本层不再复活，并获得分数。
-  - 命中尖刺陷阱会**无伤拆解**它。
-  - 挥刃和移动一样会推进一个回合；挥空同样会让游魂行动。攻击冷却 0.5 秒。
+- **武器拾取**：走过地窟中的武器即可自动拾取并替换当前武器，同时获得 60 分。武器在本次远征内跨层保留，直到被替换、耐久耗尽或开始新的远征。
+- **火光庇护**：所有怪物都不敢踏入火把照亮的砖石（与火把四向相邻的地砖）。站在这些地砖上，怪物无法靠近或攻击你。
+- **挥动武器**：按 `J` / `空格`（触屏为方向键中央的「挥刃」按钮）朝面前方向挥动当前武器。
+  - 命中怪物按武器规则结算：熄灭游魂、击落余烬蝠、击裂或击碎骸骨守卫。
+  - 攻击范围内的尖刺陷阱会被**无伤拆解**；长戟与重锤可以一次拆解多个陷阱。
+  - 每次挥击（无论是否命中）消耗 1 点耐久并推进一个回合，怪物会照常行动。护甲被击裂的骸骨守卫会立刻暴怒并加速。
 - **红色药剂**恢复 1 颗生命；生命已满时会转化为 75 分。
 - **金币**提供少量分数。已探索的区域会留在小地图上；未进入过的区域只会留下极淡的空间轮廓。
-- 生命、分数、碎片、用时都会保留在侧栏的远征状态中。最佳分数、最快通关、生涯统计与成就保存在本地浏览器，并在联网时同步至地窟档案服务器。
-
-### 游魂的行为
-
-- 每层分别有 1 / 2 / 3 只游魂，生成在离入口较远的深层区域，不会与收集物、陷阱或传送门重叠。
-- 游魂与玩家一样按格移动，但每 2–3 个玩家回合才行动一次（挥刃也计入回合）。
-- 玩家进入 7 格内且视线未被石墙阻挡时，游魂会沿 BFS 最短路追击；进入火把庇护所或脱离视线后，它会返回巢穴附近游荡。
-- 游魂不会穿过火把庇护地砖，也不会与另一只游魂重叠。
-- 玩家主动撞进游魂所在格同样会损失 1 颗生命，游魂被放逐回巢穴。
-- 被刀刃熄灭的游魂会从画面、小地图和威胁判定中消失，直到进入下一层。
+- 生命、分数、碎片、用时、当前武器与耐久都会显示在侧栏的远征状态中；移动端在画面顶栏显示紧凑的武器名。最佳分数、最快通关、生涯统计与成就保存在本地浏览器，并在联网时同步至地窟档案服务器。
+
+### 可拾取武器
+
+| 武器 | 攻击范围 | 冷却 | 耐久 | 威力与特点 |
+| --- | --- | ---: | ---: | --- |
+| **余烬之刃**（初始） | 面前 1 格 | 0.50 秒 | 无限 | 威力 1；熄灭游魂、击落余烬蝠、拆解尖刺 |
+| **双子短匕** | 面前 1 格 | 0.28 秒 | 10 次 | 威力 1；极快的连续斩击 |
+| **余烬长戟** | 面前直线 2 格 | 0.72 秒 | 6 次 | 威力 1；贯穿直线上的所有目标，遇到石墙停止 |
+| **碎骨重锤** | 面前 3 格扇面（正前 + 两个前斜角） | 0.85 秒 | 4 次 | 威力 2；可一击击碎满血骸骨守卫，横扫多个目标 |
+
+- 武器生成规则：第 I 层 1 把（短匕或长戟）；第 II 层 2 把（短匕 / 长戟 / 重锤中不重复的两把）；第 III 层 2 把（长戟与重锤）。
+- 每次挥击消耗 1 点耐久（包括挥空）；耐久归零时兵刃碎裂，自动换回余烬之刃，并播放碎裂提示与音效。
+- 重锤与长戟的扇面/直线必须从面前开始；正前方是墙时扇面也会被石墙挡住。
+
+### 地窟怪物
+
+| 怪物 | 生命 | 行动节奏 | 行为 |
+| --- | ---: | --- | --- |
+| **余烬游魂** | 1 | 第 I 层每 3 回合，第 II / III 层每 2 回合 | 7 格内且视线未被石墙阻挡时沿 BFS 最短路追击；逃离视线后返回巢穴附近游荡 |
+| **骸骨守卫** | 2 | 每 3 回合（暴怒后每 2 回合） | 5 格内且视线通畅时追击（暴怒后 6 格）；第一次受击只裂甲并激怒，第二次才会被击碎 |
+| **余烬蝠** | 1 | 每 1 回合 | 4 格内且视线通畅时沿直线俯冲；否则在巢穴附近快速乱飞 |
+
+- 每层怪物配置：第 I 层 1 游魂 + 1 余烬蝠；第 II 层 2 游魂 + 1 骸骨守卫 + 1 余烬蝠；第 III 层 3 游魂 + 2 骸骨守卫 + 2 余烬蝠（2 / 4 / 7 只）。
+- 怪物生成在离入口较远的深层区域，不会与收集物、陷阱、武器、传送门或庇护格重叠。
+- 所有怪物都不会进入火把庇护格、不会与另一只怪物重叠；玩家主动撞进怪物所在格同样会损失 1 颗生命并将怪物放逐回巢穴。
+- 被触碰后玩家获得 1.5 秒无敌缓冲；怪物命中后回到巢穴沉睡（游魂 6 秒、骨卫 4 秒、余烬蝠 3 秒）。
+- 被武器击倒的怪物会从画面、小地图和威胁判定中消失，直到进入下一层。
+- 任意存活怪物进入玩家 5 格内且视线未被遮挡时，画面边缘会泛起冷色，顶部状态变为「怪物逼近」。
 
 ### 计分
 
@@ -65,11 +85,14 @@
 | 拾取余烬碎片 | 200 + 当前层数 × 75 |
 | 拾取金币 | 25 + (层数 - 1) × 10 |
 | 满血时拾取药剂 | 75 |
+| 拾取武器 | 60 |
 | 点亮传送门 / 进入下一层 | 500 + 当前层数 × 150 + 剩余生命 × 100 |
-| 用余烬之刃熄灭游魂 | 150 + 当前层数 × 50 |
-| 用余烬之刃拆解尖刺 | 30 |
+| 熄灭余烬游魂 | 150 + 当前层数 × 50 |
+| 击碎骸骨守卫 | 240 + 当前层数 × 60 |
+| 击落余烬蝠 | 120 + 当前层数 × 40 |
+| 用武器拆解尖刺（每个） | 30 |
 | 触发尖刺 | 扣 50（最低为 0） |
-| 被游魂触碰 | 不扣分，失去 1 颗生命 |
+| 被怪物触碰 | 不扣分，失去 1 颗生命 |
 
 ### 成就
 
@@ -82,11 +105,14 @@
 | 拾金者 | 单局拾取 25 枚金币 |
 | 与刃共舞 | 单局触发 3 次尖刺陷阱 |
 | 深渊制图师 | 单层探索度达到 90% |
-| 避影者 | 抵达第 III 层且未被游魂触碰 |
-| 熄魂者 | 单局用余烬之刃熄灭 2 只游魂 |
+| 避影者 | 抵达第 III 层且未被任何怪物触碰 |
+| 熄魂者 | 单局熄灭 2 只游魂 |
 | 残灯未熄 | 仅剩 1 点生命时完成远征 |
-
-成就一经解锁即写入本地档案；远征统计会同步到服务器档案。远征结算页会列出本局新解锁的成就。
+| 拾刃者 | 单局拾取 2 把武器 |
+| 碎骨者 | 单局击败 2 只骸骨守卫 |
+| 驱蝠者 | 单局击落 3 只余烬蝠 |
+
+成就一经解锁即写入本地档案；远征统计（包括击败的守卫 / 余烬蝠与拾取的武器）会同步到服务器档案。远征结算页会列出本局新解锁的成就。
 
 ### 操作
 
@@ -94,32 +120,32 @@
 | --- | --- |
 | 移动一格 | `W` `A` `S` `D` 或方向键 |
 | 长按连续移动 | 按住方向键 |
-| 挥动余烬之刃 | `J` 或 `空格` |
+| 挥动当前武器 | `J` 或 `空格` |
 | 暂停 / 继续 | `Esc` 或 `P` |
 | 开始 / 继续 | `Enter` |
 | 音效开关 | `M` |
 | 玩法说明 | `H` |
 | 远征档案 | `V` |
-| 触屏 | 滑动画面，或使用右下角方向键；中央按钮挥刃 |
+| 触屏 | 滑动画面，或使用右下角方向键；中央按钮挥动当前武器 |
 
 ---
 
 ## 特性
 
-- **角色攻击**：方向性余烬之刃、0.5 秒冷却、挥刃回合、永久熄魂、陷阱拆解、攻击弧光、短暂照亮目标格、粒子与程序化音效。攻击让「被游魂追着跑」变成可以主动反制的博弈。
-- **服务器档案库**：零依赖 JSON 文档数据库，保存提灯者署名、令牌哈希、生涯统计、最近 500 局远征、分数 / 速度排行榜与全服汇总；读取时清洗，写入时先写临时文件再原子重命名。
+- **可拾取武器**：四种武器（余烬之刃、双子短匕、余烬长戟、碎骨重锤）拥有独立的攻击形状、冷却、威力与耐久；武器拾取、替换、碎裂回退、HUD 武器卡、挥击弧光颜色与范围、粒子与程序化音效均已完整实现。
+- **多样化怪物**：游魂的潜行追击、骨卫的两次斩击与暴怒加速、余烬蝠的高速直线俯冲与乱飞，共用同一套回合制怪物框架与庇护所规则；威胁提示、音效、粒子、小地图标记与成就均已覆盖。
+- **重构与模块化**：`renderer.js` 独立负责 Canvas 世界、光照、辉光与小地图；`weapons.js` 是纯武器目录与攻击几何；`entities.js` 以怪物档案与共享步进器统一三种怪物；`game.js` 专注状态、输入、HUD、弹窗与档案同步。纯逻辑模块继续同时服务浏览器与 Node 测试。
+- **服务器档案库**：零依赖 JSON 文档数据库，保存提灯者署名、令牌哈希、生涯统计、最近 500 局远征、分数 / 速度排行榜与全服汇总；读取时清洗，写入时先写临时文件再原子重命名。新一轮的守卫 / 余烬蝠击败数与武器拾取数也会随远征记录清洗并持久化。
 - **本地优先同步**：远征结算先写本地档案，再异步提交服务器；断网、直接打开 `index.html` 或服务器不可用时游戏不受影响，档案面板会明确显示离线状态。
 - **排行榜与近期足迹**：档案面板展示最佳分数榜、最快通关榜、自己的名次，以及最近 8 局远征。排行榜按玩家去重，比分并列时名次并列。
-- **程序化迷宫**：递归回溯生成主路径，结合房间开挖与「编织」处理（打通部分死路），每局、每层都不同；出口按 BFS 距离放在离起点最远的位置。每层入口都会打开一间 5×3 的前厅。
-- **余烬游魂**：带视线判定与 BFS 追击的回合制猎手。移动节奏、火把庇护所、放逐与无敌缓冲共同构成可读、可反制的威胁。
-- **远征档案**：最佳分数、最快通关、生涯远征 / 通关次数、累计碎片、金币、熄魂数、最深抵达，以及 10 项跨局成就；标题页、顶栏、暂停页与结算页都可进入档案。
-- **氛围渲染**：Canvas 手绘石壁、双层石板、裂缝、苔藓、骸骨、壁挂火把、雾气、尘埃、余烬粒子与灯笼光晕。游魂带有冷色灵光、飘动烟带与追击时的余烬瞳孔；挥刃时有独立的弧光与暖色目标辉光。
-- **视野与记忆**：结合半径判断和格点视线遮挡，提灯照亮周围，探索过的区域保留在脑海与小地图中；小地图会标出已发现的游魂。
+- **程序化迷宫**：递归回溯生成主路径，结合房间开挖与「编织」处理（打通部分死路），每局、每层都不同；出口按 BFS 距离放在离起点最远的位置。每层入口都会打开一间 5×3 的前厅，并按层配置放置怪物巢穴、武器拾取点与火把庇护所。
+- **氛围渲染**：Canvas 手绘石壁、双层石板、裂缝、苔藓、骸骨、壁挂火把、雾气、尘埃、余烬粒子与灯笼光晕。游魂带有冷色灵光与飘动烟带；骨卫带骨甲、破裂纹与燃烧眼窝；余烬蝠带扇动的皮革双翼；武器拾取点有自己的符文光环与兵刃剪影；挥刃时按武器呈现不同颜色与形状的弧光。
+- **视野与记忆**：结合半径判断和格点视线遮挡，提灯照亮周围，探索过的区域保留在脑海与小地图中；小地图会标出已发现的怪物与未拾取的武器。
 - **完整游戏循环**：标题页、三章地窟、暂停、帮助、档案、层间过渡、胜利 / 失败结算、重新开始、返回标题。
-- **可复现迷宫**：每次远征有种子并在页脚显示；同一层 + 同一种子的布局一致。
-- **程序化音效**：WebAudio 实时合成脚步声、金币、碎片、陷阱、挥刃、熄魂、传送门、游魂低语 / 尖啸 / 放逐与提示音，无音频素材文件。
-- **可验证**：七个 Node 原生测试文件覆盖迷宫连通性与物品布局、游魂 AI 与战斗规则、档案清洗与成就边界、服务器数据库 / REST API / 浏览器 API 客户端。
-- **响应式**：桌面双栏布局；手机与横屏设备切换为全宽游戏视野、靠近玩家的相机、触屏方向键与中央挥刃按钮。
+- **可复现迷宫**：每次远征有种子并在页脚显示；同一层 + 同一种子的布局（包括怪物、武器与火把）一致。
+- **程序化音效**：WebAudio 实时合成脚步声、金币、碎片、陷阱、四种武器挥击、兵刃碎裂、拾取武器、游魂 / 骨卫 / 余烬蝠的警觉、攻击与放逐、传送门与提示音，无音频素材文件。
+- **可验证**：九个 Node 原生测试文件覆盖迷宫连通性与物品 / 武器 / 怪物布局、游魂 AI 与战斗规则、骨卫 / 余烬蝠 AI 与多目标武器结算、武器目录 / 攻击形状 / 耐久、档案清洗与成就边界、服务器数据库 / REST API / 浏览器 API 客户端。
+- **响应式**：桌面双栏布局；手机与横屏设备切换为全宽游戏视野、靠近玩家的相机、触屏方向键与中央挥刃按钮，并在画面顶栏显示紧凑武器名。
 - **无障碍**：完整键盘操作、可见焦点、`aria-live` 播报、弹窗焦点管理与 Tab 焦点约束、对 `prefers-reduced-motion` 的适配；在没有 WebAudio 或本地存储的环境中会安静降级。
 - **本地资产**：Cinzel / Manrope 字体随项目提供（OFL 许可），页面不依赖 CDN。
 
@@ -129,23 +155,27 @@
 
 ```text
 dungeon-explorer/
-├── index.html                 # 页面、HUD、弹窗容器、内联 SVG 图标库
+├── index.html                 # 页面、HUD、武器卡、弹窗容器、内联 SVG 图标库
 ├── css/style.css              # 视觉系统、布局、响应式与动效
 ├── js/
-│   ├── maze.js                # 纯迷宫生成逻辑（浏览器 + Node 双用）
-│   ├── entities.js            # 纯游魂 AI / 视线 / BFS 寻路 / 余烬之刃结算
-│   ├── progress.js            # 纯档案 / 成就逻辑
+│   ├── weapons.js             # 纯武器目录、攻击形状、冷却/威力/耐久与掉落池
+│   ├── maze.js                # 纯迷宫生成与物品 / 武器 / 怪物巢穴布局
+│   ├── entities.js            # 纯怪物 AI（游魂/骨卫/余烬蝠）/ 视线 / BFS / 挥刃结算
+│   ├── progress.js            # 纯档案 / 成就逻辑（13 项成就）
 │   ├── api.js                 # 浏览器端档案 API 客户端（可注入 fetch）
 │   ├── audio.js               # WebAudio 程序化音效与氛围
-│   ├── game.js                # 游戏状态、输入、渲染、UI、小地图、同步
+│   ├── renderer.js            # Canvas 世界渲染、光照、辉光、粒子与小地图
+│   └── game.js                # 游戏状态、输入、HUD、弹窗流程与档案同步
 ├── server/
 │   └── records-db.js          # 用户记录数据库（JSON、清洗、聚合、排行榜）
 ├── data/                      # 运行时生成的地窟档案库（不提交）
 ├── assets/fonts/              # 本地字体与 OFL 许可文本
 ├── tests/
-│   ├── maze.test.js           # 迷宫生成 / 布局测试
+│   ├── maze.test.js           # 迷宫生成 / 布局 / 武器与怪物巢穴布局测试
 │   ├── entities.test.js       # 游魂 AI 测试
 │   ├── combat.test.js         # 余烬之刃 / 熄魂测试
+│   ├── monsters.test.js       # 骨卫 / 余烬蝠 / 多目标挥刃测试
+│   ├── weapons.test.js        # 武器目录 / 攻击形状 / 耐久测试
 │   ├── progress.test.js       # 档案与成就测试
 │   ├── records-db.test.js     # 数据库、令牌、排行榜、持久化测试
 │   ├── api.test.js            # REST API 与静态资源边界测试
@@ -155,21 +185,31 @@
 └── README.md
 ```
 
+### 模块与重构说明
+
+页面按顺序加载 `weapons.js → maze.js → entities.js → progress.js → api.js → audio.js → renderer.js → game.js`，全部是无构建步骤的经典脚本；纯逻辑模块使用 UMD 包装，在 Node 中可直接 `require`。
+
+- `js/renderer.js` 通过 `DungeonRenderer.createRenderer(options)` 接收画布、状态引用与纯函数工具，暴露 `renderFrame(time)` 与 `drawMinimap(time)`。它不修改游戏流程，只读取 `state` / `view` / `mapView` 进行绘制，使 `game.js` 从约 4500 行缩减为约 3300 行并专注于玩法与界面状态。
+- `js/weapons.js` 不依赖 DOM 或 Canvas，统一提供 `WEAPONS`、`getWeapon()`、`equipWeapon()`、`spendCharge()`、`getAttackCells()`、`pickWeaponId()` 等纯函数；`maze.js` 在生成随机布局时复用它挑选每层武器，`game.js` 与 `entities.js` 用它结算挥击。
+- `js/entities.js` 用 `MONSTER_PROFILES` 描述三种怪物的追击距离、唤醒锁定时长、放逐时长、速度、最大生命与游荡半径；`stepMonsters()` 统一处理行动节奏、庇护所、占位与事件，`stepWisps()` 保留为兼容包装。`resolveAttack()` 既支持原来的单格调用，也支持传入武器攻击格列表与威力。
+- `js/game.js` 将计分集中到 `SCORING` 表，把单元格事件拆成 `collectGoldAt()` / `collectPotionAt()` / `collectShardAt()` / `collectWeaponAt()` / `triggerTrapAt()` / `checkExitAt()`，把挥刃结算拆成 `resolveBladeHits()`、`performAttack()` 与 `advanceMonsters()`，并为武器与怪物整理了 `MONSTER_META` 文案/粒子表。
+
 ### 迷宫生成
 
-`js/maze.js` 将宽高限制为奇数格。先在奇数坐标间执行随机深度优先搜索（递归回溯），再随机挖出 3×3 / 5×3 的厅室，并按概率打通部分死路形成回路；入口固定开出一个 5×3 的进场大厅。随后用 BFS 计算可达距离，把传送门放在最远可达点，并按最小间距放置碎片、药剂和金币；火把被放在贴墙且邻接地面的位置。与火把相邻的地砖会记录为庇护格，游魂巢穴则从远离入口、传送门与庇护格的深层地砖中挑选。
-
-### 游魂 AI 与余烬之刃
+`js/maze.js` 将宽高限制为奇数格。先在奇数坐标间执行随机深度优先搜索（递归回溯），再随机挖出 3×3 / 5×3 的厅室，并按概率打通部分死路形成回路；入口固定开出一个 5×3 的进场大厅。随后用 BFS 计算可达距离，把传送门放在最远可达点，并按最小间距放置碎片、药剂、金币、尖刺陷阱、游魂 / 骨卫 / 余烬蝠巢穴与武器拾取点；火把被放在贴墙且邻接地面的位置。与火把相邻的地砖会记录为庇护格；所有巢穴与拾取点都从剩余的可达地砖中挑选，彼此不重叠。同一种子 + 同一层的布局、怪物位置与武器种类完全可复现。
+
+### 怪物 AI 与挥刃结算
 
 `js/entities.js` 是一个不依赖 DOM 的纯模块：
 
 1. `findPath()` 用 BFS 在网格上寻路，可传入一组不可通行的庇护格；
 2. `lineOfSight()` 与渲染层共用同一套整数采样规则，避免「隔墙看见」；
-3. `stepWisps()` 按玩家回合推进，返回 `alert` / `move` / `strike` 事件；被击中或撞上玩家时调用 `banish()`，把游魂送回巢穴并进入沉睡；
-4. `attackTarget()` / `resolveAttack()` 结算面前一格的挥刃；`extinguish()` 将游魂标记为永久熄灭，之后的移动、碰撞、渲染与威胁判定都会跳过它；
-5. `isActive()` / `wispAt()` 统一判断游魂是否仍是活着的威胁。
-
-追踪、庇护、无敌缓冲、沉睡时长、攻击方向、墙壁阻挡与永久熄魂均可由 Node 测试直接验证。
+3. `stepMonsters()` 按玩家回合推进全部怪物，返回 `alert` / `move` / `strike` 事件并附带 `kind`；游魂与骨卫共用 `stepHunter()`（视线 + BFS 追击 + 回巢 + 游荡），余烬蝠使用 `stepBat()`（直线俯冲 + 快速乱飞）；被击中或撞上玩家时调用 `banish()`，把怪物送回巢穴并进入沉睡；
+4. `createWisp()` / `createSentry()` / `createBat()` 生成带生命、速度、暴怒等字段的怪物；`applyHit()` 对骨卫扣除护甲并触发暴怒，对游魂 / 余烬蝠直接熄灭；
+5. `resolveAttack()` 结算单格或武器攻击格列表；`extinguish()` 将怪物标记为永久熄灭，之后的移动、碰撞、渲染与威胁判定都会跳过它；
+6. `isActive()` / `monsterAt()`（`wispAt()` 为兼容别名）统一判断怪物是否仍是活着的威胁。
+
+追踪、庇护、无敌缓冲、沉睡时长、骨卫护甲/暴怒、余烬蝠俯冲、多目标武器范围、墙壁阻挡与永久熄灭均可由 Node 测试直接验证。
 
 ### 用户记录数据库
 
@@ -179,7 +219,7 @@
 - 启动时读取并清洗损坏、伪造或越界的字段；损坏文件会被保留为 `.corrupt-<timestamp>` 备份；
 - 写入采用「临时文件 + 原子重命名」，避免进程中断造成半写入；
 - 提灯者身份由浏览器生成 `playerId` 与本地令牌，服务器只保存令牌的 SHA-256 哈希；
-- 每局只保存清洗后的字段（分数、用时、深度、碎片、金币、熄魂、挥刃、陷阱、探索度等），最近保留 500 局；玩家聚合统计不会被裁剪；
+- 每局只保存清洗后的字段（分数、用时、深度、碎片、金币、游魂 / 骨卫 / 余烬蝠击败数、拾取武器数、挥刃、陷阱、探索度等），最近保留 500 局；玩家聚合统计不会被裁剪；
 - 排行榜按玩家去重：分数榜取每人最佳分数，速度榜只统计通关记录。
 
 REST API：
@@ -199,16 +239,16 @@
 
 ### 渲染
 
-`js/game.js` 使用两层画面：
-
-1. 世界层：按格绘制地板、墙体、装饰、收集物、陷阱、传送门、游魂、玩家、挥刃弧光与粒子；
-2. 光照层：在离屏 Canvas 中铺一层夜色，再用径向渐变「挖出」灯笼、火把、碎片、游魂、挥刃目标与已开启传送门的光；最后叠加暖色辉光与暗角。游魂靠近时，画面边缘会泛起极淡的冷色，顶部状态变为「游魂逼近」。
-
-桌面端相机保持约 15×10 格的视野跟随玩家；手机竖屏约 7.6 格宽；短横屏使用更宽的视野以适配有限高度。小地图独立绘制并随探索增量更新。
+`js/renderer.js` 使用两层画面：
+
+1. 世界层：按格绘制地板、墙体、装饰、收集物、陷阱、武器拾取点、传送门、怪物（游魂 / 骨卫 / 余烬蝠）、玩家、挥击弧光与粒子；
+2. 光照层：在离屏 Canvas 中铺一层夜色，再用径向渐变「挖出」灯笼、火把、碎片、武器拾取点、怪物、挥击覆盖的每个目标格与已开启传送门的光；最后叠加暖色 / 武器色辉光与暗角。怪物靠近时，顶部状态变为「怪物逼近」并泛起冷色边缘。
+
+桌面端相机保持约 15×10 格的视野跟随玩家；手机竖屏约 7.6 格宽；短横屏使用更宽的视野以适配有限高度。小地图独立绘制并随探索增量更新，区分游魂、骨卫、余烬蝠与武器拾取点。
 
 ### 本地存储
 
-- `dungeon-explorer:records`：最佳分数 / 最快通关 / 生涯统计 / 成就解锁时间（第二轮存档会自动迁移到 v2）；
+- `dungeon-explorer:records`：最佳分数 / 最快通关 / 生涯统计（含累计击败怪物数）/ 成就解锁时间（第二轮、第三轮存档都会自动迁移到 v3）；
 - `dungeon-explorer:profile`：本地提灯者 `id`、令牌与署名；
 - `dungeon-explorer:best`：历史最佳分数（与第一轮存档兼容）；
 - `dungeon-explorer:muted`：音效开关状态。
@@ -217,7 +257,7 @@
 
 ### 调试钩子
 
-以 `?debug=1` 打开页面时（例如 `http://127.0.0.1:4173/?debug=1`），`window.__dungeon` 会暴露只读状态快照、`isFloor()`、测试用 `teleport()`、`face()`、`attack()` 与 `profile()`，用于课程验收和自动化走查。快照包含真实游魂位置、威胁状态、庇护格、攻击次数、熄魂数、当前档案与成就。正常访问不会启用这个接口，也不影响游戏平衡。
+以 `?debug=1` 打开页面时（例如 `http://127.0.0.1:4173/?debug=1`），`window.__dungeon` 会暴露只读状态快照、`isFloor()`、测试用 `teleport()`、`face()`、`attack()`、`equipWeapon(id)` 与 `profile()`，用于课程验收和自动化走查。快照包含真实怪物位置（`wisps` / `sentries` / `bats`）、武器与武器拾取点、各种击败数、庇护格、攻击次数、当前档案与成就。正常访问不会启用这个接口，也不影响游戏平衡。
 
 ---
 

```

**css/style.css** · +105/-0

```diff
--- a/css/style.css
+++ b/css/style.css
@@ -616,6 +616,14 @@
   font-variant-numeric: tabular-nums;
 }
 
+.board-vital-weapon .icon {
+  color: var(--teal);
+}
+
+.board-vital-weapon b {
+  color: #cfe7de;
+}
+
 .board-vital-score {
   padding-left: 9px;
   border-left: 1px solid rgba(126, 99, 65, 0.24);
@@ -1154,6 +1162,85 @@
   font-variant-numeric: tabular-nums;
 }
 
+.weapon-card {
+  --weapon-accent: #f2b55c;
+  display: flex;
+  align-items: center;
+  gap: 10px;
+  margin-top: 10px;
+  padding: 9px 10px;
+  border: 1px solid rgba(176, 134, 78, 0.22);
+  background:
+    linear-gradient(110deg, rgba(214, 163, 86, 0.08), transparent 58%),
+    rgba(9, 8, 6, 0.38);
+  transition: border-color 220ms ease, background 220ms ease;
+}
+
+.weapon-card.is-upgraded {
+  border-color: color-mix(in srgb, var(--weapon-accent) 46%, transparent);
+}
+
+.weapon-icon {
+  display: grid;
+  width: 31px;
+  height: 31px;
+  flex: 0 0 31px;
+  place-items: center;
+  border: 1px solid rgba(176, 134, 78, 0.36);
+  border-color: color-mix(in srgb, var(--weapon-accent) 44%, transparent);
+  background: rgba(7, 6, 5, 0.55);
+  color: var(--weapon-accent);
+  transform: rotate(45deg);
+  box-shadow: 0 0 14px rgba(215, 166, 91, 0.12);
+  box-shadow: 0 0 14px color-mix(in srgb, var(--weapon-accent) 16%, transparent);
+}
+
+.weapon-icon .icon {
+  width: 15px;
+  height: 15px;
+  transform: rotate(-45deg);
+  filter: drop-shadow(0 0 5px color-mix(in srgb, var(--weapon-accent) 45%, transparent));
+}
+
+.weapon-copy {
+  display: flex;
+  min-width: 0;
+  flex: 1;
+  flex-direction: column;
+  gap: 2px;
+}
+
+.weapon-copy strong {
+  overflow: hidden;
+  color: #e4d5b8;
+  font-size: 11.5px;
+  font-weight: 700;
+  letter-spacing: 0.03em;
+  text-overflow: ellipsis;
+  white-space: nowrap;
+}
+
+.weapon-charges {
+  color: var(--weapon-accent);
+  font-size: 8.5px;
+  font-weight: 600;
+  letter-spacing: 0.04em;
+  font-variant-numeric: tabular-nums;
+}
+
+.weapon-tag {
+  max-width: 72px;
+  flex: 0 0 auto;
+  overflow: hidden;
+  color: #6f6250;
+  font-family: var(--display);
+  font-size: 7px;
+  letter-spacing: 0.12em;
+  text-align: right;
+  text-overflow: ellipsis;
+  white-space: nowrap;
+}
+
 .objective-card {
   margin-top: 11px;
   padding: 10px 10px 11px;
@@ -1293,6 +1380,9 @@
 .shard-dot { background: var(--gold); box-shadow: 0 0 4px rgba(215, 166, 91, 0.6); }
 .exit-dot { background: var(--teal); box-shadow: 0 0 4px rgba(107, 202, 180, 0.6); }
 .wisp-dot { background: #cf745d; box-shadow: 0 0 4px rgba(207, 116, 93, 0.65); }
+.sentry-dot { background: #e0aa64; box-shadow: 0 0 4px rgba(224, 170, 100, 0.65); }
+.bat-dot { background: #c97b56; box-shadow: 0 0 4px rgba(201, 123, 86, 0.65); }
+.weapon-dot { background: #9fe4d4; box-shadow: 0 0 4px rgba(159, 228, 212, 0.7); }
 
 /* Log panel */
 
@@ -2907,6 +2997,21 @@
 .help-card:nth-child(5) .help-card-icon {
   border-color: rgba(215, 166, 91, 0.42);
   color: #d8ad6a;
+}
+
+.help-card:nth-child(6) .help-card-icon {
+  border-color: rgba(159, 228, 212, 0.4);
+  color: #9fe4d4;
+}
+
+.help-card:nth-child(7) .help-card-icon {
+  border-color: rgba(224, 170, 100, 0.42);
+  color: #e0aa64;
+}
+
+.help-card:nth-child(8) .help-card-icon {
+  border-color: rgba(255, 155, 107, 0.4);
+  color: #ff9b6b;
 }
 
 /* ---------------------------------------------

```

**data/dungeon-records.json** · +4/-1

```diff
--- a/data/dungeon-records.json
+++ b/data/dungeon-records.json
@@ -1,7 +1,7 @@
 {
   "version": 1,
   "createdAt": 1797173066950,
-  "updatedAt": 1797173315509,
+  "updatedAt": 1797173315508,
   "players": {
     "p_31114c3add9e3598": {
       "id": "p_31114c3add9e3598",
@@ -35,6 +35,9 @@
       "damage": 5,
       "wispHits": 0,
       "wispsSlain": 2,
+      "sentriesSlain": 0,
+      "batsSlain": 0,
+      "weaponsPicked": 0,
       "attacks": 14,
       "traps": 5,
       "explored": 99,

```

**index.html** · +42/-5

```diff
--- a/index.html
+++ b/index.html
@@ -4,7 +4,7 @@
   <meta charset="UTF-8">
   <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
   <meta name="theme-color" content="#0b0a08">
-  <meta name="description" content="Dungeon Explorer 迷宫寻宝游戏：提灯深入程序生成的余烬地窟，挥刃熄魂、收集碎片、同步远征档案。">
+  <meta name="description" content="Dungeon Explorer 迷宫寻宝游戏：提灯深入程序生成的余烬地窟，拾取兵刃、迎战游魂骨卫余烬蝠、收集碎片、同步远征档案。">
   <title>Dungeon Explorer · 迷宫寻宝</title>
   <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='8' fill='%230b0907'/%3E%3Cpath d='M32 8c8 10 14 15 14 24a14 14 0 0 1-28 0c0-9 6-14 14-24Z' fill='%23d7a65b'/%3E%3Cpath d='M32 23c4 5 6 8 6 12a6 6 0 0 1-12 0c0-4 2-7 6-12Z' fill='%23fff3d0'/%3E%3Cpath d='M19 54h26' stroke='%23d7a65b' stroke-width='3' stroke-linecap='round'/%3E%3C/svg%3E">
   <link rel="preload" href="assets/fonts/cinzel-latin.woff2" as="font" type="font/woff2" crossorigin>
@@ -112,6 +112,27 @@
         <path d="M19.8 2.1 18 8.5l-7.4 7.4-2.5-2.5 7.4-7.4 4.3-3.9Z" fill="currentColor"/>
         <path d="m7.2 14.2 2.6 2.6-1.5 1.5-1.1-1.1-1.1 1.1-1.5-1.5 1.1-1.1-1.1-1.1 1.5-1.5 1.1 1.1Z" fill="currentColor" opacity=".65"/>
         <path d="m4.6 19.4 1.6-1.6" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-dagger" viewBox="0 0 24 24">
+        <path d="m4 3.6 6.6 6.6-1.4 1.4L4 6.2V3.6ZM20 3.6l-6.6 6.6 1.4 1.4L20 6.2V3.6Z" fill="currentColor"/>
+        <path d="m9.8 14.2 4.4-4.4M7.4 13.4 4.6 16.2m10.8-2.8 2.8 2.8M6.2 17.8l-1.8 1.8m13.4-1.8 1.8 1.8" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>
+        <path d="m12 12 2.2 2.2-2.2 2.2-2.2-2.2L12 12Z" fill="currentColor" opacity=".6"/>
+      </symbol>
+      <symbol id="i-glaive" viewBox="0 0 24 24">
+        <path d="M4 20 14.2 9.8" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/>
+        <path d="M13.4 9c.7-3.2 2.8-5.3 6-6-.5 3.2-2.6 5.3-5.8 6.1L13.4 9Z" fill="currentColor"/>
+        <path d="m12.6 7.8 2.4 2.4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
+        <path d="M4.2 18.2 6 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-hammer" viewBox="0 0 24 24">
+        <path d="M4.2 19.8 12.8 11.2" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>
+        <path d="m11.4 8.6 4.2-4.2 4.4 4.4-4.2 4.2-4.4-4.4Z" fill="currentColor"/>
+        <path d="m12.6 10 1.9 1.9" fill="none" stroke="#17120c" stroke-width="1" opacity=".45"/>
+        <path d="m3.8 17.8 2 2" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-bat" viewBox="0 0 24 24">
+        <path d="M12 8.4c1.2 0 2 .8 2 2v2.1c1.2-1.8 3.6-2.9 6.6-2.6-.6 1.1-1.6 1.9-1.6 3.3 0 1-.8 1.8-1.8 1.8-.9 0-1.5-.5-2.4-1.2-.4 1.8-1.4 3.1-2.8 3.1s-2.4-1.3-2.8-3.1c-.9.7-1.5 1.2-2.4 1.2-1 0-1.8-.8-1.8-1.8 0-1.4-1-2.2-1.6-3.3 3-.3 5.4.8 6.6 2.6v-2.1c0-1.2.8-2 2-2Z" fill="currentColor"/>
+        <path d="m9.9 10.4-1.3-2.9 2.2 1.2M14.1 10.4l1.3-2.9-2.2 1.2" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>
       </symbol>
       <symbol id="i-archive" viewBox="0 0 24 24">
         <ellipse cx="12" cy="5.4" rx="7.4" ry="3.1" fill="none" stroke="currentColor" stroke-width="1.4"/>
@@ -175,7 +196,7 @@
           <span class="frame-corner corner-tr" aria-hidden="true"></span>
           <span class="frame-corner corner-bl" aria-hidden="true"></span>
           <span class="frame-corner corner-br" aria-hidden="true"></span>
-          <canvas id="gameCanvas" role="img" tabindex="0" aria-label="迷宫游戏画面。使用方向键或 WASD 移动探险者，按 J 或空格挥刃，收集三枚余烬碎片后进入传送门。"></canvas>
+          <canvas id="gameCanvas" role="img" tabindex="0" aria-label="迷宫游戏画面。使用方向键或 WASD 移动探险者，按 J 或空格挥动当前武器，拾取地窟武器，收集三枚余烬碎片后进入传送门。"></canvas>
           <div class="board-topline">
             <span class="board-location">
               <span class="board-depth">DEPTH <b id="boardDepth">I</b></span>
@@ -185,6 +206,7 @@
             <span class="board-vitals" aria-label="快速状态">
               <span class="board-vital"><svg class="icon"><use href="#i-heart"></use></svg><b id="compactHealth">3</b></span>
               <span class="board-vital"><svg class="icon"><use href="#i-shard"></use></svg><b id="compactShards">0</b></span>
+              <span class="board-vital board-vital-weapon"><svg class="icon"><use href="#i-blade"></use></svg><b id="compactWeapon">余烬刃</b></span>
               <span class="board-vital board-vital-score"><b id="compactScore">0</b></span>
             </span>
             <span class="board-state" id="boardState"><span class="live-dot"></span><span id="boardStateText">等待启程</span></span>
@@ -250,12 +272,22 @@
               <div class="shard-pips" id="shardPips" aria-label="已收集 0 / 3 枚碎片"></div>
             </div>
             <div class="vital slain-vital">
-              <span class="micro-label">熄魂</span>
-              <div class="slain-value" aria-label="已熄灭游魂数">
+              <span class="micro-label">斩敌</span>
+              <div class="slain-value" aria-label="已击败怪物数">
                 <svg class="icon"><use href="#i-blade"></use></svg>
                 <strong id="slainValue">0</strong>
               </div>
             </div>
+          </div>
+
+          <div class="weapon-card" id="weaponCard" aria-label="当前武器">
+            <span class="weapon-icon"><svg class="icon"><use id="weaponIconUse" href="#i-blade"></use></svg></span>
+            <div class="weapon-copy">
+              <span class="micro-label">当前武器 · WEAPON</span>
+              <strong id="weaponName">余烬之刃</strong>
+              <span class="weapon-charges" id="weaponCharges">无限耐久</span>
+            </div>
+            <span class="weapon-tag" id="weaponTag">EMBER BLADE</span>
           </div>
 
           <div class="objective-card">
@@ -284,6 +316,9 @@
             <span><i class="legend-dot shard-dot"></i>碎片</span>
             <span><i class="legend-dot exit-dot"></i>传送门</span>
             <span><i class="legend-dot wisp-dot"></i>游魂</span>
+            <span><i class="legend-dot sentry-dot"></i>骨卫</span>
+            <span><i class="legend-dot bat-dot"></i>余烬蝠</span>
+            <span><i class="legend-dot weapon-dot"></i>武器</span>
           </div>
         </section>
 
@@ -306,7 +341,7 @@
   <div class="mobile-controls" id="mobileControls" aria-label="触屏方向键">
     <button type="button" class="dpad-button dpad-up" data-move="up" aria-label="向上移动"><span></span></button>
     <button type="button" class="dpad-button dpad-left" data-move="left" aria-label="向左移动"><span></span></button>
-    <button type="button" class="dpad-center dpad-attack" id="attackButton" aria-label="挥动余烬之刃">
+    <button type="button" class="dpad-center dpad-attack" id="attackButton" aria-label="挥动当前武器">
       <svg class="icon"><use href="#i-blade"></use></svg>
       <span class="dpad-attack-label">挥刃</span>
     </button>
@@ -328,11 +363,13 @@
 
   <div class="sr-only" id="liveRegion" aria-live="polite" aria-atomic="true"></div>
 
+  <script src="js/weapons.js" defer></script>
   <script src="js/maze.js" defer></script>
   <script src="js/entities.js" defer></script>
   <script src="js/progress.js" defer></script>
   <script src="js/api.js" defer></script>
   <script src="js/audio.js" defer></script>
+  <script src="js/renderer.js" defer></script>
   <script src="js/game.js" defer></script>
 </body>
 </html>

```

**js/audio.js** · +122/-16

```diff
--- a/js/audio.js
+++ b/js/audio.js
@@ -313,24 +313,130 @@
       this._tone(190, 0.1, { type: "square", volume: 0.024, endFrequency: 80, when: now });
     }
 
-    blade() {
-      if (!this.ctx) return;
-      const now = this.ctx.currentTime;
-      this._noise(0.16, {
+    blade(weaponId) {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      // Each weapon gets a slightly different swing: quick hiss for daggers,
+      // a broad whoosh for the glaive and a heavy thud for the maul.
+      const profiles = {
+        daggers: { duration: 0.11, frequency: 3400, endFrequency: 1500, volume: 0.02, tone: 980, endTone: 1560 },
+        glaive: { duration: 0.24, frequency: 2100, endFrequency: 620, volume: 0.028, tone: 520, endTone: 880 },
+        maul: { duration: 0.22, frequency: 900, endFrequency: 240, volume: 0.04, tone: 260, endTone: 110 },
+        ember: { duration: 0.16, frequency: 2600, endFrequency: 900, volume: 0.026, tone: 720, endTone: 1240 }
+      };
+      const profile = profiles[weaponId] || profiles.ember;
+      this._noise(profile.duration, {
+        filter: "bandpass",
+        frequency: profile.frequency,
+        endFrequency: profile.endFrequency,
+        q: 1.1,
+        volume: profile.volume,
+        when: now
+      });
+      this._tone(profile.tone, profile.duration + 0.02, {
+        type: "triangle",
+        volume: 0.018,
+        endFrequency: profile.endTone,
+        filterFrequency: 5200,
+        when: now
+      });
+    }
+
+    weaponPickup() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      [392, 587.33, 783.99].forEach((freq, i) => {
+        this._tone(freq, 0.32, {
+          type: "triangle",
+          volume: 0.03 - i * 0.003,
+          when: now + i * 0.055,
+          filterFrequency: 4800
+        });
+      });
+      this._noise(0.22, { filter: "highpass", frequency: 2800, volume: 0.01, when: now + 0.03 });
+    }
+
+    weaponBreak() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.28, {
+        filter: "bandpass",
+        frequency: 2400,
+        endFrequency: 380,
+        q: 0.9,
+        volume: 0.045,
+        when: now
+      });
+      this._tone(330, 0.3, {
+        type: "sawtooth",
+        volume: 0.028,
+        endFrequency: 92,
+        filterFrequency: 900,
+        when: now
+      });
+    }
+
+    sentryAlert() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.24, { filter: "lowpass", frequency: 420, endFrequency: 180, volume: 0.05, when: now });
+      this._tone(116.54, 0.5, {
+        type: "sawtooth",
+        volume: 0.028,
+        endFrequency: 98,
+        filterFrequency: 620,
+        when: now
+      });
+      this._tone(61.74, 0.65, { type: "sine", volume: 0.04, endFrequency: 52, when: now + 0.04 });
+    }
+
+    sentryCrack() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.2, {
+        filter: "bandpass",
+        frequency: 1700,
+        endFrequency: 700,
+        q: 1.3,
+        volume: 0.05,
+        when: now
+      });
+      this._tone(196, 0.22, { type: "square", volume: 0.018, endFrequency: 146, when: now + 0.01 });
+    }
+
+    sentryStrike() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.36, { filter: "lowpass", frequency: 900, endFrequency: 120, volume: 0.095, when: now });
+      this._tone(98, 0.4, { type: "sawtooth", volume: 0.05, endFrequency: 44, filterFrequency: 320, when: now });
+    }
+
+    batAlert() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      [1568, 1975, 1760].forEach((freq, i) => {
+        this._tone(freq, 0.09, {
+          type: "sawtooth",
+          volume: 0.012,
+          endFrequency: freq * 1.18,
+          filterFrequency: 3600,
+          when: now + i * 0.055
+        });
+      });
+    }
+
+    batStrike() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.28, {
         filter: "bandpass",
         frequency: 2600,
-        endFrequency: 900,
-        q: 1.1,
-        volume: 0.026,
-        when: now
-      });
-      this._tone(720, 0.18, {
-        type: "triangle",
-        volume: 0.018,
-        endFrequency: 1240,
-        filterFrequency: 5200,
-        when: now
-      });
+        endFrequency: 700,
+        q: 0.8,
+        volume: 0.055,
+        when: now
+      });
+      this._tone(220, 0.24, { type: "triangle", volume: 0.03, endFrequency: 110, when: now });
     }
 
     wispSlain() {

```

**js/entities.js** · +461/-152

```diff
--- a/js/entities.js
+++ b/js/entities.js
@@ -1,10 +1,11 @@
 /*
- * Dungeon Explorer — ember wisp behaviour.
+ * Dungeon Explorer — monsters, hunting AI and blade resolution.
  * Pure, dependency-free logic shared by the game and the Node test suite.
  *
- * Wisps are turn-based hunters: they only advance when the explorer takes a
- * step, they move at a fraction of the player's pace, and they refuse to
- * enter the torchlit sanctuary tiles generated alongside the maze.
+ * Three monster kinds share one turn-based framework:
+ *   - wisp   (余烬游魂): fast, fragile hunter that respects torch sanctuaries
+ *   - sentry (骸骨守卫): slow 2-HP guard that enrages after its armour cracks
+ *   - bat    (余烬蝠):    quick, erratic flier that dives in a straight line
  */
 (function (root, factory) {
   const api = factory();
@@ -24,6 +25,46 @@
   const BANISH_SECONDS = 6;
   const ATTACK_RANGE = 1;
 
+  /*
+   * Per-kind tuning. Wisp values are the original round-two/three behaviour
+   * and must stay compatible with the existing tests.
+   */
+  const MONSTER_PROFILES = {
+    wisp: {
+      kind: "wisp",
+      name: "余烬游魂",
+      chaseRange: CHASE_RANGE,
+      wakeLock: WAKE_LOCK,
+      banishSeconds: BANISH_SECONDS,
+      speed: 2,
+      maxHp: 1,
+      wanderRadius: 4,
+      idleChance: 0.38
+    },
+    sentry: {
+      kind: "sentry",
+      name: "骸骨守卫",
+      chaseRange: 5,
+      wakeLock: 10,
+      banishSeconds: 4,
+      speed: 3,
+      maxHp: 2,
+      wanderRadius: 3,
+      idleChance: 0.45
+    },
+    bat: {
+      kind: "bat",
+      name: "余烬蝠",
+      chaseRange: 4,
+      wakeLock: 6,
+      banishSeconds: 3,
+      speed: 1,
+      maxHp: 1,
+      wanderRadius: 4,
+      idleChance: 0.28
+    }
+  };
+
   function key(x, y) {
     return x + "," + y;
   }
@@ -45,7 +86,7 @@
 
   /**
    * Same integer line walk used by the renderer's lantern visibility, so a
-   * wisp that "sees" the player through a wall would be a genuine bug.
+   * monster that "sees" the player through a wall would be a genuine bug.
    */
   function lineOfSight(grid, from, to) {
     const dx = to.x - from.x;
@@ -64,7 +105,7 @@
 
   /**
    * Breadth-first path from `start` to `goal`, excluding the start tile.
-   * `blocked` holds tiles the wisp treats as impassable (torch sanctuaries).
+   * `blocked` holds tiles the monster treats as impassable (torch sanctuaries).
    * Returns null when no route exists.
    */
   function findPath(grid, start, goal, blocked) {
@@ -115,9 +156,15 @@
     return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
   }
 
-  function createWisp(home, index, options) {
+  function profileFor(kind) {
+    return MONSTER_PROFILES[kind] || MONSTER_PROFILES.wisp;
+  }
+
+  function createMonster(kind, home, index, options) {
+    const profile = profileFor(kind);
     const opts = options || {};
     return {
+      kind: profile.kind,
       x: home.x,
       y: home.y,
       renderX: home.x,
@@ -127,61 +174,107 @@
       home: { x: home.x, y: home.y },
       index: index,
       phase: (index * 2.399963) % (Math.PI * 2),
-      speed: Math.max(1, Math.floor(opts.speed || 2)),
+      speed: Math.max(1, Math.floor(opts.speed || profile.speed)),
       facing: "down",
       alerted: false,
       lastSeenTick: -1000,
       dormantUntil: 0,
       slain: false,
-      strikes: 0
+      strikes: 0,
+      hp: profile.maxHp,
+      maxHp: profile.maxHp,
+      enraged: false
     };
   }
 
-  function isDormant(wisp, now) {
-    return wisp.dormantUntil > (now || 0);
-  }
-
-  /**
-   * A wisp is a live threat only while it has not been extinguished by the
-   * explorer's blade and is not sleeping off a banishment.
-   */
-  function isActive(wisp, now) {
-    return Boolean(wisp) && !wisp.slain && !isDormant(wisp, now);
-  }
-
-  function wispAt(wisps, x, y, now) {
-    if (!wisps) return null;
-    for (let i = 0; i < wisps.length; i += 1) {
-      const wisp = wisps[i];
-      if (isActive(wisp, now) && wisp.x === x && wisp.y === y) return wisp;
+  function createWisp(home, index, options) {
+    return createMonster("wisp", home, index, options);
+  }
+
+  function createSentry(home, index, options) {
+    return createMonster("sentry", home, index, options);
+  }
+
+  function createBat(home, index, options) {
+    return createMonster("bat", home, index, options);
+  }
+
+  function isDormant(monster, now) {
+    return monster.dormantUntil > (now || 0);
+  }
+
+  /**
+   * A monster is a live threat only while it has not been slain and is not
+   * sleeping off a banishment.
+   */
+  function isActive(monster, now) {
+    return Boolean(monster) && !monster.slain && !isDormant(monster, now);
+  }
+
+  function monsterAt(monsters, x, y, now) {
+    if (!monsters) return null;
+    for (let i = 0; i < monsters.length; i += 1) {
+      const monster = monsters[i];
+      if (isActive(monster, now) && monster.x === x && monster.y === y) return monster;
     }
     return null;
   }
 
-  function banish(wisp, now, seconds) {
-    if (wisp.slain) return wisp;
-    wisp.x = wisp.home.x;
-    wisp.y = wisp.home.y;
-    wisp.renderX = wisp.x;
-    wisp.renderY = wisp.y;
-    wisp.lastX = wisp.x;
-    wisp.lastY = wisp.y;
-    wisp.alerted = false;
-    wisp.dormantUntil = (now || 0) + (seconds === undefined ? BANISH_SECONDS : seconds);
-    return wisp;
-  }
-
-  /**
-   * Permanently ends a wisp for the current floor. Unlike a banishment it does
-   * not return to its lair and will never wake again, so the blade is a real
-   * answer to the dungeon's hunters rather than a temporary reset.
-   */
-  function extinguish(wisp, now) {
-    if (!wisp) return false;
-    wisp.slain = true;
-    wisp.alerted = false;
-    wisp.dormantUntil = Number.POSITIVE_INFINITY;
-    wisp.lastSeenTick = -1000;
+  /**
+   * A free lair tile to retreat to. The home tile is preferred, but if another
+   * monster is standing there we use an adjacent open tile so banishment can
+   * never stack two monsters on one cell.
+   */
+  function freeLairCell(monster, grid, occupied, safe) {
+    // The caller's occupancy set includes the monster's current tile. That is
+    // not an obstacle when it happens to be the monster's own lair.
+    const blocked = function (x, y) {
+      if (x === monster.x && y === monster.y) return false;
+      return occupied.has(key(x, y));
+    };
+    const homeFree =
+      isFloor(grid, monster.home.x, monster.home.y) &&
+      !blocked(monster.home.x, monster.home.y) &&
+      !(safe && safe.has(key(monster.home.x, monster.home.y)));
+    if (homeFree) return { x: monster.home.x, y: monster.home.y };
+    for (let d = 0; d < CARDINALS.length; d += 1) {
+      const nx = monster.home.x + CARDINALS[d][0];
+      const ny = monster.home.y + CARDINALS[d][1];
+      if (!isFloor(grid, nx, ny)) continue;
+      if (blocked(nx, ny)) continue;
+      if (safe && safe.has(key(nx, ny))) continue;
+      return { x: nx, y: ny };
+    }
+    return { x: monster.home.x, y: monster.home.y };
+  }
+
+  function banish(monster, now, seconds, destination) {
+    if (monster.slain) return monster;
+    const target = destination || monster.home;
+    monster.x = target.x;
+    monster.y = target.y;
+    monster.renderX = monster.x;
+    monster.renderY = monster.y;
+    monster.lastX = monster.x;
+    monster.lastY = monster.y;
+    monster.alerted = false;
+    const profile = profileFor(monster.kind);
+    monster.dormantUntil =
+      (now || 0) + (seconds === undefined ? profile.banishSeconds : seconds);
+    return monster;
+  }
+
+  /**
+   * Permanently ends a monster for the current floor. Unlike a banishment it
+   * does not return to its lair and will never wake again.
+   */
+  function extinguish(monster, now) {
+    if (!monster) return false;
+    monster.slain = true;
+    monster.hp = 0;
+    monster.alerted = false;
+    monster.dormantUntil = Number.POSITIVE_INFINITY;
+    monster.lastSeenTick = -1000;
     return true;
   }
 
@@ -208,157 +301,373 @@
   }
 
   /**
-   * Resolve one blade swing. Walls and empty floor are misses; an awake wisp
-   * standing on the target tile is extinguished. Returns a small result object
-   * so the renderer and UI can react without duplicating rules.
-   */
-  function resolveAttack(wisps, context) {
+   * Apply one blade hit to a monster.
+   *   - wisps and bats are fragile: one hit slays them
+   *   - sentries absorb `power` points of armour and enrage if they survive
+   */
+  function applyHit(monster, power, now) {
+    const kind = monster.kind || "wisp";
+    if (kind === "sentry") {
+      const current = monster.hp === undefined ? 1 : monster.hp;
+      monster.hp = Math.max(0, current - power);
+      if (monster.hp <= 0) {
+        extinguish(monster, now || 0);
+        return { kind: kind, killed: true };
+      }
+      monster.enraged = true;
+      monster.alerted = true;
+      monster.speed = Math.min(monster.speed, 2);
+      return { kind: kind, killed: false };
+    }
+    extinguish(monster, now || 0);
+    return { kind: kind, killed: true };
+  }
+
+  function hitResult(monster, cell, power, now) {
+    const applied = applyHit(monster, power, now);
+    return {
+      hit: true,
+      reason: applied.kind,
+      kind: applied.kind,
+      target: cell,
+      wisp: monster,
+      monster: monster,
+      killed: applied.killed,
+      damage: power
+    };
+  }
+
+  /**
+   * Resolve one blade swing. Without `context.cells` it checks the single tile
+   * in front of the explorer (original behaviour). With `context.cells` it
+   * evaluates every tile of a weapon's attack shape and returns `hits` for all
+   * struck monsters. `context.power` defaults to 1.
+   */
+  function resolveAttack(monsters, context) {
     const ctx = context || {};
-    const target = attackTarget(ctx.player);
-    if (!isFloor(ctx.grid, target.x, target.y)) {
-      return { hit: false, reason: "wall", target: target, wisp: null };
-    }
-    const wisp = wispAt(wisps, target.x, target.y, ctx.now || 0);
-    if (!wisp) {
-      return { hit: false, reason: "empty", target: target, wisp: null };
-    }
-    extinguish(wisp, ctx.now || 0);
-    return { hit: true, reason: "wisp", target: target, wisp: wisp };
-  }
-
-  function wanderStep(wisp, grid, safe, context) {
+    const list = monsters || [];
+    const now = ctx.now || 0;
+    const power = Math.max(1, Math.floor(ctx.power || 1));
+    const rawTarget = attackTarget(ctx.player);
+
+    if (!Array.isArray(ctx.cells)) {
+      if (!isFloor(ctx.grid, rawTarget.x, rawTarget.y)) {
+        return { hit: false, reason: "wall", target: rawTarget, wisp: null, monster: null, kind: null, killed: false };
+      }
+      const target = monsterAt(list, rawTarget.x, rawTarget.y, now);
+      if (!target) {
+        return { hit: false, reason: "empty", target: rawTarget, wisp: null, monster: null, kind: null, killed: false };
+      }
+      const result = hitResult(target, rawTarget, power, now);
+      result.hits = [result];
+      return result;
+    }
+
+    const hits = [];
+    const results = [];
+    ctx.cells.forEach(function (cell) {
+      if (!isFloor(ctx.grid, cell.x, cell.y)) {
+        results.push({
+          hit: false,
+          reason: "wall",
+          kind: null,
+          target: cell,
+          wisp: null,
+          monster: null,
+          killed: false
+        });
+        return;
+      }
+      const target = monsterAt(list, cell.x, cell.y, now);
+      if (!target) {
+        results.push({
+          hit: false,
+          reason: "empty",
+          kind: null,
+          target: cell,
+          wisp: null,
+          monster: null,
+          killed: false
+        });
+        return;
+      }
+      const result = hitResult(target, cell, power, now);
+      hits.push(result);
+      results.push(result);
+    });
+
+    if (hits.length) {
+      return {
+        hit: true,
+        reason: hits[0].reason,
+        kind: hits[0].kind,
+        target: hits[0].target,
+        wisp: hits[0].wisp,
+        monster: hits[0].monster,
+        killed: hits.some(function (item) {
+          return item.killed;
+        }),
+        hits: hits,
+        results: results
+      };
+    }
+    const reason = !ctx.cells.length && !isFloor(ctx.grid, rawTarget.x, rawTarget.y) ? "wall" : "empty";
+    return {
+      hit: false,
+      reason: reason,
+      kind: null,
+      target: rawTarget,
+      wisp: null,
+      monster: null,
+      killed: false,
+      hits: [],
+      results: results
+    };
+  }
+
+  /**
+   * Deterministic wandering around a lair. Wisp parameters reproduce the
+   * original pseudo-random sequence exactly.
+   */
+  function wanderStep(monster, grid, safe, context, profile) {
+    const radius = profile.wanderRadius;
     const options = [];
     for (let d = 0; d < CARDINALS.length; d += 1) {
-      const nx = wisp.x + CARDINALS[d][0];
-      const ny = wisp.y + CARDINALS[d][1];
+      const nx = monster.x + CARDINALS[d][0];
+      const ny = monster.y + CARDINALS[d][1];
       if (!isFloor(grid, nx, ny)) continue;
       if (safe && safe.has(key(nx, ny))) continue;
-      if (distance({ x: nx, y: ny }, wisp.home) > 4) continue;
-      if (nx === wisp.lastX && ny === wisp.lastY) continue;
+      if (distance({ x: nx, y: ny }, monster.home) > radius) continue;
+      if (nx === monster.lastX && ny === monster.lastY) continue;
       options.push({ x: nx, y: ny });
     }
     // Cornered by its own trail: allow a step back rather than freezing.
     if (!options.length) {
       for (let d = 0; d < CARDINALS.length; d += 1) {
-        const nx = wisp.x + CARDINALS[d][0];
-        const ny = wisp.y + CARDINALS[d][1];
+        const nx = monster.x + CARDINALS[d][0];
+        const ny = monster.y + CARDINALS[d][1];
         if (!isFloor(grid, nx, ny)) continue;
         if (safe && safe.has(key(nx, ny))) continue;
-        if (distance({ x: nx, y: ny }, wisp.home) > 4) continue;
+        if (distance({ x: nx, y: ny }, monster.home) > radius) continue;
         options.push({ x: nx, y: ny });
       }
     }
     if (!options.length) return null;
-    if (pseudo(wisp.index, context.tick, wisp.x * 31 + wisp.y * 17) < 0.38) return null;
+    if (pseudo(monster.index, context.tick, monster.x * 31 + monster.y * 17) < profile.idleChance) {
+      return null;
+    }
     const pick = Math.floor(
-      pseudo(wisp.index + 11, context.tick, wisp.y * 13 + wisp.x * 7) * options.length
+      pseudo(monster.index + 11, context.tick, monster.y * 13 + monster.x * 7) * options.length
     );
     return options[Math.min(options.length - 1, pick)];
   }
 
   /**
-   * Advance every awake wisp by one decision. `context`:
-   *   grid, player, tick, now, safe (Set of keys), invulnerable
-   * Returns events: { type: "alert" | "move" | "strike" }.
-   */
-  function stepWisps(wisps, context) {
-    const events = [];
-    if (!wisps || !wisps.length || !context || !context.grid) return events;
+   * Shared movement resolution: strikes the lantern, respects sanctuaries and
+   * never lets two active monsters occupy the same tile.
+   */
+  function moveMonster(monster, next, context, profile, events, occupied) {
     const grid = context.grid;
     const player = context.player;
+    const safe = context.safe || null;
+    const now = context.now || 0;
+    const kind = monster.kind || "wisp";
+    if (!next) return;
+
+    if (next.x === player.x && next.y === player.y) {
+      // The lantern's brief grace after a hit keeps the same monster from
+      // draining two hearts on consecutive steps.
+      if (context.invulnerable) return;
+      const from = { x: monster.x, y: monster.y };
+      const retreat = freeLairCell(monster, grid, occupied, safe);
+      monster.strikes += 1;
+      banish(monster, now, profile.banishSeconds, retreat);
+      occupied.delete(key(from.x, from.y));
+      occupied.add(key(monster.x, monster.y));
+      events.push({ type: "strike", wisp: monster, kind: kind, from: from });
+      return;
+    }
+
+    const nextKey = key(next.x, next.y);
+    if (safe && safe.has(nextKey)) return;
+    if (occupied.has(nextKey)) return;
+
+    const from = { x: monster.x, y: monster.y };
+    occupied.delete(key(monster.x, monster.y));
+    occupied.add(nextKey);
+    monster.lastX = monster.x;
+    monster.lastY = monster.y;
+    monster.x = next.x;
+    monster.y = next.y;
+    monster.facing =
+      next.x > from.x
+        ? "right"
+        : next.x < from.x
+          ? "left"
+          : next.y > from.y
+            ? "down"
+            : "up";
+    events.push({ type: "move", wisp: monster, kind: kind, from: from, to: { x: next.x, y: next.y } });
+  }
+
+  /** Wisp and sentry share the same sight/BFS hunter behaviour. */
+  function stepHunter(monster, context, profile, events, occupied) {
+    const grid = context.grid;
+    const player = context.player;
+    const tick = context.tick || 0;
+    const safe = context.safe || null;
+    const kind = monster.kind || "wisp";
+    const playerSafe = Boolean(safe && safe.has(key(player.x, player.y)));
+    const playerDistance = distance(monster, player);
+    const chaseRange = profile.chaseRange + (monster.enraged ? 1 : 0);
+    const sees =
+      !playerSafe &&
+      playerDistance <= chaseRange &&
+      lineOfSight(grid, monster, player);
+
+    if (sees) {
+      if (!monster.alerted) {
+        monster.alerted = true;
+        events.push({ type: "alert", wisp: monster, kind: kind });
+      }
+      monster.lastSeenTick = tick;
+    } else if (monster.alerted && tick - monster.lastSeenTick > profile.wakeLock) {
+      monster.alerted = false;
+    }
+
+    let next = null;
+    if (sees) {
+      const path = findPath(grid, monster, player, safe);
+      if (path && path.length) next = path[0];
+    } else if (distance(monster, monster.home) > 3) {
+      const homePath = findPath(grid, monster, monster.home, safe);
+      if (homePath && homePath.length) next = homePath[0];
+    } else {
+      next = wanderStep(monster, grid, safe, context, profile);
+    }
+    moveMonster(monster, next, context, profile, events, occupied);
+  }
+
+  /**
+   * Bats are fast and twitchy: when the lantern is in sight they dive along
+   * the clearest straight approach, otherwise they flutter around their lair.
+   */
+  function stepBat(monster, context, profile, events, occupied) {
+    const grid = context.grid;
+    const player = context.player;
+    const tick = context.tick || 0;
+    const safe = context.safe || null;
+    const playerSafe = Boolean(safe && safe.has(key(player.x, player.y)));
+    const playerDistance = distance(monster, player);
+    const sees =
+      !playerSafe &&
+      playerDistance <= profile.chaseRange &&
+      lineOfSight(grid, monster, player);
+
+    if (sees) {
+      if (!monster.alerted) {
+        monster.alerted = true;
+        events.push({ type: "alert", wisp: monster, kind: "bat" });
+      }
+      monster.lastSeenTick = tick;
+    } else if (monster.alerted && tick - monster.lastSeenTick > profile.wakeLock) {
+      monster.alerted = false;
+    }
+
+    let next = null;
+    if (sees) {
+      const dx = player.x - monster.x;
+      const dy = player.y - monster.y;
+      const direct = [];
+      if (Math.abs(dx) >= Math.abs(dy)) {
+        if (dx !== 0) direct.push({ x: monster.x + Math.sign(dx), y: monster.y });
+        if (dy !== 0) direct.push({ x: monster.x, y: monster.y + Math.sign(dy) });
+      } else {
+        if (dy !== 0) direct.push({ x: monster.x, y: monster.y + Math.sign(dy) });
+        if (dx !== 0) direct.push({ x: monster.x + Math.sign(dx), y: monster.y });
+      }
+      for (let i = 0; i < direct.length; i += 1) {
+        const cell = direct[i];
+        const blocked =
+          !isFloor(grid, cell.x, cell.y) ||
+          Boolean(safe && safe.has(key(cell.x, cell.y))) ||
+          occupied.has(key(cell.x, cell.y));
+        if (!blocked) {
+          next = cell;
+          break;
+        }
+      }
+      if (!next) {
+        const path = findPath(grid, monster, player, safe);
+        if (path && path.length) next = path[0];
+      }
+    } else if (distance(monster, monster.home) > profile.wanderRadius) {
+      const homePath = findPath(grid, monster, monster.home, safe);
+      if (homePath && homePath.length) next = homePath[0];
+    } else {
+      next = wanderStep(monster, grid, safe, context, profile);
+    }
+    moveMonster(monster, next, context, profile, events, occupied);
+  }
+
+  /**
+   * Advance every awake monster by one decision. `context`:
+   *   grid, player, tick, now, safe (Set of keys), invulnerable
+   * Returns events: { type: "alert" | "move" | "strike", wisp, kind }.
+   */
+  function stepMonsters(monsters, context) {
+    const events = [];
+    if (!monsters || !monsters.length || !context || !context.grid) return events;
     const now = context.now || 0;
     const tick = context.tick || 0;
-    const safe = context.safe || null;
     const occupied = new Set();
 
-    wisps.forEach(function (wisp) {
-      if (!isDormant(wisp, now)) occupied.add(key(wisp.x, wisp.y));
+    monsters.forEach(function (monster) {
+      if (isActive(monster, now)) occupied.add(key(monster.x, monster.y));
     });
 
-    wisps.forEach(function (wisp) {
-      if (wisp.slain || isDormant(wisp, now)) return;
-      if (tick % wisp.speed !== 0) return;
-
-      const playerSafe = Boolean(safe && safe.has(key(player.x, player.y)));
-      const playerDistance = distance(wisp, player);
-      const sees =
-        !playerSafe &&
-        playerDistance <= CHASE_RANGE &&
-        lineOfSight(grid, wisp, player);
-
-      if (sees) {
-        if (!wisp.alerted) {
-          wisp.alerted = true;
-          events.push({ type: "alert", wisp: wisp });
-        }
-        wisp.lastSeenTick = tick;
-      } else if (wisp.alerted && tick - wisp.lastSeenTick > WAKE_LOCK) {
-        wisp.alerted = false;
-      }
-
-      let next = null;
-      if (sees) {
-        const path = findPath(grid, wisp, player, safe);
-        if (path && path.length) next = path[0];
-      } else if (distance(wisp, wisp.home) > 3) {
-        const homePath = findPath(grid, wisp, wisp.home, safe);
-        if (homePath && homePath.length) next = homePath[0];
+    monsters.forEach(function (monster) {
+      if (!isActive(monster, now)) return;
+      if (tick % monster.speed !== 0) return;
+      const kind = monster.kind || "wisp";
+      const profile = profileFor(kind);
+      if (kind === "bat") {
+        stepBat(monster, context, profile, events, occupied);
       } else {
-        next = wanderStep(wisp, grid, safe, context);
-      }
-
-      if (!next) return;
-
-      if (next.x === player.x && next.y === player.y) {
-        // The lantern's brief grace after a hit keeps the same wisp from
-        // draining two hearts on consecutive steps.
-        if (context.invulnerable) return;
-        const from = { x: wisp.x, y: wisp.y };
-        wisp.strikes += 1;
-        banish(wisp, now, BANISH_SECONDS);
-        events.push({ type: "strike", wisp: wisp, from: from });
-        return;
-      }
-
-      const nextKey = key(next.x, next.y);
-      if (safe && safe.has(nextKey)) return;
-      if (occupied.has(nextKey)) return;
-
-      const from = { x: wisp.x, y: wisp.y };
-      occupied.delete(key(wisp.x, wisp.y));
-      occupied.add(nextKey);
-      wisp.lastX = wisp.x;
-      wisp.lastY = wisp.y;
-      wisp.x = next.x;
-      wisp.y = next.y;
-      wisp.facing =
-        next.x > from.x
-          ? "right"
-          : next.x < from.x
-            ? "left"
-            : next.y > from.y
-              ? "down"
-              : "up";
-      events.push({ type: "move", wisp: wisp, from: from, to: { x: next.x, y: next.y } });
+        stepHunter(monster, context, profile, events, occupied);
+      }
     });
 
     return events;
+  }
+
+  /** Backwards-compatible wrapper used by the original wisp tests. */
+  function stepWisps(wisps, context) {
+    return stepMonsters(wisps, context);
   }
 
   return {
     CHASE_RANGE: CHASE_RANGE,
     BANISH_SECONDS: BANISH_SECONDS,
     ATTACK_RANGE: ATTACK_RANGE,
+    MONSTER_PROFILES: MONSTER_PROFILES,
+    createMonster: createMonster,
     createWisp: createWisp,
+    createSentry: createSentry,
+    createBat: createBat,
+    stepMonsters: stepMonsters,
     stepWisps: stepWisps,
     findPath: findPath,
     lineOfSight: lineOfSight,
     isFloor: isFloor,
     isDormant: isDormant,
     isActive: isActive,
-    wispAt: wispAt,
+    monsterAt: monsterAt,
+    wispAt: monsterAt,
+    freeLairCell: freeLairCell,
     banish: banish,
     extinguish: extinguish,
+    applyHit: applyHit,
     attackTarget: attackTarget,
     resolveAttack: resolveAttack,
     distance: distance,

```

**js/game.js** · +643/-1802

```diff
--- a/js/game.js
+++ b/js/game.js
@@ -1,6 +1,8 @@
 /*
- * Dungeon Explorer — game loop, interaction, canvas renderer and UI.
- * Classic script so the game can also be opened directly from disk.
+ * Dungeon Explorer — game loop, state, input, HUD, overlays and archive sync.
+ * Canvas painting lives in js/renderer.js; pure rules live in js/weapons.js,
+ * js/entities.js, js/maze.js and js/progress.js. Classic script so the game can
+ * also be opened directly from disk without a build step.
  */
 (function () {
   "use strict";
@@ -8,6 +10,8 @@
   const mazeApi = window.DungeonMaze;
   const entitiesApi = window.DungeonEntities;
   const progressApi = window.DungeonProgress;
+  const weaponsApi = window.DungeonWeapons || null;
+  const rendererApi = window.DungeonRenderer || null;
   const apiClient = window.DungeonApi
     ? window.DungeonApi.createClient({ baseUrl: "", timeout: 6500 })
     : null;
@@ -16,13 +20,11 @@
     console.error("Dungeon Explorer could not start: maze module or canvas missing.");
     return;
   }
-  if (!entitiesApi || !progressApi) {
-    console.warn("Dungeon Explorer: optional wisp or records module missing; running without it.");
-  }
-
-  const ctx = board.getContext("2d");
+  if (!entitiesApi || !progressApi || !weaponsApi || !rendererApi) {
+    console.warn("Dungeon Explorer: an optional rules or renderer module is missing; running in fallback mode.");
+  }
+
   const minimap = document.getElementById("minimapCanvas");
-  const mctx = minimap ? minimap.getContext("2d") : null;
 
   const $ = function (id) {
     return document.getElementById(id);
@@ -38,6 +40,7 @@
     compactHealth: $("compactHealth"),
     compactShards: $("compactShards"),
     compactScore: $("compactScore"),
+    compactWeapon: $("compactWeapon"),
     levelBanner: $("levelBanner"),
     levelBannerTitle: $("levelBannerTitle"),
     toast: $("toast"),
@@ -55,6 +58,11 @@
     timeValue: $("timeValue"),
     shardPips: $("shardPips"),
     slainValue: $("slainValue"),
+    weaponCard: $("weaponCard"),
+    weaponIconUse: $("weaponIconUse"),
+    weaponName: $("weaponName"),
+    weaponCharges: $("weaponCharges"),
+    weaponTag: $("weaponTag"),
     attackButton: $("attackButton"),
     archiveStatus: $("archiveStatus"),
     archiveStatusText: $("archiveStatusText"),
@@ -76,10 +84,40 @@
   const BEST_KEY = "dungeon-explorer:best";
   const RECORDS_KEY = "dungeon-explorer:records";
   const PROFILE_KEY = "dungeon-explorer:profile";
-  const ATTACK_COOLDOWN = 0.5;
   const ATTACK_ANIM = 0.28;
+  const MAX_HEALTH = 3;
+  const TOTAL_FLOORS = 3;
+  const TURN_CADENCE = 0.118;
+  const MOVE_REPEAT_DELAY = 0.235;
+  const WISP_GRACE_SECONDS = 1.5;
   const REDUCED_MOTION = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
   const MOBILE_QUERY = window.matchMedia ? window.matchMedia("(max-width: 820px)") : { matches: false };
+
+  // All scoring lives in one table so balance changes stay in one place.
+  const SCORING = {
+    shard: function (floor) {
+      return 200 + floor * 75;
+    },
+    gold: function (floor) {
+      return 25 + (floor - 1) * 10;
+    },
+    potionWhenFull: 75,
+    weaponPickup: 60,
+    floorClear: function (floor, health) {
+      return 500 + floor * 150 + health * 100;
+    },
+    wispSlain: function (floor) {
+      return 150 + floor * 50;
+    },
+    sentrySlain: function (floor) {
+      return 240 + floor * 60;
+    },
+    batSlain: function (floor) {
+      return 120 + floor * 40;
+    },
+    trapDisarm: 30,
+    trapHitPenalty: 50
+  };
 
   const DIRECTIONS = {
     up: { x: 0, y: -1 },
@@ -104,6 +142,8 @@
         potion: noop,
         trap: noop,
         blade: noop,
+        weaponPickup: noop,
+        weaponBreak: noop,
         wispSlain: noop,
         portal: noop,
         floorClear: noop,
@@ -113,6 +153,11 @@
         wispAlert: noop,
         wispStrike: noop,
         wispBanish: noop,
+        sentryAlert: noop,
+        sentryCrack: noop,
+        sentryStrike: noop,
+        batAlert: noop,
+        batStrike: noop,
         achievement: noop
       };
 
@@ -128,13 +173,20 @@
     exploredPercent: 0,
     special: new Set(),
     player: { x: 1, y: 1, renderX: 1, renderY: 1, facing: "down", walk: 0, bump: 0 },
+    weapon: weaponsApi ? weaponsApi.createWeaponState() : { id: "ember", charges: null, maxCharges: null },
     wisps: [],
+    sentries: [],
+    bats: [],
     safeCells: new Set(),
+    // Legacy `wisp*` names now track every monster kind; keeping them preserves
+    // debug snapshots and save-facing behaviour from earlier rounds.
     wispGraceUntil: 0,
     wispThreat: false,
     wispTipShown: false,
+    sentryTipShown: false,
+    batTipShown: false,
     lastWispSound: -10,
-    health: 3,
+    health: MAX_HEALTH,
     score: 0,
     shards: 0,
     totalShards: 0,
@@ -142,6 +194,9 @@
     damageTaken: 0,
     wispHits: 0,
     wispsSlain: 0,
+    sentriesSlain: 0,
+    batsSlain: 0,
+    weaponsPicked: 0,
     attacks: 0,
     trapsTriggered: 0,
     floorsCleared: 0,
@@ -155,6 +210,8 @@
     attackAnim: 0,
     attackDir: "down",
     attackTarget: { x: 0, y: 0 },
+    attackCells: [],
+    attackWeapon: "ember",
     attackReadyAt: 0,
     attackCooldownTimer: 0,
     attackTipShown: false,
@@ -203,8 +260,30 @@
 
   const mapView = { w: 0, h: 0, dpr: 1, ready: false };
 
-  let lightCanvas = document.createElement("canvas");
-  let lightCtx = lightCanvas.getContext("2d");
+  const renderer = rendererApi
+    ? rendererApi.createRenderer({
+        canvas: board,
+        ctx: board.getContext("2d"),
+        minimap: minimap,
+        mctx: minimap ? minimap.getContext("2d") : null,
+        getState: function () {
+          return state;
+        },
+        getView: function () {
+          return view;
+        },
+        getMapView: function () {
+          return mapView;
+        },
+        entitiesApi: entitiesApi,
+        weaponsApi: weaponsApi,
+        clamp: clamp,
+        hash2: hash2,
+        cellKey: cellKey,
+        attackAnim: ATTACK_ANIM
+      })
+    : null;
+
   let records = loadRecords();
   let best = Math.max(records.bestScore, readBest());
   let playerProfile = loadProfile();
@@ -704,6 +783,14 @@
     return svg;
   }
 
+  function setIconUse(use, symbol) {
+    if (!use) return;
+    use.setAttribute("href", "#i-" + symbol);
+    if (use.setAttributeNS) {
+      use.setAttributeNS("http://www.w3.org/1999/xlink", "xlink:href", "#i-" + symbol);
+    }
+  }
+
   function announce(message) {
     if (ui.liveRegion) ui.liveRegion.textContent = message;
   }
@@ -796,10 +883,23 @@
     layout.traps.forEach(function (item) {
       state.special.add(cellKey(item.x, item.y));
     });
+    (layout.weapons || []).forEach(function (item) {
+      state.special.add(cellKey(item.x, item.y));
+    });
 
     state.wisps = entitiesApi
       ? (layout.wisps || []).map(function (home, index) {
           return entitiesApi.createWisp(home, index, { speed: layout.wispSpeed || 2 });
+        })
+      : [];
+    state.sentries = entitiesApi
+      ? (layout.sentries || []).map(function (home, index) {
+          return entitiesApi.createSentry(home, index);
+        })
+      : [];
+    state.bats = entitiesApi
+      ? (layout.bats || []).map(function (home, index) {
+          return entitiesApi.createBat(home, index);
         })
       : [];
     state.safeCells = new Set(
@@ -832,11 +932,11 @@
     state.mapDirty = true;
     computeLayout();
     updateHUD(true);
-    drawMinimap(state.clock);
+    if (renderer) renderer.drawMinimap(state.clock);
   }
 
   function resetRunStats() {
-    state.health = 3;
+    state.health = MAX_HEALTH;
     state.score = 0;
     state.shards = 0;
     state.totalShards = 0;
@@ -844,6 +944,10 @@
     state.damageTaken = 0;
     state.wispHits = 0;
     state.wispsSlain = 0;
+    state.sentriesSlain = 0;
+    state.batsSlain = 0;
+    state.weaponsPicked = 0;
+    state.weapon = weaponsApi ? weaponsApi.createWeaponState() : { id: "ember", charges: null, maxCharges: null };
     state.attacks = 0;
     state.trapsTriggered = 0;
     state.floorsCleared = 0;
@@ -856,6 +960,8 @@
     state.shake = 0;
     state.flash = 0;
     state.attackAnim = 0;
+    state.attackCells = [];
+    state.attackWeapon = "ember";
     state.attackReadyAt = 0;
     state.attackTipShown = false;
     state.endShown = false;
@@ -870,6 +976,8 @@
     state.endSyncTone = "";
     state.wispThreat = false;
     state.wispTipShown = false;
+    state.sentryTipShown = false;
+    state.batTipShown = false;
     state.log = [];
     state.held.clear();
     state.lastDir = null;
@@ -923,15 +1031,15 @@
     updateControls();
     state.lastMapDraw = 0;
     state.lastHudTick = 0;
-    showToast("WASD / 方向键移动 · 收集三枚余烬碎片", 4100);
-    announce("远征开始。第 I 层，灰烬前厅。收集三枚余烬碎片。");
+    showToast("WASD / 方向键移动 · 收集碎片并拾取地窟武器", 4300);
+    announce("远征开始。第 I 层，灰烬前厅。收集三枚余烬碎片，留意地窟深处的武器。");
     audio.portal();
     state.nextMoveAt = performance.now() / 1000;
     ensureProfile(false).catch(noop);
   }
 
   function enterFloor(floorNumber) {
-    const healed = state.health < 3;
+    const healed = state.health < MAX_HEALTH;
     if (healed) state.health += 1;
     state.phase = "playing";
     state.preview = false;
@@ -959,6 +1067,9 @@
       damage: state.damageTaken,
       wispHits: state.wispHits,
       wispsSlain: state.wispsSlain,
+      sentriesSlain: state.sentriesSlain,
+      batsSlain: state.batsSlain,
+      weaponsPicked: state.weaponsPicked,
       attacks: state.attacks,
       traps: state.trapsTriggered,
       explored: state.maxExplored,
@@ -1046,110 +1157,212 @@
   /* Game events                                                        */
   /* ------------------------------------------------------------------ */
 
-  function resolveCell(x, y) {
+  const MONSTER_META = {
+    wisp: {
+      name: "余烬游魂",
+      short: "游魂",
+      verb: "熄灭",
+      palette: ["#8fe3d0", "#ffe1a8", "#f2b55c", "#e9dfcc"],
+      strikePalette: ["#8fe3d0", "#6b8f9c", "#f3d192"],
+      moteColors: ["#8fe3d0", "#6b8f9c"],
+      collision: "撞入余烬游魂 · 生命 -1",
+      strike: "余烬游魂抽走 1 点生命",
+      toast: "余烬游魂 · 生命 -1",
+      alertLog: "余烬游魂注意到了你"
+    },
+    sentry: {
+      name: "骸骨守卫",
+      short: "骨卫",
+      verb: "击碎",
+      palette: ["#ffe0b0", "#d8c7a2", "#b06a4c", "#f2b55c"],
+      strikePalette: ["#e8dcc2", "#b08a5c", "#d56b53"],
+      moteColors: ["#d8c7a2", "#b08a5c"],
+      collision: "撞入骸骨守卫 · 生命 -1",
+      strike: "骸骨守卫挥剑劈中了你",
+      toast: "骸骨守卫 · 生命 -1",
+      alertLog: "骸骨守卫苏醒了"
+    },
+    bat: {
+      name: "余烬蝠",
+      short: "余烬蝠",
+      verb: "击落",
+      palette: ["#ffd0a8", "#ff9b6b", "#8b5a45", "#ffe1a8"],
+      strikePalette: ["#ffb07a", "#c77b56", "#f3d192"],
+      moteColors: ["#ffb07a", "#8b5a45"],
+      collision: "撞入余烬蝠 · 生命 -1",
+      strike: "余烬蝠扑过来夺走 1 点生命",
+      toast: "余烬蝠 · 生命 -1",
+      alertLog: "余烬蝠俯冲而来"
+    }
+  };
+
+  function allMonsters() {
+    return [].concat(state.wisps || [], state.sentries || [], state.bats || []);
+  }
+
+  function monsterMeta(monster) {
+    return MONSTER_META[(monster && monster.kind) || "wisp"] || MONSTER_META.wisp;
+  }
+
+  function banishToLair(monster) {
+    if (!entitiesApi || !monster) return;
+    const occupied = new Set();
+    allMonsters().forEach(function (other) {
+      if (other === monster) return;
+      if (entitiesApi.isActive(other, state.elapsed)) occupied.add(cellKey(other.x, other.y));
+    });
+    const retreat = entitiesApi.freeLairCell(monster, state.maze.grid, occupied, state.safeCells);
+    entitiesApi.banish(monster, state.elapsed, undefined, retreat);
+  }
+
+  /* ---- Cell pickups and hazards ---- */
+
+  function collectGoldAt(x, y) {
+    let picked = false;
+    state.maze.gold.forEach(function (item) {
+      if (item.collected || item.x !== x || item.y !== y) return;
+      item.collected = true;
+      state.goldCollected += 1;
+      state.score += SCORING.gold(state.floor);
+      audio.gold();
+      spawnBurst(x, y, ["#f3cf84", "#d9a250", "#fff1c1"], 7, 0.8);
+      picked = true;
+    });
+    return picked;
+  }
+
+  function collectPotionAt(x, y) {
+    let picked = false;
+    state.maze.potions.forEach(function (item) {
+      if (item.collected || item.x !== x || item.y !== y) return;
+      item.collected = true;
+      picked = true;
+      if (state.health < MAX_HEALTH) {
+        state.health += 1;
+        showToast("饮下余烬药剂 · 生命 +1", 1900);
+        addLog("饮下余烬药剂 · 生命 +1", "teal");
+        announce("饮下药剂，生命恢复一点。");
+      } else {
+        state.score += SCORING.potionWhenFull;
+        showToast("生命已满 · 药剂化为 " + SCORING.potionWhenFull + " 分", 1900);
+        addLog("药剂化为余烬 · +" + SCORING.potionWhenFull + " 分", "teal");
+      }
+      audio.potion();
+      spawnBurst(x, y, ["#78d8bb", "#d9f5df", "#4aa38f"], 13, 1.1);
+    });
+    return picked;
+  }
+
+  function collectShardAt(x, y) {
     const layout = state.maze;
-    let dirtyHud = false;
-    let pickedShard = false;
-
-    layout.gold.forEach(function (item) {
-      if (!item.collected && item.x === x && item.y === y) {
-        item.collected = true;
-        state.goldCollected += 1;
-        state.score += 25 + (state.floor - 1) * 10;
-        audio.gold();
-        spawnBurst(x, y, ["#f3cf84", "#d9a250", "#fff1c1"], 7, 0.8);
-        updateHUD();
-        dirtyHud = true;
-      }
-    });
-
-    layout.potions.forEach(function (item) {
-      if (!item.collected && item.x === x && item.y === y) {
-        item.collected = true;
-        if (state.health < 3) {
-          state.health += 1;
-          showToast("饮下余烬药剂 · 生命 +1", 1900);
-          addLog("饮下余烬药剂 · 生命 +1", "teal");
-          announce("饮下药剂，生命恢复一点。");
-        } else {
-          state.score += 75;
-          showToast("生命已满 · 药剂化为 75 分", 1900);
-          addLog("药剂化为余烬 · +75 分", "teal");
-        }
-        audio.potion();
-        spawnBurst(x, y, ["#78d8bb", "#d9f5df", "#4aa38f"], 13, 1.1);
-        updateHUD();
-        dirtyHud = true;
-      }
-    });
-
+    let picked = false;
     layout.shards.forEach(function (item) {
-      if (!item.collected && item.x === x && item.y === y) {
-        item.collected = true;
-        pickedShard = true;
-        state.shards += 1;
-        state.totalShards += 1;
-        state.score += 200 + state.floor * 75;
-        state.exitOpen = state.shards >= layout.shards.length;
-        audio.shard();
-        spawnBurst(x, y, ["#ffe4a1", "#f2b55c", "#fff8da", "#c98337"], 22, 1.35);
-        addLog("拾得余烬碎片（" + state.shards + " / " + layout.shards.length + "）", "shard");
-        if (state.exitOpen) {
-          showToast("三枚碎片共鸣 · 传送门已经开启", 3300, "shard");
-          addLog("碎片共鸣 · 传送门已开启", "teal");
-          audio.shardsComplete();
-          announce("三枚余烬碎片集齐，传送门已经开启。");
-        } else {
-          showToast("余烬碎片 · " + state.shards + " / " + layout.shards.length, 1900, "shard");
-          announce("拾得余烬碎片，已收集 " + state.shards + " 枚，共 3 枚。");
-        }
-        updateHUD();
-      }
-    });
-
-    layout.traps.forEach(function (trap) {
-      if (!trap.spent && trap.x === x && trap.y === y) {
-        trap.spent = true;
-        state.health = Math.max(0, state.health - 1);
-        state.damageTaken += 1;
-        state.trapsTriggered += 1;
-        state.score = Math.max(0, state.score - 50);
-        state.shake = 13;
-        state.flash = 1;
-        audio.trap();
-        spawnBurst(x, y, ["#d56b53", "#f0a078", "#7b3025"], 17, 1.5);
-        addLog("触发尖刺陷阱 · 生命 -1", "danger");
-        if (state.health <= 0) {
-          showToast("生命耗尽 · 提灯正在熄灭", 2600, "warning");
-          updateHUD();
-          checkAchievements();
-          die();
-          return;
-        }
-        showToast("尖刺陷阱 · 生命 -1", 1900, "warning");
-        announce("触发陷阱，剩余生命 " + state.health + " 点。");
+      if (item.collected || item.x !== x || item.y !== y) return;
+      item.collected = true;
+      picked = true;
+      state.shards += 1;
+      state.totalShards += 1;
+      state.score += SCORING.shard(state.floor);
+      state.exitOpen = state.shards >= layout.shards.length;
+      audio.shard();
+      spawnBurst(x, y, ["#ffe4a1", "#f2b55c", "#fff8da", "#c98337"], 22, 1.35);
+      addLog("拾得余烬碎片（" + state.shards + " / " + layout.shards.length + "）", "shard");
+      if (state.exitOpen) {
+        showToast("三枚碎片共鸣 · 传送门已经开启", 3300, "shard");
+        addLog("碎片共鸣 · 传送门已开启", "teal");
+        audio.shardsComplete();
+        announce("三枚余烬碎片集齐，传送门已经开启。");
+      } else {
+        showToast("余烬碎片 · " + state.shards + " / " + layout.shards.length, 1900, "shard");
+        announce("拾得余烬碎片，已收集 " + state.shards + " 枚，共 3 枚。");
+      }
+    });
+    return picked;
+  }
+
+  function collectWeaponAt(x, y) {
+    const layout = state.maze;
+    let picked = false;
+    (layout.weapons || []).forEach(function (item) {
+      if (item.collected || item.x !== x || item.y !== y) return;
+      item.collected = true;
+      picked = true;
+      state.weaponsPicked += 1;
+      state.score += SCORING.weaponPickup;
+      const weapon = weaponsApi
+        ? weaponsApi.getWeapon(item.id)
+        : { name: "余烬兵刃", charges: 1, palette: ["#ffe1a8", "#f2b55c"] };
+      state.weapon = weaponsApi ? weaponsApi.equipWeapon(state.weapon, item.id) : state.weapon;
+      const charges = weaponsApi ? weaponsApi.chargesText(state.weapon) : "1 次";
+      audio.weaponPickup();
+      spawnBurst(x, y, weapon.palette, 16, 1.15);
+      addLog("拾得武器 · " + weapon.name + "（" + charges + "）", "shard");
+      showToast("拾得 " + weapon.name + " · " + charges, 2600, "shard");
+      announce("拾得武器 " + weapon.name + "，" + charges + "。");
+    });
+    return picked;
+  }
+
+  function triggerTrapAt(x, y) {
+    let triggered = false;
+    state.maze.traps.forEach(function (trap) {
+      if (trap.spent || trap.x !== x || trap.y !== y) return;
+      trap.spent = true;
+      triggered = true;
+      state.health = Math.max(0, state.health - 1);
+      state.damageTaken += 1;
+      state.trapsTriggered += 1;
+      state.score = Math.max(0, state.score - SCORING.trapHitPenalty);
+      state.shake = 13;
+      state.flash = 1;
+      audio.trap();
+      spawnBurst(x, y, ["#d56b53", "#f0a078", "#7b3025"], 17, 1.5);
+      addLog("触发尖刺陷阱 · 生命 -1", "danger");
+      if (state.health <= 0) {
+        showToast("生命耗尽 · 提灯正在熄灭", 2600, "warning");
         updateHUD();
         checkAchievements();
-      }
-    });
-
-    if (state.phase !== "playing") return;
-
-    if (x === layout.exit.x && y === layout.exit.y) {
-      if (state.exitOpen) {
-        completeFloor();
-      } else {
-        const now = performance.now() / 1000;
-        if (now - state.lastSealHint > 1.8) {
-          state.lastSealHint = now;
-          audio.bump();
-          showToast("传送门仍被封印 · 还需 " + (layout.shards.length - state.shards) + " 枚碎片", 1900);
-          announce("传送门尚未开启，还需要 " + (layout.shards.length - state.shards) + " 枚碎片。");
-        }
-      }
-    }
-
-    if (dirtyHud || pickedShard) updateHUD();
+        die();
+        return;
+      }
+      showToast("尖刺陷阱 · 生命 -1", 1900, "warning");
+      announce("触发陷阱，剩余生命 " + state.health + " 点。");
+      updateHUD();
+      checkAchievements();
+    });
+    return triggered;
+  }
+
+  function checkExitAt(x, y) {
+    const layout = state.maze;
+    if (x !== layout.exit.x || y !== layout.exit.y) return;
+    if (state.exitOpen) {
+      completeFloor();
+      return;
+    }
+    const now = performance.now() / 1000;
+    if (now - state.lastSealHint > 1.8) {
+      state.lastSealHint = now;
+      audio.bump();
+      const missing = layout.shards.length - state.shards;
+      showToast("传送门仍被封印 · 还需 " + missing + " 枚碎片", 1900);
+      announce("传送门尚未开启，还需要 " + missing + " 枚碎片。");
+    }
+  }
+
+  function resolveCell(x, y) {
+    let dirtyHud = false;
+    if (collectGoldAt(x, y)) dirtyHud = true;
+    if (collectPotionAt(x, y)) dirtyHud = true;
+    if (collectShardAt(x, y)) dirtyHud = true;
+    if (collectWeaponAt(x, y)) dirtyHud = true;
+    if (triggerTrapAt(x, y)) dirtyHud = true;
+    if (state.phase !== "playing") {
+      if (dirtyHud) updateHUD();
+      return;
+    }
+    checkExitAt(x, y);
+    if (dirtyHud) updateHUD();
   }
 
   function completeFloor() {
@@ -1157,7 +1370,7 @@
     clearHeld();
     hideToast();
     state.phase = "transition";
-    const bonus = 500 + state.floor * 150 + state.health * 100;
+    const bonus = SCORING.floorClear(state.floor, state.health);
     state.score += bonus;
     state.floorsCleared += 1;
     audio.floorClear();
@@ -1167,7 +1380,7 @@
     checkAchievements();
     announce("第 " + state.maze.numeral + " 层完成，奖励 " + bonus + " 分。");
 
-    if (state.floor >= 3) {
+    if (state.floor >= TOTAL_FLOORS) {
       showBanner("THE EMBER VAULT · +" + bonus, "余烬之门为你开启");
       schedule(function () {
         finishRun(true);
@@ -1241,15 +1454,16 @@
     audio.step();
     spawnDust(nx, ny);
 
-    // Walking into a wisp is painful for both parties: it drains a heart and
-    // is banished back to its lair, clearing the tile the player entered.
-    const collidedWisp = entitiesApi
-      ? entitiesApi.wispAt(state.wisps, nx, ny, state.elapsed)
+    // Walking into a monster is painful for both parties: it drains a heart
+    // and is banished back to its lair, clearing the tile the player entered.
+    const collided = entitiesApi
+      ? entitiesApi.monsterAt(allMonsters(), nx, ny, state.elapsed)
       : null;
-    if (collidedWisp) {
-      entitiesApi.banish(collidedWisp, state.elapsed, entitiesApi.BANISH_SECONDS);
-      spawnBurst(nx, ny, ["#93e3cf", "#d56b53", "#e9dfcc"], 18, 1.35);
-      wispStrike(collidedWisp, "collision");
+    if (collided) {
+      banishToLair(collided);
+      const meta = monsterMeta(collided);
+      spawnBurst(nx, ny, meta.strikePalette, 18, 1.35);
+      monsterStrike(collided, "collision");
       if (state.phase !== "playing") {
         updateHUD();
         return;
@@ -1263,75 +1477,174 @@
       return;
     }
 
-    advanceWisps();
+    advanceMonsters();
     if (state.phase !== "playing") {
       updateHUD();
       return;
     }
     updateHUD();
     checkAchievements();
+  }
+
+  /**
+   * Award score, effects and logs for the monsters struck by one swing.
+   * `hits` comes from entities.resolveAttack() and may contain several targets
+   * for the glaive (line) or maul (cleave).
+   */
+  function resolveBladeHits(hits) {
+    const floor = state.floor;
+    const kills = [];
+    let cracked = 0;
+
+    hits.forEach(function (hit) {
+      const monster = hit.monster || hit.wisp;
+      const kind = hit.kind || (monster && monster.kind) || "wisp";
+      const meta = MONSTER_META[kind] || MONSTER_META.wisp;
+      const cell = hit.target;
+
+      if (!hit.killed) {
+        // Only the armoured sentry survives a first hit.
+        cracked += 1;
+        state.shake = Math.max(state.shake, 4);
+        audio.sentryCrack();
+        spawnBurst(cell.x, cell.y, ["#e8dcc2", "#b08a5c", "#ff9b6b"], 14, 1.1);
+        addLog("击裂骸骨守卫的护甲 · 它被激怒了", "teal");
+        return;
+      }
+
+      let gain = 0;
+      if (kind === "sentry") {
+        state.sentriesSlain += 1;
+        gain = SCORING.sentrySlain(floor);
+      } else if (kind === "bat") {
+        state.batsSlain += 1;
+        gain = SCORING.batSlain(floor);
+      } else {
+        state.wispsSlain += 1;
+        gain = SCORING.wispSlain(floor);
+      }
+      state.score += gain;
+      state.shake = Math.max(state.shake, 5.5);
+      audio.wispSlain();
+      spawnBurst(cell.x, cell.y, meta.palette, 24, 1.45);
+      addLog("余烬之刃" + meta.verb + meta.name + " · +" + gain + " 分", "shard");
+      kills.push({ kind: kind, meta: meta, gain: gain });
+    });
+
+    if (kills.length === 1) {
+      const kill = kills[0];
+      showToast(kill.meta.verb + kill.meta.name + " · +" + kill.gain + " 分", 1900, "shard");
+      announce("余烬之刃" + kill.meta.verb + "了一只" + kill.meta.name + "。");
+    } else if (kills.length > 1) {
+      const total = kills.reduce(function (sum, kill) {
+        return sum + kill.gain;
+      }, 0);
+      showToast("横扫命中 " + kills.length + " 个目标 · +" + total + " 分", 2200, "shard");
+      announce("余烬之刃同时击倒 " + kills.length + " 个目标。");
+    } else if (cracked > 0) {
+      showToast("击裂护甲 · 骸骨守卫被激怒了", 2100, "warning");
+      announce("你击裂了骸骨守卫的护甲，它被激怒了。");
+    }
   }
 
   function performAttack() {
     if (state.phase !== "playing" || !state.maze) return false;
     const now = performance.now() / 1000;
     if (now < state.attackReadyAt) return false;
-    state.attackReadyAt = now + ATTACK_COOLDOWN;
-
     const player = state.player;
     const layout = state.maze;
+    const facing = player.facing || "down";
+    const weapon = weaponsApi
+      ? weaponsApi.getWeapon(state.weapon && state.weapon.id)
+      : { id: "ember", name: "余烬之刃", pattern: "single", range: 1, cooldown: 0.5, power: 1 };
+    state.attackReadyAt = now + weapon.cooldown;
     state.attacks += 1;
     state.turns += 1;
     state.attackAnim = ATTACK_ANIM;
-    state.attackDir = player.facing || "down";
+    state.attackDir = facing;
+    state.attackWeapon = weapon.id;
     state.attackTarget = entitiesApi
       ? entitiesApi.attackTarget(player)
       : {
-          x: player.x + (player.facing === "left" ? -1 : player.facing === "right" ? 1 : 0),
-          y: player.y + (player.facing === "up" ? -1 : player.facing === "down" ? 1 : 0)
+          x: player.x + (facing === "left" ? -1 : facing === "right" ? 1 : 0),
+          y: player.y + (facing === "up" ? -1 : facing === "down" ? 1 : 0)
         };
-    const target = state.attackTarget;
-    audio.blade();
+    const cells = weaponsApi
+      ? weaponsApi.getAttackCells(player, facing, layout.grid, weapon.id)
+      : layout.grid[state.attackTarget.y] && layout.grid[state.attackTarget.y][state.attackTarget.x] === 0
+        ? [state.attackTarget]
+        : [];
+    // The renderer lights every tile in the swing, including a wall the blade
+    // bounced off, so keep the front tile as a fallback.
+    state.attackCells = cells.length ? cells : [state.attackTarget];
+    audio.blade(weapon.id);
+
+    // A swing spends one charge even if it misses; a shattered blade still
+    // lands its final blow.
+    let shattered = null;
+    if (weaponsApi) {
+      const spent = weaponsApi.spendCharge(state.weapon);
+      state.weapon = spent.state;
+      if (spent.broke) shattered = spent.shattered;
+    }
 
     let hit = false;
+    let monsterHits = [];
     if (entitiesApi) {
-      const result = entitiesApi.resolveAttack(state.wisps, {
+      const result = entitiesApi.resolveAttack(allMonsters(), {
         grid: layout.grid,
         player: player,
-        now: state.elapsed
+        now: state.elapsed,
+        cells: cells,
+        power: weapon.power || 1
       });
-      if (result.hit) {
+      monsterHits = result.hits || [];
+      if (monsterHits.length) {
         hit = true;
-        const gain = 150 + state.floor * 50;
-        state.wispsSlain += 1;
-        state.score += gain;
-        state.shake = Math.max(state.shake, 5.5);
-        spawnBurst(target.x, target.y, ["#8fe3d0", "#ffe1a8", "#f2b55c", "#e9dfcc"], 26, 1.5);
-        addLog("余烬之刃熄灭游魂 · +" + gain + " 分", "shard");
-        showToast("熄魂 · +" + gain + " 分", 1900, "shard");
-        announce("余烬之刃熄灭了一只游魂。");
-        audio.wispSlain();
-      }
-    }
-
-    // A blade also springs a trap harmlessly. This gives the attack a second,
-    // situational use without making spike tiles invisible or free.
-    if (!hit && layout.grid[target.y] && layout.grid[target.y][target.x] === 0) {
+        resolveBladeHits(monsterHits);
+      }
+    }
+
+    // Blades also spring traps harmlessly in every struck tile.
+    let disarmed = 0;
+    cells.forEach(function (cell) {
       const trap = layout.traps.find(function (item) {
-        return !item.spent && item.x === target.x && item.y === target.y;
+        return !item.spent && item.x === cell.x && item.y === cell.y;
       });
-      if (trap) {
-        trap.spent = true;
-        hit = true;
-        state.score += 30;
-        spawnBurst(target.x, target.y, ["#d9b06b", "#877257", "#f0d09a"], 12, 1.0);
-        addLog("挥刃拆解尖刺陷阱 · +30 分", "teal");
-        showToast("拆解尖刺陷阱 · +30 分", 1800, "shard");
+      if (!trap) return;
+      trap.spent = true;
+      disarmed += 1;
+      hit = true;
+      state.score += SCORING.trapDisarm;
+      spawnBurst(cell.x, cell.y, ["#d9b06b", "#877257", "#f0d09a"], 12, 1.0);
+    });
+    if (disarmed) {
+      const gain = disarmed * SCORING.trapDisarm;
+      addLog(
+        "挥刃拆解尖刺陷阱" + (disarmed > 1 ? " ×" + disarmed : "") + " · +" + gain + " 分",
+        "teal"
+      );
+      if (!monsterHits.length) {
+        showToast(
+          "拆解尖刺陷阱" + (disarmed > 1 ? " ×" + disarmed : "") + " · +" + gain + " 分",
+          1800,
+          "shard"
+        );
         announce("你挥刃拆解了尖刺陷阱。");
       }
     }
 
+    if (shattered) {
+      const brokenName = weaponsApi ? weaponsApi.getWeapon(shattered).name : "兵刃";
+      audio.weaponBreak();
+      addLog(brokenName + " 碎裂 · 换回余烬之刃", "danger");
+      if (!monsterHits.length && !disarmed) {
+        showToast(brokenName + " 碎裂 · 换回余烬之刃", 2200, "warning");
+      }
+    }
+
     if (!hit) {
+      const target = state.attackTarget;
       if (!layout.grid[target.y] || layout.grid[target.y][target.x] === 1) {
         spawnBurst(target.x, target.y, ["#a58a62", "#e0c08c"], 6, 0.55);
         state.shake = Math.max(state.shake, 1.1);
@@ -1350,11 +1663,11 @@
       window.clearTimeout(state.attackCooldownTimer);
       state.attackCooldownTimer = window.setTimeout(function () {
         ui.attackButton.classList.remove("is-cooling", "is-hit");
-      }, ATTACK_COOLDOWN * 1000);
+      }, weapon.cooldown * 1000);
     }
 
     // Like a step, a swing gives the dungeon a turn. Missing is not free.
-    advanceWisps();
+    advanceMonsters();
     if (state.phase !== "playing") {
       updateHUD();
       return hit;
@@ -1364,35 +1677,39 @@
     return hit;
   }
 
-  function updateWispThreat() {
-    if (!entitiesApi || !state.maze || !state.wisps.length) {
+  function updateMonsterThreat() {
+    if (!entitiesApi || !state.maze) {
       state.wispThreat = false;
       return;
     }
     const player = state.player;
-    state.wispThreat = state.wisps.some(function (wisp) {
-      if (entitiesApi.isDormant(wisp, state.elapsed)) return false;
-      if (Math.abs(wisp.x - player.x) + Math.abs(wisp.y - player.y) > 5) return false;
-      return hasLineOfSight(player.x, player.y, wisp.x, wisp.y);
-    });
-  }
-
-  function wispStrike(wisp, cause) {
+    state.wispThreat = allMonsters().some(function (monster) {
+      if (!entitiesApi.isActive(monster, state.elapsed)) return false;
+      if (Math.abs(monster.x - player.x) + Math.abs(monster.y - player.y) > 5) return false;
+      return hasLineOfSight(player.x, player.y, monster.x, monster.y);
+    });
+  }
+
+  function monsterStrike(monster, cause) {
     if (state.phase !== "playing") return false;
     const now = performance.now() / 1000;
     if (now < state.wispGraceUntil) return false;
-    state.wispGraceUntil = now + 1.5;
+    const kind = (monster && monster.kind) || "wisp";
+    const meta = MONSTER_META[kind] || MONSTER_META.wisp;
+    state.wispGraceUntil = now + WISP_GRACE_SECONDS;
     state.health = Math.max(0, state.health - 1);
     state.damageTaken += 1;
     state.wispHits += 1;
     state.shake = Math.max(state.shake, 11);
     state.flash = Math.max(state.flash, 0.82);
-    audio.wispStrike();
+    if (kind === "sentry") audio.sentryStrike();
+    else if (kind === "bat") audio.batStrike();
+    else audio.wispStrike();
     audio.wispBanish();
-    spawnBurst(state.player.x, state.player.y, ["#8fe3d0", "#d56b53", "#ffe1a8"], 20, 1.4);
-    addLog(cause === "collision" ? "撞入游魂 · 生命 -1" : "余烬游魂抽走 1 点生命", "danger");
-    showToast("余烬游魂 · 生命 -1", 2000, "warning");
-    announce("游魂触碰了你，剩余生命 " + state.health + " 点。");
+    spawnBurst(state.player.x, state.player.y, meta.strikePalette, 20, 1.4);
+    addLog(cause === "collision" ? meta.collision : meta.strike, "danger");
+    showToast(meta.toast, 2000, "warning");
+    announce(meta.name + "触碰了你，剩余生命 " + state.health + " 点。");
     updateHUD();
     checkAchievements();
     if (state.health <= 0) {
@@ -1401,9 +1718,11 @@
     return true;
   }
 
-  function advanceWisps() {
-    if (!entitiesApi || !state.wisps.length || state.phase !== "playing") return;
-    const events = entitiesApi.stepWisps(state.wisps, {
+  function advanceMonsters() {
+    if (!entitiesApi || state.phase !== "playing") return;
+    const monsters = allMonsters();
+    if (!monsters.length) return;
+    const events = entitiesApi.stepMonsters(monsters, {
       grid: state.maze.grid,
       player: state.player,
       tick: state.turns,
@@ -1413,24 +1732,42 @@
     });
 
     events.forEach(function (event) {
+      const kind = event.kind || "wisp";
+      const meta = MONSTER_META[kind] || MONSTER_META.wisp;
       if (event.type === "alert") {
-        audio.wispAlert();
-        addLog("余烬游魂注意到了你", "danger");
-        announce("游魂注意到了你。火把照亮的砖石是安全的。");
-        if (!state.wispTipShown) {
-          state.wispTipShown = true;
-          showToast("余烬游魂察觉了你 · 火把旁的砖石是安全的", 3200, "warning");
+        if (kind === "sentry") audio.sentryAlert();
+        else if (kind === "bat") audio.batAlert();
+        else audio.wispAlert();
+        addLog(meta.alertLog, "danger");
+        if (kind === "wisp") {
+          announce("游魂注意到了你。火把照亮的砖石是安全的。");
+          if (!state.wispTipShown) {
+            state.wispTipShown = true;
+            showToast("余烬游魂察觉了你 · 火把旁的砖石是安全的", 3200, "warning");
+          }
+        } else if (kind === "sentry") {
+          announce("骸骨守卫注意到了你，它需要两次斩击才能击倒。");
+          if (!state.sentryTipShown) {
+            state.sentryTipShown = true;
+            showToast("骸骨守卫披着骨甲 · 需要两次斩击，重锤可一击碎甲", 3400, "warning");
+          }
+        } else {
+          announce("余烬蝠注意到了你。");
+          if (!state.batTipShown) {
+            state.batTipShown = true;
+            showToast("余烬蝠行动飞快 · 它只有 1 点生命", 3000, "warning");
+          }
         }
       } else if (event.type === "move") {
-        spawnWispMote(event.from.x, event.from.y);
+        spawnMonsterMote(kind, event.from.x, event.from.y);
       } else if (event.type === "strike") {
-        spawnBurst(event.from.x, event.from.y, ["#8fe3d0", "#6b8f9c", "#f3d192"], 14, 1.15);
-        wispStrike(event.wisp, "strike");
+        spawnBurst(event.from.x, event.from.y, meta.strikePalette, 14, 1.15);
+        monsterStrike(event.wisp, "strike");
       }
     });
 
     if (state.phase !== "playing") return;
-    updateWispThreat();
+    updateMonsterThreat();
     if (state.wispThreat && state.elapsed - state.lastWispSound > 4.2) {
       state.lastWispSound = state.elapsed;
       audio.wispWhisper();
@@ -1438,18 +1775,19 @@
     updateBoardStatus();
   }
 
-  function spawnWispMote(x, y) {
+  function spawnMonsterMote(kind, x, y) {
+    const meta = MONSTER_META[kind] || MONSTER_META.wisp;
     const life = 0.4 + Math.random() * 0.35;
     state.particles.push({
       x: x + 0.5 + (Math.random() - 0.5) * 0.4,
       y: y + 0.5 + (Math.random() - 0.5) * 0.4,
       vx: (Math.random() - 0.5) * 0.2,
       vy: -0.15 - Math.random() * 0.2,
-      gravity: -0.04,
+      gravity: kind === "sentry" ? 0.12 : -0.04,
       life: life,
       maxLife: life,
       size: 0.016 + Math.random() * 0.02,
-      color: Math.random() > 0.45 ? "#8fe3d0" : "#6b8f9c"
+      color: meta.moteColors[Math.random() > 0.45 ? 0 : 1]
     });
   }
 
@@ -1846,7 +2184,7 @@
       '<p class="start-kicker">THE EMBER VAULTS <span aria-hidden="true">·</span> 余烬地窟</p>' +
       '<h2 class="game-title" id="start-title"><span>DUNGEON</span><span class="title-gold">EXPLORER</span></h2>' +
       '<div class="title-rule" aria-hidden="true"><span></span><i></i><span></span></div>' +
-      '<p class="start-lede">提灯深入被遗忘的地窟。寻回散落的三枚余烬碎片，挥刃熄灭游魂、拆解尖刺，<br class="wide-break">开启传送门——在黑暗吞没你之前活着离开。</p>' +
+      '<p class="start-lede">提灯深入被遗忘的地窟。寻回散落的三枚余烬碎片，拾取遗落的兵刃，<br class="wide-break">熄灭游魂、击碎骨卫、驱散余烬蝠，开启传送门——在黑暗吞没你之前活着离开。</p>' +
       '<div class="start-actions">' +
       '<button class="btn btn-primary" type="button" data-action="start">开始远征 ' + iconMarkup("arrow") + "</button>" +
       '<button class="btn btn-ghost" type="button" data-action="help">玩法说明</button>' +
@@ -1856,6 +2194,7 @@
       "<span><b>03</b> 层地窟</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
       "<span><b>03</b> 枚碎片</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
       "<span><b>03</b> 颗生命</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
+      "<span><b>04</b> 种武器</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
       "<span><b>J</b> 挥刃</span>" +
       "</div>" +
       '<p class="start-hint"><span class="hint-key">ENTER</span> 开始 <span class="hint-sep"></span> WASD / 方向键 移动 <span class="hint-sep"></span> J / 空格 挥刃 <span class="hint-sep"></span> V 远征档案</p>' +
@@ -1903,6 +2242,12 @@
         "<h3>警惕余烬游魂</h3><p>游魂在暗处巡游，触碰到你会夺走 <b>1 点生命</b>。它们畏惧火光，不敢踏入与火把<b>四向相邻的砖石</b>。被击中后会退回巢穴沉睡片刻。</p></article>" +
         '<article class="help-card"><span class="help-card-icon">' + iconMarkup("blade") + "</span>" +
         "<h3>挥动余烬之刃</h3><p>按 <b>J</b> 或 <b>空格</b> 挥刃，熄灭面前一格的游魂，也能无伤拆解尖刺陷阱。挥刃会消耗一个回合。</p></article>" +
+        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("dagger") + "</span>" +
+        "<h3>拾取地窟武器</h3><p>地窟深处散落着<b>双子短匕</b>（极快）、<b>余烬长戟</b>（直线贯穿两格）与<b>碎骨重锤</b>（横扫扇面、一击碎甲）。走过即可替换当前武器，每把武器有独立耐久，耗尽后换回余烬之刃。</p></article>" +
+        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("shield") + "</span>" +
+        "<h3>骸骨守卫</h3><p>缓慢但披着骨甲，需要<b>两次斩击</b>才能击碎；被击裂后会暴怒加速。碎骨重锤可一击碎甲，长戟能隔着同伴贯穿它。</p></article>" +
+        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("bat") + "</span>" +
+        "<h3>余烬蝠</h3><p>行动飞快、喜欢沿直线俯冲，但只有 <b>1 点生命</b>。被它触碰会失去 1 颗生命，它随后飞回巢穴短暂停歇。火把庇护所对所有怪物都有效。</p></article>" +
         "</div>" +
         '<div class="controls-block"><h3>操作方式</h3><div class="control-table">' +
         '<div class="control-line"><span>移动</span><span><i class="keycap">W</i><i class="keycap">A</i><i class="keycap">S</i><i class="keycap">D</i><i class="keycap wide">↑↓←→</i></span></div>' +
@@ -1914,7 +2259,7 @@
         '<div class="control-line"><span>触屏</span><span>滑动画面或使用方向键，中央按钮挥刃</span></div>' +
         '<div class="control-line"><span>连续移动</span><span>长按方向键</span></div>' +
         "</div></div>" +
-        '<p class="control-note">提示：已探索的区域会从黑暗中浮现。金币增加分数，成就记录在远征档案中；余烬之刃能熄灭游魂，但挥空同样会让地窟前进一个回合。</p>' +
+        '<p class="control-note">提示：已探索的区域会从黑暗中浮现。金币增加分数，武器有独立的攻击范围、冷却与耐久；挥空同样会让地窟前进一个回合。成就与远征记录保存在远征档案中。</p>' +
         '<div class="modal-actions"><button class="btn btn-primary" type="button" data-action="close-help">' + returnLabel + " " + iconMarkup("arrow") + "</button></div>" +
         "</div>"
     );
@@ -2017,7 +2362,9 @@
         records.totalGold +
         "</b> 枚金币 · 熄灭 <b>" +
         (records.totalWispsSlain || 0) +
-        "</b> 只游魂 · 最深抵达 <b>第 " +
+        "</b> 只游魂 · 击败 <b>" +
+        (records.totalMonstersSlain || records.totalWispsSlain || 0) +
+        "</b> 只怪物 · 最深抵达 <b>第 " +
         deepest +
         " 层</b></p>" +
         '<section class="archive-panel" aria-labelledby="archive-title">' +
@@ -2131,7 +2478,8 @@
     }, 40);
   }
 
-  function pauseGame() {    if (state.phase !== "playing") return;
+  function pauseGame() {
+    if (state.phase !== "playing") return;
     state.phase = "paused";
     clearHeld();
     audio.click();
@@ -2178,7 +2526,7 @@
   }
 
   function showEndOverlay(won) {
-    const totalPossible = 9;
+    const totalPossible = 3 * TOTAL_FLOORS;
     const newBestMark = state.newBest ? " · NEW BEST" : state.newBestTime ? " · FASTEST CLEAR" : "";
     const subtitle = won
       ? "三枚碎片重归余烬王座，古老的大门为你敞开。地窟记住了你的名字。"
@@ -2215,11 +2563,13 @@
         '<div class="end-stats">' +
         '<div class="end-stat"><span>最深抵达</span><strong>第 ' + state.maze.numeral + " 层</strong></div>" +
         '<div class="end-stat"><span>余烬碎片</span><strong>' + state.totalShards + " / " + totalPossible + "</strong></div>" +
-        '<div class="end-stat"><span>游魂侵扰</span><strong>' + state.wispHits + " 次</strong></div>" +
+        '<div class="end-stat"><span>怪物侵扰</span><strong>' + state.wispHits + " 次</strong></div>" +
         '<div class="end-stat"><span>远征用时</span><strong>' + formatTime(state.elapsed) + "</strong></div>" +
         "</div>" +
         '<p class="end-runline">拾得金币 <b>' + state.goldCollected + "</b> · 触发尖刺 <b>" + state.trapsTriggered +
-        "</b> · 熄灭游魂 <b>" + state.wispsSlain + "</b> · 挥刃 <b>" + state.attacks + "</b> 次 · 移动 <b>" + state.moves + "</b> 步</p>" +
+        "</b> · 击败游魂 <b>" + state.wispsSlain + "</b> · 击碎骨卫 <b>" + state.sentriesSlain +
+        "</b> · 击落余烬蝠 <b>" + state.batsSlain + "</b> · 拾取武器 <b>" + state.weaponsPicked +
+        "</b> · 挥刃 <b>" + state.attacks + "</b> 次 · 移动 <b>" + state.moves + "</b> 步</p>" +
         '<p class="end-sync is-' + syncTone + '" id="endSync">' + escapeHtml(syncText) + "</p>" +
         unlockMarkup +
         '<div class="end-actions">' +
@@ -2292,7 +2642,7 @@
 
   function buildVitals() {
     if (ui.hearts && !ui.hearts.children.length) {
-      for (let i = 0; i < 3; i += 1) {
+      for (let i = 0; i < MAX_HEALTH; i += 1) {
         const heart = makeSvgIcon("heart", "heart");
         heart.setAttribute("aria-hidden", "true");
         ui.hearts.appendChild(heart);
@@ -2314,7 +2664,7 @@
     let mode = "is-idle";
     if (state.phase === "playing") {
       if (state.wispThreat) {
-        text = "游魂逼近";
+        text = "怪物逼近";
         mode = "is-danger";
       } else {
         text = "探险中";
@@ -2353,15 +2703,37 @@
     if (ui.compactHealth) ui.compactHealth.textContent = state.health;
     if (ui.compactShards) ui.compactShards.textContent = state.shards;
     if (ui.compactScore) ui.compactScore.textContent = formatScore(state.score);
-    if (ui.slainValue) ui.slainValue.textContent = state.wispsSlain;
+    const totalSlain = state.wispsSlain + state.sentriesSlain + state.batsSlain;
+    if (ui.slainValue) ui.slainValue.textContent = totalSlain;
     if (ui.footerSeed) ui.footerSeed.textContent = seedLabel(state.runSeed);
+
+    const weapon = weaponsApi
+      ? weaponsApi.getWeapon(state.weapon && state.weapon.id)
+      : { id: "ember", name: "余烬之刃", nameEn: "EMBER BLADE", shortName: "余烬刃", icon: "blade", accent: "#f2b55c" };
+    if (ui.weaponName) ui.weaponName.textContent = weapon.name;
+    if (ui.weaponCharges) {
+      ui.weaponCharges.textContent = weaponsApi ? weaponsApi.chargesText(state.weapon) : "无限耐久";
+    }
+    if (ui.weaponTag) ui.weaponTag.textContent = weapon.nameEn || "";
+    if (ui.compactWeapon) {
+      const shortName = weapon.shortName || weapon.name;
+      ui.compactWeapon.textContent =
+        state.weapon.charges === null || state.weapon.charges === undefined
+          ? shortName
+          : shortName + " " + state.weapon.charges;
+    }
+    if (ui.weaponCard) {
+      ui.weaponCard.style.setProperty("--weapon-accent", weapon.accent || "#f2b55c");
+      ui.weaponCard.classList.toggle("is-upgraded", state.weapon.id !== "ember");
+    }
+    if (ui.weaponIconUse) setIconUse(ui.weaponIconUse, weapon.icon || "blade");
 
     if (ui.hearts) {
       const hearts = ui.hearts.children;
       for (let i = 0; i < hearts.length; i += 1) {
         hearts[i].classList.toggle("is-empty", i >= state.health);
       }
-      ui.hearts.setAttribute("aria-label", "生命值 " + state.health + " / 3");
+      ui.hearts.setAttribute("aria-label", "生命值 " + state.health + " / " + MAX_HEALTH);
     }
 
     if (ui.shardPips) {
@@ -2372,7 +2744,8 @@
       ui.shardPips.setAttribute("aria-label", "已收集 " + state.shards + " / 3 枚碎片");
     }
 
-    if (ui.objectiveCount) ui.objectiveCount.textContent = allShards ? "出口已开启" : state.shards + " / 3";
+    const shardTotal = layout.shards.length || 3;
+    if (ui.objectiveCount) ui.objectiveCount.textContent = allShards ? "出口已开启" : state.shards + " / " + shardTotal;
     if (ui.objectiveTitle) {
       ui.objectiveTitle.textContent = allShards ? "前往传送门" : "寻回三枚余烬碎片";
     }
@@ -2382,14 +2755,14 @@
         : "提灯照亮前路，碎片就藏在迷宫深处。";
     }
     if (ui.objectiveBar) {
-      ui.objectiveBar.style.width = allShards ? "100%" : (state.shards / 3) * 100 + "%";
+      ui.objectiveBar.style.width = allShards ? "100%" : (state.shards / shardTotal) * 100 + "%";
       ui.objectiveBar.classList.toggle("is-complete", allShards);
     }
     if (ui.inlineObjective) {
       ui.inlineObjective.textContent = allShards ? "前往已开启的传送门" : "寻回三枚余烬碎片";
     }
     if (ui.inlineProgress) {
-      ui.inlineProgress.textContent = allShards ? "传送门开启" : state.shards + " / 3";
+      ui.inlineProgress.textContent = allShards ? "传送门开启" : state.shards + " / " + shardTotal;
       ui.inlineProgress.classList.toggle("is-complete", allShards);
     }
     if (ui.exploredValue) ui.exploredValue.textContent = state.exploredPercent;
@@ -2448,9 +2821,10 @@
     if (!ui.toast) return;
     window.clearTimeout(state.toastTimer);
     ui.toast.textContent = message;
-    ui.toast.classList.remove("is-visible", "is-warning", "is-shard");
+    ui.toast.classList.remove("is-visible", "is-warning", "is-shard", "is-achievement");
     if (tone === "warning") ui.toast.classList.add("is-warning");
     if (tone === "shard") ui.toast.classList.add("is-shard");
+    if (tone === "achievement") ui.toast.classList.add("is-achievement");
     // Force a reflow so repeated messages re-run the transition.
     void ui.toast.offsetWidth;
     ui.toast.classList.add("is-visible");
@@ -2607,15 +2981,12 @@
     view.w = rect.width;
     view.h = rect.height;
     view.ready = true;
-    lightCanvas.width = board.width;
-    lightCanvas.height = board.height;
-    lightCtx = lightCanvas.getContext("2d");
     computeLayout();
     syncMinimapSize();
   }
 
   function syncMinimapSize() {
-    if (!minimap || !mctx) return;
+    if (!minimap) return;
     const rect = minimap.getBoundingClientRect();
     if (rect.width < 4 || rect.height < 4) return;
     mapView.dpr = Math.min(2.25, window.devicePixelRatio || 1);
@@ -2624,7 +2995,7 @@
     mapView.w = rect.width;
     mapView.h = rect.height;
     mapView.ready = true;
-    drawMinimap(state.clock);
+    if (renderer) renderer.drawMinimap(state.clock);
   }
 
   function computeLayout() {
@@ -2679,1580 +3050,6 @@
     }
   }
 
-  function cellToScreen(x, y) {
-    return {
-      x: view.ox + x * view.tile,
-      y: view.oy + y * view.tile
-    };
-  }
-
-  function worldToScreen(x, y) {
-    return {
-      x: view.ox + x * view.tile,
-      y: view.oy + y * view.tile
-    };
-  }
-
-  /* ------------------------------------------------------------------ */
-  /* Rendering                                                          */
-  /* ------------------------------------------------------------------ */
-
-  function drawFloorTile(x, y, px, py, tile, layout, seed) {
-    const n1 = hash2(x, y, seed + 1);
-    const n2 = hash2(x, y, seed + 17);
-    const n3 = hash2(x, y, seed + 41);
-    const n4 = hash2(x, y, seed + 73);
-
-    // The floor is the lit surface, so it sits a step above the wall stone in
-    // value. This keeps corridors readable at a glance while walls recede.
-    const baseShade = n1 > 0.72 ? "#4b4032" : n1 > 0.42 ? "#443a2d" : "#3c3327";
-    ctx.fillStyle = baseShade;
-    ctx.fillRect(px, py, tile, tile);
-
-    const wash = ctx.createLinearGradient(px, py, px + tile, py + tile);
-    wash.addColorStop(0, "rgba(255, 226, 172, 0.045)");
-    wash.addColorStop(0.55, "rgba(255, 224, 166, 0)");
-    wash.addColorStop(1, "rgba(0, 0, 0, 0.09)");
-    ctx.fillStyle = wash;
-    ctx.fillRect(px, py, tile, tile);
-
-    // Large flagstones are visually cut into four slabs so the scale matches
-    // the explorer rather than reading as a single giant tile.
-    if (tile > 22) {
-      ctx.strokeStyle = "rgba(7, 6, 4, 0.22)";
-      ctx.lineWidth = 1;
-      ctx.beginPath();
-      ctx.moveTo(px + tile * 0.52, py + 1);
-      ctx.lineTo(px + tile * 0.52, py + tile - 1);
-      ctx.moveTo(px + 1, py + tile * 0.48);
-      ctx.lineTo(px + tile - 1, py + tile * 0.48);
-      ctx.stroke();
-      ctx.strokeStyle = "rgba(255, 224, 166, 0.028)";
-      ctx.beginPath();
-      ctx.moveTo(px + tile * 0.52 + 1, py + 1);
-      ctx.lineTo(px + tile * 0.52 + 1, py + tile - 1);
-      ctx.moveTo(px + 1, py + tile * 0.48 + 1);
-      ctx.lineTo(px + tile - 1, py + tile * 0.48 + 1);
-      ctx.stroke();
-    }
-
-    // Soft occlusion where the flagstone meets a wall.
-    if (tile > 16) {
-      const shade = Math.max(2, tile * 0.16);
-      if (y > 0 && layout.grid[y - 1][x] === 1) {
-        const g = ctx.createLinearGradient(px, py, px, py + shade);
-        g.addColorStop(0, "rgba(0, 0, 0, 0.32)");
-        g.addColorStop(1, "rgba(0, 0, 0, 0)");
-        ctx.fillStyle = g;
-        ctx.fillRect(px, py, tile, shade);
-      }
-      if (x > 0 && layout.grid[y][x - 1] === 1) {
-        const g = ctx.createLinearGradient(px, py, px + shade, py);
-        g.addColorStop(0, "rgba(0, 0, 0, 0.25)");
-        g.addColorStop(1, "rgba(0, 0, 0, 0)");
-        ctx.fillStyle = g;
-        ctx.fillRect(px, py, shade, tile);
-      }
-    }
-
-    // A faint stone joint gives the floor a hand-laid rhythm.
-    ctx.strokeStyle = "rgba(0, 0, 0, 0.38)";
-    ctx.lineWidth = 1;
-    ctx.strokeRect(px + 0.5, py + 0.5, tile - 1, tile - 1);
-
-    if (tile > 17) {
-      // Hairline highlight on the upper edge.
-      ctx.fillStyle = "rgba(238, 207, 154, 0.075)";
-      ctx.fillRect(px + 1, py + 1, tile - 2, 1);
-
-      if (n2 > 0.5) {
-        const sx = px + 4 + n2 * (tile - 10);
-        const sy = py + 4 + n3 * (tile - 10);
-        ctx.fillStyle = "rgba(218, 188, 139, 0.19)";
-        ctx.fillRect(sx, sy, Math.max(1, tile * 0.03), Math.max(1, tile * 0.025));
-      }
-      if (n4 > 0.62) {
-        ctx.fillStyle = "rgba(0, 0, 0, 0.16)";
-        ctx.beginPath();
-        ctx.ellipse(
-          px + tile * (0.2 + n3 * 0.6),
-          py + tile * (0.2 + n2 * 0.58),
-          tile * 0.035,
-          tile * 0.022,
-          n1 * 3,
-          0,
-          Math.PI * 2
-        );
-        ctx.fill();
-      }
-
-      if (n3 > 0.74) {
-        ctx.strokeStyle = "rgba(0, 0, 0, 0.34)";
-        ctx.lineWidth = 0.8;
-        ctx.beginPath();
-        ctx.moveTo(px + tile * 0.2, py + tile * 0.3);
-        ctx.lineTo(px + tile * 0.45, py + tile * 0.47);
-        ctx.lineTo(px + tile * 0.35, py + tile * 0.67);
-        ctx.stroke();
-      }
-
-      if (n4 > 0.9) {
-        ctx.strokeStyle = "rgba(83, 104, 68, 0.34)";
-        ctx.lineWidth = Math.max(1, tile * 0.03);
-        ctx.beginPath();
-        ctx.moveTo(px + tile * 0.14, py + tile * 0.82);
-        ctx.quadraticCurveTo(px + tile * 0.36, py + tile * 0.65, px + tile * 0.44, py + tile * 0.82);
-        ctx.stroke();
-      }
-
-      if (n2 > 0.92 && !state.special.has(cellKey(x, y))) {
-        drawBones(px + tile * 0.5, py + tile * 0.55, tile);
-      }
-    }
-  }
-
-  function drawBones(cx, cy, tile) {
-    ctx.save();
-    ctx.strokeStyle = "rgba(189, 170, 134, 0.24)";
-    ctx.lineWidth = Math.max(1, tile * 0.024);
-    ctx.lineCap = "round";
-    ctx.beginPath();
-    ctx.moveTo(cx - tile * 0.12, cy - tile * 0.04);
-    ctx.lineTo(cx + tile * 0.07, cy + tile * 0.07);
-    ctx.moveTo(cx - tile * 0.03, cy + tile * 0.08);
-    ctx.lineTo(cx + tile * 0.12, cy - tile * 0.03);
-    ctx.stroke();
-    ctx.fillStyle = "rgba(189, 170, 134, 0.22)";
-    ctx.beginPath();
-    ctx.arc(cx + tile * 0.11, cy - tile * 0.04, tile * 0.028, 0, Math.PI * 2);
-    ctx.fill();
-    ctx.restore();
-  }
-
-  function drawWallTile(x, y, px, py, tile, layout, seed) {
-    const n1 = hash2(x, y, seed + 5);
-    const n2 = hash2(x, y, seed + 19);
-    const n3 = hash2(x, y, seed + 37);
-
-    const gradient = ctx.createLinearGradient(px, py, px, py + tile);
-    gradient.addColorStop(0, n1 > 0.55 ? "#2a2319" : "#251f16");
-    gradient.addColorStop(0.45, n1 > 0.5 ? "#211b13" : "#1e1912");
-    gradient.addColorStop(1, "#13100b");
-    ctx.fillStyle = gradient;
-    ctx.fillRect(px, py, tile, tile);
-
-    // Only the cap and floor-facing edges catch the lantern. The wall mass
-    // itself stays dark, letting the flagstone corridors lead the eye.
-    ctx.fillStyle = "rgba(222, 185, 122, 0.16)";
-    ctx.fillRect(px + 1, py + 1, tile - 2, Math.max(1.5, tile * 0.04));
-    ctx.fillStyle = "rgba(0, 0, 0, 0.34)";
-    ctx.fillRect(px + 1, py + tile - Math.max(1.5, tile * 0.05), tile - 2, Math.max(1.5, tile * 0.04));
-
-    if (tile > 15) {
-      ctx.strokeStyle = "rgba(5, 4, 3, 0.42)";
-      ctx.lineWidth = Math.max(1, tile * 0.018);
-      const split = tile * (0.42 + n2 * 0.16);
-      const seam = (n2 + 0.2) * 0.52;
-      ctx.beginPath();
-      ctx.moveTo(px + tile * (0.46 + n3 * 0.16), py + tile * seam);
-      ctx.lineTo(px + tile * (0.46 + n3 * 0.16), py + split);
-      ctx.lineTo(px + tile * (0.28 + n2 * 0.54), py + split);
-      ctx.stroke();
-
-      if (n3 > 0.68) {
-        ctx.strokeStyle = "rgba(4, 3, 2, 0.34)";
-        ctx.beginPath();
-        ctx.moveTo(px + tile * 0.18, py + tile * 0.2);
-        ctx.lineTo(px + tile * 0.4, py + tile * 0.35);
-        ctx.lineTo(px + tile * 0.36, py + tile * 0.54);
-        ctx.stroke();
-      }
-
-      if (n2 > 0.8) {
-        ctx.strokeStyle = "rgba(183, 146, 91, 0.11)";
-        ctx.beginPath();
-        ctx.moveTo(px + tile * 0.65, py + tile * 0.2);
-        ctx.lineTo(px + tile * 0.75, py + tile * 0.3);
-        ctx.stroke();
-      }
-    }
-
-    // Edges that touch open floor get a touch of lantern bounce.
-    const rightFloor = x + 1 < layout.width && layout.grid[y][x + 1] === 0;
-    const leftFloor = x - 1 >= 0 && layout.grid[y][x - 1] === 0;
-    const downFloor = y + 1 < layout.height && layout.grid[y + 1][x] === 0;
-    const upFloor = y - 1 >= 0 && layout.grid[y - 1][x] === 0;
-    if (rightFloor || leftFloor || downFloor || upFloor) {
-      ctx.strokeStyle = "rgba(214, 174, 111, 0.13)";
-      ctx.lineWidth = 1;
-      ctx.beginPath();
-      if (rightFloor) {
-        ctx.moveTo(px + tile - 0.5, py + 2);
-        ctx.lineTo(px + tile - 0.5, py + tile - 2);
-      }
-      if (leftFloor) {
-        ctx.moveTo(px + 0.5, py + 2);
-        ctx.lineTo(px + 0.5, py + tile - 2);
-      }
-      if (downFloor) {
-        ctx.moveTo(px + 2, py + tile - 0.5);
-        ctx.lineTo(px + tile - 2, py + tile - 0.5);
-      }
-      if (upFloor) {
-        ctx.moveTo(px + 2, py + 0.5);
-        ctx.lineTo(px + tile - 2, py + 0.5);
-      }
-      ctx.stroke();
-    }
-  }
-
-  function drawMushrooms(px, py, tile, n) {
-    const cx = px + tile * (0.24 + n * 0.48);
-    const cy = py + tile * (0.64 + n * 0.12);
-    const size = tile * 0.035;
-    ctx.save();
-    ctx.globalCompositeOperation = "lighter";
-    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, size * 4);
-    glow.addColorStop(0, "rgba(95, 204, 173, 0.13)");
-    glow.addColorStop(1, "rgba(95, 204, 173, 0)");
-    ctx.fillStyle = glow;
-    ctx.beginPath();
-    ctx.arc(cx, cy, size * 4, 0, Math.PI * 2);
-    ctx.fill();
-    ctx.globalCompositeOperation = "source-over";
-    ctx.fillStyle = "rgba(114, 187, 159, 0.65)";
-    ctx.beginPath();
-    ctx.ellipse(cx, cy, size * 2.2, size * 1.25, 0, 0, Math.PI * 2);
-    ctx.fill();
-    ctx.fillStyle = "rgba(174, 228, 196, 0.5)";
-    ctx.fillRect(cx - size * 0.25, cy, Math.max(1, size * 0.5), size * 1.8);
-    if (n > 0.62) {
-      ctx.beginPath();
-      ctx.ellipse(cx + size * 2.3, cy + size * 0.7, size * 1.45, size * 0.9, 0, 0, Math.PI * 2);
-      ctx.fill();
-    }
-    ctx.restore();
-  }
-
-  function drawDecor(x, y, px, py, tile, seed) {
-    if (state.special.has(cellKey(x, y))) return;
-    const n = hash2(x, y, seed + 101);
-    if (n > 0.93) drawMushrooms(px, py, tile, n);
-    else if (n > 0.82) {
-      ctx.fillStyle = "rgba(114, 99, 76, 0.22)";
-      const bx = px + tile * (0.26 + hash2(x, y, seed + 7) * 0.45);
-      const by = py + tile * (0.35 + hash2(x, y, seed + 8) * 0.4);
-      ctx.beginPath();
-      ctx.ellipse(bx, by, tile * 0.035, tile * 0.022, 0.2, 0, Math.PI * 2);
-      ctx.fill();
-      ctx.fillStyle = "rgba(86, 74, 56, 0.22)";
-      ctx.beginPath();
-      ctx.ellipse(bx + tile * 0.08, by + tile * 0.05, tile * 0.025, tile * 0.016, -0.2, 0, Math.PI * 2);
-      ctx.fill();
-    }
-  }
-
-  function drawStartSigil(px, py, tile) {
-    const cx = px + tile * 0.5;
-    const cy = py + tile * 0.5;
-    ctx.save();
-    ctx.strokeStyle = "rgba(203, 160, 96, 0.18)";
-    ctx.lineWidth = Math.max(1, tile * 0.018);
-    ctx.setLineDash([tile * 0.06, tile * 0.08]);
-    ctx.beginPath();
-    ctx.arc(cx, cy, tile * 0.28, 0, Math.PI * 2);
-    ctx.stroke();
-    ctx.setLineDash([]);
-    ctx.strokeStyle = "rgba(214, 172, 105, 0.2)";
-    ctx.beginPath();
-    ctx.moveTo(cx, cy - tile * 0.12);
-    ctx.lineTo(cx + tile * 0.1, cy);
-    ctx.lineTo(cx, cy + tile * 0.12);
-    ctx.lineTo(cx - tile * 0.1, cy);
-    ctx.closePath();
-    ctx.stroke();
-    ctx.restore();
-  }
-
-  function drawExit(px, py, tile, time, seen) {
-    if (!seen) return;
-    const layout = state.maze;
-    const cx = px + tile * 0.5;
-    const cy = py + tile * 0.5;
-    const open = state.exitOpen;
-    const pulse = 0.5 + 0.5 * Math.sin(time * 2.6);
-    const color = open ? "#72d8c2" : "#a38556";
-
-    ctx.save();
-    ctx.translate(cx, cy);
-    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.46);
-    glow.addColorStop(0, open ? "rgba(91, 222, 199, 0.24)" : "rgba(190, 151, 87, 0.08)");
-    glow.addColorStop(1, open ? "rgba(91, 222, 199, 0)" : "rgba(190, 151, 87, 0)");
-    ctx.fillStyle = glow;
-    ctx.beginPath();
-    ctx.arc(0, 0, tile * 0.46, 0, Math.PI * 2);
-    ctx.fill();
-
-    ctx.strokeStyle = "rgba(0, 0, 0, 0.3)";
-    ctx.lineWidth = Math.max(1, tile * 0.02);
-    ctx.beginPath();
-    ctx.arc(0, 0, tile * 0.3, 0, Math.PI * 2);
-    ctx.stroke();
-
-    ctx.strokeStyle = open
-      ? "rgba(112, 221, 199, " + (0.58 + pulse * 0.24) + ")"
-      : "rgba(164, 130, 77, 0.45)";
-    ctx.lineWidth = Math.max(1.1, tile * 0.027);
-    ctx.setLineDash([tile * 0.1, tile * 0.06]);
-    ctx.lineDashOffset = open ? -time * tile * 0.16 : time * tile * 0.04;
-    ctx.beginPath();
-    ctx.arc(0, 0, tile * 0.25, 0, Math.PI * 2);
-    ctx.stroke();
-    ctx.setLineDash([]);
-
-    ctx.rotate(open ? time * 0.65 : time * 0.12);
-    ctx.strokeStyle = open ? "rgba(148, 245, 224, 0.7)" : "rgba(154, 121, 71, 0.25)";
-    ctx.lineWidth = Math.max(1, tile * 0.018);
-    for (let i = 0; i < 3; i += 1) {
-      ctx.beginPath();
-      ctx.arc(0, 0, tile * 0.19, (i * Math.PI * 2) / 3, (i * Math.PI * 2) / 3 + 0.9);
-      ctx.stroke();
-    }
-    ctx.rotate(open ? -time * 0.65 : -time * 0.12);
-
-    // Three sockets around the seal show whether the floor is complete.
-    for (let i = 0; i < 3; i += 1) {
-      const angle = -Math.PI / 2 + (i * Math.PI * 2) / 3;
-      const sx = Math.cos(angle) * tile * 0.36;
-      const sy = Math.sin(angle) * tile * 0.36;
-      ctx.save();
-      ctx.translate(sx, sy);
-      ctx.rotate(Math.PI / 4);
-      ctx.fillStyle = i < state.shards || open ? "rgba(241, 191, 105, 0.88)" : "rgba(89, 76, 56, 0.65)";
-      ctx.fillRect(-tile * 0.022, -tile * 0.022, tile * 0.044, tile * 0.044);
-      ctx.restore();
-    }
-
-    ctx.fillStyle = open ? "rgba(182, 255, 236, 0.8)" : "rgba(202, 166, 99, 0.25)";
-    ctx.beginPath();
-    ctx.arc(0, 0, Math.max(1.4, tile * 0.035), 0, Math.PI * 2);
-    ctx.fill();
-
-    if (open) {
-      ctx.strokeStyle = "rgba(118, 231, 210, " + (0.12 + pulse * 0.16) + ")";
-      ctx.lineWidth = 1;
-      ctx.beginPath();
-      ctx.arc(0, 0, tile * (0.31 + pulse * 0.07), 0, Math.PI * 2);
-      ctx.stroke();
-    }
-    ctx.restore();
-  }
-
-  function drawTrap(px, py, tile, trap) {
-    const cx = px + tile * 0.5;
-    const cy = py + tile * 0.5;
-    const s = tile * 0.3;
-    ctx.save();
-    ctx.translate(cx, cy);
-
-    const plate = ctx.createLinearGradient(0, -s, 0, s);
-    plate.addColorStop(0, "rgba(52, 43, 32, 0.7)");
-    plate.addColorStop(1, "rgba(20, 16, 12, 0.78)");
-    ctx.fillStyle = plate;
-    ctx.fillRect(-s, -s, s * 2, s * 2);
-    ctx.strokeStyle = trap.spent ? "rgba(112, 86, 62, 0.26)" : "rgba(193, 111, 78, 0.44)";
-    ctx.lineWidth = 1;
-    ctx.strokeRect(-s, -s, s * 2, s * 2);
-    ctx.strokeStyle = trap.spent ? "rgba(100, 77, 55, 0.2)" : "rgba(157, 80, 55, 0.3)";
-    ctx.beginPath();
-    ctx.moveTo(-s * 0.82, -s * 0.82);
-    ctx.lineTo(s * 0.82, s * 0.82);
-    ctx.moveTo(s * 0.82, -s * 0.82);
-    ctx.lineTo(-s * 0.82, s * 0.82);
-    ctx.stroke();
-
-    if (trap.spent) {
-      // Flattened nubs and a dried stain remain after the mechanism fires.
-      ctx.fillStyle = "rgba(89, 77, 60, 0.58)";
-      for (let i = 0; i < 4; i += 1) {
-        const ix = i % 2 === 0 ? -1 : 1;
-        const iy = i < 2 ? -1 : 1;
-        ctx.beginPath();
-        ctx.ellipse(ix * s * 0.34, iy * s * 0.34, s * 0.13, s * 0.075, i * 0.7, 0, Math.PI * 2);
-        ctx.fill();
-      }
-    } else {
-      for (let i = 0; i < 4; i += 1) {
-        const ix = i % 2 === 0 ? -1 : 1;
-        const iy = i < 2 ? -1 : 1;
-        const sx = ix * s * 0.38;
-        const sy = iy * s * 0.38;
-        const spike = ctx.createLinearGradient(sx, sy - s * 0.44, sx, sy + s * 0.26);
-        spike.addColorStop(0, "#e0cda6");
-        spike.addColorStop(0.45, "#a8916a");
-        spike.addColorStop(1, "#584a35");
-        ctx.fillStyle = spike;
-        ctx.beginPath();
-        ctx.moveTo(sx - s * 0.17, sy + s * 0.24);
-        ctx.lineTo(sx + s * 0.17, sy + s * 0.24);
-        ctx.lineTo(sx, sy - s * 0.44);
-        ctx.closePath();
-        ctx.fill();
-        ctx.strokeStyle = "rgba(35, 25, 18, 0.65)";
-        ctx.lineWidth = 0.8;
-        ctx.stroke();
-        ctx.fillStyle = "rgba(255, 244, 213, 0.35)";
-        ctx.beginPath();
-        ctx.moveTo(sx - s * 0.03, sy - s * 0.35);
-        ctx.lineTo(sx + s * 0.03, sy - s * 0.35);
-        ctx.lineTo(sx + s * 0.055, sy + s * 0.18);
-        ctx.lineTo(sx + s * 0.015, sy + s * 0.18);
-        ctx.closePath();
-        ctx.fill();
-      }
-    }
-    ctx.restore();
-  }
-
-  function drawGold(px, py, tile, time, item) {
-    if (item.collected) return;
-    const cx = px + tile * 0.5;
-    const cy = py + tile * 0.54;
-    const shimmer = 0.65 + 0.35 * Math.sin(time * 3.1 + (item.x + item.y) * 2.3);
-    ctx.save();
-    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, tile * 0.28);
-    glow.addColorStop(0, "rgba(235, 185, 95, 0.12)");
-    glow.addColorStop(1, "rgba(235, 185, 95, 0)");
-    ctx.fillStyle = glow;
-    ctx.beginPath();
-    ctx.arc(cx, cy, tile * 0.28, 0, Math.PI * 2);
-    ctx.fill();
-
-    const coins = [
-      { x: -tile * 0.075, y: 0, r: tile * 0.09 },
-      { x: tile * 0.07, y: tile * 0.015, r: tile * 0.075 },
-      { x: -tile * 0.015, y: -tile * 0.055, r: tile * 0.065 }
-    ];
-    coins.forEach(function (coin, i) {
-      ctx.fillStyle = i === 1 ? "#c88c3e" : "#e0ad5b";
-      ctx.beginPath();
-      ctx.ellipse(cx + coin.x, cy + coin.y, coin.r, coin.r * 0.42, -0.18, 0, Math.PI * 2);
-      ctx.fill();
-      ctx.strokeStyle = "rgba(85, 53, 22, 0.45)";
-      ctx.lineWidth = 0.75;
-      ctx.stroke();
-    });
-    ctx.globalAlpha = 0.55 * shimmer;
-    ctx.fillStyle = "#fff2c6";
-    ctx.fillRect(cx + tile * 0.11, cy - tile * 0.09, Math.max(1, tile * 0.018), Math.max(1, tile * 0.018));
-    ctx.restore();
-  }
-
-  function drawPotion(px, py, tile, time, item) {
-    if (item.collected) return;
-    const cx = px + tile * 0.5;
-    const cy = py + tile * 0.53;
-    const bob = Math.sin(time * 2.2 + item.x * 1.7) * tile * 0.008;
-    ctx.save();
-    ctx.translate(cx, cy + bob);
-    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.27);
-    glow.addColorStop(0, "rgba(190, 79, 83, 0.15)");
-    glow.addColorStop(1, "rgba(190, 79, 83, 0)");
-    ctx.fillStyle = glow;
-    ctx.beginPath();
-    ctx.arc(0, 0, tile * 0.27, 0, Math.PI * 2);
-    ctx.fill();
-
-    ctx.strokeStyle = "rgba(224, 186, 134, 0.68)";
-    ctx.lineWidth = Math.max(0.9, tile * 0.018);
-    ctx.beginPath();
-    ctx.moveTo(-tile * 0.04, -tile * 0.15);
-    ctx.lineTo(tile * 0.04, -tile * 0.15);
-    ctx.stroke();
-
-    ctx.fillStyle = "rgba(26, 21, 17, 0.8)";
-    ctx.beginPath();
-    ctx.moveTo(-tile * 0.055, -tile * 0.13);
-    ctx.lineTo(tile * 0.055, -tile * 0.13);
-    ctx.lineTo(tile * 0.115, tile * 0.03);
-    ctx.quadraticCurveTo(tile * 0.13, tile * 0.16, 0, tile * 0.17);
-    ctx.quadraticCurveTo(-tile * 0.13, tile * 0.16, -tile * 0.115, tile * 0.03);
-    ctx.closePath();
-    ctx.fill();
-    ctx.stroke();
-
-    ctx.fillStyle = "rgba(201, 81, 77, 0.85)";
-    ctx.beginPath();
-    ctx.moveTo(-tile * 0.09, tile * 0.055);
-    ctx.quadraticCurveTo(-tile * 0.09, tile * 0.13, 0, tile * 0.14);
-    ctx.quadraticCurveTo(tile * 0.09, tile * 0.13, tile * 0.09, tile * 0.055);
-    ctx.quadraticCurveTo(0, tile * 0.09, -tile * 0.09, tile * 0.055);
-    ctx.fill();
-    ctx.fillStyle = "rgba(255, 191, 163, 0.5)";
-    ctx.fillRect(-tile * 0.07, -tile * 0.08, Math.max(1, tile * 0.018), tile * 0.035);
-    ctx.restore();
-  }
-
-  function drawShard(px, py, tile, time, item) {
-    if (item.collected) return;
-    const cx = px + tile * 0.5;
-    const cy = py + tile * 0.49 + Math.sin(time * 2.3 + item.id * 2.1) * tile * 0.04;
-    const pulse = 0.72 + 0.28 * Math.sin(time * 2.8 + item.id);
-    ctx.save();
-    ctx.translate(cx, cy);
-
-    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.62);
-    glow.addColorStop(0, "rgba(255, 207, 121, 0.4)");
-    glow.addColorStop(0.4, "rgba(238, 174, 82, 0.16)");
-    glow.addColorStop(1, "rgba(231, 170, 76, 0)");
-    ctx.fillStyle = glow;
-    ctx.beginPath();
-    ctx.arc(0, 0, tile * 0.62, 0, Math.PI * 2);
-    ctx.fill();
-
-    // A slow orbit of warm motes and a faint containment ring make the shard
-    // legible even when its tile shares the same amber palette as the room.
-    const orbit = time * 1.4 + item.id * 2.1;
-    ctx.strokeStyle = "rgba(247, 201, 116, 0.18)";
-    ctx.lineWidth = Math.max(0.7, tile * 0.01);
-    ctx.beginPath();
-    ctx.ellipse(0, 0, tile * 0.24, tile * 0.085, 0, 0, Math.PI * 2);
-    ctx.stroke();
-    ctx.fillStyle = "rgba(255, 232, 170, 0.8)";
-    for (let i = 0; i < 3; i += 1) {
-      const angle = orbit + i * ((Math.PI * 2) / 3);
-      ctx.beginPath();
-      ctx.arc(
-        Math.cos(angle) * tile * 0.24,
-        Math.sin(angle) * tile * 0.085 - tile * 0.04,
-        Math.max(0.9, tile * 0.016),
-        0,
-        Math.PI * 2
-      );
-      ctx.fill();
-    }
-
-    ctx.scale(1, 1.12);
-    const w = tile * 0.135;
-    const h = tile * 0.255;
-    const grad = ctx.createLinearGradient(0, -h, 0, h);
-    grad.addColorStop(0, "#fff3c9");
-    grad.addColorStop(0.35, "#f4c471");
-    grad.addColorStop(0.78, "#d18b37");
-    grad.addColorStop(1, "#9b5b24");
-    ctx.fillStyle = grad;
-    ctx.beginPath();
-    ctx.moveTo(0, -h);
-    ctx.lineTo(w, -h * 0.18);
-    ctx.lineTo(0, h);
-    ctx.lineTo(-w, -h * 0.18);
-    ctx.closePath();
-    ctx.fill();
-    ctx.strokeStyle = "rgba(255, 239, 191, 0.55)";
-    ctx.lineWidth = Math.max(0.7, tile * 0.012);
-    ctx.stroke();
-
-    ctx.fillStyle = "rgba(255, 249, 219, 0.5)";
-    ctx.beginPath();
-    ctx.moveTo(0, -h);
-    ctx.lineTo(w * 0.42, -h * 0.2);
-    ctx.lineTo(0, h * 0.82);
-    ctx.lineTo(-w * 0.42, -h * 0.2);
-    ctx.closePath();
-    ctx.fill();
-
-    ctx.strokeStyle = "rgba(101, 56, 20, 0.44)";
-    ctx.lineWidth = 0.7;
-    ctx.beginPath();
-    ctx.moveTo(0, -h);
-    ctx.lineTo(0, h);
-    ctx.moveTo(-w, -h * 0.18);
-    ctx.lineTo(w, -h * 0.18);
-    ctx.stroke();
-
-    ctx.globalAlpha = 0.35 + pulse * 0.4;
-    ctx.fillStyle = "#fff2c4";
-    ctx.beginPath();
-    ctx.arc(w * 1.7, -h * 0.9, Math.max(0.7, tile * 0.014), 0, Math.PI * 2);
-    ctx.fill();
-    ctx.restore();
-  }
-
-  function drawTorchBase(torch, px, py, tile) {
-    const cx = px + tile * 0.5;
-    const cy = py + tile * 0.56;
-    ctx.save();
-    ctx.fillStyle = "rgba(14, 11, 7, 0.55)";
-    ctx.beginPath();
-    ctx.ellipse(cx, cy + tile * 0.06, tile * 0.08, tile * 0.035, 0, 0, Math.PI * 2);
-    ctx.fill();
-    ctx.strokeStyle = "rgba(91, 68, 41, 0.7)";
-    ctx.lineWidth = Math.max(1, tile * 0.025);
-    ctx.beginPath();
-    ctx.moveTo(cx, cy + tile * 0.07);
-    ctx.lineTo(cx, cy - tile * 0.05);
-    ctx.stroke();
-    ctx.fillStyle = "rgba(113, 82, 46, 0.8)";
-    ctx.fillRect(cx - tile * 0.045, cy - tile * 0.065, tile * 0.09, tile * 0.06);
-    ctx.restore();
-  }
-
-  function drawTorchFlame(torch, px, py, tile, time) {
-    const cx = px + tile * 0.5;
-    const cy = py + tile * 0.47;
-    const flicker = 0.84 + 0.16 * Math.sin(time * 9.3 + torch.phase) + 0.05 * Math.sin(time * 23 + torch.index);
-    const height = tile * 0.13 * flicker;
-    const width = tile * 0.055 * (0.9 + 0.1 * Math.sin(time * 7 + torch.phase));
-
-    ctx.save();
-    ctx.globalCompositeOperation = "lighter";
-    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, tile * 0.56);
-    glow.addColorStop(0, "rgba(255, 164, 67, 0.23)");
-    glow.addColorStop(0.4, "rgba(244, 128, 45, 0.08)");
-    glow.addColorStop(1, "rgba(244, 128, 45, 0)");
-    ctx.fillStyle = glow;
-    ctx.beginPath();
-    ctx.arc(cx, cy, tile * 0.56, 0, Math.PI * 2);
-    ctx.fill();
-
-    ctx.fillStyle = "rgba(255, 130, 42, 0.85)";
-    ctx.beginPath();
-    ctx.moveTo(cx, cy + tile * 0.04);
-    ctx.bezierCurveTo(
-      cx - width * 1.6,
-      cy + tile * 0.02,
-      cx - width * 1.15,
-      cy - height * 0.55,
-      cx,
-      cy - height
-    );
-    ctx.bezierCurveTo(
-      cx + width * 1.45,
-      cy - height * 0.58,
-      cx + width * 1.3,
-      cy + tile * 0.01,
-      cx,
-      cy + tile * 0.04
-    );
-    ctx.fill();
-
-    ctx.fillStyle = "rgba(255, 226, 146, 0.92)";
-    ctx.beginPath();
-    ctx.moveTo(cx, cy + tile * 0.025);
-    ctx.bezierCurveTo(
-      cx - width * 0.72,
-      cy,
-      cx - width * 0.5,
-      cy - height * 0.42,
-      cx,
-      cy - height * 0.68
-    );
-    ctx.bezierCurveTo(
-      cx + width * 0.75,
-      cy - height * 0.4,
-      cx + width * 0.65,
-      cy,
-      cx,
-      cy + tile * 0.025
-    );
-    ctx.fill();
-
-    ctx.globalAlpha = 0.8;
-    ctx.fillStyle = "#fff9df";
-    ctx.beginPath();
-    ctx.ellipse(cx, cy - height * 0.22, width * 0.3, height * 0.36, 0, 0, Math.PI * 2);
-    ctx.fill();
-    ctx.restore();
-  }
-
-  function drawPlayer(time) {
-    if (!state.player) return;
-    const player = state.player;
-    const tile = view.tile;
-    const px = view.ox + (player.renderX + 0.5) * tile;
-    const py = view.oy + (player.renderY + 0.5) * tile;
-    const walking = Math.abs(player.renderX - player.x) + Math.abs(player.renderY - player.y) > 0.03;
-    const walkWave = walking ? Math.sin(time * 18) : Math.sin(time * 2.4) * 0.4;
-    const bob = (walking ? Math.abs(Math.sin(time * 18)) : Math.sin(time * 2.4) * 0.25) * tile * 0.025;
-    const u = tile * 1.14;
-    const facing = player.facing;
-    const bump = player.bump > 0 ? Math.sin(time * 55) * tile * 0.025 : 0;
-
-    ctx.save();
-    ctx.translate(px + bump * (facing === "left" ? -1 : facing === "right" ? 1 : 0), py + bob);
-
-    // shadow
-    ctx.fillStyle = "rgba(0, 0, 0, 0.46)";
-    ctx.beginPath();
-    ctx.ellipse(0, u * 0.28, u * 0.21, u * 0.075, 0, 0, Math.PI * 2);
-    ctx.fill();
-
-    // boots, animated independently of the cloak
-    ctx.fillStyle = "#241d15";
-    ctx.beginPath();
-    ctx.ellipse(
-      -u * 0.075 + walkWave * u * 0.025,
-      u * 0.218,
-      u * 0.055,
-      u * 0.035,
-      0,
-      0,
-      Math.PI * 2
-    );
-    ctx.ellipse(
-      u * 0.075 - walkWave * u * 0.025,
-      u * 0.218,
-      u * 0.055,
-      u * 0.035,
-      0,
-      0,
-      Math.PI * 2
-    );
-    ctx.fill();
-
-    // cloak silhouette
-    const cloak = ctx.createLinearGradient(0, -u * 0.28, 0, u * 0.24);
-    cloak.addColorStop(0, "#6b867a");
-    cloak.addColorStop(0.52, "#49665d");
-    cloak.addColorStop(1, "#263a35");
-    ctx.fillStyle = cloak;
-    ctx.strokeStyle = "rgba(12, 15, 12, 0.82)";
-    ctx.lineWidth = Math.max(0.9, u * 0.018);
-    ctx.beginPath();
-    ctx.moveTo(-u * 0.155, u * 0.225);
-    ctx.quadraticCurveTo(-u * 0.27, u * 0.04, -u * 0.14, -u * 0.12);
-    ctx.quadraticCurveTo(0, -u * 0.245, u * 0.14, -u * 0.12);
-    ctx.quadraticCurveTo(u * 0.27, u * 0.04, u * 0.155, u * 0.225);
-    ctx.quadraticCurveTo(0, u * 0.275, -u * 0.155, u * 0.225);
-    ctx.closePath();
-    ctx.fill();
-    ctx.stroke();
-
-    // cape split / rim light
-    ctx.strokeStyle = "rgba(219, 198, 151, 0.34)";
-    ctx.lineWidth = Math.max(0.75, u * 0.012);
-    ctx.beginPath();
-    ctx.moveTo(-u * 0.1, u * 0.15);
-    ctx.quadraticCurveTo(-u * 0.04, u * 0.04, -u * 0.07, -u * 0.06);
-    ctx.stroke();
-    ctx.strokeStyle = "rgba(108, 194, 171, 0.18)";
-    ctx.beginPath();
-    ctx.moveTo(u * 0.11, u * 0.12);
-    ctx.lineTo(u * 0.17, u * 0.2);
-    ctx.stroke();
-
-    // gold clasp / scarf
-    ctx.fillStyle = "#d6a255";
-    ctx.beginPath();
-    ctx.ellipse(0, -u * 0.075, u * 0.045, u * 0.022, 0, 0, Math.PI * 2);
-    ctx.fill();
-
-    // hood
-    const hood = ctx.createRadialGradient(-u * 0.03, -u * 0.16, 0, 0, -u * 0.12, u * 0.19);
-    hood.addColorStop(0, "#e4d3ad");
-    hood.addColorStop(0.65, "#c3ab82");
-    hood.addColorStop(1, "#8d7657");
-    ctx.fillStyle = hood;
-    ctx.strokeStyle = "rgba(48, 36, 24, 0.72)";
-    ctx.lineWidth = Math.max(0.8, u * 0.015);
-    ctx.beginPath();
-    ctx.arc(0, -u * 0.13, u * 0.15, 0, Math.PI * 2);
-    ctx.fill();
-    ctx.stroke();
-
-    // face inside the hood
-    const faceOffset = facing === "left" ? -u * 0.035 : facing === "right" ? u * 0.035 : 0;
-    if (facing !== "up") {
-      ctx.fillStyle = "#201913";
-      ctx.beginPath();
-      ctx.ellipse(faceOffset, -u * 0.105, u * 0.082, u * 0.068, 0, 0, Math.PI * 2);
-      ctx.fill();
-      ctx.fillStyle = "rgba(246, 222, 174, 0.8)";
-      const eyeY = -u * 0.12;
-      const eyeGap = u * 0.026;
-      ctx.beginPath();
-      ctx.arc(faceOffset - eyeGap, eyeY, Math.max(0.65, u * 0.011), 0, Math.PI * 2);
-      ctx.arc(faceOffset + eyeGap, eyeY, Math.max(0.65, u * 0.011), 0, Math.PI * 2);
-      ctx.fill();
-    } else {
-      ctx.strokeStyle = "rgba(79, 61, 41, 0.55)";
-      ctx.lineWidth = Math.max(0.7, u * 0.012);
-      ctx.beginPath();
-      ctx.arc(0, -u * 0.13, u * 0.095, 0.15, Math.PI - 0.15);
-      ctx.stroke();
-    }
-
-    // hood peak and rim
-    ctx.strokeStyle = "rgba(246, 225, 184, 0.35)";
-    ctx.lineWidth = Math.max(0.7, u * 0.011);
-    ctx.beginPath();
-    ctx.arc(0, -u * 0.13, u * 0.15, -2.7, -1.5);
-    ctx.stroke();
-
-    // lantern on the side of the facing direction
-    const side = facing === "left" ? -1 : 1;
-    const lanternX = side * u * 0.22;
-    const lanternY = u * 0.02;
-    ctx.strokeStyle = "rgba(28, 20, 12, 0.85)";
-    ctx.lineWidth = Math.max(0.8, u * 0.014);
-    ctx.beginPath();
-    ctx.arc(lanternX, lanternY - u * 0.015, u * 0.045, Math.PI, Math.PI * 2);
-    ctx.stroke();
-    const lanternGlow = ctx.createRadialGradient(lanternX, lanternY + u * 0.02, 0, lanternX, lanternY + u * 0.02, u * 0.28);
-    lanternGlow.addColorStop(0, "rgba(255, 193, 96, 0.28)");
-    lanternGlow.addColorStop(1, "rgba(255, 163, 65, 0)");
-    ctx.fillStyle = lanternGlow;
-    ctx.beginPath();
-    ctx.arc(lanternX, lanternY + u * 0.02, u * 0.28, 0, Math.PI * 2);
-    ctx.fill();
-    ctx.fillStyle = "#2b2117";
-    ctx.fillRect(lanternX - u * 0.04, lanternY, u * 0.08, u * 0.085);
-    ctx.fillStyle = "#f6c36e";
-    ctx.fillRect(lanternX - u * 0.026, lanternY + u * 0.018, u * 0.052, u * 0.045);
-    ctx.fillStyle = "rgba(255, 249, 217, 0.9)";
-    ctx.fillRect(lanternX - u * 0.009, lanternY + u * 0.026, u * 0.018, u * 0.022);
-    ctx.strokeStyle = "rgba(92, 58, 25, 0.7)";
-    ctx.lineWidth = Math.max(0.65, u * 0.01);
-    ctx.strokeRect(lanternX - u * 0.04, lanternY, u * 0.08, u * 0.085);
-
-    // The blade is drawn as a brief ember arc in front of the explorer.
-    if (state.attackAnim > 0) {
-      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
-      const angle =
-        state.attackDir === "right"
-          ? 0
-          : state.attackDir === "down"
-            ? Math.PI / 2
-            : state.attackDir === "left"
-              ? Math.PI
-              : -Math.PI / 2;
-      ctx.save();
-      ctx.rotate(angle);
-      ctx.globalCompositeOperation = "lighter";
-      ctx.globalAlpha = Math.max(0, 1 - phase) * 0.9;
-      ctx.strokeStyle = "rgba(255, 219, 143, 0.95)";
-      ctx.lineWidth = Math.max(1, u * 0.04);
-      ctx.beginPath();
-      ctx.arc(u * 0.07, 0, u * (0.32 + phase * 0.2), -0.95, 0.95);
-      ctx.stroke();
-      ctx.strokeStyle = "rgba(255, 248, 219, 0.8)";
-      ctx.lineWidth = Math.max(0.7, u * 0.016);
-      ctx.beginPath();
-      ctx.arc(u * 0.07, 0, u * (0.24 + phase * 0.2), -0.7, 0.7);
-      ctx.stroke();
-      ctx.strokeStyle = "rgba(126, 220, 198, 0.55)";
-      ctx.lineWidth = Math.max(0.6, u * 0.012);
-      ctx.beginPath();
-      ctx.moveTo(0, u * 0.02);
-      ctx.lineTo(u * 0.52, u * 0.02);
-      ctx.stroke();
-      ctx.restore();
-    }
-
-    ctx.restore();
-  }
-
-  function drawWisp(wisp, time) {
-    if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
-    const tile = view.tile;
-    const cx = view.ox + (wisp.renderX + 0.5) * tile;
-    const cy = view.oy + (wisp.renderY + 0.5) * tile;
-    const chasing = wisp.alerted;
-    const bob = Math.sin(time * 2.15 + wisp.phase) * tile * 0.045;
-    const flicker = 0.82 + 0.18 * Math.sin(time * 8.1 + wisp.phase * 2);
-    const accent = chasing ? "213, 107, 83" : "126, 220, 198";
-    const bodyW = tile * 0.2;
-
-    ctx.save();
-    ctx.translate(cx, cy + bob);
-
-    ctx.globalCompositeOperation = "lighter";
-    const aura = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * (chasing ? 0.7 : 0.54));
-    aura.addColorStop(0, "rgba(" + accent + ", " + (chasing ? 0.24 : 0.16) + ")");
-    aura.addColorStop(0.48, "rgba(" + accent + ", 0.07)");
-    aura.addColorStop(1, "rgba(" + accent + ", 0)");
-    ctx.fillStyle = aura;
-    ctx.beginPath();
-    ctx.arc(0, 0, tile * (chasing ? 0.7 : 0.54), 0, Math.PI * 2);
-    ctx.fill();
-    ctx.globalCompositeOperation = "source-over";
-
-    // Rising ribbons of grave-smoke.
-    ctx.strokeStyle = "rgba(" + accent + ", " + (chasing ? 0.4 : 0.3) + ")";
-    ctx.lineWidth = Math.max(0.8, tile * 0.016);
-    ctx.lineCap = "round";
-    for (let i = 0; i < 3; i += 1) {
-      const drift = Math.sin(time * 2.6 + wisp.phase + i * 1.7) * tile * 0.05;
-      const origin = (i - 1) * tile * 0.085;
-      ctx.beginPath();
-      ctx.moveTo(origin, tile * 0.12);
-      ctx.bezierCurveTo(
-        origin + drift,
-        -tile * 0.02,
-        origin - drift * 0.6,
-        -tile * 0.22,
-        origin + drift * 0.4,
-        -tile * 0.38
-      );
-      ctx.stroke();
-    }
-
-    // Tattered cloak silhouette.
-    const body = ctx.createLinearGradient(0, -tile * 0.28, 0, tile * 0.2);
-    body.addColorStop(0, "rgba(186, 238, 226, 0.9)");
-    body.addColorStop(0.4, "rgba(96, 163, 156, 0.85)");
-    body.addColorStop(1, "rgba(19, 44, 43, 0.62)");
-    ctx.fillStyle = body;
-    ctx.strokeStyle = "rgba(" + accent + ", 0.55)";
-    ctx.lineWidth = Math.max(0.8, tile * 0.012);
-    ctx.beginPath();
-    ctx.moveTo(-bodyW, tile * 0.14);
-    ctx.quadraticCurveTo(-bodyW * 1.15, -tile * 0.18, 0, -tile * 0.27);
-    ctx.quadraticCurveTo(bodyW * 1.15, -tile * 0.18, bodyW, tile * 0.14);
-    ctx.lineTo(bodyW * 0.68, tile * 0.08);
-    ctx.lineTo(bodyW * 0.5, tile * 0.2);
-    ctx.lineTo(bodyW * 0.16, tile * 0.11);
-    ctx.lineTo(0, tile * 0.22);
-    ctx.lineTo(-bodyW * 0.2, tile * 0.1);
-    ctx.lineTo(-bodyW * 0.52, tile * 0.19);
-    ctx.lineTo(-bodyW * 0.66, tile * 0.08);
-    ctx.closePath();
-    ctx.fill();
-    ctx.stroke();
-
-    // Hollow face and ember eyes.
-    ctx.fillStyle = "rgba(9, 19, 19, 0.72)";
-    ctx.beginPath();
-    ctx.ellipse(0, -tile * 0.115, bodyW * 0.55, tile * 0.075, 0, 0, Math.PI * 2);
-    ctx.fill();
-    const eyeColor = chasing ? "rgba(255, 160, 120, 0.95)" : "rgba(255, 232, 173, 0.9)";
-    ctx.fillStyle = eyeColor;
-    ctx.shadowColor = eyeColor;
-    ctx.shadowBlur = tile * 0.1;
-    const eyeY = -tile * 0.12;
-    const eyeX = tile * 0.048;
-    ctx.beginPath();
-    ctx.arc(-eyeX, eyeY, Math.max(0.9, tile * 0.017), 0, Math.PI * 2);
-    ctx.arc(eyeX, eyeY, Math.max(0.9, tile * 0.017), 0, Math.PI * 2);
-    ctx.fill();
-    ctx.shadowBlur = 0;
-
-    // A slow pulse travels down the body when it has noticed the player.
-    if (chasing) {
-      ctx.globalAlpha = 0.4 + 0.25 * Math.sin(time * 5 + wisp.phase);
-      ctx.strokeStyle = "rgba(232, 140, 110, 0.7)";
-      ctx.lineWidth = Math.max(0.7, tile * 0.012);
-      ctx.beginPath();
-      ctx.moveTo(-bodyW * 0.45, -tile * 0.02);
-      ctx.quadraticCurveTo(0, tile * 0.04, bodyW * 0.45, -tile * 0.02);
-      ctx.stroke();
-      ctx.globalAlpha = 1;
-    }
-
-    ctx.fillStyle = "rgba(255, 226, 168, " + (0.35 + flicker * 0.3) + ")";
-    ctx.beginPath();
-    ctx.arc(0, tile * 0.015, Math.max(0.8, tile * 0.018), 0, Math.PI * 2);
-    ctx.fill();
-    ctx.restore();
-  }
-
-  function drawParticles(tile) {
-    state.particles.forEach(function (p) {
-      if (p.dust) return;
-      const alpha = clamp(p.life / p.maxLife, 0, 1);
-      const screen = worldToScreen(p.x, p.y);
-      ctx.globalAlpha = alpha;
-      ctx.fillStyle = p.color;
-      ctx.beginPath();
-      ctx.arc(screen.x, screen.y, Math.max(0.8, p.size * tile), 0, Math.PI * 2);
-      ctx.fill();
-    });
-    ctx.globalAlpha = 1;
-  }
-
-  function drawDust(tile, time) {
-    if (!state.dust.length) return;
-    const w = view.w;
-    const h = view.h;
-    ctx.save();
-    ctx.globalCompositeOperation = "lighter";
-    state.dust.forEach(function (mote) {
-      const x = ((mote.x * (w + 40) + time * mote.speed * 32) % (w + 40)) - 20;
-      const y = mote.y * h + Math.sin(time * 0.35 + mote.phase) * 8;
-      ctx.globalAlpha = mote.alpha * (0.6 + 0.4 * Math.sin(time * 0.7 + mote.phase));
-      ctx.fillStyle = "#d5b57c";
-      ctx.beginPath();
-      ctx.arc(x, y, mote.size * Math.max(0.7, tile / 42), 0, Math.PI * 2);
-      ctx.fill();
-    });
-    ctx.restore();
-    ctx.globalAlpha = 1;
-  }
-
-  function drawParticlesDust(tile) {
-    state.particles.forEach(function (p) {
-      if (!p.dust) return;
-      const alpha = clamp(p.life / p.maxLife, 0, 1) * 0.6;
-      const screen = worldToScreen(p.x, p.y);
-      ctx.globalAlpha = alpha;
-      ctx.fillStyle = p.color;
-      ctx.beginPath();
-      ctx.arc(screen.x, screen.y, Math.max(0.6, p.size * tile), 0, Math.PI * 2);
-      ctx.fill();
-    });
-    ctx.globalAlpha = 1;
-  }
-
-  function drawScene(time, shakeX, shakeY) {
-    const layout = state.maze;
-    if (!layout) return;
-    const tile = view.tile;
-    const seed = state.runSeed;
-    const preview = state.preview;
-
-    ctx.save();
-    ctx.translate(shakeX, shakeY);
-
-    // Deep background behind the letterboxed board.
-    ctx.fillStyle = "#060504";
-    ctx.fillRect(-30, -30, view.w + 60, view.h + 60);
-
-    const ambient = ctx.createRadialGradient(
-      view.w * 0.5,
-      view.h * 0.42,
-      0,
-      view.w * 0.5,
-      view.h * 0.42,
-      Math.max(view.w, view.h) * 0.7
-    );
-    ambient.addColorStop(0, "rgba(58, 43, 25, 0.16)");
-    ambient.addColorStop(1, "rgba(3, 3, 2, 0)");
-    ctx.fillStyle = ambient;
-    ctx.fillRect(0, 0, view.w, view.h);
-
-    // Only visible/remembered cells are painted. In menu preview mode the
-    // complete layout acts as a dim, living backdrop.
-    const minX = Math.max(0, Math.floor(-view.ox / tile) - 1);
-    const maxX = Math.min(layout.width - 1, Math.ceil((view.w - view.ox) / tile) + 1);
-    const minY = Math.max(0, Math.floor(-view.oy / tile) - 1);
-    const maxY = Math.min(layout.height - 1, Math.ceil((view.h - view.oy) / tile) + 1);
-
-    for (let y = minY; y <= maxY; y += 1) {
-      for (let x = minX; x <= maxX; x += 1) {
-        if (!preview && !state.seen[y][x]) continue;
-        const px = view.ox + x * tile;
-        const py = view.oy + y * tile;
-        if (layout.grid[y][x] === 1) {
-          drawWallTile(x, y, px, py, tile, layout, seed);
-        } else {
-          drawFloorTile(x, y, px, py, tile, layout, seed);
-          drawDecor(x, y, px, py, tile, seed);
-        }
-      }
-    }
-
-    // Start rune.
-    if (preview || state.seen[layout.start.y][layout.start.x]) {
-      const start = cellToScreen(layout.start.x, layout.start.y);
-      drawStartSigil(start.x, start.y, tile);
-    }
-
-    // Traps and the portal.
-    layout.traps.forEach(function (trap) {
-      if (!preview && !state.seen[trap.y][trap.x]) return;
-      const pos = cellToScreen(trap.x, trap.y);
-      drawTrap(pos.x, pos.y, tile, trap);
-    });
-
-    const exitPos = cellToScreen(layout.exit.x, layout.exit.y);
-    drawExit(exitPos.x, exitPos.y, tile, time, preview || state.seen[layout.exit.y][layout.exit.x]);
-
-    // Collectibles.
-    layout.gold.forEach(function (item) {
-      if (!preview && !state.seen[item.y][item.x]) return;
-      const pos = cellToScreen(item.x, item.y);
-      drawGold(pos.x, pos.y, tile, time, item);
-    });
-    layout.potions.forEach(function (item) {
-      if (!preview && !state.seen[item.y][item.x]) return;
-      const pos = cellToScreen(item.x, item.y);
-      drawPotion(pos.x, pos.y, tile, time, item);
-    });
-    layout.shards.forEach(function (item) {
-      if (!preview && !state.seen[item.y][item.x]) return;
-      const pos = cellToScreen(item.x, item.y);
-      drawShard(pos.x, pos.y, tile, time, item);
-    });
-
-    // Sconces have a physical bracket below the flames.
-    layout.torches.forEach(function (torch) {
-      if (!preview && !state.seen[torch.y][torch.x]) return;
-      const pos = cellToScreen(torch.x, torch.y);
-      drawTorchBase(torch, pos.x, pos.y, tile);
-    });
-
-    state.wisps.forEach(function (wisp) {
-      if (!preview && !state.seen[wisp.y][wisp.x]) return;
-      if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
-      drawWisp(wisp, time);
-    });
-
-    drawParticlesDust(tile);
-    drawPlayer(time);
-    ctx.restore();
-  }
-
-  function drawLighting(time, shakeX, shakeY) {
-    if (!lightCtx || !view.ready) return;
-    const tile = view.tile;
-    const layout = state.maze;
-    const dpr = view.dpr;
-    const w = view.w;
-    const h = view.h;
-
-    lightCtx.setTransform(1, 0, 0, 1, 0, 0);
-    lightCtx.clearRect(0, 0, lightCanvas.width, lightCanvas.height);
-    lightCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
-
-    const darkness = state.preview ? 0.54 : 0.76;
-    lightCtx.globalCompositeOperation = "source-over";
-    lightCtx.fillStyle = "rgba(3, 4, 5, " + darkness + ")";
-    lightCtx.fillRect(0, 0, w, h);
-    lightCtx.globalCompositeOperation = "destination-out";
-
-    function punch(x, y, radius, strength) {
-      if (radius <= 0) return;
-      const gradient = lightCtx.createRadialGradient(x, y, 0, x, y, radius);
-      gradient.addColorStop(0, "rgba(0, 0, 0, " + strength + ")");
-      gradient.addColorStop(0.38, "rgba(0, 0, 0, " + strength * 0.78 + ")");
-      gradient.addColorStop(0.72, "rgba(0, 0, 0, " + strength * 0.28 + ")");
-      gradient.addColorStop(1, "rgba(0, 0, 0, 0)");
-      lightCtx.fillStyle = gradient;
-      lightCtx.beginPath();
-      lightCtx.arc(x, y, radius, 0, Math.PI * 2);
-      lightCtx.fill();
-    }
-
-    const flicker = 0.92 + 0.055 * Math.sin(time * 6.1) + 0.025 * Math.sin(time * 13.7 + 1.2);
-    const playerScreen = worldToScreen(
-      state.player.renderX + 0.5,
-      state.player.renderY + 0.5
-    );
-    // A soft outer diffusion reveals remembered stonework beyond the hot core
-    // of the lantern without making every corridor equally bright.
-    punch(playerScreen.x + shakeX, playerScreen.y + shakeY, tile * 6.8 * flicker, 0.24);
-    punch(playerScreen.x + shakeX, playerScreen.y + shakeY, tile * 4.65 * flicker, 0.985);
-
-    if (state.attackAnim > 0) {
-      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
-      const targetPos = worldToScreen(state.attackTarget.x + 0.5, state.attackTarget.y + 0.5);
-      punch(
-        targetPos.x + shakeX,
-        targetPos.y + shakeY,
-        tile * (0.7 + phase * 0.75),
-        0.28 + (1 - phase) * 0.55
-      );
-    }
-
-    layout.torches.forEach(function (torch) {
-      if (!state.preview && !state.seen[torch.y][torch.x]) return;
-      const pos = worldToScreen(torch.x + 0.5, torch.y + 0.53);
-      punch(
-        pos.x + shakeX,
-        pos.y + shakeY,
-        tile * (2.02 + 0.1 * Math.sin(time * 8 + torch.phase)),
-        0.66
-      );
-    });
-
-    state.wisps.forEach(function (wisp) {
-      if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
-      if (!state.preview && !state.seen[wisp.y][wisp.x]) return;
-      const pos = worldToScreen(wisp.renderX + 0.5, wisp.renderY + 0.5);
-      punch(
-        pos.x + shakeX,
-        pos.y + shakeY,
-        tile * (wisp.alerted ? 1.25 : 1.02),
-        wisp.alerted ? 0.42 : 0.3
-      );
-    });
-
-    if (state.shards < 3) {
-      layout.shards.forEach(function (item) {
-        if (item.collected) return;
-        if (!state.preview && !state.seen[item.y][item.x]) return;
-        const pos = worldToScreen(item.x + 0.5, item.y + 0.5);
-        punch(pos.x + shakeX, pos.y + shakeY, tile * 0.92, 0.4);
-      });
-    }
-
-    const exit = layout.exit;
-    if (state.exitOpen && (state.preview || state.seen[exit.y][exit.x])) {
-      const pos = worldToScreen(exit.x + 0.5, exit.y + 0.5);
-      punch(pos.x + shakeX, pos.y + shakeY, tile * (1.55 + 0.12 * Math.sin(time * 2.5)), 0.62);
-    }
-
-    lightCtx.globalCompositeOperation = "source-over";
-    ctx.setTransform(1, 0, 0, 1, 0, 0);
-    ctx.drawImage(lightCanvas, 0, 0, board.width, board.height);
-    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
-  }
-
-  function drawPostGlow(time, shakeX, shakeY) {
-    const tile = view.tile;
-    const layout = state.maze;
-
-    ctx.save();
-    ctx.globalCompositeOperation = "lighter";
-
-    // Warm pool around the explorer.
-    const playerPos = worldToScreen(state.player.renderX + 0.5, state.player.renderY + 0.5);
-    const playerGlow = ctx.createRadialGradient(
-      playerPos.x + shakeX,
-      playerPos.y + shakeY,
-      tile * 0.15,
-      playerPos.x + shakeX,
-      playerPos.y + shakeY,
-      tile * 1.55
-    );
-    playerGlow.addColorStop(0, "rgba(255, 193, 103, 0.2)");
-    playerGlow.addColorStop(0.45, "rgba(255, 163, 70, 0.075)");
-    playerGlow.addColorStop(1, "rgba(255, 147, 52, 0)");
-    ctx.fillStyle = playerGlow;
-    ctx.beginPath();
-    ctx.arc(playerPos.x + shakeX, playerPos.y + shakeY, tile * 1.95, 0, Math.PI * 2);
-    ctx.fill();
-
-    if (state.attackAnim > 0) {
-      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
-      const targetPos = cellToScreen(state.attackTarget.x, state.attackTarget.y);
-      const x = targetPos.x + tile * 0.5 + shakeX;
-      const y = targetPos.y + tile * 0.5 + shakeY;
-      const attackGlow = ctx.createRadialGradient(x, y, 0, x, y, tile * (0.55 + phase * 0.5));
-      attackGlow.addColorStop(0, "rgba(255, 226, 158, " + (0.28 * (1 - phase)).toFixed(3) + ")");
-      attackGlow.addColorStop(0.55, "rgba(255, 170, 84, " + (0.1 * (1 - phase)).toFixed(3) + ")");
-      attackGlow.addColorStop(1, "rgba(255, 150, 60, 0)");
-      ctx.fillStyle = attackGlow;
-      ctx.beginPath();
-      ctx.arc(x, y, tile * (0.55 + phase * 0.5), 0, Math.PI * 2);
-      ctx.fill();
-    }
-
-    // Sconce flames and their bloom.
-    layout.torches.forEach(function (torch) {
-      if (!state.preview && !state.seen[torch.y][torch.x]) return;
-      const pos = cellToScreen(torch.x, torch.y);
-      const x = pos.x + shakeX;
-      const y = pos.y + shakeY;
-      const glow = ctx.createRadialGradient(
-        x + tile * 0.5,
-        y + tile * 0.46,
-        0,
-        x + tile * 0.5,
-        y + tile * 0.46,
-        tile * 0.75
-      );
-      glow.addColorStop(0, "rgba(255, 177, 82, 0.18)");
-      glow.addColorStop(0.45, "rgba(255, 136, 52, 0.055)");
-      glow.addColorStop(1, "rgba(255, 116, 34, 0)");
-      ctx.fillStyle = glow;
-      ctx.beginPath();
-      ctx.arc(x + tile * 0.5, y + tile * 0.46, tile * 0.75, 0, Math.PI * 2);
-      ctx.fill();
-      drawTorchFlame(torch, x, y, tile, time);
-    });
-
-    state.wisps.forEach(function (wisp) {
-      if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
-      if (!state.preview && !state.seen[wisp.y][wisp.x]) return;
-      const pos = cellToScreen(wisp.renderX, wisp.renderY);
-      const x = pos.x + tile * 0.5 + shakeX;
-      const y = pos.y + tile * 0.5 + shakeY;
-      const pulse = 0.7 + 0.3 * Math.sin(time * 3.4 + wisp.phase);
-      const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.58);
-      glow.addColorStop(
-        0,
-        wisp.alerted
-          ? "rgba(226, 116, 89, " + 0.12 * pulse + ")"
-          : "rgba(118, 220, 197, " + 0.085 * pulse + ")"
-      );
-      glow.addColorStop(1, "rgba(0, 0, 0, 0)");
-      ctx.fillStyle = glow;
-      ctx.beginPath();
-      ctx.arc(x, y, tile * 0.58, 0, Math.PI * 2);
-      ctx.fill();
-    });
-
-    if (state.exitOpen) {
-      const exit = layout.exit;
-      if (state.preview || state.seen[exit.y][exit.x]) {
-        const pos = cellToScreen(exit.x, exit.y);
-        const x = pos.x + tile * 0.5 + shakeX;
-        const y = pos.y + tile * 0.5 + shakeY;
-        const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.9);
-        glow.addColorStop(0, "rgba(95, 230, 206, 0.16)");
-        glow.addColorStop(1, "rgba(95, 230, 206, 0)");
-        ctx.fillStyle = glow;
-        ctx.beginPath();
-        ctx.arc(x, y, tile * 0.9, 0, Math.PI * 2);
-        ctx.fill();
-      }
-    }
-
-    // Lantern pinprick.
-    const side = state.player.facing === "left" ? -1 : 1;
-    const lantern = {
-      x: playerPos.x + side * tile * 0.22 + shakeX,
-      y: playerPos.y + tile * 0.02 + shakeY
-    };
-    const lanternGlow = ctx.createRadialGradient(lantern.x, lantern.y, 0, lantern.x, lantern.y, tile * 0.24);
-    lanternGlow.addColorStop(0, "rgba(255, 219, 137, 0.34)");
-    lanternGlow.addColorStop(1, "rgba(255, 165, 70, 0)");
-    ctx.fillStyle = lanternGlow;
-    ctx.beginPath();
-    ctx.arc(lantern.x, lantern.y, tile * 0.24, 0, Math.PI * 2);
-    ctx.fill();
-
-    // Uncollected shards glow faintly through the lantern light.
-    layout.shards.forEach(function (item) {
-      if (item.collected) return;
-      if (!state.preview && !state.seen[item.y][item.x]) return;
-      const pos = cellToScreen(item.x, item.y);
-      const x = pos.x + tile * 0.5 + shakeX;
-      const y = pos.y + tile * 0.5 + shakeY;
-      const pulse = 0.7 + 0.3 * Math.sin(time * 2.6 + item.id);
-      const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.32);
-      glow.addColorStop(0, "rgba(249, 199, 105, " + 0.13 * pulse + ")");
-      glow.addColorStop(1, "rgba(249, 199, 105, 0)");
-      ctx.fillStyle = glow;
-      ctx.beginPath();
-      ctx.arc(x, y, tile * 0.32, 0, Math.PI * 2);
-      ctx.fill();
-    });
-
-    ctx.restore();
-  }
-
-  function drawGhostArchitecture(shakeX, shakeY) {
-    if (state.preview || !state.maze) return;
-    const layout = state.maze;
-    const tile = view.tile;
-    const minX = Math.max(0, Math.floor(-view.ox / tile) - 1);
-    const maxX = Math.min(layout.width - 1, Math.ceil((view.w - view.ox) / tile) + 1);
-    const minY = Math.max(0, Math.floor(-view.oy / tile) - 1);
-    const maxY = Math.min(layout.height - 1, Math.ceil((view.h - view.oy) / tile) + 1);
-
-    const player = state.player;
-    ctx.save();
-    ctx.translate(shakeX, shakeY);
-    for (let y = minY; y <= maxY; y += 1) {
-      for (let x = minX; x <= maxX; x += 1) {
-        if (state.seen[y][x]) continue;
-        if (layout.grid[y][x] === 1) continue;
-        const distance = Math.hypot(x - player.x, y - player.y);
-        const fade = clamp(1 - (distance - 6.5) / 13.5, 0.1, 1);
-        const px = view.ox + x * tile;
-        const py = view.oy + y * tile;
-
-        // Unexplored corridors are not lit rooms; they are a memory of the
-        // floor plan, a thread of warm stone that fades into the dark.
-        ctx.globalAlpha = fade;
-        ctx.fillStyle = "rgba(62, 51, 36, 0.34)";
-        ctx.fillRect(px + 1, py + 1, tile - 2, tile - 2);
-        ctx.globalAlpha = fade * 0.62;
-        ctx.strokeStyle = "rgba(153, 122, 79, 0.13)";
-        ctx.lineWidth = 1;
-        ctx.strokeRect(px + 1.5, py + 1.5, tile - 3, tile - 3);
-        if (tile > 30 && hash2(x, y, 311) > 0.72) {
-          ctx.globalAlpha = fade * 0.48;
-          ctx.strokeStyle = "rgba(0, 0, 0, 0.4)";
-          ctx.beginPath();
-          ctx.moveTo(px + tile * 0.28, py + tile * 0.34);
-          ctx.lineTo(px + tile * 0.48, py + tile * 0.54);
-          ctx.stroke();
-        }
-      }
-    }
-    ctx.globalAlpha = 1;
-    ctx.restore();
-  }
-
-  function drawVignette() {
-    const w = view.w;
-    const h = view.h;
-    const radius = Math.max(w, h) * 0.72;
-    const inner = Math.min(w, h) * 0.18;
-    const gradient = ctx.createRadialGradient(w / 2, h / 2, inner, w / 2, h / 2, radius);
-    gradient.addColorStop(0, "rgba(0, 0, 0, 0)");
-    gradient.addColorStop(0.58, "rgba(0, 0, 0, 0.12)");
-    gradient.addColorStop(1, "rgba(0, 0, 0, 0.68)");
-    ctx.fillStyle = gradient;
-    ctx.fillRect(0, 0, w, h);
-
-    if (state.wispThreat) {
-      const threat = ctx.createRadialGradient(
-        w / 2,
-        h / 2,
-        Math.min(w, h) * 0.3,
-        w / 2,
-        h / 2,
-        radius
-      );
-      threat.addColorStop(0, "rgba(80, 190, 168, 0)");
-      threat.addColorStop(0.62, "rgba(74, 178, 158, 0.035)");
-      threat.addColorStop(1, "rgba(57, 150, 134, 0.14)");
-      ctx.fillStyle = threat;
-      ctx.fillRect(0, 0, w, h);
-    }
-
-    if (state.flash > 0) {
-      ctx.fillStyle = "rgba(146, 35, 22, " + state.flash * 0.24 + ")";
-      ctx.fillRect(0, 0, w, h);
-    }
-
-    if (state.shake > 0.15) {
-      ctx.fillStyle = "rgba(0, 0, 0, " + state.shake * 0.012 + ")";
-      ctx.fillRect(0, 0, w, h);
-    }
-  }
-
-  function renderFrame(time) {
-    if (!view.ready) return;
-    const dpr = view.dpr;
-    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
-    ctx.clearRect(0, 0, view.w, view.h);
-
-    const shakeX = Math.sin(time * 91) * state.shake * 0.35;
-    const shakeY = Math.cos(time * 77) * state.shake * 0.3;
-
-    drawScene(time, shakeX, shakeY);
-    drawLighting(time, shakeX, shakeY);
-    drawGhostArchitecture(shakeX, shakeY);
-    drawPostGlow(time, shakeX, shakeY);
-    drawDust(view.tile, time);
-    drawParticles(view.tile);
-    drawVignette();
-  }
-
-  /* ------------------------------------------------------------------ */
-  /* Minimap                                                            */
-  /* ------------------------------------------------------------------ */
-
-  function drawMinimap(time) {
-    if (!mctx || !mapView.ready || !state.maze) return;
-    const dpr = mapView.dpr;
-    const w = mapView.w;
-    const h = mapView.h;
-    const layout = state.maze;
-    mctx.setTransform(dpr, 0, 0, dpr, 0, 0);
-    mctx.clearRect(0, 0, w, h);
-
-    mctx.fillStyle = "#080705";
-    mctx.fillRect(0, 0, w, h);
-
-    const pad = 8;
-    const cell = Math.min((w - pad * 2) / layout.width, (h - pad * 2) / layout.height);
-    const ox = (w - layout.width * cell) / 2;
-    const oy = (h - layout.height * cell) / 2;
-
-    const glow = mctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, Math.max(w, h) * 0.58);
-    glow.addColorStop(0, "rgba(95, 76, 49, 0.09)");
-    glow.addColorStop(1, "rgba(8, 7, 5, 0)");
-    mctx.fillStyle = glow;
-    mctx.fillRect(0, 0, w, h);
-
-    for (let y = 0; y < layout.height; y += 1) {
-      for (let x = 0; x < layout.width; x += 1) {
-        if (!state.seen[y][x]) continue;
-        const px = ox + x * cell;
-        const py = oy + y * cell;
-        if (layout.grid[y][x] === 1) {
-          mctx.fillStyle = "rgba(77, 65, 47, 0.52)";
-          mctx.fillRect(px + 0.2, py + 0.2, Math.max(0.6, cell - 0.4), Math.max(0.6, cell - 0.4));
-        } else {
-          mctx.fillStyle = "rgba(134, 111, 77, 0.64)";
-          mctx.fillRect(px + 0.35, py + 0.35, Math.max(0.7, cell - 0.7), Math.max(0.7, cell - 0.7));
-        }
-      }
-    }
-
-    // Start point.
-    if (state.seen[layout.start.y][layout.start.x]) {
-      const sx = ox + (layout.start.x + 0.5) * cell;
-      const sy = oy + (layout.start.y + 0.5) * cell;
-      mctx.strokeStyle = "rgba(210, 174, 117, 0.45)";
-      mctx.lineWidth = 1;
-      mctx.beginPath();
-      mctx.arc(sx, sy, Math.max(1.2, cell * 0.24), 0, Math.PI * 2);
-      mctx.stroke();
-    }
-
-    layout.shards.forEach(function (item) {
-      if (item.collected || !state.seen[item.y][item.x]) return;
-      const x = ox + (item.x + 0.5) * cell;
-      const y = oy + (item.y + 0.5) * cell;
-      mctx.save();
-      mctx.translate(x, y);
-      mctx.rotate(Math.PI / 4);
-      mctx.fillStyle = "#e5b76d";
-      mctx.shadowColor = "rgba(229, 183, 109, 0.7)";
-      mctx.shadowBlur = 5;
-      const size = Math.max(1.3, cell * 0.24);
-      mctx.fillRect(-size, -size, size * 2, size * 2);
-      mctx.restore();
-    });
-
-    state.wisps.forEach(function (wisp) {
-      if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
-      if (!state.seen[wisp.y][wisp.x]) return;
-      const x = ox + (wisp.renderX + 0.5) * cell;
-      const y = oy + (wisp.renderY + 0.5) * cell;
-      mctx.strokeStyle = wisp.alerted ? "rgba(221, 122, 99, 0.92)" : "rgba(118, 216, 195, 0.75)";
-      mctx.lineWidth = 1;
-      mctx.beginPath();
-      mctx.arc(x, y, Math.max(1.4, cell * 0.26), 0, Math.PI * 2);
-      mctx.stroke();
-      mctx.fillStyle = wisp.alerted ? "rgba(213, 107, 83, 0.6)" : "rgba(118, 216, 195, 0.4)";
-      mctx.beginPath();
-      mctx.arc(x, y, Math.max(0.6, cell * 0.1), 0, Math.PI * 2);
-      mctx.fill();
-    });
-
-    const exit = layout.exit;
-    if (state.seen[exit.y][exit.x]) {
-      const x = ox + (exit.x + 0.5) * cell;
-      const y = oy + (exit.y + 0.5) * cell;
-      mctx.strokeStyle = state.exitOpen ? "#6ad5be" : "rgba(137, 117, 84, 0.65)";
-      mctx.lineWidth = state.exitOpen ? 1.4 : 1;
-      mctx.beginPath();
-      mctx.arc(x, y, Math.max(1.7, cell * 0.3), 0, Math.PI * 2);
-      mctx.stroke();
-      if (state.exitOpen) {
-        mctx.fillStyle = "rgba(105, 220, 195, 0.45)";
-        mctx.beginPath();
-        mctx.arc(x, y, Math.max(0.8, cell * 0.12), 0, Math.PI * 2);
-        mctx.fill();
-      }
-    }
-
-    const px = ox + (state.player.renderX + 0.5) * cell;
-    const py = oy + (state.player.renderY + 0.5) * cell;
-    const pulse = 0.5 + 0.5 * Math.sin(time * 3.2);
-    mctx.strokeStyle = "rgba(242, 213, 160, " + (0.16 + pulse * 0.2) + ")";
-    mctx.lineWidth = 1;
-    mctx.beginPath();
-    mctx.arc(px, py, Math.max(2.2, cell * (0.36 + pulse * 0.12)), 0, Math.PI * 2);
-    mctx.stroke();
-    mctx.fillStyle = "#f2d398";
-    mctx.shadowColor = "rgba(242, 211, 152, 0.9)";
-    mctx.shadowBlur = 7;
-    mctx.beginPath();
-    mctx.arc(px, py, Math.max(1.4, cell * 0.2), 0, Math.PI * 2);
-    mctx.fill();
-    mctx.shadowBlur = 0;
-    state.mapDirty = false;
-  }
-
   /* ------------------------------------------------------------------ */
   /* Update loop                                                        */
   /* ------------------------------------------------------------------ */
@@ -4267,7 +3064,7 @@
       const direction = activeDirection();
       if (direction && now >= state.nextMoveAt) {
         tryMove(direction);
-        state.nextMoveAt = now + 0.118;
+        state.nextMoveAt = now + TURN_CADENCE;
       }
       if (state.lastHudTick > 0.22) {
         state.lastHudTick = 0;
@@ -4292,19 +3089,20 @@
       }
     }
 
-    if (state.wisps.length && state.phase !== "paused" && state.phase !== "help" && state.phase !== "records") {
+    const monsters = allMonsters();
+    if (monsters.length && state.phase !== "paused" && state.phase !== "help" && state.phase !== "records") {
       const ease = 1 - Math.exp(-19 * dt);
-      state.wisps.forEach(function (wisp) {
-        wisp.renderX += (wisp.x - wisp.renderX) * ease;
-        wisp.renderY += (wisp.y - wisp.renderY) * ease;
-        if (Math.abs(wisp.x - wisp.renderX) < 0.004) wisp.renderX = wisp.x;
-        if (Math.abs(wisp.y - wisp.renderY) < 0.004) wisp.renderY = wisp.y;
+      monsters.forEach(function (monster) {
+        monster.renderX += (monster.x - monster.renderX) * ease;
+        monster.renderY += (monster.y - monster.renderY) * ease;
+        if (Math.abs(monster.x - monster.renderX) < 0.004) monster.renderX = monster.x;
+        if (Math.abs(monster.y - monster.renderY) < 0.004) monster.renderY = monster.y;
       });
     }
 
     if (state.phase === "playing") {
       const wasThreat = state.wispThreat;
-      updateWispThreat();
+      updateMonsterThreat();
       if (wasThreat !== state.wispThreat) updateBoardStatus();
       if (state.wispThreat && state.elapsed - state.lastWispSound > 5.5) {
         state.lastWispSound = state.elapsed;
@@ -4340,10 +3138,10 @@
     dt = Math.min(0.06, Math.max(0, dt));
 
     update(dt);
-    renderFrame(now);
+    if (renderer) renderer.renderFrame(now);
     if (now - state.lastMapDraw > 0.085 || state.mapDirty) {
       state.lastMapDraw = now;
-      drawMinimap(now);
+      if (renderer) renderer.drawMinimap(now);
     }
     window.requestAnimationFrame(frame);
   }
@@ -4379,12 +3177,49 @@
               x: w.x,
               y: w.y,
               alerted: w.alerted,
+              slain: w.slain,
               dormant: entitiesApi ? entitiesApi.isDormant(w, state.elapsed) : false
             };
           }),
+          sentries: state.sentries.map(function (s) {
+            return {
+              x: s.x,
+              y: s.y,
+              hp: s.hp,
+              maxHp: s.maxHp,
+              enraged: s.enraged,
+              alerted: s.alerted,
+              slain: s.slain,
+              dormant: entitiesApi ? entitiesApi.isDormant(s, state.elapsed) : false
+            };
+          }),
+          bats: state.bats.map(function (b) {
+            return {
+              x: b.x,
+              y: b.y,
+              alerted: b.alerted,
+              slain: b.slain,
+              dormant: entitiesApi ? entitiesApi.isDormant(b, state.elapsed) : false
+            };
+          }),
+          weapon: {
+            id: state.weapon.id,
+            name: weaponsApi ? weaponsApi.getWeapon(state.weapon.id).name : state.weapon.id,
+            charges: state.weapon.charges,
+            maxCharges: state.weapon.maxCharges
+          },
+          weaponPickups: state.maze
+            ? (state.maze.weapons || []).map(function (item) {
+                return { x: item.x, y: item.y, id: item.id, collected: item.collected };
+              })
+            : [],
           damageTaken: state.damageTaken,
           wispHits: state.wispHits,
           wispsSlain: state.wispsSlain,
+          sentriesSlain: state.sentriesSlain,
+          batsSlain: state.batsSlain,
+          weaponsPicked: state.weaponsPicked,
+          monstersSlain: state.wispsSlain + state.sentriesSlain + state.batsSlain,
           attacks: state.attacks,
           attackReadyIn: Math.max(0, state.attackReadyAt - performance.now() / 1000),
           wispThreat: state.wispThreat,
@@ -4420,16 +3255,22 @@
         state.player.renderY = y;
         state.moves += 1;
         state.turns += 1;
-        const occupied = entitiesApi ? entitiesApi.wispAt(state.wisps, x, y, state.elapsed) : null;
-        if (occupied) entitiesApi.banish(occupied, state.elapsed, entitiesApi.BANISH_SECONDS);
+        const occupied = entitiesApi ? entitiesApi.monsterAt(allMonsters(), x, y, state.elapsed) : null;
+        if (occupied) banishToLair(occupied);
         revealAround();
         resolveCell(x, y);
-        updateWispThreat();
+        updateMonsterThreat();
         updateHUD(true);
         return true;
       },
       attack: function () {
         return performAttack();
+      },
+      equipWeapon: function (id) {
+        if (state.phase !== "playing" || !weaponsApi || !weaponsApi.isWeaponId(id)) return false;
+        state.weapon = weaponsApi.equipWeapon(state.weapon, id);
+        updateHUD(true);
+        return true;
       },
       face: function (direction) {
         if (state.phase !== "playing" || !DIRECTIONS[direction]) return false;

```

**js/maze.js** · +71/-10

```diff
--- a/js/maze.js
+++ b/js/maze.js
@@ -3,10 +3,16 @@
  * Pure, dependency-free logic shared by the game and the Node test suite.
  */
 (function (root, factory) {
-  const api = factory();
+  const weapons =
+    root && root.DungeonWeapons
+      ? root.DungeonWeapons
+      : typeof require === "function"
+        ? require("./weapons.js")
+        : null;
+  const api = factory(weapons);
   if (typeof module === "object" && module.exports) module.exports = api;
   if (root) root.DungeonMaze = api;
-})(typeof globalThis !== "undefined" ? globalThis : this, function () {
+})(typeof globalThis !== "undefined" ? globalThis : this, function (weaponsApi) {
   "use strict";
 
   const LEVELS = [
@@ -23,6 +29,9 @@
       potions: 1,
       torches: 7,
       wisps: 1,
+      sentries: 0,
+      bats: 1,
+      weaponDrops: 1,
       wispSpeed: 3
     },
     {
@@ -38,6 +47,9 @@
       potions: 1,
       torches: 8,
       wisps: 2,
+      sentries: 1,
+      bats: 1,
+      weaponDrops: 2,
       wispSpeed: 2
     },
     {
@@ -53,6 +65,9 @@
       potions: 2,
       torches: 9,
       wisps: 3,
+      sentries: 2,
+      bats: 2,
+      weaponDrops: 2,
       wispSpeed: 2
     }
   ];
@@ -371,12 +386,16 @@
   }
 
   /**
-   * Pick wisp lairs in the deeper half of the maze, away from the entrance,
-   * the portal and the torch sanctuaries. Distance tiers keep the count
-   * reliable on unusual layouts instead of silently dropping enemies.
+   * Pick monster lairs in the deeper half of the maze, away from the
+   * entrance, the portal and the torch sanctuaries. Distance tiers keep the
+   * count reliable on unusual layouts instead of silently dropping enemies.
+   * All kinds share the same `blocked` set, so two lairs never overlap.
    */
-  function selectWisps(openCells, count, blocked, sanctuaryKeys, distances, maxDistance, exit, rng) {
+  function selectLairs(openCells, count, blocked, sanctuaryKeys, distances, maxDistance, exit, rng, options) {
     if (count <= 0) return [];
+    const opts = options || {};
+    const spacing = opts.spacing || 5;
+    const fallbackDistance = opts.fallbackDistance === undefined ? 4 : opts.fallbackDistance;
     const safeFromExit = function (cell) {
       return Math.abs(cell.x - exit.x) + Math.abs(cell.y - exit.y) >= 2;
     };
@@ -403,7 +422,7 @@
         return (
           !blocked.has(keyOf(cell.x, cell.y)) &&
           !sanctuaryKeys.has(keyOf(cell.x, cell.y)) &&
-          distances[cell.y][cell.x] >= 4 &&
+          distances[cell.y][cell.x] >= fallbackDistance &&
           safeFromExit(cell)
         );
       });
@@ -414,8 +433,23 @@
       });
     }
 
-    return selectSpaced(pool, count, 5, blocked, rng).map(function (cell, i) {
+    return selectSpaced(pool, count, spacing, blocked, rng).map(function (cell, i) {
       return { x: cell.x, y: cell.y, index: i };
+    });
+  }
+
+  /**
+   * Place collectible weapons on their own spaced tiles and assign each a
+   * distinct id from the floor's pool. Determinism comes from the shared rng.
+   */
+  function selectWeaponPickups(openCells, count, blocked, rng, floorIndex) {
+    if (count <= 0 || !weaponsApi) return [];
+    const cells = selectSpaced(openCells, count, 4, blocked, rng);
+    const used = [];
+    return cells.map(function (cell) {
+      const id = weaponsApi.pickWeaponId(floorIndex, rng, used);
+      used.push(id);
+      return { x: cell.x, y: cell.y, id: id, collected: false };
     });
   }
 
@@ -477,7 +511,7 @@
         return keyOf(cell.x, cell.y);
       })
     );
-    const wisps = selectWisps(
+    const wisps = selectLairs(
       openCells,
       config.wisps || 0,
       blocked,
@@ -485,8 +519,32 @@
       distances,
       maxDistance,
       exit,
-      rng
+      rng,
+      { spacing: 5, fallbackDistance: 4 }
     );
+    const sentries = selectLairs(
+      openCells,
+      config.sentries || 0,
+      blocked,
+      sanctuaryKeys,
+      distances,
+      maxDistance,
+      exit,
+      rng,
+      { spacing: 4, fallbackDistance: 3 }
+    );
+    const bats = selectLairs(
+      openCells,
+      config.bats || 0,
+      blocked,
+      sanctuaryKeys,
+      distances,
+      maxDistance,
+      exit,
+      rng,
+      { spacing: 3, fallbackDistance: 3 }
+    );
+    const weapons = selectWeaponPickups(openCells, config.weaponDrops || 0, blocked, rng, index);
 
     let floorCount = 0;
     for (let y = 0; y < height; y += 1) {
@@ -507,7 +565,10 @@
       traps: traps,
       torches: torches,
       sanctuaries: sanctuaries,
+      weapons: weapons,
       wisps: wisps,
+      sentries: sentries,
+      bats: bats,
       wispSpeed: config.wispSpeed || 2,
       distances: distances,
       maxDistance: maxDistance,

```

**js/progress.js** · +36/-3

```diff
--- a/js/progress.js
+++ b/js/progress.js
@@ -10,7 +10,7 @@
 })(typeof globalThis !== "undefined" ? globalThis : this, function () {
   "use strict";
 
-  const VERSION = 2;
+  const VERSION = 3;
 
   const ACHIEVEMENTS = [
     {
@@ -79,7 +79,7 @@
     {
       id: "wisp-warden",
       name: "避影者",
-      description: "抵达第 III 层且未被游魂触碰",
+      description: "抵达第 III 层且未被怪物触碰",
       icon: "ghost",
       check: function (run) {
         return run.depth >= 3 && run.wispHits === 0;
@@ -88,7 +88,7 @@
     {
       id: "wisp-slayer",
       name: "熄魂者",
-      description: "单局用余烬之刃熄灭 2 只游魂",
+      description: "单局熄灭 2 只游魂",
       icon: "blade",
       check: function (run) {
         return run.wispsSlain >= 2;
@@ -101,6 +101,33 @@
       icon: "heart",
       check: function (run) {
         return Boolean(run.won) && run.health === 1;
+      }
+    },
+    {
+      id: "weapon-collector",
+      name: "拾刃者",
+      description: "单局拾取 2 把武器",
+      icon: "blade",
+      check: function (run) {
+        return run.weaponsPicked >= 2;
+      }
+    },
+    {
+      id: "bone-breaker",
+      name: "碎骨者",
+      description: "单局击败 2 只骸骨守卫",
+      icon: "shield",
+      check: function (run) {
+        return run.sentriesSlain >= 2;
+      }
+    },
+    {
+      id: "bat-bane",
+      name: "驱蝠者",
+      description: "单局击落 3 只余烬蝠",
+      icon: "ghost",
+      check: function (run) {
+        return run.batsSlain >= 3;
       }
     }
   ];
@@ -129,6 +156,7 @@
       totalShards: 0,
       totalGold: 0,
       totalWispsSlain: 0,
+      totalMonstersSlain: 0,
       achievements: {}
     };
   }
@@ -146,6 +174,7 @@
     clean.totalShards = toCount(raw.totalShards);
     clean.totalGold = toCount(raw.totalGold);
     clean.totalWispsSlain = toCount(raw.totalWispsSlain);
+    clean.totalMonstersSlain = toCount(raw.totalMonstersSlain);
 
     const unlocked = raw.achievements;
     if (unlocked && typeof unlocked === "object" && !Array.isArray(unlocked)) {
@@ -170,6 +199,9 @@
       damage: toCount(source.damage),
       wispHits: toCount(source.wispHits),
       wispsSlain: toCount(source.wispsSlain),
+      sentriesSlain: toCount(source.sentriesSlain),
+      batsSlain: toCount(source.batsSlain),
+      weaponsPicked: toCount(source.weaponsPicked),
       attacks: toCount(source.attacks),
       traps: toCount(source.traps),
       explored: Math.min(100, toCount(source.explored)),
@@ -205,6 +237,7 @@
     next.totalShards += context.shards;
     next.totalGold += context.gold;
     next.totalWispsSlain += context.wispsSlain;
+    next.totalMonstersSlain += context.wispsSlain + context.sentriesSlain + context.batsSlain;
 
     const newBestScore = context.score > before.bestScore;
     const newBestTime =

```

**js/renderer.js** · +2152/-0

```diff
--- /dev/null
+++ b/js/renderer.js
@@ -0,0 +1,2152 @@
+/*
+ * Dungeon Explorer — canvas world renderer, lighting and minimap.
+ * Extracted from game.js to keep game state/UI separate from drawing code.
+ * Classic script so the game can also be opened directly from disk.
+ */
+(function (root) {
+  "use strict";
+
+  function createRenderer(options) {
+    const opts = options || {};
+    const canvas = opts.canvas;
+    const ctx = opts.ctx;
+    const minimap = opts.minimap;
+    const mctx = opts.mctx || (minimap ? minimap.getContext("2d") : null);
+    const state = opts.getState();
+    const view = opts.getView();
+    const mapView = opts.getMapView();
+    const entitiesApi = opts.entitiesApi || null;
+    const weaponsApi = opts.weaponsApi || null;
+    const clamp = opts.clamp;
+    const hash2 = opts.hash2;
+    const cellKey = opts.cellKey;
+    const ATTACK_ANIM = opts.attackAnim || 0.28;
+
+    let lightCanvas = document.createElement("canvas");
+    let lightCtx = lightCanvas.getContext("2d");
+
+    function cellToScreen(x, y) {
+      return {
+        x: view.ox + x * view.tile,
+        y: view.oy + y * view.tile
+      };
+    }
+
+    function worldToScreen(x, y) {
+      return cellToScreen(x, y);
+    }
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
+    // The equipped weapon determines the shape and colour of the swing arc.
+    if (state.attackAnim > 0) {
+      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
+      const weapon = weaponsApi
+        ? weaponsApi.getWeapon(state.attackWeapon || (state.weapon && state.weapon.id))
+        : null;
+      const rgb = weapon ? weapon.glow : "255, 219, 143";
+      const pattern = weapon ? weapon.pattern : "single";
+      const angle =
+        state.attackDir === "right"
+          ? 0
+          : state.attackDir === "down"
+            ? Math.PI / 2
+            : state.attackDir === "left"
+              ? Math.PI
+              : -Math.PI / 2;
+      const reach = pattern === "line" ? 1.55 : pattern === "cleave" ? 0.92 : 1;
+      const spread = pattern === "cleave" ? 1.28 : pattern === "line" ? 0.42 : 0.95;
+      ctx.save();
+      ctx.rotate(angle);
+      ctx.globalCompositeOperation = "lighter";
+      ctx.globalAlpha = Math.max(0, 1 - phase) * 0.92;
+      ctx.strokeStyle = "rgba(" + rgb + ", 0.95)";
+      ctx.lineWidth = Math.max(1, u * (state.attackWeapon === "maul" ? 0.052 : 0.04));
+      ctx.beginPath();
+      ctx.arc(u * 0.07, 0, u * (0.32 + phase * 0.2) * reach, -spread, spread);
+      ctx.stroke();
+      ctx.strokeStyle = "rgba(255, 248, 219, 0.82)";
+      ctx.lineWidth = Math.max(0.7, u * 0.016);
+      ctx.beginPath();
+      ctx.arc(u * 0.07, 0, u * (0.24 + phase * 0.2) * reach, -spread * 0.72, spread * 0.72);
+      ctx.stroke();
+      // A short thrust line reads as reach for the glaive and as a lunging
+      // strike for the other blades.
+      ctx.strokeStyle = "rgba(" + rgb + ", 0.58)";
+      ctx.lineWidth = Math.max(0.6, u * 0.013);
+      ctx.beginPath();
+      ctx.moveTo(0, u * 0.02);
+      ctx.lineTo(u * (pattern === "line" ? 2.05 : 0.58) * (0.7 + phase * 0.45), u * 0.02);
+      ctx.stroke();
+      ctx.restore();
+    }
+
+    ctx.restore();
+  }
+
+  function drawWisp(wisp, time) {
+    if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
+    const tile = view.tile;
+    const cx = view.ox + (wisp.renderX + 0.5) * tile;
+    const cy = view.oy + (wisp.renderY + 0.5) * tile;
+    const chasing = wisp.alerted;
+    const bob = Math.sin(time * 2.15 + wisp.phase) * tile * 0.045;
+    const flicker = 0.82 + 0.18 * Math.sin(time * 8.1 + wisp.phase * 2);
+    const accent = chasing ? "213, 107, 83" : "126, 220, 198";
+    const bodyW = tile * 0.2;
+
+    ctx.save();
+    ctx.translate(cx, cy + bob);
+
+    ctx.globalCompositeOperation = "lighter";
+    const aura = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * (chasing ? 0.7 : 0.54));
+    aura.addColorStop(0, "rgba(" + accent + ", " + (chasing ? 0.24 : 0.16) + ")");
+    aura.addColorStop(0.48, "rgba(" + accent + ", 0.07)");
+    aura.addColorStop(1, "rgba(" + accent + ", 0)");
+    ctx.fillStyle = aura;
+    ctx.beginPath();
+    ctx.arc(0, 0, tile * (chasing ? 0.7 : 0.54), 0, Math.PI * 2);
+    ctx.fill();
+    ctx.globalCompositeOperation = "source-over";
+
+    // Rising ribbons of grave-smoke.
+    ctx.strokeStyle = "rgba(" + accent + ", " + (chasing ? 0.4 : 0.3) + ")";
+    ctx.lineWidth = Math.max(0.8, tile * 0.016);
+    ctx.lineCap = "round";
+    for (let i = 0; i < 3; i += 1) {
+      const drift = Math.sin(time * 2.6 + wisp.phase + i * 1.7) * tile * 0.05;
+      const origin = (i - 1) * tile * 0.085;
+      ctx.beginPath();
+      ctx.moveTo(origin, tile * 0.12);
+      ctx.bezierCurveTo(
+        origin + drift,
+        -tile * 0.02,
+        origin - drift * 0.6,
+        -tile * 0.22,
+        origin + drift * 0.4,
+        -tile * 0.38
+      );
+      ctx.stroke();
+    }
+
+    // Tattered cloak silhouette.
+    const body = ctx.createLinearGradient(0, -tile * 0.28, 0, tile * 0.2);
+    body.addColorStop(0, "rgba(186, 238, 226, 0.9)");
+    body.addColorStop(0.4, "rgba(96, 163, 156, 0.85)");
+    body.addColorStop(1, "rgba(19, 44, 43, 0.62)");
+    ctx.fillStyle = body;
+    ctx.strokeStyle = "rgba(" + accent + ", 0.55)";
+    ctx.lineWidth = Math.max(0.8, tile * 0.012);
+    ctx.beginPath();
+    ctx.moveTo(-bodyW, tile * 0.14);
+    ctx.quadraticCurveTo(-bodyW * 1.15, -tile * 0.18, 0, -tile * 0.27);
+    ctx.quadraticCurveTo(bodyW * 1.15, -tile * 0.18, bodyW, tile * 0.14);
+    ctx.lineTo(bodyW * 0.68, tile * 0.08);
+    ctx.lineTo(bodyW * 0.5, tile * 0.2);
+    ctx.lineTo(bodyW * 0.16, tile * 0.11);
+    ctx.lineTo(0, tile * 0.22);
+    ctx.lineTo(-bodyW * 0.2, tile * 0.1);
+    ctx.lineTo(-bodyW * 0.52, tile * 0.19);
+    ctx.lineTo(-bodyW * 0.66, tile * 0.08);
+    ctx.closePath();
+    ctx.fill();
+    ctx.stroke();
+
+    // Hollow face and ember eyes.
+    ctx.fillStyle = "rgba(9, 19, 19, 0.72)";
+    ctx.beginPath();
+    ctx.ellipse(0, -tile * 0.115, bodyW * 0.55, tile * 0.075, 0, 0, Math.PI * 2);
+    ctx.fill();
+    const eyeColor = chasing ? "rgba(255, 160, 120, 0.95)" : "rgba(255, 232, 173, 0.9)";
+    ctx.fillStyle = eyeColor;
+    ctx.shadowColor = eyeColor;
+    ctx.shadowBlur = tile * 0.1;
+    const eyeY = -tile * 0.12;
+    const eyeX = tile * 0.048;
+    ctx.beginPath();
+    ctx.arc(-eyeX, eyeY, Math.max(0.9, tile * 0.017), 0, Math.PI * 2);
+    ctx.arc(eyeX, eyeY, Math.max(0.9, tile * 0.017), 0, Math.PI * 2);
+    ctx.fill();
+    ctx.shadowBlur = 0;
+
+    // A slow pulse travels down the body when it has noticed the player.
+    if (chasing) {
+      ctx.globalAlpha = 0.4 + 0.25 * Math.sin(time * 5 + wisp.phase);
+      ctx.strokeStyle = "rgba(232, 140, 110, 0.7)";
+      ctx.lineWidth = Math.max(0.7, tile * 0.012);
+      ctx.beginPath();
+      ctx.moveTo(-bodyW * 0.45, -tile * 0.02);
+      ctx.quadraticCurveTo(0, tile * 0.04, bodyW * 0.45, -tile * 0.02);
+      ctx.stroke();
+      ctx.globalAlpha = 1;
+    }
+
+    ctx.fillStyle = "rgba(255, 226, 168, " + (0.35 + flicker * 0.3) + ")";
+    ctx.beginPath();
+    ctx.arc(0, tile * 0.015, Math.max(0.8, tile * 0.018), 0, Math.PI * 2);
+    ctx.fill();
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
+  /* ------------------------------------------------------------------ */
+  /* Monster and weapon helpers                                         */
+  /* ------------------------------------------------------------------ */
+
+  function allMonsters() {
+    return [].concat(state.wisps || [], state.sentries || [], state.bats || []);
+  }
+
+  function isMonsterAwake(monster) {
+    if (!monster || monster.slain) return false;
+    if (entitiesApi) return !entitiesApi.isDormant(monster, state.elapsed);
+    return !(monster.dormantUntil > state.elapsed);
+  }
+
+  function visibleMonsters(preview) {
+    return allMonsters().filter(function (monster) {
+      if (!isMonsterAwake(monster)) return false;
+      if (preview) return true;
+      return Boolean(state.seen[monster.y] && state.seen[monster.y][monster.x]);
+    });
+  }
+
+  function monsterGlowRgb(monster) {
+    const kind = monster.kind || "wisp";
+    if (kind === "sentry") {
+      return monster.enraged ? "240, 124, 86" : monster.alerted ? "232, 170, 96" : "190, 176, 132";
+    }
+    if (kind === "bat") {
+      return monster.alerted ? "255, 146, 98" : "196, 112, 82";
+    }
+    return monster.alerted ? "226, 116, 89" : "118, 220, 197";
+  }
+
+  function drawMonster(monster, time) {
+    const kind = monster.kind || "wisp";
+    if (kind === "sentry") drawSentry(monster, time);
+    else if (kind === "bat") drawBat(monster, time);
+    else drawWisp(monster, time);
+  }
+
+  function drawWeaponPickup(px, py, tile, time, item) {
+    if (item.collected) return;
+    const weapon = weaponsApi ? weaponsApi.getWeapon(item.id) : null;
+    const accent = weapon ? weapon.accent : "#f2b55c";
+    const rgb = weapon ? weapon.glow : "255, 198, 120";
+    const icon = weapon ? weapon.icon : "blade";
+    const cx = px + tile * 0.5;
+    const cy = py + tile * 0.5 + Math.sin(time * 2.1 + item.x * 1.3) * tile * 0.025;
+    const pointer = Math.sin(time * 1.7 + item.y) * 0.14 - 0.55;
+
+    ctx.save();
+    ctx.translate(cx, cy);
+
+    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, tile * 0.52);
+    glow.addColorStop(0, "rgba(" + rgb + ", 0.28)");
+    glow.addColorStop(0.52, "rgba(" + rgb + ", 0.08)");
+    glow.addColorStop(1, "rgba(" + rgb + ", 0)");
+    ctx.fillStyle = glow;
+    ctx.beginPath();
+    ctx.arc(0, 0, tile * 0.52, 0, Math.PI * 2);
+    ctx.fill();
+
+    // A small rune circle on the flagstones marks a weapon as loot, not decor.
+    ctx.strokeStyle = "rgba(" + rgb + ", 0.58)";
+    ctx.lineWidth = Math.max(1, tile * 0.02);
+    ctx.beginPath();
+    ctx.ellipse(0, tile * 0.2, tile * 0.23, tile * 0.08, 0, 0, Math.PI * 2);
+    ctx.stroke();
+    ctx.fillStyle = "rgba(" + rgb + ", 0.16)";
+    ctx.beginPath();
+    ctx.ellipse(0, tile * 0.2, tile * 0.23, tile * 0.08, 0, 0, Math.PI * 2);
+    ctx.fill();
+
+    ctx.rotate(pointer);
+    ctx.lineCap = "round";
+
+    if (icon === "hammer") {
+      // Bonebreaker maul: long haft and a heavy squared head.
+      ctx.strokeStyle = "#7c5a36";
+      ctx.lineWidth = Math.max(1.5, tile * 0.055);
+      ctx.beginPath();
+      ctx.moveTo(0, tile * 0.27);
+      ctx.lineTo(0, -tile * 0.12);
+      ctx.stroke();
+      const head = ctx.createLinearGradient(-tile * 0.17, 0, tile * 0.17, 0);
+      head.addColorStop(0, "#c9b89b");
+      head.addColorStop(0.5, accent);
+      head.addColorStop(1, "#8f6c4a");
+      ctx.fillStyle = head;
+      ctx.strokeStyle = "rgba(35, 24, 16, 0.7)";
+      ctx.lineWidth = Math.max(0.8, tile * 0.016);
+      ctx.beginPath();
+      ctx.moveTo(-tile * 0.17 + tile * 0.035, -tile * 0.25);
+      ctx.arcTo(tile * 0.17, -tile * 0.25, tile * 0.17, -tile * 0.09, tile * 0.035);
+      ctx.arcTo(tile * 0.17, -tile * 0.09, -tile * 0.17, -tile * 0.09, tile * 0.035);
+      ctx.arcTo(-tile * 0.17, -tile * 0.09, -tile * 0.17, -tile * 0.25, tile * 0.035);
+      ctx.arcTo(-tile * 0.17, -tile * 0.25, tile * 0.17, -tile * 0.25, tile * 0.035);
+      ctx.closePath();
+      ctx.fill();
+      ctx.stroke();
+      ctx.fillStyle = "rgba(255, 244, 220, 0.35)";
+      ctx.fillRect(-tile * 0.12, -tile * 0.23, tile * 0.24, Math.max(1, tile * 0.022));
+    } else if (icon === "glaive") {
+      // Ashen glaive: a long shaft topped with a curved ember blade.
+      ctx.strokeStyle = "#7c5a36";
+      ctx.lineWidth = Math.max(1.3, tile * 0.045);
+      ctx.beginPath();
+      ctx.moveTo(0, tile * 0.3);
+      ctx.lineTo(0, -tile * 0.08);
+      ctx.stroke();
+      const blade = ctx.createLinearGradient(0, -tile * 0.32, 0, -tile * 0.02);
+      blade.addColorStop(0, "#fff2cc");
+      blade.addColorStop(0.5, accent);
+      blade.addColorStop(1, "#b8753a");
+      ctx.fillStyle = blade;
+      ctx.strokeStyle = "rgba(70, 44, 22, 0.65)";
+      ctx.lineWidth = Math.max(0.7, tile * 0.014);
+      ctx.beginPath();
+      ctx.moveTo(0, -tile * 0.34);
+      ctx.quadraticCurveTo(tile * 0.2, -tile * 0.2, tile * 0.12, -tile * 0.01);
+      ctx.lineTo(0, -tile * 0.07);
+      ctx.quadraticCurveTo(-tile * 0.04, -tile * 0.2, 0, -tile * 0.34);
+      ctx.closePath();
+      ctx.fill();
+      ctx.stroke();
+    } else if (icon === "dagger") {
+      // Twin fangs: two short blades fanned out from one grip.
+      for (let i = -1; i <= 1; i += 2) {
+        ctx.save();
+        ctx.rotate(i * 0.32);
+        const blade = ctx.createLinearGradient(0, -tile * 0.3, 0, tile * 0.06);
+        blade.addColorStop(0, "#e9fff8");
+        blade.addColorStop(0.45, accent);
+        blade.addColorStop(1, "#3f7e71");
+        ctx.fillStyle = blade;
+        ctx.strokeStyle = "rgba(24, 48, 43, 0.7)";
+        ctx.lineWidth = Math.max(0.7, tile * 0.014);
+        ctx.beginPath();
+        ctx.moveTo(0, -tile * 0.32);
+        ctx.lineTo(tile * 0.055, -tile * 0.06);
+        ctx.lineTo(0, tile * 0.05);
+        ctx.lineTo(-tile * 0.055, -tile * 0.06);
+        ctx.closePath();
+        ctx.fill();
+        ctx.stroke();
+        ctx.strokeStyle = "#6d4c2d";
+        ctx.lineWidth = Math.max(1, tile * 0.03);
+        ctx.beginPath();
+        ctx.moveTo(0, tile * 0.04);
+        ctx.lineTo(0, tile * 0.17);
+        ctx.stroke();
+        ctx.restore();
+      }
+    } else {
+      // Fallback single ember blade.
+      ctx.strokeStyle = "#6d4c2d";
+      ctx.lineWidth = Math.max(1.2, tile * 0.04);
+      ctx.beginPath();
+      ctx.moveTo(0, tile * 0.16);
+      ctx.lineTo(0, tile * 0.27);
+      ctx.stroke();
+      ctx.fillStyle = accent;
+      ctx.beginPath();
+      ctx.moveTo(0, -tile * 0.32);
+      ctx.lineTo(tile * 0.06, -tile * 0.05);
+      ctx.lineTo(0, tile * 0.15);
+      ctx.lineTo(-tile * 0.06, -tile * 0.05);
+      ctx.closePath();
+      ctx.fill();
+    }
+
+    // A drifting glint signals that the weapon can be picked up.
+    const glint = 0.45 + 0.55 * Math.sin(time * 4.2 + item.x * 2.7);
+    ctx.globalAlpha = 0.35 + glint * 0.55;
+    ctx.fillStyle = "#fff8dc";
+    ctx.beginPath();
+    ctx.arc(tile * 0.16, -tile * 0.22, Math.max(0.8, tile * 0.016), 0, Math.PI * 2);
+    ctx.fill();
+    ctx.globalAlpha = 1;
+    ctx.restore();
+  }
+
+  function drawSentry(sentry, time) {
+    if (!isMonsterAwake(sentry)) return;
+    const tile = view.tile;
+    const cx = view.ox + (sentry.renderX + 0.5) * tile;
+    const cy = view.oy + (sentry.renderY + 0.5) * tile;
+    const alert = sentry.alerted;
+    const enraged = sentry.enraged;
+    const accent = enraged ? "240, 124, 86" : alert ? "232, 170, 96" : "190, 176, 132";
+    const u = tile * 1.06;
+    const bob = Math.sin(time * 2.2 + sentry.phase) * tile * 0.018;
+    const sway = Math.sin(time * 1.6 + sentry.phase) * tile * 0.012;
+
+    ctx.save();
+    ctx.translate(cx + sway, cy + bob);
+
+    // Aura.
+    ctx.globalCompositeOperation = "lighter";
+    const aura = ctx.createRadialGradient(0, -u * 0.04, 0, 0, -u * 0.04, u * 0.62);
+    aura.addColorStop(0, "rgba(" + accent + ", " + (alert ? 0.22 : 0.13) + ")");
+    aura.addColorStop(0.5, "rgba(" + accent + ", 0.06)");
+    aura.addColorStop(1, "rgba(" + accent + ", 0)");
+    ctx.fillStyle = aura;
+    ctx.beginPath();
+    ctx.arc(0, -u * 0.04, u * 0.62, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.globalCompositeOperation = "source-over";
+
+    // Ground shadow.
+    ctx.fillStyle = "rgba(0, 0, 0, 0.46)";
+    ctx.beginPath();
+    ctx.ellipse(0, u * 0.29, u * 0.22, u * 0.075, 0, 0, Math.PI * 2);
+    ctx.fill();
+
+    // Tattered tabard and armoured legs.
+    ctx.fillStyle = "#2c2a26";
+    ctx.fillRect(-u * 0.11, u * 0.14, u * 0.08, u * 0.15);
+    ctx.fillRect(u * 0.03, u * 0.14, u * 0.08, u * 0.15);
+    const tabard = ctx.createLinearGradient(0, -u * 0.05, 0, u * 0.25);
+    tabard.addColorStop(0, enraged ? "#8e4a36" : "#5b6d63");
+    tabard.addColorStop(1, "#252a26");
+    ctx.fillStyle = tabard;
+    ctx.strokeStyle = "rgba(10, 11, 10, 0.8)";
+    ctx.lineWidth = Math.max(0.8, u * 0.016);
+    ctx.beginPath();
+    ctx.moveTo(-u * 0.12, -u * 0.08);
+    ctx.lineTo(u * 0.12, -u * 0.08);
+    ctx.lineTo(u * 0.14, u * 0.18);
+    ctx.lineTo(u * 0.04, u * 0.24);
+    ctx.lineTo(0, u * 0.18);
+    ctx.lineTo(-u * 0.05, u * 0.25);
+    ctx.lineTo(-u * 0.14, u * 0.18);
+    ctx.closePath();
+    ctx.fill();
+    ctx.stroke();
+
+    // Ribcage bars across the tabard.
+    ctx.strokeStyle = "rgba(216, 204, 176, " + (enraged ? 0.5 : 0.36) + ")";
+    ctx.lineWidth = Math.max(0.7, u * 0.014);
+    for (let i = 0; i < 3; i += 1) {
+      const yy = u * (-0.02 + i * 0.07);
+      ctx.beginPath();
+      ctx.moveTo(-u * 0.09, yy);
+      ctx.quadraticCurveTo(0, yy + u * 0.025, u * 0.09, yy);
+      ctx.stroke();
+    }
+
+    // Pauldrons.
+    ctx.fillStyle = "#7d7a70";
+    ctx.strokeStyle = "rgba(24, 22, 18, 0.8)";
+    ctx.lineWidth = Math.max(0.8, u * 0.015);
+    ctx.beginPath();
+    ctx.ellipse(-u * 0.15, -u * 0.07, u * 0.085, u * 0.06, -0.35, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.stroke();
+    ctx.beginPath();
+    ctx.ellipse(u * 0.15, -u * 0.07, u * 0.085, u * 0.06, 0.35, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.stroke();
+
+    // Skull helm.
+    const helm = ctx.createRadialGradient(-u * 0.03, -u * 0.18, 0, 0, -u * 0.15, u * 0.16);
+    helm.addColorStop(0, "#efe6cd");
+    helm.addColorStop(0.62, "#c9bfa4");
+    helm.addColorStop(1, "#7e755f");
+    ctx.fillStyle = helm;
+    ctx.strokeStyle = "rgba(42, 34, 24, 0.78)";
+    ctx.lineWidth = Math.max(0.8, u * 0.015);
+    ctx.beginPath();
+    ctx.arc(0, -u * 0.16, u * 0.125, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.stroke();
+
+    // Eye sockets and burning gaze.
+    ctx.fillStyle = "rgba(12, 10, 8, 0.85)";
+    ctx.beginPath();
+    ctx.ellipse(-u * 0.045, -u * 0.165, u * 0.032, u * 0.038, 0, 0, Math.PI * 2);
+    ctx.ellipse(u * 0.045, -u * 0.165, u * 0.032, u * 0.038, 0, 0, Math.PI * 2);
+    ctx.fill();
+    const eyeColor = enraged ? "#ff9a72" : alert ? "#ffd58a" : "#d8c28e";
+    ctx.fillStyle = eyeColor;
+    ctx.shadowColor = eyeColor;
+    ctx.shadowBlur = tile * (alert ? 0.14 : 0.08);
+    ctx.beginPath();
+    ctx.arc(-u * 0.045, -u * 0.165, Math.max(0.8, u * 0.014), 0, Math.PI * 2);
+    ctx.arc(u * 0.045, -u * 0.165, Math.max(0.8, u * 0.014), 0, Math.PI * 2);
+    ctx.fill();
+    ctx.shadowBlur = 0;
+
+    // Jaw slit.
+    ctx.strokeStyle = "rgba(26, 20, 14, 0.7)";
+    ctx.lineWidth = Math.max(0.7, u * 0.012);
+    ctx.beginPath();
+    ctx.moveTo(-u * 0.05, -u * 0.085);
+    ctx.lineTo(u * 0.05, -u * 0.085);
+    ctx.stroke();
+
+    // A jagged crack across the breastplate marks the first blade hit.
+    if (enraged) {
+      ctx.strokeStyle = "rgba(255, 154, 114, 0.85)";
+      ctx.lineWidth = Math.max(0.9, u * 0.018);
+      ctx.beginPath();
+      ctx.moveTo(-u * 0.06, -u * 0.04);
+      ctx.lineTo(-u * 0.005, u * 0.02);
+      ctx.lineTo(-u * 0.035, u * 0.065);
+      ctx.lineTo(u * 0.055, u * 0.12);
+      ctx.stroke();
+    }
+
+    // Short sword held low at its side.
+    ctx.strokeStyle = "#5d5142";
+    ctx.lineWidth = Math.max(1.2, u * 0.03);
+    ctx.beginPath();
+    ctx.moveTo(u * 0.19, u * 0.11);
+    ctx.lineTo(u * 0.27, -u * 0.16);
+    ctx.stroke();
+    ctx.strokeStyle = "rgba(226, 214, 189, 0.8)";
+    ctx.lineWidth = Math.max(1.5, u * 0.035);
+    ctx.beginPath();
+    ctx.moveTo(u * 0.225, u * 0.01);
+    ctx.lineTo(u * 0.28, -u * 0.19);
+    ctx.stroke();
+
+    ctx.restore();
+  }
+
+  function drawBat(bat, time) {
+    if (!isMonsterAwake(bat)) return;
+    const tile = view.tile;
+    const cx = view.ox + (bat.renderX + 0.5) * tile;
+    const cy = view.oy + (bat.renderY + 0.5) * tile;
+    const alert = bat.alerted;
+    const accent = alert ? "255, 146, 98" : "206, 118, 84";
+    const flap = Math.sin(time * 15 + bat.phase);
+    const bob = Math.sin(time * 5.2 + bat.phase) * tile * 0.05;
+    const u = tile * 1.04;
+
+    ctx.save();
+    ctx.translate(cx, cy + bob - tile * 0.04);
+
+    // Ground shadow sits beneath the hovering body.
+    ctx.fillStyle = "rgba(0, 0, 0, 0.34)";
+    ctx.beginPath();
+    ctx.ellipse(0, u * 0.34 - bob, u * 0.15, u * 0.05, 0, 0, Math.PI * 2);
+    ctx.fill();
+
+    ctx.globalCompositeOperation = "lighter";
+    const aura = ctx.createRadialGradient(0, 0, 0, 0, 0, u * 0.48);
+    aura.addColorStop(0, "rgba(" + accent + ", " + (alert ? 0.22 : 0.12) + ")");
+    aura.addColorStop(0.55, "rgba(" + accent + ", 0.05)");
+    aura.addColorStop(1, "rgba(" + accent + ", 0)");
+    ctx.fillStyle = aura;
+    ctx.beginPath();
+    ctx.arc(0, 0, u * 0.48, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.globalCompositeOperation = "source-over";
+
+    // Flapping wings: two leathery membranes hinged at the shoulders.
+    const lift = u * (0.17 + flap * 0.075);
+    const wingOut = u * 0.31;
+    for (let side = -1; side <= 1; side += 2) {
+      ctx.save();
+      ctx.scale(side, 1);
+      const wing = ctx.createLinearGradient(0, -u * 0.08, wingOut, lift);
+      wing.addColorStop(0, "rgba(92, 54, 42, 0.95)");
+      wing.addColorStop(0.6, "rgba(" + accent + ", 0.55)");
+      wing.addColorStop(1, "rgba(30, 20, 16, 0.25)");
+      ctx.fillStyle = wing;
+      ctx.strokeStyle = "rgba(" + accent + ", 0.62)";
+      ctx.lineWidth = Math.max(0.7, u * 0.012);
+      ctx.beginPath();
+      ctx.moveTo(u * 0.045, -u * 0.05);
+      ctx.quadraticCurveTo(wingOut * 0.55, -u * 0.16 - lift, wingOut, -lift);
+      ctx.quadraticCurveTo(wingOut * 0.82, u * 0.02, wingOut * 0.52, u * 0.075);
+      ctx.quadraticCurveTo(wingOut * 0.32, u * 0.015, u * 0.12, u * 0.065);
+      ctx.closePath();
+      ctx.fill();
+      ctx.stroke();
+      // Wing finger.
+      ctx.strokeStyle = "rgba(24, 15, 12, 0.55)";
+      ctx.lineWidth = Math.max(0.6, u * 0.01);
+      ctx.beginPath();
+      ctx.moveTo(u * 0.08, -u * 0.03);
+      ctx.lineTo(wingOut * 0.82, -lift * 0.8);
+      ctx.stroke();
+      ctx.restore();
+    }
+
+    // Furry ember body.
+    const body = ctx.createLinearGradient(0, -u * 0.16, 0, u * 0.14);
+    body.addColorStop(0, alert ? "#c67a55" : "#8b5a45");
+    body.addColorStop(0.55, "#5a3528");
+    body.addColorStop(1, "#2a1913");
+    ctx.fillStyle = body;
+    ctx.strokeStyle = "rgba(16, 10, 8, 0.8)";
+    ctx.lineWidth = Math.max(0.8, u * 0.014);
+    ctx.beginPath();
+    ctx.ellipse(0, u * 0.01, u * 0.095, u * 0.125, 0, 0, Math.PI * 2);
+    ctx.fill();
+    ctx.stroke();
+
+    // Ears.
+    ctx.fillStyle = "#4b2c21";
+    ctx.beginPath();
+    ctx.moveTo(-u * 0.07, -u * 0.1);
+    ctx.lineTo(-u * 0.095, -u * 0.2);
+    ctx.lineTo(-u * 0.02, -u * 0.13);
+    ctx.closePath();
+    ctx.fill();
+    ctx.beginPath();
+    ctx.moveTo(u * 0.07, -u * 0.1);
+    ctx.lineTo(u * 0.095, -u * 0.2);
+    ctx.lineTo(u * 0.02, -u * 0.13);
+    ctx.closePath();
+    ctx.fill();
+
+    // Ember eyes.
+    const eyeColor = alert ? "#ffd9a0" : "#f2a566";
+    ctx.fillStyle = eyeColor;
+    ctx.shadowColor = eyeColor;
+    ctx.shadowBlur = tile * 0.09;
+    ctx.beginPath();
+    ctx.arc(-u * 0.032, -u * 0.025, Math.max(0.8, u * 0.014), 0, Math.PI * 2);
+    ctx.arc(u * 0.032, -u * 0.025, Math.max(0.8, u * 0.014), 0, Math.PI * 2);
+    ctx.fill();
+    ctx.shadowBlur = 0;
+
+    // Tiny fangs.
+    ctx.fillStyle = "rgba(255, 240, 208, 0.8)";
+    ctx.beginPath();
+    ctx.moveTo(-u * 0.018, u * 0.03);
+    ctx.lineTo(-u * 0.006, u * 0.055);
+    ctx.lineTo(u * 0.004, u * 0.03);
+    ctx.closePath();
+    ctx.fill();
+    ctx.beginPath();
+    ctx.moveTo(u * 0.014, u * 0.03);
+    ctx.lineTo(u * 0.026, u * 0.055);
+    ctx.lineTo(u * 0.036, u * 0.03);
+    ctx.closePath();
+    ctx.fill();
+
+    ctx.restore();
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
+    (layout.weapons || []).forEach(function (item) {
+      if (item.collected) return;
+      if (!preview && !state.seen[item.y][item.x]) return;
+      const pos = cellToScreen(item.x, item.y);
+      drawWeaponPickup(pos.x, pos.y, tile, time, item);
+    });
+
+    // Sconces have a physical bracket below the flames.
+    layout.torches.forEach(function (torch) {
+      if (!preview && !state.seen[torch.y][torch.x]) return;
+      const pos = cellToScreen(torch.x, torch.y);
+      drawTorchBase(torch, pos.x, pos.y, tile);
+    });
+
+    visibleMonsters(preview).forEach(function (monster) {
+      drawMonster(monster, time);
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
+    if (lightCanvas.width !== canvas.width || lightCanvas.height !== canvas.height) {
+      lightCanvas.width = canvas.width;
+      lightCanvas.height = canvas.height;
+    }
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
+    if (state.attackAnim > 0) {
+      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
+      const cells =
+        Array.isArray(state.attackCells) && state.attackCells.length
+          ? state.attackCells
+          : [state.attackTarget];
+      cells.forEach(function (cell) {
+        const targetPos = worldToScreen(cell.x + 0.5, cell.y + 0.5);
+        punch(
+          targetPos.x + shakeX,
+          targetPos.y + shakeY,
+          tile * (0.7 + phase * 0.75),
+          0.28 + (1 - phase) * 0.55
+        );
+      });
+    }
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
+    visibleMonsters(state.preview).forEach(function (monster) {
+      const pos = worldToScreen(monster.renderX + 0.5, monster.renderY + 0.5);
+      const kind = monster.kind || "wisp";
+      const base = kind === "sentry" ? 1.28 : kind === "bat" ? 1.0 : 1.02;
+      punch(
+        pos.x + shakeX,
+        pos.y + shakeY,
+        tile * (monster.alerted ? base * 1.22 : base),
+        monster.alerted ? 0.42 : 0.3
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
+    (layout.weapons || []).forEach(function (item) {
+      if (item.collected) return;
+      if (!state.preview && !state.seen[item.y][item.x]) return;
+      const pos = worldToScreen(item.x + 0.5, item.y + 0.5);
+      punch(pos.x + shakeX, pos.y + shakeY, tile * 0.78, 0.32);
+    });
+
+    const exit = layout.exit;
+    if (state.exitOpen && (state.preview || state.seen[exit.y][exit.x])) {
+      const pos = worldToScreen(exit.x + 0.5, exit.y + 0.5);
+      punch(pos.x + shakeX, pos.y + shakeY, tile * (1.55 + 0.12 * Math.sin(time * 2.5)), 0.62);
+    }
+
+    lightCtx.globalCompositeOperation = "source-over";
+    ctx.setTransform(1, 0, 0, 1, 0, 0);
+    ctx.drawImage(lightCanvas, 0, 0, canvas.width, canvas.height);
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
+    if (state.attackAnim > 0) {
+      const phase = 1 - clamp(state.attackAnim / ATTACK_ANIM, 0, 1);
+      const weapon = weaponsApi
+        ? weaponsApi.getWeapon(state.attackWeapon || (state.weapon && state.weapon.id))
+        : null;
+      const rgb = weapon ? weapon.glow : "255, 226, 158";
+      const cells =
+        Array.isArray(state.attackCells) && state.attackCells.length
+          ? state.attackCells
+          : [state.attackTarget];
+      cells.forEach(function (cell) {
+        const targetPos = cellToScreen(cell.x, cell.y);
+        const x = targetPos.x + tile * 0.5 + shakeX;
+        const y = targetPos.y + tile * 0.5 + shakeY;
+        const radius = tile * (0.55 + phase * 0.5);
+        const attackGlow = ctx.createRadialGradient(x, y, 0, x, y, radius);
+        attackGlow.addColorStop(0, "rgba(" + rgb + ", " + (0.28 * (1 - phase)).toFixed(3) + ")");
+        attackGlow.addColorStop(0.55, "rgba(" + rgb + ", " + (0.1 * (1 - phase)).toFixed(3) + ")");
+        attackGlow.addColorStop(1, "rgba(" + rgb + ", 0)");
+        ctx.fillStyle = attackGlow;
+        ctx.beginPath();
+        ctx.arc(x, y, radius, 0, Math.PI * 2);
+        ctx.fill();
+      });
+    }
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
+    visibleMonsters(state.preview).forEach(function (monster) {
+      const pos = cellToScreen(monster.renderX, monster.renderY);
+      const x = pos.x + tile * 0.5 + shakeX;
+      const y = pos.y + tile * 0.5 + shakeY;
+      const pulse = 0.7 + 0.3 * Math.sin(time * 3.4 + monster.phase);
+      const rgb = monsterGlowRgb(monster);
+      const radius = tile * (monster.kind === "sentry" ? 0.66 : 0.58);
+      const glow = ctx.createRadialGradient(x, y, 0, x, y, radius);
+      glow.addColorStop(
+        0,
+        "rgba(" + rgb + ", " + (monster.alerted ? 0.13 : 0.085) * pulse + ")"
+      );
+      glow.addColorStop(1, "rgba(0, 0, 0, 0)");
+      ctx.fillStyle = glow;
+      ctx.beginPath();
+      ctx.arc(x, y, radius, 0, Math.PI * 2);
+      ctx.fill();
+    });
+
+    // Weapon pickups shimmer in their own accent colour.
+    (layout.weapons || []).forEach(function (item) {
+      if (item.collected) return;
+      if (!state.preview && !state.seen[item.y][item.x]) return;
+      const weapon = weaponsApi ? weaponsApi.getWeapon(item.id) : null;
+      const rgb = weapon ? weapon.glow : "255, 198, 120";
+      const pos = cellToScreen(item.x, item.y);
+      const x = pos.x + tile * 0.5 + shakeX;
+      const y = pos.y + tile * 0.5 + shakeY;
+      const pulse = 0.7 + 0.3 * Math.sin(time * 2.4 + item.x * 1.9 + item.y);
+      const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.46);
+      glow.addColorStop(0, "rgba(" + rgb + ", " + 0.16 * pulse + ")");
+      glow.addColorStop(1, "rgba(" + rgb + ", 0)");
+      ctx.fillStyle = glow;
+      ctx.beginPath();
+      ctx.arc(x, y, tile * 0.46, 0, Math.PI * 2);
+      ctx.fill();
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
+    if (state.wispThreat) {
+      const threat = ctx.createRadialGradient(
+        w / 2,
+        h / 2,
+        Math.min(w, h) * 0.3,
+        w / 2,
+        h / 2,
+        radius
+      );
+      threat.addColorStop(0, "rgba(80, 190, 168, 0)");
+      threat.addColorStop(0.62, "rgba(74, 178, 158, 0.035)");
+      threat.addColorStop(1, "rgba(57, 150, 134, 0.14)");
+      ctx.fillStyle = threat;
+      ctx.fillRect(0, 0, w, h);
+    }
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
+    (layout.weapons || []).forEach(function (item) {
+      if (item.collected || !state.seen[item.y][item.x]) return;
+      const x = ox + (item.x + 0.5) * cell;
+      const y = oy + (item.y + 0.5) * cell;
+      const weapon = weaponsApi ? weaponsApi.getWeapon(item.id) : null;
+      const accent = weapon ? weapon.accent : "#f2b55c";
+      const size = Math.max(1.2, cell * 0.22);
+      mctx.save();
+      mctx.translate(x, y);
+      mctx.rotate(Math.PI / 4);
+      mctx.globalAlpha = 0.42;
+      mctx.fillStyle = accent;
+      mctx.fillRect(-size, -size, size * 2, size * 2);
+      mctx.globalAlpha = 1;
+      mctx.strokeStyle = accent;
+      mctx.lineWidth = 1;
+      mctx.strokeRect(-size, -size, size * 2, size * 2);
+      mctx.restore();
+    });
+
+    allMonsters().forEach(function (monster) {
+      if (!isMonsterAwake(monster)) return;
+      if (!state.seen[monster.y] || !state.seen[monster.y][monster.x]) return;
+      const x = ox + (monster.renderX + 0.5) * cell;
+      const y = oy + (monster.renderY + 0.5) * cell;
+      const kind = monster.kind || "wisp";
+      if (kind === "sentry") {
+        const size = Math.max(1.5, cell * 0.27);
+        mctx.save();
+        mctx.translate(x, y);
+        mctx.rotate(Math.PI / 4);
+        mctx.strokeStyle = monster.enraged || monster.alerted ? "rgba(226, 122, 88, 0.92)" : "rgba(224, 170, 100, 0.85)";
+        mctx.lineWidth = 1.2;
+        mctx.strokeRect(-size, -size, size * 2, size * 2);
+        mctx.fillStyle = monster.enraged || monster.alerted ? "rgba(213, 107, 83, 0.55)" : "rgba(224, 170, 100, 0.45)";
+        mctx.fillRect(-size * 0.5, -size * 0.5, size, size);
+        mctx.restore();
+        return;
+      }
+      if (kind === "bat") {
+        const size = Math.max(1.5, cell * 0.26);
+        mctx.fillStyle = monster.alerted ? "rgba(255, 152, 104, 0.9)" : "rgba(214, 128, 88, 0.78)";
+        mctx.beginPath();
+        mctx.moveTo(x, y - size * 0.85);
+        mctx.lineTo(x + size, y + size * 0.65);
+        mctx.lineTo(x, y + size * 0.15);
+        mctx.lineTo(x - size, y + size * 0.65);
+        mctx.closePath();
+        mctx.fill();
+        return;
+      }
+      mctx.strokeStyle = monster.alerted ? "rgba(221, 122, 99, 0.92)" : "rgba(118, 216, 195, 0.75)";
+      mctx.lineWidth = 1;
+      mctx.beginPath();
+      mctx.arc(x, y, Math.max(1.4, cell * 0.26), 0, Math.PI * 2);
+      mctx.stroke();
+      mctx.fillStyle = monster.alerted ? "rgba(213, 107, 83, 0.6)" : "rgba(118, 216, 195, 0.4)";
+      mctx.beginPath();
+      mctx.arc(x, y, Math.max(0.6, cell * 0.1), 0, Math.PI * 2);
+      mctx.fill();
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
+    return {
+      renderFrame: renderFrame,
+      drawMinimap: drawMinimap
+    };
+  }
+
+  root.DungeonRenderer = { createRenderer: createRenderer };
+})(typeof globalThis !== "undefined" ? globalThis : this);

```

**js/weapons.js** · +259/-0

```diff
--- /dev/null
+++ b/js/weapons.js
@@ -0,0 +1,259 @@
+/*
+ * Dungeon Explorer — weapon catalogue and blade geometry.
+ * Pure, dependency-free logic shared by the game, the maze generator and the
+ * Node test suite. Nothing here touches the DOM or the canvas.
+ */
+(function (root, factory) {
+  const api = factory();
+  if (typeof module === "object" && module.exports) module.exports = api;
+  if (root) root.DungeonWeapons = api;
+})(typeof globalThis !== "undefined" ? globalThis : this, function () {
+  "use strict";
+
+  const DEFAULT_WEAPON = "ember";
+
+  const FACING = {
+    up: { x: 0, y: -1 },
+    right: { x: 1, y: 0 },
+    down: { x: 0, y: 1 },
+    left: { x: -1, y: 0 }
+  };
+
+  /*
+   * Weapon stats:
+   *   pattern  "single" — the tile directly ahead
+   *            "line"   — every floor tile ahead up to `range` (stops at walls)
+   *            "cleave" — the front tile plus the two diagonal front tiles
+   *   power    damage dealt to armoured monsters (a sentry has 2 HP)
+   *   charges  swings before the blade shatters and the ember blade returns;
+   *            null means unlimited
+   */
+  const WEAPONS = {
+    ember: {
+      id: "ember",
+      name: "余烬之刃",
+      nameEn: "EMBER BLADE",
+      shortName: "余烬刃",
+      description: "均衡的初始佩刃，熄灭面前一格的怪物并拆解陷阱。",
+      icon: "blade",
+      pattern: "single",
+      range: 1,
+      cooldown: 0.5,
+      power: 1,
+      charges: null,
+      accent: "#f2b55c",
+      glow: "255, 198, 120",
+      palette: ["#ffe1a8", "#f2b55c", "#e9dfcc"],
+      pickupWeight: 0
+    },
+    daggers: {
+      id: "daggers",
+      name: "双子短匕",
+      nameEn: "TWIN FANGS",
+      shortName: "短匕",
+      description: "迅捷的余烬双匕，挥刃冷却缩短至 0.28 秒；共 10 次斩击。",
+      icon: "dagger",
+      pattern: "single",
+      range: 1,
+      cooldown: 0.28,
+      power: 1,
+      charges: 10,
+      accent: "#9fe4d4",
+      glow: "150, 232, 214",
+      palette: ["#cbf7ec", "#9fe4d4", "#5fb8a2"],
+      pickupWeight: 1
+    },
+    glaive: {
+      id: "glaive",
+      name: "余烬长戟",
+      nameEn: "ASHEN GLAIVE",
+      shortName: "长戟",
+      description: "长柄战戟贯穿面前两格直线上的所有目标；共 6 次斩击。",
+      icon: "glaive",
+      pattern: "line",
+      range: 2,
+      cooldown: 0.72,
+      power: 1,
+      charges: 6,
+      accent: "#ffcf7a",
+      glow: "255, 214, 140",
+      palette: ["#fff0c4", "#ffcf7a", "#e09a4c"],
+      pickupWeight: 1
+    },
+    maul: {
+      id: "maul",
+      name: "碎骨重锤",
+      nameEn: "BONEBREAKER MAUL",
+      shortName: "重锤",
+      description: "横扫面前三格扇面，一击击碎骸骨守卫的护甲；共 4 次挥击。",
+      icon: "hammer",
+      pattern: "cleave",
+      range: 1,
+      cooldown: 0.85,
+      power: 2,
+      charges: 4,
+      accent: "#ff9b6b",
+      glow: "255, 160, 110",
+      palette: ["#ffd2b0", "#ff9b6b", "#c7603f"],
+      pickupWeight: 1
+    }
+  };
+
+  const WEAPON_IDS = Object.keys(WEAPONS);
+
+  // Each floor draws from its own pool, so early floors teach the light
+  // weapons while the vault can offer the heavy maul.
+  const PICKUP_POOLS = [
+    ["daggers", "glaive"],
+    ["daggers", "glaive", "maul"],
+    ["glaive", "maul"]
+  ];
+
+  function isWeaponId(id) {
+    return typeof id === "string" && Object.prototype.hasOwnProperty.call(WEAPONS, id);
+  }
+
+  function getWeapon(id) {
+    return isWeaponId(id) ? WEAPONS[id] : WEAPONS[DEFAULT_WEAPON];
+  }
+
+  function createWeaponState() {
+    return { id: DEFAULT_WEAPON, charges: null, maxCharges: null };
+  }
+
+  /**
+   * Equip a found weapon. Returns a fresh state object so callers can keep
+   * the old one for comparisons; unknown ids leave the state untouched.
+   */
+  function equipWeapon(state, id) {
+    const current = state && isWeaponId(state.id) ? state : createWeaponState();
+    if (!isWeaponId(id)) return current;
+    const weapon = WEAPONS[id];
+    if (weapon.charges === null) return createWeaponState();
+    return { id: id, charges: weapon.charges, maxCharges: weapon.charges };
+  }
+
+  /**
+   * Consume one swing from the equipped weapon. When the final charge is
+   * spent the blade shatters and the explorer falls back to the ember blade.
+   */
+  function spendCharge(state) {
+    const current = state && isWeaponId(state.id) ? state : createWeaponState();
+    if (current.charges === null || current.charges === undefined) {
+      return { state: current, broke: false };
+    }
+    const remaining = Math.max(0, current.charges - 1);
+    if (remaining <= 0) {
+      return { state: createWeaponState(), broke: true, shattered: current.id };
+    }
+    return {
+      state: { id: current.id, charges: remaining, maxCharges: current.maxCharges },
+      broke: false
+    };
+  }
+
+  function chargesText(state) {
+    const weapon = getWeapon(state && state.id);
+    if (!state || state.charges === null || state.charges === undefined) {
+      return "无限耐久";
+    }
+    return state.charges + " / " + (state.maxCharges || weapon.charges || 0) + " 次";
+  }
+
+  function facingVector(facing) {
+    return FACING[facing] || FACING.down;
+  }
+
+  /**
+   * Raw tiles covered by a swing, in priority order, without checking walls.
+   * The front tile always comes first. Useful for attack effects even when the
+   * blade only meets stone.
+   */
+  function getAttackArea(origin, facing, weaponId) {
+    const weapon = getWeapon(weaponId);
+    const dir = facingVector(facing);
+    const point = origin || { x: 0, y: 0 };
+    const cells = [];
+    if (weapon.pattern === "line") {
+      for (let step = 1; step <= weapon.range; step += 1) {
+        cells.push({ x: point.x + dir.x * step, y: point.y + dir.y * step });
+      }
+    } else if (weapon.pattern === "cleave") {
+      const perp = { x: -dir.y, y: dir.x };
+      cells.push({ x: point.x + dir.x, y: point.y + dir.y });
+      cells.push({ x: point.x + dir.x + perp.x, y: point.y + dir.y + perp.y });
+      cells.push({ x: point.x + dir.x - perp.x, y: point.y + dir.y - perp.y });
+    } else {
+      cells.push({ x: point.x + dir.x, y: point.y + dir.y });
+    }
+    return cells;
+  }
+
+  function isFloor(grid, x, y) {
+    return Boolean(
+      grid &&
+        y >= 0 &&
+        y < grid.length &&
+        x >= 0 &&
+        x < grid[0].length &&
+        grid[y][x] === 0
+    );
+  }
+
+  /**
+   * Walkable tiles actually struck by a swing. `single` and `cleave` need the
+   * front tile to be open; `line` pierces floor tiles until a wall or its range
+   * ends; `cleave` also catches the two diagonal tiles beside the front one.
+   */
+  function getAttackCells(origin, facing, grid, weaponId) {
+    const weapon = getWeapon(weaponId);
+    const area = getAttackArea(origin, facing, weaponId);
+    if (weapon.pattern === "line") {
+      const cells = [];
+      for (let i = 0; i < area.length; i += 1) {
+        const cell = area[i];
+        if (!isFloor(grid, cell.x, cell.y)) break;
+        cells.push({ x: cell.x, y: cell.y });
+      }
+      return cells;
+    }
+    if (!area.length || !isFloor(grid, area[0].x, area[0].y)) return [];
+    return area.filter(function (cell) {
+      return isFloor(grid, cell.x, cell.y);
+    });
+  }
+
+  /**
+   * Choose a weapon id for a pickup on the given zero-based floor index.
+   * `used` contains ids already placed on the same floor so a level never
+   * repeats a pickup. Deterministic for a supplied rng.
+   */
+  function pickWeaponId(floorIndex, rng, used) {
+    const index = Math.max(0, Math.min(PICKUP_POOLS.length - 1, floorIndex || 0));
+    const pool = PICKUP_POOLS[index];
+    const taken = used || [];
+    const fresh = pool.filter(function (id) {
+      return taken.indexOf(id) === -1;
+    });
+    const source = fresh.length ? fresh : pool;
+    const roll = typeof rng === "function" ? rng() : Math.random();
+    const pick = Math.min(source.length - 1, Math.max(0, Math.floor(roll * source.length)));
+    return source[pick];
+  }
+
+  return {
+    DEFAULT_WEAPON: DEFAULT_WEAPON,
+    WEAPONS: WEAPONS,
+    WEAPON_IDS: WEAPON_IDS,
+    PICKUP_POOLS: PICKUP_POOLS,
+    isWeaponId: isWeaponId,
+    getWeapon: getWeapon,
+    createWeaponState: createWeaponState,
+    equipWeapon: equipWeapon,
+    spendCharge: spendCharge,
+    chargesText: chargesText,
+    getAttackArea: getAttackArea,
+    getAttackCells: getAttackCells,
+    pickWeaponId: pickWeaponId
+  };
+});

```

**package.json** · +4/-2

```diff
--- a/package.json
+++ b/package.json
@@ -1,8 +1,8 @@
 {
   "name": "dungeon-explorer",
-  "version": "2.0.0",
+  "version": "3.0.0",
   "private": true,
-  "description": "Dungeon Explorer - a procedural, torchlit maze treasure hunt with an ember blade and a shared records archive.",
+  "description": "Dungeon Explorer - a procedural, torchlit maze treasure hunt with pickable weapons, three monster kinds and a shared records archive.",
   "main": "server.js",
   "engines": {
     "node": ">=18"
@@ -16,6 +16,8 @@
     "canvas",
     "maze",
     "dungeon",
+    "weapons",
+    "monsters",
     "records",
     "leaderboard"
   ],

```

**server/records-db.js** · +3/-0

```diff
--- a/server/records-db.js
+++ b/server/records-db.js
@@ -144,6 +144,9 @@
     damage: Math.min(99, clean.damage),
     wispHits: Math.min(99, clean.wispHits),
     wispsSlain: Math.min(99, clean.wispsSlain),
+    sentriesSlain: Math.min(99, clean.sentriesSlain),
+    batsSlain: Math.min(99, clean.batsSlain),
+    weaponsPicked: Math.min(99, clean.weaponsPicked),
     attacks: Math.min(9999, clean.attacks),
     traps: Math.min(99, clean.traps),
     explored: clean.explored,

```

**tests/maze.test.js** · +68/-2

```diff
--- a/tests/maze.test.js
+++ b/tests/maze.test.js
@@ -69,7 +69,10 @@
         layout.gold,
         layout.potions,
         layout.traps,
-        layout.wisps
+        layout.wisps,
+        layout.sentries,
+        layout.bats,
+        layout.weapons
       ];
       groups.flat().forEach(function (item) {
         const k = key(item.x, item.y);
@@ -86,7 +89,16 @@
     const layout = maze.generate(seed * 31, ((seed - 1) % 3) + 1);
     const dist = maze.computeDistances(layout.grid, layout.start);
     const interactive = [layout.exit]
-      .concat(layout.shards, layout.gold, layout.potions, layout.traps, layout.wisps);
+      .concat(
+        layout.shards,
+        layout.gold,
+        layout.potions,
+        layout.traps,
+        layout.wisps,
+        layout.sentries,
+        layout.bats,
+        layout.weapons
+      );
     interactive.forEach(function (item) {
       assert.ok(item.x >= 0 && item.x < layout.width);
       assert.ok(item.y >= 0 && item.y < layout.height);
@@ -185,6 +197,60 @@
   }
 });
 
+test("every level spawns its sentries, bats and weapon pickups in valid deep tiles", function () {
+  const weapons = require("../js/weapons.js");
+  for (let seed = 1; seed <= 30; seed += 1) {
+    for (let floor = 1; floor <= 3; floor += 1) {
+      const config = maze.LEVELS[floor - 1];
+      const layout = maze.generate(seed * 211 + floor, floor);
+      assert.equal(layout.sentries.length, config.sentries);
+      assert.equal(layout.bats.length, config.bats);
+      assert.equal(layout.weapons.length, config.weaponDrops);
+
+      const sanctuaries = new Set(layout.sanctuaries.map(function (cell) {
+        return key(cell.x, cell.y);
+      }));
+      const lairs = layout.wisps.concat(layout.sentries, layout.bats);
+      lairs.forEach(function (lair) {
+        assert.equal(layout.grid[lair.y][lair.x], 0, "lair must be walkable");
+        assert.notEqual(layout.distances[lair.y][lair.x], -1, "lair must be reachable");
+        assert.equal(sanctuaries.has(key(lair.x, lair.y)), false, "lair is inside a sanctuary");
+        assert.notEqual(key(lair.x, lair.y), key(layout.start.x, layout.start.y));
+        assert.notEqual(key(lair.x, lair.y), key(layout.exit.x, layout.exit.y));
+      });
+
+      const ids = layout.weapons.map(function (item) {
+        return item.id;
+      });
+      assert.equal(new Set(ids).size, ids.length, "a floor never repeats a weapon id");
+      ids.forEach(function (id) {
+        assert.ok(weapons.isWeaponId(id));
+        assert.notEqual(id, weapons.DEFAULT_WEAPON);
+      });
+      assert.ok(
+        layout.weapons.every(function (item) {
+          return weapons.PICKUP_POOLS[floor - 1].includes(item.id);
+        }),
+        "weapon pickup comes from the floor's pool"
+      );
+    }
+  }
+});
+
+test("the deeper floors field more monsters and more dangerous weapons", function () {
+  const totals = [1, 2, 3].map(function (floor) {
+    const layout = maze.generate(90210, floor);
+    return layout.wisps.length + layout.sentries.length + layout.bats.length;
+  });
+  assert.ok(totals[0] < totals[1] && totals[1] < totals[2], "monster count rises with depth");
+  assert.equal(totals[0], 2);
+  assert.equal(totals[2], 7);
+  const vaultWeapons = maze.generate(90210, 3).weapons.map(function (item) {
+    return item.id;
+  });
+  assert.ok(vaultWeapons.includes("maul"), "the vault can offer the heavy maul");
+});
+
 test("torch sanctuaries are walkable tiles next to a sconce", function () {
   for (let seed = 1; seed <= 20; seed += 1) {
     const layout = maze.generate(seed * 29, 2);

```

**tests/monsters.test.js** · +248/-0

```diff
--- /dev/null
+++ b/tests/monsters.test.js
@@ -0,0 +1,248 @@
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
+const CORRIDOR = gridFrom([
+  "###########",
+  "#.........#",
+  "###########"
+]);
+
+function safeOf(cells) {
+  return new Set(cells.map(function (cell) {
+    return entities.key(cell.x, cell.y);
+  }));
+}
+
+test("monster factories create distinct kinds with the documented stats", function () {
+  const wisp = entities.createWisp({ x: 2, y: 2 }, 0, { speed: 2 });
+  const sentry = entities.createSentry({ x: 4, y: 2 }, 1);
+  const bat = entities.createBat({ x: 6, y: 2 }, 2);
+  assert.equal(wisp.kind, "wisp");
+  assert.equal(wisp.hp, 1);
+  assert.equal(sentry.kind, "sentry");
+  assert.equal(sentry.hp, 2);
+  assert.equal(sentry.maxHp, 2);
+  assert.equal(sentry.speed, 3);
+  assert.equal(sentry.enraged, false);
+  assert.equal(bat.kind, "bat");
+  assert.equal(bat.hp, 1);
+  assert.equal(bat.speed, 1);
+  assert.equal(entities.isActive(sentry, 0), true);
+  assert.equal(entities.monsterAt([wisp, sentry, bat], 4, 2, 0), sentry);
+});
+
+test("a sentry needs two weak hits and enrages after its armour cracks", function () {
+  const sentry = entities.createSentry({ x: 3, y: 2 }, 0);
+  const player = { x: 4, y: 2, facing: "left" };
+  const first = entities.resolveAttack([sentry], { grid: ROOM, player: player, now: 5 });
+  assert.equal(first.hit, true);
+  assert.equal(first.reason, "sentry");
+  assert.equal(first.kind, "sentry");
+  assert.equal(first.killed, false);
+  assert.equal(sentry.hp, 1);
+  assert.equal(sentry.enraged, true);
+  assert.equal(sentry.alerted, true);
+  assert.equal(sentry.speed, 2, "an enraged sentry closes in faster");
+  assert.equal(entities.isActive(sentry, 5), true);
+
+  const second = entities.resolveAttack([sentry], { grid: ROOM, player: player, now: 6 });
+  assert.equal(second.hit, true);
+  assert.equal(second.killed, true);
+  assert.equal(sentry.slain, true);
+  assert.equal(sentry.hp, 0);
+  assert.equal(entities.isActive(sentry, 6), false);
+  assert.equal(entities.monsterAt([sentry], 3, 2, 6), null);
+});
+
+test("the maul's power shatters a full-health sentry in one blow", function () {
+  const sentry = entities.createSentry({ x: 3, y: 2 }, 0);
+  const result = entities.resolveAttack([sentry], {
+    grid: ROOM,
+    player: { x: 4, y: 2, facing: "left" },
+    cells: [{ x: 3, y: 2 }],
+    power: 2,
+    now: 0
+  });
+  assert.equal(result.hit, true);
+  assert.equal(result.hits.length, 1);
+  assert.equal(result.hits[0].killed, true);
+  assert.equal(sentry.slain, true);
+  assert.equal(sentry.enraged, false);
+});
+
+test("multi-tile attacks resolve every monster in the swing", function () {
+  const wisp = entities.createWisp({ x: 3, y: 2 }, 0);
+  const bat = entities.createBat({ x: 4, y: 2 }, 1);
+  const sentry = entities.createSentry({ x: 3, y: 1 }, 2);
+  const result = entities.resolveAttack([wisp, bat, sentry], {
+    grid: ROOM,
+    player: { x: 2, y: 2, facing: "right" },
+    cells: [
+      { x: 3, y: 2 },
+      { x: 4, y: 2 },
+      { x: 3, y: 1 }
+    ],
+    power: 1,
+    now: 0
+  });
+  assert.equal(result.hit, true);
+  assert.equal(result.hits.length, 3);
+  assert.equal(wisp.slain, true);
+  assert.equal(bat.slain, true);
+  assert.equal(sentry.hp, 1);
+  assert.equal(sentry.slain, false);
+  assert.equal(result.killed, true);
+
+  // Empty and wall tiles inside the area simply miss.
+  const emptyCells = entities.resolveAttack([entities.createSentry({ x: 7, y: 3 }, 0)], {
+    grid: ROOM,
+    player: { x: 2, y: 2, facing: "right" },
+    cells: [{ x: 3, y: 2 }, { x: 2, y: 2 }],
+    now: 0
+  });
+  assert.equal(emptyCells.hit, false);
+  assert.equal(emptyCells.hits.length, 0);
+});
+
+test("sentries advance on their slow cadence and chase a visible explorer", function () {
+  const sentry = entities.createSentry({ x: 2, y: 1 }, 0);
+  const context = {
+    grid: CORRIDOR,
+    player: { x: 7, y: 1 },
+    tick: 1,
+    now: 0,
+    safe: new Set()
+  };
+  for (const tick of [1, 2]) {
+    context.tick = tick;
+    assert.equal(entities.stepMonsters([sentry], context).length, 0, "sentry waits for tick 3");
+  }
+  context.tick = 3;
+  const events = entities.stepMonsters([sentry], context);
+  assert.ok(events.some(function (event) {
+    return event.type === "alert" && event.kind === "sentry";
+  }));
+  assert.ok(events.some(function (event) {
+    return event.type === "move" && event.kind === "sentry";
+  }));
+  assert.equal(sentry.x, 3, "sentry stepped toward the player");
+});
+
+test("bats move every turn and dive along a clear corridor", function () {
+  const bat = entities.createBat({ x: 1, y: 1 }, 0);
+  const context = {
+    grid: CORRIDOR,
+    player: { x: 3, y: 1 },
+    tick: 1,
+    now: 10,
+    safe: new Set()
+  };
+  const first = entities.stepMonsters([bat], context);
+  assert.ok(first.some(function (event) {
+    return event.type === "alert" && event.kind === "bat";
+  }));
+  assert.ok(first.some(function (event) {
+    return event.type === "move" && event.to.x === 2 && event.to.y === 1;
+  }));
+
+  context.tick = 2;
+  const second = entities.stepMonsters([bat], context);
+  const strike = second.find(function (event) {
+    return event.type === "strike";
+  });
+  assert.ok(strike, "adjacent bat should strike");
+  assert.equal(strike.kind, "bat");
+  assert.equal(strike.from.x, 2);
+  assert.equal(bat.strikes, 1);
+  assert.equal(bat.x, 1, "a striking bat retreats to its lair");
+  assert.equal(bat.y, 1);
+  assert.equal(entities.isDormant(bat, 10), true);
+  assert.equal(entities.isDormant(bat, 15), false);
+});
+
+test("mixed monsters never share a tile, cross walls or enter sanctuaries", function () {
+  const monsters = [
+    entities.createWisp({ x: 2, y: 1 }, 0, { speed: 1 }),
+    entities.createSentry({ x: 6, y: 3 }, 1, { speed: 1 }),
+    entities.createBat({ x: 7, y: 1 }, 2)
+  ];
+  const safe = safeOf([
+    { x: 1, y: 1 },
+    { x: 7, y: 3 },
+    { x: 4, y: 2 }
+  ]);
+  for (let tick = 1; tick <= 160; tick += 1) {
+    entities.stepMonsters(monsters, {
+      grid: ROOM,
+      player: { x: 4, y: 2 },
+      tick: tick,
+      now: tick,
+      safe: safe
+    });
+    const seen = new Set();
+    monsters.forEach(function (monster) {
+      assert.equal(ROOM[monster.y][monster.x], 0, "monster walked into a wall");
+      const k = entities.key(monster.x, monster.y);
+      assert.equal(safe.has(k), false, "monster entered a sanctuary");
+      assert.equal(seen.has(k), false, "two monsters share a tile");
+      seen.add(k);
+    });
+  }
+});
+
+test("banishment never stacks a returning monster on an occupied lair", function () {
+  const returning = entities.createWisp({ x: 2, y: 2 }, 0, { speed: 1 });
+  returning.x = 5;
+  returning.y = 2;
+  const guard = entities.createSentry({ x: 2, y: 2 }, 1);
+  const occupied = new Set([entities.key(guard.x, guard.y)]);
+  const retreat = entities.freeLairCell(returning, ROOM, occupied, new Set());
+  assert.notDeepEqual(retreat, { x: 2, y: 2 });
+  assert.equal(ROOM[retreat.y][retreat.x], 0);
+  assert.equal(occupied.has(entities.key(retreat.x, retreat.y)), false);
+  entities.banish(returning, 0, 4, retreat);
+  assert.deepEqual({ x: returning.x, y: returning.y }, retreat);
+  assert.notDeepEqual({ x: returning.x, y: returning.y }, { x: guard.x, y: guard.y });
+  assert.equal(entities.isDormant(returning, 1), true);
+  assert.equal(entities.isDormant(returning, 5), false);
+
+  // With a free home tile the normal lair is still preferred.
+  const free = entities.createBat({ x: 6, y: 2 }, 2);
+  assert.deepEqual(entities.freeLairCell(free, ROOM, new Set(), new Set()), { x: 6, y: 2 });
+});
+
+test("sleeping and slain monsters are skipped by the shared stepper", function () {
+  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
+  const bat = entities.createBat({ x: 2, y: 2 }, 1);
+  entities.extinguish(bat, 0);
+  entities.banish(wisp, 5, 4);
+  const events = entities.stepMonsters([wisp, bat], {
+    grid: ROOM,
+    player: { x: 4, y: 2 },
+    tick: 1,
+    now: 6,
+    safe: new Set()
+  });
+  assert.equal(events.length, 0);
+  assert.deepEqual({ x: wisp.x, y: wisp.y }, wisp.home);
+  assert.equal(bat.slain, true);
+});

```

**tests/progress.test.js** · +47/-0

```diff
--- a/tests/progress.test.js
+++ b/tests/progress.test.js
@@ -16,6 +16,10 @@
       gold: 0,
       damage: 0,
       wispHits: 0,
+      wispsSlain: 0,
+      sentriesSlain: 0,
+      batsSlain: 0,
+      weaponsPicked: 0,
       traps: 0,
       explored: 0,
       floorsCleared: 0
@@ -197,6 +201,49 @@
   assert.equal(unlockedIds(miss).includes("wisp-slayer"), false);
 });
 
+test("weapon and new-monster achievements unlock at their exact boundaries", function () {
+  const cases = [
+    { id: "weapon-collector", match: { weaponsPicked: 2 }, miss: { weaponsPicked: 1 } },
+    { id: "bone-breaker", match: { sentriesSlain: 2 }, miss: { sentriesSlain: 1 } },
+    { id: "bat-bane", match: { batsSlain: 3 }, miss: { batsSlain: 2 } }
+  ];
+  cases.forEach(function (item) {
+    const yes = progress.unlockAchievements(progress.emptyRecords(), run(item.match), 1);
+    const no = progress.unlockAchievements(progress.emptyRecords(), run(item.miss), 1);
+    assert.ok(unlockedIds(yes).includes(item.id), item.id + " should unlock for a match");
+    assert.equal(unlockedIds(no).includes(item.id), false, item.id + " should stay locked");
+  });
+});
+
+test("new monster and weapon stats feed career totals and normalize cleanly", function () {
+  const normalized = progress.normalizeRun({
+    wispsSlain: 2,
+    sentriesSlain: "3",
+    batsSlain: 4,
+    weaponsPicked: -5
+  });
+  assert.equal(normalized.wispsSlain, 2);
+  assert.equal(normalized.sentriesSlain, 3);
+  assert.equal(normalized.batsSlain, 4);
+  assert.equal(normalized.weaponsPicked, 0);
+
+  const result = progress.applyRun(progress.emptyRecords(), run({
+    wispsSlain: 2,
+    sentriesSlain: 2,
+    batsSlain: 3,
+    weaponsPicked: 2,
+    score: 1500
+  }), 9000);
+  assert.equal(result.records.totalWispsSlain, 2);
+  assert.equal(result.records.totalMonstersSlain, 7);
+  const ids = unlockedIds(result);
+  assert.ok(ids.includes("weapon-collector"));
+  assert.ok(ids.includes("bone-breaker"));
+  assert.ok(ids.includes("bat-bane"));
+  assert.equal(result.records.achievements["bone-breaker"], 9000);
+  assert.equal(progress.sanitizeRecords(result.records).totalMonstersSlain, 7);
+});
+
 test("zero or missing elapsed values never produce a best time", function () {
   const result = progress.applyRun(progress.emptyRecords(), run({
     won: true,

```

**tests/records-db.test.js** · +43/-0

```diff
--- a/tests/records-db.test.js
+++ b/tests/records-db.test.js
@@ -215,6 +215,49 @@
   }
 });
 
+test("new weapon and monster run fields are sanitized and persist", function () {
+  const temp = tempDb();
+  try {
+    const store = createRecordStore({ filePath: temp.file, now: function () { return 3500; } });
+    const me = identity("猎手");
+    store.upsertProfile(me);
+    const submitted = store.submitRun({
+      playerId: me.id,
+      token: me.token,
+      run: run({
+        won: true,
+        score: 2400,
+        depth: 3,
+        wispsSlain: 1,
+        sentriesSlain: 3,
+        batsSlain: 4,
+        weaponsPicked: 2
+      })
+    });
+    assert.equal(submitted.run.sentriesSlain, 3);
+    assert.equal(submitted.run.batsSlain, 4);
+    assert.equal(submitted.run.weaponsPicked, 2);
+    assert.equal(submitted.run.wispsSlain, 1);
+
+    const reloaded = createRecordStore({ filePath: temp.file });
+    const profile = reloaded.profile(me.id);
+    assert.equal(profile.recentRuns[0].sentriesSlain, 3);
+    assert.equal(profile.recentRuns[0].batsSlain, 4);
+    assert.equal(profile.recentRuns[0].weaponsPicked, 2);
+
+    const hostile = reloaded.submitRun({
+      playerId: me.id,
+      token: me.token,
+      run: run({ sentriesSlain: 9999, batsSlain: -3, weaponsPicked: "many" })
+    });
+    assert.equal(hostile.run.sentriesSlain, 99);
+    assert.equal(hostile.run.batsSlain, 0);
+    assert.equal(hostile.run.weaponsPicked, 0);
+  } finally {
+    temp.cleanup();
+  }
+});
+
 test("the archive survives a reload and recovers from corrupt JSON", function () {
   const temp = tempDb();
   try {

```

**tests/weapons.test.js** · +168/-0

```diff
--- /dev/null
+++ b/tests/weapons.test.js
@@ -0,0 +1,168 @@
+"use strict";
+
+const test = require("node:test");
+const assert = require("node:assert/strict");
+const weapons = require("../js/weapons.js");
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
+  "##########",
+  "#........#",
+  "#........#",
+  "#........#",
+  "##########"
+]);
+
+test("weapon catalogue exposes one unlimited starter and three limited pickups", function () {
+  assert.deepEqual(weapons.WEAPON_IDS.slice().sort(), ["daggers", "ember", "glaive", "maul"]);
+  const starter = weapons.getWeapon("ember");
+  assert.equal(starter.id, weapons.DEFAULT_WEAPON);
+  assert.equal(starter.charges, null);
+  assert.equal(starter.pattern, "single");
+  assert.equal(starter.range, 1);
+  assert.equal(weapons.chargesText(weapons.createWeaponState()), "无限耐久");
+
+  ["daggers", "glaive", "maul"].forEach(function (id) {
+    const weapon = weapons.getWeapon(id);
+    assert.equal(weapon.id, id);
+    assert.ok(weapon.charges > 0, id + " needs limited charges");
+    assert.ok(weapon.cooldown > 0);
+    assert.ok(weapon.power >= 1);
+    assert.ok(weapon.name.length > 0);
+    assert.ok(weapon.description.length > 0);
+  });
+
+  // Unknown ids fall back to the starting blade instead of throwing.
+  assert.equal(weapons.getWeapon("missing").id, "ember");
+  assert.equal(weapons.getWeapon(null).id, "ember");
+  assert.equal(weapons.isWeaponId("glaive"), true);
+  assert.equal(weapons.isWeaponId("missing"), false);
+});
+
+test("single-target weapons only reach the tile directly ahead", function () {
+  for (const facing of ["up", "right", "down", "left"]) {
+    const cells = weapons.getAttackCells({ x: 4, y: 2 }, facing, ROOM, "ember");
+    assert.equal(cells.length, 1);
+    const expected = weapons.getAttackArea({ x: 4, y: 2 }, facing, "ember")[0];
+    assert.deepEqual(cells[0], expected);
+  }
+  assert.deepEqual(weapons.getAttackCells({ x: 4, y: 2 }, "up", ROOM, "daggers"), [{ x: 4, y: 1 }]);
+  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "left", ROOM, "ember"), []);
+  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "up", ROOM, "ember"), []);
+});
+
+test("the glaive pierces two tiles in a line but stops at walls", function () {
+  assert.deepEqual(weapons.getAttackCells({ x: 2, y: 2 }, "right", ROOM, "glaive"), [
+    { x: 3, y: 2 },
+    { x: 4, y: 2 }
+  ]);
+  // A wall on the second tile limits the thrust to the first tile.
+  const partBlocked = gridFrom([
+    "#######",
+    "#..####",
+    "#######"
+  ]);
+  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "right", partBlocked, "glaive"), [
+    { x: 2, y: 1 }
+  ]);
+  // A wall directly ahead blocks the entire line.
+  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "up", ROOM, "glaive"), []);
+  // Near an edge, out-of-bounds tiles are not returned.
+  assert.deepEqual(weapons.getAttackCells({ x: 8, y: 2 }, "right", ROOM, "glaive").length, 0);
+  // Diagonal walls inside a corridor do not affect a straight line.
+  assert.deepEqual(weapons.getAttackCells({ x: 4, y: 2 }, "up", ROOM, "glaive"), [
+    { x: 4, y: 1 },
+    { x: 4, y: 0 }
+  ].filter(function (cell) {
+    return ROOM[cell.y][cell.x] === 0;
+  }));
+});
+
+test("the maul cleaves the front tile and both front diagonals", function () {
+  assert.deepEqual(weapons.getAttackCells({ x: 4, y: 2 }, "up", ROOM, "maul"), [
+    { x: 4, y: 1 },
+    { x: 5, y: 1 },
+    { x: 3, y: 1 }
+  ]);
+  assert.deepEqual(weapons.getAttackCells({ x: 4, y: 2 }, "right", ROOM, "maul"), [
+    { x: 5, y: 2 },
+    { x: 5, y: 3 },
+    { x: 5, y: 1 }
+  ]);
+  // A wall directly ahead stops the whole sweep.
+  assert.deepEqual(weapons.getAttackCells({ x: 1, y: 1 }, "up", ROOM, "maul"), []);
+
+  const pocket = gridFrom([
+    "#####",
+    "#.#.#",
+    "#...#",
+    "#####"
+  ]);
+  // Only the open diagonal is reachable when the front tile is open.
+  assert.deepEqual(weapons.getAttackCells({ x: 2, y: 1 }, "left", pocket, "maul"), [
+    { x: 1, y: 1 },
+    { x: 1, y: 2 }
+  ]);
+});
+
+test("equipping and spending charges is pure and reverts on shatter", function () {
+  const initial = weapons.createWeaponState();
+  assert.deepEqual(initial, { id: "ember", charges: null, maxCharges: null });
+
+  const equipped = weapons.equipWeapon(initial, "daggers");
+  assert.equal(initial.id, "ember", "equip must not mutate the previous state");
+  assert.deepEqual(equipped, { id: "daggers", charges: 10, maxCharges: 10 });
+  assert.equal(weapons.chargesText(equipped), "10 / 10 次");
+
+  let state = equipped;
+  for (let i = 0; i < 9; i += 1) {
+    const spent = weapons.spendCharge(state);
+    assert.equal(spent.broke, false);
+    state = spent.state;
+  }
+  assert.equal(state.id, "daggers");
+  assert.equal(state.charges, 1);
+  assert.equal(weapons.chargesText(state), "1 / 10 次");
+
+  const final = weapons.spendCharge(state);
+  assert.equal(final.broke, true);
+  assert.equal(final.shattered, "daggers");
+  assert.deepEqual(final.state, { id: "ember", charges: null, maxCharges: null });
+
+  // The starter blade never breaks and unknown ids are ignored.
+  const starterSpend = weapons.spendCharge(final.state);
+  assert.equal(starterSpend.broke, false);
+  assert.equal(starterSpend.state.id, "ember");
+  const untouched = weapons.equipWeapon(final.state, "nope");
+  assert.deepEqual(untouched, { id: "ember", charges: null, maxCharges: null });
+});
+
+test("weapon ids cycle through floor pools without repeats", function () {
+  const same = function (floor, used) {
+    const first = weapons.pickWeaponId(floor, function () { return 0; }, used);
+    const second = weapons.pickWeaponId(floor, function () { return 0; }, used);
+    assert.equal(first, second, "same rng and used list must be deterministic");
+    return first;
+  };
+  assert.equal(same(0, []), "daggers");
+  assert.equal(same(1, []), "daggers");
+  assert.equal(same(2, []), "glaive");
+  // The starting blade is never generated as a pickup.
+  for (let floor = 0; floor < 3; floor += 1) {
+    for (let i = 0; i < 20; i += 1) {
+      const id = weapons.pickWeaponId(floor, function () { return i / 20; }, []);
+      assert.notEqual(id, "ember");
+      assert.ok(weapons.PICKUP_POOLS[floor].includes(id));
+    }
+  }
+  // When the first pick is already used, the next pick avoids it.
+  assert.equal(weapons.pickWeaponId(0, function () { return 0; }, ["daggers"]), "glaive");
+  assert.equal(weapons.pickWeaponId(2, function () { return 0; }, ["glaive"]), "maul");
+});

```

## 04 · Static Analysis

| 规则 | 严重度 | 置信度 | 状态 | 位置 | 说明 | 证据 |
|---|---|---|---|---|---|---|
| S-ARC-003 | HIGH | 90% | RESOLVED | js/game.js | 公共接口删除或签名变化 | sym:snap-run-round4-20261214-093317-base:js/game.js:advanceWisps:1404:11 |
| S-ARC-003 | HIGH | 90% | RESOLVED | js/maze.js | 公共接口删除或签名变化 | sym:snap-run-round4-20261214-093317-base:js/maze.js:selectWisps:378:11 |
| S-ARC-003 | HIGH | 90% | RESOLVED | js/game.js | 公共接口删除或签名变化 | sym:snap-run-round4-20261214-093317-base:js/game.js:spawnWispMote:1441:11 |
| S-ARC-003 | HIGH | 90% | RESOLVED | js/game.js | 公共接口删除或签名变化 | sym:snap-run-round4-20261214-093317-base:js/game.js:updateWispThreat:1367:11 |
| S-ARC-003 | HIGH | 90% | RESOLVED | js/entities.js | 公共接口删除或签名变化 | sym:snap-run-round4-20261214-093317-base:js/entities.js:wispAt:152:11 |
| S-ARC-003 | HIGH | 90% | RESOLVED | js/game.js | 公共接口删除或签名变化 | sym:snap-run-round4-20261214-093317-base:js/game.js:wispStrike:1380:11 |

## 05 · Agent Behavior

| 规则 | 严重度 | 置信度 | 状态 | 位置 | 说明 | 证据 |
|---|---|---|---|---|---|---|
| B8-001 | LOW | 50% | OPEN | — | 短时间文件批量变化 | chg:run-round4-20261214-093317:061e6fb2a64627b1、chg:run-round4-20261214-093317:080a01f177593601、chg:run-round4-20261214-093317:1d650fb97bd8a02c、chg:run-round4-20261214-093317:25dfb61afb772b3c、chg:run-round4-20261214-093317:40872b9340c08309、chg:run-round4-20261214-093317:41133cc72c377400、chg:run-round4-20261214-093317:43064a6a1b1bd24d、chg:run-round4-20261214-093317:49c145240cf04770、chg:run-round4-20261214-093317:4c9812e8f76cd9d8、chg:run-round4-20261214-093317:5cd1b7d6c9028fb2、chg:run-round4-20261214-093317:6e11d20e59cb0913、chg:run-round4-20261214-093317:9c97482658f8b567、chg:run-round4-20261214-093317:ab8268ec38fbba68、chg:run-round4-20261214-093317:b5c3ebe27a5a68b1、chg:run-round4-20261214-093317:bf9d045ee34354b9、chg:run-round4-20261214-093317:ccd1ba37a2341092、chg:run-round4-20261214-093317:d5672e2ccd6fa14b、chg:run-round4-20261214-093317:f5826eabfb4bcea9 |

## 06 · Verification

- 通过率：0/0
- 通过 0 · 失败 0 · 跳过 0 · 未知 4

**P5 · 验证证据适用性**

| 测试 | 结果 | 适用性 | 命令 | 说明 |
|---|---|---|---|---|
| run-round4-20261214-093317-test-0001 | PASS | UNCERTAIN | "~/nodejs\node.exe" ~/nodejs/node_modules/npm/bin/npm-cli.js test | 无法解析测试覆盖范围，保守标记 UNCERTAIN |
| run-round4-20261214-093317-test-0002 | PASS | UNCERTAIN | "~/nodejs\node.exe" ~/nodejs/node_modules/npm/bin/npm-cli.js test | 无法解析测试覆盖范围，保守标记 UNCERTAIN |
| run-round4-20261214-093317-test-0003 | PASS | UNCERTAIN | "~/nodejs\node.exe" ~/nodejs/node_modules/npm/bin/npm-cli.js test | 无法解析测试覆盖范围，保守标记 UNCERTAIN |
| run-round4-20261214-093317-test-0004 | PASS | UNCERTAIN | "~/nodejs\node.exe" ~/nodejs/node_modules/npm/bin/npm-cli.js test | 无法解析测试覆盖范围，保守标记 UNCERTAIN |

**验证缺口 Finding**

无验证缺口 Finding。

## 07 · Evidence & AI

### Risks & Attention

| 等级 | 类别 | 状态 | 说明 |
|---|---|---|---|
| R2 | ABNORMAL_BEHAVIOR | SUSPECTED | 高影响修改 |
| R2 | ABNORMAL_BEHAVIOR | SUSPECTED | 高影响修改 |

### 数据段状态

| 数据段 | 状态 |
|---|---|
| overview | AVAILABLE |
| project_graph | AVAILABLE |
| changes | AVAILABLE |
| tests | PARTIAL |
| risks | AVAILABLE |

### 证据索引（P6）

| 来源 | 表 | 记录 | run |
|---|---|---|---|
| symbol | project_symbols | sym:snap-run-round4-20261214-093317-base:js/game.js:advanceWisps:1404:11 | run-round4-20261214-093317 |
| symbol | project_symbols | sym:snap-run-round4-20261214-093317-base:js/maze.js:selectWisps:378:11 | run-round4-20261214-093317 |
| symbol | project_symbols | sym:snap-run-round4-20261214-093317-base:js/game.js:spawnWispMote:1441:11 | run-round4-20261214-093317 |
| symbol | project_symbols | sym:snap-run-round4-20261214-093317-base:js/game.js:updateWispThreat:1367:11 | run-round4-20261214-093317 |
| symbol | project_symbols | sym:snap-run-round4-20261214-093317-base:js/entities.js:wispAt:152:11 | run-round4-20261214-093317 |
| symbol | project_symbols | sym:snap-run-round4-20261214-093317-base:js/game.js:wispStrike:1380:11 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:061e6fb2a64627b1 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:080a01f177593601 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:1d650fb97bd8a02c | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:25dfb61afb772b3c | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:40872b9340c08309 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:41133cc72c377400 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:43064a6a1b1bd24d | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:49c145240cf04770 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:4c9812e8f76cd9d8 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:5cd1b7d6c9028fb2 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:6e11d20e59cb0913 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:9c97482658f8b567 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:ab8268ec38fbba68 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:b5c3ebe27a5a68b1 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:bf9d045ee34354b9 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:ccd1ba37a2341092 | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:d5672e2ccd6fa14b | run-round4-20261214-093317 |
| change | change_records | chg:run-round4-20261214-093317:f5826eabfb4bcea9 | run-round4-20261214-093317 |

### Finding 解释（LLM 解释，非事实）

无 finding 解释（LLM 未启用或无 finding）。

### AI 解读（LLM 解释）

LLM 增强未生成报告文字（状态 UNAVAILABLE）。
> 事实由程序确定性得出；「LLM 解释」段为模型生成的自然语言表达，与程序事实严格区分。
> 证据引用可回溯到原始数据库记录（Trace Explorer，只读）。
