"""Verifies the solutions of this repository (Python 3.8 or later, standard library only).

usage: python scripts/verify_solutions.py INSTANCE_DIR
INSTANCE_DIR is the folder stop_instances of the benchmark of Nguyen et al. (2025), with the subfolders stop_2veh and
stop_3veh. The script
1. checks the size and SHA-256 of every instance file listed in data/instances_manifest.csv;
2. recomputes the length of every route and the collected profit of every solution of solutions/best_solutions.json,
   solutions/restricted_list_best_solutions.json, solutions/transferred_solutions.json and solutions/certificates.json:
   distances are Euclidean distances rounded up (CEIL_2D; EUC_2D and ATT are also supported), every route starts and
   ends at the depot (vertex 1, omitted in the files), its length is at most TMAX, there are at most VEHICLES routes,
   no customer is visited twice and the profit of a cluster is collected once;
3. recomputes from every instance file the bound UB0, the sum of the profits of the clusters that have a customer whose
   round trip from the depot fits in TMAX; requires the profit of every certificate to equal it, and requires one
   certificate for every instance whose best known value (the higher of the LNS best and the best value found here)
   reaches UB0, EXPECTED_CERTIFICATES in all;
4. checks that the values of data/best_known_values.csv are those of the verified solutions and the recomputed bounds;
5. checks that the best solution of every run, in solutions/run_solutions.json, is feasible and has the profit of its row
   in data/runs.csv or data/ablation_granular_runs.csv, and values its routes on the instance with the other profit type
   (p1 for p2 and p2 for p1: same vertices, clusters and budget), which must give solutions/transferred_solutions.json.
It exits with status 1 if any check fails.
"""
import csv
import hashlib
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECTED_CERTIFICATES = 8  # instances solved to optimality in the manuscript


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


def ub0(inst):
    """Bound UB0: the profits of the clusters that have a customer whose round trip from the depot fits in TMAX."""
    reach = {inst["cluster_of"][v] for v in range(1, inst["n"])
             if dist(inst, 0, v) + dist(inst, v, 0) <= inst["tmax"]}
    return sum(inst["profit"][c] for c in reach - {0, None})


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def other_profit_type(name):
    """Name of the instance with the same vertices, clusters and budget and the other profit type."""
    return name[:-1] + {"1": "2", "2": "1"}[name[-1]]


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
    cache = {}

    def instance(name, m):
        key = (name, int(m))
        if key not in cache:
            inst = read_instance(os.path.join(folder, f"stop_{int(m)}veh", name + ".sop"))
            cache[key] = (inst, ub0(inst))
        return cache[key]

    # 2. solutions: best values of the protocol, values raised by the runs with a restricted list and by the routes of
    #    the instance with the other profit type, and certificates of the optimal values, whose profit must equal the
    #    bound UB0 recomputed from the instance file
    def verify(name, label, plural):
        path = os.path.join(ROOT, "solutions", name)
        if not os.path.exists(path):
            print(f"missing file solutions/{name}")
            return {}, 1
        with open(path, encoding="utf-8") as f:
            sols = json.load(f)
        verified, nbad = {}, 0
        for s in sols:
            inst, u = instance(s["instance"], s["m"])
            ok, profit, lengths = check_solution(inst, s["routes"])
            good = ok and profit == s["profit"] and lengths == s["route_lengths"]
            if "ub0" in s:
                good = good and profit == u == s["ub0"]
            nbad += not good
            if good:
                verified[(s["instance"], int(s["m"]))] = profit
            else:
                print(f"{label} of {s['instance']} m={s['m']} FAILED: profit {profit} (stated {s['profit']}), "
                      f"lengths {lengths}, budget {inst['tmax']:.0f}"
                      + (f", UB0 {u:.0f} (stated {s['ub0']})" if "ub0" in s else ""))
        print(f"{len(sols) - nbad} of {len(sols)} {plural} verified")
        return verified, nbad

    best, nbad = verify("best_solutions.json", "solution", "solutions")
    bad += nbad
    restricted, nbad = verify("restricted_list_best_solutions.json", "solution of a run with a restricted list",
                              "solutions of the runs with a restricted list")
    bad += nbad
    transferred, nbad = verify("transferred_solutions.json", "solution found for the other profit type",
                               "solutions found for the other profit type")
    bad += nbad
    certs, nbad = verify("certificates.json", "certificate of optimality", "certificates of optimality")
    bad += nbad
    # 3. and 4. table of best values, bound UB0 and certificates
    with open(os.path.join(ROOT, "data", "best_known_values.csv"), encoding="utf-8") as f:
        table = list(csv.DictReader(f))
    mism, optimal = [], set()
    for r in table:
        k = (r["instance"], int(r["m"]))
        u = instance(*k)[1]
        if float(r["ub0"]) != u:
            mism.append(f"{k[0]} m={k[1]}: ub0 {r['ub0']}, recomputed {u:g}")
        if best.get(k) != float(r["best_value"]):
            mism.append(f"{k[0]} m={k[1]}: best_value {r['best_value']}, verified {best.get(k)}")
        if (r["best_value_equals_ub0"] == "yes") != (float(r["best_value"]) >= u):
            mism.append(f"{k[0]} m={k[1]}: best_value_equals_ub0 {r['best_value_equals_ub0']}")
        top = max(best.get(k, -1), restricted.get(k, -1), transferred.get(k, -1))
        if float(r["best_value_all_experiments"]) != top:
            mism.append(f"{k[0]} m={k[1]}: best_value_all_experiments {r['best_value_all_experiments']}, verified {top}")
        if max(float(r["lns_best"]), top) >= u:
            optimal.add(k)
    for line in mism:
        print("data/best_known_values.csv:", line)
    print(f"{len(table) - len({m.split(':')[0] for m in mism})} of {len(table)} rows of data/best_known_values.csv "
          f"agree with the verified solutions and the recomputed bounds")
    bad += len(mism)
    missing, extra = sorted(optimal - set(certs)), sorted(set(certs) - optimal)
    cert_ok = not missing and not extra and len(optimal) == EXPECTED_CERTIFICATES
    print(f"{len(optimal)} instances have a best known value equal to UB0 and {len(certs)} verified certificates "
          f"(expected {EXPECTED_CERTIFICATES}): {'OK' if cert_ok else 'FAILED'}"
          + (f"; without certificate {missing}" if missing else "") + (f"; not optimal {extra}" if extra else ""))
    bad += not cert_ok
    # 5. best solution of every run, and its value on the instance with the other profit type
    records = {}
    with open(os.path.join(ROOT, "data", "runs.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            records[(r["instance"], int(r["m"]), r["configuration"], None, int(r["time_limit_s"]),
                     int(r["seed"]))] = int(r["best_profit"])
    with open(os.path.join(ROOT, "data", "ablation_granular_runs.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            records[(r["instance"], int(r["m"]), "CoPTS-OP_restricted_list", int(r["gamma"]), 200,
                     int(r["seed"]))] = int(r["best_profit"])
    with open(os.path.join(ROOT, "solutions", "run_solutions.json"), encoding="utf-8") as f:
        sols = json.load(f)
    own, other, nbad = {}, {}, 0
    for s in sols:
        k, twin = (s["instance"], int(s["m"])), (other_profit_type(s["instance"]), int(s["m"]))
        run = k + (s["configuration"], s["gamma"], int(s["time_limit_s"]), int(s["seed"]))
        ok, profit, lengths = check_solution(instance(*k)[0], s["routes"])
        feasible, value, _ = check_solution(instance(*twin)[0], s["routes"])
        good = (ok and feasible and profit == s["profit"] == records.pop(run, None)
                and lengths == s["route_lengths"])
        if not good:
            print(f"solution of the run {run} FAILED: profit {profit} (stated {s['profit']}), lengths {lengths}")
        nbad += not good
        own[k], other[twin] = max(own.get(k, -1), profit), max(other.get(twin, -1), value)
    print(f"{len(sols) - nbad} of {len(sols)} solutions of the runs verified, with the profits of the tables of runs"
          + (f"; {len(records)} runs without a solution" if records else ""))
    raised = {k: v for k, v in other.items() if v > own.get(k, -1)}
    print(f"{len(raised)} instances raised by the routes found for the other profit type: "
          f"{'the values of solutions/transferred_solutions.json' if raised == transferred else 'FAILED'}")
    bad += nbad + len(records) + (raised != transferred)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
