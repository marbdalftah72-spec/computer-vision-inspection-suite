"""Descriptive statistics and process-control helpers (stdlib only)."""
from __future__ import annotations
import math
from collections import Counter
from .errors import ValidationError

def _check(values):
    v=[float(x) for x in values]
    if not v: raise ValidationError("values must not be empty")
    return v
def mean(values): v=_check(values); return sum(v)/len(v)
def median(values):
    v=sorted(_check(values)); n=len(v)
    return v[n//2] if n%2 else (v[n//2-1]+v[n//2])/2
def mode(values):
    c=Counter(_check(values)); return c.most_common(1)[0][0]
def variance(values, sample=False):
    v=_check(values)
    if sample and len(v)<2: raise ValidationError("sample variance needs >=2")
    m=mean(v); return sum((x-m)**2 for x in v)/(len(v)-1 if sample else len(v))
def stdev(values, sample=False): return math.sqrt(variance(values,sample))
def percentile(values, p):
    if not 0<=p<=100: raise ValidationError("percentile 0..100")
    v=sorted(_check(values))
    if len(v)==1: return v[0]
    rank=(p/100)*(len(v)-1); lo=int(math.floor(rank)); hi=int(math.ceil(rank))
    if lo==hi: return v[lo]
    return v[lo]+(v[hi]-v[lo])*(rank-lo)
def quartiles(values): return (percentile(values,25),percentile(values,50),percentile(values,75))
def iqr(values): q1,_,q3=quartiles(values); return q3-q1
def outliers_iqr(values):
    q1,_,q3=quartiles(values); spread=q3-q1
    return [x for x in values if x<q1-1.5*spread or x>q3+1.5*spread]
def z_scores(values):
    v=_check(values); m=mean(v); s=stdev(v)
    return [0.0]*len(v) if s==0 else [(x-m)/s for x in v]
def histogram(values, bins=10):
    v=_check(values)
    if bins<1: raise ValidationError("bins >=1")
    lo,hi=min(v),max(v)
    if lo==hi: return [(lo,hi,len(v))]
    width=(hi-lo)/bins; counts=[0]*bins
    for x in v:
        idx=min(bins-1,int((x-lo)/width)); counts[idx]+=1
    return [(lo+i*width,lo+(i+1)*width,counts[i]) for i in range(bins)]
def summary(values):
    v=_check(values)
    return {"count":len(v),"mean":mean(v),"median":median(v),"min":min(v),"max":max(v),
            "stdev":stdev(v),"q1":percentile(v,25),"q3":percentile(v,75),
            "p95":percentile(v,95),"range":max(v)-min(v)}
def control_limits(values, k=3.0):
    m=mean(values); s=stdev(values)
    return {"center":m,"upper":m+k*s,"lower":m-k*s,"sigma":s}
def process_capability(values, lower_spec, upper_spec):
    if upper_spec<=lower_spec: raise ValidationError("upper_spec > lower_spec")
    m=mean(values); s=stdev(values)
    if s==0: return {"cp":float("inf"),"cpk":float("inf"),"mean":m,"sigma":0.0}
    cp=(upper_spec-lower_spec)/(6*s)
    cpk=min((upper_spec-m)/(3*s),(m-lower_spec)/(3*s))
    return {"cp":cp,"cpk":cpk,"mean":m,"sigma":s}
def defect_rate(defects, inspected):
    if inspected<=0: raise ValidationError("inspected >0")
    if defects<0 or defects>inspected: raise ValidationError("defects in range")
    return defects/inspected
def yield_rate(passed, inspected):
    if inspected<=0: raise ValidationError("inspected >0")
    return passed/inspected
def moving_average(values, window=3):
    v=_check(values)
    if window<1: raise ValidationError("window >=1")
    return [mean(v[max(0,i-window+1):i+1]) for i in range(len(v))]
def correlation(xs, ys):
    x=_check(xs); y=_check(ys)
    if len(x)!=len(y): raise ValidationError("length mismatch")
    mx,my=mean(x),mean(y)
    num=sum((a-mx)*(b-my) for a,b in zip(x,y))
    den=math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))
    return num/den if den else 0.0
def linear_regression(xs, ys):
    x=_check(xs); y=_check(ys)
    if len(x)!=len(y) or len(x)<2: raise ValidationError("need paired >=2")
    mx,my=mean(x),mean(y)
    den=sum((a-mx)**2 for a in x)
    slope=sum((a-mx)*(b-my) for a,b in zip(x,y))/den if den else 0.0
    return {"slope":slope,"intercept":my-slope*mx,"correlation":correlation(x,y)}
