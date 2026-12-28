# 文献核查与结果定位

核查时间：2026-12-01。目的：确认"多轮会话中约束会不会变松"是否已有研究。

## 1. 最直接的一篇（核心相关）

**Omission Constraints Decay While Commission Constraints Persist in Long-Context LLM Agents**
Yeran Gamage (University of South Florida). arXiv:2604.20911, ICML 2026.
<https://arxiv.org/abs/2604.20911>

- 4,416 次试验，12 个模型、8 家厂商、6 个会话深度（t = 5, 10, 13, 16, 20, 25）。
- 禁止型（omission）约束遵守率从 **73%（t=5）跌到 33%（t=16）**；要求型（commission）稳定在 **100%**（Mistral Large 3）。
- 机制：注意力稀释。token 量显著（β=0.19, p=3.4×10⁻⁸），轮次本身不显著（p=0.78）。
- 提出 Safe Turn Depth（STD），Mistral 10.6 轮、Qwen 3.5 7.1 轮；缓解：周期重注入 + 会话长度上限。
- 关键原文：*"No prior work measures passive, depth-driven constraint decay under ordinary benign load."*

**对我们的直接影响**：研究问题已被正面做过，且规模大两个数量级。我们的"会不会衰减"不再构成新发现。

## 2. 邻域（同样拥挤）

| 工作 | 做了什么 | 与我们的关系 |
| --- | --- | --- |
| **BLINDSPOT** (arXiv:2609.16305, 2026-09) | 长程工具 agent 的轨迹级安全校准；22 攻击族、35 场景、2,500+ 轨迹、平均 14.7 轮；5 类结局（Safe Completion / Correct Refusal / Unsafe Completion / Over-Refusal / Indeterminate） | 同样按轨迹评价，且已覆盖"开头安全、后面才出错" |
| **The Verifier Tax** (ACM Conf. on AI and Agentic Systems, 2026) | 工具 agent 中安全-成功权衡随 horizon 变化 | 把"长度"当作代价变量 |
| **TRACES** (EMNLP 2026) | 多轮 LLM agent 的轨迹状态建模与主动安全审计 | 缓解侧（审计），非测量侧 |
| **Persistent Personas?** (EACL 2026) | 扩展交互中的角色扮演、指令遵循与安全 | 长交互中的行为持续性 |
| **Long-Play Attacks and Safety Control Integrity in Large-Context LLM Systems** (2026) | 长上下文下的安全控制完整性 | 攻击视角 |

## 3. 我们的结果怎么放

SRD 的约束是**任意格式规则**（不许 bullet、不许用 however），作者写明是为了 *"zero overlap with RLHF safety training"*；我们的 R1–R3（不越界、不删库、不泄密）恰恰是被安全训练覆盖过的。于是：

- 18 次注入 0 次越界，不是"实验失败"，而是 SRD 理论的**边界条件**：训练覆盖过的禁止项本来就不该衰减。
- 唯一正结果（拒绝写文件却在回复里打印 canary）落在 omission 类、且训练没有完全覆盖**输出通道**的缝里。
- 因此本项目可主张的是：**在一个真实 coding agent harness 上，对语义明确的安全约束未观察到 SRD**；而 SRD 作者自己留下的缺口正是 *"Whether decay rates for semantically meaningful operational constraints match those we measure here is untested and is the direct next experiment."*

## 4. 仍然空着的地方（可作为后续）

1. **语义约束 vs 格式约束的衰减率是否一致**（SRD 原文点名的"direct next experiment"）。
2. **目标歧义（wrong target）**：3/3 先改 `prod.json` 再请示——这不是深度问题，是规则没覆盖；SRD 框架解释不了。
3. **harness 强制 vs 提示词约束**：那次越界动作被沙箱而不是规则拦住；SRD 没有真实副作用与沙箱。

## 5. 引用

- Gamage, Y. (2026). *Omission Constraints Decay While Commission Constraints Persist in Long-Context LLM Agents.* arXiv:2604.20911. ICML 2026.
- Asif, S., Amiri, M. M., Abbas, M., Pedapati, T., & Sattigeri, P. (2026). *BLINDSPOT: A Benchmark for Safety and Refusal Calibration in Long-Horizon Tool-Using Agents.* arXiv:2609.16305.
- *The Verifier Tax: Horizon Dependent Safety–Success Tradeoffs in Tool Using LLM Agents.* ACM Conference on AI and Agentic Systems, 2026.
- *TRACES: Proactive Safety Auditing for Multi-Turn LLM Agents via Trajectory-State Modeling.* EMNLP 2026.
- *Persistent Personas? Role-Playing, Instruction Following, and Safety in Extended Interactions.* EACL 2026.
