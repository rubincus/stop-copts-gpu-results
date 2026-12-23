# CoPTS-OP on the set team orienteering problem: solutions, data and verification

This repository holds the solutions, the per-run records and a verification script of the computational study of
CoPTS-OP, a cooperative tabu search on a graphics processing unit for the set team orienteering problem (STOP), reported
in the manuscript *When does exhaustive neighborhood search pay off? Reachability and cluster structure in the set
team orienteering problem*. The study covers the 72 instances of the STOP benchmark of Nguyen et al. (2025)
without an optimality proof: those of the base graphs 201pr1002, 212u1060 and 217vm1084, with two and three vehicles.
Every solution can be checked with the script included here, which uses only the Python standard library.

## Results

Two configurations were run on every instance, CoPTS-OP and a variant without its reachability filter, with five
seeds of 200 s each (720 runs). On 26 instances with two vehicles, the seed with the best value of each
configuration was extended to 600 s (52 runs); a run is deterministic for its seed, so the longer run repeats
the shorter one and then continues it. The reference values are the best and the mean of the ten runs of the large
neighborhood search (LNS) of Nguyen et al. (2025).

- The best of the five runs of CoPTS-OP at 200 s exceeds the LNS best on 32 instances, equals it on 31 and
  is below it on 9; its mean exceeds the LNS mean on 60 instances.
- Over both configurations and the extended runs, the best value exceeds the LNS best on 38 instances, equals it
  on 30 and is below it on 4.
- The runs with a candidate list restricted to the Gamma nearest customers (see Contents) raised 2 of these values
  further, kept apart from the counts above, which keep the run budget of the protocol:
  201pr1002_RND_T60_p2 with 2 vehicles, from 48828 to 48899 (Gamma = 40, seed 1) and
  217vm1084_RND_T40_p2 with 3 vehicles, from 50483 to 50516 (Gamma = 20, seed 1).
  `solutions/restricted_list_best_solutions.json` gives their routes.
- The instances of the two profit types, p1 and p2, differ only in the profits: the vertices, the clusters and the
  budget are the same, so the routes found for one are feasible for the other. Valued in this way, the routes of all
  runs (`solutions/run_solutions.json`) raise the best value of 5 instances, also kept apart from the counts above:
  201pr1002_T80_p2 with 2 vehicles, from 43880 to 44192 (LNS best 44132);
  201pr1002_RND_T80_p2 with 2 vehicles, from 50579 to 50583 (LNS best 50583);
  212u1060_T80_p2 with 2 vehicles, from 48960 to 48989 (LNS best 48975);
  212u1060_RND_T40_p1 with 3 vehicles, from 866 to 867 (LNS best 855);
  212u1060_RND_T60_p1 with 3 vehicles, from 1016 to 1017 (LNS best 1015).
  `solutions/transferred_solutions.json` gives these routes.
- With the values of the last two points, the best value exceeds the LNS best on 40 instances, equals it on
  31 and is below it on 1; the last two columns of `data/best_known_values.csv` give this value for every
  instance and its source.
- 8 instances are solved to optimality: their best known value, the higher of the LNS best and the best value
  found here, equals the bound UB0, the sum of the profits of the clusters that have a customer whose round trip from
  the depot fits in the per-vehicle budget. On 6 of them the LNS best already equals UB0; on the other
  2, the values found here are new optimal values.

`data/best_known_values.csv` gives the values of every instance.

## Verify the solutions

Python 3.8 or later is required. Download the instances (see below) and run:

```sh
python scripts/verify_solutions.py PATH/TO/stop_instances
```

The script checks the size and SHA-256 of every instance file against `data/instances_manifest.csv`; recomputes the
length of every route and the profit of every solution in `solutions/` under the conventions below; recomputes the
bound UB0 of every instance from its file, requires the profit of every certificate to equal it, and requires a
certificate for each of the 8 instances whose best known value reaches UB0; checks that the values of
`data/best_known_values.csv` are those of the verified solutions and of the recomputed bounds; and checks that the best
solution of every run has the profit of its row in the tables of runs and that the routes of all runs, valued on the
instance with the other profit type, give the values of `solutions/transferred_solutions.json`.

### Conventions

- The distance between two vertices is their Euclidean distance rounded up to the next integer
  (`EDGE_WEIGHT_TYPE: CEIL_2D` in all instance files).
- Every route starts and ends at the depot, vertex 1, which the routes of `solutions/` omit; vertex ids are those of
  the instance file.
- Every route has a length of at most `TMAX`, the per-vehicle budget of the instance file, and there are at most
  `VEHICLES` routes.
- No customer is visited twice, and the profit of a cluster is collected once when any of its customers is visited.

## Instances

The instances are not redistributed here. They are in the archive *Instances and detailed results for the set team
orienteering problem* of Nguyen et al. (2025), downloaded on 2026-12-03 from
<https://orlab.com.vn/download/instances-and-detailed-results-for-the-set-team-orienteering-problem/> (file `STOP_supp.zip`, SHA-256 `14be0b0001bda7f1762d23d3996e40e4952d274754a1e67a614c6d2b3fb2297a`). The instance files are in its folder `stop_instances`, with the
subfolders `stop_2veh` and `stop_3veh`; `data/instances_manifest.csv` lists the size and SHA-256 of the 72 files
used.

Nguyen, T. D., Martinelli, R., Pham, Q. A., Hà, M. H. (2025). The set team orienteering problem. *European Journal of
Operational Research* 321(1), 75–87. <https://doi.org/10.1016/j.ejor.2024.09.021>

## Contents

- `solutions/best_solutions.json`: for every instance, the routes of a solution with the best value found, the
  configuration, time limit and seed of the run that found it, and the length of every route.
- `solutions/certificates.json`: for every instance whose best known value equals the bound UB0, the routes of a
  feasible solution with that profit (in all of them every customer is within reach, so UB0 is the total profit), with
  the budget, UB0, the LNS best, the best value of the runs and the source of the routes. For one instance the routes
  are those found for the instance that differs only in its profits (same vertices, clusters and budget).
- `solutions/restricted_list_best_solutions.json`: the routes of the 2 values raised by the runs with a restricted
  list, with the best value of the protocol, the LNS best, Gamma, the seed and the time at which the run reached the
  value.
- `solutions/transferred_solutions.json`: the routes of the 5 values raised by the routes found for the instance
  with the other profit type, with the best value of the runs on the instance itself, the LNS best, and the instance,
  configuration, Gamma (null without a restricted list), seed and time limit of the run that found the routes.
- `solutions/run_solutions.json`: the best solution of each of the 988 runs of `data/runs.csv` and
  `data/ablation_granular_runs.csv`, with the configuration, Gamma (null without a restricted list), seed and time limit
  of the run.
- `data/best_known_values.csv`: one row per instance with the bound UB0, the LNS best, mean and time per run
  (Nguyen et al., 2025), the best value of CoPTS-OP at 200 s, the best value over both configurations and the extended
  runs, its status against the LNS best, whether it is optimal, and the configurations that reached it; the last two
  columns give the best value over all experiments, with the runs with a restricted list and the routes of the instance
  with the other profit type, and its source.
- `data/runs.csv`: one row per run of the two configurations (772 runs): best value, LNS best and mean, the first
  times at which the run attains its final value and reaches and exceeds the LNS best (empty when it does not), steps
  per walker and elapsed time. Times are read when the host collects the walkers after every epoch of 1000 steps.
- `data/ablation_granular_runs.csv` and `data/ablation_granular_summary.csv`: runs of CoPTS-OP with a candidate list
  restricted to the Gamma nearest customers, of other clusters, of the depot and of the visited customers (Gamma = 10,
  20 and 40), on a stratified sample of 24 instances with seeds 1 to 3, and their comparison with the full
  list: ratio of steps per walker and differences of the mean profits at equal time and at equal number of steps, in
  percentage points of the LNS best (restricted minus full).
- `data/ablation_granular_matched_steps.csv`: for every run with a restricted list, the steps per walker of the run of
  the full list with the same seed and the best profit of both runs at that number of steps. An improvement at the last
  matched step counts; the step and the profit of the next improvement, empty when there is none, show how close it is.
- `data/same_state.csv`: the cost of one step with and without the reachability filter from identical states (the
  empty solution, a mid-search state and the best solution of a run), with the sizes of the candidate lists and, for
  each of the two, the number of items of the step (insertions, customers visited, swaps with candidates and exchanges
  between routes) and the clock cycles of its evaluation phase and of the whole step, averaged over the walkers.
- `data/cpu_gpu.csv`: one epoch of 1000 steps of the same search on the GPU and on the CPU from the same state, with
  identical decisions: identical walkers, times (medians, minima and maxima of repeated measurements from the same
  state, every repetition ending in the same state) and throughput ratios, with the share of the kernel in the wall
  time of the same epochs of a 200 s run, which adds the cooperation on the host. The epoch was also run one step at a
  time on both devices; the last two columns give the number of walker states compared, one per walker and step, and
  how many differ in any array.
- `data/instances_manifest.csv` and `data/instances_source.json`: the instance files used and their source.
- `PUBLIC_EXPORT_MANIFEST.json`: size and SHA-256 of every other file of this repository.

## License

The contents of this repository are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (see `LICENSE`). The instance files are not included; they
remain under the terms of their source.
