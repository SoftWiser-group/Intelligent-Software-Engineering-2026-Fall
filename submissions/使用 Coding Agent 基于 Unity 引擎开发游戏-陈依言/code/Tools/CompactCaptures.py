"""Archive direct screenshot files in Sprout Harbor's capture and report directories."""
import argparse
from dataclasses import dataclass
import io
import os
from pathlib import Path
import re
import stat
import struct
import sys
import tempfile

from PIL import Image, TiffImagePlugin, features

ROOT = Path(__file__).resolve().parents[1]
STUDIES = {
    "Artifacts/CanopyStudy", "Artifacts/CanopyStudy/first", "Artifacts/CanopyStudy/repeat",
    "Artifacts/CanopyStudy/extra", "Artifacts/FieldStudy", "Artifacts/FruitStudy",
    "Artifacts/FruitStudy/first-pass", "Artifacts/SceneLookStudy",
    "Artifacts/SceneLookStudy/first-grade", "Artifacts/SceneLookStudy/first-enamel-check",
    "Artifacts/CoastLook/Baseline", "Artifacts/CoastLook/Current", "Artifacts/CoastLook/Final",
    "Artifacts/CottageDetail/Before", "Artifacts/CottageDetail/Final", "Artifacts/CottageDetail/Refined",
    "Artifacts/WaterStudy",
}
VISUAL = {
    "Docs/Images", "Artifacts/FirstPlayable", "Artifacts/HarborMarket", "Artifacts/KitchenCompact",
    "Artifacts/KitchenMarket", "Artifacts/OrchardTrip", "Artifacts/CanopyReferences",
    "Artifacts/ReportBuild/renders", "Artifacts/ReportBuild/media",
}
REPORTS = {"farm-style-study", "field-kitchen", "fruit-study", "orchard-study"}
SUFFIXES = (".png", ".webp", ".jpg", ".jpeg")
ARCHIVE_MARK = "SproutHarbor/CompactCaptures/1 "
DATA_NAME = re.compile(r"(?:^|[-_ ])(?:mask|coverage|roi|delta|depth|labels?|ids?|normals?)(?:[-_ 0-9]|$)", re.I)
ASSET_NAME = re.compile(r"(?:icon|sprite|atlas|texture|normalmap|albedo|roughness|metallic|basecolor)", re.I)


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def allowed_directory(path):
    """Validate the lexical path before looking through any descendant directory."""
    if ".." in path.parts:
        return None
    path = Path(os.path.abspath(path))
    try:
        rel = path.relative_to(ROOT)
    except ValueError:
        return None
    name = rel.as_posix()
    parts = rel.parts
    report = (len(parts) == 4 and parts[:2] == ("Artifacts", "ReportBuild")
              and parts[2] in REPORTS and parts[3] in {"render", "original-render"})
    if name not in STUDIES and name not in VISUAL and not report:
        return None
    current = ROOT
    for part in parts:
        current = current / part
        info = current.lstat()
        if linked(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Capture path contains a link or non-directory: {current}")
    return path


def webp_lossless(path):
    with path.open("rb") as stream:
        head = stream.read(12)
        if len(head) != 12 or head[:4] != b"RIFF" or head[8:] != b"WEBP":
            return False
        end = 8 + struct.unpack_from("<I", head, 4)[0]
        while stream.tell() + 8 <= end:
            chunk = stream.read(8)
            if len(chunk) != 8:
                return False
            kind, length = struct.unpack("<4sI", chunk)
            if kind == b"VP8L":
                return True
            if kind in {b"VP8 ", b"ANIM", b"ANMF"}:
                return False
            stream.seek(length + length % 2, 1)
    return False


def find_capture(path, exact=False):
    """Prefer fresh PNGs. Exact readers accept only PNG and a still lossless WebP."""
    path = Path(path)
    for suffix in SUFFIXES[:2] if exact else SUFFIXES:
        candidate = path.with_suffix(suffix)
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            continue
        if linked(info) or not stat.S_ISREG(info.st_mode):
            continue
        if exact:
            if suffix == ".webp" and not webp_lossless(candidate):
                continue
            if suffix == ".png":
                with candidate.open("rb") as stream:
                    if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                        continue
        return candidate
    raise FileNotFoundError(f"No {'pixel-exact ' if exact else ''}capture for {path}")


def marker(path):
    # EXIF ImageDescription is ASCII. The encoded name also handles non-ASCII filenames.
    return ARCHIVE_MARK + os.fsencode(path.name).hex()


def owned(archive, source):
    try:
        with Image.open(archive) as image:
            return image.getexif().get(270) == marker(source)
    except (OSError, SyntaxError, ValueError):
        return False


def png_chunks(path):
    """Pillow can decode a 16-bit RGB PNG as 8-bit RGB. Inspect IHDR before converting."""
    with path.open("rb") as stream:
        if stream.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"Invalid PNG signature: {path}")
        chunk_types = set()
        depth = 0
        while True:
            header = stream.read(8)
            if len(header) != 8:
                raise ValueError(f"Incomplete PNG: {path}")
            length, kind = struct.unpack(">I4s", header)
            chunk_types.add(kind)
            if kind == b"IHDR":
                data = stream.read(length)
                if len(data) != 13:
                    raise ValueError(f"Invalid PNG header: {path}")
                depth = data[8]
                stream.seek(4, 1)
            else:
                stream.seek(length + 4, 1)
            if kind == b"IEND":
                return depth, chunk_types


def encode(image, fmt, **options):
    with io.BytesIO() as stream:
        image.save(stream, format=fmt, **options)
        return stream.getvalue()


def verify(stream, pixels, fmt):
    with Image.open(stream) as result:
        result.load()
        if result.format != fmt or result.size != pixels.size or getattr(result, "n_frames", 1) != 1:
            raise ValueError(f"{fmt} capture failed format or dimension verification")
        if fmt == "WEBP" and result.convert("RGBA").tobytes() != pixels.tobytes():
            raise ValueError("Lossless WebP verification found a different RGBA pixel")


def fingerprint(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def check_unchanged(path, previous):
    if fingerprint(path.lstat()) != fingerprint(previous):
        raise OSError(f"Capture changed while archiving: {path}")


@dataclass
class Result:
    saving: int
    detail: str


def publish(source, snapshot, archive, payload, pixels, fmt, previous):
    # Write and decode the complete candidate on the destination volume before changing originals.
    with tempfile.NamedTemporaryFile(dir=source.parent, prefix=".capture-", suffix=".tmp",
                                     delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        verify(temp, pixels, fmt)
        check_unchanged(source, snapshot)
        if archive in previous:
            check_unchanged(archive, previous[archive])
            os.replace(temp, archive)
        elif os.name == "nt":
            os.rename(temp, archive)  # Windows refuses to overwrite an existing destination.
        else:
            os.link(temp, archive)
    finally:
        temp.unlink(missing_ok=True)


def compact(source, role, dry_run):
    info = source.lstat()
    if linked(info) or not stat.S_ISREG(info.st_mode) or ASSET_NAME.search(source.stem):
        return Result(0, "protected file")
    previous = {}
    for suffix in SUFFIXES[1:]:
        archive = source.with_suffix(suffix)
        try:
            archived_info = archive.lstat()
        except FileNotFoundError:
            continue
        if (linked(archived_info) or not stat.S_ISREG(archived_info.st_mode)
                or not owned(archive, source)):
            return Result(0, f"name conflict: {archive.name}")
        previous[archive] = archived_info

    depth, chunks = png_chunks(source)
    basic = {b"IHDR", b"IDAT", b"IEND", b"PLTE", b"tRNS"}
    if depth > 8 or chunks - basic - {b"sRGB", b"gAMA", b"pHYs"}:
        return Result(0, "retained source precision or metadata")
    with Image.open(source) as original:
        original.verify()
    with Image.open(source) as original:
        original.load()
        if original.n_frames != 1 or original.mode not in {"1", "L", "LA", "RGB", "RGBA", "P"}:
            return Result(0, "retained source image mode")
        pixels = original.convert("RGBA")
        settings = original.info.copy()

    exact = (role == "exact" or source.parent.relative_to(ROOT).as_posix() in STUDIES
             or DATA_NAME.search(source.stem) or pixels.getchannel("A").getextrema()[0] != 255)
    color = chunks & {b"sRGB", b"gAMA", b"pHYs"}
    options = {}
    if color:
        # Preserve the source for measurements and for nonstandard display transforms.
        if exact or (b"pHYs" in color and "dpi" not in settings):
            return Result(0, "retained source color or density metadata")
        if color & {b"sRGB", b"gAMA"}:
            if settings.get("srgb") != 0 or settings.get("gamma", 0.45455) != 0.45455:
                return Result(0, "retained source display transform")
            from PIL import ImageCms
            profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
            options["icc_profile"] = profile.tobytes()

    exif = Image.Exif()
    exif[270] = marker(source)
    if "dpi" in settings:
        x, y = settings["dpi"]
        exif[282] = TiffImagePlugin.IFDRational(round(x * 10000), 10000)
        exif[283] = TiffImagePlugin.IFDRational(round(y * 10000), 10000)
        exif[296] = 2  # EXIF ResolutionUnit = inch
    options["exif"] = exif.tobytes()
    best_size = info.st_size
    best_archive, best_fmt, best_payload = source, "PNG", None
    if not exact:
        jpeg = encode(pixels.convert("RGB"), "JPEG", quality=87, subsampling=0, optimize=True,
                      dpi=settings.get("dpi", (72, 72)), **options)
        if len(jpeg) < best_size:
            best_archive, best_fmt, best_payload = source.with_suffix(".jpg"), "JPEG", jpeg
            best_size = len(jpeg)
    if features.check("webp"):
        webp = encode(pixels, "WEBP", lossless=True, exact=True, method=4, **options)
        if len(webp) < best_size:
            verify(io.BytesIO(webp), pixels, "WEBP")
            best_archive, best_fmt, best_payload = source.with_suffix(".webp"), "WEBP", webp
            best_size = len(webp)

    before = info.st_size + sum(old.st_size for old in previous.values())
    if best_payload is None and not previous:
        return Result(0, "PNG is smallest")
    if not dry_run:
        if best_payload is not None:
            publish(source, info, best_archive, best_payload, pixels, best_fmt, previous)
        check_unchanged(source, info)
        for archive, old in previous.items():
            if archive != best_archive:
                check_unchanged(archive, old)
                archive.unlink()
        if best_archive != source:
            check_unchanged(source, info)
            source.unlink()
    elif best_payload is not None and best_fmt == "JPEG":
        verify(io.BytesIO(best_payload), pixels, best_fmt)
    return Result(before - best_size, best_archive.name)


def inventory(folder, stems):
    total = 0
    count = 0
    for path in folder.iterdir():
        if path.suffix.lower() not in SUFFIXES or (stems is not None and path.stem not in stems):
            continue
        info = path.lstat()
        if not linked(info) and stat.S_ISREG(info.st_mode):
            total += info.st_size
            count += 1
    return count, total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--role", choices=("visual", "exact"), required=True)
    parser.add_argument("--dry-run", action="store_true", help="measure encoded sizes in memory")
    parser.add_argument("--only", nargs="+", metavar="NAME.png", help="limit to these direct filenames")
    parser.add_argument("--if-supported", action="store_true", help="leave custom capture directories as supplied")
    args = parser.parse_args()
    try:
        folder = allowed_directory(args.directory)
        if folder is None:
            if args.if_supported:
                print(f"Skipped capture archive outside configured directories: {args.directory}")
                return 0
            parser.error("choose a configured Sprout Harbor capture directory or Docs/Images")
        names = set(args.only) if args.only else None
        if names and any(Path(n).name != n or "/" in n or "\\" in n
                         or Path(n).suffix.lower() != ".png" for n in names):
            parser.error("--only accepts direct PNG filenames")
        stems = {Path(n).stem for n in names} if names is not None else None
        count, before = inventory(folder, stems)
        candidates = sorted(p for p in folder.iterdir() if p.suffix.lower() == ".png"
                            and (names is None or p.name in names))
        changed = errors = saving = 0
        for path in candidates:
            try:
                result = compact(path, args.role, args.dry_run)
                if result.saving:
                    changed += 1
                    saving += result.saving
                print(f"{path.name} -> {result.detail} ({result.saving:+d} bytes saved)")
            except (OSError, ValueError, SyntaxError) as error:
                errors += 1
                print(f"{path.name}: {error}", file=sys.stderr)
        after = before - saving if args.dry_run else inventory(folder, stems)[1]
        print(f"{'Dry run' if args.dry_run else 'Archive'}: images={count} png={len(candidates)} "
              f"changed={changed} skipped={len(candidates)-changed-errors} errors={errors} "
              f"before_bytes={before} after_bytes={after} saved_bytes={before-after}")
        return int(errors > 0)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())
