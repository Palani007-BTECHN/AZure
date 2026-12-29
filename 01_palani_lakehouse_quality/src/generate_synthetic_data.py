import argparse
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate(out: Path, n: int):
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    clinics = pd.DataFrame([
        {"clinic_id": f"C{i:03d}", "clinic_name": f"CareBridge Clinic {i}",
         "city": city, "region": region, "active_flag": True}
        for i, (city, region) in enumerate([
            ("Bengaluru","South"),("Mysuru","South"),("Hyderabad","South"),
            ("Chennai","South"),("Pune","West")], 1)
    ])
    patients = pd.DataFrame({
        "patient_id":[f"P{i:07d}" for i in range(1,n+1)],
        "full_name":[f"Synthetic Patient {i}" for i in range(1,n+1)],
        "date_of_birth":[(datetime(1970,1,1)+timedelta(days=int(x))).date().isoformat() for x in rng.integers(0,18000,n)],
        "city":rng.choice(["Bengaluru","Mysuru","Hyderabad","Chennai","Pune"],n),
        "registration_date":["2026-01-01"]*n,
        "source_system":rng.choice(["clinic_a","clinic_b","partner"],n),
        "updated_at":["2026-12-01T09:00:00Z"]*n
    })
    appointments = pd.DataFrame({
        "appointment_id":[f"A{i:07d}" for i in range(1,n+1)],
        "patient_id":patients.patient_id,
        "clinic_id":rng.choice(clinics.clinic_id,n),
        "appointment_datetime":["2026-12-15T10:00:00Z"]*n,
        "appointment_status":rng.choice(["COMPLETED","CANCELLED","NO_SHOW","BOOKED"],n),
        "booking_channel":rng.choice(["WEB","PHONE","WALK_IN"],n),
        "updated_at":["2026-12-15T11:00:00Z"]*n
    })
    visits = pd.DataFrame({
        "visit_id":[f"V{i:07d}" for i in range(1,n+1)],
        "appointment_id":appointments.appointment_id, "patient_id":patients.patient_id,
        "clinic_id":appointments.clinic_id, "visit_datetime":["2026-12-15T11:30:00Z"]*n,
        "visit_type":rng.choice(["CONSULTATION","FOLLOW_UP","DIAGNOSTIC"],n),
        "visit_status":rng.choice(["COMPLETED","IN_PROGRESS"],n)
    })
    gross = rng.integers(500,10000,n)
    discount = rng.integers(0,300,n)
    billing = pd.DataFrame({
        "bill_id":[f"B{i:07d}" for i in range(1,n+1)], "visit_id":visits.visit_id,
        "bill_date":["2026-12-15"]*n, "gross_amount":gross,
        "discount_amount":discount, "net_amount":gross-discount,
        "bill_status":rng.choice(["ISSUED","PAID","PARTIAL","CANCELLED"],n),
        "updated_at":["2026-12-15T12:00:00Z"]*n
    })
    payments = pd.DataFrame({
        "payment_id":[f"PAY{i:07d}" for i in range(1,n+1)], "bill_id":billing.bill_id,
        "payment_datetime":["2026-12-15T12:30:00Z"]*n,
        "payment_amount":billing.net_amount, "payment_status":"SUCCESS",
        "payment_reference":[f"REF{i:07d}" for i in range(1,n+1)]
    })
    for name, df in [("clinics",clinics),("patients",patients),("appointments",appointments),
                     ("visits",visits),("billing",billing),("payments",payments)]:
        df.to_csv(out/f"{name}.csv",index=False)
    (out/"cdc_changes.json").write_text("[]",encoding="utf-8")
    print(f"Generated {n} synthetic rows per transactional dataset in {out}")

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",default="data/raw"); p.add_argument("--rows",type=int,default=1000)
    a=p.parse_args(); generate(Path(a.output),a.rows)
