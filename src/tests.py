import unittest
from src.algorithm import *


class TestCargoFlow(unittest.TestCase):
    def test_complex_return_to_start(self):
        stations = {
            1: Station(1, 0, 10),
            2: Station(2, 20, 5),
            3: Station(3, 30, 15),
            4: Station(4, 40, 25),
            5: Station(5, 50, 40)
        }
        # Tracks: 1<->2, 2<->3, 3<->4, 5->4
        edges = [(1, 2), (2, 1), (2, 3), (3, 2), (3, 4), (4, 3), (5, 4)]

        graph = RailwayGraph(stations, edges, 1)
        analyzer = CargoFlowAnalyzer(graph)
        results = analyzer.solve()

        # --- ASSERTIONS ---

        # Station 5 is unreachable
        self.assertNotIn(5, results, "Station 5 should be unreachable from Station 1.")

        # Station 1 should arrive with cargo 5 (from Station 2)
        self.assertIn(5, results[1], "Station 1 should have received Cargo 5 from Station 2.")

        # Station 2 should arrive with Cargo 10 (Redistributed from Station 1)
        self.assertIn(10, results[1], "Station 1 should have received Cargo 10 through cycles.")

        # Station 4 should arrive with {5, 10, 15}
        # (5 from 2->3->4, 10 from 1->2->3->4, 15 from 3->4)
        expected_at_4 = {5, 10, 15}
        self.assertTrue(expected_at_4.issubset(results[4]), f"Station 4 missing cargo. Got {results[4]}")

    def test_gatekeeper_filter(self):
        stations = {
            1: Station(1, 0, 10),
            2: Station(2, 10, 5),  # Station 2 unloads 10
            3: Station(3, 30, 15),
            4: Station(4, 40, 25),
            5: Station(5, 50, 40)
        }
        edges = [(1, 2), (2, 1), (2, 3), (3, 2), (3, 4), (4, 3), (5, 4)]

        graph = RailwayGraph(stations, edges, 1)
        results = CargoFlowAnalyzer(graph).solve()

        # 1. Station 2 MUST arrive with 10 at some point (from Station 1)
        self.assertIn(10, results[2], "Station 2 should receive Cargo 10 from Station 1.")

        # 2. Station 3 MUST NOT have 10
        self.assertNotIn(10, results[3], "FILTER FAIL: Cargo 10 leaked past Station 2 to Station 3.")

        # 3. Station 4 MUST NOT have 10
        self.assertNotIn(10, results[4], "FILTER FAIL: Cargo 10 leaked past Station 2 to Station 4.")

        # 4. Station 1 should have 5 (returned from 2)
        self.assertIn(5, results[1], "Station 1 should receive Cargo 5 from Station 2.")

    def test_isolated_start(self):
        stations = {
            1: Station(1, 0, 10),
            2: Station(2, 20, 5),
            3: Station(3, 30, 15),
            4: Station(4, 40, 25),
            5: Station(5, 50, 40)
        }
        edges = [(2, 1), (2, 3), (3, 4), (4, 3), (3, 2), (5, 4)]

        graph = RailwayGraph(stations, edges, 1)
        analyzer = CargoFlowAnalyzer(graph)
        results = analyzer.solve()
        # Based on your current Reachable logic, only {1} is visited.
        self.assertEqual(len(results), 1, "Only the starting station should be reachable.")

        # 2. Station 1 must arrive empty
        self.assertEqual(results[1], set(), "Station 1 must arrive empty.")

    def test_oscillating_cycle(self):
        """
        Scenario: 1 -> 2 -> 3 -> 1
        - 1 loads 10
        - 2 unloads 10, loads 20
        - 3 unloads 20, loads 10
        Expectation: Fixed-point stability.
        - Station 1 arrives with {10} (from 3)
        - Station 2 arrives with {10} (from 1)
        - Station 3 arrives with {20} (from 2)
        """
        stations = {
            1: Station(1, 0, 10),
            2: Station(2, 10, 20),
            3: Station(3, 20, 10)
        }
        edges = [(1, 2), (2, 3), (3, 1)]
        graph = RailwayGraph(stations, edges, 1)
        results = CargoFlowAnalyzer(graph).solve()

        # Station 1 receives 10 from 3
        self.assertIn(10, results[1])
        # Station 2 receives 10 from 1
        self.assertIn(10, results[2])
        # Station 3 receives 20 from 2
        self.assertIn(20, results[3])
        # Station 3 should NOT have 10 (it arrives from 2, which unloads 10)
        self.assertNotIn(10, results[3])

    def test_empty_graph(self):
        """
        Scenario: 0 0 (Empty input)
        Expectation: Should handle gracefully, likely returning an empty dict or
        handling the fact that start_id isn't in stations.
        """
        stations = {}
        edges = []
        # If we try to start at 1 but it doesn't exist:
        try:
            graph = RailwayGraph(stations, edges, 1)
        except ValueError:
           self.assertRaises(ValueError)


if __name__ == "__main__":
    unittest.main()