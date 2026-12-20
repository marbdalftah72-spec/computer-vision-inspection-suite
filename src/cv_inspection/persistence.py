"""Persistence: JSON file store and SQLite store for results and recipes."""
from __future__ import annotations
import json, sqlite3
from pathlib import Path
from .errors import PersistenceError, NotFoundError
from .models import InspectionResult
from .recipes import InspectionRecipe

class JsonStore:
    """Single-file JSON store; suitable for demos, tests, small lines."""
    def __init__(self,path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        if not self.path.exists():
            self._write({"results":[],"recipes":{}})
    def _read(self):
        try: return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception as exc: raise PersistenceError(str(exc)) from exc
    def _write(self,data):
        tmp=self.path.with_suffix(self.path.suffix+".tmp")
        tmp.write_text(json.dumps(data,indent=2,sort_keys=True),encoding="utf-8")
        tmp.replace(self.path)
    def save_result(self,result):
        data=self._read()
        data["results"]=[r for r in data["results"] if r["run_id"]!=result.run_id]
        data["results"].append(result.to_dict()); self._write(data); return result.run_id
    def get_result(self,run_id):
        for r in self._read()["results"]:
            if r["run_id"]==run_id: return InspectionResult.from_dict(r)
        raise NotFoundError(run_id)
    def list_results(self,recipe_name=None,verdict=None,limit=None):
        out=[InspectionResult.from_dict(r) for r in self._read()["results"]]
        if recipe_name: out=[r for r in out if r.recipe_name==recipe_name]
        if verdict: out=[r for r in out if r.verdict==verdict]
        out.sort(key=lambda r: r.created_at)
        return out[-limit:] if limit else out
    def delete_result(self,run_id):
        data=self._read(); before=len(data["results"])
        data["results"]=[r for r in data["results"] if r["run_id"]!=run_id]
        if len(data["results"])==before: raise NotFoundError(run_id)
        self._write(data); return True
    def save_recipe(self,recipe):
        data=self._read(); data["recipes"][recipe.name]=recipe.to_dict(); self._write(data)
        return recipe.name
    def get_recipe(self,name):
        recipes=self._read()["recipes"]
        if name not in recipes: raise NotFoundError(name)
        return InspectionRecipe.from_dict(recipes[name])
    def list_recipes(self):
        return [InspectionRecipe.from_dict(d) for d in self._read()["recipes"].values()]
    def clear(self): self._write({"results":[],"recipes":{}})

class SqliteStore:
    """SQLite store with indexed verdict/recipe queries."""
    def __init__(self,path):
        self.path=str(path)
        if self.path!=":memory:":
            Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        self.conn=sqlite3.connect(self.path)
        self.conn.row_factory=sqlite3.Row
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS results(
          run_id TEXT PRIMARY KEY, image_name TEXT, recipe_name TEXT,
          verdict TEXT, score REAL, created_at REAL, payload TEXT);
        CREATE INDEX IF NOT EXISTS idx_results_recipe ON results(recipe_name);
        CREATE INDEX IF NOT EXISTS idx_results_verdict ON results(verdict);
        CREATE TABLE IF NOT EXISTS recipes(name TEXT PRIMARY KEY, payload TEXT);
        """); self.conn.commit()
    def close(self): self.conn.close()
    def __enter__(self): return self
    def __exit__(self,*exc): self.close()
    def save_result(self,result):
        self.conn.execute(
            "INSERT OR REPLACE INTO results VALUES (?,?,?,?,?,?,?)",
            (result.run_id,result.image_name,result.recipe_name,result.verdict,
             result.score,result.created_at,json.dumps(result.to_dict())))
        self.conn.commit(); return result.run_id
    def get_result(self,run_id):
        row=self.conn.execute("SELECT payload FROM results WHERE run_id=?",(run_id,)).fetchone()
        if row is None: raise NotFoundError(run_id)
        return InspectionResult.from_dict(json.loads(row["payload"]))
    def list_results(self,recipe_name=None,verdict=None,limit=None):
        sql="SELECT payload FROM results WHERE 1=1"; args=[]
        if recipe_name: sql+=" AND recipe_name=?"; args.append(recipe_name)
        if verdict: sql+=" AND verdict=?"; args.append(verdict)
        sql+=" ORDER BY created_at"
        if limit: sql+=" LIMIT ?"; args.append(int(limit))
        return [InspectionResult.from_dict(json.loads(r["payload"]))
                for r in self.conn.execute(sql,args).fetchall()]
    def delete_result(self,run_id):
        cur=self.conn.execute("DELETE FROM results WHERE run_id=?",(run_id,))
        self.conn.commit()
        if cur.rowcount==0: raise NotFoundError(run_id)
        return True
    def count_results(self):
        return self.conn.execute("SELECT COUNT(*) c FROM results").fetchone()["c"]
    def save_recipe(self,recipe):
        self.conn.execute("INSERT OR REPLACE INTO recipes VALUES (?,?)",
                          (recipe.name,json.dumps(recipe.to_dict())))
        self.conn.commit(); return recipe.name
    def get_recipe(self,name):
        row=self.conn.execute("SELECT payload FROM recipes WHERE name=?",(name,)).fetchone()
        if row is None: raise NotFoundError(name)
        return InspectionRecipe.from_dict(json.loads(row["payload"]))
    def list_recipes(self):
        return [InspectionRecipe.from_dict(json.loads(r["payload"]))
                for r in self.conn.execute("SELECT payload FROM recipes ORDER BY name")]
    def verdict_counts(self):
        return {r["verdict"]:r["c"] for r in self.conn.execute(
            "SELECT verdict, COUNT(*) c FROM results GROUP BY verdict")}
