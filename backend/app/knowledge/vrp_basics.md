# VRP basics

## What the vehicle routing problem is
The Vehicle Routing Problem (VRP) decides which vehicle serves which customers and in what order so that total cost is minimised while every constraint holds. It generalises the travelling-salesman problem and is NP-hard, so real solvers use heuristics and local search rather than exhaustive enumeration.

## Capacitated VRP (CVRP)
Each vehicle has a capacity and each customer has a demand. A route's total load must not exceed the vehicle capacity. Utilisation is load divided by capacity; very low utilisation usually means too many or too large vehicles, very high utilisation leaves no slack for demand growth.

## Time windows (VRPTW)
A customer can only be served between its earliest and latest time. Arriving early means waiting; arriving late is a violation. Tight windows force extra vehicles and longer routes because the solver cannot reorder stops freely.

## Multiple depots (MDVRP)
Vehicles start and end at one of several depots/warehouses. The solver decides both the customer-to-depot assignment and the route order, which is usually far better than assigning every customer to its nearest depot.

## Heterogeneous fleet and fixed costs
Vehicle types differ in capacity, fixed cost per vehicle used, and cost per km. Fixed costs make the solver trade fewer vehicles against longer distances.

## How this platform solves it
Google OR-Tools routing with a first-solution strategy (for example path-cheapest-arc or savings) followed by a metaheuristic (guided local search, tabu search, simulated annealing) within a time limit. Longer limits generally find better plans with diminishing returns.
