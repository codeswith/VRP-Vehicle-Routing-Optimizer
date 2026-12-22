# Sensitivity analysis guide

## What it does
Sensitivity analysis re-solves the optimisation after changing one input at a time (for example vehicle capacity or demand by minus 20, minus 10, plus 10 and plus 20 percent) and records the resulting cost, distance, vehicles and unserved customers. It shows which assumptions the plan depends on and how much headroom exists before it breaks.

## Tornado chart
Bars show how far total cost moves from the baseline for each parameter across the tested range. The longest bars are the inputs that matter most; short bars are low-risk assumptions you can estimate loosely.

## Elasticity
Elasticity is the percentage change in cost for a one percent change in the parameter. A value of 0.8 means a 10 percent increase in that input raises cost about 8 percent. Values near zero mean the plan is robust to that input.

## Breaking points
When a scenario leaves customers unserved or needs another vehicle, the plan has hit a capacity or time constraint. Effective cost adds a penalty per unserved customer so stressed scenarios remain comparable. Keep operating assumptions safely away from the first breaking level.

## Interpretation tips
Fleet size and capacity usually show step changes because vehicles are discrete. Demand and speed move cost smoothly. Time-window width is often decisive in dense urban networks. Cost per km and fixed cost mostly rescale cost without changing routes, so they show high elasticity but low routing impact.
