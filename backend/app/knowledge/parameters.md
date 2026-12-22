# Parameter glossary

## Fleet parameters
Vehicle types are defined per depot: count is the number of vehicles of that type available at each depot, capacity is the maximum load in demand units, fixed cost is paid once per vehicle used, cost per km is variable cost, and max distance limits one route's length. Using fewer vehicles saves fixed cost but may lengthen routes.

## Speed, circuity and departure
Travel distance is the straight-line (haversine) distance multiplied by the road circuity factor (typically 1.2 to 1.5 in cities). Travel time is road distance divided by average speed. Departure time is the earliest time vehicles may leave the depot, in minutes after midnight.

## Max route duration and driver cost
Max route duration limits start-to-end time including driving, service and waiting. Cost per hour charges driver time against each route's duration. Lowering the duration limit forces more, shorter routes.

## Time windows, service time and waiting
Use time windows turns customer delivery windows on or off. Service time is minutes spent at each stop; a per-customer value overrides the default. Max wait is how long a vehicle may idle before a window opens.

## Unserved customers and penalties
If Allow unserved is on, the solver may drop customers when serving them costs more than the penalty. This keeps an overloaded scenario solvable and shows exactly which customers fall out. With it off, an infeasible problem returns an error explaining why.

## Objective and balancing
Objective cost minimises money (fixed, distance and time costs); objective distance minimises kilometres only. Balance routes adds a penalty on the spread between route lengths for fairer driver workloads at slightly higher total cost.

## Solver settings
First solution strategy builds the initial plan, the metaheuristic improves it, and the time limit bounds the search. Guided local search is the strongest default for most problems.

## Baseline strategy
The before plan assigns each customer to its preferred (parent) or nearest depot, then either fills vehicles in dispatch order (sequential) or builds routes with greedy nearest neighbour. The sequential baseline mimics manual planning; nearest neighbour is a stronger and more conservative comparison.
