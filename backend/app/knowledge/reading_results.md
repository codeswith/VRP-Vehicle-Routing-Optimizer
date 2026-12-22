# Reading optimisation results

## Before versus after
Before is the legacy baseline plan and after is the optimised plan, both evaluated by the same route evaluator so figures are comparable. Savings are reported for cost, distance, vehicles and duration. Savings depend on how weak the baseline is; the greedy nearest-neighbour baseline gives a more conservative comparison.

## Key metrics
Total cost is fixed cost per vehicle plus distance cost plus driver time cost. Distance is road kilometres including the return to depot. Duration includes driving, service and waiting. Late stops are arrivals after a customer's window closed; the optimiser should report zero late stops unless unserved customers are allowed. Utilisation is average load divided by capacity.

## Warning signs
Utilisation under 50 percent suggests oversized or too many vehicles. Many waiting minutes suggest windows that are mismatched with the departure time. Unserved customers mean the fleet, duration limit or time windows are too restrictive. One very long route among short ones suggests turning on route balancing.

## Improving a plan
Increase the solver time limit, relax or widen the tightest time windows, add a second vehicle type with a smaller capacity for low-demand stops, add a depot closer to a distant cluster, or lower fixed costs only if vehicle count matters less than distance.
