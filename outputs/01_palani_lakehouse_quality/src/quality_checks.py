import argparse
from pathlib import Path
import pandas as pd

def check_file(path: Path, key: str, required: list[str]):
    df=pd.read_csv(path)
    issues=[]
    for col in required:
        if col not in df.columns:
            issues.append({"record_key":"*", "reason":f"MISSING_COLUMN:{col}"})
        else:
            for idx in df.index[df[col].isna()]:
                issues.append({"record_key":str(df.loc[idx,key]) if key in df else str(idx),
                               "reason":f"NULL_REQUIRED:{col}"})
    if key in df:
        for idx in df.index[df[key].duplicated(keep=False)]:
            issues.append({"record_key":str(df.loc[idx,key]),"reason":"DUPLICATE_BUSINESS_KEY"})
    if "net_amount" in df and (df["net_amount"] < 0).any():
        for idx in df.index[df["net_amount"] < 0]:
            issues.append({"record_key":str(df.loc[idx,key]),"reason":"NEGATIVE_NET_AMOUNT"})
    return df, issues

def main():
    p=argparse.ArgumentParser(); p.add_argument("--input",default="data/raw"); p.add_argument("--output",default="data/quality")
    a=p.parse_args(); src=Path(a.input); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    specs={"patients":("patient_id",["patient_id","source_system"]),
           "appointments":("appointment_id",["appointment_id","patient_id","clinic_id"]),
           "visits":("visit_id",["visit_id","appointment_id","patient_id","clinic_id"]),
           "billing":("bill_id",["bill_id","visit_id","net_amount"]),
           "payments":("payment_id",["payment_id","bill_id","payment_amount"]),
           "clinics":("clinic_id",["clinic_id","clinic_name"])}
    score=[]
    for name,(key,required) in specs.items():
        df,issues=check_file(src/f"{name}.csv",key,required)
        bad={x["record_key"] for x in issues if x["record_key"]!="*"}
        rejected=df[df[key].astype(str).isin(bad)] if key in df else df.iloc[0:0]
        accepted=df.drop(rejected.index)
        accepted.to_csv(out/f"{name}_accepted.csv",index=False)
        rejected.to_csv(out/f"{name}_rejected.csv",index=False)
        pd.DataFrame(issues).to_csv(out/f"{name}_reject_reasons.csv",index=False)
        score.append({"dataset":name,"total":len(df),"accepted":len(accepted),
                      "rejected":len(rejected),"duplicate":sum(i["reason"]=="DUPLICATE_BUSINESS_KEY" for i in issues)})
    pd.DataFrame(score).to_csv(out/"quality_scorecard.csv",index=False)
    print(pd.DataFrame(score).to_string(index=False))
if __name__=="__main__": main()
