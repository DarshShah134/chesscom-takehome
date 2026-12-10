"""Reproduce the figures quoted in the README's "My take" that are not in reports/.

Run: uv run python scripts/my_take_figures.py   (offline, from the committed rolling snapshot)

A "rating anomaly" is a wrong-sign move: the post-game rating the API reports moved against the
result (down after a win, up after a loss), measured from the reconstructed pre-game rating.
"""

import pandas as pd

g = pd.read_csv("data/processed/games_2026.csv.gz")

# Draws by round, overall and among top-quintile pairings (by mean pre-game rating).
d = g.assign(draw=g["outcome"].eq("D"), rating_mean=(g["white_pre"] + g["black_pre"]) / 2)
top = d[d["rating_mean"] >= d["rating_mean"].quantile(0.8)]
print("draw rate by round, all games:", d.groupby("round")["draw"].mean().round(3).to_dict())
print("draw rate by round, top-quintile pairings:", top.groupby("round")["draw"].mean().round(3).to_dict())

# Wrong-sign rating moves, one row per player per game.
long = []
for side, win, loss in (("white", "W", "L"), ("black", "L", "W")):
    long.append(
        pd.DataFrame(
            {
                "round": g["round"],
                "pre_end_time": g[f"{side}_pre_end_time"],
                "pre": g[f"{side}_pre"],
                "post": g[f"{side}_post"],
                "start_time": g["start_time"],
                "res": g["outcome"].map({win: 1, loss: -1, "D": 0}),
            }
        )
    )
L = pd.concat(long, ignore_index=True).dropna(subset=["pre"])
delta = L["post"] - L["pre"]
L["wrong"] = ((L["res"] == 1) & (delta < 0)) | ((L["res"] == -1) & (delta > 0))
print(f"wrong-sign moves: {int(L['wrong'].sum())} of {len(L)} player-games; in round 1: {(L.loc[L['wrong'], 'round'] == 1).mean():.1%}")

# Use the exact game selected by the rating lookup during the build.
hours = (L["start_time"] - L["pre_end_time"]) / 3600
gap = pd.cut(hours, [-1, 1, 24, 24 * 7, float("inf")], labels=["≤1 hour", "1 hour-1 day", "1-7 days", ">7 days"])
print("wrong-sign rate by time since the previous rated blitz game (%):")
print((100 * L.groupby(gap, observed=True)["wrong"].mean()).round(3).to_string())
