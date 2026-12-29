"""Reproducible local SQL serving equivalent; Python standard library only."""
import argparse, csv, hashlib, json, sqlite3, time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SQL=ROOT/'sql'
TABLES={
'clinics':('dim_clinic','clinic_id clinic_name city region active_flag'),
'appointments':('fact_appointment','appointment_id patient_id clinic_id appointment_datetime appointment_status booking_channel'),
'visits':('fact_visit','visit_id appointment_id patient_id clinic_id visit_datetime visit_type visit_status'),
'billing':('fact_billing','bill_id visit_id bill_date gross_amount discount_amount net_amount bill_status'),
'payments':('fact_payment','payment_id bill_id payment_datetime payment_amount payment_status')}
MONEY={'gross_amount','discount_amount','net_amount','payment_amount'}

def now(): return datetime.now(timezone.utc).isoformat()
def init(c): c.executescript((SQL/'local_schema.sql').read_text())
def load(c, source, batch, snapshot):
    records=[]
    with c:
        for dataset,(table,fields) in TABLES.items():
            fields=fields.split()
            path=source/f'{dataset}.csv'
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            with path.open(encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f)
                missing=set(fields)-set(reader.fieldnames or [])
                if missing: raise ValueError(f'{dataset} schema drift: missing {sorted(missing)}')
                rows=[]; line=[]
                for r in reader:
                    values=[]
                    for k in fields:
                        val=r[k]
                        if not val: raise ValueError(f'{dataset} missing {k}')
                        if k in MONEY:
                            d=Decimal(val)
                            if not d.is_finite() or d!=d.quantize(Decimal('0.01')): raise ValueError(f'Invalid amount {val}')
                            val=str(d)
                        elif k=='active_flag':
                            if val.lower() not in ('true','false','1','0'): raise ValueError('invalid active_flag')
                            val=int(val.lower() in ('true','1'))
                        elif 'datetime' in k or k=='bill_date':
                            datetime.fromisoformat(val.replace('Z','+00:00'))
                            val=val.replace('Z','')
                        elif k.endswith('status'): val=val.upper()
                        values.append(val)
                    rows.append(values)
                    line.append((dataset,values[0],path.name,digest,batch))
            # Full curated snapshot publication: duplicate keys abort transaction.
            c.executemany(f'INSERT INTO {table}({",".join(fields)}) VALUES({",".join("?" for _ in fields)})',rows)
            c.executemany('INSERT INTO audit_lineage VALUES(?,?,?,?,?)',line)
            count=c.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
            if count!=len(rows): raise ValueError(f'{dataset} count mismatch')
            records.append({'dataset':dataset,'source_file':path.name,'sha256':digest,'batch_id':batch,'source_count':len(rows),'target_count':count,'status':'PASS'})
        c.execute('INSERT INTO dim_clinic_scd2(clinic_id,clinic_name,city,region,active_flag,effective_from,effective_to,current_flag,source_sequence) SELECT clinic_id,clinic_name,city,region,active_flag,?,NULL,1,0 FROM dim_clinic',(snapshot,))
        # Financial controls across all rows (cancelled bills included in physical reconciliation).
        for dataset,table,cols in [('billing','fact_billing',['gross_amount','discount_amount','net_amount']),('payments','fact_payment',['payment_amount'])]:
            with (source/f'{dataset}.csv').open() as f:
                src=list(csv.DictReader(f))
            for col in cols:
                expected=sum((Decimal(r[col]) for r in src),Decimal('0'))
                actual=Decimal(str(c.execute(f'SELECT COALESCE(SUM({col}),0) FROM {table}').fetchone()[0])).quantize(Decimal('0.01'))
                if expected!=actual: raise ValueError(f'{col} mismatch: {expected} != {actual}')
                records.append({'dataset':dataset,'metric':col,'source_total':str(expected),'target_total':str(actual),'status':'PASS'})
    return records

def queries():
    # Parse only the seven explicitly named statements.
    import re
    s=(SQL/'local_analytics.sql').read_text()
    parts=re.split(r'^-- (\d\d_\w+)\s*$',s,flags=re.M)
    return dict(zip(parts[1::2],parts[2::2]))

def export(c,out):
    result={}
    for name,q in queries().items():
        cur=c.execute(q); rows=cur.fetchall()
        with (out/f'{name}.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f); w.writerow([d[0] for d in cur.description]); w.writerows(rows)
        result[name]=len(rows)
    direct=c.execute("SELECT COALESCE(SUM(net_amount),0) FROM fact_billing WHERE bill_status<>'CANCELLED'").fetchone()[0]
    score=sum(row[-1] for row in c.execute(queries()['06_clinic_scorecard']))
    assert round(direct,2)==round(score,2),(direct,score)
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,required=True,help='Curated CSV snapshot (team schema)')
    p.add_argument('--output',type=Path,default=ROOT/'evidence'/'demo')
    p.add_argument('--batch',default='CB-DEMO-001')
    p.add_argument('--snapshot',default='2026-12-29T00:00:00')
    a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    # Fresh isolated DB each run. Existing evidence DB is never overwritten automatically.
    db=a.output/'serving.sqlite'
    if db.exists(): raise SystemExit('Choose a new --output directory (existing database preserved).')
    c=sqlite3.connect(db); init(c)
    start=now(); t=time.monotonic()
    try:
        rec=load(c,a.input,a.batch,a.snapshot)
        counts=export(c,a.output)
        status='SUCCESS'; error=None
        trace=c.execute("SELECT l.dataset,l.record_key,l.source_file,l.source_sha256,l.batch_id,b.net_amount FROM audit_lineage l JOIN fact_billing b ON l.record_key=b.bill_id WHERE l.dataset='billing' AND b.bill_status<>'CANCELLED' ORDER BY b.bill_id LIMIT 1").fetchone()
        (a.output/'reconciliation.json').write_text(json.dumps(rec,indent=2))
        (a.output/'lineage_example.json').write_text(json.dumps(dict(zip(['dataset','record_key','source_file','source_sha256','batch_id','net_amount'],trace)) if trace else {},indent=2))
    except Exception as e:
        status='FAILED'; error=str(e); counts={}; raise
    finally:
        end=now()
        record={'run_id':a.batch+'-serve','batch_id':a.batch,'stage':'SQL_SERVING_LOCAL','started_at':start,'ended_at':end,'duration_seconds':round(time.monotonic()-t,3),'status':status,'error':error,'retry_count':0,'kpi_result_rows':counts}
        (a.output/'run_log.json').write_text(json.dumps(record,indent=2))
        with c: c.execute('INSERT INTO pipeline_run VALUES(?,?,?,?,?,?,?,?,?,?)',(record['run_id'],a.batch,record['stage'],start,end,status,None,sum(counts.values()) if counts else None,0,error))
        c.close()
        print(json.dumps(record,indent=2))

if __name__=='__main__': main()
