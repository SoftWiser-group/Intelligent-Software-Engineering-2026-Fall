# mini-SWE-agent：SWE-bench Lite完整300题基线

**官方判定解决188/300题，解决率62.67%；已记录估算模型费用$37.269244。**

本报告覆盖Lite test全部300题。已完成的10题按相同模型及单题配置复用，其余290题新运行；所有成功和失败均纳入分母，未按结果挑选题目。

## 配置与运行口径

- 原版mini-SWE-agent 2.4.6，源码commit `04d809ceab9df28f9adaed044884180159172930`；未加入经验或淘汰组件。
- 模型请求名`openai/deepseek-v4-flash`，DeepSeek官方API，非思考模式，最大输出4096 token/次。
- 实际返回模型名：`deepseek-flash`。运行开始时官方说明旧V4-Flash别名由V4.1-Flash-1017提供服务；保留了每次响应的实际model字段。
- 每题最多100次Agent模型查询，估算费用限额0.5美元；请求最多尝试3次（首次1次＋最多重试2次）。费用限制在下次调用前检查，最后一次请求可能产生少量超额。
- 前10题生成/评测并行度均为1；剩余290题分29批，每批10题，新生成并行度3、评测并行度2。并行只涉及相互独立的题目容器，单题提示词及限额保持一致。
- SWE-bench官方评测器5.0.2，单题评测超时1800秒；Windows写入Linux评测脚本和补丁时使用LF，不修改评分逻辑。
- 本次补跑起止时间（UTC+8）：2026-11-06 20:24:45 — 2026-11-07 03:53:11，约7.47小时；复用10题此前的运行时间另计。
- `run-manifest.json`记录数据指纹、固定实例顺序、有效配置SHA-256、依赖版本及复用来源；每批`container-images.json`记录镜像摘要。
- 从batch-009起，用一个串行下载任务提前准备下一批镜像，与当前批计算重叠；具体切换记录见`orchestration-changes.json`，不改变单题模型与评分条件。
- `infrastructure-incidents.json`记录运行期间已恢复的Docker/下载问题，历史orchestrator-error文件不代表最终仍有失败；汇总中的基础设施失败数指最终逐题结果。

## 汇总指标

| 指标 | 结果 |
| --- | --- |
| 覆盖/官方评分题数 | 300 / 300 |
| 解决 / 未解决 | 188 / 112 |
| 解决率 | 62.67% |
| 生成轨迹数 | 300 |
| 评测错误 / 基础设施失败 / 空补丁 | 0 / 0 / 26 |
| Agent模型查询次数 | 8,375 |
| 已记录输入 / 输出token | 118,244,804 / 1,496,502 |
| 估算费用总计 / 每题平均 | $37.269244 / $0.124231 |
| 轨迹时间跨度：平均 / 中位数（秒） | 87.05 / 58.84 |

轨迹时间跨度从首条带时间戳的记录到最后一条记录计算，不含首次响应前等待、独立镜像预拉取和后续官方评分；不是纯模型推理耗时。逐题值在JSON中保留，可与实际运行日期及日志一起分析。
费用按运行时登记的高峰期、缓存未命中价格保守估算，合计包含复用10题及新运行290题，不代表实际账单扣费。模型查询次数不含同一次查询内的网络重试；API返回usage与原始响应保留在轨迹中。

生成结束状态统计：`{"Submitted": 274, "LimitsExceeded": 26}`。

## 按仓库分组

| 仓库 | 题数 | 已解决 | 解决率 |
| --- | ---: | ---: | ---: |
| `astropy__astropy` | 6 | 3 | 50.0% |
| `django__django` | 114 | 88 | 77.2% |
| `matplotlib__matplotlib` | 23 | 14 | 60.9% |
| `mwaskom__seaborn` | 4 | 1 | 25.0% |
| `pallets__flask` | 3 | 1 | 33.3% |
| `psf__requests` | 6 | 0 | 0.0% |
| `pydata__xarray` | 5 | 2 | 40.0% |
| `pylint-dev__pylint` | 6 | 3 | 50.0% |
| `pytest-dev__pytest` | 17 | 9 | 52.9% |
| `scikit-learn__scikit-learn` | 23 | 17 | 73.9% |
| `sphinx-doc__sphinx` | 16 | 8 | 50.0% |
| `sympy__sympy` | 77 | 42 | 54.5% |

## 逐题结果

| 实例 | 判定 | 生成状态 | 查询次数 | 输入token | 输出token | 估算费用(美元) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `astropy__astropy-12907` | 已解决 | Submitted | 10 | 54,851 | 1,612 | 0.018390 |
| `astropy__astropy-14182` | 未解决 | Submitted | 28 | 352,026 | 4,602 | 0.111130 |
| `astropy__astropy-14365` | 未解决 | Submitted | 13 | 70,892 | 1,777 | 0.023400 |
| `astropy__astropy-14995` | 已解决 | Submitted | 9 | 54,750 | 1,141 | 0.017794 |
| `astropy__astropy-6938` | 已解决 | Submitted | 22 | 118,238 | 2,428 | 0.038385 |
| `astropy__astropy-7746` | 未解决 | Submitted | 16 | 83,036 | 2,274 | 0.027640 |
| `django__django-10914` | 已解决 | Submitted | 24 | 223,942 | 4,005 | 0.071989 |
| `django__django-10924` | 已解决 | Submitted | 23 | 158,615 | 4,087 | 0.052489 |
| `django__django-11001` | 已解决 | Submitted | 12 | 55,456 | 2,093 | 0.019148 |
| `django__django-11019` | 已解决 | Submitted | 44 | 901,105 | 10,081 | 0.282429 |
| `django__django-11039` | 已解决 | Submitted | 21 | 108,091 | 3,604 | 0.036752 |
| `django__django-11049` | 已解决 | Submitted | 12 | 81,184 | 1,746 | 0.026450 |
| `django__django-11099` | 已解决 | Submitted | 5 | 10,668 | 507 | 0.003809 |
| `django__django-11133` | 已解决 | Submitted | 10 | 39,378 | 931 | 0.012931 |
| `django__django-11179` | 已解决 | Submitted | 8 | 24,632 | 877 | 0.008442 |
| `django__django-11283` | 已解决 | Submitted | 18 | 156,581 | 5,027 | 0.053007 |
| `django__django-11422` | 未解决 | Submitted | 30 | 425,964 | 5,450 | 0.134329 |
| `django__django-11564` | 已解决 | Submitted | 45 | 691,598 | 8,588 | 0.217785 |
| `django__django-11583` | 已解决 | Submitted | 9 | 49,744 | 1,282 | 0.016462 |
| `django__django-11620` | 已解决 | Submitted | 31 | 337,063 | 6,265 | 0.108637 |
| `django__django-11630` | 未解决 | Submitted | 26 | 206,733 | 5,094 | 0.068133 |
| `django__django-11742` | 未解决 | Submitted | 29 | 260,340 | 4,868 | 0.083944 |
| `django__django-11797` | 未解决 | LimitsExceeded | 73 | 1,622,648 | 13,259 | 0.502705 |
| `django__django-11815` | 已解决 | Submitted | 25 | 138,630 | 3,266 | 0.045508 |
| `django__django-11848` | 未解决 | Submitted | 10 | 34,657 | 982 | 0.011576 |
| `django__django-11905` | 未解决 | Submitted | 23 | 159,818 | 3,079 | 0.051640 |
| `django__django-11910` | 未解决 | LimitsExceeded | 76 | 1,617,868 | 14,848 | 0.503178 |
| `django__django-11964` | 已解决 | Submitted | 18 | 153,981 | 4,061 | 0.051067 |
| `django__django-11999` | 已解决 | Submitted | 18 | 79,874 | 2,252 | 0.026665 |
| `django__django-12113` | 已解决 | Submitted | 32 | 432,514 | 5,051 | 0.135815 |
| `django__django-12125` | 已解决 | Submitted | 13 | 68,285 | 1,906 | 0.022773 |
| `django__django-12184` | 已解决 | Submitted | 30 | 233,105 | 5,837 | 0.076936 |
| `django__django-12284` | 已解决 | Submitted | 26 | 224,433 | 6,677 | 0.075342 |
| `django__django-12286` | 已解决 | Submitted | 14 | 154,010 | 1,984 | 0.048584 |
| `django__django-12308` | 未解决 | Submitted | 9 | 38,111 | 1,178 | 0.012847 |
| `django__django-12453` | 已解决 | Submitted | 11 | 38,407 | 1,304 | 0.013087 |
| `django__django-12470` | 未解决 | Submitted | 35 | 379,190 | 7,011 | 0.122170 |
| `django__django-12497` | 已解决 | Submitted | 17 | 70,729 | 2,517 | 0.024239 |
| `django__django-12589` | 已解决 | Submitted | 50 | 927,785 | 10,733 | 0.291215 |
| `django__django-12700` | 已解决 | Submitted | 10 | 55,516 | 2,139 | 0.019222 |
| `django__django-12708` | 已解决 | Submitted | 19 | 184,236 | 3,783 | 0.059810 |
| `django__django-12747` | 已解决 | Submitted | 29 | 331,664 | 5,187 | 0.105724 |
| `django__django-12856` | 已解决 | Submitted | 16 | 104,320 | 2,227 | 0.033968 |
| `django__django-12908` | 已解决 | Submitted | 15 | 80,811 | 1,667 | 0.026244 |
| `django__django-12915` | 已解决 | Submitted | 15 | 124,248 | 2,439 | 0.040201 |
| `django__django-12983` | 已解决 | Submitted | 7 | 25,937 | 1,538 | 0.009627 |
| `django__django-13028` | 已解决 | Submitted | 14 | 98,454 | 3,226 | 0.033407 |
| `django__django-13033` | 已解决 | Submitted | 48 | 933,260 | 11,102 | 0.293300 |
| `django__django-13158` | 已解决 | Submitted | 29 | 252,166 | 4,677 | 0.081262 |
| `django__django-13220` | 未解决 | Submitted | 17 | 99,460 | 2,983 | 0.033418 |
| `django__django-13230` | 已解决 | Submitted | 16 | 98,372 | 2,617 | 0.032652 |
| `django__django-13265` | 未解决 | Submitted | 55 | 1,182,835 | 13,698 | 0.371288 |
| `django__django-13315` | 已解决 | Submitted | 25 | 180,732 | 4,834 | 0.060020 |
| `django__django-13321` | 未解决 | Submitted | 8 | 45,353 | 1,236 | 0.015089 |
| `django__django-13401` | 已解决 | Submitted | 12 | 47,368 | 2,156 | 0.016798 |
| `django__django-13447` | 已解决 | Submitted | 8 | 23,935 | 868 | 0.008222 |
| `django__django-13448` | 未解决 | Submitted | 26 | 213,442 | 3,027 | 0.067665 |
| `django__django-13551` | 已解决 | Submitted | 8 | 30,088 | 1,800 | 0.011186 |
| `django__django-13590` | 未解决 | Submitted | 6 | 16,298 | 764 | 0.005806 |
| `django__django-13658` | 已解决 | Submitted | 6 | 18,581 | 639 | 0.006341 |
| `django__django-13660` | 未解决 | Submitted | 6 | 20,421 | 652 | 0.006909 |
| `django__django-13710` | 已解决 | Submitted | 38 | 537,001 | 10,021 | 0.173125 |
| `django__django-13757` | 已解决 | Submitted | 8 | 40,966 | 1,580 | 0.014186 |
| `django__django-13768` | 已解决 | Submitted | 9 | 29,471 | 951 | 0.009982 |
| `django__django-13925` | 已解决 | Submitted | 21 | 179,139 | 3,190 | 0.057570 |
| `django__django-13933` | 已解决 | Submitted | 13 | 82,429 | 1,777 | 0.026861 |
| `django__django-13964` | 已解决 | Submitted | 17 | 113,793 | 3,403 | 0.038221 |
| `django__django-14016` | 已解决 | Submitted | 8 | 31,055 | 1,164 | 0.010713 |
| `django__django-14017` | 已解决 | Submitted | 19 | 149,871 | 3,495 | 0.049155 |
| `django__django-14155` | 未解决 | Submitted | 13 | 61,613 | 1,953 | 0.020827 |
| `django__django-14238` | 已解决 | Submitted | 8 | 24,540 | 865 | 0.008400 |
| `django__django-14382` | 已解决 | Submitted | 13 | 42,183 | 1,503 | 0.014458 |
| `django__django-14411` | 已解决 | Submitted | 19 | 132,031 | 2,336 | 0.042412 |
| `django__django-14534` | 未解决 | Submitted | 16 | 93,533 | 3,000 | 0.031660 |
| `django__django-14580` | 已解决 | Submitted | 63 | 1,097,113 | 10,341 | 0.341543 |
| `django__django-14608` | 已解决 | Submitted | 25 | 211,853 | 3,245 | 0.067450 |
| `django__django-14667` | 未解决 | Submitted | 22 | 144,087 | 3,265 | 0.047144 |
| `django__django-14672` | 已解决 | Submitted | 11 | 54,242 | 1,289 | 0.017819 |
| `django__django-14730` | 已解决 | Submitted | 36 | 484,638 | 7,637 | 0.154556 |
| `django__django-14752` | 已解决 | Submitted | 6 | 19,739 | 600 | 0.006642 |
| `django__django-14787` | 已解决 | Submitted | 13 | 71,580 | 2,380 | 0.024330 |
| `django__django-14855` | 已解决 | Submitted | 19 | 118,679 | 2,608 | 0.038733 |
| `django__django-14915` | 已解决 | Submitted | 9 | 25,479 | 963 | 0.008799 |
| `django__django-14997` | 已解决 | Submitted | 35 | 665,757 | 7,063 | 0.208203 |
| `django__django-14999` | 已解决 | Submitted | 21 | 193,426 | 4,100 | 0.062948 |
| `django__django-15061` | 未解决 | Submitted | 18 | 130,430 | 2,823 | 0.042517 |
| `django__django-15202` | 已解决 | Submitted | 8 | 40,136 | 1,673 | 0.014048 |
| `django__django-15213` | 未解决 | LimitsExceeded | 75 | 1,632,065 | 12,730 | 0.504895 |
| `django__django-15252` | 未解决 | LimitsExceeded | 57 | 1,615,340 | 15,077 | 0.502694 |
| `django__django-15320` | 已解决 | Submitted | 19 | 138,985 | 3,229 | 0.045570 |
| `django__django-15347` | 已解决 | Submitted | 6 | 17,288 | 680 | 0.006002 |
| `django__django-15388` | 未解决 | Submitted | 26 | 314,464 | 4,737 | 0.100024 |
| `django__django-15400` | 未解决 | Submitted | 10 | 40,953 | 1,264 | 0.013803 |
| `django__django-15498` | 已解决 | Submitted | 8 | 32,518 | 872 | 0.010802 |
| `django__django-15695` | 已解决 | Submitted | 27 | 337,407 | 4,611 | 0.106755 |
| `django__django-15738` | 已解决 | Submitted | 61 | 1,240,586 | 15,867 | 0.391216 |
| `django__django-15781` | 已解决 | Submitted | 18 | 130,761 | 2,666 | 0.042427 |
| `django__django-15789` | 已解决 | Submitted | 14 | 88,220 | 1,831 | 0.028663 |
| `django__django-15790` | 已解决 | Submitted | 9 | 42,788 | 1,631 | 0.014794 |
| `django__django-15814` | 已解决 | Submitted | 37 | 518,577 | 7,512 | 0.164588 |
| `django__django-15819` | 未解决 | LimitsExceeded | 71 | 1,623,805 | 11,263 | 0.500657 |
| `django__django-15851` | 已解决 | Submitted | 6 | 15,706 | 814 | 0.005689 |
| `django__django-15902` | 已解决 | Submitted | 17 | 147,399 | 3,160 | 0.048012 |
| `django__django-15996` | 未解决 | Submitted | 21 | 109,234 | 2,661 | 0.035963 |
| `django__django-16041` | 已解决 | Submitted | 14 | 62,282 | 1,732 | 0.020763 |
| `django__django-16046` | 已解决 | Submitted | 7 | 24,880 | 962 | 0.008618 |
| `django__django-16139` | 已解决 | Submitted | 18 | 99,140 | 1,791 | 0.031891 |
| `django__django-16229` | 已解决 | Submitted | 66 | 1,275,260 | 12,989 | 0.398165 |
| `django__django-16255` | 已解决 | Submitted | 8 | 29,803 | 1,035 | 0.010183 |
| `django__django-16379` | 已解决 | Submitted | 6 | 19,789 | 524 | 0.006566 |
| `django__django-16400` | 已解决 | Submitted | 30 | 368,860 | 6,594 | 0.118571 |
| `django__django-16408` | 未解决 | LimitsExceeded | 67 | 1,624,846 | 19,338 | 0.510659 |
| `django__django-16527` | 已解决 | Submitted | 12 | 37,804 | 1,351 | 0.012962 |
| `django__django-16595` | 已解决 | Submitted | 7 | 30,905 | 1,018 | 0.010493 |
| `django__django-16816` | 已解决 | Submitted | 68 | 1,151,532 | 12,174 | 0.360068 |
| `django__django-16820` | 已解决 | Submitted | 63 | 1,309,662 | 12,652 | 0.408081 |
| `django__django-16873` | 已解决 | Submitted | 7 | 22,038 | 844 | 0.007624 |
| `django__django-16910` | 已解决 | Submitted | 36 | 430,760 | 5,452 | 0.135770 |
| `django__django-17051` | 已解决 | Submitted | 42 | 651,144 | 8,453 | 0.205487 |
| `django__django-17087` | 已解决 | Submitted | 9 | 43,941 | 1,103 | 0.014506 |
| `matplotlib__matplotlib-18869` | 未解决 | Submitted | 22 | 157,024 | 3,814 | 0.051684 |
| `matplotlib__matplotlib-22711` | 未解决 | Submitted | 21 | 207,058 | 4,429 | 0.067432 |
| `matplotlib__matplotlib-22835` | 未解决 | Submitted | 21 | 201,619 | 6,571 | 0.068371 |
| `matplotlib__matplotlib-23299` | 未解决 | LimitsExceeded | 84 | 1,641,870 | 11,161 | 0.505954 |
| `matplotlib__matplotlib-23314` | 已解决 | Submitted | 11 | 55,630 | 1,800 | 0.018849 |
| `matplotlib__matplotlib-23476` | 未解决 | Submitted | 25 | 335,431 | 5,230 | 0.106905 |
| `matplotlib__matplotlib-23562` | 已解决 | Submitted | 15 | 80,647 | 1,915 | 0.026492 |
| `matplotlib__matplotlib-23563` | 未解决 | Submitted | 29 | 238,603 | 5,838 | 0.078586 |
| `matplotlib__matplotlib-23913` | 已解决 | Submitted | 13 | 80,674 | 1,900 | 0.026482 |
| `matplotlib__matplotlib-23964` | 已解决 | Submitted | 8 | 40,240 | 973 | 0.013240 |
| `matplotlib__matplotlib-23987` | 已解决 | Submitted | 11 | 81,967 | 2,483 | 0.027570 |
| `matplotlib__matplotlib-24149` | 已解决 | Submitted | 12 | 92,273 | 1,975 | 0.030052 |
| `matplotlib__matplotlib-24265` | 已解决 | Submitted | 18 | 151,070 | 4,231 | 0.050398 |
| `matplotlib__matplotlib-24334` | 未解决 | Submitted | 26 | 245,076 | 4,116 | 0.078462 |
| `matplotlib__matplotlib-24970` | 未解决 | Submitted | 14 | 101,250 | 4,663 | 0.035971 |
| `matplotlib__matplotlib-25079` | 已解决 | Submitted | 52 | 1,132,989 | 15,738 | 0.358782 |
| `matplotlib__matplotlib-25311` | 已解决 | Submitted | 24 | 293,307 | 4,636 | 0.093555 |
| `matplotlib__matplotlib-25332` | 已解决 | Submitted | 45 | 606,347 | 9,453 | 0.193248 |
| `matplotlib__matplotlib-25433` | 未解决 | Submitted | 41 | 756,708 | 17,284 | 0.247753 |
| `matplotlib__matplotlib-25442` | 已解决 | Submitted | 53 | 1,116,539 | 12,052 | 0.349424 |
| `matplotlib__matplotlib-25498` | 已解决 | Submitted | 19 | 217,669 | 4,058 | 0.070170 |
| `matplotlib__matplotlib-26011` | 已解决 | Submitted | 56 | 840,477 | 11,486 | 0.265926 |
| `matplotlib__matplotlib-26020` | 已解决 | Submitted | 11 | 117,582 | 1,742 | 0.037365 |
| `mwaskom__seaborn-2848` | 未解决 | Submitted | 62 | 1,320,283 | 12,964 | 0.411642 |
| `mwaskom__seaborn-3010` | 已解决 | Submitted | 11 | 70,447 | 1,471 | 0.022899 |
| `mwaskom__seaborn-3190` | 未解决 | Submitted | 28 | 474,855 | 3,599 | 0.146775 |
| `mwaskom__seaborn-3407` | 未解决 | Submitted | 27 | 354,723 | 3,993 | 0.111208 |
| `pallets__flask-4045` | 未解决 | Submitted | 12 | 86,544 | 1,568 | 0.027845 |
| `pallets__flask-4992` | 已解决 | Submitted | 6 | 29,684 | 1,590 | 0.010813 |
| `pallets__flask-5063` | 未解决 | Submitted | 43 | 553,663 | 8,994 | 0.176892 |
| `psf__requests-1963` | 未解决 | Submitted | 22 | 157,302 | 4,747 | 0.052887 |
| `psf__requests-2148` | 未解决 | Submitted | 31 | 377,896 | 5,260 | 0.119681 |
| `psf__requests-2317` | 未解决 | Submitted | 22 | 134,847 | 2,845 | 0.043868 |
| `psf__requests-2674` | 未解决 | Submitted | 45 | 579,176 | 6,615 | 0.181691 |
| `psf__requests-3362` | 未解决 | Submitted | 46 | 549,230 | 8,917 | 0.175469 |
| `psf__requests-863` | 未解决 | Submitted | 10 | 36,852 | 1,075 | 0.012346 |
| `pydata__xarray-3364` | 未解决 | LimitsExceeded | 66 | 1,624,084 | 12,866 | 0.502664 |
| `pydata__xarray-4094` | 已解决 | Submitted | 17 | 109,992 | 3,189 | 0.036824 |
| `pydata__xarray-4248` | 未解决 | Submitted | 34 | 474,311 | 5,931 | 0.149410 |
| `pydata__xarray-4493` | 未解决 | Submitted | 23 | 167,866 | 3,455 | 0.054506 |
| `pydata__xarray-5131` | 已解决 | Submitted | 12 | 55,579 | 1,547 | 0.018530 |
| `pylint-dev__pylint-5859` | 已解决 | Submitted | 13 | 71,937 | 2,508 | 0.024591 |
| `pylint-dev__pylint-6506` | 已解决 | Submitted | 21 | 250,091 | 3,639 | 0.079394 |
| `pylint-dev__pylint-7080` | 未解决 | Submitted | 55 | 1,424,334 | 8,674 | 0.437709 |
| `pylint-dev__pylint-7114` | 未解决 | LimitsExceeded | 79 | 1,644,424 | 9,442 | 0.504658 |
| `pylint-dev__pylint-7228` | 未解决 | Submitted | 19 | 138,157 | 3,067 | 0.045127 |
| `pylint-dev__pylint-7993` | 已解决 | Submitted | 22 | 171,819 | 4,727 | 0.057218 |
| `pytest-dev__pytest-11143` | 已解决 | Submitted | 5 | 23,516 | 704 | 0.007900 |
| `pytest-dev__pytest-11148` | 未解决 | Submitted | 37 | 682,088 | 8,225 | 0.214496 |
| `pytest-dev__pytest-5103` | 未解决 | LimitsExceeded | 67 | 1,613,253 | 19,740 | 0.507664 |
| `pytest-dev__pytest-5221` | 未解决 | Submitted | 27 | 267,536 | 3,654 | 0.084646 |
| `pytest-dev__pytest-5227` | 已解决 | Submitted | 13 | 56,481 | 1,800 | 0.019104 |
| `pytest-dev__pytest-5413` | 未解决 | Submitted | 14 | 74,148 | 1,712 | 0.024299 |
| `pytest-dev__pytest-5495` | 未解决 | Submitted | 30 | 352,855 | 6,057 | 0.113125 |
| `pytest-dev__pytest-5692` | 未解决 | Submitted | 14 | 62,926 | 1,542 | 0.020728 |
| `pytest-dev__pytest-6116` | 已解决 | Submitted | 10 | 31,060 | 864 | 0.010355 |
| `pytest-dev__pytest-7168` | 已解决 | Submitted | 9 | 57,433 | 1,578 | 0.019124 |
| `pytest-dev__pytest-7220` | 未解决 | Submitted | 41 | 650,738 | 7,227 | 0.203894 |
| `pytest-dev__pytest-7373` | 已解决 | Submitted | 12 | 47,380 | 1,788 | 0.016360 |
| `pytest-dev__pytest-7432` | 已解决 | Submitted | 9 | 44,530 | 1,628 | 0.015313 |
| `pytest-dev__pytest-7490` | 已解决 | Submitted | 22 | 274,270 | 3,208 | 0.086131 |
| `pytest-dev__pytest-8365` | 未解决 | Submitted | 10 | 43,449 | 1,333 | 0.014634 |
| `pytest-dev__pytest-8906` | 已解决 | Submitted | 22 | 180,986 | 3,610 | 0.058628 |
| `pytest-dev__pytest-9359` | 已解决 | Submitted | 32 | 346,990 | 3,199 | 0.107936 |
| `scikit-learn__scikit-learn-10297` | 已解决 | Submitted | 8 | 37,075 | 1,430 | 0.012838 |
| `scikit-learn__scikit-learn-10508` | 未解决 | Submitted | 15 | 98,146 | 3,806 | 0.034011 |
| `scikit-learn__scikit-learn-10949` | 未解决 | Submitted | 14 | 86,899 | 2,205 | 0.028716 |
| `scikit-learn__scikit-learn-11040` | 未解决 | Submitted | 13 | 102,973 | 2,086 | 0.033395 |
| `scikit-learn__scikit-learn-11281` | 已解决 | Submitted | 41 | 870,668 | 7,093 | 0.269712 |
| `scikit-learn__scikit-learn-12471` | 已解决 | Submitted | 9 | 42,053 | 1,638 | 0.014581 |
| `scikit-learn__scikit-learn-13142` | 已解决 | Submitted | 6 | 29,184 | 962 | 0.009910 |
| `scikit-learn__scikit-learn-13241` | 已解决 | Submitted | 10 | 56,368 | 1,586 | 0.018814 |
| `scikit-learn__scikit-learn-13439` | 已解决 | Submitted | 7 | 21,109 | 769 | 0.007255 |
| `scikit-learn__scikit-learn-13496` | 已解决 | Submitted | 13 | 96,649 | 1,949 | 0.031334 |
| `scikit-learn__scikit-learn-13497` | 已解决 | Submitted | 27 | 200,300 | 5,249 | 0.066389 |
| `scikit-learn__scikit-learn-13584` | 已解决 | Submitted | 27 | 233,122 | 4,925 | 0.075847 |
| `scikit-learn__scikit-learn-13779` | 已解决 | Submitted | 8 | 25,454 | 1,131 | 0.008993 |
| `scikit-learn__scikit-learn-14087` | 已解决 | Submitted | 31 | 324,110 | 6,564 | 0.105110 |
| `scikit-learn__scikit-learn-14092` | 已解决 | Submitted | 19 | 156,457 | 4,448 | 0.052275 |
| `scikit-learn__scikit-learn-14894` | 已解决 | Submitted | 7 | 30,923 | 1,182 | 0.010695 |
| `scikit-learn__scikit-learn-14983` | 已解决 | Submitted | 18 | 136,967 | 2,724 | 0.044359 |
| `scikit-learn__scikit-learn-15512` | 已解决 | Submitted | 13 | 73,621 | 1,845 | 0.024300 |
| `scikit-learn__scikit-learn-15535` | 已解决 | Submitted | 10 | 46,960 | 1,072 | 0.015374 |
| `scikit-learn__scikit-learn-25500` | 未解决 | Submitted | 29 | 310,455 | 3,436 | 0.097260 |
| `scikit-learn__scikit-learn-25570` | 未解决 | LimitsExceeded | 78 | 1,643,377 | 12,484 | 0.507994 |
| `scikit-learn__scikit-learn-25638` | 已解决 | Submitted | 35 | 533,116 | 9,454 | 0.171280 |
| `scikit-learn__scikit-learn-25747` | 未解决 | Submitted | 33 | 528,638 | 7,537 | 0.167636 |
| `sphinx-doc__sphinx-10325` | 已解决 | Submitted | 43 | 620,551 | 8,927 | 0.196878 |
| `sphinx-doc__sphinx-10451` | 未解决 | Submitted | 51 | 976,075 | 12,589 | 0.307929 |
| `sphinx-doc__sphinx-11445` | 未解决 | Submitted | 47 | 621,561 | 8,158 | 0.196258 |
| `sphinx-doc__sphinx-7686` | 已解决 | Submitted | 51 | 803,415 | 13,912 | 0.257719 |
| `sphinx-doc__sphinx-7738` | 未解决 | Submitted | 35 | 444,917 | 6,803 | 0.141639 |
| `sphinx-doc__sphinx-7975` | 已解决 | Submitted | 23 | 249,417 | 4,491 | 0.080214 |
| `sphinx-doc__sphinx-8273` | 未解决 | Submitted | 12 | 52,975 | 1,675 | 0.017902 |
| `sphinx-doc__sphinx-8282` | 未解决 | Submitted | 16 | 127,237 | 2,856 | 0.041598 |
| `sphinx-doc__sphinx-8435` | 未解决 | LimitsExceeded | 71 | 1,628,284 | 15,508 | 0.507095 |
| `sphinx-doc__sphinx-8474` | 未解决 | LimitsExceeded | 74 | 1,642,913 | 14,024 | 0.509703 |
| `sphinx-doc__sphinx-8506` | 未解决 | Submitted | 19 | 130,530 | 2,957 | 0.042707 |
| `sphinx-doc__sphinx-8595` | 已解决 | Submitted | 11 | 63,196 | 1,774 | 0.021088 |
| `sphinx-doc__sphinx-8627` | 已解决 | Submitted | 34 | 416,882 | 6,096 | 0.132380 |
| `sphinx-doc__sphinx-8713` | 已解决 | Submitted | 8 | 26,080 | 868 | 0.008866 |
| `sphinx-doc__sphinx-8721` | 已解决 | Submitted | 40 | 516,639 | 4,667 | 0.160592 |
| `sphinx-doc__sphinx-8801` | 已解决 | Submitted | 32 | 471,500 | 5,264 | 0.147767 |
| `sympy__sympy-11400` | 已解决 | Submitted | 40 | 658,967 | 6,716 | 0.205749 |
| `sympy__sympy-11870` | 未解决 | Submitted | 64 | 1,190,329 | 12,374 | 0.371947 |
| `sympy__sympy-11897` | 未解决 | Submitted | 41 | 601,267 | 8,560 | 0.190652 |
| `sympy__sympy-12171` | 未解决 | Submitted | 29 | 177,513 | 3,909 | 0.057945 |
| `sympy__sympy-12236` | 未解决 | LimitsExceeded | 71 | 1,635,747 | 10,563 | 0.503400 |
| `sympy__sympy-12419` | 已解决 | Submitted | 58 | 900,238 | 10,733 | 0.282951 |
| `sympy__sympy-12454` | 已解决 | Submitted | 17 | 76,715 | 2,056 | 0.025482 |
| `sympy__sympy-12481` | 已解决 | Submitted | 29 | 316,068 | 4,463 | 0.100176 |
| `sympy__sympy-13031` | 已解决 | Submitted | 30 | 273,750 | 4,783 | 0.087865 |
| `sympy__sympy-13043` | 未解决 | Submitted | 18 | 112,007 | 2,563 | 0.036678 |
| `sympy__sympy-13146` | 未解决 | LimitsExceeded | 87 | 1,638,147 | 11,880 | 0.505700 |
| `sympy__sympy-13177` | 未解决 | Submitted | 23 | 134,810 | 3,101 | 0.044164 |
| `sympy__sympy-13437` | 未解决 | Submitted | 14 | 109,184 | 1,887 | 0.035020 |
| `sympy__sympy-13471` | 未解决 | Submitted | 25 | 222,171 | 2,643 | 0.069823 |
| `sympy__sympy-13480` | 已解决 | Submitted | 12 | 60,700 | 1,861 | 0.020443 |
| `sympy__sympy-13647` | 已解决 | Submitted | 26 | 308,986 | 4,213 | 0.097751 |
| `sympy__sympy-13773` | 未解决 | Submitted | 46 | 628,848 | 8,757 | 0.199163 |
| `sympy__sympy-13895` | 未解决 | LimitsExceeded | 80 | 1,664,030 | 7,812 | 0.508583 |
| `sympy__sympy-13915` | 已解决 | Submitted | 50 | 679,987 | 9,031 | 0.214833 |
| `sympy__sympy-13971` | 已解决 | Submitted | 13 | 63,735 | 1,296 | 0.020676 |
| `sympy__sympy-14024` | 未解决 | Submitted | 60 | 1,350,953 | 16,099 | 0.424605 |
| `sympy__sympy-14308` | 未解决 | LimitsExceeded | 65 | 1,621,078 | 15,046 | 0.504379 |
| `sympy__sympy-14317` | 未解决 | LimitsExceeded | 80 | 1,657,674 | 10,794 | 0.510255 |
| `sympy__sympy-14396` | 已解决 | Submitted | 34 | 365,844 | 4,824 | 0.115542 |
| `sympy__sympy-14774` | 已解决 | Submitted | 9 | 32,988 | 919 | 0.010999 |
| `sympy__sympy-14817` | 未解决 | Submitted | 42 | 490,611 | 8,501 | 0.157385 |
| `sympy__sympy-15011` | 已解决 | Submitted | 32 | 262,239 | 6,593 | 0.086583 |
| `sympy__sympy-15308` | 未解决 | Submitted | 30 | 244,346 | 2,753 | 0.076607 |
| `sympy__sympy-15345` | 已解决 | Submitted | 11 | 51,311 | 1,363 | 0.017029 |
| `sympy__sympy-15346` | 已解决 | Submitted | 40 | 641,463 | 7,198 | 0.201076 |
| `sympy__sympy-15609` | 未解决 | LimitsExceeded | 80 | 1,634,821 | 13,608 | 0.506776 |
| `sympy__sympy-15678` | 已解决 | Submitted | 39 | 418,019 | 8,769 | 0.135929 |
| `sympy__sympy-16106` | 未解决 | Submitted | 20 | 220,901 | 2,680 | 0.069486 |
| `sympy__sympy-16281` | 已解决 | Submitted | 65 | 1,450,830 | 15,624 | 0.453998 |
| `sympy__sympy-16503` | 已解决 | Submitted | 65 | 1,344,249 | 8,050 | 0.412935 |
| `sympy__sympy-16792` | 已解决 | Submitted | 35 | 398,612 | 6,118 | 0.126925 |
| `sympy__sympy-16988` | 未解决 | Submitted | 25 | 242,814 | 2,426 | 0.075755 |
| `sympy__sympy-17022` | 未解决 | LimitsExceeded | 66 | 1,651,169 | 12,314 | 0.510128 |
| `sympy__sympy-17139` | 已解决 | Submitted | 11 | 60,020 | 2,387 | 0.020870 |
| `sympy__sympy-17630` | 未解决 | Submitted | 14 | 95,879 | 2,215 | 0.031422 |
| `sympy__sympy-17655` | 已解决 | Submitted | 39 | 636,029 | 7,697 | 0.200045 |
| `sympy__sympy-18057` | 未解决 | Submitted | 24 | 207,162 | 3,496 | 0.066344 |
| `sympy__sympy-18087` | 未解决 | LimitsExceeded | 82 | 1,628,504 | 11,854 | 0.502776 |
| `sympy__sympy-18189` | 已解决 | Submitted | 9 | 46,721 | 1,118 | 0.015358 |
| `sympy__sympy-18199` | 未解决 | Submitted | 21 | 142,209 | 2,293 | 0.045414 |
| `sympy__sympy-18532` | 未解决 | LimitsExceeded | 84 | 1,652,347 | 9,228 | 0.506778 |
| `sympy__sympy-18621` | 已解决 | Submitted | 11 | 68,499 | 1,488 | 0.022335 |
| `sympy__sympy-18698` | 已解决 | Submitted | 45 | 679,354 | 7,964 | 0.213363 |
| `sympy__sympy-18835` | 未解决 | Submitted | 27 | 225,786 | 6,131 | 0.075093 |
| `sympy__sympy-19007` | 已解决 | Submitted | 32 | 307,193 | 6,460 | 0.099910 |
| `sympy__sympy-19254` | 已解决 | Submitted | 30 | 339,993 | 6,106 | 0.109325 |
| `sympy__sympy-19487` | 已解决 | Submitted | 21 | 151,810 | 2,806 | 0.048910 |
| `sympy__sympy-20049` | 已解决 | Submitted | 34 | 537,143 | 8,222 | 0.171009 |
| `sympy__sympy-20154` | 已解决 | Submitted | 24 | 238,571 | 4,340 | 0.076779 |
| `sympy__sympy-20212` | 已解决 | Submitted | 15 | 96,209 | 1,489 | 0.030649 |
| `sympy__sympy-20322` | 未解决 | Submitted | 62 | 909,741 | 12,729 | 0.288197 |
| `sympy__sympy-20442` | 已解决 | Submitted | 14 | 87,693 | 1,834 | 0.028509 |
| `sympy__sympy-20590` | 已解决 | Submitted | 10 | 36,487 | 1,343 | 0.012558 |
| `sympy__sympy-20639` | 已解决 | Submitted | 26 | 278,826 | 6,080 | 0.090944 |
| `sympy__sympy-21055` | 已解决 | Submitted | 26 | 234,058 | 3,172 | 0.074024 |
| `sympy__sympy-21171` | 未解决 | Submitted | 10 | 79,634 | 1,609 | 0.025821 |
| `sympy__sympy-21379` | 已解决 | Submitted | 31 | 324,079 | 5,258 | 0.103533 |
| `sympy__sympy-21612` | 未解决 | LimitsExceeded | 78 | 1,636,743 | 14,328 | 0.508217 |
| `sympy__sympy-21614` | 已解决 | Submitted | 19 | 137,570 | 2,793 | 0.044623 |
| `sympy__sympy-21627` | 未解决 | LimitsExceeded | 88 | 1,642,527 | 10,664 | 0.505555 |
| `sympy__sympy-21847` | 已解决 | Submitted | 12 | 88,835 | 1,487 | 0.028435 |
| `sympy__sympy-22005` | 已解决 | Submitted | 36 | 342,342 | 8,176 | 0.112514 |
| `sympy__sympy-22714` | 已解决 | Submitted | 11 | 56,258 | 1,505 | 0.018683 |
| `sympy__sympy-22840` | 未解决 | Submitted | 32 | 478,493 | 5,220 | 0.149812 |
| `sympy__sympy-23117` | 已解决 | Submitted | 35 | 744,187 | 8,812 | 0.233831 |
| `sympy__sympy-23191` | 未解决 | Submitted | 57 | 921,183 | 9,808 | 0.288124 |
| `sympy__sympy-23262` | 已解决 | Submitted | 14 | 72,649 | 2,128 | 0.024348 |
| `sympy__sympy-24066` | 未解决 | LimitsExceeded | 89 | 1,617,410 | 12,497 | 0.500219 |
| `sympy__sympy-24102` | 未解决 | Submitted | 19 | 216,041 | 4,125 | 0.069762 |
| `sympy__sympy-24152` | 已解决 | Submitted | 10 | 40,675 | 1,456 | 0.013950 |
| `sympy__sympy-24213` | 已解决 | Submitted | 9 | 58,160 | 1,497 | 0.019244 |
| `sympy__sympy-24909` | 未解决 | LimitsExceeded | 74 | 1,648,127 | 8,178 | 0.504252 |

## 证据与交接

每题目录保留原始`*.traj.json`；`preds.json`保存全部补丁；`official-reports/实例ID/`保存实际执行脚本、补丁、测试输出及官方report。`batches/`保存每批冻结数据、生成/评测控制台日志、官方汇总和镜像摘要。失败结果完整保留，没有人工修补后覆盖基线。

镜像仅在该批评测与证据保存完成后按明确名称清理；未清理其他项目的镜像。镜像摘要用于重新拉取和保持后续实验版本一致。

后续组员应复用本次固定300题、源码起点、模型请求名与单题限制，并记录组件日志及运行日期。检索命中率、重复报错率、结案/淘汰标记和压缩比例属于新增组件指标，不是原版Agent自动提供的指标。

完整轨迹保留API可见消息与命令结果，不能恢复每一步完整文件系统，也不包含模型未公开的内部推理。参考《轨迹格式与组件接入说明》。

[DeepSeek模型说明](https://api-docs.deepseek.com/quick_start/pricing/)；[SWE-bench官方评测器](https://www.swebench.com/SWE-bench/reference/harness/)。


## 回归失败复核说明

Requests仓库官方解决0/6题。离线核对发现7题仅有回归测试失败。其中3题的日志含网络/连接/代理相关线索（psf__requests-1963、psf__requests-3362、psf__requests-863）。这只是待复核信号，不能直接断定是环境原因或模型回归。尚未运行参考补丁对照，失败原因尚未确认。本报告仍严格保留官方188/300判定，不擅自调整成功数。具体测试名和日志线索见quality-audit.json。表中的基础设施失败0为最终逐题结果中的标记数量，不代表已排除所有外部网络影响。
