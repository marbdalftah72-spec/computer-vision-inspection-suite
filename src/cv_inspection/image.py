"""Grayscale image model, synthetic generation, and PGM (P2/P5) I/O.

Images are plain ``list[list[int]]`` rows with values 0..255.  Keeping the
representation dependency-free makes every algorithm in this suite testable
without native libraries, cameras, or binary fixtures.
"""
from __future__ import annotations
import math, random
from dataclasses import dataclass, field
from pathlib import Path
from .errors import ImageFormatError, ValidationError
from .geometry import BoundingBox
from .validation import validate_dimensions

@dataclass
class GrayImage:
    pixels: list
    name: str = "image"
    metadata: dict = field(default_factory=dict)
    def __post_init__(self):
        if not self.pixels or not self.pixels[0]:
            raise ValidationError("image must not be empty")
        w=len(self.pixels[0]); validate_dimensions(w,len(self.pixels))
        for row in self.pixels:
            if len(row)!=w: raise ValidationError("rows must have equal width")
            for v in row:
                if not isinstance(v,int) or not 0<=v<=255:
                    raise ValidationError("pixel values must be ints 0..255")
    @property
    def width(self): return len(self.pixels[0])
    @property
    def height(self): return len(self.pixels)
    @property
    def size(self): return self.width*self.height
    def get(self,x,y):
        if not (0<=x<self.width and 0<=y<self.height): raise IndexError((x,y))
        return self.pixels[y][x]
    def set(self,x,y,value):
        if not 0<=value<=255: raise ValidationError("pixel 0..255")
        self.pixels[y][x]=int(value)
    def copy(self,name=None):
        return GrayImage([row[:] for row in self.pixels], name or self.name, dict(self.metadata))
    def flat(self): return [v for row in self.pixels for v in row]
    def crop(self, box: BoundingBox):
        box=box.clip(self.width,self.height)
        if box.width==0 or box.height==0: raise ValidationError("empty crop")
        return GrayImage([row[box.x:box.x2] for row in self.pixels[box.y:box.y2]],
                         f"{self.name}-crop", dict(self.metadata))
    def roi_mean(self, box: BoundingBox):
        c=self.crop(box); return sum(c.flat())/c.size
    def __eq__(self, other):
        return isinstance(other,GrayImage) and self.pixels==other.pixels
    def to_dict(self):
        return {"name":self.name,"width":self.width,"height":self.height,
                "pixels":self.pixels,"metadata":self.metadata}
    @classmethod
    def from_dict(cls,d): return cls([list(map(int,r)) for r in d["pixels"]],d.get("name","image"),d.get("metadata",{}))
    @classmethod
    def blank(cls,width,height,value=0,name="blank"):
        validate_dimensions(width,height)
        if not 0<=value<=255: raise ValidationError("value 0..255")
        return cls([[value]*width for _ in range(height)],name)
    @classmethod
    def gradient(cls,width,height,horizontal=True,name="gradient"):
        validate_dimensions(width,height)
        if horizontal:
            return cls([[int(255*x/max(1,width-1)) for x in range(width)] for _ in range(height)],name)
        return cls([[int(255*y/max(1,height-1))]*width for y in range(height)],name)
    @classmethod
    def checkerboard(cls,width,height,cell=8,name="checkerboard"):
        if cell<1: raise ValidationError("cell >=1")
        return cls([[255 if ((x//cell)+(y//cell))%2 else 0 for x in range(width)] for y in range(height)],name)
    def draw_rectangle(self,box: BoundingBox,value=255):
        b=box.clip(self.width,self.height)
        for y in range(b.y,b.y2):
            for x in range(b.x,b.x2): self.pixels[y][x]=value
        return self
    def draw_circle(self,cx,cy,radius,value=255):
        if radius<0: raise ValidationError("radius >=0")
        for y in range(self.height):
            for x in range(self.width):
                if math.hypot(x-cx,y-cy)<=radius: self.pixels[y][x]=value
        return self
    def draw_line(self,x1,y1,x2,y2,value=255,thickness=1):
        steps=max(abs(x2-x1),abs(y2-y1),1)
        for i in range(steps+1):
            x=round(x1+(x2-x1)*i/steps); y=round(y1+(y2-y1)*i/steps)
            for dy in range(thickness):
                for dx in range(thickness):
                    if 0<=x+dx<self.width and 0<=y+dy<self.height:
                        self.pixels[y+dy][x+dx]=value
        return self
    def add_noise(self,amount=10,seed=42):
        rng=random.Random(seed)
        out=self.copy(f"{self.name}-noise")
        for y in range(self.height):
            for x in range(self.width):
                out.pixels[y][x]=max(0,min(255,out.pixels[y][x]+rng.randint(-amount,amount)))
        return out
    def save_pgm(self,path,binary=False):
        p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
        if binary:
            header=f"P5\n{self.width} {self.height}\n255\n".encode()
            p.write_bytes(header+bytes(self.flat()))
        else:
            lines=[f"P2",f"{self.width} {self.height}","255"]
            lines += [" ".join(str(v) for v in row) for row in self.pixels]
            p.write_text("\n".join(lines)+"\n",encoding="utf-8")
        return str(p)
    @classmethod
    def load_pgm(cls,path):
        data=Path(path).read_bytes()
        # Tokenise header, honouring # comments.
        header_fields=[]; i=0
        while len(header_fields)<4:
            while i<len(data) and chr(data[i]).isspace(): i+=1
            if i<len(data) and data[i:i+1]==b"#":
                while i<len(data) and data[i:i+1] not in (b"\n",b"\r"): i+=1
                continue
            start=i
            while i<len(data) and not chr(data[i]).isspace(): i+=1
            header_fields.append(data[start:i].decode("ascii",errors="strict"))
        magic=header_fields[0]
        if magic not in ("P2","P5"): raise ImageFormatError(f"unsupported magic {magic!r}")
        width,height,maxval=int(header_fields[1]),int(header_fields[2]),int(header_fields[3])
        validate_dimensions(width,height)
        if maxval!=255: raise ImageFormatError("only maxval 255 supported")
        if magic=="P5":
            i+=1  # single whitespace after header
            raw=data[i:i+width*height]
            if len(raw)<width*height: raise ImageFormatError("truncated P5 data")
            pixels=[list(raw[y*width:(y+1)*width]) for y in range(height)]
        else:
            vals=list(map(int,data[i:].split()))
            if len(vals)<width*height: raise ImageFormatError("truncated P2 data")
            pixels=[vals[y*width:(y+1)*width] for y in range(height)]
        return cls(pixels,Path(path).stem)

def synthetic_part(width=64,height=48,defects=(),background=180,seed=7,name="synthetic-part"):
    """Deterministic synthetic part image with optional planted defects.

    defects: iterable of dicts {kind: rectangle|circle|line, ...}
    """
    img=GrayImage.blank(width,height,background,name)
    # subtle deterministic texture so statistics are non-degenerate
    rng=random.Random(seed)
    for y in range(height):
        for x in range(width):
            img.pixels[y][x]=max(0,min(255,background+rng.randint(-4,4)))
    for d in defects:
        kind=d.get("kind","rectangle"); value=int(d.get("value",30))
        if kind=="rectangle":
            img.draw_rectangle(BoundingBox(int(d["x"]),int(d["y"]),int(d["width"]),int(d["height"])),value)
        elif kind=="circle":
            img.draw_circle(int(d["x"]),int(d["y"]),int(d["radius"]),value)
        elif kind=="line":
            img.draw_line(int(d["x1"]),int(d["y1"]),int(d["x2"]),int(d["y2"]),value,int(d.get("thickness",1)))
        else:
            raise ValidationError(f"unknown defect kind {kind!r}")
    img.metadata["synthetic"]=True; img.metadata["seed"]=seed
    return img

def rgb_to_gray(rows):
    """Convert rows of (r,g,b) tuples to GrayImage via ITU-R BT.601 luma."""
    pixels=[]
    for row in rows:
        out=[]
        for r,g,b in row:
            out.append(max(0,min(255,round(0.299*r+0.587*g+0.114*b))))
        pixels.append(out)
    return GrayImage(pixels,"rgb-converted")
