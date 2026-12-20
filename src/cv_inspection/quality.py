"""Quality scoring, verdict logic, and batch SPC summaries."""
from __future__ import annotations
from .models import Severity
from .statistics import mean, control_limits, defect_rate

SEVERITY_PENALTY={"info":0.01,"minor":0.05,"major":0.18,"critical":0.40}

def score_defects(defects,image_area):
    score=1.0
    for d in defects:
        ratio=d.area_px/max(1,image_area)
        score-=SEVERITY_PENALTY.get(d.severity,0.05)
        score-=min(0.25,ratio*2)
        score-=(1-d.confidence)*0.02
    return max(0.0,min(1.0,score))

def decide_verdict(defects,score,recipe,image_area):
    if not defects:
        return "pass" if score>=recipe.review_score_below else "review"
    fail_rank=Severity(recipe.fail_on_severity).rank
    if any(Severity(d.severity).rank>=fail_rank for d in defects):
        # still respect an explicit allowance for low severities
        if len(defects)>recipe.max_defects_allowed:
            return "fail"
    total_ratio=sum(d.area_px for d in defects)/max(1,image_area)
    if total_ratio>recipe.max_total_defect_ratio: return "fail"
    if len(defects)>recipe.max_defects_allowed and score<recipe.review_score_below:
        return "fail"
    if len(defects)>recipe.max_defects_allowed: return "review"
    return "pass" if score>=recipe.review_score_below else "review"

def batch_quality_summary(results):
    if not results:
        return {"count":0,"passed":0,"failed":0,"review":0,"yield_rate":0.0,
                "defect_rate":0.0,"mean_score":0.0,"total_defects":0}
    passed=sum(1 for r in results if r.verdict=="pass")
    failed=sum(1 for r in results if r.verdict=="fail")
    review=sum(1 for r in results if r.verdict=="review")
    scores=[r.score for r in results]
    by_type={}
    for r in results:
        for k,v in r.defect_counts_by_type().items(): by_type[k]=by_type.get(k,0)+v
    return {"count":len(results),"passed":passed,"failed":failed,"review":review,
            "yield_rate":passed/len(results),
            "defect_rate":defect_rate(failed+review,len(results)) if results else 0,
            "mean_score":mean(scores),"min_score":min(scores),"max_score":max(scores),
            "total_defects":sum(r.defect_count for r in results),
            "defects_by_type":by_type,
            "score_control_limits":control_limits(scores) if len(scores)>1 else None}

def pareto_defects(results):
    counts={}
    for r in results:
        for k,v in r.defect_counts_by_type().items(): counts[k]=counts.get(k,0)+v
    total=sum(counts.values()) or 1
    rows=sorted(counts.items(),key=lambda kv: kv[1],reverse=True)
    out=[]; cumulative=0
    for name,count in rows:
        cumulative+=count
        out.append({"type":name,"count":count,"share":count/total,
                    "cumulative_share":cumulative/total})
    return out
