# DSH Token Recycler

DSH Token Recycler 是面向 DeepSeek Harness（DSH）的规则化上下文压缩与证据复用插件，也提供独立的 Python CLI。它可以把长文选成最多 4,096 token 的带坐标原文，或把一次工具结果压缩为适合模型阅读的文本。可选的第三个开关让后续 `read` 引用本轮上下文里已经展示过的行。三项能力分别配置，压缩时只使用随包 tokenizer，在本地运行。

可选的桌宠显示阅读和工具正文的 token 变化、选段数及重复原文行数。左键点一下说梗，拖动可移位。右键可查统计、调整玩梗额度，或从默认的本地短句切换到 AI 压缩短评、联网找梗。联网模式从公开话题搜索结果中取材，最近使用的来源可在菜单查询。[桌宠使用说明](docs/desktop-pet.md)

[架构和原文恢复](../artifacts/development/architecture.md) · [测试与复现](docs/evaluation.md) · [v0.4.1 配对评测结果](../artifacts/results.md)

## 安装与试用

在本组的 `code/` 目录执行。Python 要求 3.10 或更高版本。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/dsh-token-recycler read --input README.md --question '压缩后怎样回查原文？'
.venv/bin/dsh-token-recycler tool --input benchmarks/longbench-200.json --format json --question '样本如何筛选？' --budget 1024
```

将输入文件名换成自己的 UTF-8 文件，或省略 `--input` 从标准输入读取。`read` 和 `tool` 的标准输出是给模型看的内容，标准错误是 JSON 收据。工具收据中的 `category`、`reason` 和 `over_budget` 说明分流及回退原因，`input_tokens`、`output_tokens` 是本地 tokenizer 对展示文本的计数。使用 `source_id` 可以取回当时保存的原始输入。

```sh
.venv/bin/dsh-token-recycler restore SOURCE_ID --store runtime/originals
.venv/bin/dsh-token-recycler restore SOURCE_ID --store runtime/originals --lines 6:12
.venv/bin/dsh-token-recycler restore SOURCE_ID --store runtime/originals --pointer /counts/selected
```

## 安装到 DSH

Python 发行名、命令入口和 Cordis 配置 ID 均为 `dsh-token-recycler`。DSH 插件包名为 `dsh-plugin-token-recycler`。

安装 Python 包后，从本组的 `code/` 目录向所用的 DSH profile 链接插件。例如使用 `headless` 或 `web`。Python 代码更新后，将包重新安装到配置指定的解释器。

```sh
dsh plugin --profile headless add --offline --ignore-scripts "link:$PWD/dsh-plugin"
dsh plugin --profile web add --offline --ignore-scripts "link:$PWD/dsh-plugin"
```

在 `$DSH_HOME/profiles/<profile>/cordis.patch.yml` 的插件配置中填入本机绝对路径，然后重启该 profile。

```yaml
- id: dsh-token-recycler
  config:
    python: /absolute/path/to/.venv/bin/python
    reading:
      enabled: true
      documents:
        guide: /absolute/path/to/guide.txt
    output:
      enabled: true
      tools: [grep, glob, bash, pwsh, web_fetch]
      budget: 1024
      overflow: original
    evidence:
      mode: 'off'
      scope: cross
    pet:
      enabled: false
```

| 配置 | 如何使用 |
| --- | --- |
| `reading.enabled`、`reading.documents` | DSH 按需调用 `compress_reading(document_id, question, options?)`。仅登记允许读取的普通 UTF-8 文件，每份最多 16 MiB。示例中可用的 `document_id` 为 `guide`。 |
| `output.enabled`、`output.tools` | 精确匹配工具名。可加入自定义工具或给出空列表。输出压缩只处理成功的顶层调用和单个文本块。 |
| `output.budget`、`output.overflow` | 默认目标 1,024 token。安全压缩无法满足预算时，`original` 展示原文并记录超额，`reference` 尽可能返回可回查的定位符。 |
| `evidence.mode` | `'off'` 为默认值。`shadow` 展示原文并记录预计节省，`'on'` 启用有净节省的引用。启用时可用 `force_evidence_read` 指定一次按区间重读。 |
| `evidence.scope` | `cross` 使用来自 `grep`、`read` 和 4K 阅读的证据。`read` 仅使用较早的原生 `read`，方便做对照。 |
| `store` | 插件原文库默认位于 `$DSH_HOME/dsh-token-recycler/originals`，可指定其他绝对目录。用 CLI 回查插件结果时，`--store` 指向这个目录。 |
| `pet.enabled` | 在需要显示角色的本机图形界面 profile 中设为 `true`。插件启动一个透明 Electron 窗口，右键可查询压缩统计。可用 `pet.electronPath` 指定独立 Electron 可执行文件的绝对路径。[配置与用法](docs/desktop-pet.md) |
| `pet.banter` | 默认本地互动。用 `percent` 设置初始额度比例（默认 5%），可在桌宠右键菜单改为 0–100% 的整数。模型使用当前 profile 的路由，联网模式还需要可用的 DSH 搜索服务。设置 `enabled: false` 仅显示压缩统计。[预算与联网设置](docs/desktop-pet.md#鱼粮与-ai-互动) |

## 十类工具输出

`auto` 根据工具名、实际调用参数和内容识别格式，一次选择一个处理器。例如同样来自 `grep`，源码检索与整份日志可以走不同处理器。`--invocation` 仅提供分类所需的命令文本。

| `--format` | 输入 | 选取方式 |
| --- | --- | --- |
| `search` | DSH grep、带路径和行号的 grep/rg 文本、rg JSON 事件 | 按问题词的 BM25 分数选匹配，兼顾不同文件和相邻上下文，保留路径、行号和来源提示 |
| `directory` | ls/find/tree、DSH glob、文件路径列表 | 合并目录前缀，保留选中名称、层级、可识别的元数据及 DSH 截断提示 |
| `log` | 应用日志、tail、docker logs、匹配全部记录的日志 grep | 用显式 trace ID 关联问题命中的任务与结束记录，同时保留错误、堆栈和相邻上下文 |
| `test` | pytest、Jest、Vitest、Cargo test、Go test 常见文本报告 | 将失败用例和断言、位置关联，保留可识别的结果统计 |
| `diff` | unified diff、带补丁的 git show | 校验变更块行数，选择携带文件和块头的增删组。显示为阅读摘录，不作为可应用补丁 |
| `git` | git status 普通/短格式，git log 普通/单行格式 | 保留工作区状态、冲突或提交标识与标题 |
| `build` | GCC/Clang、Cargo、ESLint、TypeScript、可识别的 npm 构建诊断 | 将错误、文件位置和相关诊断行打包 |
| `json` | JSON 对象/数组、JSONL | 先尝试紧凑表示，再按查询、异常和类别稀有度选完整记录，返回 JSON Pointer 或 JSONL 源行号。带标量首行的 JSONL 用 `--format jsonl` |
| `terminal` | 通用 Bash/PowerShell 文本、带 ANSI 颜色或进度刷新的输出 | 清理显示噪声，保护诊断行，并优先保留与问题主体匹配的正常完成行，包括被进度刷新覆盖的完成信息 |
| `html` | curl 或工具返回的原始 HTML | 按正文结构和链接密度提取文章；无法确认正文的表单、目录页保留原文 |

处理器的参考来源、token 预算及安全回退见[架构说明](../artifacts/development/architecture.md)。

## 随包分词数据

分词数据取自 Qwen3.5-27B-GPTQ-Int4 的固定版本，文件 SHA-256 为 `5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42`。[Qwen tokenizer 来源](https://huggingface.co/Qwen/Qwen3.5-27B-GPTQ-Int4/tree/8f0c09f227ae570e79617c6d9172b59df9c16081)

<details>
<summary>Qwen tokenizer · Apache License 2.0</summary>

```text
Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS
```

</details>
