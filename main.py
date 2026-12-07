import numpy as np, pandas as pd
import statsmodels.formula.api as smf

df = pd.read_csv("opportunities.csv").dropna()
df["pair"] = df["attacker"].astype(str) + "-" + df["defender"].astype(str)

m = smf.logit("overtake ~ gap_start + tyre_age_diff + compound_diff + lap", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": pd.factorize(df["pair"])[0]})

print(m.summary())
print(np.exp(m.params))
print(m.get_margeff().summary()) 

m.save("model.pickle")

from sklearn.metrics import roc_auc_score, confusion_matrix

train = df[df["lap"] <= 35]
test = df[df["lap"] > 35]

mt = smf.logit("overtake ~ gap_start + tyre_age_diff + compound_diff + lap", data=train).fit(disp=0)
p = mt.predict(test)

print("AUC trénink:", roc_auc_score(train["overtake"], mt.predict(train)))
print("AUC test:   ", roc_auc_score(test["overtake"], p))
print(confusion_matrix(test["overtake"], p > 0.5))
print("průměrná predikce:", p.mean(), "skutečnost:", test["overtake"].mean())

""" 
                        model: nepředjede        model: předjede  
Skutečně nepředjel      25                       8 
Skutečně předjel        2                        12 
"""

# šance na předjetí = Λ(-0,35 - 3,55 · gap_start + 0,163 · tyre_age_diff - 0,216 · compound_diff + 0,005 · lap)