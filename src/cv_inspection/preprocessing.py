"""Preprocessing: threshold, filters, morphology, transforms, histogram."""
from __future__ import annotations
import math
from .errors import ValidationError
from .geometry import BoundingBox
from .image import GrayImage
from .validation import validate_threshold

def threshold(image, value=128, invert=False):
    validate_threshold(value)
    return GrayImage([[255 if ((v>=value) != invert) else 0 for v in row] for row in image.pixels],
                     f"{image.name}-threshold")
def invert(image):
    return GrayImage([[255-v for v in row] for row in image.pixels],f"{image.name}-inverted")
def normalize(image):
    flat=image.flat(); lo,hi=min(flat),max(flat)
    if hi==lo: return image.copy(f"{image.name}-normalized")
    return GrayImage([[round((v-lo)*255/(hi-lo)) for v in row] for row in image.pixels],
                     f"{image.name}-normalized")
def contrast_stretch(image, low_pct=2, high_pct=98):
    from .statistics import percentile
    flat=image.flat(); lo=percentile(flat,low_pct); hi=percentile(flat,high_pct)
    if hi<=lo: return image.copy()
    return GrayImage([[max(0,min(255,round((v-lo)*255/(hi-lo)))) for v in row] for row in image.pixels],
                     f"{image.name}-stretched")
def histogram(image):
    counts=[0]*256
    for v in image.flat(): counts[v]+=1
    return counts
def histogram_equalize(image):
    counts=histogram(image); total=image.size
    cdf=[]; running=0
    for c in counts: running+=c; cdf.append(running)
    cdf_min=next(c for c in cdf if c>0)
    if total==cdf_min: return image.copy()
    lut=[round((cdf[i]-cdf_min)*255/(total-cdf_min)) for i in range(256)]
    return GrayImage([[lut[v] for v in row] for row in image.pixels],f"{image.name}-equalized")
def _kernel_filter(image,kernel):
    k=len(kernel); r=k//2; out=[]
    for y in range(image.height):
        row=[]
        for x in range(image.width):
            total=0.0; weight=0.0
            for ky in range(k):
                for kx in range(k):
                    xx=min(image.width-1,max(0,x+kx-r)); yy=min(image.height-1,max(0,y+ky-r))
                    w=kernel[ky][kx]; total+=image.pixels[yy][xx]*w; weight+=w
            row.append(max(0,min(255,round(total/weight if weight else total))))
        out.append(row)
    return GrayImage(out,f"{image.name}-filtered")
def box_blur(image,size=3):
    if size<1 or size%2==0: raise ValidationError("blur size must be odd >=1")
    return _kernel_filter(image,[[1]*size for _ in range(size)])
def gaussian_blur(image):
    return _kernel_filter(image,[[1,2,1],[2,4,2],[1,2,1]])
def sharpen(image):
    return _kernel_filter(image,[[0,-1,0],[-1,5,-1],[0,-1,0]])
def median_filter(image,size=3):
    if size<1 or size%2==0: raise ValidationError("median size odd >=1")
    r=size//2; out=[]
    for y in range(image.height):
        row=[]
        for x in range(image.width):
            vals=[]
            for yy in range(max(0,y-r),min(image.height,y+r+1)):
                for xx in range(max(0,x-r),min(image.width,x+r+1)):
                    vals.append(image.pixels[yy][xx])
            vals.sort(); row.append(vals[len(vals)//2])
        out.append(row)
    return GrayImage(out,f"{image.name}-median")
def _morph(image,fn):
    out=[]
    for y in range(image.height):
        row=[]
        for x in range(image.width):
            vals=[image.pixels[yy][xx]
                  for yy in range(max(0,y-1),min(image.height,y+2))
                  for xx in range(max(0,x-1),min(image.width,x+2))]
            row.append(fn(vals))
        out.append(row)
    return GrayImage(out,f"{image.name}-morph")
def erode(image): return _morph(image,min)
def dilate(image): return _morph(image,max)
def opening(image): return dilate(erode(image))
def closing(image): return erode(dilate(image))
def flip_horizontal(image):
    return GrayImage([row[::-1] for row in image.pixels],f"{image.name}-fliph")
def flip_vertical(image):
    return GrayImage([row[:] for row in image.pixels[::-1]],f"{image.name}-flipv")
def rotate90(image,clockwise=True):
    if clockwise:
        pixels=[[image.pixels[image.height-1-x][y] for x in range(image.height)] for y in range(image.width)]
    else:
        pixels=[[image.pixels[x][image.width-1-y] for x in range(image.height)] for y in range(image.width)]
    return GrayImage(pixels,f"{image.name}-rot90")
def resize_nearest(image,width,height):
    if width<1 or height<1: raise ValidationError("resize dims >=1")
    return GrayImage([[image.pixels[min(image.height-1,int(y*image.height/height))]
                        [min(image.width-1,int(x*image.width/width))]
                       for x in range(width)] for y in range(height)],f"{image.name}-resized")
def downscale(image,factor=2):
    if factor<1: raise ValidationError("factor >=1")
    return resize_nearest(image,max(1,image.width//factor),max(1,image.height//factor))
def crop(image,box): return image.crop(box)
def pad(image,margin=1,value=0):
    if margin<0: raise ValidationError("margin >=0")
    w=image.width+2*margin
    rows=[[value]*w for _ in range(margin)]
    rows+=[[value]*margin+row[:]+[value]*margin for row in image.pixels]
    rows+=[[value]*w for _ in range(margin)]
    return GrayImage(rows,f"{image.name}-padded")
def brightness(image,delta):
    return GrayImage([[max(0,min(255,v+delta)) for v in row] for row in image.pixels],f"{image.name}-bright")
def gamma_correct(image,gamma=1.0):
    if gamma<=0: raise ValidationError("gamma >0")
    lut=[round(255*((i/255)**gamma)) for i in range(256)]
    return GrayImage([[lut[v] for v in row] for row in image.pixels],f"{image.name}-gamma")
def image_stats(image):
    from .statistics import summary
    return summary(image.flat())
