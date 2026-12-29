"""Course entry point. Verification needs only the Python standard library."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "03_实验代码/实验脚本"
BUNDLED = "06_源码复现记录"


def execute(*command, output=None):
    env = dict(os.environ)
    env.pop("OBSVIEW_OUT", None)
    if output:
        env["OBSVIEW_OUT"] = str(output)
    subprocess.run(command, env=env, check=True)


def verify(folder, render=False, export=False):
    execute(sys.executable, "-B", SCRIPTS / "verify_source.py", folder)
    if (folder / "运行轨迹").is_dir() or folder.name == BUNDLED:
        params = ["verify_diagnosis.py", folder]
        if render:
            params += ["--render"]
        if export:
            params += ["--export"]
        if render:
            execute("bash", SCRIPTS / "check.sh", *params, output=None if folder.name == BUNDLED else folder)
        else:
            execute(sys.executable, "-B", SCRIPTS / params[0], *params[1:])
    else:
        print("已核对新生成的日志。本目录未包含模型轨迹。")


def main():
    parser = argparse.ArgumentParser(description="ObsView 课程实验。默认离线核对报告数据；存在 06_源码复现记录时一并核对。")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--from-source", action="store_true", help="从源码生成 35 份日志并运行本地 Agent 两组对照")
    modes.add_argument("--logs-only", action="store_true", help="只生成测试日志、控制日志和独立事件，不调用模型")
    modes.add_argument("--verify-source", action="store_true", help="核对源码、控制、日志、事件和已有的两组轨迹")
    parser.add_argument("--out", metavar="NAME", help="包根目录下的结果目录名，默认新建 复现输出")
    parser.add_argument("--resume", action="store_true", help="从已核验的日志继续本地模型阶段")
    parser.add_argument("--render", action="store_true", help="用适配器重建并比对已存工具观测")
    parser.add_argument("--export", action="store_true", help="从轨迹导出两张配对 CSV")
    args = parser.parse_args()
    if args.resume and not args.from_source:
        parser.error("--resume 与 --from-source 一起使用")
    if args.out and not (args.from_source or args.logs_only or args.verify_source):
        parser.error("--out 需与 --from-source、--logs-only 或 --verify-source 一起使用")
    if args.logs_only and (args.render or args.export):
        parser.error("仅生成日志时不需要 --render 或 --export")
    if not (args.from_source or args.logs_only or args.verify_source):
        print("【报告数据】", flush=True)
        extra = ["--export"] if args.export else []
        if args.render:
            execute("bash", SCRIPTS / "check.sh", "verify_diagnosis.py", "--render", *extra)
        else:
            execute(sys.executable, "-B", SCRIPTS / "verify_diagnosis.py", *extra)
        if (ROOT / BUNDLED).is_dir():
            print("【从源码生成的独立复现记录】", flush=True)
            verify(ROOT / BUNDLED, args.render)
        return
    name = args.out or (BUNDLED if args.verify_source else "复现输出")
    folder = ROOT / name
    if (not name or folder.parent != ROOT or folder.is_symlink() or name.startswith(".")
            or (name.startswith("0") and not (args.verify_source and name == BUNDLED))):
        parser.error("请指定根目录下的独立结果目录名，例如 复现A")
    if args.verify_source:
        return verify(folder, args.render, args.export)
    if args.resume:
        execute(sys.executable, "-B", SCRIPTS / "verify_source.py", folder)
    else:
        if folder.exists():
            parser.error("输出目录已存在，请给 --out 指定新的目录名，或用 --from-source --resume 继续已生成的日志")
        folder.mkdir()
        execute("bash", SCRIPTS / "offline.sh", "python", "-B", "generate_logs.py", folder, output=folder)
    if args.from_source:
        extra = ["--resume"] if args.resume else []
        print("开始使用新生成的日志运行本地 Agent。两组按任务交替先后顺序。", flush=True)
        execute("bash", SCRIPTS / "local.sh", "diagnosis.py", folder, "--source-run", *extra, output=folder)
        verify(folder, render=True, export=True)
    print(f"结果已保存到 {folder}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
