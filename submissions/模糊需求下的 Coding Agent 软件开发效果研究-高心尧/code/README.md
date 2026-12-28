# 项目代码与运行配置

[ICAE-EVAL 最终实现版本](https://github.com/Adulas-Moonblade/ICAE-EVAL/tree/cb0d20053b043c231824e9bc941b21697ae90313)

该提交来自公开仓库的 `course` 分支。此版本包含八组实验入口、Oracle relay、Codex 容器运行器、评测与报告导出。安装、模型配置和运行命令见[项目说明](../README.md)。

- [实验入口 `run.sh`](https://github.com/Adulas-Moonblade/ICAE-EVAL/blob/cb0d20053b043c231824e9bc941b21697ae90313/run.sh)
- [分组实验实现](https://github.com/Adulas-Moonblade/ICAE-EVAL/blob/cb0d20053b043c231824e9bc941b21697ae90313/harness/course_experiment.py)
- [Oracle relay](https://github.com/Adulas-Moonblade/ICAE-EVAL/blob/cb0d20053b043c231824e9bc941b21697ae90313/harness/course_oracle.py)
- [评测与报告导出](https://github.com/Adulas-Moonblade/ICAE-EVAL/blob/cb0d20053b043c231824e9bc941b21697ae90313/harness/course_report.py)

## D 组详细需求

下表链接到正式批次中归档的原始 `start.md`。将每份文件复制到实现仓库的 `detailed_prds_oracle/<任务>/start.md`。在实现仓库根目录运行 `sha256sum detailed_prds_oracle/realcode@*/start.md`，即可核对与正式运行记录一致。

| 任务 | 原始输入 | SHA-256 |
| --- | --- | --- |
| `realcode@005` | [start.md](../artifacts/course_exports/20261118-175608-0800f7dc/groups/D/attempt-01-6eb31c54e4e743a190b1ec46e96e97d2/start.md) | `ea1972b0899edee8a735fdac425dbddd319d6423f387b58529039075826c0fa9` |
| `realcode@015` | [start.md](../artifacts/course_exports/20261119-003047-465b6133/groups/D/attempt-01-8248fc0823b6459e887b2c03265e0583/start.md) | `3ae9af561d585cd79056ec98d70c017ef169afd8a0ceaeaed7205e4dbd5c5091` |
| `realcode@026` | [start.md](../artifacts/course_exports/20261118-231456-cd297a79/groups/D/attempt-01-ea6c5cc282b04ac6a1bd47dd4650ae19/start.md) | `93c54824fe6f244dded1074b1e84e2d7dccbb4a775475b65073ddd06327510c3` |
| `realcode@148` | [start.md](../artifacts/course_exports/20261118-221309-94a462f2/groups/D/attempt-01-a6c63f27c1c34f75b2217c6e632469f9/start.md) | `f9673ab9127a62704f53285b7524646ed49708523fccf263afb91d8cb37d53fd` |
| `realcode@258` | [start.md](../artifacts/course_exports/20261118-205457-a63d07b2/groups/D/attempt-01-63539098ef80446184f1587748311fa7/start.md) | `436a18cd02bb3b08266c1ebed41bdd747d9b02105b5ed7a52b5cf29a147277f8` |
