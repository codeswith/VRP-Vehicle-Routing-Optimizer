# Supply chain graph

## Node and relationship types
Supplier, Depot and Customer nodes carry location, demand and time-window properties. Supplier SUPPLIES Depot relationships carry the road distance. Each optimisation run creates Route nodes for two scenarios named before and after. A Route STARTS_AT a Depot and STOPS_AT customers with a sequence number and arrival time.

## Reading the before and after graphs
In the before graph, depots reach customers through the legacy baseline routes; in the after graph the same customers are regrouped into shorter, better-sequenced routes, sometimes served from a different depot. Comparing customers per depot and routes per depot shows how workload was rebalanced.

## Typical graph questions
Which depot serves a customer before and after? Which customers share a route with a given customer? Which depot carries the most routes or demand? Which supplier feeds the busiest depot? These are answered from the graph and from run summaries.
