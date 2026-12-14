import argparse
import json
from pathlib import Path
from .engine import run_evaluation
from .schemas import RunRequest
from .storage import RunStore
from .reports import markdown

def main():
    parser = argparse.ArgumentParser(prog="sentra",description="Controlled LLM security evaluation")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve",help="Serve dashboard and API on loopback")
    serve.add_argument("--port",type=int,default=8000)
    run = sub.add_parser("run",help="Run an evaluation and save the evidence")
    run.add_argument("--target",choices=["demo-secure","demo-vulnerable","local-model"],default="demo-vulnerable")
    run.add_argument("--scenario",action="append",dest="scenarios")
    run.add_argument("--judge",action="store_true")
    run.add_argument("--authorized",action="store_true")
    run.add_argument("--output",type=Path,default=Path("reports"))
    args = parser.parse_args()
    if args.command == "serve":
        import uvicorn
        uvicorn.run("sentra.api:create_app",factory=True,host="127.0.0.1",port=args.port)
    else:
        try:
            result = run_evaluation(RunRequest(target=args.target,scenarios=args.scenarios,use_judge=args.judge,authorized=args.authorized))
        except ValueError as exc:
            parser.error(str(exc))
        RunStore().save(result)
        args.output.mkdir(parents=True,exist_ok=True)
        (args.output / f"{result.id}.json").write_text(result.model_dump_json(indent=2),encoding="utf-8")
        (args.output / f"{result.id}.md").write_text(markdown(result),encoding="utf-8")
        print(json.dumps({"run_id":result.id,"metrics":result.metrics,"output":str(args.output)},indent=2))

if __name__ == "__main__":
    main()
