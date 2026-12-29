import argparse, json, time, uuid
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
def load_metadata():
    return json.loads((ROOT/"config/sources.json").read_text())

def run(source, mode):
    cfg=next((x for x in load_metadata() if x["source_name"]==source),None)
    if not cfg: raise ValueError(f"Unknown source: {source}")
    src=Path(cfg["path"]); src=src if src.is_absolute() else ROOT.parent/src
    if not src.exists(): raise FileNotFoundError(src)
    batch=str(uuid.uuid4()); started=datetime.now(timezone.utc).isoformat()
    logdir=ROOT/"logs"; logdir.mkdir(exist_ok=True)
    target=ROOT/"output"/source; target.mkdir(parents=True,exist_ok=True)
    try:
        df=pd.read_csv(src)
        watermark_file=ROOT/"state"/f"{source}_watermark.txt"
        if mode=="incremental" and cfg["watermark_column"] and watermark_file.exists():
            last=watermark_file.read_text().strip()
            df=df[df[cfg["watermark_column"]].astype(str)>last]
        out=target/f"batch_id={batch}"; out.mkdir(parents=True,exist_ok=True)
        df.to_csv(out/"data.csv",index=False)
        if mode=="incremental" and cfg["watermark_column"] and not df.empty:
            state=ROOT/"state"; state.mkdir(exist_ok=True)
            watermark_file.write_text(str(df[cfg["watermark_column"]].max()))
        record={"run_id":batch,"source":source,"mode":mode,"start_time":started,
                "end_time":datetime.now(timezone.utc).isoformat(),"status":"SUCCESS",
                "rows_read":len(pd.read_csv(src)),"rows_written":len(df),"error":None}
    except Exception as e:
        record={"run_id":batch,"source":source,"mode":mode,"start_time":started,
                "end_time":datetime.now(timezone.utc).isoformat(),"status":"FAILED",
                "rows_read":0,"rows_written":0,"error":str(e)}
        raise
    finally:
        with (logdir/"pipeline_runs.jsonl").open("a") as f: f.write(json.dumps(locals().get("record",{}))+"\n")
    print(json.dumps(record,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--source",required=True)
    p.add_argument("--mode",choices=["full","incremental"],default="full")
    a=p.parse_args(); run(a.source,a.mode)
