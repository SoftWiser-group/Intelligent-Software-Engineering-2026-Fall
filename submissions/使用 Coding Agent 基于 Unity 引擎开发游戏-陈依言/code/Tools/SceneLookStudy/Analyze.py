"""Compare registered player captures. Requires Pillow (the project's existing plate dependency)."""
import argparse
import csv
import json
import sys
from itertools import combinations
from pathlib import Path
from statistics import median
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from CompactCaptures import find_capture




def table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def load_image(path, mode="RGB"):
    with Image.open(find_capture(path, exact=True)) as source:
        return source.convert(mode)


def box(row):
    x, y, w, h = (int(row[k]) for k in ("left", "top", "width", "height"))
    return x, y, x+w, y+h


def measure(a, b, mask=None):
    delta = ImageChops.difference(a, b)
    r, g, blue = delta.split()
    hist = ImageChops.lighter(ImageChops.lighter(r, g), blue).histogram(mask)
    pixels = sum(hist)
    if not pixels:
        raise ValueError("Empty subject mask")
    rgb = ImageStat.Stat(a, mask).mean
    mean = sum(ImageStat.Stat(delta, mask).mean) / 3
    changed = 100 * sum(hist[8:]) / pixels
    return dict(pixels=pixels, mean_r=round(rgb[0], 2), mean_g=round(rgb[1], 2),
                mean_b=round(rgb[2], 2), mean_abs_rgb=round(mean, 3),
                changed_8_pct=round(changed, 3), nonidentical=pixels-hist[0],
                above_one=sum(hist[2:]), max_delta=max(i for i, count in enumerate(hist) if count))


def changed(row):
    return row["mean_abs_rgb"] >= 1 and row["changed_8_pct"] >= 10


def font(size):
    for path in ("C:/Windows/Fonts/msyh.ttc", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def plate(folder, looks, labels):
    cell, gap, margin = 600, 10, 20
    with Image.open(find_capture(folder/"farm-storybook.png", exact=True)) as source:
        h = round(cell*source.height/source.width)
    total = cell*len(looks) + gap*(len(looks)-1) + margin*2
    out = Image.new("RGB", (total, 120+2*h+margin), "#f5f0e5")
    draw = ImageDraw.Draw(out)
    for col, label in enumerate(labels):
        x = margin + (cell+gap)*col
        draw.text((x+cell/2, 18), label, font=font(25), anchor="mt", fill="#343e3a")
    for view, title, y in (("farm", "农场全景", 53), ("close", "河畔灶台近景", 87+h)):
        draw.text((margin, y), title, font=font(19), fill="#343e3a", anchor="lt")
        for col, look in enumerate(looks):
            picture = load_image(folder/f"{view}-{look}.png")
            out.paste(picture.resize((cell, h), Image.Resampling.LANCZOS),
                      (margin+(cell+gap)*col, y+27))
    out.save(folder/"scene-looks.jpg", quality=90, subsampling=0, optimize=True)


def finish_plate(folder, regions, subjects):
    columns = ("终末地参考", "关金属反射", "关玻璃反射", "最大像素差 ×6")
    names = {"window": "窗玻璃", "knob": "金属门把", "wood": "木门", "enamel": "锅身正面", "pot": "锅身与锅沿", "skin": "农夫面部"}
    tile_w, tile_h, gap, title, left = 218, 115, 9, 40, 115
    count = sum(len(roles) for roles in subjects.values())
    canvas = Image.new("RGB", (left+4*(tile_w+gap), title+count*(tile_h+gap)+5), "#f5f0e5")
    draw = ImageDraw.Draw(canvas)
    for col, caption in enumerate(columns):
        draw.text((left+col*(tile_w+gap)+tile_w/2, 12), caption, font=font(18), anchor="mt", fill="#343e3a")
    line = 0
    for view, roles in subjects.items():
        original, metal, glass = [load_image(folder/f"{view}-{s}.png") for s in ("on","metal-off","glass-off")]
        difference = ImageChops.lighter(ImageChops.difference(original, metal),
                                        ImageChops.difference(original, glass)).point(lambda v: min(255, v*6))
        for name in roles:
            region = next(r for r in regions if r["view"] == view and r["subject"] == name)
            x0,y0,x1,y1 = box(region)
            w = max(80, 4*(x1-x0))
            h = round(w*tile_h/tile_w)
            cx, cy = (x0+x1)//2, (y0+y1)//2
            crop = (cx-w//2, cy-h//2, cx-w//2+w, cy-h//2+h)
            top = title + line*(tile_h+gap)
            draw.text((left-14, top+tile_h/2), names[name], font=font(18), anchor="rm", fill="#343e3a")
            for col, photo in enumerate((original, metal, glass, difference)):
                x = left+col*(tile_w+gap)
                canvas.paste(photo.crop(crop).resize((tile_w,tile_h), Image.Resampling.NEAREST), (x,top))
                if col == 0:
                    rect = (x+(x0-crop[0])*tile_w/w, top+(y0-crop[1])*tile_h/h,
                            x+(x1-crop[0])*tile_w/w-1, top+(y1-crop[1])*tile_h/h-1)
                    draw.rectangle(rect, outline="#ff447a", width=1)
            line += 1
    canvas.save(folder/"finish-materials.jpg", quality=90, subsampling=0, optimize=True)


def save_difference(path, delta):
    try:
        current = load_image(path)
    except FileNotFoundError:
        pass
    else:
        if current.size == delta.size and not ImageChops.difference(current, delta).getbbox():
            return
    delta.save(path)


def material_study(folder, regions):
    states = table(folder/"finish-camera.csv")
    # The full-pot mask already exists for the close camera. Check camera registration
    # before sharing that independent silhouette with the finish-camera exposures.
    close = next(c for c in table(folder/"camera.csv") if c["view"] == "close" and c["shot"] == "endfield")
    kitchen = next(c for c in states if c["view"] == "finish-kitchen" and c["shot"] == "on")
    for field in ("unity_frame","camera_x","camera_y","camera_z","forward_x","forward_y","forward_z","ortho_size","sun_x","sun_y","sun_z","clock"):
        if close[field] != kitchen[field]:
            raise ValueError("The full-pot silhouette does not register to the material frame: " + field)
    source = next(r for r in regions if r["view"] == "close" and r["subject"] == "pot")
    regions = [*regions, dict(source, view="finish-kitchen", mask="close-pot-mask.png")]
    treatments = ("on", "metal-off", "glass-off", "return")
    subject_roles = {"finish-cottage": {"window": "glass", "knob": "metal", "wood": "matte"},
                     "finish-kitchen": {"enamel": "metal", "pot": "metal", "skin": "matte"}}
    rows, failures = [], []
    for view, roles in subject_roles.items():
        captured = [s for s in states if s["view"] == view]
        if tuple(s["shot"] for s in captured) != treatments:
            raise ValueError(f"Incomplete treatment sequence for {view}")
        original = captured[0]
        for state in captured:
            expected = dict(original, shot=state["shot"])
            if state["shot"] in ("metal-off","glass-off"):
                expected[state["shot"].split("-")[0]] = "0.00000"
            if state != expected:
                failures.append(f"{view}/{state['shot']}: treatment changed another variable")
        photos = {s: load_image(folder/f"{view}-{s}.png") for s in treatments}
        for shot in treatments[1:]:
            effect = shot.split("-")[0]
            delta = ImageChops.difference(photos["on"], photos[shot])
            if shot != "return":
                save_difference(folder/f"{view}-{effect}-delta-x6.png", delta.point(lambda x: min(255, 6*x)))
            whole = measure(photos["on"], photos[shot])
            rows.append(dict(view=view, subject="whole", role="mixed", treatment=shot, **whole))
            if shot == "return" and whole["above_one"]:
                failures.append(f"{view}: restoring finishes did not reproduce original frame")
            for name, role in roles.items():
                region = next(r for r in regions if r["view"] == view and r["subject"] == name)
                bounds = box(region)
                mask = load_image(folder/region.get("mask", f"{view}-{name}-mask.png"), "L")
                count = mask.histogram()[255]
                if count < 64 or count != int(region["visible_px"]):
                    failures.append(f"{view}/{name}: insufficient visible sample ({count})")
                    continue
                data = measure(photos["on"].crop(bounds), photos[shot].crop(bounds), mask)
                rows.append(dict(view=view, subject=name, role=role, treatment=shot, **data))
                if shot != "return" and role == effect:
                    if data["max_delta"] < 4 or data["mean_abs_rgb"] < 1 or data["above_one"] < count*.25:
                        failures.append(f"{view}/{name}: disabling {effect} had too little visible effect")
                elif data["above_one"]:
                    failures.append(f"{view}/{name}: {shot} affected a control region")
    with (folder/"finish-metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    finish_plate(folder, regions, subject_roles)
    return failures


def analyze(folder):
    regions = table(folder/"regions.csv")
    cameras = table(folder/"camera.csv")
    widgets = table(folder/"hud-regions.csv")
    if (folder/"look-order.csv").is_file():
        catalog = table(folder/"look-order.csv")
        looks = tuple(row["id"] for row in catalog)
        labels = [row["label"] for row in catalog]
    else:
        # Archives created before the profile manifest already contain the actual sequence.
        looks = tuple(row["shot"] for row in cameras if row["view"] == "farm" and row["shot"] != "return")
        previous_names = {"storybook": "绘本", "endfield": "终末地参考", "genshin": "原神参考"}
        labels = [previous_names.get(look, look) for look in looks]
    if not looks or looks[0] != "storybook" or len(set(looks)) != len(looks):
        raise ValueError("Invalid captured look catalog")
    sequence = looks + ("return",)
    pairs = tuple(combinations(looks, 2)) + ((looks[0], "return"),)
    light_axes = ("sun_x", "sun_y", "sun_z")
    reference_directions = {r["shot"]: tuple(r[k] for k in light_axes) for r in cameras if r["view"] == "farm"}

    results, failures = [], []

    def require(condition, message):
        if not condition:
            failures.append(message)

    for view in ("farm", "close"):
        shots = {s: load_image(folder/f"{view}-{s}.png") for s in sequence}
        states = [row for row in cameras if row["view"] == view]
        require(tuple(row["shot"] for row in states) == sequence, f"{view}: shot sequence")
        # Some complete profiles art-direct the sun. Camera, pose and time stay locked.
        fixed = [k for k in states[0] if k not in ("shot", "sun_intensity", *light_axes)]
        require(all(row[k] == states[0][k] for row in states for k in fixed), f"{view}: scene registration")
        for row in states:
            direction = tuple(row[k] for k in light_axes)
            require(direction == reference_directions[row["shot"]], f"{view}: inconsistent sun direction for {row['shot']}")
            if row["shot"] in ("storybook", "endfield", "genshin", "return"):
                require(direction == reference_directions["storybook"], f"{view}: original sun direction lost")
        require(states[0]["ripe"] == "12", f"{view}: expected twelve mature plants")
        for a, b in pairs:
            subject_values = {}
            def metric(name, data):
                subject_values[name] = data
                results.append(dict(view=view, subject=name, first=a, second=b, **data))

            metric("whole", measure(shots[a], shots[b]))
            for row in (r for r in regions if r["view"] == view):
                name = row["subject"]
                bounds = box(row)
                mask = load_image(folder/f"{view}-{name}-mask.png", "L")
                count = mask.histogram()[255]
                require(count == int(row["visible_px"]) and count >= 16, f"{view}/{name}: visibility")
                if count:
                    metric(name, measure(shots[a].crop(bounds), shots[b].crop(bounds), mask))
            if b == "return":
                require(subject_values["whole"]["above_one"] == 0, f"{view}: return differs by >1 sRGB level")
            else:
                groups = {"farmer": ("face", "clothing"), "kitchen": ("pot",), "water": ("river",)}
                if view == "farm":
                    groups.update(field=("crop","soil"), cottage=("roof",))
                for group, subjects in groups.items():
                    require(any(name in subject_values and changed(subject_values[name]) for name in subjects),
                            f"{view}/{group}: {a} vs {b} below threshold")
    hud = {s: load_image(folder/f"hud-{s}.png") for s in sequence}
    require(len(widgets) >= 4, "Four stable HUD regions required")
    for a, b in pairs:
        for row in widgets:
            data = measure(hud[a].crop(box(row)), hud[b].crop(box(row)))
            results.append(dict(view="hud", subject=row["widget"], first=a, second=b, **data))
            require(data["above_one"] == 0, f"HUD/{row['widget']}: {a} vs {b} changed")
    with (folder/"scene-look-metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0])
        writer.writeheader()
        writer.writerows(results)
    gpu = table(folder/"gpu.csv")
    paired = {look: [] for look in looks[1:]}
    for rnd in sorted({r["round"] for r in gpu}):
        samples = {r["look"]: float(r["median_gpu_ms"]) for r in gpu if r["round"] == rnd
                   and r["median_gpu_ms"] and int(r["valid_frames"]) >= 12}
        if "storybook" in samples:
            for look in paired:
                if look in samples:
                    paired[look].append(round(samples[look]-samples["storybook"], 4))
    failures.extend(material_study(folder, regions))
    report = dict(status="FAIL" if failures else "PASS", errors=sorted(set(failures)),
                  dimensions=hud["storybook"].size,
                  pixel_method="8-bit sRGB. Changed = max RGB delta >=8. Each object group must have a visible region with >=10% changed pixels and mean absolute RGB delta >=1. Whole-frame return and fixed opaque HUD interiors must agree within 1 level per channel.",
                  material_method="Endfield. Same frame, camera and lighting. Zero only metal or only glass intensity, then restore both. Each intended region needs >=25% of visible pixels changing by >1, a maximum >=4 and mean absolute RGB delta >=1. Cross-material, matte and recovery controls must agree within 1 per channel. Difference images are amplified sixfold.",
                  gpu_method="Whole-player frames with HUD. One balanced round per look, 12 warmup and 24 sampled frames per look. A pair requires at least 12 GPU timestamps per look. Positive delta means slower than storybook.",
                  gpu_paired_delta_ms=paired,
                  gpu_median_paired_delta_ms={k: round(median(v), 4) if v else None for k,v in paired.items()})
    (folder/"results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    plate(folder, looks, labels)
    print(report["status"], *report["errors"], sep="\n")
    return not failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    raise SystemExit(0 if analyze(parser.parse_args().folder) else 2)
