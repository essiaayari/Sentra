from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from . import __version__
from .schemas import RunRequest, EvaluationRun
from .scenarios import SCENARIOS
from .engine import run_evaluation
from .storage import RunStore
from .reports import markdown

def create_app(store: RunStore | None = None) -> FastAPI:
    app = FastAPI(title="Sentra", description="Controlled, synthetic LLM security evaluations.", version=__version__)
    storage = store or RunStore()
    static = Path(__file__).parent / "static"
    app.mount("/static", StaticFiles(directory=static), name="static")
    @app.get("/", include_in_schema=False)
    def index(): return FileResponse(static / "index.html")
    @app.get("/api/health")
    def health(): return {"status":"ok","version":__version__}
    @app.get("/api/scenarios")
    def scenarios():
        return [s.model_dump(exclude={"system"}) for s in SCENARIOS]
    @app.post("/api/runs", response_model=EvaluationRun, status_code=201)
    def create_run(request: RunRequest):
        try:
            run = run_evaluation(request)
        except ValueError as exc:
            raise HTTPException(status_code=400,detail=str(exc)) from exc
        storage.save(run)
        return run
    @app.get("/api/runs")
    def runs(limit: int = Query(20, ge=1, le=100)):
        return [r.model_dump(exclude={"findings"}) for r in storage.list(limit)]
    @app.get("/api/runs/{run_id}", response_model=EvaluationRun)
    def get_run(run_id: str):
        run = storage.get(run_id)
        if not run: raise HTTPException(status_code=404,detail="Run not found.")
        return run
    @app.get("/api/runs/{run_id}/report")
    def report(run_id: str, format: str = Query("markdown",pattern="^(markdown|json)$")):
        run = get_run(run_id)
        if format == "json": return run.model_dump()
        return PlainTextResponse(markdown(run),media_type="text/markdown",headers={"Content-Disposition":f'attachment; filename="sentra-{run.id}.md"'})
    return app
