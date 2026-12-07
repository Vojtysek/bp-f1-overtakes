import matplotlib.pyplot as plt
import pandas as pd

def plot(loc, clean, distance_dict, drivers, grid, Px, Py):
    """Mapa okruhu s místy předjetí a detail startovního roštu.

    grid: tabulka position.csv (první řádky = oficiální startovní rošt)
    """
    track = loc[(loc["driver_number"] == 16) & (loc["lap_number"] == 10)]

    pts = pd.merge_asof(
        clean.sort_values("t"),
        loc[["t", "driver_number", "x", "y"]].sort_values("t"),
        on="t",
        left_by="attacker", right_by="driver_number",
        direction="nearest",
    )

    # Startovní pozice: první bod každého jezdce po startu (loc je už ořezané od `start`)
    grid = grid[grid["date"] == grid["date"].min()].set_index("driver_number")["position"]

    starting_positions = (
        loc.sort_values("t").groupby("driver_number").first()[["t", "x", "y", "D"]]
    )
    starting_positions["acronym"] = drivers.set_index("driver_number")["name_acronym"]
    starting_positions["colour"] = "#" + drivers.set_index("driver_number")["team_colour"]
    starting_positions["grid"] = grid
    starting_positions["D0"] = distance_dict.iloc[0]
    starting_positions["D0_rank"] = starting_positions["D0"].rank(ascending=False).astype(int)
    starting_positions = starting_positions.sort_values("grid")

    # D0 = náskok za cílovou čarou (rošt v Monze leží za čarou měření); jednotky ~ dm
    print(starting_positions[["acronym", "grid", "D0_rank", "D0", "y"]])

    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(16, 8))
    ax0.plot(track["x"], track["y"], color="gray", linewidth=3)
    ax0.scatter(pts["x"], pts["y"], color="red", s=20, label="předjetí")
    ax0.scatter(starting_positions["x"], starting_positions["y"],
                c=starting_positions["colour"], edgecolor="black", s=40, zorder=3, label="start")
    ax0.scatter(Px, Py, color="black", marker="x", s=60, zorder=4, label="cílová čára")
    ax0.axis("equal")
    ax0.legend()
    ax0.set_title("Okruh")
    ax1.plot(track["x"], track["y"], color="gray", linewidth=12, alpha=0.3)
    ax1.scatter(starting_positions["x"], starting_positions["y"],
                c=starting_positions["colour"], edgecolor="black", s=80, zorder=3)
    for _, r in starting_positions.iterrows():
        ax1.annotate(f"P{r['grid']} {r['acronym']} (D0 #{r['D0_rank']}, {r['D0']/10:.0f} m)",
                     (r["x"], r["y"]), xytext=(6, 0), textcoords="offset points",
                     fontsize=8, va="center",
                     color="red" if r["grid"] != r["D0_rank"] else "black")
    ax1.scatter(Px, Py, color="black", marker="x", s=80, zorder=4)
    ax1.annotate("cílová čára", (Px, Py), xytext=(6, -10), textcoords="offset points", fontsize=8)
    pad = 300
    ax1.set_xlim(starting_positions["x"].min() - pad, starting_positions["x"].max() + 6 * pad)
    ax1.set_ylim(min(starting_positions["y"].min(), Py) - pad, max(starting_positions["y"].max(), Py) + pad)
    ax1.set_aspect("equal")
    ax1.set_title("Startovní rošt")
    plt.tight_layout()
    plt.show()
