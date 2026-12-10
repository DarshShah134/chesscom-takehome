"""Reproduce the figures quoted in the README's "My take" that are not in reports/.

Run: uv run python scripts/my_take_figures.py   (offline; needs the cached archives in data/raw/)

A "rating anomaly" is a wrong-sign move: the post-game rating the API reports moved against the
result (down after a win, up after a loss), measured from the reconstructed pre-game rating.
"""

import os

import numpy as np
import pandas as pd

from ttpredict.api import Client
from ttpredict.collect import fetch_archives, month_of, prev_month
from ttpredict.dataset import _feed_history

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
                "player": g[side],
                "pre": g[f"{side}_pre"],
                "post": g[f"{side}_post"],
                "start_time": g["start_time"],
                "url": g["url"],
                "res": g["outcome"].map({win: 1, loss: -1, "D": 0}),
            }
        )
    )
L = pd.concat(long, ignore_index=True).dropna(subset=["pre"])
delta = L["post"] - L["pre"]
L["wrong"] = ((L["res"] == 1) & (delta < 0)) | ((L["res"] == -1) & (delta > 0))
print(f"wrong-sign moves: {int(L['wrong'].sum())} of {len(L)} player-games; in round 1: {(L.loc[L['wrong'], 'round'] == 1).mean():.1%}")

# Time since the player's previous rated blitz game: the same as-of lookup as ratings.py.
keys = set()
for p, t in zip(L["player"], L["start_time"]):
    y, m = month_of(int(t))
    keys.update({(p, y, m), (p, *prev_month(y, m))})
keys = [k for k in keys if os.path.exists(f"data/raw/player/{k[0]}/games/{k[1]}/{k[2]:02d}.json.gz")]
h = pd.concat([fetch_archives(Client(offline=True), keys, workers=8), _feed_history(g)], ignore_index=True)
h = h[(h["time_class"] == "blitz") & h["rated"].astype(bool) & (h["rules"] == "chess")].copy()
h["end_time"] = h["end_time"].astype("int64")
h = h.sort_values(["player", "end_time"]).drop_duplicates(["player", "url"])
h["prev_end"] = h.groupby("player")["end_time"].shift(1)
h = h.rename(columns={"url": "matched_url", "end_time": "et"}).sort_values("et")
q = L[["player", "start_time", "url", "wrong"]].copy()
q["start_time"] = q["start_time"].astype("int64")
q = q.sort_values("start_time")
m = pd.merge_asof(q, h[["player", "et", "prev_end", "matched_url"]], left_on="start_time", right_on="et", by="player")
last = np.where(m["matched_url"] == m["url"], m["prev_end"], m["et"])
gap = pd.cut((m["start_time"] - last) / 3600, [-1, 1, 24, 24 * 7, 1e9], labels=["<1 hour", "1 hour-1 day", "1-7 days", ">7 days"])
print("wrong-sign rate by time since the previous rated blitz game (%):")
print((100 * m.groupby(gap, observed=True)["wrong"].mean()).round(3).to_string())
