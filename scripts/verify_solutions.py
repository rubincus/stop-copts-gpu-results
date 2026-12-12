"""Verifies the solutions of this repository (Python 3.8 or later, standard library only).

usage: python scripts/verify_solutions.py INSTANCE_DIR
INSTANCE_DIR is the folder stop_instances of the benchmark of Nguyen et al. (2025), with the subfolders stop_2veh and
stop_3veh. The script
1. checks the size and SHA-256 of every instance file listed in data/instances_manifest.csv;
2. recomputes the length of every route and the collected profit of every solution of solutions/best_solutions.json:
   distances are Euclidean distances rounded up (CEIL_2D; EUC_2D and ATT are also supported), every route starts and
   ends at the depot (vertex 1, omitted in the files), its length is at most TMAX, there are at most VEHICLES routes,
   no customer is visited twice and the profit of a cluster is collected once;
3. checks that the best values of data/best_known_values.csv are those of the verified solutions.
It exits with status 1 if any check fails.
"""
import csv
import hashlib
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_instance(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = [ln.strip() for ln in f]
    header, k = {}, 0
    while k < len(lines) and not lines[k].upper().startswith("NODE_COORD_SECTION"):
        if ":" in lines[k]:
            key, val = lines[k].split(":", 1)
            header[key.strip().upper()] = val.strip()
        k += 1
    n = int(header["DIMENSION"])
    xy = [None] * n
    k += 1
    while k < len(lines) and not lines[k].upper().split(":")[0].strip().endswith("_SET_SECTION"):
        parts = lines[k].split()
        if len(parts) >= 3:
            xy[int(parts[0]) - 1] = (float(parts[1]), float(parts[2]))
        k += 1
    k += 1
    cluster_of, profit = [None] * n, []
    while k < len(lines):
        parts = lines[k].split()
        k += 1
        if not parts or parts[0].upper() == "EOF":
            continue
        cid, prof = int(parts[0]), float(parts[1])
        if cid != len(profit):
            raise ValueError(f"{path}: cluster ids are not consecutive")
        profit.append(prof)
        for v in parts[2:]:
            if v != "-1":
                cluster_of[int(v) - 1] = cid
    return {"n": n, "tmax": float(header["TMAX"]), "vehicles": int(header.get("VEHICLES", "1")),
            "type": header.get("EDGE_WEIGHT_TYPE", "EUC_2D").upper(), "xy": xy, "cluster_of": cluster_of,
            "profit": profit}


def dist(inst, i, j):
    (xi, yi), (xj, yj) = inst["xy"][i], inst["xy"][j]
    d = math.hypot(xi - xj, yi - yj)
    if inst["type"] == "CEIL_2D":
        return int(math.ceil(d - 1e-9))
    if inst["type"] == "EUC_2D":
        return int(d + 0.5)
    if inst["type"] == "ATT":
        r = math.sqrt(((xi - xj) ** 2 + (yi - yj) ** 2) / 10.0)
        t = int(r + 0.5)
        return t + 1 if t < r else t
    raise ValueError(inst["type"])


def check_solution(inst, routes):
    lengths, seen, dup = [], set(), 0
    for r in routes:
        path = [0] + [v - 1 for v in r] + [0]
        lengths.append(sum(dist(inst, a, b) for a, b in zip(path, path[1:])))
        for v in r:
            dup += (v - 1) in seen
            seen.add(v - 1)
    covered = {inst["cluster_of"][v] for v in seen} - {0}
    profit = sum(inst["profit"][c] for c in covered)
    ok = (len(routes) <= inst["vehicles"] and dup == 0 and 0 not in seen
          and all(length <= inst["tmax"] for length in lengths))
    return ok, profit, lengths


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    folder = sys.argv[1]
    bad = 0
    # 1. instance files
    with open(os.path.join(ROOT, "data", "instances_manifest.csv"), encoding="utf-8") as f:
        manifest = list(csv.DictReader(f))
    for row in manifest:
        p = os.path.join(folder, row["path"])
        if not os.path.exists(p):
            print(f"missing instance file {row['path']}")
            bad += 1
        elif os.path.getsize(p) != int(row["bytes"]) or sha256(p) != row["sha256"]:
            print(f"instance file {row['path']} differs from the manifest")
            bad += 1
    print(f"{len(manifest) - bad} of {len(manifest)} instance files match the manifest")
    # 2. solutions
    with open(os.path.join(ROOT, "solutions", "best_solutions.json"), encoding="utf-8") as f:
        sols = json.load(f)
    verified, nbad = {}, 0
    for s in sols:
        inst = read_instance(os.path.join(folder, f"stop_{s['m']}veh", s["instance"] + ".sop"))
        ok, profit, lengths = check_solution(inst, s["routes"])
        good = ok and profit == s["profit"] and lengths == s["route_lengths"]
        nbad += not good
        if good:
            verified[(s["instance"], int(s["m"]))] = profit
        else:
            print(f"solution of {s['instance']} m={s['m']} FAILED: profit {profit} (stated {s['profit']}), "
                  f"lengths {lengths}, budget {inst['tmax']:.0f}")
    print(f"{len(sols) - nbad} of {len(sols)} solutions verified")
    bad += nbad
    # 2b. certificates of the optimal values: feasible solutions whose profit equals the bound UB0
    cpath = os.path.join(ROOT, "solutions", "certificates.json")
    if os.path.exists(cpath):
        with open(cpath, encoding="utf-8") as f:
            certs = json.load(f)
        cbad = 0
        for s in certs:
            inst = read_instance(os.path.join(folder, f"stop_{s['m']}veh", s["instance"] + ".sop"))
            ok, profit, lengths = check_solution(inst, s["routes"])
            good = ok and profit == s["profit"] == s["ub0"] and lengths == s["route_lengths"]
            cbad += not good
            if not good:
                print(f"certificate of {s['instance']} m={s['m']} FAILED: profit {profit}, UB0 {s['ub0']}")
        print(f"{len(certs) - cbad} of {len(certs)} certificates of optimality verified")
        bad += cbad
    # 3. table of best values
    with open(os.path.join(ROOT, "data", "best_known_values.csv"), encoding="utf-8") as f:
        table = list(csv.DictReader(f))
    mism = [r["instance"] for r in table
            if verified.get((r["instance"], int(r["m"]))) != float(r["best_value"])]
    print(f"{len(table) - len(mism)} of {len(table)} rows of data/best_known_values.csv agree with the solutions")
    bad += len(mism)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
