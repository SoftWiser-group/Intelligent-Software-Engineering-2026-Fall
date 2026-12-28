"""Paint the matching furniture icons for the seed stall and bamboo basket."""
from make_ranch_icons import box, draw_icon, scale
from make_wardrobe_icons import silhouette


def planter(draw):
    draw.ellipse(box(11, 73, 84, 88), fill="#513f3030")
    silhouette(draw, [(15,55),(79,55),(72,79),(24,83)], "#b2825a", "#75533f", 3)
    silhouette(draw, [(13,53),(75,48),(82,53),(76,62),(19,66)], "#d4a275", "#75533f")
    draw.line(box(25, 72, 68, 68), fill="#ddad80", width=2*scale)
    for x, y, fill in ((29,44,"#78875e"), (46,43,"#65845f"), (61,44,"#78875e")):
        draw.ellipse(box(x-15, y-1, x+15, y+17), fill=fill, outline="#596747", width=scale)
    for x, y, fill in ((30,31,"#d9aac2"),(46,25,"#cda3d0"),(62,34,"#d8a6bd")):
        for dx, dy in ((-6,0), (0,-5), (5,0), (0,5)):
            draw.ellipse(box(x+dx-7, y+dy-6, x+dx+7, y+dy+6), fill=fill)
        draw.ellipse(box(x-3,y-3,x+3,y+3), fill="#efd7b4")


def bench(draw):
    frame, ink = "#658278", "#4c6158"
    draw.ellipse(box(7,77,89,88), fill="#513f3030")
    for x in (20, 65):
        silhouette(draw, [(x,47),(x+8,47),(x+8,79),(x,81)], frame, ink)
        silhouette(draw, [(x+9,24),(x+17,22),(x+18,68),(x+11,70)], frame, ink)
    for y in (23,34):
        silhouette(draw, [(20,y+2),(76,y-3),(79,y+4),(22,y+9)], "#c89260", "#7b563c")
        draw.line(box(27,y+3,70,y-1), fill="#e0ae7b", width=2*scale)
    silhouette(draw, [(18,48),(76,42),(86,55),(22,64),(12,57)], "#d9a574", "#825940", 3)
    draw.line(box(23,54,77,47), fill="#a97650", width=2*scale)
    draw.line(box(26,58,82,51), fill="#f0bf8a", width=2*scale)
    draw.ellipse(box(46,24,52,29), fill="#f1cf89")


def lantern(draw):
    edge, trim = "#485c54", "#b98b55"
    draw.ellipse(box(22,78,74,88), fill="#513f3030")
    draw.rounded_rectangle(box(30,73,66,84), radius=4*scale, fill="#b6a897", outline="#81766b", width=2*scale)
    silhouette(draw, [(38,72),(44,51),(52,51),(58,72),(60,77),(36,77)], "#67877b", edge)
    draw.arc(box(40,12,56,31), 176, 366, fill=trim, width=4*scale)
    silhouette(draw, [(45,23),(52,23),(68,39),(28,39)], "#69897c", edge)
    silhouette(draw, [(32,39),(64,39),(61,56),(35,56)], "#f4cd7c", edge)
    draw.line(box(41,42,41,53), fill="#fff1c4", width=3*scale)
    draw.line(box(56,41,56,53), fill=trim, width=2*scale)
    draw.line(box(31,55,64,55), fill=trim, width=3*scale)


if __name__ == "__main__":
    draw_icon("wood_planter", planter)
    draw_icon("garden_bench", bench)
    draw_icon("garden_lantern", lantern)
