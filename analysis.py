"""Run with python analysis.py. All input files are local Eurostat snapshots."""
from pathlib import Path
from itertools import combinations
import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
jobs, pay = [json.loads((ROOT / "data" / (name+".json")).read_text())
             for name in ["jvs_q_nace2","nama_10_fte"]]

def series(dataset, **filters):
    """Eurostat stores a multidimensional table as a sparse, flattened array."""
    dims = dataset["dimension"]
    result = {}
    for time in dims["time"]["category"]["index"]:
        codes = dict(filters, geo="DE", time=time)
        index = 0
        for key, size in zip(dataset["id"], dataset["size"]):
            index = index * size + dims[key]["category"]["index"][codes[key]]
        result[time] = dataset["value"].get(str(index), np.nan)
    return pd.Series(result, dtype=float)

def vacancies(code, measure="JOBVAC"):
    return series(jobs, freq="Q", s_adj="NSA", nace_r2=code,
                  sizeclas="TOTAL", indic_em=measure)

# Average the four quarterly stocks. Summing them could count a vacancy repeatedly.
total = vacancies("A-S")
annual = total.groupby(total.index.str[:4]).agg(["mean","count"])
annual["salary_eur"] = series(pay, freq="A", unit="EUR")
annual = annual[annual["count"]==4].dropna().rename(columns={"mean":"open_posts"})
annual.index.name="year"
annual.to_csv(OUT/"annual.csv")
print(annual, annual.mean())

names = "Agriculture|Mining|Manufacturing|Energy|Water and waste|Construction|Trade|Transport|Hospitality|Information and communication|Finance|Real estate|Professional services|Administrative services|Public administration|Education|Health and social work|Arts and recreation|Other services".split("|")
frames = []
for code, name in zip("ABCDEFGHIJKLMNOPQRS",names):
    df = pd.DataFrame({"sector":name,"posts":vacancies(code),"rate":vacancies(code,"JVR")})
    df.index.name="period"
    df["quarter"]=df.index.str[-2:]
    df["previous"]=df.rate.shift()
    df["change"]=df.rate.diff()
    df["next_rate"]=df.rate.shift(-1)
    df["target_period"]=df.index.to_series().shift(-1)
    frames.append(df.reset_index())
panel=pd.concat(frames,ignore_index=True)
panel.to_csv(OUT/"sector_quarters.csv",index=False)
print("Missing values before processing",panel.isna().sum())

# Forecast one quarter ahead. The final quarter has no observed target.
sample=panel.dropna(subset=["next_rate","target_period"]).copy()
train=sample.target_period < "2023-Q1"
y=(sample.next_rate>=3).astype(int)
numeric=["rate","change"]
categories=["sector","quarter"]
X=sample[numeric+categories]
preprocess=ColumnTransformer([
    ("numbers",make_pipeline(SimpleImputer(strategy="median"),StandardScaler()),numeric),
    ("labels",make_pipeline(SimpleImputer(strategy="most_frequent"),
                            OneHotEncoder(handle_unknown="ignore")),categories)])
test=sample.loc[~train,["sector","period","target_period","rate","next_rate"]].copy()
test["actual"]=y[~train]
test["Persistence"]=(test.rate>=3).astype(int)
metrics={}
for name, estimator in [("KNN",KNeighborsClassifier(n_neighbors=7)),
                        ("Forest",RandomForestClassifier(n_estimators=200,random_state=42))]:
    model=make_pipeline(preprocess,estimator)
    model.fit(X[train],y[train])
    test[name]=model.predict(X[~train])
for name in ["Persistence","KNN","Forest"]:
    matrix=confusion_matrix(test.actual,test[name],labels=[0,1])
    metrics[name]=classification_report(test.actual,test[name],output_dict=True)
    metrics[name]["matrix"]=matrix.tolist()
    print(name,accuracy_score(test.actual,test[name]),matrix)
(OUT/"metrics.json").write_text(json.dumps(metrics,indent=2))
test.to_csv(OUT/"predictions.csv",index=False)

# One transaction per observed sector-quarter with a prior rate for comparison.
baskets=[]
for row in panel.dropna(subset=["rate","previous"]).itertuples():
    baskets.append({row.sector,row.quarter,"High" if row.rate>=3 else "Below 3%",
                    "Rising" if row.change>0 else "Flat or falling"})
(OUT/"transactions.txt").write_text("\n".join(" | ".join(sorted(b)) for b in baskets))

def apriori(baskets,min_support=.04):
    candidates={frozenset([item]) for b in baskets for item in b}
    frequent={}
    k=1
    while candidates:
        level={}
        for c in candidates:
            support=sum(c<=b for b in baskets)/len(baskets)
            if support>=min_support:
                level[c]=support
        frequent.update(level)
        # Join frequent sets, pruning candidates with an infrequent subset.
        candidates={a|b for a,b in combinations(level,2) if len(a|b)==k+1
                    and all(frozenset(s) in level for s in combinations(a|b,k))}
        k+=1
    return frequent

freq=apriori(baskets)
label=lambda items:" + ".join(sorted(items))
pd.DataFrame([(label(s),p) for s,p in freq.items()],columns=["items","support"]).sort_values("items").to_csv(OUT/"itemsets.csv",index=False)
rules=[]
for items,support in freq.items():
    for size in range(1,len(items)):
        for subset in combinations(items,size):
            left=frozenset(subset)
            right=items-left
            confidence=support/freq[left]
            lift=confidence/freq[right]
            if confidence>=.65 and lift>1:
                rules.append([label(left),label(right),support,confidence,lift])
rules=pd.DataFrame(rules,columns=["if","then","support","confidence","lift"]).sort_values(["lift","if"],ascending=[False,True])
rules.to_csv(OUT/"rules.csv",index=False)
print(len(baskets),rules.head(15).to_string(index=False))

# Indeed Hiring Lab, Germany. Daily posting index and monthly wage growth
# are aggregated separately so months with more days do not get extra wage weight.
postings = pd.read_csv(ROOT/"data/Indeed_DE_postings.csv")
wages = pd.read_csv(ROOT/"data/Indeed_DE_wages.csv")
posting_year = pd.to_datetime(postings.date).dt.year
wage_year = pd.to_datetime(wages.month, format="%b-%y").dt.year
indeed = pd.DataFrame({
    "Postings index": postings.groupby(posting_year).indeed_job_postings_index_SA.mean(),
    "Wage growth (%)": wages.groupby(wage_year).posted_wage_growth_yoy.mean()*100
})
indeed.index.name = "Year"
indeed.to_csv(OUT/"Indeed_DE_annual.csv")
indeed_table = indeed.reset_index().to_html(index=False, border=0, float_format="{:.1f}".format)

# Figures and a self-contained dashboard
import base64
ink,green,red="#122e43","#00796e","#bd482b"
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,
                     "axes.spines.left":False,"axes.spines.bottom":False,
                     "text.color":ink,"xtick.color":ink,"ytick.color":ink})
def save(name):
    plt.tight_layout()
    plt.savefig(OUT/(name+".png"),dpi=155,bbox_inches="tight")
    plt.close()

years=annual.index.astype(int)
fig,ax=plt.subplots(figsize=(9,4))
ax.bar(years,annual.open_posts/1e6,color=[red if y==2022 else green for y in years])
ax.set_xticks(years)
ax.set_ylabel("Average vacancies (millions)")
ax.axhline(annual.open_posts.mean()/1e6,ls="--",color=ink)
ax.set_title("Dashed line shows the 14-year mean",loc="left")
save("vacancies")
fig,ax=plt.subplots(figsize=(9,4))
ax.plot(years,annual.salary_eur/1000,"o-",color=green,lw=3)
ax.set_xticks(years)
ax.grid(axis="y",alpha=.25)
ax.set_ylabel("Annual salary (€ thousands)")
save("pay")
fig,ax=plt.subplots(figsize=(9,5))
sector=panel.groupby("sector").agg({"posts":"mean","rate":"mean"})
ax.scatter(sector.rate,sector.posts/1000,s=75,c=green)
for name in ["Administrative services","Health and social work","Manufacturing","Hospitality","Construction"]:
    r=sector.loc[name]
    ax.annotate(name,(r.rate,r.posts/1000),xytext=((-10,-3) if r.rate>4 else (9,4)),
                textcoords="offset points",ha="right" if r.rate>4 else "left")
ax.set(xlabel="Mean vacancy rate (%)",ylabel="Mean vacancies (thousands)")
ax.grid(alpha=.16)
save("sectors")
fig,axes=plt.subplots(1,2,figsize=(9,4))
for ax,name in zip(axes,["KNN","Forest"]):
    m=np.array(metrics[name]["matrix"])
    ax.imshow(m,cmap="GnBu",vmin=0,vmax=140)
    ax.set(xticks=[0,1],yticks=[0,1],xticklabels=["Below 3%","High"],yticklabels=["Below 3%","High"],
           xlabel="Predicted",ylabel="Actual",title="KNN" if name=="KNN" else "Random forest")
    for (i,j),v in np.ndenumerate(m):
        ax.text(j,i,str(v),color="white" if v>75 else ink,ha="center",va="center",fontsize=20)
save("matrices")
html=(ROOT/"template.html").read_text()
for name in ["vacancies","pay","sectors","matrices"]:
    html=html.replace("@"+name,base64.b64encode((OUT/(name+".png")).read_bytes()).decode())
rows=annual[["open_posts","salary_eur"]].copy()
rows.loc["2012–2025"]=rows.mean()
html=html.replace("@indeed",indeed_table)
html=html.replace("@data",rows.to_json(orient="index"))
# Each sector gets its own models and Apriori transactions. Pay is descriptive only.
from sklearn.base import clone
wages, employees = [json.loads((ROOT/"data"/file).read_text())
                    for file in ("nama_10_a64.json", "nama_10_a64_e.json")]
fields = {}
field_predictions = []
field_rules = []
field_years = []
for code, sector_name in zip("ABCDEFGHIJKLMNOPQRS", names):
    panel_s = panel[panel.sector == sector_name]
    annual_s = panel_s.groupby(panel_s.period.str[:4])[["posts","rate"]].mean()
    # Millions of euros divided by thousands of people.
    wage_total = series(wages, freq="A", unit="CP_MEUR", nace_r2=code, na_item="D11")
    people = series(employees, freq="A", unit="THS_PER", nace_r2=code, na_item="SAL_DC")
    annual_s["pay"] = wage_total * 1000 / people
    field_years.append(annual_s.assign(sector=sector_name).rename_axis("year").reset_index())

    mask = sample.sector == sector_name
    fit, holdout = mask & train, mask & ~train
    forecasts = test.loc[test.sector == sector_name].copy()
    scores = {}
    for key, estimator in [("KNN", KNeighborsClassifier(7)),
                           ("Forest", RandomForestClassifier(n_estimators=200, random_state=42))]:
        pipeline = make_pipeline(clone(preprocess), estimator)
        pipeline.fit(X[fit], y[fit])
        forecasts[key] = pipeline.predict(X[holdout])
    field_predictions.append(forecasts)
    for key in ["Persistence","KNN","Forest"]:
        scores[key] = confusion_matrix(forecasts.actual, forecasts[key], labels=[0,1]).ravel().tolist()

    # Drop the constant sector item before mining within one field.
    local = [basket - {sector_name} for basket in baskets if sector_name in basket]
    items = apriori(local)
    found = []
    for pair in items:
        if len(pair) < 2:
            continue
        for item in pair:
            left = pair - {item}
            confidence = items[pair] / items[left]
            lift = confidence / items[frozenset([item])]
            if confidence >= .65 and lift > 1 + 1e-10:
                found.append([label(left), item, items[pair], confidence, lift])
    found.sort(key=lambda r: (-r[-1],r[0],r[1]))
    field_rules.extend([[sector_name]+r for r in found])
    fields[sector_name] = dict(years=annual_s.to_dict("index"), scores=scores,
                               rules=found, train_high=int(y[fit].sum()))
pd.concat(field_years).to_csv(OUT/"field_annual.csv",index=False)
pd.concat(field_predictions).to_csv(OUT/"field_predictions.csv",index=False)
pd.DataFrame(field_rules,columns=["sector","if","then","support","confidence","lift"]).to_csv(
    OUT/"field_rules.csv",index=False)
html = html.replace("@fields",json.dumps(fields,allow_nan=False))

(ROOT/"Dashboard.html").write_text(html,encoding="utf-8")
