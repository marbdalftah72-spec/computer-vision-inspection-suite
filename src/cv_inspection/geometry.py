"""Geometry primitives: points, boxes, polygons, distances."""
from __future__ import annotations
import math
from dataclasses import dataclass
from .errors import ValidationError

@dataclass(frozen=True)
class Point:
    x: float
    y: float
    def distance_to(self, other: "Point") -> float:
        return math.hypot(self.x-other.x, self.y-other.y)
    def midpoint(self, other: "Point") -> "Point":
        return Point((self.x+other.x)/2, (self.y+other.y)/2)
    def translate(self, dx: float, dy: float) -> "Point":
        return Point(self.x+dx, self.y+dy)
    def to_dict(self): return {"x": self.x, "y": self.y}
    @classmethod
    def from_dict(cls, d): return cls(float(d["x"]), float(d["y"]))

@dataclass(frozen=True)
class BoundingBox:
    x: int; y: int; width: int; height: int
    def __post_init__(self):
        if self.width < 0 or self.height < 0:
            raise ValidationError("box dimensions must be non-negative")
    @property
    def x2(self): return self.x + self.width
    @property
    def y2(self): return self.y + self.height
    @property
    def area(self): return self.width * self.height
    @property
    def perimeter(self): return 2*(self.width+self.height)
    @property
    def center(self): return Point(self.x+self.width/2, self.y+self.height/2)
    @property
    def aspect_ratio(self):
        return self.width/self.height if self.height else float("inf")
    def contains(self, p: Point) -> bool:
        return self.x <= p.x < self.x2 and self.y <= p.y < self.y2
    def intersection(self, other: "BoundingBox") -> "BoundingBox":
        x=max(self.x,other.x); y=max(self.y,other.y)
        x2=min(self.x2,other.x2); y2=min(self.y2,other.y2)
        return BoundingBox(x,y,max(0,x2-x),max(0,y2-y))
    def union(self, other: "BoundingBox") -> "BoundingBox":
        x=min(self.x,other.x); y=min(self.y,other.y)
        return BoundingBox(x,y,max(self.x2,other.x2)-x,max(self.y2,other.y2)-y)
    def iou(self, other: "BoundingBox") -> float:
        inter=self.intersection(other).area
        union=self.area+other.area-inter
        return inter/union if union else 0.0
    def expand(self, margin: int) -> "BoundingBox":
        return BoundingBox(self.x-margin,self.y-margin,self.width+2*margin,self.height+2*margin)
    def clip(self, width: int, height: int) -> "BoundingBox":
        x=max(0,self.x); y=max(0,self.y)
        return BoundingBox(x,y,max(0,min(width,self.x2)-x),max(0,min(height,self.y2)-y))
    def to_dict(self): return {"x":self.x,"y":self.y,"width":self.width,"height":self.height}
    @classmethod
    def from_dict(cls,d): return cls(int(d["x"]),int(d["y"]),int(d["width"]),int(d["height"]))
    @classmethod
    def from_points(cls, points):
        if not points: raise ValidationError("points required")
        xs=[p.x for p in points]; ys=[p.y for p in points]
        return cls(int(min(xs)),int(min(ys)),int(max(xs)-min(xs)+1),int(max(ys)-min(ys)+1))

@dataclass(frozen=True)
class Polygon:
    points: tuple
    def __post_init__(self):
        if len(self.points) < 3: raise ValidationError("polygon needs >=3 points")
    @property
    def area(self) -> float:
        s=0.0; n=len(self.points)
        for i in range(n):
            a=self.points[i]; b=self.points[(i+1)%n]
            s+=a.x*b.y-b.x*a.y
        return abs(s)/2
    @property
    def centroid(self) -> Point:
        return Point(sum(p.x for p in self.points)/len(self.points),
                     sum(p.y for p in self.points)/len(self.points))
    @property
    def perimeter(self) -> float:
        n=len(self.points)
        return sum(self.points[i].distance_to(self.points[(i+1)%n]) for i in range(n))
    @property
    def bounding_box(self): return BoundingBox.from_points(list(self.points))

def angle_degrees(a: Point, b: Point, c: Point) -> float:
    """Angle ABC in degrees."""
    v1=(a.x-b.x,a.y-b.y); v2=(c.x-b.x,c.y-b.y)
    n1=math.hypot(*v1); n2=math.hypot(*v2)
    if n1==0 or n2==0: raise ValidationError("degenerate angle")
    cos=max(-1,min(1,(v1[0]*v2[0]+v1[1]*v2[1])/(n1*n2)))
    return math.degrees(math.acos(cos))

def line_angle_degrees(a: Point, b: Point) -> float:
    return math.degrees(math.atan2(b.y-a.y,b.x-a.x))
