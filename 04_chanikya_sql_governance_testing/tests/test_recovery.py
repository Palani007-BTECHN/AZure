"""Execute isolated fault simulations; output assertion-backed evidence, not Azure logs."""
import csv, json, sqlite3, sys, tempfile, time, unittest
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from run_demo import init, queries, load
EVIDENCE=[]
def observed(case,expected,actual,result='PASS'):
    EVIDENCE.append(dict(run_id='LOCAL-DRILL-'+case,case=case,expected=expected,actual=actual,result=result,
                         observed_at=datetime.now(timezone.utc).isoformat()))
def history_db():
    c=sqlite3.connect(':memory:'); init(c)
    c.execute("INSERT INTO dim_clinic_scd2 VALUES('C001','Clinic','Bengaluru','South',1,'2026-01-01',NULL,1,1)")
    c.commit(); return c
def apply(c,seq,city,ts):
    with c:
        row=c.execute("SELECT source_sequence,effective_from FROM dim_clinic_scd2 WHERE clinic_id='C001' AND current_flag=1").fetchone()
        if seq<=row[0]: return False
        if ts<=row[1]: raise ValueError('non-monotone effective time; quarantine')
        c.execute("UPDATE dim_clinic_scd2 SET effective_to=?,current_flag=0 WHERE clinic_id='C001' AND current_flag=1",(ts,))
        c.execute("INSERT INTO dim_clinic_scd2 VALUES('C001','Clinic',?,'South',1,?,NULL,1,?)",(city,ts,seq))
        return True
class RecoveryTests(unittest.TestCase):
    def test_01_watermark(self):
        c=sqlite3.connect(':memory:')
        c.executescript("CREATE TABLE checkpoint(committed INT,watermark INT); INSERT INTO checkpoint VALUES(1,1); CREATE TABLE target(id INT PRIMARY KEY); INSERT INTO target VALUES(1);")
        # Inject legacy erroneous advance after landing, before transformation fails.
        c.execute('UPDATE checkpoint SET watermark=3'); c.commit()
        # Recover from last committed checkpoint, not incorrect watermark.
        c.execute('UPDATE checkpoint SET watermark=committed'); c.commit()
        lo=c.execute('SELECT watermark FROM checkpoint').fetchone()[0]
        with c:
            c.executemany('INSERT OR IGNORE INTO target VALUES(?)',[(n,) for n in [1,2,3] if n>lo])
            c.execute('UPDATE checkpoint SET committed=3,watermark=3')
        ids=[r[0] for r in c.execute('SELECT id FROM target ORDER BY id')]
        self.assertEqual(ids,[1,2,3]); self.assertEqual(c.execute('SELECT * FROM checkpoint').fetchone(),(3,3))
        observed('01-watermark','Recover incorrectly advanced watermark; IDs 1,2,3 exactly once',{'injected_watermark':3,'restored':lo,'target_ids':ids,'final_checkpoint':[3,3]})
    def test_02_duplicate_cdc(self):
        c=history_db(); self.assertTrue(apply(c,2,'Mysuru','2026-06-01'))
        self.assertFalse(apply(c,2,'Mysuru','2026-06-01'))
        rows=c.execute('SELECT city,effective_from,effective_to,current_flag FROM dim_clinic_scd2 ORDER BY effective_from').fetchall()
        self.assertEqual(rows,[('Bengaluru','2026-01-01','2026-06-01',0),('Mysuru','2026-06-01',None,1)])
        historic=c.execute("SELECT city FROM dim_clinic_scd2 WHERE effective_from<='2026-03-01' AND (effective_to>'2026-03-01' OR effective_to IS NULL)").fetchone()[0]
        self.assertEqual(historic,'Bengaluru')
        observed('02-duplicate-cdc','Two versions and one current after replay; past city unchanged',{'versions':rows,'past_city':historic})
    def test_03_out_of_order(self):
        c=history_db(); self.assertTrue(apply(c,5,'Chennai','2026-08-01'))
        self.assertFalse(apply(c,3,'Pune','2026-07-01'))
        current=c.execute('SELECT city,source_sequence FROM dim_clinic_scd2 WHERE current_flag=1').fetchone()
        self.assertEqual(current,('Chennai',5))
        observed('03-stale-event','Reject seq 3 after seq 5',{'current':current,'stale_applied':False})
    def test_04_schema_drift(self):
        c=sqlite3.connect(':memory:'); init(c)
        with tempfile.TemporaryDirectory() as p:
            path=Path(p); (path/'clinics.csv').write_text('clinic_id,renamed_name,city,region,active_flag\nC1,Clinic,City,South,true\n')
            with self.assertRaisesRegex(ValueError,'schema drift') as err: load(c,path,'DRIFT','2026-12-29')
            self.assertEqual(c.execute('SELECT COUNT(*) FROM dim_clinic').fetchone()[0],0)
            observed('04-schema-drift','Reject missing clinic_name; zero rows published',{'error':str(err.exception),'quarantined_file':'clinics.csv','published_rows':0,'action':'correct header and rerun'})
    def test_05_partial_gold(self):
        c=sqlite3.connect(':memory:')
        c.executescript('CREATE TABLE bronze(id INT PRIMARY KEY); CREATE TABLE gold(id INT PRIMARY KEY); INSERT INTO bronze VALUES(1),(2);')
        try:
            with c:
                c.execute('INSERT INTO gold VALUES(1)')
                raise RuntimeError('injected Gold publication failure')
        except RuntimeError: pass
        self.assertEqual(c.execute('SELECT COUNT(*) FROM gold').fetchone()[0],0)
        for _ in range(2):
            with c: c.execute('INSERT OR IGNORE INTO gold SELECT * FROM bronze')
        rows=c.execute('SELECT id FROM gold ORDER BY id').fetchall()
        self.assertEqual(rows,[(1,),(2,)])
        observed('05-partial-gold','Rollback partial Gold; restart from intact Bronze twice with no duplicates',{'gold_after_rollback':0,'gold_after_retries':rows})
    def test_06_financial_correction(self):
        c=sqlite3.connect(':memory:'); init(c)
        c.executescript("""INSERT INTO dim_clinic VALUES('C1','Clinic','City','South',1);
        INSERT INTO fact_appointment VALUES('A1','P1','C1','2026-12-15','COMPLETED','WEB'),('A2','P2','C1','2026-12-15','BOOKED','PHONE');
        INSERT INTO fact_visit VALUES('V1','A1','P1','C1','2026-12-15','CONSULT','COMPLETED');
        INSERT INTO fact_billing VALUES('B1','V1','2026-12-15',1000,0,1000,'PAID');
        INSERT INTO fact_payment VALUES('PAY1','B1','2026-12-15',1000,'SUCCESS');""")
        self.assertEqual(c.execute(queries()['04_payment_reconciliation']).fetchone()[-1],'SETTLED')
        with c: c.execute("UPDATE fact_billing SET discount_amount=200,net_amount=800 WHERE bill_id='B1'")
        pay=c.execute(queries()['04_payment_reconciliation']).fetchone()
        score=c.execute(queries()['06_clinic_scorecard']).fetchone()
        self.assertEqual(pay,('B1',800,1000,-200,'OVERPAID'))
        self.assertEqual(score,('Clinic',2,1,1,800))
        observed('06-billing-correction','Revenue decreases 1000 → 800; 200 overpaid; no scorecard fan-out',{'before_net':1000,'reconciliation':pay,'scorecard':score})
    def test_07_security(self):
        c=sqlite3.connect(':memory:'); init(c)
        c.executescript("CREATE TABLE restricted_patient(full_name TEXT,date_of_birth TEXT); INSERT INTO restricted_patient VALUES('Synthetic Name','2000-01-01');")
        def auth(action,table,col,db,origin):
            if action==sqlite3.SQLITE_READ and not (table and table.startswith('r_')) and not (origin and origin.startswith('r_')):
                return sqlite3.SQLITE_DENY
            if action in (sqlite3.SQLITE_INSERT,sqlite3.SQLITE_UPDATE,sqlite3.SQLITE_DELETE): return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        c.set_authorizer(auth)
        cols=[x[0] for x in c.execute('SELECT * FROM r_appointment').description]
        self.assertNotIn('full_name',cols); self.assertNotIn('date_of_birth',cols)
        with self.assertRaises(sqlite3.DatabaseError): c.execute('SELECT * FROM restricted_patient').fetchall()
        with self.assertRaises(sqlite3.DatabaseError): c.execute('SELECT * FROM fact_appointment').fetchall()
        with self.assertRaises(sqlite3.DatabaseError): c.execute('DELETE FROM fact_appointment')
        observed('07-security','Analytics view allowed, restricted/raw and direct table reads/writes denied',{'allowed_columns':cols,'restricted_denied':True,'direct_denied':True,'write_denied':True})

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(RecoveryTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    p=ROOT/'evidence'; p.mkdir(exist_ok=True)
    (p/'failure_recovery_results.json').write_text(json.dumps({'environment':'local SQLite/Python simulations','tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'cases':EVIDENCE},indent=2),encoding='utf-8')
    sys.exit(not result.wasSuccessful())
