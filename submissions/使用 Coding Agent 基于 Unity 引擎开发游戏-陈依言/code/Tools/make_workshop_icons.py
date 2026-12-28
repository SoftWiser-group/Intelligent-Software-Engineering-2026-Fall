"""Paint the four small icons used by the carpenter's stock and recipe cards."""
from make_ranch_icons import box, draw_icon, scale
from make_wardrobe_icons import silhouette


def wood(draw):
    draw.ellipse(box(16,77,80,86),fill="#513f3030")
    edge = "#725840"
    silhouette(draw,[(17,68),(65,34),(71,31),(81,44),(75,54),(31,78),(22,76)],"#b18a66",edge,3)
    silhouette(draw,[(44,57),(36,39),(42,35),(55,50)],"#ab815e",edge,2)
    draw.line(box(22,69,71,43),fill="#dbc39e",width=3*scale)
    draw.ellipse(box(69,32,82,48),fill="#dbc5a1",outline=edge,width=2*scale)
    draw.ellipse(box(72,35,79,45),outline="#b19069",width=scale)


def stones(draw):
    draw.ellipse(box(17,72,83,83),fill="#513f3030")
    silhouette(draw,[(46,59),(53,45),(69,42),(83,55),(79,70),(60,76),(47,69)],"#aa9d89","#878274")
    silhouette(draw,[(15,59),(24,42),(47,39),(59,49),(57,65),(39,75),(20,71)],"#90a5ab","#5b747b",3)
    silhouette(draw,[(20,54),(28,45),(45,43),(46,51),(24,58)],"#bdc6c0")
    silhouette(draw,[(56,64),(64,55),(77,57),(82,68),(76,78),(58,77),(53,71)],"#c8c0b3","#8f918b")


def windfish(draw):
    draw.ellipse(box(15,81,52,89),fill="#513f3030")
    silhouette(draw,[(21,75),(40,75),(49,82),(15,83)],"#a2a597","#777d73")
    silhouette(draw,[(27,76),(26,19),(31,16),(33,75)],"#bc9067","#7e624a")
    silhouette(draw,[(24,20),(68,17),(70,23),(25,27)],"#d5a77f","#7e624a")
    draw.line(box(51,23,53,47),fill="#937861",width=2*scale)
    silhouette(draw,[(60,55),(79,47),(76,58),(82,69),(63,66)],"#729b9e","#4c737a")
    silhouette(draw,[(36,60),(43,52),(53,50),(65,54),(68,61),(61,67),(49,70),(41,68)],"#dd9863","#a06a4b",3)
    draw.ellipse(box(41,55,49,62),fill="#fff0cc")
    draw.ellipse(box(42,57,46,61),fill="#393640")


def workbench(draw):
    draw.ellipse(box(8,76,87,89),fill="#513f3030")
    silhouette(draw,[(18,56),(26,56),(25,80),(18,82)],"#78949a","#4c6970")
    silhouette(draw,[(69,54),(76,53),(77,78),(69,80)],"#78949a","#4c6970")
    silhouette(draw,[(12,48),(67,37),(85,48),(25,61),(12,55)],"#d7a778","#876044",3)
    draw.line(box(20,51,76,42),fill="#f3cda2",width=2*scale)
    silhouette(draw,[(37,48),(53,36),(59,39),(43,51)],"#96704d","#76533c")
    silhouette(draw,[(49,31),(60,24),(71,33),(61,43)],"#64777c","#4b5d61",2)


if __name__ == "__main__":
    for key,fn in (("driftwood",wood),("riverstone",stones),("river_windfish",windfish),("workbench",workbench)):
        draw_icon(key,fn)
