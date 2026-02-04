The EPANET networks released are purely for visualization purposes.
We recommend inspecting these networks using the EPANET.js web interface, which allows you to view them overlaid directly on the map of the Netherlands.
This should give you a better understanding of the system.

You can use them as a starting point for your models. However, the Excel files are the ground truth describing all problem entities.
While the topology reflects the actual system, other parameters (demands, electricity prices, etc.) will be dynamically modified by the evaluator.
Thus using these networks will not reproduce the actual hydraulic behavior used in evaluation.
For example, all possible sources have been listed but are unconnected.
On the other hand, only the possible inter-provincial pipes have been laid down with a maximum diameter (see the national network), while the complete list of possible provincial pipes are in the connection's static_properties Excel file.