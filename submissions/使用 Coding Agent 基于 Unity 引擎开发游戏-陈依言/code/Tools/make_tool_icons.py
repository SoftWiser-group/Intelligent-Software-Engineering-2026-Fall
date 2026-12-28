"""Draw the small original toolbar icons at 4x; export transparent Unity textures."""
from pathlib import Path
from PIL import Image,ImageDraw
out=Path(__file__).resolve().parents[1]/'Assets/_Game/Resources/Interface'
out.mkdir(parents=True,exist_ok=True)
S=4
ink='#454157'; gold='#efb66e'; paper='#fff0ce'; enamel='#80acd2'; rim='#596d93'; peach='#dd856b'
def make(name):
    im=Image.new('RGBA',(72*S,72*S)); d=ImageDraw.Draw(im)
    def pts(x):return [(int(a*S),int(b*S)) for a,b in x]
    def poly(points,color,edge=ink):
        p=pts(points);d.polygon(p,fill=color)
        if edge:d.line(p+[p[0]],fill=edge,width=2*S,joint='curve')
    def arc(box,a,b,fill,w):d.arc(tuple(int(v*S) for v in box),a,b,fill=fill,width=w*S)
    def oval(box,col,outline=None,w=2):d.ellipse(tuple(int(v*S) for v in box),fill=col,outline=outline,width=w*S)
    def line(points,col,w):d.line(pts(points),fill=col,width=int(w*S),joint='curve')
    if name=='rod':
        line([(18,59),(28,43),(41,27),(53,15),(62,12)],ink,6)
        line([(24,48),(41,27),(53,15),(62,12)],'#c3a56b',2.8)
        line([(17,59),(26,45)],'#d6aa74',4)
        oval((21,39,34,53),'#b07660',ink)
        oval((25,43,30,48),gold)
        line([(62,12),(64,28),(57,41)],rim,1.6)
        oval((51,39,60,52),paper,ink)
        line([(52,46),(59,46)],peach,2.4)
    elif name in ('reed_dace','rainfin','lantern_dace'):
        back, side, fin = {
            'reed_dace': ('#7e9468','#b9bc7f','#b89a60'),
            'rainfin': ('#547888','#81b9ae','#7992b5'),
            'lantern_dace': ('#8a6075','#d89172','#b97481'),
        }[name]
        poly([(25,33),(8,25),(12,37),(8,49),(25,42)],fin)
        poly([(27,31),(35,19),(46,25),(49,31)],back)
        oval((20,25,64,50),side,ink)
        poly([(22,36),(29,43),(47,46),(60,41),(55,47),(45,49),(28,46)],paper,None)
        poly([(40,34),(34,41),(41,43),(47,38)],fin)
        line([(29,33),(36,30),(47,31)],paper,1.4)
        oval((53,33,58,38),ink)
        oval((55,33,57,35),'#fff2d8')
    elif name=='hoe':
        line([(22,51),(54,13)],ink,9);line([(22,50),(54,13)],gold,5)
        poly([(9,43),(18,38),(35,47),(30,55),(21,60),(14,60),(16,54)],'#8397b0');line([(15,44),(28,50)],'#d9e6f2',2)
    elif name=='seed':
        poly([(21,12),(51,12),(46,24),(54,48),(47,60),(22,60),(17,51),(25,24)],paper)
        line([(23,23),(48,23)],'#ae7956',5);oval((28,34,43,50),peach,rim);line([(38,35),(45,29)],rim,3);oval((39,28,49,34),'#83a666')
    elif name=='can':
        arc((7,22,31,43),80,290,ink,5)
        poly([(19,26),(46,26),(47,42),(57,31),(62,34),(53,51),(44,56),(23,56),(18,51)],enamel)
        oval((18,22,46,30),'#bdd2dd',ink);line([(23,49),(39,50)],'#d6e4de',3)
        line([(54,30),(64,35)],ink,5);oval((61,41,66,48),'#759cce');oval((56,48,60,54),'#759cce')
    elif name=='rowcan':
        # Long brass neck and shower rose remain distinct at the 32px shop size.
        arc((4,24,29,47),69,297,ink,5)
        arc((5,25,27,46),95,260,'#bd8861',2)
        poly([(33,43),(53,24),(57,28),(40,53),(33,54)],'#bd874b')
        line([(40,41),(53,28)],'#ffe19a',2)
        poly([(12,30),(39,29),(42,50),(36,56),(18,57),(12,51)],enamel)
        oval((11,25,39,33),'#c7dce0',ink)
        line([(15,46),(16,50),(20,52),(32,51)],'#cbe3e8',2)
        poly([(50,25),(53,18),(62,15),(67,22),(60,31),(54,31)],gold)
        line([(54,22),(61,18)],'#ffebbd',2)
        for x,y in [(58,24),(63,21),(61,26)]:oval((x-1,y-1,x+1,y+1),'#966a4a')
        line([(29,27),(28,21),(19,21),(17,26)],ink,4)
        line([(20,21),(26,21)],'#c49b6f',2)
    elif name=='pick':
        arc((18,13,55,51),180,360,ink,4);oval((19,29,35,45),peach,ink);oval((33,25,48,43),'#e0ac64',ink);oval((42,32,55,45),peach,ink)
        line([(26,31),(29,24)],rim,3);poly([(12,38),(60,38),(54,57),(45,61),(24,59),(17,54)],gold)
        line([(14,42),(57,42)],'#fff0c8',3);line([(26,46),(28,55)],'#b3834c',2);line([(40,46),(40,55)],'#b3834c',2)
    elif name=='radish':
        # A French Breakfast radish: long red shoulder, ivory tip and a curved taproot.
        line([(16,55),(13,60),(9,63),(7,62)],ink,3)
        line([(16,55),(13,60),(9,62)],'#f5d6a8',1.4)
        poly([(38,23),(45,22),(50,25),(52,31),(50,37),(43,45),(28,54),
              (21,57),(16,56),(14,52),(16,45),(23,36),(33,26)],'#fff0d6')
        poly([(38,24),(45,23),(49,26),(51,31),(49,36),(44,41),(38,45),
              (32,46),(27,44),(24,39),(26,34),(34,27)],'#d56369',None)
        poly([(36,28),(41,26),(43,27),(41,29),(34,32),(28,36),(29,33)],'#f08b82',None)
        line([(21,50),(24,47)],'#dfae91',1.2)
        # Two readable leaf lobes and a narrow upright leaf meet at the same crown.
        poly([(43,25),(34,22),(30,18),(32,16),(28,12),(30,10),(36,11),
              (39,15),(41,14),(44,20)],'#9eb36c')
        poly([(44,24),(43,17),(45,13),(44,10),(47,6),(50,5),(51,10),
              (48,17),(46,24)],'#668c60')
        poly([(44,25),(48,18),(52,14),(54,15),(57,11),(63,10),(63,15),
              (60,19),(57,20),(57,22),(50,24),(46,27)],'#80a36c')
        line([(47,23),(56,17)],'#c5ce85',1.4)
        line([(31,35),(36,31)],'#ffc0a5',2)
    elif name=='pumpkin':
        oval((10,27,61,57),'#d98a51',ink);oval((17,23,53,58),'#eca260',ink)
        oval((25,24,45,59),'#f6b36b',ink);poly([(32,25),(31,17),(37,12),(42,14),(37,18),(38,25)],'#8d805c')
        line([(19,36),(18,42)],'#f8ce91',2)
    elif name=='crate':
        poly([(8,28),(34,15),(63,24),(61,50),(35,60),(11,50)],'#be8254')
        poly([(9,27),(35,16),(61,24),(35,36)],'#f2c482')
        poly([(14,28),(34,20),(55,25),(35,32)],'#856655')
        line([(12,34),(35,43),(61,32)],'#e7ac6f',3);line([(13,44),(35,52),(59,42)],'#e7ac6f',3);line([(35,36),(35,57)],ink,2)
        oval((25,22,34,29),peach);oval((34,18,43,26),gold)
    elif name=='home':
        poly([(15,32),(37,16),(57,31),(56,58),(16,58)],paper)
        poly([(9,33),(34,10),(41,12),(63,32),(59,38),(36,21),(13,39)],'#cd785c')
        poly([(27,56),(27,39),(37,35),(42,39),(42,56)],'#8898b2')
        oval((37,45,40,48),gold)
    elif name=='aru':
        oval((9,17,28,37),'#bd8a66',ink);oval((45,17,64,37),'#bd8a66',ink)
        oval((14,21,24,30),'#e9ad8b');oval((49,21,59,30),'#e9ad8b')
        oval((12,19,61,59),'#c59971',ink)
        oval((17,38,37,53),'#f7dab5');oval((33,38,54,53),'#f7dab5')
        oval((24,32,28,38),ink);oval((45,32,49,38),ink)
        poly([(31,39),(40,39),(36,43)],ink);line([(36,43),(36,46)],ink,1)
        line([(23,43),(9,41)],ink,1);line([(23,46),(10,48)],ink,1);line([(49,43),(63,40)],ink,1);line([(49,46),(63,48)],ink,1)
        poly([(22,21),(28,13),(44,13),(50,21)],'#bf7158');line([(21,21),(49,21)],ink,2)
    elif name=='sun':
        for x,y,u,v in [(36,9,36,16),(36,56,36,63),(9,36,16,36),(56,36,63,36),(17,17,22,22),(50,50,56,56),(16,56,22,50),(50,22,56,16)]:line([(x,y),(u,v)],'#d4a359',3)
        oval((22,22,51,51),'#f0c97c','#bd9858',2)
    elif name=='rain':
        cloud=[(14,42)]
        def curve(control1,control2,end):
            x,y=cloud[-1]
            for step in range(1,11):
                t=step/10
                u=1-t
                cloud.append((u**3*x+3*u*u*t*control1[0]+3*u*t*t*control2[0]+t**3*end[0],
                              u**3*y+3*u*u*t*control1[1]+3*u*t*t*control2[1]+t**3*end[1]))
        curve((6,35),(13,23),(24,25))
        curve((26,9),(50,9),(52,27))
        curve((64,25),(66,42),(54,44))
        curve((43,46),(23,46),(14,42))
        poly(cloud,'#c6d9df','#5e758a')
        arc((28,17,48,36),213,286,'#fff1d7',3)
        for x,y in [(23,49),(36,53),(49,48)]:
            line([(x+1,y),(x-2,y+6)],'#5a839d',3.5)
    elif name=='coin':
        oval((11,12,60,60),'#d8ac64','#9f7e47',3);oval((18,17,56,54),'#edca83','#e0b166',3);poly([(37,22),(42,32),(50,36),(40,41),(35,51),(30,41),(22,36),(31,32)],'#fff0b4','#cc9c56')
    im.resize((96,96),Image.Resampling.LANCZOS).save(out/(name+'.png'))
if __name__=='__main__':
    for key in ('hoe','seed','can','rowcan','pick','sun','rain','coin','radish','pumpkin','crate','home','aru','rod','reed_dace','rainfin','lantern_dace'):make(key)
