"""A pegged timber counter with two paneled shutters and slatted side crates.

The unity-space counter top is 1.12 m high. Use model_harbor.py --only Stall
inside the existing workshop to export the one painted mesh.
"""
from pathlib import Path
from runpy import run_path
from mathutils import Vector


def make_stall():
    # Reuse the cottage's beveled timber builder and its metre-space UV conventions.
    craft=run_path(str(Path(__file__).with_name("model_cottage_detail.py")))
    stall=craft["House"]()
    stall.name="StallBase"
    wood=craft["WOOD"]
    umber="825e47"
    oak="a47750"
    honey="bc9368"
    light="d0a778"
    dark_iron="646b65"
    brass="c99b60"
    def timber(a,b,width,depth,col,face=(0,0,1)):
        stall.timber(a,b,width,depth,col,face=face)
    def pin(a,b,r,col,material=wood):
        stall.grain(material,Vector(b)-Vector(a))
        stall.beam(a,b,r,col,n=8)
    def extrude(coords,mapping,thickness,grain,col):
        # A planar cutout with a real sidewall; used for the arched face of each knee brace.
        stall.grain(wood,grain)
        front=[Vector(mapping(u,v)) for u,v in coords]
        delta=Vector(thickness);back=[pt+delta for pt in front]
        middle=sum(front,Vector((0,0,0)))/len(front)
        island={}
        stall.panel(front,col,-delta,island);stall.panel(back,col,delta,island)
        for i in range(len(front)):
            k=(i+1)%len(front)
            edge=front[k]-front[i]
            outward=edge.cross(delta)
            if outward.dot((front[i]+front[k])*.5-middle)<0:outward=-outward
            stall.panel([front[i],front[k],back[k],back[i]],col,outward,island)

    # The foot rails and four chamfered feet leave a visible dark recess below the cabinet.
    for z in (-.57,.57):
        timber((-1.19,.12,z),(1.19,.12,z),.11,.09,umber)
        timber((-1.18,.918,z),(1.18,.918,z),.093,.12,oak)
    for x in (-1.13,1.13):
        timber((x,.12,-.61),(x,.12,.61),.115,.105,umber,face=(1,0,0))
        timber((x,.924,-.61),(x,.924,.61),.12,.13,oak,face=(1,0,0))
    for x in (-1.18,1.18):
        for z in (-.55,.55):
            timber((x,0,z),(x,1.02,z),.161,.173,oak)
            timber((x,.995,z),(x,2.413,z),.113,.122,"a57d54")

    # Two front doors sit inside a fixed face frame, with inset, individually cut boards.
    stall.grain(wood,(1,0,0))
    stall.box((0,.534,-.508),(2.32,.814,.098),"775a48",.02)
    timber((-1.221,.177,-.609),(1.221,.177,-.609),.114,.113,"9c7757")
    timber((-1.221,.891,-.608),(1.221,.891,-.608),.097,.115,oak)
    for x in (-1.11,0,1.11):timber((x,.213,-.611),(x,.861,-.611),.088,.106,umber)
    for sg in (-1,1):
        cx=sg*.55
        for j,col in enumerate(("ac8860","b89368","b28b60","c29b70")):
            x=cx+(j-1.5)*.21
            timber((x,.271,-.593),(x,.824,-.593),.204,.053,col)
        for x in (cx-.467,cx+.467):
            timber((x,.244,-.614),(x,.84,-.614),.086,.085,honey)
        for y in (.285,.796):
            timber((cx-.433,y,-.616),(cx+.433,y,-.616),.083,.088,light)
        for y in (.335,.746):
            timber((cx-.415,y,-.625),(cx+.415,y,-.625),.024,.041,"c79e70")
        # Opposed braces carry the weight back to the hinge sides. Their
        # softened edges, sunk peg shoulders and visible end grain catch the sun.
        a=(cx+sg*.365,.335,-.634)
        b=(cx-sg*.344,.738,-.634)
        timber(a,b,.088,.036,"aa8058")
        for t in (.085,.915):
            px=a[0]+t*(b[0]-a[0]); py=a[1]+t*(b[1]-a[1])
            pin((px,py,-.649),(px,py,-.659),.018,"805f49")
            pin((px,py,-.657),(px,py,-.661),.011,"c7a273")
        # Tapered two-pin strap hinges with proud knuckles, and a bent metal pull.
        for y in (.301,.784):
            outside=cx+sg*.451
            stall.grain(0)
            stall.box((outside-sg*.059,y,-.665),(.154,.037,.020),dark_iron,.008)
            pin((outside+sg*.013,y-.034,-.669),(outside+sg*.013,y+.034,-.669),.017,"858779",0)
            for k in (.030,.110):
                pin((outside-sg*k,y,-.676),(outside-sg*k,y,-.685),.009,brass,0)
        hx=cx-sg*.34
        for y in (.50,.606):pin((hx,y,-.620),(hx,y,-.690),.015,brass,0)
        pin((hx,.50,-.684),(hx,.606,-.684),.018,dark_iron,0)

    # Crate ends are visible in both side bays. Each upper plank has an open capsule
    # handhold. The hole and its cut edge are geometry, leaving the recessed back in view.
    for side in (-1,1):
        rear=side*.975
        timber((rear,.52,-.475),(rear,.52,.475),.71,.028,"765b45",face=(1,0,0))
        x=side*1.119
        for tier in range(2):
            y=.208+tier*.33
            for k,col in enumerate(("af855d","bd956b")):
                timber((x,y+.037+k*.083,-.455),(x,y+.037+k*.083,.455),.072,.047,col,face=(1,0,0))
            mid=y+.222
            for h in (-1,1):
                timber((x,mid+h*.051,-.456),(x,mid+h*.051,.456),.051,.051,"c39c71",face=(1,0,0))
                timber((x,mid,h*.117),(x,mid,h*.456),.057,.051,honey,face=(1,0,0))
            for z in (-.43,.43):
                timber((side*1.147,y-.004,z),(side*1.147,y+.305,z),.059,.042,oak,face=(1,0,0))
        for z in (-.43,.43):
            pin((side*1.16,.465,z),(side*1.173,.465,z),.012,dark_iron,0)
        timber((x,.526,-.495),(x,.526,.495),.025,.108,umber,face=(1,0,0))

    # Back boards close the sheltered side and have narrow seams even without a texture.
    for j in range(7):
        x=(j-3)*.309
        timber((x,.174,.565),(x,.904,.565),.301,.050,("ba956d","ad875e","b78f67")[j%3])
    # Breadboard ends, a shadow line at the apron, and the five separate top boards.
    for z in (-.675,.675):
        timber((-1.25,.979,z),(1.25,.979,z),.083,.085,"a87b53")
    for j,col in enumerate(("d8b384","d3ac7b","dfba89","d6af80","d6b083")):
        z=(j-2)*.296
        timber((-1.177,1.076,z),(1.177,1.076,z),.291,.088,col,face=(0,1,0))
    for x in (-1.251,1.251):
        timber((x,1.076,-.74),(x,1.076,.74),.148,.088,"c89c6b",face=(0,1,0))
        for z in (-.55,0,.55):
            pin((x,1.114,z),(x,1.120,z),.019,oak)
    for x in (-1.19,1.19):
        timber((x,2.372,-.631),(x,2.372,.631),.139,.139,oak,face=(1,0,0))
    for z in (-.55,.55):
        timber((-1.272,2.400,z),(1.272,2.400,z),.14,.135,honey)
    profile=[(0,0),(.365,0),(.365,-.060),(.302,-.081),(.247,-.108),
             (.181,-.157),(.134,-.215),(.099,-.282),(.064,-.343),(0,-.343)]
    for x in (-1.18,1.18):
        inward_x=-1 if x>0 else 1
        for z in (-.55,.55):
            inward_z=-1 if z>0 else 1
            extrude(profile,lambda u,v:(x+inward_x*u,2.338+v,z-.042),(0,0,.084),
                    (inward_x,1,0),oak)
            extrude(profile,lambda u,v:(x-.040,2.311+v,z+inward_z*.78*u),(.080,0,0),
                    (0,1,inward_z),honey)
            # Exposed peg ends cross the post and beam at the brace connections.
            for px,py in ((x,2.115),(x+inward_x*.254,2.353)):
                pin((px,py,z-.058),(px,py,z-.075),.017,umber)
            for pz,py in ((z,2.095),(z+inward_z*.221,2.341)):
                pin((x+inward_x*.058,py,pz),(x+inward_x*.072,py,pz),.015,umber)
    return stall
