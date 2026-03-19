from collections import defaultdict, deque
from typing import Dict, List, Tuple, Set, NamedTuple


class Station(NamedTuple):
    id: int
    unload: int
    load: int


class RailwayGraph:
    def __init__(self, stations: Dict[int, Station], edges: List[Tuple[int, int]], start_id: int):
        if len(stations) <= 0 or len(edges) <= 0 or start_id not in stations.keys():
            raise ValueError
        self.stations = stations
        self.start_id = start_id
        self.adj = defaultdict(list)
        for u, v in edges:
            self.adj[u].append(v)

        self.all_cargos = sorted({c for s in stations.values() for c in (s.unload, s.load)})
        self.cargo_to_idx = {c: i for i, c in enumerate(self.all_cargos)}
        self.idx_to_cargo = {i: c for c, i in self.cargo_to_idx.items()}
        self.num_cargos = len(self.all_cargos)
        self.reachable = self._compute_reachability()

    def _compute_reachability(self) -> Set[int]:
        """
        return only reachable nodes
        """
        visited = {self.start_id}
        stack = [self.start_id]
        while stack:
            u = stack.pop()
            for v in self.adj[u]:
                if v not in visited:
                    visited.add(v)
                    stack.append(v)
        return visited


class CargoFlowAnalyzer:
    def __init__(self, graph: RailwayGraph):
        self.graph = graph

    def solve(self) -> Dict[int, Set[int]]:
        """
        solves problem using optimized algorithm based on bitmasks
        """
        # 1. Initialize all arrivals and departures to 0 (empty)

        arrival_masks = {node: 0 for node in self.graph.reachable}
        departure_masks = {node: 0 for node in self.graph.reachable}

        start_id = self.graph.start_id

        # We explicitly set departure from station 1 to 0 (no loading).
        departure_masks[start_id] = 0

        # Even though its departure is 0, it will "visit" its neighbors.
        worklist = deque([start_id])
        in_worklist = {start_id}

        while worklist:
            u = worklist.popleft()
            in_worklist.remove(u)

            out_u = departure_masks[u]

            for v in self.graph.adj[u]:
                if v not in self.graph.reachable: continue

                # Station 'v' receives whatever was on the train leaving 'u'
                # Even if out_u is 0, we still process 'v' the first time
                # to allow 'v' to perform its own LOAD operation.

                # Check if this arrival brings new info OR if it's the first visit to 'v'
                old_arr = arrival_masks[v]
                new_arr = old_arr | out_u

                # We calculate the departure for 'v'
                # This is where the load happens for the first time!
                new_dep = self._transfer(v, new_arr)

                # If the arrival changed OR the departure changed, we must propagate
                if new_arr != old_arr or new_dep != departure_masks[v]:
                    arrival_masks[v] = new_arr
                    departure_masks[v] = new_dep

                    if v not in in_worklist:
                        worklist.append(v)
                        in_worklist.add(v)

        return self._decompress(arrival_masks)

    def _transfer(self, s_id: int, mask: int) -> int:
        """
        Applies the station's cargo rules to the incoming train's cargo mask.
        """
        s = self.graph.stations[s_id]

        # Create bit-filters for the specific cargo types at this station
        u_bit = 1 << self.graph.cargo_to_idx[s.unload]
        l_bit = 1 << self.graph.cargo_to_idx[s.load]

        return (mask & ~u_bit) | l_bit

    def _decompress(self, masks: Dict[int, int]) -> Dict[int, Set[int]]:
        """
        Converts optimized bitmasks back into human-readable sets of cargo IDs.
        """
        return {
            s_id: {
                self.graph.idx_to_cargo[i]
                for i in range(self.graph.num_cargos)
                if (m >> i) & 1
            }
            for s_id, m in masks.items()
        }