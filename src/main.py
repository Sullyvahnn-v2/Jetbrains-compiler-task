import json
import sys
import time
from pathlib import Path
from typing import Iterator
from src.algorithm import *

def generate_html_report(graph: RailwayGraph, results: Dict[int, Set[int]], filename="debugger.html"):
    """
    generates html file with graph visualisation to make debugging easier
    """
    # 1. Prepare Node Data with metadata for the JS side
    nodes = []
    for s_id, station in graph.stations.items():
        # What arrives at this station
        arr_cargo = sorted(list(results.get(s_id, set())))
        is_reachable = s_id in graph.reachable

        # Calculate what DEPARTS (for debugging the transfer)
        # We simulate one transfer here just for the UI tooltip
        u_bit = 1 << graph.cargo_to_idx.get(station.unload, 0) if station.unload in graph.cargo_to_idx else 0
        l_bit = 1 << graph.cargo_to_idx.get(station.load, 0) if station.load in graph.cargo_to_idx else 0

        nodes.append({
            "id": s_id,
            "label": f"Station {s_id} Unloads: {station.unload} | Loads: {station.load}",
            "cargos": arr_cargo,
            "details": {
                "unload": station.unload,
                "load": station.load,
                "reachable": is_reachable
            },
            "color": {
                "background": "#97C2FC" if is_reachable else "#e0e0e0",
                "border": "#2B7CE9" if is_reachable else "#bdc3c7"
            }
        })

    edges = []
    for u in graph.adj:
        for v in graph.adj[u]:
            edges.append({"from": u, "to": v, "arrows": "to"})

    # 2. Build the HTML with a dual-pane layout (Graph + Info Panel)
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Railway Data-Flow Debugger</title>
            <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
            <style>
                body {{ margin: 0; display: flex; height: 100vh; font-family: 'Segoe UI', sans-serif; background: #f0f2f5; }}
                #sidebar {{ width: 320px; background: #2c3e50; color: white; padding: 20px; box-shadow: 4px 0 10px rgba(0,0,0,0.2); z-index: 10; overflow-y: auto; }}
                #main {{ flex-grow: 1; position: relative; }}
                #mynetwork {{ width: 100%; height: 100%; }}
                .card {{ background: #34495e; padding: 15px; border-radius: 8px; margin-top: 15px; line-height: 1.6; }}
                .cargo-tag {{ display: inline-block; background: #e74c3c; color: white; padding: 3px 10px; border-radius: 12px; margin: 3px; font-size: 12px; font-weight: bold; }}
                h2 {{ color: #3498db; margin: 0 0 20px 0; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
                select {{ width: 100%; padding: 10px; cursor: pointer; border-radius: 5px; background: #ecf0f1; }}
            </style>
        </head>
        <body>
            <div id="sidebar">
                <h2>Railway Debugger</h2>
                <label><b>Find Cargo Path:</b></label>
                <select id="cargoSelect" onchange="updateVisualization()">
                    <option value="ALL">-- Show Entire Network --</option>
                    {"".join(f'<option value="{c}">Cargo {c}</option>' for c in graph.all_cargos)}
                </select>

                <div id="nodeDetails" class="card">
                    <p><i>Click a station node to inspect arriving cargo and track rules.</i></p>
                </div>
            </div>

            <div id="main">
                <div id="mynetwork"></div>
            </div>

            <script>
                const nodesData = {json.dumps(nodes)};
                const edgesData = {json.dumps(edges)};

                const nodes = new vis.DataSet(nodesData);
                const edges = new vis.DataSet(edgesData);

                const options = {{
                    nodes: {{
                        shape: 'dot',
                        size: 35,
                        font: {{ size: 16, face: 'Tahoma', strokeWidth: 4, strokeColor: '#ffffff' }},
                        borderWidth: 2,
                        shadow: true
                    }},
                    edges: {{
                        width: 2,
                        selectionWidth: 4,
                        arrows: {{ to: {{ enabled: true, scaleFactor: 0.8 }} }},
                        color: {{ color: '#95a5a6', highlight: '#3498db', hover: '#2980b9' }},
                        smooth: {{
                            enabled: true,
                            type: 'curvedCW', // Prevents overlapping on bi-directional tracks
                            roundness: 0.15
                        }}
                    }},
                    physics: {{
                        enabled: true,
                        barnesHut: {{
                            gravitationalConstant: -3000, // Stronger repulsion for clarity
                            centralGravity: 0.3,
                            springLength: 180,
                            springConstant: 0.05,
                            damping: 0.09
                        }},
                        stabilization: {{ iterations: 1000 }} // Pre-calculates positions before showing
                    }},
                    interaction: {{
                        hover: true,
                        tooltipDelay: 200
                    }}
                }};

                const network = new vis.Network(document.getElementById('mynetwork'), {{ nodes, edges }}, options);

                network.on("click", function (params) {{
                    if (params.nodes.length > 0) {{
                        const node = nodesData.find(n => n.id === params.nodes[0]);
                        const cargoHtml = node.cargos.length ? 
                            node.cargos.map(c => `<span class="cargo-tag">ID ${{c}}</span>`).join('') : 
                            "<i>None (Empty Train)</i>";

                        document.getElementById("nodeDetails").innerHTML = `
                            <h3 style="margin-top:0">Station ${{node.id}}</h3>
                            <p><b>Rules:</b><br> Unloads: ${{node.details.unload}}<br>Loads: ${{node.details.load}}</p>
                            <hr style="border:0; border-top:1px solid #5d6d7e">
                            <p><b>Arriving Cargo:</b></p>
                            <div style="max-height:150px; overflow-y:auto">${{cargoHtml}}</div>
                        `;
                    }}
                }});

                function updateVisualization() {{
                    const selected = document.getElementById("cargoSelect").value;
                    nodes.update(nodesData.map(n => ({{
                        id: n.id,
                        color: {{ 
                            background: selected === "ALL" ? "#97C2FC" : (n.cargos.includes(parseInt(selected)) ? "#e74c3c" : "#bdc3c7")
                        }},
                        opacity: (selected === "ALL" || n.cargos.includes(parseInt(selected))) ? 1.0 : 0.2
                    }})));
                }}
            </script>
        </body>
        </html>
        """
    with open(filename, "w", encoding="utf-8") as f:
        f.write(html)
    return Path(filename).resolve().as_uri()


def token_generator() -> Iterator[str]:
    """
    Reads from standard input line-by-line using input().
    Yields individual words/numbers (tokens).
    """
    try:
        # Read until EOF (Ctrl+D/Ctrl+Z)
        while True:
            line = input()
            for word in line.split():
                yield word
    except EOFError:
        pass


def read_input(data: str = None) -> tuple[dict[int, Station], list[tuple[int, int]], int]:
    """Parses the railway graph using the token stream."""
    if data is None:
        tokens = token_generator()
    else: tokens = iter(data)

    try:
        # Number of stations and tracks
        s_count = int(next(tokens))
        t_count = int(next(tokens))
        stations = {
            id: Station(id, u, l)
            for id, u, l in [(int(next(tokens)), int(next(tokens)), int(next(tokens))) for _ in range(s_count)]
        }
        edges = [(int(next(tokens)), int(next(tokens))) for _ in range(t_count)]
        start_id = int(next(tokens))
        return stations, edges, start_id
    except StopIteration:
        # This happens if the user stops providing input early
        raise ValueError("Incomplete input provided.")


def main():
    """
    function for manual testing from console
    """
    try:
        # 1. Parse Input
        stations, edges, start_id = read_input()

        # 2. Build Graph
        graph_start_time = time.perf_counter()
        graph = RailwayGraph(stations, edges, start_id)
        graph_end_time = time.perf_counter()

        # 3. Solve (Timed)
        solve_start_time = time.perf_counter()
        analyzer = CargoFlowAnalyzer(graph)
        results = analyzer.solve()
        solve_end_time = time.perf_counter()

        # 4. Results Output
        print("\n" + "=" * 40)
        print(f"{'STATION':<12} | {'ARRIVING CARGO'}")
        print("-" * 40)
        for s_id in sorted(stations.keys()):
            cargos = sorted(list(results.get(s_id, [])))
            print(f"{s_id:<12} | {cargos if cargos else '[]'}")

        # 5. Performance Metrics
        print("\n" + "=" * 40)
        print(f"Graph Construction: {(graph_end_time - graph_start_time) * 1000:.3f} ms")
        print(f"Data-Flow Analysis: {(solve_end_time - solve_start_time) * 1000:.3f} ms")
        print(f"Total Logic Time:   {(solve_end_time - graph_start_time) * 1000:.3f} ms")
        print("=" * 40)

        # 6. Visualizer Link
        report_path = generate_html_report(graph, results)
        print(f"\nVisual Debugger generated at:")
        print(report_path)

    except StopIteration:
        print("\nError: Unexpected end of input stream.", file=sys.stderr)
    except Exception as e:
        print(f"\nCritical Error: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()