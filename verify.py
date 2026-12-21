"""Regression checks for the supplied Eurostat snapshots after running analysis.py."""
import json
from pathlib import Path
import pandas as pd
root=Path(__file__).resolve().parent
out=root/"results"
a=pd.read_csv(out/"annual.csv")
p=pd.read_csv(out/"sector_quarters.csv")
assert len(a)==14 and a["count"].eq(4).all()
assert round(a.open_posts.mean())==1189066 and round(a.salary_eur.mean())==44536
assert len(p)==1064 and not p.duplicated(["sector","period"]).any()
assert p.change.isna().sum()==19 and p.next_rate.isna().sum()==19
test=pd.read_csv(out/"predictions.csv")
assert len(test)==228 and test.target_period.min()=="2023-Q1"
assert (test.period<test.target_period).all()
assert test.actual.eq((test.next_rate>=3).astype(int)).all()
assert (test.actual==test.KNN).sum()==190 and (test.actual==test.Forest).sum()==194
assert json.loads((out/"metrics.json").read_text())["KNN"]["matrix"]==[[124,5],[33,66]]
r=pd.read_csv(out/"rules.csv")
b=p.dropna(subset=["previous"])
for sector,n in zip(["Administrative services","Construction","Hospitality"],[55,51,50]):
    row=r[(r["if"]==sector)&(r["then"]=="High")].iloc[0]
    assert sum(b[b.sector==sector].rate>=3)==n
    assert abs(row.support-n/1045)<1e-8 and abs(row.confidence-n/55)<1e-8
html=(root/"Dashboard.html").read_text()
assert html.count("data:image/png;base64,iVBOR")==4 and "@data" not in html
print("Verified annual averages, sector records, forecasts, rules and embedded charts.")
indeed=pd.read_csv(out/"Indeed_DE_annual.csv")
assert indeed.Year.tolist()==list(range(2021,2026))
assert indeed["Postings index"].round(1).tolist()==[121.1,164.8,161.7,140.1,119.8]
assert indeed["Wage growth (%)"].round(1).tolist()==[2.6,6.6,5.3,3.8,3.0]
assert '119.8' in html and '@indeed' not in html
print("Verified both Indeed Germany series.")
