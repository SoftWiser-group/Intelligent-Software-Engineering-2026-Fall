"""Paint the original workwear and raincoat cards for the cottage wardrobe."""
from make_ranch_icons import box, draw_icon, scale


def silhouette(draw, points, fill, ink=None, width=2):
    coords = [(x*scale, y*scale) for x, y in points]
    draw.polygon(coords, fill=fill)
    if ink:
        draw.line(coords + [coords[0]], fill=ink, width=width*scale, joint="curve")


def workwear(draw):
    ink, cloth, lit = "#38575d", "#567c80", "#7ba4a0"
    draw.ellipse(box(15, 80, 81, 90), fill="#513f3033")
    silhouette(draw, [(29,24),(40,15),(55,15),(68,24),(76,31),(70,43),
                      (61,40),(61,66),(34,66),(34,40),(25,43),(20,31)], "#efe0bc", "#9b805c")
    silhouette(draw, [(35,20),(40,18),(44,29),(52,29),(56,18),(61,20),(62,35),
                      (65,58),(67,79),(52,83),(48,66),(44,83),(29,79),(31,58),(34,35)], cloth, ink)
    silhouette(draw, [(35,52),(49,55),(64,52),(65,58),(48,61),(31,58)], "#485f65")
    draw.rounded_rectangle(box(41,37,55,47), radius=2*scale, fill="#699291", outline=ink, width=scale)
    draw.line(box(43,40,53,40), fill=lit, width=scale)
    for x in (37, 56):
        draw.ellipse(box(x,29,x+4,33), fill="#d9af62", outline="#99723e", width=scale)
    draw.line([(33*scale, 78*scale), (43*scale,80*scale)], fill=lit, width=scale)
    draw.line([(53*scale, 80*scale), (64*scale,78*scale)], fill=lit, width=scale)


def oilskin(draw):
    edge, coat, lining = "#845d36", "#d4a054", "#3d5e6b"
    draw.ellipse(box(14, 80, 82, 90), fill="#513f3033")
    silhouette(draw, [(35,25),(40,16),(56,16),(61,25),(69,29),(81,65),(70,71),
                      (62,48),(69,78),(58,83),(38,83),(27,78),(34,48),(26,71),(15,65),
                      (27,29)], coat, edge)
    silhouette(draw, [(40,17),(48,22),(56,17),(62,25),(54,34),(48,30),(42,34),(34,25)], lining, "#314953")
    silhouette(draw, [(15,65),(25,61),(28,69),(25,73),(16,70)], lining)
    silhouette(draw, [(71,61),(81,65),(80,70),(71,73),(68,69)], lining)
    silhouette(draw, [(28,75),(41,78),(55,78),(68,75),(69,79),(58,83),(38,83),(27,79)], lining)
    silhouette(draw, [(44,31),(51,30),(52,78),(46,78)], "#aa753d")
    draw.line(box(45,35,46,76), fill="#efc775", width=scale)
    for x in (32, 54):
        silhouette(draw, [(x,55),(x+11,55),(x+11,66),(x+9,69),(x,68)], "#be8948", edge, 1)
        draw.line(box(x,56,x+11,56), fill="#edbd76", width=2*scale)
    for y in (41, 51, 64):
        draw.ellipse(box(48,y,51,y+3), fill="#fae0a4", outline=edge, width=scale)


if __name__ == "__main__":
    draw_icon("workwear", workwear)
    draw_icon("oilskin", oilskin)
