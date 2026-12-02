import networkx as nx
from database.db import fetch_all_memories, fetch_relations

def build_memory_graph():
    graph = nx.DiGraph()
    for memory in fetch_all_memories():
        graph.add_node(
            f"M{memory['id']}",
            label=f"{memory['subject']}\\n{memory['value']}",
            status=memory["status"],
            subject=memory["subject"],
            value=memory["value"],
        )
    for relation in fetch_relations():
        source = f"M{relation['from_memory_id']}"
        target = f"M{relation['to_memory_id']}"
        if source in graph and target in graph:
            graph.add_edge(source, target, label=relation["relation_type"])
    return graph
