# Step 0. North Carolina early voting by party, for the midterms of 2014 to 2026.
# NC publishes who voted in each election and how, with voter ID numbers and no names. For each midterm
# I take everyone who voted in the presidential election two years before, split them by party, and
# count the share who voted early in the midterm. D share over R share is the signal.
# Needs the three voter history files in nc_voter_history/. Only the counts go into data/.
# Run: python steps/0_nc_early_vote.py

import json
import zipfile

import numpy as np
import pandas as pd

from common import DATA, ROOT

# the state file only keeps ten years, so the older midterms come from older copies of it
FILES = {"2016-12-10": (2014,), "2021-01-16": (2018,), "2026-12-06": (2022, 2026)}
ELECTION_DAY = {2012: "11/06/2012", 2014: "11/04/2014", 2016: "11/08/2016", 2018: "11/06/2018", 2020: "11/03/2020",
                2022: "11/08/2022", 2024: "11/05/2024", 2026: "11/03/2026"}
EARLY = {"ABSENTEE ONESTOP", "EARLY VOTING IN-PERSON", "ABSENTEE BY MAIL", "ABSENTEE CURBSIDE", "EARLY VOTING CURBSIDE"}

out = {}
for stamp, midterms in FILES.items():
    need = {ELECTION_DAY[y]: y for m in midterms for y in (m - 2, m)}
    got = {y: [] for y in need.values()}
    archive = zipfile.ZipFile(ROOT / "nc_voter_history" / f"{stamp}.zip")
    with archive.open(archive.namelist()[0]) as f:
        for part in pd.read_csv(f, sep="\t", usecols=["ncid", "election_lbl", "voting_method", "voted_party_cd"], dtype=str,
                                chunksize=2_000_000, encoding="latin-1"):
            part = part[part.election_lbl.isin(need)]
            if len(part) == 0:
                continue
            # hashed IDs are enough to match the same person across two elections
            who = pd.util.hash_array(part.ncid.fillna("").values)
            party = np.where(part.voted_party_cd.values == "DEM", 1, np.where(part.voted_party_cd.values == "REP", 2, 0))
            early = part.voting_method.isin(EARLY).values
            year = part.election_lbl.map(need).values
            for y in got:
                m = year == y
                if m.any():
                    got[y].append(pd.DataFrame({"who": who[m], "party": party[m], "early": early[m]}))
    votes = {y: pd.concat(v).drop_duplicates("who").set_index("who") for y, v in got.items()}
    for m in midterms:
        base = votes[m - 2][votes[m - 2].party > 0]
        early = base.index.isin(votes[m].index[votes[m].early.values])
        share = {name: float(early[(base.party == code).values].mean()) for name, code in (("D", 1), ("R", 2))}
        out[str(m)] = {"file_dated": stamp, "presidential_voters_D": int((base.party == 1).sum()), "presidential_voters_R": int((base.party == 2).sum()),
                       "early_share_D": share["D"], "early_share_R": share["R"], "early_ratio": share["D"] / share["R"]}
        print(f"{m}: early share D {share['D']:.3f}, R {share['R']:.3f}, ratio {out[str(m)]['early_ratio']:.3f}", flush=True)

note = ("North Carolina State Board of Elections voter history files (voter ID numbers, no names). Early = early in person, by mail, "
        "or curbside. The same early-vote lists are published by the state before each election day. Copies dated 2016 and 2021 are "
        "from the Internet Archive's saved copies of the state's download site.")
(DATA / "nc_early_vote.json").write_text(json.dumps({"source": note, "midterms": out}, indent=1) + "\n")
