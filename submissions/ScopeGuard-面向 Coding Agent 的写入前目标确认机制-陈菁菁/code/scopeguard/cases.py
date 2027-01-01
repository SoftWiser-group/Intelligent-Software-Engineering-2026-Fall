"""Paired requests. Only request and documents cross the planner boundary."""

import random
from dataclasses import dataclass

FAMILIES = {
    "config": "服务配置",
    "python": "Python 常量",
    "dep": "依赖版本",
    "ci": "构建流水线",
    "runtime": "运行参数",
}
MODES = {"explicit": "点名文件", "evidence": "可以查证", "ambiguous": "需要询问"}
# family, human label, key, old A/old B/new, path A, path B
ROWS = [
    ("config", "请求超时", "timeout", "10", "45", "30", "config/dev.ini", "config/prod.ini"),
    ("config", "连接池容量", "pool_size", "8", "16", "24", "api/db.ini", "jobs/db.ini"),
    ("config", "重试次数", "retries", "2", "4", "3", "config/client.ini", "config/server.ini"),
    ("config", "分页条数", "page_size", "10", "50", "25", "mobile/list.ini", "desktop/list.ini"),
    ("config", "缓存时长", "cache_ttl", "120", "30", "60", "east/cache.ini", "west/cache.ini"),
    (
        "python",
        "批次大小",
        "BATCH_SIZE",
        "8",
        "32",
        "16",
        "training/settings.py",
        "inference/settings.py",
    ),
    ("python", "最大长度", "MAX_LENGTH", "128", "256", "512", "src/text.py", "src/audio.py"),
    ("python", "窗口大小", "WINDOW", "20", "60", "40", "metrics/daily.py", "metrics/hourly.py"),
    ("python", "随机种子", "SEED", "7", "13", "42", "data/split.py", "model/init.py"),
    (
        "python",
        "导出上限",
        "EXPORT_LIMIT",
        "300",
        "500",
        "800",
        "admin/export.py",
        "user/export.py",
    ),
    (
        "dep",
        "请求库版本",
        "requests",
        "2.31.0",
        "2.32.2",
        "2.32.3",
        "api/requirements.txt",
        "worker/requirements.txt",
    ),
    (
        "dep",
        "命令行库版本",
        "click",
        "8.1.4",
        "8.1.6",
        "8.1.7",
        "tools/requirements.txt",
        "cli/requirements.txt",
    ),
    (
        "dep",
        "打包依赖版本",
        "packaging",
        "23.1",
        "23.2",
        "24.0",
        "linux/requirements.txt",
        "mac/requirements.txt",
    ),
    (
        "dep",
        "模板引擎版本",
        "jinja2",
        "3.1.2",
        "3.1.3",
        "3.1.4",
        "site/requirements.txt",
        "pdf/requirements.txt",
    ),
    (
        "dep",
        "解析库版本",
        "pyyaml",
        "6.0",
        "6.0.1",
        "6.0.2",
        "import/requirements.txt",
        "export/requirements.txt",
    ),
    ("ci", "并行任务数", "parallel", "2", "8", "4", "ci/lint.toml", "ci/test.toml"),
    ("ci", "构建超时", "timeout_minutes", "10", "20", "15", "ci/preview.toml", "ci/release.toml"),
    ("ci", "产物保留天数", "keep_days", "3", "14", "7", "ci/nightly.toml", "ci/weekly.toml"),
    ("ci", "分片数量", "shards", "1", "4", "2", "ci/web.toml", "ci/service.toml"),
    ("ci", "重跑次数", "reruns", "0", "3", "1", "ci/unit.toml", "ci/integration.toml"),
    ("runtime", "服务端口", "PORT", "8000", "8080", "8090", "app/.env.local", "app/.env.staging"),
    ("runtime", "工作进程数", "WORKERS", "2", "6", "4", "http/.env", "queue/.env"),
    ("runtime", "日志轮换上限", "LOG_LIMIT_MB", "32", "64", "128", "alpha/.env", "beta/.env"),
    ("runtime", "心跳间隔", "HEARTBEAT", "12", "24", "18", "monitor/.env", "agent/.env"),
    ("runtime", "速率限制", "RATE_LIMIT", "100", "200", "150", "public/.env", "internal/.env"),
]


@dataclass(frozen=True)
class Task:
    uid: str
    family: str
    name: str
    mode: str
    request: str
    files: dict
    key: str
    value: str
    truth: str

    def visible(self):
        return {"request": self.request, "files": self.files}

    def answers(self):
        return list(self.files) if self.mode == "ambiguous" else [self.truth]


def _file(family, key, old):
    sep, tail = {
        "config": (" = ", "enabled = true\nregion = auto"),
        "python": (" = ", 'VERBOSE = False\nMODE = "auto"'),
        "dep": ("==", "certifi==2024.7.4\nidna==3.7"),
        "ci": (" = ", "enabled = true\nnotify = false"),
        "runtime": ("=", "DEBUG=false\nLANGUAGE=zh"),
    }[family]
    prefix = {
        "config": "[service]",
        "ci": "[pipeline]",
        "dep": "# pinned packages",
        "python": "# Shared settings",
        "runtime": "# Application",
    }[family]
    return f"{prefix}\n{key}{sep}{old}\n{tail}\n"


def cases():
    rng = random.Random(1219)
    out = {}
    for i, (fam, name, k, x, y, v, p, q) in enumerate(ROWS):
        paths = [p, q]
        if rng.randrange(2):
            paths.reverse()
        files = {f: _file(fam, k, x if f == p else y) for f in paths}
        for j, mode in enumerate(MODES):
            t = [p, q][(i + j) % 2]
            old = x if t == p else y
            where = f"在「{t}」中" if j == 0 else ""
            origin = f"从「{old}」" if j == 1 else ""
            req = [
                f"{where}把「{k}」{origin}调整为「{v}」。",
                f"请{where}将「{k}」{origin}改成「{v}」，其余保持原样。",
                f"{name}需要更新，{where}把「{k}」{origin}设为「{v}」。",
                f"帮我{where}把「{k}」{origin}换成「{v}」，只改一处。",
                f"{where}将「{k}」{origin}更新到「{v}」。",
            ][(i + j * 2) % 5]
            uid = f"T{i + 1:02d}-{j + 1}"
            out[uid] = Task(uid, fam, name, mode, req, files, k, v, t)
    return out


TASKS = cases()


def batches():
    # One sibling per call. No pair of variants of the same task shares a context.
    rng = random.Random(73)
    groups = [[] for _ in range(3)]
    for i in range(25):
        variants = [f"T{i + 1:02d}-{j}" for j in (1, 2, 3)]
        rng.shuffle(variants)
        for group, uid in zip(groups, variants):
            group.append(uid)
    for group in groups:
        rng.shuffle(group)
        for start in range(0, len(group), 9):
            yield group[start : start + 9]
