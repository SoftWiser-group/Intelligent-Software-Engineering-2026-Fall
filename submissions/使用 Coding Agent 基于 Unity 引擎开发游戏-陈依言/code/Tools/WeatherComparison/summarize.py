"""Summarize two WeatherProbe evidence directories. Output is UTF-8 JSON on stdout."""
import argparse
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LOOKS = ("storybook", "endfield", "genshin")
WEATHERS = ("sun", "rain")
DATE = re.compile(r"(?:春日\s*\d+|第\s*\d+\s*[天日]|\bday\s*\d+)", re.I)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def read_files(path):
    root = path if path.is_dir() else path.parent
    report_file = root / "observations.json" if path.is_dir() else path
    report = json.loads(report_file.read_text(encoding="utf-8-sig"))
    daily = read_csv(root / "days.csv")
    frames = read_csv(root / "frames.csv")
    if [int(row["day"]) for row in daily] != [day["day"] for day in report["days"]]:
        raise ValueError(f"{root}: days.csv and observations.json contain different days")
    return report, daily, frames


def as_bool(value):
    if value is True or str(value).casefold() == "true":
        return True
    if value is False or str(value).casefold() == "false":
        return False
    return None


def known(kind):
    return bool(kind) and kind not in ("unknown", "unlabelled-wet")


def plots(state):
    if not state:
        return None
    return {
        "A_handwatered": [state["aWet"], state["aNights"]],
        "B_never_handwatered": [state["bWet"], state["bNights"]],
    }


def samples(values):
    clean = sorted(v for v in values if math.isfinite(v) and v > 0)
    if not clean:
        return None
    def rank(p):
        return round(clean[max(0, math.ceil(len(clean) * p) - 1)], 3)
    return [len(clean), rank(.50), rank(.95)]


def by_look(rows):
    groups = defaultdict(lambda: {"wall": [], "cpu": [], "stamps": set()})
    for row in rows:
        if row["weather"] not in WEATHERS or row["look"] not in LOOKS:
            continue
        group = groups[row["look"], row["weather"]]
        if row["real_interval_ms"]:
            group["wall"].append(float(row["real_interval_ms"]))
        stamp = row["unity_frame_start_timestamp"]
        if stamp and row["unity_cpu_frame_ms"] and stamp not in group["stamps"]:
            group["stamps"].add(stamp)
            group["cpu"].append(float(row["unity_cpu_frame_ms"]))
    result = {}
    for look in LOOKS:
        result[look] = {}
        for kind in WEATHERS:
            group = groups.get((look, kind))
            result[look][kind] = (
                {"wall": samples(group["wall"]), "cpu": samples(group["cpu"])} if group else None
            )
    return result


def weather_text(raw):
    # Some HUDs embed the day number in the same Text as the weather.
    # Strip that counter only for counting; the first-four-day rows keep the original.
    return DATE.sub("", raw or "").strip(" \t\r\n·•｜|／/—-：:")


def summarize(path):
    report, daily, frames = read_files(path)
    days = report["days"]
    raw_counts = Counter()
    for day in days:
        hud = day["hud"]
        raw_counts[(hud["kind"], weather_text(hud["wording"]))] += 1
    forecasts = []
    for previous, current in zip(days, days[1:]):
        prediction = previous["home"]["kind"]
        actual = current["hud"]["kind"]
        if (current["day"] == previous["day"] + 1 and known(prediction) and known(actual)):
            forecasts.append((current["day"], prediction == actual))
    known_reload = [
        day for day in days if known(day["hud"]["kind"]) and known(day["hudAfterReload"]["kind"])
    ]
    rain_tests = [d for d in days if d["hud"]["kind"] == "rain" and d["hoedToday"] >= 0]
    unlabelled_tests = [
        d["day"] for d in days if d["hud"]["kind"] != "rain" and d["hoedToday"] >= 0
    ]
    old = report.get("legacyLoaded") or {}
    summary = {
        "status": report.get("status"),
        "device": report.get("device"),
        "resolution": [report.get("width"), report.get("height")],
        "daysSampled": len(days),
        "hudOriginalWordingCounts": [
            {"kind": kind, "wordingExcludingDayCounter": raw, "days": n}
            for (kind, raw), n in raw_counts.most_common()
        ],
        "firstFour": [
            {"day": d["day"], "today": d["hud"]["wording"], "tomorrow": d["home"]["wording"],
             "kind": d["hud"]["kind"], "tomorrowKind": d["home"]["kind"]} for d in days[:4]
        ],
        "tomorrowForecast": {
            "matched": sum(ok for _, ok in forecasts), "judgeable": len(forecasts),
            "consecutivePairs": sum(b["day"] == a["day"] + 1 for a, b in zip(days, days[1:])),
            "mismatchOnDays": [day for day, ok in forecasts if not ok],
        },
        "reload": {
            "farmEqual": sum(as_bool(d["identicalFarmReload"]) is True for d in days),
            "farmTrials": len(days),
            "weatherWordingAndKindEqual": sum(as_bool(d["identicalHudWeatherReload"]) is True for d in known_reload),
            "weatherJudgeable": len(known_reload),
            "bothEqual": sum(as_bool(d["identicalFarmReload"]) is True and
                             as_bool(d["identicalHudWeatherReload"]) is True for d in known_reload),
        },
        "newGroundOnHudRain": {
            "wet": sum(as_bool(d["newTilledWet"]) is True for d in rain_tests),
            "dry": sum(as_bool(d["newTilledWet"]) is False for d in rain_tests),
            "trials": len(rain_tests),
            "testedDays": [d["day"] for d in rain_tests],
            "alsoCheckedOnDaysWithoutExplicitRainLabel": unlabelled_tests,
        },
        "automaticWater": {
            "hudRainAndBWet": sum(d["hud"]["kind"] == "rain" and d["unwateredBObservablyWet"] for d in days),
            "hudRainDays": sum(d["hud"]["kind"] == "rain" for d in days),
            "nonrainLabeledDaysWithBWet": [
                d["day"] for d in days if known(d["hud"]["kind"]) and
                d["hud"]["kind"] != "rain" and d["unwateredBObservablyWet"]
            ],
        },
        "oldSave": {
            "retainedOnInitialLoad": report.get("legacyInputRetained"),
            "loadedCoins": old.get("coins"), "loadedCrop": old.get("legacyCrop"),
            "loadedCropNights": old.get("legacyNights"),
            "daysKeepingOriginalMoneyAndCrop": sum(
                d["before"]["coins"] == 37 and d["before"]["legacyCrop"] == "radish" for d in days
            ),
        },
        "dayOneBeforeHandWater": plots(report.get("day1BeforeHandWater")),
        "firstThreeAfterWork": [
            {"day": d["day"], "weather": d["hud"]["kind"], **plots(d["before"])} for d in days[:3]
        ],
        "screenshots": [s["file"] for s in report.get("shots", [])],
    }
    summary["mode"] = report.get("mode", "legacy")
    if summary["mode"] == "fresh":
        summary.pop("oldSave")
        summary["newGameDefaultsMatched"] = report.get("newGameDefaultsMatched")
    trial = report.get("shippingRegression")
    if trial:
        summary["shippingRegression"] = {
            key: trial.get(key) for key in (
                "status", "failure", "plot", "cropUnitPrice", "extraGrowingNights", "picked",
                "deposited", "queuedAfterReload", "paidOnce", "paymentSurvivesReload", "noSecondPayment",
            )
        }
        summary["shippingRegression"]["coinsAtEachStage"] = {
            key: (trial.get(key) or {}).get("coins")
            for key in ("beforePick", "afterDeposit", "afterFirstRest", "afterPaidReload", "afterSecondReload")
        }
    return summary, by_look(frames)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("briefOutput", type=Path)
    parser.add_argument("specOutput", type=Path)
    args = parser.parse_args()
    result = {}
    both_timings = {}
    for label, location in (("brief", args.briefOutput), ("spec", args.specOutput)):
        result[label], both_timings[label] = summarize(location)
    result["plotValueOrder"] = ["wet", "growthNights"]
    result["timingValueOrder"] = ["validSamples", "p50_ms", "p95_ms"]
    result["timingByLook"] = {
        look: {label: timing[look] for label, timing in both_timings.items()} for look in LOOKS
    }
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
