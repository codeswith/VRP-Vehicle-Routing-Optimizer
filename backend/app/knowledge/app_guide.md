# Platform guide

## Workflow
Upload a CSV of locations on the Data page, review the network, set parameters on the Optimise page and run. The Dashboard shows routes before and after on a map, with cost comparison and a route table. The Supply chain page shows the Neo4j graph of suppliers, depots and customers with before and after flows. Sensitivity re-solves the plan under changed assumptions. AI Studio answers questions using your data and results.

## CSV format
Required columns are lat and lon. Recommended columns: id, name, type (supplier, depot or customer), demand, tw_start and tw_end (HH:MM), service_min and parent. If there is no type column, the first row is the depot. A depot row's parent can name its upstream supplier, and a customer's parent can name a preferred depot for the baseline plan. Up to 500 locations are supported.

## Tiers in the supply chain
Suppliers feed depots (distribution centres or warehouses) and depots deliver to customers. The VRP optimises the depot-to-customer last mile; supplier links are shown for network context and stored in the graph.

## Where results are stored
Datasets, runs and sensitivity results live in PostgreSQL. The supply chain graph and route scenarios live in Neo4j as Supplier, Depot, Customer and Route nodes with SUPPLIES, STARTS_AT and STOPS_AT relationships, which allows graph questions such as which depot serves a customer before and after optimisation.

## AI Studio
Questions are answered with retrieval-augmented generation: relevant facts are retrieved from the knowledge base, your datasets, runs, sensitivity findings and the Neo4j graph, then Claude composes a cited answer. Select a run in the header so questions are grounded in it.
