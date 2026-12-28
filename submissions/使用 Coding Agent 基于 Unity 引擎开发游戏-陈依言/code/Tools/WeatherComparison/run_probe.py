"""Build and run a frozen weather candidate from the current Unity worktree."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


def execute(args, cwd, env, timeout):
    start = time.monotonic()
    result = subprocess.run([str(arg) for arg in args], cwd=cwd, env=env, timeout=timeout,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    elapsed = round(time.monotonic() - start, 2)
    return result.returncode, elapsed


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("scratch", type=Path, help="One disposable build directory, reused across candidates")
    args = parser.parse_args()
    project = args.project.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    scratch = args.scratch.resolve()
    if scratch.is_relative_to(project / "Builds"):
        raise ValueError("Choose a disposable player location outside the normal Builds directory")
    scratch.mkdir(parents=True, exist_ok=True)
    version = (project/"ProjectSettings/ProjectVersion.txt").read_text().splitlines()[0].split(": ")[1]
    editor = project.parent/version/"Editor/Unity.exe"
    player = scratch/"WeatherCandidate.exe"
    here = Path(__file__).resolve().parent
    targets = [(here/"WeatherProbe.cs", project/"Assets/_Game/Validation/WeatherProbe.cs"),
               (here/"WeatherProbeBuild.cs", project/"Assets/_Game/Editor/WeatherProbeBuild.cs")]
    for source, dest in targets:
        if not source.is_file() or dest.exists() or Path(str(dest)+".meta").exists():
            raise RuntimeError(f"Missing probe or occupied destination {dest}")
    env = dict(os.environ)
    env["HARBOR_WEATHER_BUILD"] = str(player)
    env["UPM_CACHE_ROOT"] = str(project.parent/"cache")
    env.setdefault("ProgramData", r"C:\ProgramData")
    env.setdefault("ALLUSERSPROFILE", env["ProgramData"])
    env.setdefault("UPM_GLOBAL_CONFIG_FILE", str(Path(env["ProgramData"])/"Unity/config/upmconfig.toml"))
    env.setdefault("UPM_USER_CONFIG_FILE", str(Path.home()/".upmconfig.toml"))
    build_log = output/"build.log"
    player_log = output/"player.log"
    staged = []
    result = []
    (output/"candidate.txt").write_text(subprocess.check_output(["git","rev-parse","HEAD"],cwd=project,text=True).strip()+"\n")
    try:
        for source, dest in targets:
            shutil.copyfile(source,dest)
            staged.append((dest,hashlib.sha256(source.read_bytes()).hexdigest()))
        code, seconds = execute([editor,"-batchmode","-quit","-projectPath",project,"-buildTarget","StandaloneWindows64",
                                "-executeMethod","SproutHarbor.Editor.WeatherProbeBuild.Windows","-logFile",build_log],project,env,420)
        result.append(f"build exit={code} seconds={seconds}")
        if code or not player.is_file() or "WEATHER_PROBE_BUILD Succeeded errors=0" not in build_log.read_text(encoding="utf-8",errors="replace"):
            raise RuntimeError("Build failed; see "+str(build_log))
        for mode in ("legacy","fresh"):
            target=output if mode=="legacy" else output/"fresh"
            target.mkdir(exist_ok=True)
            player_log=target/"player.log"
            flags=[] if mode=="legacy" else ["-weather-fresh"]
            with tempfile.TemporaryDirectory(prefix="SproutWeatherSave-") as save_dir:
                code, seconds = execute([player,"-weather-compare",*flags,"-weather-out",target,"-harbor-save",Path(save_dir)/"farm.json",
                                         "-force-d3d11","-screen-fullscreen","0","-screen-width","1280","-screen-height","720",
                                         "-logFile",player_log], project,env,360)
                result.append(f"{mode} play exit={code} seconds={seconds}")
                if code or "WEATHER_PROBE_COMPLETE" not in player_log.read_text(encoding="utf-8",errors="replace"):
                    raise RuntimeError("Probe failed; see "+str(player_log))
                observations = json.loads((target/"observations.json").read_text(encoding="utf-8-sig"))
                if observations["status"] != "complete" or len(observations["days"]) != 22:
                    raise RuntimeError("Incomplete 22-day observation")
        result.append("player assembly sha256="+hashlib.sha256((player.parent/(player.stem+"_Data")/"Managed/Assembly-CSharp.dll").read_bytes()).hexdigest())
    finally:
        for dest, expected in staged:
            if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest()==expected:
                dest.unlink()
                Path(str(dest)+".meta").unlink(missing_ok=True)
        (output/"execution.txt").write_text("\n".join(result)+"\n",encoding="utf-8")
        print("\n".join(result),flush=True)


if __name__ == "__main__":
    main()
