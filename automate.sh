#!/usr/bin/env bash
# ModelRoute AI verification for the quota-update version.
set -eu
umask 077
export RUNNER_FILE="$(realpath "$0")"
if [ -f /workspaces/updated-project/ModelRoute-AI/quota_check.py ]; then
  cd /workspaces/updated-project/ModelRoute-AI
elif [ ! -f quota_check.py ]; then
  cd "$(dirname "$RUNNER_FILE")"
fi
if [ ! -f quota_check.py ] || [ ! -f backend/budget.py ]; then
  echo 'Run from the updated ModelRoute-AI folder after installing quota-update.zip.'
  exit 2
fi
if [ ! -x .venv/bin/python ]; then
  echo 'Missing .venv. Activate the installed project environment first.'
  exit 2
fi
exec .venv/bin/python -u - "$@" <<'PY'
import sys, os, subprocess as sp, shutil, json, tempfile, time, zipfile, statistics
from pathlib import Path
from datetime import datetime, timezone
import argparse
parser=argparse.ArgumentParser(description="Offline by default. No push or deployment.")
parser.add_argument("--through", type=int, choices=range(1,6), help="Opt in to live probes up to case N, skipping reserved cases")
args=parser.parse_args()
root=Path.cwd()
repo=Path("/workspaces/modelroute-ai")
out=Path(tempfile.mkdtemp(prefix="modelroute-report-",dir=repo if repo.is_dir() else root))
report=out/"SUMMARY.md"
def log(msg):
    print(msg, flush=True)
    with report.open("a") as f: print(msg,file=f)
log("# ModelRoute verification  "+datetime.now(timezone.utc).isoformat())
log("Folder "+str(out))
env=os.environ.copy()
for key in list(env):
    if key.startswith(("GROQ_", "MODELROUTE_")): env.pop(key)
env.update(ENABLE_LIVE_MODELS="false",PYTHON_DOTENV_DISABLED="1",MODELROUTE_API_KEY="",PYTHONDONTWRITEBYTECODE="1")
py=sys.executable
failed=[]
def run(name, cmd, timeout=180, live=False, cwd=root):
    print("Running",name,flush=True)
    path=out/(name+".log")
    try:
        with path.open("w") as f:
            rc=sp.run(cmd,env=os.environ.copy() if live else env,stdout=f,stderr=sp.STDOUT,stdin=sp.DEVNULL,cwd=cwd,timeout=timeout).returncode
        lines=path.read_text(errors="replace").strip().splitlines()
        if rc: raise RuntimeError("exit "+str(rc))
    except (OSError,RuntimeError,sp.TimeoutExpired) as e:
        failed.append(name)
        log("- FAILED "+name+" ("+str(e)+"). See "+path.name)
        return False
    log("- PASS "+name+(" — "+lines[-1] if name=="tests" and lines else ""))
    if name=="routing":
        for line in lines:
            if line.startswith(("evaluation.csv","holdout.csv","selected_model")):log("  - "+line)
    return True
log("Live mode requested through case "+str(args.through) if args.through else "Offline checks only. No Groq requests.")
run("tests",[py,"-m","pytest","-q"])
run("dashboard",[py,"dashboard_check.py"])
run("routing",[py,"-m","benchmarks.day14.compare"])
run("cache",[py,"-m","benchmarks.day13","check"])
run("dry-run",[py,"quota_check.py"])
if args.through:
    if failed or not os.getenv("GROQ_API_KEY"):
        failed.append("live")
        log("- SKIP live. Fix earlier checks or set the Codespaces secret.")
    else:
        run("live",[py,"quota_check.py","--send",str(args.through)],timeout=360,live=True)
log("## Saved probes")
rows=[]
for label in ["math","coding","translation","summary","cache"]:
    path=root/"data"/"probes"/(label+".json")
    if not path.is_file():continue
    try:
        row=json.loads(path.read_text())
        if "match" not in row: raise ValueError()
        status="MATCH" if row["match"] else "REVIEW"
        if row.get("truncated"): status+=" (cutoff)"
        if "repeat_verified" in row:status+=" repeat="+str(row["repeat_verified"])
        log(f"- {label} {status} | {row['model']} | {row['latency_ms']} ms | {row['tokens']} tokens")
        rows.append(row)
    except (ValueError,KeyError,TypeError):
        log("- "+label+" reserved or unreadable. No automatic resend.")
if rows:
    log(f"Exact matches {sum(r['match'] for r in rows)}/{len(rows)}. Mean latency {statistics.mean(r['latency_ms'] for r in rows):.2f} ms. Reported tokens {sum(r['tokens'] for r in rows)}.")
else: log("No completed probe results found.")
log("## Release preparation")
stage=out/"source"
stage.mkdir()
files=[Path(n) for n in ("README.md RESULTS.md INTERVIEW.md LICENSE .gitignore .dockerignore .env.example .streamlit/config.toml .github/workflows/verify.yml Dockerfile compose.yaml requirements-lock.txt requirements.txt main.py live_check.py dashboard_check.py quota_check.py check_setup.py conftest.py start.sh QUOTA.md").split()]
for folder in ("backend","frontend","benchmarks","tests"):
    files.extend(Path(folder).rglob("*.py"))
files.extend(Path("benchmarks").glob("day*/*.csv"))
files.extend([Path("benchmarks/day13/README.md"),Path("benchmarks/day13/.gitignore")])
for p in files:
    if p.is_symlink() or not p.resolve().is_relative_to(root):raise SystemExit("Unexpected link "+str(p))
    dest=stage/p
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(p,dest)
shutil.copyfile(os.environ["RUNNER_FILE"],stage/"automate.sh")
with (stage/".gitignore").open("a") as f:f.write("\nmodelroute-report-*/\n")
with (stage/"README.md").open("a") as f:
    f.write("\n## Quota update (supersedes earlier hosted instructions)\nRead QUOTA.md first. Hosted retries and fallback are disabled. Use bash automate.sh for offline verification. The local cap covers this database only. Historical benchmark folders are excluded from this source export.\n")
if repo.is_dir() and (repo/".git").exists():
    try:
        def git(*cmd, **kw):
            return sp.check_output(["git","-C",str(repo),*cmd],env=git_env,stderr=sp.PIPE,**kw)
        with tempfile.TemporaryDirectory() as tmp:
            git_env=dict(env,GIT_INDEX_FILE=str(Path(tmp)/"index"),GIT_WORK_TREE=str(stage))
            git("read-tree","HEAD")
            git("add","-f","--",*[str(p.relative_to(stage)) for p in stage.rglob("*") if p.is_file()])
            (out/"review.patch").write_bytes(git("diff","--cached","--binary","HEAD"))
            (out/"changes.txt").write_bytes(git("diff","--cached","--stat","HEAD"))
        log("- Git review patch prepared against HEAD. Existing branch and index untouched.")
    except (sp.CalledProcessError,OSError):
        log("- Git patch unavailable. Review the source ZIP instead.")
else:log("- No original repository detected. Source ZIP only.")
docker=shutil.which("docker")
if not docker: log("- SKIP Docker CLI unavailable.")
elif run("docker-engine",[docker,"info"],30) and run("compose",[docker,"compose","config","-q"],30,cwd=stage):
    tag="modelroute-check:"+out.name
    if run("docker-build",[docker,"build","-t",tag,"."],900,cwd=stage):
        name=out.name+"-check"
        if run("docker-start",[docker,"run","--name",name,"--network","none","-d","-e","ENABLE_LIVE_MODELS=false",tag],60):
            try:
                for _ in range(45):
                    proc=sp.run([docker,"inspect","--format","{{.State.Health.Status}}",name],capture_output=True,text=True,env=env)
                    if proc.stdout.strip()=="healthy":
                        log("- PASS container API and dashboard health")
                        break
                    time.sleep(2)
                else:
                    failed.append("health")
                    log("- FAILED container health")
            finally:
                sp.run([docker,"rm","-f",name],env=env,stdout=sp.DEVNULL)
        sp.run([docker,"image","rm",tag],env=env,stdout=sp.DEVNULL)
log("## Checks failed: "+(", ".join(failed) if failed else "none"))
log("No Git push or public deployment. Review files before sharing.")
with zipfile.ZipFile(out/"ModelRoute-source.zip","w",zipfile.ZIP_DEFLATED) as z:
    for p in stage.rglob("*"):
        if p.is_file():z.write(p,Path("ModelRoute-AI")/p.relative_to(stage))
shutil.rmtree(stage)
print("Saved",report)
sys.exit(bool(failed))
PY
