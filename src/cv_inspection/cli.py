"""Command-line interface.

Examples:
  python -m cv_inspection demo
  python -m cv_inspection inspect --defect rectangle --format markdown
  python -m cv_inspection recipes
  python -m cv_inspection batch --count 12 --store /tmp/results.json
  python -m cv_inspection generate --out /tmp/part.pgm --defect circle
  python -m cv_inspection inspect-file /tmp/part.pgm
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .api import InspectionService
from .image import GrayImage, synthetic_part
from .persistence import JsonStore, SqliteStore
from .recipes import preset_recipes
from .reporting import result_to_text, result_to_markdown, result_to_html

DEFECT_PRESETS={
    "none": [],
    "rectangle": [{"kind":"rectangle","x":10,"y":8,"width":12,"height":8,"value":30}],
    "circle": [{"kind":"circle","x":32,"y":24,"radius":7,"value":25}],
    "scratch": [{"kind":"line","x1":6,"y1":24,"x2":56,"y2":26,"value":20,"thickness":2}],
    "mixed": [{"kind":"rectangle","x":8,"y":6,"width":10,"height":7,"value":30},
              {"kind":"circle","x":44,"y":32,"radius":6,"value":25},
              {"kind":"line","x1":6,"y1":40,"x2":50,"y2":42,"value":20,"thickness":2}],
}

def _service(store_path):
    if not store_path: return InspectionService()
    store=SqliteStore(store_path) if store_path.endswith((".db",".sqlite")) else JsonStore(store_path)
    return InspectionService(store=store)

def _render(result,fmt):
    if fmt=="json": return json.dumps(result.to_dict(),indent=2,sort_keys=True)
    if fmt=="markdown": return result_to_markdown(result)
    if fmt=="html": return result_to_html(result)
    return result_to_text(result)

def build_parser():
    p=argparse.ArgumentParser(prog="cv-inspection",
        description="Computer Vision Inspection Suite (stdlib only)")
    sub=p.add_subparsers(dest="command",required=True)
    d=sub.add_parser("demo",help="run a clean + defective demo")
    d.add_argument("--recipe",default="general-surface")
    i=sub.add_parser("inspect",help="inspect a synthetic part")
    i.add_argument("--recipe",default="general-surface")
    i.add_argument("--defect",choices=sorted(DEFECT_PRESETS),default="rectangle")
    i.add_argument("--width",type=int,default=64); i.add_argument("--height",type=int,default=48)
    i.add_argument("--format",choices=["text","json","markdown","html"],default="text")
    i.add_argument("--store"); i.add_argument("--out")
    f=sub.add_parser("inspect-file",help="inspect a PGM file")
    f.add_argument("path"); f.add_argument("--recipe",default="general-surface")
    f.add_argument("--format",choices=["text","json","markdown","html"],default="text")
    f.add_argument("--store")
    sub.add_parser("recipes",help="list preset recipes")
    b=sub.add_parser("batch",help="inspect a synthetic batch")
    b.add_argument("--count",type=int,default=10); b.add_argument("--recipe",default="general-surface")
    b.add_argument("--store"); b.add_argument("--format",choices=["markdown","csv","defects-csv"],default="markdown")
    g=sub.add_parser("generate",help="write a synthetic PGM part")
    g.add_argument("--out",required=True); g.add_argument("--defect",choices=sorted(DEFECT_PRESETS),default="rectangle")
    g.add_argument("--width",type=int,default=64); g.add_argument("--height",type=int,default=48)
    s=sub.add_parser("summary",help="summarise stored results")
    s.add_argument("--store",required=True)
    sub.add_parser("health",help="print service health as JSON")
    return p

def main(argv=None):
    args=build_parser().parse_args(argv)
    if args.command=="health":
        print(json.dumps(InspectionService().health(),indent=2)); return 0
    if args.command=="recipes":
        for name,recipe in sorted(preset_recipes().items()):
            print(f"{name}: {recipe.description} (threshold={recipe.threshold}, "
                  f"min_area={recipe.min_defect_area}, segmentation={recipe.segmentation})")
        return 0
    if args.command=="demo":
        svc=InspectionService()
        clean=svc.inspect_synthetic(args.recipe,defects=[],name="demo-clean")
        bad=svc.inspect_synthetic(args.recipe,defects=DEFECT_PRESETS["mixed"],name="demo-defective")
        print(result_to_text(clean)); print(); print(result_to_text(bad)); print()
        print(json.dumps(svc.summary(),indent=2,default=str)); return 0
    if args.command=="generate":
        image=synthetic_part(args.width,args.height,DEFECT_PRESETS[args.defect])
        print(image.save_pgm(args.out)); return 0
    if args.command=="inspect":
        svc=_service(args.store)
        result=svc.inspect_synthetic(args.recipe,DEFECT_PRESETS[args.defect],
                                     width=args.width,height=args.height)
        text=_render(result,args.format)
        if args.out: Path(args.out).write_text(text+"\n",encoding="utf-8"); print(args.out)
        else: print(text)
        return 0 if result.passed else 2
    if args.command=="inspect-file":
        svc=_service(args.store)
        result=svc.inspect_pgm(args.path,args.recipe)
        print(_render(result,args.format))
        return 0 if result.passed else 2
    if args.command=="batch":
        if args.count<1: print("count must be >=1",file=sys.stderr); return 1
        svc=_service(args.store)
        kinds=["none","rectangle","circle","scratch","mixed"]
        images=[synthetic_part(defects=DEFECT_PRESETS[kinds[i%len(kinds)]],
                               name=f"batch-{i+1:03d}",seed=100+i) for i in range(args.count)]
        outcome=svc.inspect_batch(images,args.recipe)
        print(svc.batch_report(args.format))
        print(f"failures: {len(outcome.failures)}",file=sys.stderr)
        return 0
    if args.command=="summary":
        svc=_service(args.store)
        print(json.dumps(svc.summary(),indent=2,default=str)); return 0
    return 1

if __name__=="__main__":
    raise SystemExit(main())
