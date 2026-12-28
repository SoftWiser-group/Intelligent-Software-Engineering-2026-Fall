"""Run the daylight surface ablation on one disposable Windows farm."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile


def main():
    project = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=project/"Artifacts/CoastSurfaceStudy")
    parser.add_argument("--player", type=Path, default=project/"Builds/Windows/SproutHarbor.exe")
    parser.add_argument("--images", action="store_true", help="Keep eight small JPEG references")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    log = output/"player.log"
    results = output/"coast-surface.csv"
    # A fresh result folder prevents attributing an old passing CSV to a failed launch.
    if results.exists() or log.exists():
        parser.error("Choose a fresh --output directory")
    with tempfile.TemporaryDirectory(prefix="HarborCoast-") as temp:
        cmd = [str(args.player.resolve()), "-harbor-coast-study", "-harbor-stills", str(output),
               "-harbor-save", str(Path(temp)/"farm.json"), "-screen-width","1280","-screen-height","720",
               "-screen-fullscreen","0","-force-d3d11","-logFile",str(log)]
        if args.images:
            cmd.append("-harbor-coast-images")
        proc = subprocess.run(cmd, cwd=project, timeout=150)
    if not results.exists():
        raise SystemExit(f"No real render results. See {log}")
    with results.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    own_channel = {"soil":"cloud","cheek":"character","river":"river","sprinkler":"finish"}
    expected = {(part,channel) for part in own_channel for channel in own_channel.values()}
    for row in rows:
        if row["disabled"] == own_channel.get(row["part"]):
            print(f'{row["part"]:<10} visible changes {row["changed_ge4"]}/{row["masked_pixels"]}, '
                  f'mean {row["mean_abs_rgb"]}/255, luma P10/P90 '
                  f'{row["on_luma_p10"]}/{row["on_luma_p90"]} -> {row["off_luma_p10"]}/{row["off_luma_p90"]}')
    if (proc.returncode or len(rows) != len(expected) or
            {(r["part"],r["disabled"]) for r in rows} != expected or
            any(r["pass"].lower() != "true" for r in rows) or
            "HARBOR_COAST_SURFACE_PASS" not in log.read_text(encoding="utf-8", errors="replace")):
        raise SystemExit(f"Surface validation failed. See {results} and {log}")
    print(f"PASS 16 real-pixel comparisons: {results}")


if __name__ == "__main__":
    main()
