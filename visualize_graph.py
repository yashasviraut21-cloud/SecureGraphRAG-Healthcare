
import networkx as nx
import matplotlib.pyplot as plt
from pathlib import Path

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent
GRAPH_DIR = PROJECT_ROOT / "knowledge_graph"
RESULTS_DIR = PROJECT_ROOT / "results"

# Create results folder if it does not exist
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Find generated knowledge graph files
graph_files = list(GRAPH_DIR.glob("*.graphml"))

if not graph_files:
    raise FileNotFoundError(
        "No knowledge graph found. Generate a graph first."
    )

# Prefer the unified global graph if available, otherwise select the latest graph
global_graph_file = GRAPH_DIR / "global_healthcare_graph.graphml"
if global_graph_file.exists():
    target_graph = global_graph_file
else:
    target_graph = max(graph_files, key=lambda file: file.stat().st_mtime)

print(f"Loading knowledge graph: {target_graph.name}")
graph = nx.read_graphml(target_graph)

# Define colors for entity types
color_map = {
    "PATIENT": "skyblue",
    "LAB_TEST": "lightgreen",
    "MEDICAL_RECORD": "orange",
    "CLINICAL_EVENT": "plum",
    "UNKNOWN": "lightgray"
}

node_colors = [
    color_map.get(
        graph.nodes[node].get("entity_type", "UNKNOWN"),
        "lightgray"
    )
    for node in graph.nodes
]

# Create visualization
plt.figure(figsize=(14, 10))

positions = nx.spring_layout(
    graph,
    seed=42,
    k=1.5
)

# Draw nodes
nx.draw_networkx_nodes(
    graph,
    positions,
    node_color=node_colors,
    node_size=2500,
    edgecolors="black"
)

# Draw entity labels
nx.draw_networkx_labels(
    graph,
    positions,
    font_size=9,
    font_weight="bold"
)

# Draw directed relationships
nx.draw_networkx_edges(
    graph,
    positions,
    arrows=True,
    arrowsize=20,
    edge_color="gray",
    connectionstyle="arc3,rad=0.08"
)

# Display relationship names
edge_labels = nx.get_edge_attributes(graph, "relation")

nx.draw_networkx_edge_labels(
    graph,
    positions,
    edge_labels=edge_labels,
    font_size=8
)

plt.title(
    "SecureGraphRAG Healthcare - Knowledge Graph",
    fontsize=15
)

plt.axis("off")
plt.tight_layout()

# Save graph image
output_file = RESULTS_DIR / "knowledge_graph.png"

plt.savefig(
    output_file,
    dpi=300,
    bbox_inches="tight"
)

print("Knowledge graph visualization generated successfully!")
print("Total nodes:", graph.number_of_nodes())
print("Total edges:", graph.number_of_edges())
print("Graph image saved at:", output_file)

# Display graph if not in headless/script mode
import sys
if "--no-show" not in sys.argv:
    try:
        plt.show()
    except Exception as e:
        print("Note: Graphical window display skipped (headless environment).")
plt.close()
