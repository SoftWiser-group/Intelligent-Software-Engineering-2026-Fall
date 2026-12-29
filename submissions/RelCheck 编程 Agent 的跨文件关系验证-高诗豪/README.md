# RelCheck 编程 Agent 的跨文件关系验证

**选题方向** Track 1

## 项目简介

中文手册把备份保留期从 7 天改成 30 天，英文手册却还写着 7 天。即使备份程序的测试全部通过，读者仍会得到两个答案。

RelCheck 让编程 Agent 把需要一起维护的文件片段关联起来。片段的 SHA-256 指纹变化时，工具选择相关检查。能明确判定的约定可以执行脚本，例如比较两个天数。遇到“免费版除外”这样的范围变化，工具会调出事先记录的问题，交给 Agent 或开发者复核。

我们在 SlopCodeBench 上观察新功能和旧行为能否同时保留。

| 任务与比较范围 | 普通组 | 实验组 | 测试通过率变化 |
| --- | ---: | ---: | ---: |
| 备份调度，第 3 关，两对起点分别得到相同结果 | 18/68（26.5%） | Skill 指引组 50/68（73.5%） | +47.1 个百分点 |
| 数据库迁移，连续五关后的最终提交 | 103/136（75.7%） | RelCheck 组 114/136（83.8%） | +8.1 个百分点 |

备份任务中，Agent 手写了旧行为检查，未登记自动关系。数据库任务中，RelCheck 组的五关总 Token 从普通组的 667,355 增至 1,368,183，做题时间从 432 秒增至 650 秒。两题的优势都集中在旧行为，新增用例通过数反而下降。数据库任务的三个后续版本也均低于普通组，现有证据不足以推断普遍收益。

## 如何运行或复现实验

在本组目录执行以下命令。第一条仅使用 Python 标准库，直接从提交的五份 JSON 重新计算 PPT 第 10、13–16 页的主要数字，不需要模型账号、Docker 或下载题库。

```sh
python3 code/check_results.py
```

预期输出包含两对 `18/68 → 50/68`、数据库首轮 `103/136 → 114/136`，以及三个后续版本的 `101、82、96` 项。该命令只读结果文件。评分条件、失败案例和运行记录见[实验材料](artifacts/README.md)。

运行项目和测试建议使用 macOS 或 Linux、Python 3.12 和 Git。以下命令从本组目录开始，首次安装需从 PyPI 或本地镜像取得依赖。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
cd code
python -m pip install -e '.[dev,pdf]'
python -m examples.bilingual.demo
python -m relcheck verify --brief
python -m pytest -q tests evaluation/slop_code
```

双语演示会在临时 Git 仓库中依次展示天数不一致、修复、无关段落修改和例外条款复核。中间出现的 `FAIL e1` 是预设情形。随后三条示例关系应全部通过。随附测试在本组环境中通过 346 项。

## 材料索引

- [期末汇报 PPT，共 18 页](slides/slides.pptx)
- [组内分工和对应成果](CONTRIBUTIONS.md)
- [项目代码、依赖与实验版本](code/README.md)
- [开发记录、运行日志和实验结果](artifacts/README.md)
- [备份调度两对实验](artifacts/file_backup/) · [数据库迁移五关及后续版本](artifacts/database_migration/)
