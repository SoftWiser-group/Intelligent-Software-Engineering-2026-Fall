from PIL import Image, ImageDraw
from random import Random
from pathlib import Path
from sys import argv
import json
W,H=640,480
rng=Random(19)
im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
d.rounded_rectangle((13,17,631,470),radius=34,fill=(77,59,45,52))
d.rounded_rectangle((8,9,627,462),radius=32,fill="#d9b98f",outline="#91694c",width=2)
d.rounded_rectangle((13,13,622,456),radius=29,fill="#fff8e9",outline="#fbefd9",width=3)
d.rounded_rectangle((22,22,614,447),radius=23,fill="#f8efdc")
for i in range(1550):
 x=rng.randint(26,610); y=rng.randint(25,443); d.ellipse((x,y,x+1,y+1),fill=rng.choice(["#eadbc3","#fdf7e9","#f1e4ce"]))
d.rounded_rectangle((31,27,607,88),radius=17,fill="#f0e2c8",outline="#dfc69f",width=2)
d.arc((40,34,598,81),180,354,fill="#fff8e9",width=2)
d.rounded_rectangle((31,100,257,415),radius=23,fill="#dce8ce",outline="#b4c19e",width=2)
d.ellipse((18,295,164,454),fill="#c7d7a9"); d.ellipse((104,282,287,467),fill="#d2dfb5"); d.ellipse((25,360,275,469),fill="#afc487")
d.ellipse((173,117,221,165),fill="#f5d98b")
for b in [(48,128,83,145),(65,121,101,145)]: d.ellipse(b,fill="#fff8e9")
for x,y,r in [(46,218,20),(235,215,24),(202,197,16)]:
 d.rectangle((x-3,y+10,x+3,y+38),fill="#947957"); d.ellipse((x-r,y-r,x+r,y+r),fill="#9db188"); d.ellipse((x-r+5,y-r+6,x+r-6,y+r-4),fill="#afbf95")
d.rounded_rectangle((48,216,157,339),radius=9,fill="#c98855",outline="#86563f",width=3)
d.polygon([(38,225),(102,178),(168,225)],fill="#a9503b",outline="#7b4136")
d.line((43,222,102,181,163,222),fill="#d98763",width=4)
d.rectangle((65,249,139,260),fill="#f1d39a",outline="#8d5a43",width=2)
for x in range(72,139,12): d.line((x,250,x,259),fill="#ab7750",width=2)
d.ellipse((70,275,136,334),fill="#704c3f",outline="#edc98c",width=5); d.ellipse((77,282,129,329),fill="#986646")
for j in range(6): d.arc((75+j*2,294+j%2*3,131-j*2,335-j%3*2),190,350,fill="#e6bd72",width=3)
for x,y in [(89,300),(105,294),(116,304)]: d.ellipse((x-7,y-10,x+7,y+10),fill="#fff8e9",outline="#cdbd9d",width=1)
d.ellipse((84,324,218,389),fill="#8c805e")
d.ellipse((79,294,219,378),fill="#fffdf6",outline="#aa9a7e",width=3)
d.ellipse((108,313,182,365),fill="#fffaf0",outline="#d9cdbb",width=2)
d.arc((117,322,177,359),195,345,fill="#d6c9b4",width=2); d.arc((124,329,169,360),195,345,fill="#e1d5c2",width=2)
d.ellipse((145,269,207,328),fill="#fffdf6",outline="#aa9a7e",width=3)
d.ellipse((86,352,110,376),fill="#fffdf6",outline="#d8cbb6",width=1); d.ellipse((103,358,127,380),fill="#fffdf6",outline="#d8cbb6",width=1)
for b in [(157,256,171,276),(169,249,185,275),(183,256,197,278)]: d.ellipse(b,fill="#ad4d40",outline="#873b34",width=2)
d.ellipse((182,300,197,316),fill="#b95040",outline="#873b34",width=1)
d.polygon([(197,289),(222,297),(198,306)],fill="#ef9b49",outline="#a96835"); d.line((200,298,215,298),fill="#eab968",width=2)
d.ellipse((185,283,191,289),fill="#38384f"); d.ellipse((177,294,184,299),fill="#edb1a0")
for x in [123,164]: d.line((x,373,x,384),fill="#d78243",width=3); d.line((x-6,384,x+7,384),fill="#d78243",width=3)
d.arc((149,269,197,312),205,290,fill="#e4d8c5",width=2)
for x,y in [(47,175),(236,147),(59,401)]:
 d.line((x,y+12,x+8,y-9),fill="#8c9c70",width=2); d.ellipse((x+1,y-2,x+7,y+3),fill="#b8c890"); d.ellipse((x+7,y-9,x+13,y-4),fill="#b8c890")
for y in range(112,425,10): d.ellipse((272,y,275,y+3),fill="#d8c9ad")
d.rounded_rectangle((289,107,597,156),radius=13,fill="#fffaf0",outline="#eadfc9",width=2)
d.rounded_rectangle((289,262,597,311),radius=13,fill="#fffaf0",outline="#eadfc9",width=2)
d.rounded_rectangle((292,174,600,239),radius=17,fill="#b6c094")
d.rounded_rectangle((289,169,597,234),radius=17,fill="#87986a",outline="#6f8058",width=2); d.arc((296,174,590,229),185,350,fill="#b6c393",width=3)
d.rounded_rectangle((292,329,600,389),radius=17,fill="#d7a466")
d.rounded_rectangle((289,324,597,384),radius=17,fill="#d28b4d",outline="#a96e3c",width=2); d.arc((296,328,590,380),185,350,fill="#edb87c",width=3)
d.ellipse((311,190,341,220),fill="#f4e7c9",outline="#6f8058",width=2)
for i in range(3): d.ellipse((318+i*7,204-(i%2)*4,324+i*7,213-(i%2)*4),fill="#caa35c")
d.ellipse((312,342,340,371),fill="#f9edcf",outline="#ad7444",width=2); d.ellipse((320,348,331,365),fill="#fffaf0",outline="#cfbea0",width=1)
d.ellipse((563,27,607,71),fill="#e4b7a7",outline="#ae7565",width=2); d.arc((568,31,602,66),205,320,fill="#f6dbce",width=2)
for x,y in [(34,75),(597,92),(260,427),(583,424)]:
 d.ellipse((x,y,x+5,y+3),fill="#9eac80"); d.line((x+2,y+1,x+8,y-3),fill="#9eac80",width=1)
base = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[2] / "Artifacts/RanchUiStudy/Repaint/Vibe"
base.mkdir(parents=True, exist_ok=True)
im.save(base/"Card.png",optimize=True)
layout={"width":W,"height":H,"title":{"x":48,"y":36,"w":470,"h":44},"careStatus":{"x":301,"y":112,"w":284,"h":40},"nestStatus":{"x":301,"y":267,"w":284,"h":40},"care":{"x":289,"y":169,"w":308,"h":65},"collect":{"x":289,"y":324,"w":308,"h":60},"close":{"x":563,"y":27,"w":44,"h":44},"ink":"38384F","secondaryInk":"655C69","careFill":"87986A","collectFill":"D28B4D","disabledFill":"D8CFC1","closeFill":"E4B7A7"}
(base/"Layout.json").write_text(json.dumps(layout,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"Created Card.png ({W}x{H}) and Layout.json")
