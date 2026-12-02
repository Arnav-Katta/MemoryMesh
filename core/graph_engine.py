import networkx as nx
from database.db import fetch_all_memories, fetch_relations

def build_memory_graph():
    graph = nx.DiGraph()
    memories = fetch_all_memories()
    subjects = {m["subject"].lower(): m["subject"] for m in memories}
    for memory in memories:
        graph.add_node(
            f"M{memory['id']}",
            label=f"{memory['subject']}\n{memory['attribute']}: {memory['value']}",
            status=memory["status"],
            subject=memory["subject"],
            value=memory["value"],
        )
    for relation in fetch_relations():
        source = f"M{relation['from_memory_id']}"
        target = f"M{relation['to_memory_id']}"
        if source in graph and target in graph:
            graph.add_edge(source, target, label=relation["relation_type"])
    # Lightweight entity linking: connect a memory to another known entity
    # when its value explicitly mentions that entity's name.
    for memory in memories:
        source = f"M{memory['id']}"
        value = memory["value"].lower()
        for entity_lower, entity_name in subjects.items():
            if entity_lower != memory["subject"].lower() and entity_lower in value:
                targets = [f"M{x['id']}" for x in memories if x["subject"] == entity_name and x["status"] == "current"]
                for target in targets:
                    if source != target and not graph.has_edge(source, target):
                        graph.add_edge(source, target, label="mentions_entity")
    return graph
