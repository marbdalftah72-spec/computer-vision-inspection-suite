"""Segmentation: Otsu, adaptive threshold, k-means, region growing."""
from __future__ import annotations
from collections import deque
from .errors import ValidationError
from .image import GrayImage
from .preprocessing import histogram, threshold

def otsu_threshold(image) -> int:
    counts=histogram(image); total=image.size
    sum_all=sum(i*c for i,c in enumerate(counts))
    sum_bg=0; weight_bg=0; best=-1.0; best_t=0
    for t in range(256):
        weight_bg+=counts[t]
        if weight_bg==0: continue
        weight_fg=total-weight_bg
        if weight_fg==0: break
        sum_bg+=t*counts[t]
        mean_bg=sum_bg/weight_bg; mean_fg=(sum_all-sum_bg)/weight_fg
        between=weight_bg*weight_fg*(mean_bg-mean_fg)**2
        if between>best: best=between; best_t=t
    return best_t
def otsu_segment(image,invert=False):
    return threshold(image,otsu_threshold(image)+1,invert=invert)
def adaptive_threshold(image,window=9,offset=5):
    if window<3 or window%2==0: raise ValidationError("window odd >=3")
    r=window//2; out=[]
    # integral image for O(1) window means
    integral=[[0]*(image.width+1) for _ in range(image.height+1)]
    for y in range(image.height):
        row_sum=0
        for x in range(image.width):
            row_sum+=image.pixels[y][x]
            integral[y+1][x+1]=integral[y][x+1]+row_sum
    for y in range(image.height):
        row=[]
        y1,y2=max(0,y-r),min(image.height,y+r+1)
        for x in range(image.width):
            x1,x2=max(0,x-r),min(image.width,x+r+1)
            total=(integral[y2][x2]-integral[y1][x2]-integral[y2][x1]+integral[y1][x1])
            mean=total/((x2-x1)*(y2-y1))
            row.append(255 if image.pixels[y][x]>=mean-offset else 0)
        out.append(row)
    return GrayImage(out,f"{image.name}-adaptive")
def kmeans_segment(image,k=2,iterations=20):
    if k<2 or k>8: raise ValidationError("k 2..8")
    flat=sorted(image.flat())
    centers=[flat[int((i+0.5)*len(flat)/k)] for i in range(k)]
    for _ in range(iterations):
        groups=[[] for _ in range(k)]
        for v in image.flat():
            idx=min(range(k),key=lambda i: abs(v-centers[i])); groups[idx].append(v)
        new=[sum(g)/len(g) if g else centers[i] for i,g in enumerate(groups)]
        if new==centers: break
        centers=new
    order=sorted(range(k),key=lambda i: centers[i])
    rank={old:new for new,old in enumerate(order)}
    scale=255/(k-1)
    pixels=[]
    for row in image.pixels:
        out=[]
        for v in row:
            idx=min(range(k),key=lambda i: abs(v-centers[i]))
            out.append(round(rank[idx]*scale))
        pixels.append(out)
    return GrayImage(pixels,f"{image.name}-kmeans{k}"), sorted(centers)
def region_growing(image,seed_x,seed_y,tolerance=20):
    if not (0<=seed_x<image.width and 0<=seed_y<image.height):
        raise ValidationError("seed out of bounds")
    seed_val=image.pixels[seed_y][seed_x]
    visited=[[False]*image.width for _ in range(image.height)]
    mask=[[0]*image.width for _ in range(image.height)]
    q=deque([(seed_x,seed_y)]); visited[seed_y][seed_x]=True
    while q:
        x,y=q.popleft(); mask[y][x]=255
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            nx,ny=x+dx,y+dy
            if 0<=nx<image.width and 0<=ny<image.height and not visited[ny][nx]:
                visited[ny][nx]=True
                if abs(image.pixels[ny][nx]-seed_val)<=tolerance:
                    q.append((nx,ny))
    return GrayImage(mask,f"{image.name}-region")
def foreground_ratio(binary):
    return sum(1 for v in binary.flat() if v>0)/binary.size
def mask_area(binary): return sum(1 for v in binary.flat() if v>0)
