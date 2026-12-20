"""Reporting: text, Markdown, HTML, JSON and CSV renderers."""
from __future__ import annotations
import csv, html, io, json
from .quality import batch_quality_summary, pareto_defects

def result_to_json(result,indent=2):
    return json.dumps(result.to_dict(),indent=indent,sort_keys=True)
def results_to_json(results,indent=2):
    return json.dumps([r.to_dict() for r in results],indent=indent,sort_keys=True)

def result_to_text(result):
    lines=[f"Inspection {result.run_id}",
           f"Image: {result.image_name} ({result.image_width}x{result.image_height})",
           f"Recipe: {result.recipe_name}",
           f"Verdict: {result.verdict.upper()}  Score: {result.score:.3f}",
           f"Defects: {result.defect_count}  Worst: {result.worst_severity}"]
    for i,d in enumerate(result.defects,1):
        lines.append(f"  {i}. {d.defect_type} [{d.severity}] conf={d.confidence:.2f} "
                     f"box=({d.box.x},{d.box.y},{d.box.width}x{d.box.height}) area={d.area_px}px")
    for m in result.measurements:
        lines.append(f"  measure {m.name} = {m.value} {m.unit}")
    return "\n".join(lines)

def result_to_markdown(result):
    lines=[f"# Inspection {result.run_id}","",
           f"- Image: `{result.image_name}` ({result.image_width}x{result.image_height})",
           f"- Recipe: `{result.recipe_name}`",
           f"- Verdict: **{result.verdict.upper()}**",
           f"- Score: {result.score:.3f}",
           f"- Defects: {result.defect_count}",""]
    if result.defects:
        lines+=["| # | Type | Severity | Confidence | Box | Area px |",
                "|---|---|---|---|---|---|"]
        for i,d in enumerate(result.defects,1):
            lines.append(f"| {i} | {d.defect_type} | {d.severity} | {d.confidence:.2f} | "
                         f"{d.box.x},{d.box.y} {d.box.width}x{d.box.height} | {d.area_px} |")
        lines.append("")
    if result.measurements:
        lines+=["| Measurement | Value | Unit |","|---|---|---|"]
        for m in result.measurements:
            lines.append(f"| {m.name} | {m.value} | {m.unit} |")
    return "\n".join(lines)+"\n"

def batch_to_markdown(results,title="Batch inspection report"):
    s=batch_quality_summary(results)
    lines=[f"# {title}","",
           f"- Inspected: {s['count']}  Passed: {s['passed']}  Failed: {s['failed']}  Review: {s['review']}",
           f"- Yield: {s['yield_rate']:.1%}  Mean score: {s['mean_score']:.3f}",
           f"- Total defects: {s['total_defects']}","",
           "| Image | Recipe | Verdict | Score | Defects |",
           "|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r.image_name} | {r.recipe_name} | {r.verdict} | {r.score:.3f} | {r.defect_count} |")
    pareto=pareto_defects(results)
    if pareto:
        lines+=["","## Defect Pareto","","| Type | Count | Share | Cumulative |","|---|---|---|---|"]
        for row in pareto:
            lines.append(f"| {row['type']} | {row['count']} | {row['share']:.1%} | {row['cumulative_share']:.1%} |")
    return "\n".join(lines)+"\n"

def result_to_html(result):
    rows="".join(
        f"<tr><td>{i}</td><td>{html.escape(d.defect_type)}</td><td>{html.escape(d.severity)}</td>"
        f"<td>{d.confidence:.2f}</td><td>{d.box.x},{d.box.y} {d.box.width}x{d.box.height}</td>"
        f"<td>{d.area_px}</td></tr>"
        for i,d in enumerate(result.defects,1))
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<title>Inspection {html.escape(result.run_id)}</title></head><body>"
            f"<h1>Inspection {html.escape(result.run_id)}</h1>"
            f"<p>Image: {html.escape(result.image_name)} | Recipe: {html.escape(result.recipe_name)}</p>"
            f"<p>Verdict: <strong>{html.escape(result.verdict.upper())}</strong> "
            f"Score: {result.score:.3f} Defects: {result.defect_count}</p>"
            "<table><thead><tr><th>#</th><th>Type</th><th>Severity</th><th>Confidence</th>"
            f"<th>Box</th><th>Area px</th></tr></thead><tbody>{rows}</tbody></table>"
            "</body></html>\n")

def results_to_csv(results):
    buf=io.StringIO(); writer=csv.writer(buf)
    writer.writerow(["run_id","image_name","recipe_name","verdict","score","defect_count","worst_severity"])
    for r in results:
        writer.writerow([r.run_id,r.image_name,r.recipe_name,r.verdict,f"{r.score:.6f}",r.defect_count,r.worst_severity])
    return buf.getvalue()

def defects_to_csv(results):
    buf=io.StringIO(); writer=csv.writer(buf)
    writer.writerow(["run_id","image_name","defect_type","severity","confidence","x","y","width","height","area_px"])
    for r in results:
        for d in r.defects:
            writer.writerow([r.run_id,r.image_name,d.defect_type,d.severity,d.confidence,
                             d.box.x,d.box.y,d.box.width,d.box.height,d.area_px])
    return buf.getvalue()
