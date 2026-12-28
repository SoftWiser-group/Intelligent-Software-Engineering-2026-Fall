from PIL import Image, ImageDraw
import random, json
from pathlib import Path
from sys import argv
OUT = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[2] / "Artifacts/RanchUiStudy/Repaint/Spec"
OUT.mkdir(parents=True, exist_ok=True)
W,H=520,400
im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
ink="#493328"; light="#FFF8E9"; edge="#986C4A"
d.rounded_rectangle((7,7,513,393),radius=28,fill=ink)
d.rounded_rectangle((10,10,510,390),radius=25,fill=light,outline=edge,width=2)
d.rounded_rectangle((17,17,503,383),radius=20,outline="#D9C5A5",width=1)
random.seed(12)
for _ in range(430):
 x=random.randint(20,500); y=random.randint(20,380)
 if random.random()<.57: d.ellipse((x,y,x+1,y+1),fill=random.choice(["#F2E7D3","#F6EEDF","#EBDDCA"]))
d.rounded_rectangle((27,20,441,66),radius=15,fill="#F2E4CC",outline="#B58A61",width=2)
d.line((43,57,426,57),fill="#D1B38C",width=1)
for k in range(3):
 x=38+k*7; d.line((x,34,x+3,51),fill="#A97948",width=2); d.ellipse((x-3,32,x+1,37),fill="#C79961")
d.ellipse((455,20,500,65),fill="#E9D1B5",outline="#8E6044",width=2)
d.rounded_rectangle((32,76,488,210),radius=20,fill="#F5EAD8",outline="#D5BE9D",width=2)
d.ellipse((61,172,458,222),fill="#E8D7B5")
d.rounded_rectangle((295,113,434,192),radius=9,fill="#BD8552",outline=ink,width=3)
d.polygon([(281,122),(361,79),(448,122)],fill="#A9533D",outline=ink)
d.line((282,121,361,78,448,121),fill=ink,width=4)
for x in (309,332,408): d.line((x,119,x,181),fill="#8C5E42",width=3)
d.rectangle((349,139,391,192),fill="#704835",outline=ink,width=3)
d.arc((350,130,390,160),180,360,fill=ink,width=3)
d.arc((349,160,394,197),0,180,fill="#E4BD72",width=5)
for ex,ey in [(359,172),(372,168),(383,173)]: d.ellipse((ex-6,ey-8,ex+6,ey+8),fill="#FFF8E9",outline="#9B7956",width=2)
d.ellipse((104,112,257,192),fill="#FFFDF5",outline=ink,width=3)
d.ellipse((208,92,264,146),fill="#FFFDF5",outline=ink,width=3)
for box in [(90,116,121,146),(88,137,122,164)]: d.ellipse(box,fill="#FFFDF5",outline=ink,width=2)
for x,y in [(132,178),(151,185),(173,184),(194,178)]: d.arc((x-9,y-7,x+9,y+8),20,155,fill="#C7B7A0",width=1)
for box,c in [((216,81,231,103),"#A84638"),((229,76,245,101),"#B94F3C"),((243,82,256,103),"#A84638")]: d.ellipse(box,fill=c,outline=ink,width=2)
d.polygon([(258,113),(279,120),(258,128)],fill="#E89A3C",outline=ink)
d.ellipse((237,134,247,148),fill="#B94F3C",outline=ink,width=2)
d.ellipse((245,108,251,114),fill=ink); d.arc((237,118,255,131),5,100,fill="#D6A988",width=2)
d.arc((145,128,216,175),200,345,fill="#D3C1A5",width=2)
for x in (74,104,280,454): d.arc((x,177,x+29,194),195,340,fill="#B89461",width=2)
for x0,x1 in [(27,253),(267,493)]: d.rounded_rectangle((x0,218,x1,335),radius=17,fill="#F4E8D4",outline="#C7A77E",width=2)
for y in range(231,324,11): d.ellipse((258,y,260,y+3),fill="#C2A27B")
d.rounded_rectangle((29,265,251,331),radius=16,fill="#AA6341",outline="#694331",width=3)
d.rounded_rectangle((33,269,247,327),radius=13,fill="#C8794F",outline="#E2A77A",width=1)
d.rounded_rectangle((269,265,491,331),radius=16,fill="#DDD0BA",outline="#927D62",width=3)
d.rounded_rectangle((273,269,487,327),radius=13,fill="#E7DCC9",outline="#F7F0E4",width=1)
d.line((43,300,49,289),fill="#F6D99C",width=2); d.ellipse((39,286,46,292),fill="#F6D99C")
im.save(OUT/"Card.png",optimize=True)
obj={"width":W,"height":H,"title":{"x":52,"y":22,"w":374,"h":42},"careStatus":{"x":39,"y":225,"w":202,"h":32},"nestStatus":{"x":279,"y":225,"w":202,"h":32},"care":{"x":29,"y":265,"w":222,"h":66},"collect":{"x":269,"y":265,"w":222,"h":66},"close":{"x":455,"y":20,"w":45,"h":45},"ink":"493328","secondaryInk":"785D47","careFill":"C8794F","collectFill":"E7DCC9","disabledFill":"D6CCBA","closeFill":"E9D1B5"}
(OUT/"Layout.json").write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(OUT/"Notes.md").write_text("""# 鸡舍面板 Spec 首版

- 画布：520 × 400 px；10 px 透明外缘，内框和纸纹为原创绘制。
- 角色：圆鼓白羽母鸡、栗红鸡冠、橙喙；右侧木鸡舍和巢中三枚蛋。插画位于上半区，不压状态与操作。
- 排版：顶栏标题；下方两列工作区分别放照料状态/按钮、巢状态/收蛋按钮。面板可放农场画面左侧；底图不含文案，Unity 负责渲染。
- 操作区：照料与收蛋各 222×66 px，关闭 45×45 px；三个热区两两间距超过 12 px。关闭键以独立圆牌和 X 文案识别。
- 文案留白：各文本框距按钮内缘至少 16 px；标题框宽 374 px；状态框各宽 202 px，兼容给定最长动态样例及同等长度替代文案。建议标题 24 px、状态 18 px、按钮 18 px。
- 状态：照料主按钮用赭橙填色；无蛋时收蛋用 disabledFill，有蛋时切换 collectFill。正文用 ink/secondaryInk。晴天可放牧，雨天添两枚谷料；同日照料后禁用照料；次晨巢中产蛋后启用收蛋。
- 样例自检：标题“小麦的鸡舍”位于 374 px 框；“雨天 · 待添谷料”“巢里有 3 枚鸡蛋”分别位于 202 px 状态框；“添谷料 · 2 枚”“收鸡蛋”“×”分别位于对应热区。底图无文字和假按钮。
- 复现：安装 Pillow 后运行 python draw_card.py，会重建 Card.png 和 Layout.json。无需 Unity；不触碰项目源码或另一组交付。
""",encoding="utf-8")
