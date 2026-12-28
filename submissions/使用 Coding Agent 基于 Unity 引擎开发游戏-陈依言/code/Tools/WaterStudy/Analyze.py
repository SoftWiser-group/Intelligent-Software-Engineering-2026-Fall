"""Measure the matched glint captures and paired frame times from a Windows player."""
import argparse
import csv
import re
import statistics
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from CompactCaptures import find_capture

def luma(p):
    return (54*p[0]+183*p[1]+19*p[2])/256

def light(path,offset=0):
    with Image.open(find_capture(path, exact=True)) as source:
        w,h=source.size
        region=source.convert("RGB").crop((int(.67*w)+offset,int(.30*h),int(.90*w)+offset,int(.72*h)))
        pixels = region.get_flattened_data() if hasattr(region, "get_flattened_data") else region.getdata()
        return [luma(pixel) for pixel in pixels]

def analyze(directory, logs):
    for view in ("Bank","Wide"):
        base=light(directory/(view+"-MaskOff-0.png"))
        for label in ("Dialogue","Spec"):
            now=light(directory/(view+"-"+label+"-0.png"))
            later=light(directory/(view+"-"+label+"-1.png"))
            diff=[x-y for x,y in zip(now,base)]
            bright=[x for x in diff if x>2]
            print(f"{view} {label}: area {100*len(bright)/len(base):.2f}%, mean bright lift {statistics.mean(bright) if bright else 0:.2f}/255, temporal MAD {statistics.mean(abs(x-y) for x,y in zip(now,later)):.3f}/255")
            shifted=light(directory/(view+"-"+label+"-2.png"))
            adjacent=light(directory/(view+"-"+label+"-0.png"),1)
            error=statistics.mean(abs(a-(b+c)*.5) for a,b,c in zip(shifted,now,adjacent))
            print(f"{view} {label}: half-pixel pan residual {error:.3f}/255")
        for log in logs:
            lines=re.findall(r"^HARBOR_WATER_PAIR view="+view+r" .*?dialogue=([\d.]+) spec=([\d.]+) delta=([-\d.]+)",log.read_text(encoding="utf-8",errors="replace"),re.M)
            if len(lines)!=6:raise ValueError(f"{log}: expected six {view} pairs, got {len(lines)}")
            column=list(zip(*[tuple(map(float,pair)) for pair in lines]))
            print(f"{view} {log.name}: dialogue {statistics.median(column[0]):.2f}, spec {statistics.median(column[1]):.2f}, paired spec-dialogue {statistics.median(column[2]):+.3f} ms [{min(column[2]):+.3f}, {max(column[2]):+.3f}]")
            gpu = re.findall(r"^HARBOR_WATER_GPU view="+view+r" .*?dialogue=([\d.]+) spec=([\d.]+) nFirst=(\d+) nSecond=(\d+)",log.read_text(encoding="utf-8",errors="replace"),re.M)
            valid = [(float(d),float(s)) for d,s,n,m in gpu if int(n)>0 and int(m)>0]
            if len(valid)==6:
                dg,sg=zip(*valid)
                diffs=[s-d for d,s in valid]
                print(f"{view} GPU {log.name}: dialogue {statistics.median(dg):.3f}, spec {statistics.median(sg):.3f}, paired spec-dialogue {statistics.median(diffs):+.3f} ms [{min(diffs):+.3f}, {max(diffs):+.3f}]")
            else:
                print(f"{view} GPU {log.name}: {len(valid)}/6 valid pairs")

def export_pairs(logs, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    columns = ["run","view","pair","firstDialogue","wallDialogueMs","wallSpecMs","gpuDialogueMs","gpuSpecMs","gpuSamplesFirst","gpuSamplesSecond"]
    with target.open("w",encoding="utf-8",newline="") as dest:
        writer=csv.writer(dest)
        writer.writerow(columns)
        for log in logs:
            records={}
            for line in log.read_text(encoding="utf-8",errors="replace").splitlines():
                marker, _, rest=line.partition(" ")
                if marker not in ("HARBOR_WATER_PAIR","HARBOR_WATER_GPU"):
                    continue
                info=dict(x.split("=",1) for x in rest.split())
                key=(info["view"],int(info["pair"]))
                records.setdefault(key,{})[marker]=info
            if len(records)!=12:
                raise ValueError(f"Incomplete run in {log}")
            for (view,index),record in records.items():
                wall=record["HARBOR_WATER_PAIR"]
                gpu=record["HARBOR_WATER_GPU"]
                writer.writerow([log.stem,view,index,wall["firstDialogue"],wall["dialogue"],wall["spec"],gpu["dialogue"],gpu["spec"],gpu["nFirst"],gpu["nSecond"]])

def comparison(captures, target):
    # Native-resolution crops keep thin marks legible when the comparison is zoomed.
    width, height = 1482, 837
    canvas = Image.new("RGB", (width, height), "#f8f3e9")
    ink = "#253747"
    font = "C:/Windows/Fonts/msyh.ttc"
    title = ImageFont.truetype(font, 29)
    label = ImageFont.truetype(font, 21)
    draw = ImageDraw.Draw(canvas)
    draw.text((28, 14), "芽湾小集  /  河岸碎光实机对照", font=title, fill=ink)
    for column, (variant, name) in enumerate([("Spec","规格先行"),("Dialogue","自然语言")]):
        x = 22 + column * 729
        draw.text((x, 68), name, font=label, fill=ink)
        for row, (scene, text) in enumerate([("Bank","近岸"),("Wide","远景")]):
            y = 103 + row * 366
            with Image.open(find_capture(captures / f"{scene}-{variant}-0.png", exact=True)) as src:
                w, h = src.size
                crop = src.convert("RGB").crop((int(w*.42),int(h*.22),int(w*.42)+718,int(h*.22)+319))
                canvas.paste(crop, (x,y))
            draw.text((x, y+323), text+"  ·  同机位原尺寸局部", font=label, fill=ink)
    target.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(target, quality=92, subsampling=0, optimize=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("captures",type=Path);p.add_argument("logs",type=Path,nargs="+")
    p.add_argument("--figure",type=Path)
    p.add_argument("--csv",type=Path)
    args=p.parse_args();analyze(args.captures,args.logs)
    if args.figure:comparison(args.captures,args.figure)
    if args.csv:export_pairs(args.logs,args.csv)
