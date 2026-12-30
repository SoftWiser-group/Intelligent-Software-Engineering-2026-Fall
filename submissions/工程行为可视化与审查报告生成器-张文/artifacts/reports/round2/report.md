# Engineering Review Report

> **PROJECT** · 迷宫寻宝 Dungeon Explorer
> **Review** · run-round2-20261213-055557 · 2026-12-29

---

## 01 · Overview

| 指标 | 值 |
|---|---|
| 修改文件 | 12 |
| 修改实体 | 42 |
| 行为事件 | 147 |
| 风险记录 | 0 |
| 检测发现 | 1 |

## 02 · Project Architecture

### 文件级 AST 详情

> 每个源文件的结构 AST（程序确定性解析，不含 LLM 推断）。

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
- **js/entities.js**（javascript · 新增 · 279 节点）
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
- **js/progress.js**（javascript · 新增 · 89 节点）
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
- **tests/entities.test.js**（javascript · 新增 · 20 节点）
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
- **tests/progress.test.js**（javascript · 新增 · 18 节点）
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

```mermaid
flowchart TB
classDef added fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#166534
classDef modified fill:#dbeafe,stroke:#386CF6,stroke-width:2px,color:#1e3a8a
classDef deleted fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#b91c1c
classDef related fill:#CFFAFE,stroke:#13A8B8,stroke-dasharray:4 2,color:#0e7490
classDef unchanged fill:#f3f4f6,stroke:#9ca3af,color:#6b7280
  n0["js"]:::modified
  n1["DungeonAudio"]:::related
  n2["activeDirection"]:::related
  n3["addLog"]:::related
  n4["advanceWisps"]:::modified
  n5["announce"]:::related
  n6["announceUnlocks"]:::modified
  n7["applyRun"]:::modified
  n8["banish"]:::modified
  n9["buildDust"]:::related
  n10["buildFloor"]:::related
  n11["buildVitals"]:::related
  n12["carveMaze"]:::related
  n13["cellKey"]:::related
  n14["cellToScreen"]:::related
  n15["checkAchievements"]:::modified
  n16["clamp"]:::related
  n17["clearHeld"]:::related
  n18["clearTimers"]:::related
  n19["closeHelp"]:::related
  n20["closeRecords"]:::modified
  n21["collectFloors"]:::related
  n22["collectSanctuaries"]:::modified
  n23["completeFloor"]:::related
  n24["computeDistances"]:::related
  n25["computeLayout"]:::related
  n26["createWisp"]:::modified
  n27["die"]:::related
  n28["directionFromKey"]:::related
  n29["distance"]:::modified
  n30["drawBones"]:::related
  n31["drawDecor"]:::related
  n32["drawDust"]:::related
  n33["drawExit"]:::related
  n34["drawFloorTile"]:::related
  n35["drawGhostArchitecture"]:::related
  n36["drawGold"]:::related
  n37["drawLighting"]:::related
  n38["drawMinimap"]:::related
  n39["drawMushrooms"]:::related
  n40["drawParticles"]:::related
  n41["drawParticlesDust"]:::related
  n42["drawPlayer"]:::related
  n43["drawPostGlow"]:::related
  n44["drawPotion"]:::related
  n45["drawScene"]:::related
  n46["drawShard"]:::related
  n47["drawStartSigil"]:::related
  n48["drawTorchBase"]:::related
  n49["drawTorchFlame"]:::related
  n50["drawTrap"]:::related
  n51["drawVignette"]:::related
  n52["drawWallTile"]:::related
  n53["drawWisp"]:::modified
  n54["emitPortalParticles"]:::related
  n55["emptyRecords"]:::modified
  n56["enterFloor"]:::related
  n57["findPath"]:::modified
  n58["finishRun"]:::related
  n59["tests"]:::modified
  n60["floorSet"]:::related
  n61["formatRecordDate"]:::modified
  n62["formatScore"]:::related
  n63["formatTime"]:::related
  n64["frame"]:::related
  n65["generate"]:::related
  n66["goToMenu"]:::related
  n67["gridFrom"]:::modified
  n68["handleKeyDown"]:::related
  n69["handleKeyUp"]:::related
  n70["hasLineOfSight"]:::related
  n71["hash2"]:::related
  n72["hideBanner"]:::related
  n73["hideOverlay"]:::related
  n74["hideToast"]:::related
  n75["iconMarkup"]:::related
  n76["inBounds"]:::related
  n77["initMenuScene"]:::related
  n78["installDebugApi"]:::related
  n79["isDormant"]:::modified
  n80["isFloor"]:::modified
  n81["isFloor"]:::related
  n82["isInteractiveElement"]:::related
  n83["key"]:::related
  n84["key"]:::modified
  n85["keyOf"]:::related
  n86["lineOfSight"]:::modified
  n87["loadRecords"]:::modified
  n88["makeGrid"]:::related
  n89["makeGrid"]:::related
  n90["makeRng"]:::related
  n91["makeRunSeed"]:::related
  n92["makeSvgIcon"]:::related
  n93["normalizeRun"]:::modified
  n94["openHelp"]:::related
  n95["openRecords"]:::modified
  n96["pauseGame"]:::modified
  n97["performAction"]:::related
  n98["persistRecords"]:::modified
  n99["pressDirection"]:::related
  n100["pseudo"]:::modified
  n101["punch"]:::related
  n102["random"]:::related
  n103["readBest"]:::related
  n104["releaseDirection"]:::related
  n105["renderFrame"]:::related
  n106["renderLog"]:::related
  n107["resetRunStats"]:::related
  n108["resizeCanvas"]:::related
  n109["resolveCell"]:::related
  n110["resumeGame"]:::related
  n111["revealAround"]:::related
  n112["run"]:::modified
  n113["runCodeFor"]:::related
  n114["runContext"]:::modified
  n115["safeOf"]:::modified
  n116["sanitizeRecords"]:::modified
  n117["schedule"]:::related
  n118["seedLabel"]:::related
  n119["selectSpaced"]:::related
  n120["selectTorches"]:::related
  n121["selectTraps"]:::related
  n122["selectWisps"]:::modified
  n123["setupEnvironment"]:::related
  n124["setupInput"]:::related
  n125["setupOverlay"]:::related
  n126["showBanner"]:::related
  n127["showEndOverlay"]:::related
  n128["showHelpOverlay"]:::related
  n129["showOverlay"]:::related
  n130["showPauseOverlay"]:::related
  n131["showRecordsOverlay"]:::modified
  n132["showStartOverlay"]:::related
  n133["showToast"]:::related
  n134["shuffle"]:::related
  n135["shuffleInPlace"]:::related
  n136["spawnBurst"]:::related
  n137["spawnDust"]:::related
  n138["spawnWispMote"]:::modified
  n139["startOverlayMarkup"]:::related
  n140["startRun"]:::related
  n141["stepWisps"]:::modified
  n142["syncMinimapSize"]:::related
  n143["toCount"]:::modified
  n144["toNumber"]:::modified
  n145["toggleSound"]:::related
  n146["trapOverlayFocus"]:::modified
  n147["tryMove"]:::related
  n148["unlockAchievements"]:::modified
  n149["unlockedCount"]:::modified
  n150["unlockedIds"]:::modified
  n151["update"]:::related
  n152["updateBestUI"]:::related
  n153["updateBoardStatus"]:::related
  n154["updateControls"]:::related
  n155["updateHUD"]:::related
  n156["updateParticles"]:::related
  n157["updateSoundUI"]:::related
  n158["updateTimeHud"]:::related
  n159["updateWispThreat"]:::modified
  n160["wanderStep"]:::modified
  n161["wispAt"]:::modified
  n162["wispStrike"]:::modified
  n163["worldToScreen"]:::related
  n164["writeBest"]:::related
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
  n59 --> n60
  n0 --> n61
  n0 --> n62
  n0 --> n63
  n0 --> n64
  n0 --> n65
  n0 --> n66
  n59 --> n67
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
  n59 --> n83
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
  n59 --> n112
  n0 --> n113
  n0 --> n114
  n59 --> n115
  n0 --> n116
  n0 --> n117
  n0 --> n118
  n0 --> n119
  n0 --> n120
  n0 --> n121
  n0 --> n122
  n0 --> n123
  n0 --> n124
  n0 --> n125
  n0 --> n126
  n0 --> n127
  n0 --> n128
  n0 --> n129
  n0 --> n130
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
  n0 --> n141
  n0 --> n142
  n0 --> n143
  n0 --> n144
  n0 --> n145
  n0 --> n146
  n0 --> n147
  n0 --> n148
  n0 --> n149
  n59 --> n150
  n0 --> n151
  n0 --> n152
  n0 --> n153
  n0 --> n154
  n0 --> n155
  n0 --> n156
  n0 --> n157
  n0 --> n158
  n0 --> n159
  n0 --> n160
  n0 --> n161
  n0 --> n162
  n0 --> n163
  n0 --> n164
  n59 -.-> n0
  n59 -.-> n0
  n59 -.-> n0
  n59 -.-> n0
  n59 -.-> n0
  n59 -.-> n0
  n59 -.-> n0
  n59 -.-> n0
```

## 03 · Change Analysis

| 操作 | 数量 |
|---|---|
| CREATE | 4 |
| MODIFY | 8 |
| DELETE | 0 |
| UNKNOWN | 0 |

| 文件 | 代码实体 | 操作 | 行数变化 |
|---|---|---|---|
| tests/progress.test.js | run | CREATE | +194/-0 |
| tests/progress.test.js | unlockedIds | CREATE | +194/-0 |
| js/game.js | advanceWisps | MODIFY | +747/-16 |
| js/game.js | announceUnlocks | MODIFY | +747/-16 |
| js/game.js | checkAchievements | MODIFY | +747/-16 |
| js/game.js | closeRecords | MODIFY | +747/-16 |
| js/game.js | drawWisp | MODIFY | +747/-16 |
| js/game.js | formatRecordDate | MODIFY | +747/-16 |
| js/game.js | loadRecords | MODIFY | +747/-16 |
| js/game.js | openRecords | MODIFY | +747/-16 |
| js/game.js | pauseGame | MODIFY | +747/-16 |
| js/game.js | persistRecords | MODIFY | +747/-16 |
| js/game.js | runContext | MODIFY | +747/-16 |
| js/game.js | showRecordsOverlay | MODIFY | +747/-16 |
| js/game.js | spawnWispMote | MODIFY | +747/-16 |
| js/game.js | trapOverlayFocus | MODIFY | +747/-16 |
| js/game.js | updateWispThreat | MODIFY | +747/-16 |
| js/game.js | wispStrike | MODIFY | +747/-16 |
| package.json | （文件级，未定位到符号） | MODIFY | +2/-2 |
| index.html | （文件级，未定位到符号） | MODIFY | +35/-1 |
| js/entities.js | banish | CREATE | +295/-0 |
| js/entities.js | createWisp | CREATE | +295/-0 |
| js/entities.js | distance | CREATE | +295/-0 |
| js/entities.js | findPath | CREATE | +295/-0 |
| js/entities.js | isDormant | CREATE | +295/-0 |
| js/entities.js | isFloor | CREATE | +295/-0 |
| js/entities.js | key | CREATE | +295/-0 |
| js/entities.js | lineOfSight | CREATE | +295/-0 |
| js/entities.js | pseudo | CREATE | +295/-0 |
| js/entities.js | stepWisps | CREATE | +295/-0 |
| js/entities.js | wanderStep | CREATE | +295/-0 |
| js/entities.js | wispAt | CREATE | +295/-0 |
| css/style.css | （文件级，未定位到符号） | MODIFY | +270/-3 |
| js/maze.js | collectSanctuaries | MODIFY | +98/-3 |
| js/maze.js | selectWisps | MODIFY | +98/-3 |
| README.md | （文件级，未定位到符号） | MODIFY | +66/-21 |
| js/audio.js | （文件级，未定位到符号） | MODIFY | +66/-0 |
| tests/entities.test.js | gridFrom | CREATE | +207/-0 |
| tests/entities.test.js | safeOf | CREATE | +207/-0 |
| js/progress.js | applyRun | CREATE | +226/-0 |
| js/progress.js | emptyRecords | CREATE | +226/-0 |
| js/progress.js | normalizeRun | CREATE | +226/-0 |
| js/progress.js | sanitizeRecords | CREATE | +226/-0 |
| js/progress.js | toCount | CREATE | +226/-0 |
| js/progress.js | toNumber | CREATE | +226/-0 |
| js/progress.js | unlockAchievements | CREATE | +226/-0 |
| js/progress.js | unlockedCount | CREATE | +226/-0 |
| tests/maze.test.js | （文件级，未定位到符号） | MODIFY | +36/-2 |

**README.md** · +66/-21

```diff
--- a/README.md
+++ b/README.md
@@ -1,11 +1,11 @@
 # Dungeon Explorer · 迷宫寻宝
 
-> 课程实验 · 第一轮  
-> 一场提灯深入余烬地窟的程序化迷宫远征。
+> 课程实验 · 第二轮  
+> 提灯深入余烬地窟，在游魂的注视下带走最后的光。
 
-Dungeon Explorer 是一个可直接在浏览器中游玩的迷宫寻宝游戏。玩家提着一盏灯，穿过由递归回溯算法实时生成的地窟，收集每层散落的 **3 枚余烬碎片**，避开尖刺，找到传送门，直到抵达第三层的 **余烬宝库**。
+Dungeon Explorer 是一个可直接在浏览器中游玩的迷宫寻宝游戏。玩家提着一盏灯，穿过由递归回溯算法实时生成的地窟，收集每层散落的 **3 枚余烬碎片**，避开尖刺与**余烬游魂**，找到传送门，直到抵达第三层的 **余烬宝库**。
 
-界面使用暗色石壁、暖金灯火与古卷式排版，游戏画面由 Canvas 2D 实时绘制。整个项目没有前端框架、没有构建步骤，也没有运行时外部依赖。
+第二轮加入了会巡游、追击并畏惧火光的余烬游魂，以及跨局保存的远征档案与 9 项成就。界面使用暗色石壁、暖金灯火与古卷式排版，游戏画面由 Canvas 2D 实时绘制。整个项目没有前端框架、没有构建步骤，也没有运行时外部依赖。
 
 ---
 
@@ -21,7 +21,7 @@
 
 因为游戏使用经典的 `<script>` 文件而不是 ES Module，也可以直接双击 `index.html` 开始游玩；推荐通过 `npm start` 访问以获得一致的浏览器行为。
 
-运行迷宫生成测试：
+运行全部自动化测试（迷宫生成、游魂 AI、档案与成就，共 30 项）：
 
 ```bash
 npm test
@@ -34,10 +34,19 @@
 - 每层有 **3 枚余烬碎片**。碎片集齐后，传送门上的三枚符文会亮起。
 - 走进已开启的传送门即可深入下一层。第三层通关后远征完成。
 - **尖刺陷阱**会扣除 1 颗生命和 50 分。生命归零，远征结束。
+- **余烬游魂**在深处巡游。被它触碰会失去 1 颗生命；它随后会退回巢穴沉睡 6 秒，你也会获得 1.5 秒的无敌缓冲。
+- **火光庇护**：游魂不敢踏入火把照亮的砖石（与火把四向相邻的地砖）。站在这些地砖上，游魂无法靠近或攻击你。
 - **红色药剂**恢复 1 颗生命；生命已满时会转化为 75 分。
-- **金币**提供少量分数。
-- 已探索的区域会留在小地图上；未进入过的区域只会留下极淡的空间轮廓。
-- 生命、分数、碎片、用时都会保留在侧栏的远征状态中。最佳分数保存在本地浏览器。
+- **金币**提供少量分数。已探索的区域会留在小地图上；未进入过的区域只会留下极淡的空间轮廓。
+- 生命、分数、碎片、用时都会保留在侧栏的远征状态中。最佳分数、最快通关、生涯统计与成就保存在本地浏览器。
+
+### 游魂的行为
+
+- 每层分别有 1 / 2 / 3 只游魂，生成在离入口较远的深层区域，不会与收集物、陷阱或传送门重叠。
+- 游魂与玩家一样按格移动，但每 2–3 个玩家回合才行动一次，因此可以拉开距离。
+- 玩家进入 7 格内且视线未被石墙阻挡时，游魂会沿 BFS 最短路追击；进入火把庇护所或脱离视线后，它会返回巢穴附近游荡。
+- 游魂不会穿过火把庇护地砖，也不会与另一只游魂重叠。
+- 玩家主动撞进游魂所在格同样会损失 1 颗生命，游魂被放逐回巢穴。
 
 ### 计分
 
@@ -48,6 +57,23 @@
 | 满血时拾取药剂 | 75 |
 | 点亮传送门 / 进入下一层 | 500 + 当前层数 × 150 + 剩余生命 × 100 |
 | 触发尖刺 | 扣 50（最低为 0） |
+| 被游魂触碰 | 不扣分，失去 1 颗生命 |
+
+### 成就
+
+| 成就 | 条件 |
+| --- | --- |
+| 初次深入 | 抵达第 II 层 |
+| 余烬之主 | 完成一次完整远征 |
+| 不染尘埃 | 毫发无伤地完成远征 |
+| 疾行提灯者 | 在 4 分钟内完成远征 |
+| 拾金者 | 单局拾取 25 枚金币 |
+| 与刃共舞 | 单局触发 3 次尖刺陷阱 |
+| 深渊制图师 | 单层探索度达到 90% |
+| 避影者 | 抵达第 III 层且未被游魂触碰 |
+| 残灯未熄 | 仅剩 1 点生命时完成远征 |
+
+成就一经解锁即写入本地档案；远征结算页会列出本局新解锁的成就。
 
 ### 操作
 
@@ -59,6 +85,7 @@
 | 开始 / 继续 | `Enter` |
 | 音效开关 | `M` |
 | 玩法说明 | `H` |
+| 远征档案 | `V` |
 | 触屏 | 滑动画面，或使用右下角方向键 |
 
 ---
@@ -66,14 +93,16 @@
 ## 特性
 
 - **程序化迷宫**：递归回溯生成主路径，结合房间开挖与“编织”处理（打通部分死路），每局、每层都不同；出口按 BFS 距离放在离起点最远的位置。每层入口都会打开一间 5×3 的前厅。
-- **氛围渲染**：Canvas 手绘石壁、双层石板、裂缝、苔藓、骸骨、壁挂火把、雾气、尘埃、余烬粒子与灯笼光晕。
-- **视野与记忆**：结合半径判断和格点视线遮挡，提灯照亮周围，探索过的区域保留在脑海与小地图中。
-- **完整游戏循环**：标题页、三章地窟、暂停、帮助、层间过渡、胜利 / 失败结算、重新开始、返回标题。
+- **余烬游魂**：带视线判定与 BFS 追击的回合制猎手。移动节奏、火把庇护所、放逐与无敌缓冲共同构成可读、可反制的威胁。
+- **远征档案**：最佳分数、最快通关、生涯远征 / 通关次数、累计碎片与金币、最深抵达，以及 9 项跨局成就；标题页、顶栏、暂停页与结算页都可进入档案。
+- **氛围渲染**：Canvas 手绘石壁、双层石板、裂缝、苔藓、骸骨、壁挂火把、雾气、尘埃、余烬粒子与灯笼光晕。游魂带有冷色灵光、飘动烟带与追击时的余烬瞳孔。
+- **视野与记忆**：结合半径判断和格点视线遮挡，提灯照亮周围，探索过的区域保留在脑海与小地图中；小地图会标出已发现的游魂。
+- **完整游戏循环**：标题页、三章地窟、暂停、帮助、档案、层间过渡、胜利 / 失败结算、重新开始、返回标题。
 - **可复现迷宫**：每次远征有种子并在页脚显示；同一层 + 同一种子的布局一致。
-- **程序化音效**：WebAudio 实时合成脚步声、金币、碎片、陷阱、传送门与环境低频氛围，无音频素材文件。
-- **可验证**：迷宫生成有 Node 原生测试覆盖连通性、物品不重叠、入口厅、火把位置与种子确定性。
+- **程序化音效**：WebAudio 实时合成脚步声、金币、碎片、陷阱、传送门、游魂低语 / 尖啸 / 放逐与提示音，无音频素材文件。
+- **可验证**：三个 Node 原生测试文件覆盖迷宫连通性与物品布局、游魂寻路与战斗规则、档案清洗与成就边界。
 - **响应式**：桌面双栏布局；手机与横屏设备切换为全宽游戏视野、靠近玩家的相机和触屏方向键。
-- **无障碍基础**：完整键盘操作、可见焦点、`aria-live` 播报、弹窗焦点管理、对 `prefers-reduced-motion` 的适配；在没有 WebAudio 或本地存储的环境中会安静降级。
+- **无障碍**：完整键盘操作、可见焦点、`aria-live` 播报、弹窗焦点管理与 Tab 焦点约束、对 `prefers-reduced-motion` 的适配；在没有 WebAudio 或本地存储的环境中会安静降级。
 - **本地资产**：Cinzel / Manrope 字体随项目提供（OFL 许可），页面不依赖 CDN。
 
 ---
@@ -86,10 +115,15 @@
 ├── css/style.css           # 视觉系统、布局、响应式与动效
 ├── js/
 │   ├── maze.js             # 纯迷宫生成逻辑（浏览器 + Node 双用）
+│   ├── entities.js         # 纯游魂 AI：视线、BFS 寻路、追击与放逐
+│   ├── progress.js         # 纯档案 / 成就逻辑
 │   ├── audio.js            # WebAudio 程序化音效与氛围
 │   ├── game.js             # 游戏状态、输入、渲染、UI、小地图
 ├── assets/fonts/           # 本地字体与 OFL 许可文本
-├── tests/maze.test.js      # Node 原生测试
+├── tests/
+│   ├── maze.test.js        # 迷宫生成 / 布局测试
+│   ├── entities.test.js    # 游魂 AI 测试
+│   └── progress.test.js    # 档案与成就测试
 ├── server.js               # 零依赖静态文件服务器
 ├── package.json
 └── README.md
@@ -97,27 +131,38 @@
 
 ### 迷宫生成
 
-`js/maze.js` 将宽高限制为奇数格。先在奇数坐标间执行随机深度优先搜索（递归回溯），再随机挖出 3×3 / 5×3 的厅室，并按概率打通部分死路形成回路；入口固定开出一个 5×3 的进场大厅。随后用 BFS 计算可达距离，把传送门放在最远可达点，并按最小间距放置碎片、药剂和金币，最后把火把放到贴墙且邻接地面的位置。
+`js/maze.js` 将宽高限制为奇数格。先在奇数坐标间执行随机深度优先搜索（递归回溯），再随机挖出 3×3 / 5×3 的厅室，并按概率打通部分死路形成回路；入口固定开出一个 5×3 的进场大厅。随后用 BFS 计算可达距离，把传送门放在最远可达点，并按最小间距放置碎片、药剂和金币；火把被放在贴墙且邻接地面的位置。与火把相邻的地砖会记录为庇护格，游魂巢穴则从远离入口、传送门与庇护格的深层地砖中挑选。
+
+### 游魂 AI
+
+`js/entities.js` 是一个不依赖 DOM 的纯模块：
+
+1. `findPath()` 用 BFS 在网格上寻路，可传入一组不可通行的庇护格；
+2. `lineOfSight()` 与渲染层共用同一套整数采样规则，避免“隔墙看见”；
+3. `stepWisps()` 按玩家步数推进，返回 `alert` / `move` / `strike` 事件；被击中或撞上玩家时调用 `banish()`，把游魂送回巢穴并进入沉睡。
+
+追踪、庇护、无敌缓冲与沉睡时长均可由 Node 测试直接验证。
 
 ### 渲染
 
 `js/game.js` 使用两层画面：
 
-1. 世界层：按格绘制地板、墙体、装饰、收集物、陷阱、传送门、玩家与粒子；
-2. 光照层：在离屏 Canvas 中铺一层夜色，再用径向渐变“挖出”灯笼、火把、碎片和已开启传送门的光；最后叠加暖色辉光与暗角。
+1. 世界层：按格绘制地板、墙体、装饰、收集物、陷阱、传送门、游魂、玩家与粒子；
+2. 光照层：在离屏 Canvas 中铺一层夜色，再用径向渐变“挖出”灯笼、火把、碎片、游魂与已开启传送门的光；最后叠加暖色辉光与暗角。游魂靠近时，画面边缘会泛起极淡的冷色，顶部状态变为“游魂逼近”。
 
 桌面端相机保持约 15×10 格的视野跟随玩家；手机竖屏约 7.6 格宽；短横屏使用更宽的视野以适配有限高度。小地图独立绘制并随探索增量更新。
 
 ### 本地存储
 
-- `dungeon-explorer:best`：历史最佳分数；
+- `dungeon-explorer:records`：最佳分数 / 最快通关 / 生涯统计 / 成就解锁时间；
+- `dungeon-explorer:best`：历史最佳分数（与第一轮存档兼容）；
 - `dungeon-explorer:muted`：音效开关状态。
 
-如果浏览器禁止本地存储，游戏会正常运行，只是不会记住这两项设置。
+如果浏览器禁止本地存储，游戏会正常运行，只是不会记住这些数据。档案数据在读取时会经过清洗，损坏或伪造的字段会回退为安全值。
 
 ### 调试钩子
 
-以 `?debug=1` 打开页面时（例如 `http://127.0.0.1:4173/?debug=1`），`window.__dungeon` 会暴露只读状态快照、`isFloor()` 与测试用 `teleport()`，用于课程验收和自动化走查。正常访问不会启用这个接口，也不影响游戏平衡。
+以 `?debug=1` 打开页面时（例如 `http://127.0.0.1:4173/?debug=1`），`window.__dungeon` 会暴露只读状态快照、`isFloor()` 与测试用 `teleport()`，用于课程验收和自动化走查。快照包含真实游魂位置、威胁状态、庇护格、当前档案与成就。正常访问不会启用这个接口，也不影响游戏平衡。
 
 ---
 

```

**css/style.css** · +270/-3

```diff
--- a/css/style.css
+++ b/css/style.css
@@ -645,6 +645,23 @@
   box-shadow: 0 0 8px rgba(213, 107, 83, 0.55);
 }
 
+.board-state.is-danger {
+  border-color: rgba(213, 107, 83, 0.42);
+  background: rgba(32, 12, 9, 0.7);
+  color: #e3a18f;
+}
+
+.board-state.is-danger .live-dot {
+  background: #e07a61;
+  box-shadow: 0 0 10px rgba(224, 122, 97, 0.8);
+  animation: threat-pulse 1.1s ease-in-out infinite;
+}
+
+@keyframes threat-pulse {
+  0%, 100% { opacity: 0.55; transform: scale(0.86); }
+  50% { opacity: 1; transform: scale(1.15); }
+}
+
 .board-state.is-idle .live-dot {
   background: #6d6253;
   box-shadow: none;
@@ -1227,8 +1244,9 @@
 
 .map-legend {
   display: flex;
+  flex-wrap: wrap;
   align-items: center;
-  gap: 13px;
+  gap: 6px 13px;
   color: #6f6250;
   font-size: 8px;
   letter-spacing: 0.03em;
@@ -1249,6 +1267,7 @@
 .player-dot { background: #f3d79f; box-shadow: 0 0 4px rgba(243, 215, 159, 0.7); }
 .shard-dot { background: var(--gold); box-shadow: 0 0 4px rgba(215, 166, 91, 0.6); }
 .exit-dot { background: var(--teal); box-shadow: 0 0 4px rgba(107, 202, 180, 0.6); }
+.wisp-dot { background: #cf745d; box-shadow: 0 0 4px rgba(207, 116, 93, 0.65); }
 
 /* Log panel */
 
@@ -1897,7 +1916,7 @@
 
 .help-grid {
   display: grid;
-  grid-template-columns: repeat(3, 1fr);
+  grid-template-columns: repeat(4, 1fr);
   gap: 9px;
   margin: 18px 0;
 }
@@ -1933,6 +1952,11 @@
 .help-card:nth-child(3) .help-card-icon {
   border-color: rgba(107, 202, 180, 0.28);
   color: var(--teal);
+}
+
+.help-card:nth-child(4) .help-card-icon {
+  border-color: rgba(151, 211, 197, 0.3);
+  color: #a6d9cc;
 }
 
 .help-card h3 {
@@ -2256,6 +2280,242 @@
   flex: 1;
   min-height: 43px;
   font-size: 9px;
+}
+
+/* ---------------------------------------------
+   Records & achievements
+   --------------------------------------------- */
+
+.records-modal {
+  width: min(100%, 780px);
+}
+
+.records-stats {
+  display: grid;
+  grid-template-columns: repeat(4, 1fr);
+  margin-top: 20px;
+  border-top: 1px solid rgba(115, 91, 60, 0.26);
+  border-bottom: 1px solid rgba(115, 91, 60, 0.26);
+  background: rgba(9, 8, 6, 0.26);
+}
+
+.record-stat {
+  padding: 14px 9px;
+  text-align: center;
+}
+
+.record-stat + .record-stat {
+  border-left: 1px solid rgba(115, 91, 60, 0.2);
+}
+
+.record-stat span {
+  display: block;
+  color: #756754;
+  font-size: 7px;
+  font-weight: 700;
+  letter-spacing: 0.17em;
+  text-transform: uppercase;
+}
+
+.record-stat strong {
+  display: block;
+  margin-top: 6px;
+  color: var(--gold-bright);
+  font-family: var(--display);
+  font-size: 21px;
+  font-weight: 500;
+  letter-spacing: 0.04em;
+  line-height: 1.1;
+}
+
+.records-cumulative {
+  margin: 12px 0 0;
+  color: #6f6251;
+  font-size: 8px;
+  letter-spacing: 0.03em;
+  text-align: center;
+}
+
+.records-cumulative b {
+  color: #a9936f;
+  font-weight: 600;
+}
+
+.records-achievements-head {
+  display: flex;
+  align-items: center;
+  justify-content: space-between;
+  margin: 20px 0 9px;
+  padding-bottom: 7px;
+  border-bottom: 1px solid rgba(109, 88, 61, 0.24);
+  color: #8a7a63;
+  font-size: 8px;
+  font-weight: 700;
+  letter-spacing: 0.2em;
+  text-transform: uppercase;
+}
+
+.records-achievement-count {
+  color: var(--gold);
+  letter-spacing: 0.1em;
+}
+
+.achievement-grid {
+  display: grid;
+  grid-template-columns: repeat(3, minmax(0, 1fr));
+  gap: 7px;
+}
+
+.achievement-card {
+  display: grid;
+  grid-template-columns: 30px minmax(0, 1fr);
+  gap: 9px;
+  padding: 10px 10px 9px;
+  border: 1px solid rgba(109, 88, 61, 0.26);
+  background: rgba(8, 7, 5, 0.36);
+  transition: border-color 180ms ease, background 180ms ease;
+}
+
+.achievement-card.is-unlocked {
+  border-color: rgba(179, 139, 82, 0.4);
+  background:
+    linear-gradient(135deg, rgba(215, 166, 91, 0.06), transparent 62%),
+    rgba(8, 7, 5, 0.4);
+}
+
+.achievement-card.is-locked {
+  opacity: 0.5;
+}
+
+.achievement-icon {
+  display: grid;
+  width: 28px;
+  height: 28px;
+  place-items: center;
+  border: 1px solid rgba(129, 104, 68, 0.36);
+  color: #8b7657;
+  transform: rotate(45deg);
+}
+
+.achievement-icon .icon {
+  width: 14px;
+  height: 14px;
+  transform: rotate(-45deg);
+}
+
+.achievement-card.is-unlocked .achievement-icon {
+  border-color: rgba(220, 172, 103, 0.55);
+  background: rgba(215, 166, 91, 0.08);
+  color: var(--gold-bright);
+  box-shadow: 0 0 18px rgba(214, 160, 82, 0.12);
+}
+
+.achievement-copy h3 {
+  margin: 1px 0 0;
+  color: #c6b69b;
+  font-size: 10px;
+  font-weight: 700;
+  letter-spacing: 0.03em;
+}
+
+.achievement-card.is-locked .achievement-copy h3 {
+  color: #9c8d76;
+}
+
+.achievement-copy p {
+  margin: 3px 0 0;
+  color: #7b6e5c;
+  font-size: 8px;
+  line-height: 1.55;
+}
+
+.achievement-state {
+  display: block;
+  margin-top: 5px;
+  color: #6a5d4c;
+  font-size: 7px;
+  font-weight: 600;
+  letter-spacing: 0.08em;
+  text-transform: uppercase;
+}
+
+.achievement-card.is-unlocked .achievement-state {
+  color: #a98c5c;
+}
+
+.records-modal .modal-actions .btn {
+  flex: 0 1 250px;
+}
+
+/* ---------------------------------------------
+   End-screen additions
+   --------------------------------------------- */
+
+.end-runline {
+  margin: 10px 0 0;
+  color: #6e6150;
+  font-size: 8px;
+  letter-spacing: 0.04em;
+}
+
+.end-runline b {
+  color: #ad9773;
+  font-weight: 600;
+}
+
+.end-unlocks {
+  margin-top: 14px;
+  padding: 11px 12px;
+  border: 1px solid rgba(181, 140, 82, 0.3);
+  background:
+    linear-gradient(135deg, rgba(215, 166, 91, 0.06), transparent 60%),
+    rgba(8, 7, 5, 0.3);
+  text-align: left;
+}
+
+.end-unlocks-label {
+  display: block;
+  color: #8f7b5d;
+  font-size: 7px;
+  font-weight: 700;
+  letter-spacing: 0.18em;
+  text-transform: uppercase;
+}
+
+.end-unlock-list {
+  display: flex;
+  flex-wrap: wrap;
+  gap: 6px;
+  margin-top: 8px;
+}
+
+.end-unlock {
+  display: inline-flex;
+  align-items: center;
+  gap: 5px;
+  padding: 4px 8px;
+  border: 1px solid rgba(184, 143, 85, 0.3);
+  color: #c6b18c;
+  font-size: 8px;
+  font-weight: 600;
+  letter-spacing: 0.03em;
+}
+
+.end-unlock .icon {
+  width: 11px;
+  height: 11px;
+  color: var(--gold);
+}
+
+.toast.is-achievement {
+  border-color: rgba(215, 166, 91, 0.55);
+  background: rgba(34, 26, 14, 0.94);
+  color: var(--gold-bright);
+  box-shadow: 0 12px 36px rgba(0, 0, 0, 0.5), 0 0 22px rgba(215, 166, 91, 0.1);
+}
+
+.start-actions {
+  flex-wrap: wrap;
 }
 
 /* ---------------------------------------------
@@ -2346,6 +2606,11 @@
   .help-card p { align-self: start; }
   .control-table { grid-template-columns: 1fr; gap: 2px; }
   .modal-actions .btn-primary { flex: 1; }
+  .records-stats { grid-template-columns: repeat(2, 1fr); }
+  .record-stat:nth-child(3) { border-left: 0; border-top: 1px solid rgba(115, 91, 60, 0.2); }
+  .record-stat:nth-child(4) { border-top: 1px solid rgba(115, 91, 60, 0.2); }
+  .achievement-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
+  .records-modal .modal-actions .btn { flex: 1; }
   .end-stats { grid-template-columns: repeat(2, 1fr); }
   .end-stat:nth-child(3) { border-left: 0; border-top: 1px solid rgba(115, 91, 60, 0.18); }
   .end-stat:nth-child(4) { border-top: 1px solid rgba(115, 91, 60, 0.18); }
@@ -2371,6 +2636,8 @@
   .end-screen h2 { font-size: 30px; }
   .end-score-value { font-size: 32px; }
   .end-emblem { width: 54px; height: 54px; margin-bottom: 16px; }
+  .achievement-grid { grid-template-columns: 1fr; }
+  .achievement-card { padding: 9px; }
   .pause-emblem { width: 48px; height: 48px; margin-bottom: 14px; }
   .mobile-controls { grid-template-columns: repeat(3, 38px); grid-template-rows: repeat(3, 38px); right: 12px; bottom: max(56px, calc(env(safe-area-inset-bottom) + 52px)); }
   .inline-objective-copy .micro-label { font-size: 6.5px; }
@@ -2480,7 +2747,7 @@
   }
   .modal-header { padding-bottom: 10px; }
   .modal-header h2 { font-size: 24px; }
-  .help-grid { grid-template-columns: repeat(3, 1fr); margin: 11px 0; gap: 7px; }
+  .help-grid { grid-template-columns: repeat(4, 1fr); margin: 11px 0; gap: 7px; }
   .help-card { padding: 9px; }
   .help-card-icon { width: 24px; height: 24px; margin-bottom: 6px; }
   .help-card p { line-height: 1.5; }

```

**index.html** · +35/-1

```diff
--- a/index.html
+++ b/index.html
@@ -81,6 +81,33 @@
         <circle cx="8.2" cy="8.2" r="3.7" fill="none" stroke="currentColor" stroke-width="1.5"/>
         <path d="m10.9 10.9 8 8M15.4 15.4l-2 2m4-4-2 2" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
       </symbol>
+      <symbol id="i-ghost" viewBox="0 0 24 24">
+        <path d="M12 2.4c4.1 0 6.8 2.8 6.8 6.9v10.8c0 .8-.9 1.2-1.5.7l-1.4-1.1-1.5 1.2c-.4.3-.9.3-1.3 0l-1.1-.9-1.1.9c-.4.3-.9.3-1.3 0l-1.5-1.2-1.4 1.1c-.6.5-1.5.1-1.5-.7V9.3c0-4.1 2.7-6.9 6.8-6.9Z" fill="currentColor"/>
+        <path d="M9 10.2c0 1.1.7 1.9 1.6 1.9s1.6-.8 1.6-1.9M13.8 10.2c0 1.1.7 1.9 1.6 1.9" fill="none" stroke="#17120c" stroke-width="1.5" stroke-linecap="round"/>
+        <path d="M10.1 15.1h3.8" stroke="#17120c" stroke-width="1.2" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-crown" viewBox="0 0 24 24">
+        <path d="m3.4 7.2 4.2 3.3L12 4l4.4 6.5 4.2-3.3-1.7 10.1H5.1L3.4 7.2Z" fill="currentColor"/>
+        <path d="M5.6 19.2h12.8M6.6 21h10.8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-shield" viewBox="0 0 24 24">
+        <path d="M12 2.3 20 5v6.4c0 5-3.4 8.5-8 10.3-4.6-1.8-8-5.3-8-10.3V5l8-2.7Z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
+        <path d="m8.3 11.7 2.5 2.5 4.9-5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
+      </symbol>
+      <symbol id="i-hourglass" viewBox="0 0 24 24">
+        <path d="M7 3h10M7 21h10M8 3c0 4.2 4 4.8 4 9s-4 4.8-4 9M16 3c0 4.2-4 4.8-4 9s4 4.8 4 9" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
+        <path d="M9.6 6.4h4.8L12 9.4l-2.4-3ZM11 15.2h2l1.2 2.4H9.8L11 15.2Z" fill="currentColor" opacity=".65"/>
+      </symbol>
+      <symbol id="i-coin" viewBox="0 0 24 24">
+        <circle cx="12" cy="12" r="8.6" fill="none" stroke="currentColor" stroke-width="1.5"/>
+        <circle cx="12" cy="12" r="5.6" fill="none" stroke="currentColor" stroke-width="1" opacity=".55"/>
+        <path d="M12 8.2v7.6M9.8 10.1h3.3a1.8 1.8 0 0 1 0 3.6H9.8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
+      </symbol>
+      <symbol id="i-map" viewBox="0 0 24 24">
+        <path d="m3 5.6 5.8-2 6.4 2 5.8-2v14.8l-5.8 2-6.4-2-5.8 2V5.6Z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/>
+        <path d="M8.8 3.6v14.8M15.2 5.6v14.8" fill="none" stroke="currentColor" stroke-width="1.2" opacity=".6"/>
+        <path d="m10.6 9.4 1.4-1.9 1.4 1.9-1.4 1.9-1.4-1.9Z" fill="currentColor"/>
+      </symbol>
     </defs>
   </svg>
 
@@ -110,6 +137,10 @@
           <span class="best-label">BEST</span>
           <strong id="bestScore">—</strong>
         </div>
+        <button class="icon-button" id="recordsButton" type="button" aria-label="查看远征档案与成就">
+          <svg class="icon"><use href="#i-trophy"></use></svg>
+          <span class="button-label">档案</span>
+        </button>
         <button class="icon-button" id="soundButton" type="button" aria-label="关闭音效" aria-pressed="true">
           <svg class="icon sound-on-icon"><use href="#i-sound"></use></svg>
           <svg class="icon sound-off-icon"><use href="#i-muted"></use></svg>
@@ -232,6 +263,7 @@
             <span><i class="legend-dot player-dot"></i>你</span>
             <span><i class="legend-dot shard-dot"></i>碎片</span>
             <span><i class="legend-dot exit-dot"></i>传送门</span>
+            <span><i class="legend-dot wisp-dot"></i>游魂</span>
           </div>
         </section>
 
@@ -246,7 +278,7 @@
     </main>
 
     <footer class="footer">
-      <span class="footer-controls"><svg class="icon"><use href="#i-key"></use></svg> WASD / 方向键移动 <span class="footer-sep">·</span> 长按连续移动 <span class="footer-sep">·</span> ESC 暂停</span>
+      <span class="footer-controls"><svg class="icon"><use href="#i-key"></use></svg> WASD / 方向键移动 <span class="footer-sep">·</span> 长按连续移动 <span class="footer-sep">·</span> ESC 暂停 <span class="footer-sep">·</span> V 档案</span>
       <span class="footer-credit">PROCEDURAL CATACOMBS <span class="footer-sep">·</span> SEED <b id="footerSeed">—</b></span>
     </footer>
   </div>
@@ -274,6 +306,8 @@
   <div class="sr-only" id="liveRegion" aria-live="polite" aria-atomic="true"></div>
 
   <script src="js/maze.js" defer></script>
+  <script src="js/entities.js" defer></script>
+  <script src="js/progress.js" defer></script>
   <script src="js/audio.js" defer></script>
   <script src="js/game.js" defer></script>
 </body>

```

**js/audio.js** · +66/-0

```diff
--- a/js/audio.js
+++ b/js/audio.js
@@ -311,6 +311,72 @@
       this._noise(0.32, { filter: "lowpass", frequency: 1200, endFrequency: 160, volume: 0.11, when: now });
       this._tone(95, 0.38, { type: "sawtooth", volume: 0.06, endFrequency: 42, filterFrequency: 380, when: now });
       this._tone(190, 0.1, { type: "square", volume: 0.024, endFrequency: 80, when: now });
+    }
+
+    wispWhisper() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.42, {
+        filter: "bandpass",
+        frequency: 1500,
+        endFrequency: 720,
+        q: 2.4,
+        volume: 0.008,
+        when: now
+      });
+      this._tone(392, 0.36, {
+        type: "sine",
+        volume: 0.007,
+        endFrequency: 352,
+        filterFrequency: 1200,
+        when: now
+      });
+    }
+
+    wispAlert() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._tone(233.08, 0.5, { type: "triangle", volume: 0.02, endFrequency: 220, filterFrequency: 900, when: now });
+      this._tone(311.13, 0.62, { type: "sine", volume: 0.012, endFrequency: 293.66, when: now + 0.07 });
+      this._noise(0.5, { filter: "bandpass", frequency: 1800, endFrequency: 900, q: 1.8, volume: 0.011, when: now });
+    }
+
+    wispStrike() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      this._noise(0.4, { filter: "lowpass", frequency: 1100, endFrequency: 140, volume: 0.085, when: now });
+      this._tone(138.59, 0.42, { type: "sawtooth", volume: 0.05, endFrequency: 46, filterFrequency: 340, when: now });
+      this._tone(207.65, 0.24, { type: "square", volume: 0.016, endFrequency: 98, when: now + 0.015 });
+    }
+
+    wispBanish() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      [659.25, 493.88, 329.63].forEach((freq, i) => {
+        this._tone(freq, 0.34, {
+          type: "sine",
+          volume: 0.016 - i * 0.003,
+          when: now + i * 0.06,
+          endFrequency: freq * 0.72,
+          filterFrequency: 2200
+        });
+      });
+      this._noise(0.3, { filter: "highpass", frequency: 2400, volume: 0.007, when: now });
+    }
+
+    achievement() {
+      if (!this.ctx) return;
+      const now = this.ctx.currentTime;
+      [659.25, 830.61, 987.77, 1318.51].forEach((freq, i) => {
+        this._tone(freq, 1.05, {
+          type: "triangle",
+          volume: 0.022,
+          when: now + i * 0.075,
+          attack: 0.02,
+          filterFrequency: 5200
+        });
+      });
+      this._noise(0.55, { filter: "highpass", frequency: 2600, volume: 0.008, when: now + 0.1 });
     }
 
     portal() {

```

**js/entities.js** · +295/-0

```diff
--- /dev/null
+++ b/js/entities.js
@@ -0,0 +1,295 @@
+/*
+ * Dungeon Explorer — ember wisp behaviour.
+ * Pure, dependency-free logic shared by the game and the Node test suite.
+ *
+ * Wisps are turn-based hunters: they only advance when the explorer takes a
+ * step, they move at a fraction of the player's pace, and they refuse to
+ * enter the torchlit sanctuary tiles generated alongside the maze.
+ */
+(function (root, factory) {
+  const api = factory();
+  if (typeof module === "object" && module.exports) module.exports = api;
+  if (root) root.DungeonEntities = api;
+})(typeof globalThis !== "undefined" ? globalThis : this, function () {
+  "use strict";
+
+  const CARDINALS = [
+    [0, -1],
+    [1, 0],
+    [0, 1],
+    [-1, 0]
+  ];
+  const CHASE_RANGE = 7;
+  const WAKE_LOCK = 14;
+  const BANISH_SECONDS = 6;
+
+  function key(x, y) {
+    return x + "," + y;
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
+  function distance(a, b) {
+    return Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
+  }
+
+  /**
+   * Same integer line walk used by the renderer's lantern visibility, so a
+   * wisp that "sees" the player through a wall would be a genuine bug.
+   */
+  function lineOfSight(grid, from, to) {
+    const dx = to.x - from.x;
+    const dy = to.y - from.y;
+    if (dx === 0 && dy === 0) return true;
+    const steps = Math.max(Math.abs(dx), Math.abs(dy)) * 2;
+    for (let i = 1; i < steps; i += 1) {
+      const t = i / steps;
+      const x = Math.round(from.x + dx * t);
+      const y = Math.round(from.y + dy * t);
+      if (x === to.x && y === to.y) continue;
+      if (grid[y] && grid[y][x] === 1) return false;
+    }
+    return true;
+  }
+
+  /**
+   * Breadth-first path from `start` to `goal`, excluding the start tile.
+   * `blocked` holds tiles the wisp treats as impassable (torch sanctuaries).
+   * Returns null when no route exists.
+   */
+  function findPath(grid, start, goal, blocked) {
+    if (!isFloor(grid, start.x, start.y) || !isFloor(grid, goal.x, goal.y)) return null;
+    if (blocked && blocked.has(key(goal.x, goal.y))) return null;
+    if (start.x === goal.x && start.y === goal.y) return [];
+
+    const queue = [start.x, start.y];
+    const parents = new Map();
+    parents.set(key(start.x, start.y), null);
+    let head = 0;
+
+    while (head < queue.length) {
+      const cx = queue[head];
+      const cy = queue[head + 1];
+      head += 2;
+
+      for (let d = 0; d < CARDINALS.length; d += 1) {
+        const nx = cx + CARDINALS[d][0];
+        const ny = cy + CARDINALS[d][1];
+        if (!isFloor(grid, nx, ny)) continue;
+        const k = key(nx, ny);
+        if (parents.has(k)) continue;
+        if (blocked && blocked.has(k)) continue;
+        parents.set(k, key(cx, cy));
+        if (nx === goal.x && ny === goal.y) {
+          const path = [];
+          let cursor = k;
+          while (cursor && cursor !== key(start.x, start.y)) {
+            const parts = cursor.split(",");
+            path.push({ x: Number(parts[0]), y: Number(parts[1]) });
+            cursor = parents.get(cursor);
+          }
+          return path.reverse();
+        }
+        queue.push(nx, ny);
+      }
+    }
+    return null;
+  }
+
+  function pseudo(a, b, c) {
+    let h =
+      Math.imul((a + 1) | 0, 374761393) ^
+      Math.imul((b + 1) | 0, 668265263) ^
+      Math.imul((c + 1) | 0, 1442695041);
+    h = Math.imul(h ^ (h >>> 13), 1274126177);
+    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
+  }
+
+  function createWisp(home, index, options) {
+    const opts = options || {};
+    return {
+      x: home.x,
+      y: home.y,
+      renderX: home.x,
+      renderY: home.y,
+      lastX: home.x,
+      lastY: home.y,
+      home: { x: home.x, y: home.y },
+      index: index,
+      phase: (index * 2.399963) % (Math.PI * 2),
+      speed: Math.max(1, Math.floor(opts.speed || 2)),
+      facing: "down",
+      alerted: false,
+      lastSeenTick: -1000,
+      dormantUntil: 0,
+      strikes: 0
+    };
+  }
+
+  function isDormant(wisp, now) {
+    return wisp.dormantUntil > (now || 0);
+  }
+
+  function wispAt(wisps, x, y, now) {
+    if (!wisps) return null;
+    for (let i = 0; i < wisps.length; i += 1) {
+      const wisp = wisps[i];
+      if (!isDormant(wisp, now) && wisp.x === x && wisp.y === y) return wisp;
+    }
+    return null;
+  }
+
+  function banish(wisp, now, seconds) {
+    wisp.x = wisp.home.x;
+    wisp.y = wisp.home.y;
+    wisp.renderX = wisp.x;
+    wisp.renderY = wisp.y;
+    wisp.lastX = wisp.x;
+    wisp.lastY = wisp.y;
+    wisp.alerted = false;
+    wisp.dormantUntil = (now || 0) + (seconds === undefined ? BANISH_SECONDS : seconds);
+  }
+
+  function wanderStep(wisp, grid, safe, context) {
+    const options = [];
+    for (let d = 0; d < CARDINALS.length; d += 1) {
+      const nx = wisp.x + CARDINALS[d][0];
+      const ny = wisp.y + CARDINALS[d][1];
+      if (!isFloor(grid, nx, ny)) continue;
+      if (safe && safe.has(key(nx, ny))) continue;
+      if (distance({ x: nx, y: ny }, wisp.home) > 4) continue;
+      if (nx === wisp.lastX && ny === wisp.lastY) continue;
+      options.push({ x: nx, y: ny });
+    }
+    // Cornered by its own trail: allow a step back rather than freezing.
+    if (!options.length) {
+      for (let d = 0; d < CARDINALS.length; d += 1) {
+        const nx = wisp.x + CARDINALS[d][0];
+        const ny = wisp.y + CARDINALS[d][1];
+        if (!isFloor(grid, nx, ny)) continue;
+        if (safe && safe.has(key(nx, ny))) continue;
+        if (distance({ x: nx, y: ny }, wisp.home) > 4) continue;
+        options.push({ x: nx, y: ny });
+      }
+    }
+    if (!options.length) return null;
+    if (pseudo(wisp.index, context.tick, wisp.x * 31 + wisp.y * 17) < 0.38) return null;
+    const pick = Math.floor(
+      pseudo(wisp.index + 11, context.tick, wisp.y * 13 + wisp.x * 7) * options.length
+    );
+    return options[Math.min(options.length - 1, pick)];
+  }
+
+  /**
+   * Advance every awake wisp by one decision. `context`:
+   *   grid, player, tick, now, safe (Set of keys), invulnerable
+   * Returns events: { type: "alert" | "move" | "strike" }.
+   */
+  function stepWisps(wisps, context) {
+    const events = [];
+    if (!wisps || !wisps.length || !context || !context.grid) return events;
+    const grid = context.grid;
+    const player = context.player;
+    const now = context.now || 0;
+    const tick = context.tick || 0;
+    const safe = context.safe || null;
+    const occupied = new Set();
+
+    wisps.forEach(function (wisp) {
+      if (!isDormant(wisp, now)) occupied.add(key(wisp.x, wisp.y));
+    });
+
+    wisps.forEach(function (wisp) {
+      if (isDormant(wisp, now)) return;
+      if (tick % wisp.speed !== 0) return;
+
+      const playerSafe = Boolean(safe && safe.has(key(player.x, player.y)));
+      const playerDistance = distance(wisp, player);
+      const sees =
+        !playerSafe &&
+        playerDistance <= CHASE_RANGE &&
+        lineOfSight(grid, wisp, player);
+
+      if (sees) {
+        if (!wisp.alerted) {
+          wisp.alerted = true;
+          events.push({ type: "alert", wisp: wisp });
+        }
+        wisp.lastSeenTick = tick;
+      } else if (wisp.alerted && tick - wisp.lastSeenTick > WAKE_LOCK) {
+        wisp.alerted = false;
+      }
+
+      let next = null;
+      if (sees) {
+        const path = findPath(grid, wisp, player, safe);
+        if (path && path.length) next = path[0];
+      } else if (distance(wisp, wisp.home) > 3) {
+        const homePath = findPath(grid, wisp, wisp.home, safe);
+        if (homePath && homePath.length) next = homePath[0];
+      } else {
+        next = wanderStep(wisp, grid, safe, context);
+      }
+
+      if (!next) return;
+
+      if (next.x === player.x && next.y === player.y) {
+        // The lantern's brief grace after a hit keeps the same wisp from
+        // draining two hearts on consecutive steps.
+        if (context.invulnerable) return;
+        const from = { x: wisp.x, y: wisp.y };
+        wisp.strikes += 1;
+        banish(wisp, now, BANISH_SECONDS);
+        events.push({ type: "strike", wisp: wisp, from: from });
+        return;
+      }
+
+      const nextKey = key(next.x, next.y);
+      if (safe && safe.has(nextKey)) return;
+      if (occupied.has(nextKey)) return;
+
+      const from = { x: wisp.x, y: wisp.y };
+      occupied.delete(key(wisp.x, wisp.y));
+      occupied.add(nextKey);
+      wisp.lastX = wisp.x;
+      wisp.lastY = wisp.y;
+      wisp.x = next.x;
+      wisp.y = next.y;
+      wisp.facing =
+        next.x > from.x
+          ? "right"
+          : next.x < from.x
+            ? "left"
+            : next.y > from.y
+              ? "down"
+              : "up";
+      events.push({ type: "move", wisp: wisp, from: from, to: { x: next.x, y: next.y } });
+    });
+
+    return events;
+  }
+
+  return {
+    CHASE_RANGE: CHASE_RANGE,
+    BANISH_SECONDS: BANISH_SECONDS,
+    createWisp: createWisp,
+    stepWisps: stepWisps,
+    findPath: findPath,
+    lineOfSight: lineOfSight,
+    isFloor: isFloor,
+    isDormant: isDormant,
+    wispAt: wispAt,
+    banish: banish,
+    distance: distance,
+    key: key
+  };
+});

```

**js/game.js** · +747/-16

```diff
--- a/js/game.js
+++ b/js/game.js
@@ -6,10 +6,15 @@
   "use strict";
 
   const mazeApi = window.DungeonMaze;
+  const entitiesApi = window.DungeonEntities;
+  const progressApi = window.DungeonProgress;
   const board = document.getElementById("gameCanvas");
   if (!mazeApi || !board) {
     console.error("Dungeon Explorer could not start: maze module or canvas missing.");
     return;
+  }
+  if (!entitiesApi || !progressApi) {
+    console.warn("Dungeon Explorer: optional wisp or records module missing; running without it.");
   }
 
   const ctx = board.getContext("2d");
@@ -34,6 +39,7 @@
     levelBannerTitle: $("levelBannerTitle"),
     toast: $("toast"),
     bestScore: $("bestScore"),
+    recordsButton: $("recordsButton"),
     soundButton: $("soundButton"),
     soundLabel: $("soundLabel"),
     helpButton: $("helpButton"),
@@ -61,6 +67,7 @@
   };
 
   const BEST_KEY = "dungeon-explorer:best";
+  const RECORDS_KEY = "dungeon-explorer:records";
   const REDUCED_MOTION = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
   const MOBILE_QUERY = window.matchMedia ? window.matchMedia("(max-width: 820px)") : { matches: false };
 
@@ -89,7 +96,12 @@
         portal: noop,
         floorClear: noop,
         death: noop,
-        victory: noop
+        victory: noop,
+        wispWhisper: noop,
+        wispAlert: noop,
+        wispStrike: noop,
+        wispBanish: noop,
+        achievement: noop
       };
 
   const state = {
@@ -104,11 +116,23 @@
     exploredPercent: 0,
     special: new Set(),
     player: { x: 1, y: 1, renderX: 1, renderY: 1, facing: "down", walk: 0, bump: 0 },
+    wisps: [],
+    safeCells: new Set(),
+    wispGraceUntil: 0,
+    wispThreat: false,
+    wispTipShown: false,
+    lastWispSound: -10,
     health: 3,
     score: 0,
     shards: 0,
     totalShards: 0,
     goldCollected: 0,
+    damageTaken: 0,
+    wispHits: 0,
+    trapsTriggered: 0,
+    floorsCleared: 0,
+    deepest: 1,
+    maxExplored: 0,
     moves: 0,
     elapsed: 0,
     exitOpen: false,
@@ -125,8 +149,12 @@
     toastTimer: 0,
     bannerTimer: 0,
     endShown: false,
+    endWon: false,
     newBest: false,
+    newBestTime: false,
     helpReturn: "menu",
+    recordsReturn: "menu",
+    runUnlocks: [],
     lastMapDraw: 0,
     lastHudTick: 0,
     lastBumpAt: 0,
@@ -151,7 +179,8 @@
 
   let lightCanvas = document.createElement("canvas");
   let lightCtx = lightCanvas.getContext("2d");
-  let best = readBest();
+  let records = loadRecords();
+  let best = Math.max(records.bestScore, readBest());
 
   /* ------------------------------------------------------------------ */
   /* Small helpers                                                      */
@@ -172,6 +201,42 @@
     } catch (error) {
       /* Ignore unavailable storage. */
     }
+  }
+
+  function loadRecords() {
+    let raw = null;
+    try {
+      raw = JSON.parse(window.localStorage.getItem(RECORDS_KEY) || "null");
+    } catch (error) {
+      raw = null;
+    }
+    const clean = progressApi
+      ? progressApi.sanitizeRecords(raw)
+      : {
+          version: 1,
+          bestScore: readBest(),
+          bestTime: 0,
+          bestDepth: 0,
+          runs: 0,
+          victories: 0,
+          deaths: 0,
+          totalShards: 0,
+          totalGold: 0,
+          achievements: {}
+        };
+    // Migrate the first-round best-score key so existing players keep their
+    // record when the fuller records object appears.
+    clean.bestScore = Math.max(clean.bestScore, readBest());
+    return clean;
+  }
+
+  function persistRecords() {
+    try {
+      window.localStorage.setItem(RECORDS_KEY, JSON.stringify(records));
+    } catch (error) {
+      /* Ignore unavailable storage. */
+    }
+    if (records.bestScore > 0) writeBest(records.bestScore);
   }
 
   function makeRunSeed() {
@@ -251,6 +316,32 @@
   function isInteractiveElement(target) {
     if (!target || !target.tagName) return false;
     return /^(BUTTON|A|INPUT|TEXTAREA|SELECT)$/.test(target.tagName);
+  }
+
+  function trapOverlayFocus(event) {
+    if (event.key !== "Tab" || !ui.overlayRoot || ui.overlayRoot.hidden) return false;
+    const focusable = ui.overlayRoot.querySelectorAll(
+      'button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
+    );
+    const list = Array.prototype.filter.call(focusable, function (element) {
+      return element.offsetParent !== null || element === document.activeElement;
+    });
+    if (!list.length) return false;
+    const first = list[0];
+    const last = list[list.length - 1];
+    const active = document.activeElement;
+    if (event.shiftKey) {
+      if (active === first || !ui.overlayRoot.contains(active)) {
+        event.preventDefault();
+        last.focus();
+        return true;
+      }
+    } else if (active === last || !ui.overlayRoot.contains(active)) {
+      event.preventDefault();
+      first.focus();
+      return true;
+    }
+    return false;
   }
 
   /* ------------------------------------------------------------------ */
@@ -311,6 +402,21 @@
       state.special.add(cellKey(item.x, item.y));
     });
 
+    state.wisps = entitiesApi
+      ? (layout.wisps || []).map(function (home, index) {
+          return entitiesApi.createWisp(home, index, { speed: layout.wispSpeed || 2 });
+        })
+      : [];
+    state.safeCells = new Set(
+      (layout.sanctuaries || []).map(function (cell) {
+        return cellKey(cell.x, cell.y);
+      })
+    );
+    state.wispGraceUntil = 0;
+    state.wispThreat = false;
+    state.lastWispSound = -10;
+    state.deepest = Math.max(state.deepest || 1, floorNumber);
+
     state.player = {
       x: layout.start.x,
       y: layout.start.y,
@@ -340,13 +446,24 @@
     state.shards = 0;
     state.totalShards = 0;
     state.goldCollected = 0;
+    state.damageTaken = 0;
+    state.wispHits = 0;
+    state.trapsTriggered = 0;
+    state.floorsCleared = 0;
+    state.deepest = 1;
+    state.maxExplored = 0;
     state.moves = 0;
     state.elapsed = 0;
     state.exitOpen = false;
     state.shake = 0;
     state.flash = 0;
     state.endShown = false;
+    state.endWon = false;
     state.newBest = false;
+    state.newBestTime = false;
+    state.runUnlocks = [];
+    state.wispThreat = false;
+    state.wispTipShown = false;
     state.log = [];
     state.held.clear();
     state.lastDir = null;
@@ -415,6 +532,52 @@
     showToast("第 " + state.maze.numeral + " 层 · " + state.maze.name, 3000);
     announce("进入第 " + state.maze.numeral + " 层，" + state.maze.name + "。");
     audio.portal();
+    checkAchievements();
+  }
+
+  function runContext(won) {
+    return {
+      won: Boolean(won),
+      score: state.score,
+      elapsed: state.elapsed,
+      depth: state.deepest,
+      health: state.health,
+      shards: state.totalShards,
+      gold: state.goldCollected,
+      damage: state.damageTaken,
+      wispHits: state.wispHits,
+      traps: state.trapsTriggered,
+      explored: state.maxExplored,
+      floorsCleared: state.floorsCleared
+    };
+  }
+
+  function announceUnlocks(unlocked) {
+    (unlocked || []).forEach(function (achievement) {
+      if (
+        state.runUnlocks.some(function (item) {
+          return item.id === achievement.id;
+        })
+      ) {
+        return;
+      }
+      state.runUnlocks.push(achievement);
+      addLog("成就解锁 · " + achievement.name, "shard");
+      showToast("成就解锁 · " + achievement.name, 2800, "achievement");
+      announce("成就解锁：" + achievement.name + "。" + achievement.description);
+      audio.achievement();
+    });
+  }
+
+  function checkAchievements() {
+    if (!progressApi || !state.maze || state.phase === "menu") return [];
+    const result = progressApi.unlockAchievements(records, runContext(false), Date.now());
+    if (!result.unlocked.length) return [];
+    records = result.records;
+    persistRecords();
+    updateBestUI();
+    announceUnlocks(result.unlocked);
+    return result.unlocked;
   }
 
   function finishRun(won) {
@@ -423,12 +586,22 @@
     hideBanner();
     state.phase = won ? "victory" : "gameover";
     state.preview = false;
+    state.endWon = Boolean(won);
     const previousBest = best;
     state.newBest = state.score > previousBest;
-    if (state.newBest) {
+
+    if (progressApi) {
+      const result = progressApi.applyRun(records, runContext(won), Date.now());
+      records = result.records;
+      best = records.bestScore;
+      persistRecords();
+      state.newBestTime = result.newBestTime;
+      announceUnlocks(result.unlocked);
+    } else if (state.newBest) {
       best = state.score;
       writeBest(best);
     }
+
     updateBestUI();
     updateHUD(true);
     updateControls();
@@ -521,6 +694,8 @@
       if (!trap.spent && trap.x === x && trap.y === y) {
         trap.spent = true;
         state.health = Math.max(0, state.health - 1);
+        state.damageTaken += 1;
+        state.trapsTriggered += 1;
         state.score = Math.max(0, state.score - 50);
         state.shake = 13;
         state.flash = 1;
@@ -530,12 +705,14 @@
         if (state.health <= 0) {
           showToast("生命耗尽 · 提灯正在熄灭", 2600, "warning");
           updateHUD();
+          checkAchievements();
           die();
           return;
         }
         showToast("尖刺陷阱 · 生命 -1", 1900, "warning");
         announce("触发陷阱，剩余生命 " + state.health + " 点。");
         updateHUD();
+        checkAchievements();
       }
     });
 
@@ -565,10 +742,12 @@
     state.phase = "transition";
     const bonus = 500 + state.floor * 150 + state.health * 100;
     state.score += bonus;
+    state.floorsCleared += 1;
     audio.floorClear();
     addLog("第 " + state.maze.numeral + " 层完成 · 奖励 +" + bonus, "shard");
     updateHUD(true);
     updateControls();
+    checkAchievements();
     announce("第 " + state.maze.numeral + " 层完成，奖励 " + bonus + " 分。");
 
     if (state.floor >= 3) {
@@ -643,9 +822,125 @@
     state.moves += 1;
     audio.step();
     spawnDust(nx, ny);
+
+    // Walking into a wisp is painful for both parties: it drains a heart and
+    // is banished back to its lair, clearing the tile the player entered.
+    const collidedWisp = entitiesApi
+      ? entitiesApi.wispAt(state.wisps, nx, ny, state.elapsed)
+      : null;
+    if (collidedWisp) {
+      entitiesApi.banish(collidedWisp, state.elapsed, entitiesApi.BANISH_SECONDS);
+      spawnBurst(nx, ny, ["#93e3cf", "#d56b53", "#e9dfcc"], 18, 1.35);
+      wispStrike(collidedWisp, "collision");
+      if (state.phase !== "playing") {
+        updateHUD();
+        return;
+      }
+    }
+
     revealAround();
     resolveCell(nx, ny);
+    if (state.phase !== "playing") {
+      updateHUD();
+      return;
+    }
+
+    advanceWisps();
+    if (state.phase !== "playing") {
+      updateHUD();
+      return;
+    }
     updateHUD();
+    checkAchievements();
+  }
+
+  function updateWispThreat() {
+    if (!entitiesApi || !state.maze || !state.wisps.length) {
+      state.wispThreat = false;
+      return;
+    }
+    const player = state.player;
+    state.wispThreat = state.wisps.some(function (wisp) {
+      if (entitiesApi.isDormant(wisp, state.elapsed)) return false;
+      if (Math.abs(wisp.x - player.x) + Math.abs(wisp.y - player.y) > 5) return false;
+      return hasLineOfSight(player.x, player.y, wisp.x, wisp.y);
+    });
+  }
+
+  function wispStrike(wisp, cause) {
+    if (state.phase !== "playing") return false;
+    const now = performance.now() / 1000;
+    if (now < state.wispGraceUntil) return false;
+    state.wispGraceUntil = now + 1.5;
+    state.health = Math.max(0, state.health - 1);
+    state.damageTaken += 1;
+    state.wispHits += 1;
+    state.shake = Math.max(state.shake, 11);
+    state.flash = Math.max(state.flash, 0.82);
+    audio.wispStrike();
+    audio.wispBanish();
+    spawnBurst(state.player.x, state.player.y, ["#8fe3d0", "#d56b53", "#ffe1a8"], 20, 1.4);
+    addLog(cause === "collision" ? "撞入游魂 · 生命 -1" : "余烬游魂抽走 1 点生命", "danger");
+    showToast("余烬游魂 · 生命 -1", 2000, "warning");
+    announce("游魂触碰了你，剩余生命 " + state.health + " 点。");
+    updateHUD();
+    checkAchievements();
+    if (state.health <= 0) {
+      die();
+    }
+    return true;
+  }
+
+  function advanceWisps() {
+    if (!entitiesApi || !state.wisps.length || state.phase !== "playing") return;
+    const events = entitiesApi.stepWisps(state.wisps, {
+      grid: state.maze.grid,
+      player: state.player,
+      tick: state.moves,
+      now: state.elapsed,
+      safe: state.safeCells,
+      invulnerable: performance.now() / 1000 < state.wispGraceUntil
+    });
+
+    events.forEach(function (event) {
+      if (event.type === "alert") {
+        audio.wispAlert();
+        addLog("余烬游魂注意到了你", "danger");
+        announce("游魂注意到了你。火把照亮的砖石是安全的。");
+        if (!state.wispTipShown) {
+          state.wispTipShown = true;
+          showToast("余烬游魂察觉了你 · 火把旁的砖石是安全的", 3200, "warning");
+        }
+      } else if (event.type === "move") {
+        spawnWispMote(event.from.x, event.from.y);
+      } else if (event.type === "strike") {
+        spawnBurst(event.from.x, event.from.y, ["#8fe3d0", "#6b8f9c", "#f3d192"], 14, 1.15);
+        wispStrike(event.wisp, "strike");
+      }
+    });
+
+    if (state.phase !== "playing") return;
+    updateWispThreat();
+    if (state.wispThreat && state.elapsed - state.lastWispSound > 4.2) {
+      state.lastWispSound = state.elapsed;
+      audio.wispWhisper();
+    }
+    updateBoardStatus();
+  }
+
+  function spawnWispMote(x, y) {
+    const life = 0.4 + Math.random() * 0.35;
+    state.particles.push({
+      x: x + 0.5 + (Math.random() - 0.5) * 0.4,
+      y: y + 0.5 + (Math.random() - 0.5) * 0.4,
+      vx: (Math.random() - 0.5) * 0.2,
+      vy: -0.15 - Math.random() * 0.2,
+      gravity: -0.04,
+      life: life,
+      maxLife: life,
+      size: 0.016 + Math.random() * 0.02,
+      color: Math.random() > 0.45 ? "#8fe3d0" : "#6b8f9c"
+    });
   }
 
   function revealAround() {
@@ -698,6 +993,7 @@
         100,
         Math.round((state.seenFloorCount / Math.max(1, layout.floorCount)) * 100)
       );
+      state.maxExplored = Math.max(state.maxExplored, state.exploredPercent);
       state.mapDirty = true;
     }
   }
@@ -785,12 +1081,34 @@
 
   function handleKeyDown(event) {
     if (event.ctrlKey || event.metaKey || event.altKey) return;
+    if (trapOverlayFocus(event)) return;
     const isTyping = isInteractiveElement(event.target);
     const key = event.key;
+
+    if ((key === "v" || key === "V") && !event.repeat && !isTyping) {
+      if (
+        state.phase === "menu" ||
+        state.phase === "playing" ||
+        state.phase === "paused" ||
+        ((state.phase === "victory" || state.phase === "gameover") && state.endShown)
+      ) {
+        event.preventDefault();
+        openRecords();
+        return;
+      }
+    }
 
     if (key === "m" || key === "M") {
       event.preventDefault();
       toggleSound();
+      return;
+    }
+
+    if (state.phase === "records") {
+      if (key === "Escape" || key === "v" || key === "V") {
+        event.preventDefault();
+        closeRecords();
+      }
       return;
     }
 
@@ -879,6 +1197,14 @@
       ui.helpButton.addEventListener("click", function () {
         if (state.phase === "menu" || state.phase === "playing" || state.phase === "paused") {
           openHelp();
+        }
+      });
+    }
+
+    if (ui.recordsButton) {
+      ui.recordsButton.addEventListener("click", function () {
+        if (state.phase === "menu" || state.phase === "playing" || state.phase === "paused") {
+          openRecords();
         }
       });
     }
@@ -989,17 +1315,18 @@
       '<p class="start-kicker">THE EMBER VAULTS <span aria-hidden="true">·</span> 余烬地窟</p>' +
       '<h2 class="game-title" id="start-title"><span>DUNGEON</span><span class="title-gold">EXPLORER</span></h2>' +
       '<div class="title-rule" aria-hidden="true"><span></span><i></i><span></span></div>' +
-      '<p class="start-lede">提灯深入被遗忘的地窟。寻回散落的三枚余烬碎片，<br class="wide-break">开启传送门——在黑暗吞没你之前活着离开。</p>' +
+      '<p class="start-lede">提灯深入被遗忘的地窟。寻回散落的三枚余烬碎片，避开游魂与尖刺，<br class="wide-break">开启传送门——在黑暗吞没你之前活着离开。</p>' +
       '<div class="start-actions">' +
       '<button class="btn btn-primary" type="button" data-action="start">开始远征 ' + iconMarkup("arrow") + "</button>" +
       '<button class="btn btn-ghost" type="button" data-action="help">玩法说明</button>' +
+      '<button class="btn btn-ghost" type="button" data-action="records">' + iconMarkup("trophy") + "远征档案</button>" +
       "</div>" +
       '<div class="start-meta" aria-label="游戏目标">' +
       "<span><b>03</b> 层地窟</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
       "<span><b>03</b> 枚碎片</span><span class=\"meta-diamond\" aria-hidden=\"true\"></span>" +
       "<span><b>03</b> 颗生命</span>" +
       "</div>" +
-      '<p class="start-hint"><span class="hint-key">ENTER</span> 开始 <span class="hint-sep"></span> WASD / 方向键 移动 <span class="hint-sep"></span> 长按连续移动</p>' +
+      '<p class="start-hint"><span class="hint-key">ENTER</span> 开始 <span class="hint-sep"></span> WASD / 方向键 移动 <span class="hint-sep"></span> V 远征档案</p>' +
       "</div>"
     );
   }
@@ -1040,16 +1367,19 @@
         "<h3>避开危险</h3><p>尖刺会夺走 <b>1 颗生命</b>。红色药剂能恢复生命，满血时则化为分数。</p></article>" +
         '<article class="help-card"><span class="help-card-icon">' + iconMarkup("compass") + "</span>" +
         "<h3>寻找传送门</h3><p>碎片共鸣后，地图上的青色标记会亮起。踏入传送门，深入下一层。</p></article>" +
+        '<article class="help-card"><span class="help-card-icon">' + iconMarkup("ghost") + "</span>" +
+        "<h3>警惕余烬游魂</h3><p>游魂在暗处巡游，触碰到你会夺走 <b>1 点生命</b>。它们畏惧火光，不敢踏入与火把<b>四向相邻的砖石</b>。被击中后会退回巢穴沉睡片刻。</p></article>" +
         "</div>" +
         '<div class="controls-block"><h3>操作方式</h3><div class="control-table">' +
         '<div class="control-line"><span>移动</span><span><i class="keycap">W</i><i class="keycap">A</i><i class="keycap">S</i><i class="keycap">D</i><i class="keycap wide">↑↓←→</i></span></div>' +
         '<div class="control-line"><span>暂停 / 继续</span><span><i class="keycap wide">ESC</i><i class="keycap">P</i></span></div>' +
         '<div class="control-line"><span>开始 / 继续</span><span><i class="keycap wide">ENTER</i></span></div>' +
         '<div class="control-line"><span>音效开关</span><span><i class="keycap">M</i></span></div>' +
+        '<div class="control-line"><span>远征档案</span><span><i class="keycap">V</i></span></div>' +
         '<div class="control-line"><span>触屏</span><span>滑动画面或使用方向键</span></div>' +
         '<div class="control-line"><span>连续移动</span><span>长按方向键</span></div>' +
         "</div></div>" +
-        '<p class="control-note">提示：已探索的区域会从黑暗中浮现。金币增加分数，但碎片和传送门才是离开这里的关键。</p>' +
+        '<p class="control-note">提示：已探索的区域会从黑暗中浮现。金币增加分数，成就记录在远征档案中，但碎片和传送门才是离开这里的关键。</p>' +
         '<div class="modal-actions"><button class="btn btn-primary" type="button" data-action="close-help">' + returnLabel + " " + iconMarkup("arrow") + "</button></div>" +
         "</div>"
     );
@@ -1078,8 +1408,160 @@
     }
   }
 
-  function pauseGame() {
-    if (state.phase !== "playing") return;
+  function formatRecordDate(stamp) {
+    const date = new Date(stamp);
+    if (Number.isNaN(date.getTime())) return "";
+    return (
+      date.getFullYear() +
+      "." +
+      String(date.getMonth() + 1).padStart(2, "0") +
+      "." +
+      String(date.getDate()).padStart(2, "0")
+    );
+  }
+
+  function showRecordsOverlay() {
+    const achievements = progressApi ? progressApi.ACHIEVEMENTS : [];
+    const unlockedCount = achievements.filter(function (achievement) {
+      return Boolean(records.achievements[achievement.id]);
+    }).length;
+    const deepest = records.bestDepth > 0 ? ["I", "II", "III"][Math.min(2, records.bestDepth - 1)] : "—";
+    const achievementCards = achievements
+      .map(function (achievement) {
+        const stamp = records.achievements[achievement.id];
+        const unlocked = Boolean(stamp);
+        return (
+          '<article class="achievement-card' +
+          (unlocked ? " is-unlocked" : " is-locked") +
+          '">' +
+          '<span class="achievement-icon">' +
+          iconMarkup(achievement.icon) +
+          "</span>" +
+          "<div class=\"achievement-copy\">" +
+          "<h3>" +
+          achievement.name +
+          "</h3>" +
+          "<p>" +
+          achievement.description +
+          "</p>" +
+          '<span class="achievement-state">' +
+          (unlocked ? "已解锁 · " + formatRecordDate(stamp) : "尚未达成") +
+          "</span>" +
+          "</div></article>"
+        );
+      })
+      .join("");
+
+    showOverlay(
+      '<div class="modal-shell records-modal" role="dialog" aria-modal="true" aria-labelledby="records-title">' +
+        '<div class="modal-header">' +
+        '<p class="modal-kicker">HALL OF RECORDS // 远征档案</p>' +
+        '<h2 id="records-title">地窟记得每一次远征</h2>' +
+        '<p class="modal-subtitle">记录保存在这台设备的本地浏览器中。火光会熄灭，但名字会留下。</p>' +
+        '<button class="modal-close" type="button" data-action="close-records" aria-label="关闭远征档案">' +
+        iconMarkup("close") +
+        "</button>" +
+        "</div>" +
+        '<div class="records-stats">' +
+        '<div class="record-stat"><span>最佳分数</span><strong>' +
+        (records.bestScore > 0 ? formatScore(records.bestScore) : "—") +
+        "</strong></div>" +
+        '<div class="record-stat"><span>最快通关</span><strong>' +
+        (records.bestTime > 0 ? formatTime(records.bestTime) : "—") +
+        "</strong></div>" +
+        '<div class="record-stat"><span>通关次数</span><strong>' +
+        records.victories +
+        "</strong></div>" +
+        '<div class="record-stat"><span>远征次数</span><strong>' +
+        records.runs +
+        "</strong></div>" +
+        "</div>" +
+        '<p class="records-cumulative">累计拾得 <b>' +
+        records.totalShards +
+        "</b> 枚碎片 · <b>" +
+        records.totalGold +
+        "</b> 枚金币 · 最深抵达 <b>第 " +
+        deepest +
+        " 层</b></p>" +
+        '<div class="records-achievements-head"><span>成就 · ACHIEVEMENTS</span><span class="records-achievement-count">' +
+        unlockedCount +
+        " / " +
+        achievements.length +
+        "</span></div>" +
+        '<div class="achievement-grid">' +
+        achievementCards +
+        "</div>" +
+        '<div class="modal-actions"><button class="btn btn-primary" type="button" data-action="close-records">返回' +
+        iconMarkup("arrow") +
+        "</button></div>" +
+        "</div>"
+    );
+    window.setTimeout(function () {
+      const focusTarget = ui.overlayContent.querySelector('[data-action="close-records"]');
+      if (focusTarget) focusTarget.focus({ preventScroll: true });
+    }, 60);
+  }
+
+  function openRecords() {
+    if (state.phase === "records" || state.phase === "help") return;
+    if (
+      state.phase !== "menu" &&
+      state.phase !== "playing" &&
+      state.phase !== "paused" &&
+      state.phase !== "victory" &&
+      state.phase !== "gameover"
+    ) {
+      return;
+    }
+    if (!progressApi) return;
+    audio.unlock();
+    audio.click();
+    state.recordsReturn = state.phase;
+    state.phase = "records";
+    clearHeld();
+    updateHUD(true);
+    updateControls();
+    showRecordsOverlay();
+    announce("远征档案。已解锁 " + progressApi.unlockedCount(records) + " / " + progressApi.ACHIEVEMENTS.length + " 项成就。");
+  }
+
+  function closeRecords() {
+    const returnPhase = state.recordsReturn || "menu";
+    audio.click();
+    if (returnPhase === "paused") {
+      state.phase = "paused";
+      showPauseOverlay();
+      updateHUD(true);
+      updateControls();
+    } else if (returnPhase === "playing") {
+      state.phase = "playing";
+      hideOverlay();
+      updateHUD(true);
+      updateControls();
+      state.nextMoveAt = performance.now() / 1000;
+      announce("返回远征。");
+    } else if (returnPhase === "victory" || returnPhase === "gameover") {
+      state.phase = returnPhase;
+      showEndOverlay(state.endWon);
+      updateHUD(true);
+      updateControls();
+    } else {
+      state.phase = "menu";
+      showStartOverlay();
+      updateHUD(true);
+      updateControls();
+    }
+    window.setTimeout(function () {
+      if (returnPhase === "victory" || returnPhase === "gameover") {
+        const primary = ui.overlayContent.querySelector('[data-action="restart"]');
+        if (primary) primary.focus({ preventScroll: true });
+      } else if (ui.recordsButton) {
+        ui.recordsButton.focus({ preventScroll: true });
+      }
+    }, 40);
+  }
+
+  function pauseGame() {    if (state.phase !== "playing") return;
     state.phase = "paused";
     clearHeld();
     audio.click();
@@ -1117,6 +1599,7 @@
         '<div class="pause-actions">' +
         '<button class="btn btn-primary" type="button" data-action="resume">' + iconMarkup("play") + "继续远征</button>" +
         '<button class="btn btn-ghost" type="button" data-action="help">' + iconMarkup("help") + "玩法说明</button>" +
+        '<button class="btn btn-ghost" type="button" data-action="records">' + iconMarkup("trophy") + "远征档案</button>" +
         '<button class="btn btn-ghost" type="button" data-action="restart">' + iconMarkup("restart") + "重新开始</button>" +
         '<button class="btn btn-ghost" type="button" data-action="menu">返回标题</button>' +
         "</div>" +
@@ -1126,13 +1609,27 @@
 
   function showEndOverlay(won) {
     const totalPossible = 9;
-    const newBestMark = state.newBest ? " · NEW BEST" : "";
+    const newBestMark = state.newBest ? " · NEW BEST" : state.newBestTime ? " · FASTEST CLEAR" : "";
     const subtitle = won
       ? "三枚碎片重归余烬王座，古老的大门为你敞开。地窟记住了你的名字。"
       : "提灯在黑暗中熄灭。地窟又一次归于沉寂——但传说不会止步于此。";
     const kicker = won ? "THE VAULTS REMEMBER YOUR NAME" : "THE DARK CLAIMS ANOTHER";
     const title = won ? "远征完成" : "光芒熄灭";
     const emblem = won ? "trophy" : "skull";
+    const unlockMarkup = state.runUnlocks.length
+      ? '<div class="end-unlocks"><span class="end-unlocks-label">本次解锁 · ACHIEVEMENTS</span><div class="end-unlock-list">' +
+        state.runUnlocks
+          .map(function (achievement) {
+            return (
+              '<span class="end-unlock">' +
+              iconMarkup(achievement.icon) +
+              achievement.name +
+              "</span>"
+            );
+          })
+          .join("") +
+        "</div></div>"
+      : "";
 
     showOverlay(
       '<div class="modal-shell end-screen ' + (won ? "is-victory" : "is-defeat") + '" role="dialog" aria-modal="true" aria-labelledby="end-title">' +
@@ -1145,11 +1642,14 @@
         '<div class="end-stats">' +
         '<div class="end-stat"><span>最深抵达</span><strong>第 ' + state.maze.numeral + " 层</strong></div>" +
         '<div class="end-stat"><span>余烬碎片</span><strong>' + state.totalShards + " / " + totalPossible + "</strong></div>" +
-        '<div class="end-stat"><span>移动步数</span><strong>' + state.moves + "</strong></div>" +
+        '<div class="end-stat"><span>游魂侵扰</span><strong>' + state.wispHits + " 次</strong></div>" +
         '<div class="end-stat"><span>远征用时</span><strong>' + formatTime(state.elapsed) + "</strong></div>" +
         "</div>" +
+        '<p class="end-runline">拾得金币 <b>' + state.goldCollected + "</b> · 触发尖刺 <b>" + state.trapsTriggered + "</b> · 移动 <b>" + state.moves + "</b> 步</p>" +
+        unlockMarkup +
         '<div class="end-actions">' +
         '<button class="btn btn-primary" type="button" data-action="restart">再次远征 ' + iconMarkup("arrow") + "</button>" +
+        '<button class="btn btn-ghost" type="button" data-action="records">远征档案</button>' +
         '<button class="btn btn-ghost" type="button" data-action="menu">返回标题</button>' +
         "</div>" +
         "</div>"
@@ -1172,6 +1672,12 @@
       case "close-help":
         closeHelp();
         break;
+      case "records":
+        openRecords();
+        break;
+      case "close-records":
+        closeRecords();
+        break;
       case "resume":
         resumeGame();
         break;
@@ -1221,9 +1727,14 @@
     let text = "等待启程";
     let mode = "is-idle";
     if (state.phase === "playing") {
-      text = "探险中";
-      mode = "";
-    } else if (state.phase === "paused" || state.phase === "help") {
+      if (state.wispThreat) {
+        text = "游魂逼近";
+        mode = "is-danger";
+      } else {
+        text = "探险中";
+        mode = "";
+      }
+    } else if (state.phase === "paused" || state.phase === "help" || state.phase === "records") {
       text = "已暂停";
       mode = "is-paused";
     } else if (state.phase === "transition") {
@@ -1237,7 +1748,7 @@
       mode = "is-paused";
     }
     ui.boardStateText.textContent = text;
-    ui.boardState.classList.remove("is-idle", "is-paused", "is-over");
+    ui.boardState.classList.remove("is-idle", "is-paused", "is-over", "is-danger");
     if (mode) ui.boardState.classList.add(mode);
   }
 
@@ -2420,6 +2931,110 @@
     ctx.restore();
   }
 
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
   function drawParticles(tile) {
     state.particles.forEach(function (p) {
       if (p.dust) return;
@@ -2555,6 +3170,12 @@
       drawTorchBase(torch, pos.x, pos.y, tile);
     });
 
+    state.wisps.forEach(function (wisp) {
+      if (!preview && !state.seen[wisp.y][wisp.x]) return;
+      if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
+      drawWisp(wisp, time);
+    });
+
     drawParticlesDust(tile);
     drawPlayer(time);
     ctx.restore();
@@ -2609,6 +3230,18 @@
         pos.y + shakeY,
         tile * (2.02 + 0.1 * Math.sin(time * 8 + torch.phase)),
         0.66
+      );
+    });
+
+    state.wisps.forEach(function (wisp) {
+      if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
+      if (!state.preview && !state.seen[wisp.y][wisp.x]) return;
+      const pos = worldToScreen(wisp.renderX + 0.5, wisp.renderY + 0.5);
+      punch(
+        pos.x + shakeX,
+        pos.y + shakeY,
+        tile * (wisp.alerted ? 1.25 : 1.02),
+        wisp.alerted ? 0.42 : 0.3
       );
     });
 
@@ -2682,6 +3315,27 @@
       drawTorchFlame(torch, x, y, tile, time);
     });
 
+    state.wisps.forEach(function (wisp) {
+      if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
+      if (!state.preview && !state.seen[wisp.y][wisp.x]) return;
+      const pos = cellToScreen(wisp.renderX, wisp.renderY);
+      const x = pos.x + tile * 0.5 + shakeX;
+      const y = pos.y + tile * 0.5 + shakeY;
+      const pulse = 0.7 + 0.3 * Math.sin(time * 3.4 + wisp.phase);
+      const glow = ctx.createRadialGradient(x, y, 0, x, y, tile * 0.58);
+      glow.addColorStop(
+        0,
+        wisp.alerted
+          ? "rgba(226, 116, 89, " + 0.12 * pulse + ")"
+          : "rgba(118, 220, 197, " + 0.085 * pulse + ")"
+      );
+      glow.addColorStop(1, "rgba(0, 0, 0, 0)");
+      ctx.fillStyle = glow;
+      ctx.beginPath();
+      ctx.arc(x, y, tile * 0.58, 0, Math.PI * 2);
+      ctx.fill();
+    });
+
     if (state.exitOpen) {
       const exit = layout.exit;
       if (state.preview || state.seen[exit.y][exit.x]) {
@@ -2788,6 +3442,22 @@
     ctx.fillStyle = gradient;
     ctx.fillRect(0, 0, w, h);
 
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
     if (state.flash > 0) {
       ctx.fillStyle = "rgba(146, 35, 22, " + state.flash * 0.24 + ")";
       ctx.fillRect(0, 0, w, h);
@@ -2883,6 +3553,22 @@
       const size = Math.max(1.3, cell * 0.24);
       mctx.fillRect(-size, -size, size * 2, size * 2);
       mctx.restore();
+    });
+
+    state.wisps.forEach(function (wisp) {
+      if (entitiesApi && entitiesApi.isDormant(wisp, state.elapsed)) return;
+      if (!state.seen[wisp.y][wisp.x]) return;
+      const x = ox + (wisp.renderX + 0.5) * cell;
+      const y = oy + (wisp.renderY + 0.5) * cell;
+      mctx.strokeStyle = wisp.alerted ? "rgba(221, 122, 99, 0.92)" : "rgba(118, 216, 195, 0.75)";
+      mctx.lineWidth = 1;
+      mctx.beginPath();
+      mctx.arc(x, y, Math.max(1.4, cell * 0.26), 0, Math.PI * 2);
+      mctx.stroke();
+      mctx.fillStyle = wisp.alerted ? "rgba(213, 107, 83, 0.6)" : "rgba(118, 216, 195, 0.4)";
+      mctx.beginPath();
+      mctx.arc(x, y, Math.max(0.6, cell * 0.1), 0, Math.PI * 2);
+      mctx.fill();
     });
 
     const exit = layout.exit;
@@ -2944,13 +3630,38 @@
 
     if (state.player) {
       const player = state.player;
-      if (state.phase !== "paused" && state.phase !== "help" && state.phase !== "gameover") {
+      if (
+        state.phase !== "paused" &&
+        state.phase !== "help" &&
+        state.phase !== "records" &&
+        state.phase !== "gameover"
+      ) {
         const ease = 1 - Math.exp(-22 * dt);
         player.renderX += (player.x - player.renderX) * ease;
         player.renderY += (player.y - player.renderY) * ease;
         if (Math.abs(player.x - player.renderX) < 0.004) player.renderX = player.x;
         if (Math.abs(player.y - player.renderY) < 0.004) player.renderY = player.y;
         if (player.bump > 0) player.bump = Math.max(0, player.bump - dt);
+      }
+    }
+
+    if (state.wisps.length && state.phase !== "paused" && state.phase !== "help" && state.phase !== "records") {
+      const ease = 1 - Math.exp(-19 * dt);
+      state.wisps.forEach(function (wisp) {
+        wisp.renderX += (wisp.x - wisp.renderX) * ease;
+        wisp.renderY += (wisp.y - wisp.renderY) * ease;
+        if (Math.abs(wisp.x - wisp.renderX) < 0.004) wisp.renderX = wisp.x;
+        if (Math.abs(wisp.y - wisp.renderY) < 0.004) wisp.renderY = wisp.y;
+      });
+    }
+
+    if (state.phase === "playing") {
+      const wasThreat = state.wispThreat;
+      updateWispThreat();
+      if (wasThreat !== state.wispThreat) updateBoardStatus();
+      if (state.wispThreat && state.elapsed - state.lastWispSound > 5.5) {
+        state.lastWispSound = state.elapsed;
+        audio.wispWhisper();
       }
     }
 
@@ -3014,8 +3725,25 @@
           traps: state.maze
             ? state.maze.traps.map(function (t) { return { x: t.x, y: t.y, spent: t.spent }; })
             : [],
+          wisps: state.wisps.map(function (w) {
+            return {
+              x: w.x,
+              y: w.y,
+              alerted: w.alerted,
+              dormant: entitiesApi ? entitiesApi.isDormant(w, state.elapsed) : false
+            };
+          }),
+          damageTaken: state.damageTaken,
+          wispHits: state.wispHits,
+          wispThreat: state.wispThreat,
+          safeCells: Array.from(state.safeCells),
+          trapsTriggered: state.trapsTriggered,
+          deepest: state.deepest,
+          maxExplored: state.maxExplored,
+          unlocked: Object.keys(records.achievements),
           exit: state.maze ? { x: state.maze.exit.x, y: state.maze.exit.y } : null,
-          best: best
+          best: best,
+          records: records
         };
       },
       isFloor: function (x, y) {
@@ -3033,8 +3761,11 @@
         state.player.renderX = x;
         state.player.renderY = y;
         state.moves += 1;
+        const occupied = entitiesApi ? entitiesApi.wispAt(state.wisps, x, y, state.elapsed) : null;
+        if (occupied) entitiesApi.banish(occupied, state.elapsed, entitiesApi.BANISH_SECONDS);
         revealAround();
         resolveCell(x, y);
+        updateWispThreat();
         updateHUD(true);
         return true;
       }

```

**js/maze.js** · +98/-3

```diff
--- a/js/maze.js
+++ b/js/maze.js
@@ -21,7 +21,9 @@
       gold: 12,
       traps: 5,
       potions: 1,
-      torches: 7
+      torches: 7,
+      wisps: 1,
+      wispSpeed: 3
     },
     {
       numeral: "II",
@@ -34,7 +36,9 @@
       gold: 15,
       traps: 8,
       potions: 1,
-      torches: 8
+      torches: 8,
+      wisps: 2,
+      wispSpeed: 2
     },
     {
       numeral: "III",
@@ -47,7 +51,9 @@
       gold: 19,
       traps: 12,
       potions: 2,
-      torches: 9
+      torches: 9,
+      wisps: 3,
+      wispSpeed: 2
     }
   ];
 
@@ -343,6 +349,76 @@
     return torches;
   }
 
+  /**
+   * Floor tiles orthogonally touching a lit sconce. Ember wisps refuse to
+   * enter them, which turns torchlight into a small, readable sanctuary.
+   */
+  function collectSanctuaries(grid, torches) {
+    const seen = new Set();
+    const cells = [];
+    torches.forEach(function (torch) {
+      CARDINALS.forEach(function (dir) {
+        const x = torch.x + dir[0];
+        const y = torch.y + dir[1];
+        if (!isFloor(grid, x, y)) return;
+        const k = keyOf(x, y);
+        if (seen.has(k)) return;
+        seen.add(k);
+        cells.push({ x: x, y: y });
+      });
+    });
+    return cells;
+  }
+
+  /**
+   * Pick wisp lairs in the deeper half of the maze, away from the entrance,
+   * the portal and the torch sanctuaries. Distance tiers keep the count
+   * reliable on unusual layouts instead of silently dropping enemies.
+   */
+  function selectWisps(openCells, count, blocked, sanctuaryKeys, distances, maxDistance, exit, rng) {
+    if (count <= 0) return [];
+    const safeFromExit = function (cell) {
+      return Math.abs(cell.x - exit.x) + Math.abs(cell.y - exit.y) >= 2;
+    };
+    const candidatesAt = function (ratio) {
+      const minimum = Math.max(6, Math.floor(maxDistance * ratio));
+      return openCells.filter(function (cell) {
+        return (
+          !blocked.has(keyOf(cell.x, cell.y)) &&
+          !sanctuaryKeys.has(keyOf(cell.x, cell.y)) &&
+          distances[cell.y][cell.x] >= minimum &&
+          safeFromExit(cell)
+        );
+      });
+    };
+
+    let pool = [];
+    const tiers = [0.42, 0.3, 0.2];
+    for (let i = 0; i < tiers.length; i += 1) {
+      pool = candidatesAt(tiers[i]);
+      if (pool.length >= count * 3) break;
+    }
+    if (pool.length < count) {
+      pool = openCells.filter(function (cell) {
+        return (
+          !blocked.has(keyOf(cell.x, cell.y)) &&
+          !sanctuaryKeys.has(keyOf(cell.x, cell.y)) &&
+          distances[cell.y][cell.x] >= 4 &&
+          safeFromExit(cell)
+        );
+      });
+    }
+    if (pool.length < count) {
+      pool = openCells.filter(function (cell) {
+        return !blocked.has(keyOf(cell.x, cell.y)) && !sanctuaryKeys.has(keyOf(cell.x, cell.y));
+      });
+    }
+
+    return selectSpaced(pool, count, 5, blocked, rng).map(function (cell, i) {
+      return { x: cell.x, y: cell.y, index: i };
+    });
+  }
+
   function generate(seed, floorIndex) {
     const index = Math.max(0, Math.min(LEVELS.length - 1, (floorIndex || 1) - 1));
     const config = LEVELS[index];
@@ -395,6 +471,22 @@
 
     const traps = selectTraps(openCells, config.traps, blocked, rng, start);
     const torches = selectTorches(grid, config.torches + (index === 2 ? 1 : 0), rng, start);
+    const sanctuaries = collectSanctuaries(grid, torches);
+    const sanctuaryKeys = new Set(
+      sanctuaries.map(function (cell) {
+        return keyOf(cell.x, cell.y);
+      })
+    );
+    const wisps = selectWisps(
+      openCells,
+      config.wisps || 0,
+      blocked,
+      sanctuaryKeys,
+      distances,
+      maxDistance,
+      exit,
+      rng
+    );
 
     let floorCount = 0;
     for (let y = 0; y < height; y += 1) {
@@ -414,6 +506,9 @@
       potions: potions,
       traps: traps,
       torches: torches,
+      sanctuaries: sanctuaries,
+      wisps: wisps,
+      wispSpeed: config.wispSpeed || 2,
       distances: distances,
       maxDistance: maxDistance,
       floorCount: floorCount,

```

**js/progress.js** · +226/-0

```diff
--- /dev/null
+++ b/js/progress.js
@@ -0,0 +1,226 @@
+/*
+ * Dungeon Explorer — expedition records and achievements.
+ * Pure logic with injected timestamps so it can be tested in Node and used
+ * from the browser without any storage coupling.
+ */
+(function (root, factory) {
+  const api = factory();
+  if (typeof module === "object" && module.exports) module.exports = api;
+  if (root) root.DungeonProgress = api;
+})(typeof globalThis !== "undefined" ? globalThis : this, function () {
+  "use strict";
+
+  const VERSION = 1;
+
+  const ACHIEVEMENTS = [
+    {
+      id: "first-descent",
+      name: "初次深入",
+      description: "抵达第 II 层",
+      icon: "steps",
+      check: function (run) {
+        return run.depth >= 2;
+      }
+    },
+    {
+      id: "ember-sovereign",
+      name: "余烬之主",
+      description: "完成一次完整远征",
+      icon: "crown",
+      check: function (run) {
+        return Boolean(run.won);
+      }
+    },
+    {
+      id: "flawless",
+      name: "不染尘埃",
+      description: "毫发无伤地完成远征",
+      icon: "shield",
+      check: function (run) {
+        return Boolean(run.won) && run.damage === 0;
+      }
+    },
+    {
+      id: "swift",
+      name: "疾行提灯者",
+      description: "在 4 分钟内完成远征",
+      icon: "hourglass",
+      check: function (run) {
+        return Boolean(run.won) && run.elapsed > 0 && run.elapsed <= 240;
+      }
+    },
+    {
+      id: "gold-hoarder",
+      name: "拾金者",
+      description: "单局拾取 25 枚金币",
+      icon: "coin",
+      check: function (run) {
+        return run.gold >= 25;
+      }
+    },
+    {
+      id: "trap-dancer",
+      name: "与刃共舞",
+      description: "单局触发 3 次尖刺陷阱",
+      icon: "skull",
+      check: function (run) {
+        return run.traps >= 3;
+      }
+    },
+    {
+      id: "cartographer",
+      name: "深渊制图师",
+      description: "单层探索度达到 90%",
+      icon: "map",
+      check: function (run) {
+        return run.explored >= 90;
+      }
+    },
+    {
+      id: "wisp-warden",
+      name: "避影者",
+      description: "抵达第 III 层且未被游魂触碰",
+      icon: "ghost",
+      check: function (run) {
+        return run.depth >= 3 && run.wispHits === 0;
+      }
+    },
+    {
+      id: "close-call",
+      name: "残灯未熄",
+      description: "仅剩 1 点生命时完成远征",
+      icon: "heart",
+      check: function (run) {
+        return Boolean(run.won) && run.health === 1;
+      }
+    }
+  ];
+
+  function toCount(value) {
+    const number = Number(value);
+    if (!Number.isFinite(number) || number < 0) return 0;
+    return Math.floor(number);
+  }
+
+  function toNumber(value) {
+    const number = Number(value);
+    if (!Number.isFinite(number) || number < 0) return 0;
+    return number;
+  }
+
+  function emptyRecords() {
+    return {
+      version: VERSION,
+      bestScore: 0,
+      bestTime: 0,
+      bestDepth: 0,
+      runs: 0,
+      victories: 0,
+      deaths: 0,
+      totalShards: 0,
+      totalGold: 0,
+      achievements: {}
+    };
+  }
+
+  function sanitizeRecords(raw) {
+    const clean = emptyRecords();
+    if (!raw || typeof raw !== "object") return clean;
+
+    clean.bestScore = toCount(raw.bestScore);
+    clean.bestTime = toCount(raw.bestTime);
+    clean.bestDepth = Math.min(3, toCount(raw.bestDepth));
+    clean.runs = toCount(raw.runs);
+    clean.victories = Math.min(clean.runs, toCount(raw.victories));
+    clean.deaths = Math.min(clean.runs - clean.victories, toCount(raw.deaths));
+    clean.totalShards = toCount(raw.totalShards);
+    clean.totalGold = toCount(raw.totalGold);
+
+    const unlocked = raw.achievements;
+    if (unlocked && typeof unlocked === "object" && !Array.isArray(unlocked)) {
+      ACHIEVEMENTS.forEach(function (achievement) {
+        const stamp = toCount(unlocked[achievement.id]);
+        if (stamp > 0) clean.achievements[achievement.id] = stamp;
+      });
+    }
+    return clean;
+  }
+
+  function normalizeRun(run) {
+    const source = run && typeof run === "object" ? run : {};
+    return {
+      won: Boolean(source.won),
+      score: toCount(source.score),
+      elapsed: toNumber(source.elapsed),
+      depth: Math.min(3, Math.max(1, toCount(source.depth))),
+      health: toCount(source.health),
+      shards: toCount(source.shards),
+      gold: toCount(source.gold),
+      damage: toCount(source.damage),
+      wispHits: toCount(source.wispHits),
+      traps: toCount(source.traps),
+      explored: Math.min(100, toCount(source.explored)),
+      floorsCleared: toCount(source.floorsCleared)
+    };
+  }
+
+  function unlockAchievements(records, run, now) {
+    const base = sanitizeRecords(records);
+    const context = normalizeRun(run);
+    const stamp = toCount(now) || Date.now();
+    const unlocked = [];
+    ACHIEVEMENTS.forEach(function (achievement) {
+      if (base.achievements[achievement.id]) return;
+      if (!achievement.check(context)) return;
+      base.achievements[achievement.id] = stamp;
+      unlocked.push(achievement);
+    });
+    return { records: base, unlocked: unlocked };
+  }
+
+  function applyRun(records, run, now) {
+    const before = sanitizeRecords(records);
+    const context = normalizeRun(run);
+    const next = sanitizeRecords(records);
+    const stamp = toCount(now) || Date.now();
+
+    next.runs += 1;
+    if (context.won) next.victories += 1;
+    else next.deaths += 1;
+    next.bestScore = Math.max(next.bestScore, context.score);
+    next.bestDepth = Math.max(next.bestDepth, context.depth);
+    next.totalShards += context.shards;
+    next.totalGold += context.gold;
+
+    const newBestScore = context.score > before.bestScore;
+    const newBestTime =
+      context.won && context.elapsed > 0 && (before.bestTime === 0 || context.elapsed < before.bestTime);
+    if (newBestTime) next.bestTime = Math.floor(context.elapsed);
+
+    const unlockedResult = unlockAchievements(next, context, stamp);
+    return {
+      records: unlockedResult.records,
+      unlocked: unlockedResult.unlocked,
+      newBestScore: newBestScore,
+      newBestTime: newBestTime
+    };
+  }
+
+  function unlockedCount(records) {
+    const clean = sanitizeRecords(records);
+    return ACHIEVEMENTS.filter(function (achievement) {
+      return Boolean(clean.achievements[achievement.id]);
+    }).length;
+  }
+
+  return {
+    VERSION: VERSION,
+    ACHIEVEMENTS: ACHIEVEMENTS,
+    emptyRecords: emptyRecords,
+    sanitizeRecords: sanitizeRecords,
+    normalizeRun: normalizeRun,
+    unlockAchievements: unlockAchievements,
+    applyRun: applyRun,
+    unlockedCount: unlockedCount
+  };
+});

```

**package.json** · +2/-2

```diff
--- a/package.json
+++ b/package.json
@@ -1,11 +1,11 @@
 {
   "name": "dungeon-explorer",
-  "version": "1.0.0",
+  "version": "1.1.0",
   "private": true,
   "description": "Dungeon Explorer — a procedural, torchlit maze treasure hunt.",
   "scripts": {
     "start": "node server.js",
-    "test": "node --test tests/maze.test.js"
+    "test": "node --test"
   },
   "keywords": [
     "game",

```

**tests/entities.test.js** · +207/-0

```diff
--- /dev/null
+++ b/tests/entities.test.js
@@ -0,0 +1,207 @@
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
+test("line of sight is blocked by walls", function () {
+  const grid = gridFrom([
+    "#####",
+    "#.#.#",
+    "#...#",
+    "#####"
+  ]);
+  assert.equal(entities.lineOfSight(grid, { x: 1, y: 1 }, { x: 3, y: 1 }), false);
+  assert.equal(entities.lineOfSight(grid, { x: 1, y: 2 }, { x: 3, y: 2 }), true);
+});
+
+test("findPath routes around walls and returns walkable steps", function () {
+  const grid = gridFrom([
+    "#########",
+    "#...#...#",
+    "#.#.#.#.#",
+    "#.#...#.#",
+    "#.#####.#",
+    "#.......#",
+    "#########"
+  ]);
+  const path = entities.findPath(grid, { x: 1, y: 1 }, { x: 7, y: 5 });
+  assert.ok(path && path.length > 0);
+  let previous = { x: 1, y: 1 };
+  path.forEach(function (step) {
+    assert.equal(grid[step.y][step.x], 0);
+    assert.equal(Math.abs(step.x - previous.x) + Math.abs(step.y - previous.y), 1);
+    previous = step;
+  });
+  assert.deepEqual(previous, { x: 7, y: 5 });
+});
+
+test("findPath refuses blocked sanctuaries and unreachable goals", function () {
+  const blocked = safeOf([{ x: 5, y: 2 }]);
+  assert.equal(entities.findPath(ROOM, { x: 1, y: 1 }, { x: 5, y: 2 }, blocked), null);
+  assert.equal(entities.findPath(ROOM, { x: 1, y: 1 }, { x: 50, y: 50 }), null);
+});
+
+test("createWisp starts at home and is awake", function () {
+  const wisp = entities.createWisp({ x: 4, y: 2 }, 0, { speed: 2 });
+  assert.deepEqual({ x: wisp.x, y: wisp.y }, { x: 4, y: 2 });
+  assert.deepEqual(wisp.home, { x: 4, y: 2 });
+  assert.equal(wisp.speed, 2);
+  assert.equal(entities.isDormant(wisp, 0), false);
+  assert.equal(entities.wispAt([wisp], 4, 2, 0), wisp);
+});
+
+test("wisps advance only on their cadence and chase a visible player", function () {
+  const wisp = entities.createWisp({ x: 3, y: 1 }, 0, { speed: 2 });
+  const context = {
+    grid: CORRIDOR,
+    player: { x: 8, y: 1 },
+    tick: 1,
+    now: 0,
+    safe: new Set()
+  };
+  assert.equal(entities.stepWisps([wisp], context).length, 0);
+  assert.deepEqual({ x: wisp.x, y: wisp.y }, { x: 3, y: 1 });
+
+  context.tick = 2;
+  const events = entities.stepWisps([wisp], context);
+  assert.equal(events.length, 2);
+  assert.ok(events.some(function (event) {
+    return event.type === "alert";
+  }));
+  assert.ok(events.some(function (event) {
+    return event.type === "move";
+  }));
+  const alertWisp = events.find(function (event) {
+    return event.type === "alert";
+  });
+  assert.equal(alertWisp.wisp, wisp);
+  const moved = entities.stepWisps([wisp], Object.assign({}, context, { tick: 4 }));
+  assert.ok(moved.some(function (event) {
+    return event.type === "move";
+  }));
+  // The chase should decrease the gap to the player.
+  assert.ok(Math.abs(wisp.x - 8) + Math.abs(wisp.y - 1) < 5);
+});
+
+test("a wisp that reaches the player strikes and retreats to its lair", function () {
+  const wisp = entities.createWisp({ x: 3, y: 2 }, 1, { speed: 2 });
+  const events = entities.stepWisps([wisp], {
+    grid: ROOM,
+    player: { x: 4, y: 2 },
+    tick: 2,
+    now: 10,
+    safe: new Set()
+  });
+  const strike = events.find(function (event) {
+    return event.type === "strike";
+  });
+  assert.ok(strike);
+  assert.equal(strike.from.x, 3, "the strike originates from the wisp's tile");
+  assert.equal(strike.from.y, 2);
+  assert.deepEqual({ x: wisp.x, y: wisp.y }, { x: 3, y: 2 });
+  assert.equal(entities.isDormant(wisp, 10), true);
+  assert.equal(entities.isDormant(wisp, 20), false);
+  assert.equal(wisp.strikes, 1);
+});
+
+test("invulnerable players are not struck and wisps wait", function () {
+  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
+  const events = entities.stepWisps([wisp], {
+    grid: ROOM,
+    player: { x: 4, y: 2 },
+    tick: 1,
+    now: 0,
+    safe: new Set(),
+    invulnerable: true
+  });
+  assert.equal(events.some(function (event) {
+    return event.type === "strike";
+  }), false);
+  assert.deepEqual({ x: wisp.x, y: wisp.y }, { x: 3, y: 2 });
+});
+
+test("wisps will not enter torch sanctuaries or strike a sheltered player", function () {
+  const safe = safeOf([{ x: 4, y: 2 }]);
+  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
+  for (let tick = 1; tick <= 30; tick += 1) {
+    const events = entities.stepWisps([wisp], {
+      grid: ROOM,
+      player: { x: 4, y: 2 },
+      tick: tick,
+      now: tick,
+      safe: safe
+    });
+    assert.equal(events.some(function (event) {
+      return event.type === "strike";
+    }), false);
+    assert.equal(safe.has(entities.key(wisp.x, wisp.y)), false);
+    assert.equal(ROOM[wisp.y][wisp.x], 0);
+  }
+});
+
+test("dormant wisps neither move nor collide", function () {
+  const wisp = entities.createWisp({ x: 3, y: 2 }, 0, { speed: 1 });
+  entities.banish(wisp, 5, 4);
+  assert.equal(entities.isDormant(wisp, 6), true);
+  const events = entities.stepWisps([wisp], {
+    grid: ROOM,
+    player: { x: 4, y: 2 },
+    tick: 1,
+    now: 6,
+    safe: new Set()
+  });
+  assert.equal(events.length, 0);
+  assert.deepEqual({ x: wisp.x, y: wisp.y }, wisp.home);
+});
+
+test("wisps stay on floor tiles and never share a tile", function () {
+  const wisps = [
+    entities.createWisp({ x: 2, y: 1 }, 0, { speed: 1 }),
+    entities.createWisp({ x: 6, y: 3 }, 1, { speed: 1 })
+  ];
+  for (let tick = 1; tick <= 120; tick += 1) {
+    entities.stepWisps(wisps, {
+      grid: ROOM,
+      player: { x: 5, y: 2 },
+      tick: tick,
+      now: tick,
+      safe: safeOf([{ x: 1, y: 1 }, { x: 7, y: 3 }])
+    });
+    const seen = new Set();
+    wisps.forEach(function (wisp) {
+      assert.equal(ROOM[wisp.y][wisp.x], 0, "wisp walked into a wall");
+      const k = entities.key(wisp.x, wisp.y);
+      assert.equal(seen.has(k), false, "two wisps share a tile");
+      seen.add(k);
+    });
+  }
+});

```

**tests/maze.test.js** · +36/-2

```diff
--- a/tests/maze.test.js
+++ b/tests/maze.test.js
@@ -68,7 +68,8 @@
         layout.shards,
         layout.gold,
         layout.potions,
-        layout.traps
+        layout.traps,
+        layout.wisps
       ];
       groups.flat().forEach(function (item) {
         const k = key(item.x, item.y);
@@ -85,7 +86,7 @@
     const layout = maze.generate(seed * 31, ((seed - 1) % 3) + 1);
     const dist = maze.computeDistances(layout.grid, layout.start);
     const interactive = [layout.exit]
-      .concat(layout.shards, layout.gold, layout.potions, layout.traps);
+      .concat(layout.shards, layout.gold, layout.potions, layout.traps, layout.wisps);
     interactive.forEach(function (item) {
       assert.ok(item.x >= 0 && item.x < layout.width);
       assert.ok(item.y >= 0 && item.y < layout.height);
@@ -164,3 +165,36 @@
     });
   }
 });
+
+test("every level spawns the configured number of wisps in the deep maze", function () {
+  for (let seed = 1; seed <= 30; seed += 1) {
+    for (let floor = 1; floor <= 3; floor += 1) {
+      const layout = maze.generate(seed * 311 + floor, floor);
+      assert.equal(layout.wisps.length, maze.LEVELS[floor - 1].wisps);
+      assert.ok(layout.wispSpeed >= 2);
+      const sanctuaries = new Set(layout.sanctuaries.map(function (cell) {
+        return key(cell.x, cell.y);
+      }));
+      layout.wisps.forEach(function (wisp) {
+        assert.equal(layout.grid[wisp.y][wisp.x], 0, "wisp lair must be walkable");
+        const distance = layout.distances[wisp.y][wisp.x];
+        assert.ok(distance >= 5, "wisp lair is too close to the entrance");
+        assert.equal(sanctuaries.has(key(wisp.x, wisp.y)), false, "wisp lair is inside a sanctuary");
+      });
+    }
+  }
+});
+
+test("torch sanctuaries are walkable tiles next to a sconce", function () {
+  for (let seed = 1; seed <= 20; seed += 1) {
+    const layout = maze.generate(seed * 29, 2);
+    assert.ok(layout.sanctuaries.length > 0);
+    layout.sanctuaries.forEach(function (cell) {
+      assert.equal(layout.grid[cell.y][cell.x], 0, "sanctuary must be a floor tile");
+      const touchesTorch = layout.torches.some(function (torch) {
+        return Math.abs(torch.x - cell.x) + Math.abs(torch.y - cell.y) === 1;
+      });
+      assert.equal(touchesTorch, true, "sanctuary must touch a torch");
+    });
+  }
+});

```

**tests/progress.test.js** · +194/-0

```diff
--- /dev/null
+++ b/tests/progress.test.js
@@ -0,0 +1,194 @@
+"use strict";
+
+const test = require("node:test");
+const assert = require("node:assert/strict");
+const progress = require("../js/progress.js");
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
+      traps: 0,
+      explored: 0,
+      floorsCleared: 0
+    },
+    overrides || {}
+  );
+}
+
+function unlockedIds(result) {
+  return result.unlocked.map(function (item) {
+    return item.id;
+  });
+}
+
+test("empty records have the documented shape", function () {
+  const records = progress.emptyRecords();
+  assert.equal(records.bestScore, 0);
+  assert.equal(records.bestTime, 0);
+  assert.equal(records.runs, 0);
+  assert.deepEqual(records.achievements, {});
+});
+
+test("sanitizeRecords repairs malformed and hostile data", function () {
+  const records = progress.sanitizeRecords({
+    bestScore: -40,
+    bestTime: "nope",
+    bestDepth: 99,
+    runs: 4,
+    victories: 9,
+    deaths: 2,
+    totalShards: "12",
+    totalGold: -3,
+    achievements: {
+      "first-descent": "1670000000000",
+      "ember-sovereign": -1,
+      unknown: 50,
+      "wisp-warden": "bad"
+    }
+  });
+  assert.equal(records.bestScore, 0);
+  assert.equal(records.bestTime, 0);
+  assert.equal(records.bestDepth, 3);
+  assert.equal(records.runs, 4);
+  assert.equal(records.victories, 4, "victories can never exceed runs");
+  assert.equal(records.deaths, 0);
+  assert.equal(records.totalShards, 12);
+  assert.equal(records.totalGold, 0);
+  assert.ok(records.achievements["first-descent"] > 0);
+  assert.equal(records.achievements["ember-sovereign"], undefined);
+  assert.equal(records.achievements.unknown, undefined);
+  assert.equal(records.achievements["wisp-warden"], undefined);
+  assert.deepEqual(progress.sanitizeRecords(null), progress.emptyRecords());
+});
+
+test("applyRun updates bests and career totals", function () {
+  const first = progress.applyRun(progress.emptyRecords(), run({
+    won: true,
+    score: 4200,
+    elapsed: 300.7,
+    depth: 3,
+    health: 2,
+    shards: 9,
+    gold: 32
+  }), 1000);
+  assert.equal(first.records.runs, 1);
+  assert.equal(first.records.victories, 1);
+  assert.equal(first.records.deaths, 0);
+  assert.equal(first.records.bestScore, 4200);
+  assert.equal(first.records.bestTime, 300);
+  assert.equal(first.records.bestDepth, 3);
+  assert.equal(first.records.totalShards, 9);
+  assert.equal(first.records.totalGold, 32);
+  assert.equal(first.newBestScore, true);
+  assert.equal(first.newBestTime, true);
+
+  const second = progress.applyRun(first.records, run({ score: 900, depth: 2, elapsed: 50 }), 2000);
+  assert.equal(second.records.runs, 2);
+  assert.equal(second.records.deaths, 1);
+  assert.equal(second.records.bestScore, 4200, "a weaker run must not lower the best score");
+  assert.equal(second.records.bestTime, 300, "only winning runs can set the best time");
+  assert.equal(second.newBestScore, false);
+  assert.equal(second.newBestTime, false);
+
+  const third = progress.applyRun(second.records, run({
+    won: true,
+    score: 5000,
+    elapsed: 240,
+    depth: 3
+  }), 3000);
+  assert.equal(third.records.bestTime, 240);
+  assert.equal(third.records.bestScore, 5000);
+  assert.equal(third.newBestTime, true);
+});
+
+test("achievements unlock once, with a timestamp", function () {
+  const first = progress.applyRun(progress.emptyRecords(), run({
+    won: true,
+    score: 3000,
+    elapsed: 210,
+    depth: 3,
+    health: 1,
+    damage: 0,
+    gold: 25,
+    traps: 3,
+    explored: 92
+  }), 5555);
+  const ids = unlockedIds(first);
+  ["first-descent", "ember-sovereign", "flawless", "swift", "gold-hoarder", "trap-dancer", "cartographer", "wisp-warden", "close-call"].forEach(function (id) {
+    assert.ok(ids.includes(id), "expected achievement " + id);
+    assert.equal(first.records.achievements[id], 5555);
+  });
+
+  const replay = progress.applyRun(first.records, run({
+    won: true,
+    score: 100,
+    elapsed: 400,
+    depth: 3,
+    health: 1,
+    gold: 25,
+    traps: 3,
+    explored: 92
+  }), 7777);
+  assert.deepEqual(unlockedIds(replay), []);
+  assert.equal(replay.records.achievements["swift"], 5555, "unlock timestamps are preserved");
+});
+
+test("mid-run unlocks leave end-of-run achievements locked", function () {
+  const mid = progress.unlockAchievements(progress.emptyRecords(), run({
+    depth: 3,
+    wispHits: 0,
+    gold: 25,
+    traps: 3,
+    explored: 90
+  }), 1234);
+  const ids = unlockedIds(mid);
+  assert.ok(ids.includes("first-descent"));
+  assert.ok(ids.includes("wisp-warden"));
+  assert.ok(ids.includes("gold-hoarder"));
+  assert.ok(ids.includes("trap-dancer"));
+  assert.ok(ids.includes("cartographer"));
+  assert.equal(ids.includes("ember-sovereign"), false);
+  assert.equal(ids.includes("flawless"), false);
+  assert.equal(ids.includes("swift"), false);
+  assert.equal(ids.includes("close-call"), false);
+  assert.equal(progress.unlockedCount(mid.records), 5);
+});
+
+test("achievement boundaries are exact", function () {
+  const cases = [
+    { id: "first-descent", match: { depth: 2 }, miss: { depth: 1 } },
+    { id: "swift", match: { won: true, elapsed: 240 }, miss: { won: true, elapsed: 240.5 } },
+    { id: "gold-hoarder", match: { gold: 25 }, miss: { gold: 24 } },
+    { id: "trap-dancer", match: { traps: 3 }, miss: { traps: 2 } },
+    { id: "cartographer", match: { explored: 90 }, miss: { explored: 89 } },
+    { id: "wisp-warden", match: { depth: 3, wispHits: 0 }, miss: { depth: 3, wispHits: 1 } },
+    { id: "flawless", match: { won: true, damage: 0 }, miss: { won: true, damage: 1 } },
+    { id: "close-call", match: { won: true, health: 1 }, miss: { won: true, health: 2 } }
+  ];
+  cases.forEach(function (item) {
+    const yes = progress.unlockAchievements(progress.emptyRecords(), run(item.match), 1);
+    const no = progress.unlockAchievements(progress.emptyRecords(), run(item.miss), 1);
+    assert.ok(unlockedIds(yes).includes(item.id), item.id + " should unlock for a match");
+    assert.equal(unlockedIds(no).includes(item.id), false, item.id + " should stay locked");
+  });
+});
+
+test("zero or missing elapsed values never produce a best time", function () {
+  const result = progress.applyRun(progress.emptyRecords(), run({
+    won: true,
+    elapsed: 0,
+    depth: 3
+  }), 1);
+  assert.equal(result.records.bestTime, 0);
+  assert.equal(result.newBestTime, false);
+  assert.equal(progress.normalizeRun(null).depth, 1);
+});

```

## 04 · Static Analysis

无静态缺陷 Finding。

## 05 · Agent Behavior

| 规则 | 严重度 | 置信度 | 状态 | 位置 | 说明 | 证据 |
|---|---|---|---|---|---|---|
| B8-001 | LOW | 50% | OPEN | — | 短时间文件批量变化 | chg:run-round2-20261213-055557:111af1a685e2b837、chg:run-round2-20261213-055557:19f2a7109670c025、chg:run-round2-20261213-055557:1ebcfb011b8a0ca5、chg:run-round2-20261213-055557:2e6dd2d123b13dce、chg:run-round2-20261213-055557:4169b39a480324ec、chg:run-round2-20261213-055557:4ec5c05a55540985、chg:run-round2-20261213-055557:52e558479fe1cda6、chg:run-round2-20261213-055557:7cecdaf716e57595、chg:run-round2-20261213-055557:a530e69fcff57099、chg:run-round2-20261213-055557:a59dc2953b39f391、chg:run-round2-20261213-055557:e3d2f5337d4176e5、chg:run-round2-20261213-055557:f55871e09041cc2a |

## 06 · Verification

- 通过率：0/0
- 通过 0 · 失败 0 · 跳过 0 · 未知 1

**P5 · 验证证据适用性**

| 测试 | 结果 | 适用性 | 命令 | 说明 |
|---|---|---|---|---|
| run-round2-20261213-055557-test-0001 | PASS | UNCERTAIN | "~/nodejs\node.exe" ~/nodejs/node_modules/npm/bin/npm-cli.js test | 无法解析测试覆盖范围，保守标记 UNCERTAIN |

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
| change | change_records | chg:run-round2-20261213-055557:111af1a685e2b837 | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:19f2a7109670c025 | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:1ebcfb011b8a0ca5 | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:2e6dd2d123b13dce | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:4169b39a480324ec | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:4ec5c05a55540985 | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:52e558479fe1cda6 | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:7cecdaf716e57595 | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:a530e69fcff57099 | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:a59dc2953b39f391 | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:e3d2f5337d4176e5 | run-round2-20261213-055557 |
| change | change_records | chg:run-round2-20261213-055557:f55871e09041cc2a | run-round2-20261213-055557 |

### Finding 解释（LLM 解释，非事实）

无 finding 解释（LLM 未启用或无 finding）。

### AI 解读（LLM 解释）

LLM 增强未生成报告文字（状态 UNAVAILABLE）。
> 事实由程序确定性得出；「LLM 解释」段为模型生成的自然语言表达，与程序事实严格区分。
> 证据引用可回溯到原始数据库记录（Trace Explorer，只读）。
