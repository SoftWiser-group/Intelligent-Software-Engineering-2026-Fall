"""Compare registered 1600x900 Windows captures of the cottage before and after an art change."""
import argparse
import csv
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

from Analyze import font, load_image, measure, table


SIZE = (1600, 900)
ROOT = Path(__file__).resolve().parents[2]

# Screen-space polygons on the original player frames. Roof masks avoid the eave silhouette.
ROOF = [(536, 131), (661, 223), (579, 322), (460, 248)]
# The six stones project from the front doorstep toward screen left in the farm camera.
DOORSTEP = [(384, 449), (437, 451), (409, 565), (365, 561)]
ROOF_LEFT = [(377, 170), (498, 130), (420, 246), (323, 272)]
FACADE = {
    "door_panel": (450, 342, 655, 583),
    "window_surround": (1070, 278, 1430, 644),
    "plaster": (865, 370, 1025, 555),
    "foundation": (835, 792, 1195, 897),
}


def registration(before, after, filename, view, shot):
    def state(folder):
        rows = [r for r in table(folder / filename) if r["view"] == view and r["shot"] == shot]
        if len(rows) != 1:
            raise ValueError(f"Missing unique capture metadata for {view}/{shot} in {folder}")
        return {k: v for k, v in rows[0].items() if k != "unity_frame"}

    if state(before) != state(after):
        raise ValueError(f"Camera, lighting or game state differs for {view}/{shot}")


def score(rows, view, part, first, final, area):
    box = Image.new("L", SIZE)
    draw = ImageDraw.Draw(box)
    if isinstance(area, list):
        draw.polygon(area, fill=255)
    else:
        draw.rectangle(area, fill=255)
    bbox = box.getbbox()
    mask = box.crop(bbox)
    a, b = first.crop(bbox), final.crop(bbox)
    values = measure(a, b, mask)

    def edge_strength(pic):
        # Estimate local variation at the source resolution; ignore pairs crossing a mask edge.
        gray = pic.convert("L")
        w, h = gray.size
        total = count = 0
        for dx, dy in [(1, 0), (0, 1)]:
            lo, hi = (0, 0, w-dx, h-dy), (dx, dy, w, h)
            pairs = ImageChops.darker(mask.crop(lo), mask.crop(hi))
            grad = ImageChops.difference(gray.crop(lo), gray.crop(hi))
            stats = ImageStat.Stat(grad, pairs)
            total += stats.sum[0]
            count += stats.count[0]
        return round(total / count, 3)

    rows.append(dict(view=view, region=part, pixels=values["pixels"],
                     mean_abs_rgb=values["mean_abs_rgb"], changed_8_pct=values["changed_8_pct"],
                     edge_luma_before=edge_strength(a), edge_luma_after=edge_strength(b)))


def run(before, after, plate_path, csv_path, released=None, first_pass=None):
    release = released or before
    for source in {release, before, after}:
        if (source / "capture-check.txt").read_text().strip() != "PASS":
            raise ValueError(f"Player capture did not complete: {source}")

    photos, metrics = {}, []
    for frame in ("farm-storybook", "farm-wuthering", "finish-cottage-on"):
        close = frame == "finish-cottage-on"
        view, shot = frame.rsplit("-", 1)
        registration(release, after, "finish-camera.csv" if close else "camera.csv", view, shot)
        a, b = (load_image(folder / (frame + ".png")) for folder in (release, after))
        if a.size != SIZE or b.size != SIZE:
            raise ValueError(f"Expected two 1600x900 captures of {frame}")
        photos[frame] = (a, b)
        regions = FACADE if close else {"roof_sun_pitch": ROOF, "roof_far_pitch": ROOF_LEFT, "doorstep_lane": DOORSTEP,
                                          "river_control": (1300, 167, 1316, 180)}
        for name, area in regions.items():
            score(metrics, frame, name, a, b, area)

    for r in metrics:
        if r["region"] in {"roof_sun_pitch", "roof_far_pitch", "doorstep_lane"} and r["changed_8_pct"] < 10:
            raise ValueError(f"Geometry change is too small to demonstrate in {r['view']}: {r}")
        if r["region"] == "river_control" and r["changed_8_pct"] > 0:
            raise ValueError(f"Unrelated background differs: {r}")
    if first_pass is not None:
        if (first_pass / "capture-check.txt").read_text().strip() != "PASS":
            raise ValueError(f"First pass did not finish: {first_pass}")
        for frame, camera_file, patches in [
            ("finish-cottage-on", "finish-camera.csv",
             {"door_panel": FACADE["door_panel"], "plaster": FACADE["plaster"],
              "window_glass_control": (1279, 382, 1316, 412)}),
            # The large gameplay roof mask includes the lime chimney. Sample only clay here.
            ("farm-wuthering", "camera.csv", {"roof_control": (510, 242, 610, 280),
                                               "doorstep_control": DOORSTEP}),
        ]:
            view, shot = frame.rsplit("-", 1)
            registration(first_pass, after, camera_file, view, shot)
            draft = load_image(first_pass / (frame + ".png"))
            final = photos[frame][1]
            for name, area in patches.items():
                score(metrics, frame + "-first-vs-refined", name, draft, final, area)
                row = metrics[-1]
                if name in ("door_panel", "plaster"):
                    if row["edge_luma_after"] >= row["edge_luma_before"]:
                        raise ValueError(f"Surface detail was not quieter in {name}: {row}")
                elif row["changed_8_pct"] > 0:
                    raise ValueError(f"Unrelated surface changed during the grain adjustment: {row}")
    portraits = []
    for folder in (before, after):
        with Image.open(folder / "cottage-portrait.jpg") as raw:
            if raw.size != SIZE:
                raise ValueError("Expected two native 1600x900 cottage portraits.")
            portraits.append(raw.convert("RGB"))
    # This static scenery sits well clear of the cottage and the rebuilt path.
    # A camera shift or an exposure change invalidates the registered close-ups.
    control = (46, 32, 184, 99)
    if measure(*(pic.crop(control) for pic in portraits))["changed_8_pct"] > 0.1:
        raise ValueError("The background is not registered in the two cottage portraits.")

    grain = table(after / "cottage-grain.csv")[0]
    all_pixels = int(grain["frame_pixels"])
    if int(grain["changed_4"]) < 300 or int(grain["restored_max"]) > 1:
        raise ValueError(f"Missing visible and repeatable grain contribution: {grain}")
    for r in metrics:
        r.update(changed_2_pixels="", changed_4_pixels="", restored_max="")
    metrics.append(dict(view="cottage-portrait-wuthering", region="texture_toggle_full_frame",
                        pixels=all_pixels, mean_abs_rgb=grain["mean_abs_rgb"], changed_8_pct="",
                        edge_luma_before="", edge_luma_after="", changed_2_pixels=grain["changed_2"],
                        changed_4_pixels=grain["changed_4"], restored_max=grain["restored_max"]))

    width, gap, margin = 652, 12, 14
    layout = [
        ("海岸日光 · 农舍近景", portraits, (210, 16, 1450, 861)),
        ("工业日光 · 门窗与墙脚", photos["finish-cottage-on"], (275, 124, 1557, 899)),
        ("海岸日光 · 院落与小径", photos["farm-wuthering"], (100, 44, 1330, 837)),
    ]
    heights = [round(width*(box[3]-box[1])/(box[2]-box[0])) for _, _, box in layout]
    out = Image.new("RGB", (2*width+gap+2*margin, 46+sum(heights)+39*len(layout)), "#f6f2e7")
    draw = ImageDraw.Draw(out)
    ink = "#413b36"
    for col, title in enumerate(("改造前", "改造后")):
        draw.text((margin+col*(gap+width), 8), title, fill=ink, font=font(27))
    top = 46
    for (title, pictures, box), height in zip(layout, heights):
        draw.text((margin, top), title, fill=ink, font=font(18))
        for col, pic in enumerate(pictures):
            image = pic.crop(box).resize((width, height), Image.Resampling.LANCZOS)
            out.paste(image, (margin+col*(gap+width), top+29))
        top += 39+height
    plate_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(plate_path, quality=88, subsampling=1, optimize=True)
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=metrics[0])
        writer.writeheader()
        writer.writerows(metrics)
    for r in metrics:
        print(f"{r['view']} {r['region']}: mean RGB delta {r['mean_abs_rgb']}")
    print(plate_path, out.size, plate_path.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--plate", type=Path, default=ROOT/"Docs/Images/CottageDetail.jpg")
    parser.add_argument("--csv", type=Path, default=ROOT/"Docs/Measurements/CottageDetail.csv")
    parser.add_argument("--released", type=Path, help="Released player frames for the existing farm/facade cameras")
    parser.add_argument("--first-pass", type=Path, help="Previous texture pass on the completed geometry")
    args = parser.parse_args()
    run(args.before, args.after, args.plate, args.csv, args.released, args.first_pass)
