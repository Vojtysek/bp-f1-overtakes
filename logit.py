import numpy as np, pandas as pd
import statsmodels.formula.api as smf

rng = np.random.default_rng(1)
n = 3000

df = pd.DataFrame({
    "tyre_age_diff": rng.normal(0, 8, n).round(),
    "drs": rng.integers(0, 2, n),
    "circuit": rng.choice(["Austin", "Barcelona", "Monza"], n),
})

eff = df.circuit.map({"Austin": 0, "Barcelona": -0.7, "Monza": 0.6})

""" 
-2 : 12%
-1 : 27%
0  : 50%
1  : 73%
2  : 88%
...
 """

advantagePoints = -2 + 0.08 * df.tyre_age_diff + 1.0 * df.drs + eff

""" Výpočet zda-li se to v dané příložitosti povedlo
Pouze 1 pokus na předjetí v dané příležitosti
Neřeším jízdu vedle sebe a kmitání o centimetry """

df["overtake"] = rng.binomial(1, 1 / (1 + np.exp(-advantagePoints)))

m = smf.logit("overtake ~ tyre_age_diff + drs + C(circuit)", data=df).fit()
print(m.summary())
print(np.exp(m.params))
print(m.get_margeff(dummy=True).summary())

import numpy as np, pandas as pd
import statsmodels.formula.api as smf

df = pd.read_csv("opportunities.csv").dropna()

m = smf.logit("overtake ~ min_gap + tyre_age_diff + compound_diff + lap", data=df).fit()


