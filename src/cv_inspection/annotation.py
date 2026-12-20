"""Annotation: draw defect boxes / labels onto copies of images, ASCII preview."""
from __future__ import annotations
from .image import GrayImage

def draw_box(image,box,value=255,thickness=1):
    out=image.copy(f"{image.name}-annotated")
    for t in range(thickness):
        x1,y1=box.x-t,box.y-t; x2,y2=box.x2-1+t,box.y2-1+t
        for x in range(x1,x2+1):
            if 0<=x<out.width:
                if 0<=y1<out.height: out.pixels[y1][x]=value
                if 0<=y2<out.height: out.pixels[y2][x]=value
        for y in range(y1,y2+1):
            if 0<=y<out.height:
                if 0<=x1<out.width: out.pixels[y][x1]=value
                if 0<=x2<out.width: out.pixels[y][x2]=value
    return out

def annotate_defects(image,defects,value=255):
    out=image.copy(f"{image.name}-annotated")
    for d in defects:
        out=draw_box(out,d.box,value=value,thickness=1)
        cx,cy=int(d.centroid.x),int(d.centroid.y)
        if 0<=cx<out.width and 0<=cy<out.height: out.pixels[cy][cx]=value
    return out

def overlay_mask(image,mask,value=255):
    if image.width!=mask.width or image.height!=mask.height:
        raise ValueError("mask size mismatch")
    return GrayImage([[value if mask.pixels[y][x]>0 else image.pixels[y][x]
                       for x in range(image.width)] for y in range(image.height)],
                     f"{image.name}-overlay")

_ASCII=" .:-=+*#%@"
def ascii_preview(image,width=64):
    if width<4: raise ValueError("width >=4")
    height=max(1,int(image.height*width/image.width*0.5))
    from .preprocessing import resize_nearest
    small=resize_nearest(image,width,height)
    lines=[]
    for row in small.pixels:
        lines.append("".join(_ASCII[min(len(_ASCII)-1,v*len(_ASCII)//256)] for v in row))
    return "\n".join(lines)
