"""Batch processing: queues, progress callbacks, failure isolation."""
from __future__ import annotations
from dataclasses import dataclass, field
from .pipeline import InspectionPipeline
from .quality import batch_quality_summary

@dataclass
class BatchOutcome:
    results: list = field(default_factory=list)
    failures: list = field(default_factory=list)   # [(image_name, error)]
    @property
    def summary(self): return batch_quality_summary(self.results)
    @property
    def total(self): return len(self.results)+len(self.failures)
    def to_dict(self):
        return {"results":[r.to_dict() for r in self.results],
                "failures":[{"image":n,"error":e} for n,e in self.failures],
                "summary":self.summary}

class BatchProcessor:
    def __init__(self,recipe,store=None,on_progress=None):
        self.recipe=recipe; self.store=store; self.on_progress=on_progress
        self.pipeline=InspectionPipeline(recipe)
    def process(self,images):
        outcome=BatchOutcome()
        for index,image in enumerate(images,1):
            try:
                result=self.pipeline.run(image)
                outcome.results.append(result)
                if self.store is not None: self.store.save_result(result)
            except Exception as exc:  # isolate one bad frame from the batch
                outcome.failures.append((getattr(image,"name","?"),str(exc)))
            if self.on_progress:
                self.on_progress(index,len(images),image)
        return outcome

class JobQueue:
    """Tiny in-memory FIFO used by the API layer to model line jobs."""
    def __init__(self): self._jobs=[]; self._next=1
    def enqueue(self,image_name,recipe_name):
        job={"id":self._next,"image_name":image_name,"recipe_name":recipe_name,"status":"queued"}
        self._next+=1; self._jobs.append(job); return dict(job)
    def dequeue(self):
        for job in self._jobs:
            if job["status"]=="queued":
                job["status"]="running"; return dict(job)
        return None
    def complete(self,job_id,status="done"):
        for job in self._jobs:
            if job["id"]==job_id: job["status"]=status; return dict(job)
        raise KeyError(job_id)
    def pending(self): return [dict(j) for j in self._jobs if j["status"]=="queued"]
    def all(self): return [dict(j) for j in self._jobs]
    def __len__(self): return len(self.pending())
