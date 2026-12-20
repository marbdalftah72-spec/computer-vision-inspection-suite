"""API-like service facade (in-process; no network server required).

``InspectionService`` mirrors what a REST layer would expose: recipes,
single/batch inspection, result queries, reports and health.  Keeping it
transport-free makes it embeddable in a CLI, a test, or a future web app.
"""
from __future__ import annotations
from .batch import BatchProcessor, JobQueue
from .errors import NotFoundError, ValidationError
from .image import GrayImage, synthetic_part
from .persistence import JsonStore
from .pipeline import inspect_image
from .quality import batch_quality_summary, pareto_defects
from .recipes import InspectionRecipe, preset_recipes, get_preset
from .reporting import (result_to_text,result_to_markdown,result_to_html,
                        batch_to_markdown,results_to_csv,defects_to_csv)

class InspectionService:
    def __init__(self,store=None):
        self.store=store
        self._recipes=dict(preset_recipes())
        self._results=[]
        self.queue=JobQueue()
        if store is not None:
            for recipe in store.list_recipes():
                self._recipes[recipe.name]=recipe
    # -- health / meta -------------------------------------------------
    def health(self):
        return {"status":"ok","recipes":len(self._recipes),
                "results_in_memory":len(self._results),
                "queued_jobs":len(self.queue)}
    # -- recipes --------------------------------------------------------
    def list_recipes(self): return sorted(self._recipes)
    def get_recipe(self,name):
        if name not in self._recipes: raise NotFoundError(f"recipe {name}")
        return self._recipes[name]
    def create_recipe(self,data):
        recipe=InspectionRecipe.from_dict(data) if isinstance(data,dict) else data
        self._recipes[recipe.name]=recipe
        if self.store is not None: self.store.save_recipe(recipe)
        return recipe
    def delete_recipe(self,name):
        if name not in self._recipes: raise NotFoundError(name)
        del self._recipes[name]; return True
    # -- inspection -----------------------------------------------------
    def inspect(self,image,recipe_name="general-surface"):
        recipe=self.get_recipe(recipe_name)
        result=inspect_image(image,recipe)
        self._results.append(result)
        if self.store is not None: self.store.save_result(result)
        return result
    def inspect_synthetic(self,recipe_name="general-surface",defects=(),width=64,height=48,name="synthetic-part"):
        image=synthetic_part(width,height,defects,name=name)
        return self.inspect(image,recipe_name)
    def inspect_pgm(self,path,recipe_name="general-surface"):
        return self.inspect(GrayImage.load_pgm(path),recipe_name)
    def inspect_batch(self,images,recipe_name="general-surface"):
        recipe=self.get_recipe(recipe_name)
        outcome=BatchProcessor(recipe,store=self.store).process(images)
        self._results.extend(outcome.results)
        return outcome
    # -- results --------------------------------------------------------
    def list_results(self,recipe_name=None,verdict=None):
        if self.store is not None:
            return self.store.list_results(recipe_name,verdict)
        out=self._results
        if recipe_name: out=[r for r in out if r.recipe_name==recipe_name]
        if verdict: out=[r for r in out if r.verdict==verdict]
        return list(out)
    def get_result(self,run_id):
        if self.store is not None: return self.store.get_result(run_id)
        for r in self._results:
            if r.run_id==run_id: return r
        raise NotFoundError(run_id)
    def summary(self):
        results=self.list_results()
        return batch_quality_summary(results)|{"pareto":pareto_defects(results)}
    # -- reports --------------------------------------------------------
    def report(self,run_id,format="text"):
        result=self.get_result(run_id)
        renderers={"text":result_to_text,"markdown":result_to_markdown,"html":result_to_html}
        if format=="json":
            import json; return json.dumps(result.to_dict(),indent=2,sort_keys=True)
        if format not in renderers: raise ValidationError(f"bad format {format}")
        return renderers[format](result)
    def batch_report(self,format="markdown"):
        results=self.list_results()
        if format=="markdown": return batch_to_markdown(results)
        if format=="csv": return results_to_csv(results)
        if format=="defects-csv": return defects_to_csv(results)
        raise ValidationError(f"bad batch format {format}")
    # -- jobs -----------------------------------------------------------
    def enqueue(self,image_name,recipe_name="general-surface"):
        self.get_recipe(recipe_name)
        return self.queue.enqueue(image_name,recipe_name)
