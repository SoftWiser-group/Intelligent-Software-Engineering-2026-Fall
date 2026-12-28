"""Paint Liqiao's dialogue portrait in the harvest icons' palette."""
from make_ranch_icons import box, draw_icon, scale
from make_wardrobe_icons import silhouette


def liqiao(draw):
    ink, fur, cheek, linen = "#765340","#a67558","#d9af86","#e9cca1"
    shadow, jacket="#4d6678","#6b899a"
    draw.ellipse(box(15,81,83,92),fill="#633f3530")
    silhouette(draw,[(18,80),(24,65),(39,61),(56,61),(74,64),(82,80),(76,87),(22,87)],jacket,shadow,3)
    silhouette(draw,[(40,65),(48,81),(59,65)],linen,shadow,2)
    silhouette(draw,[(35,63),(31,66),(64,85),(73,86),(70,79)],"#9a6f55")
    for x in (18, 64):
        draw.ellipse(box(x,16,x+16,39),fill=fur,outline=ink,width=3*scale)
        draw.ellipse(box(x+4,21,x+13,35),fill="#c38b77")
    draw.rounded_rectangle(box(19,20,78,69),radius=21*scale,fill=fur,outline=ink,width=3*scale)
    draw.ellipse(box(28,45,70,67),fill=linen)
    draw.ellipse(box(32,43,53,59),fill=cheek)
    draw.ellipse(box(47,43,68,59),fill=cheek)
    draw.ellipse(box(43,46,57,55),fill="#63463b")
    draw.ellipse(box(46,47,51,50),fill="#ba8d6c")
    for x in (31,57):
        draw.ellipse(box(x,34,x+11,49),fill="#3a3033")
        draw.ellipse(box(x+2,35,x+6,41),fill="#fff2d4")
        draw.arc(box(x-1,30,x+12,37),179,354,fill=ink,width=2*scale)
    for x in (43,51):
        draw.rounded_rectangle(box(x,59,x+7,67),radius=2*scale,fill="#f6ddba",outline="#a58362",width=scale)
    silhouette(draw,[(26,23),(40,15),(48,12),(46,17),(58,14),(53,21),(43,25)],"#93664e")
    draw.arc(box(28,21,58,36),195,269,fill="#c4906e",width=2*scale)


if __name__ == "__main__":
    draw_icon("liqiao", liqiao)
