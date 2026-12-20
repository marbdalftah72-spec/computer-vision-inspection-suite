"""Detection: connected components, blobs, edges, corners, template match."""
from __future__ import annotations
import math
from collections import deque
from dataclasses import dataclass
from .errors import ValidationError
from .geometry import BoundingBox, Point
from .image import GrayImage

@dataclass
class Blob:
    box: BoundingBox; area: int; centroid: Point
    mean_intensity: float=0.0; perimeter: int=0
    @property
    def fill_ratio(self): return self.area/self.box.area if self.box.area else 0
    @property
    def circularity(self):
        return 4*math.pi*self.area/(self.perimeter**2) if self.perimeter else 0
    @property
    def aspect_ratio(self): return self.box.aspect_ratio
    def to_dict(self):
        return {"box":self.box.to_dict(),"area":self.area,"centroid":self.centroid.to_dict(),
                "mean_intensity":self.mean_intensity,"perimeter":self.perimeter,
                "fill_ratio":self.fill_ratio,"circularity":self.circularity}

def connected_components(binary, connectivity=4):
    if connectivity not in (4,8): raise ValidationError("connectivity 4 or 8")
    dirs=[(1,0),(-1,0),(0,1),(0,-1)]
    if connectivity==8: dirs+=[(1,1),(1,-1),(-1,1),(-1,-1)]
    labels=[[0]*binary.width for _ in range(binary.height)]
    components=[]; label=0
    for y in range(binary.height):
        for x in range(binary.width):
            if binary.pixels[y][x]==0 or labels[y][x]: continue
            label+=1; q=deque([(x,y)]); labels[y][x]=label; pts=[]
            while q:
                cx,cy=q.popleft(); pts.append((cx,cy))
                for dx,dy in dirs:
                    nx,ny=cx+dx,cy+dy
                    if 0<=nx<binary.width and 0<=ny<binary.height and labels[ny][nx]==0 and binary.pixels[ny][nx]>0:
                        labels[ny][nx]=label; q.append((nx,ny))
            components.append(pts)
    return labels, components

def find_blobs(binary, source=None, min_area=1, max_area=None):
    _,components=connected_components(binary)
    blobs=[]
    for pts in components:
        if len(pts)<min_area: continue
        if max_area is not None and len(pts)>max_area: continue
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        box=BoundingBox(min(xs),min(ys),max(xs)-min(xs)+1,max(ys)-min(ys)+1)
        centroid=Point(sum(xs)/len(xs),sum(ys)/len(ys))
        mean_i=(sum(source.pixels[y][x] for x,y in pts)/len(pts)) if source else 255.0
        pt_set=set(pts); perimeter=0
        for x,y in pts:
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                if (x+dx,y+dy) not in pt_set: perimeter+=1
        blobs.append(Blob(box,len(pts),centroid,mean_i,perimeter))
    return sorted(blobs,key=lambda b: b.area,reverse=True)

def sobel_edges(image):
    out=[[0]*image.width for _ in range(image.height)]
    for y in range(1,image.height-1):
        for x in range(1,image.width-1):
            p=image.pixels
            gx=(-p[y-1][x-1]+p[y-1][x+1]-2*p[y][x-1]+2*p[y][x+1]-p[y+1][x-1]+p[y+1][x+1])
            gy=(-p[y-1][x-1]-2*p[y-1][x]-p[y-1][x+1]+p[y+1][x-1]+2*p[y+1][x]+p[y+1][x+1])
            out[y][x]=max(0,min(255,int(math.hypot(gx,gy))))
    return GrayImage(out,f"{image.name}-edges")

def edge_density(image,threshold_value=80):
    edges=sobel_edges(image)
    return sum(1 for v in edges.flat() if v>=threshold_value)/edges.size

def find_corners(image,threshold_value=100):
    """Simplified corner response: strong gradients in both axes."""
    corners=[]
    p=image.pixels
    for y in range(1,image.height-1):
        for x in range(1,image.width-1):
            gx=abs(p[y][x+1]-p[y][x-1]); gy=abs(p[y+1][x]-p[y-1][x])
            if gx>threshold_value and gy>threshold_value:
                corners.append(Point(x,y))
    return corners

def template_match(image,template):
    """Naive SSD template matching. Returns (best_point, score 0..1)."""
    if template.width>image.width or template.height>image.height:
        raise ValidationError("template larger than image")
    best=None; best_err=None
    for y in range(image.height-template.height+1):
        for x in range(image.width-template.width+1):
            err=0
            for ty in range(template.height):
                for tx in range(template.width):
                    d=image.pixels[y+ty][x+tx]-template.pixels[ty][tx]
                    err+=d*d
            if best_err is None or err<best_err:
                best_err=err; best=Point(x,y)
    max_err=template.size*255*255
    return best, 1-(best_err/max_err if max_err else 0)

def non_max_suppression(boxes,scores,iou_threshold=0.5):
    if len(boxes)!=len(scores): raise ValidationError("boxes/scores mismatch")
    order=sorted(range(len(boxes)),key=lambda i: scores[i],reverse=True)
    kept=[]
    for i in order:
        if all(boxes[i].iou(boxes[j])<=iou_threshold for j in kept):
            kept.append(i)
    return [boxes[i] for i in kept]

def count_objects(binary,min_area=5):
    return len(find_blobs(binary,min_area=min_area))

def largest_blob(binary,source=None):
    blobs=find_blobs(binary,source=source)
    return blobs[0] if blobs else None
