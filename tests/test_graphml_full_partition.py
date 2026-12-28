import xml.etree.ElementTree as ET

from graphician.analysis.communities import louvain
from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response.reports import export_graphml


def test_graphml_includes_members_beyond_the_community_report_sample(tmp_path):
    graph = Graph()
    removed = graph.add_node(Node.new(NodeKind.CLASS, "removed"))
    nodes = [graph.add_node(Node.new(NodeKind.CLASS, f"Class{i}")) for i in range(30)]
    graph.remove_node(removed)
    for src in nodes:
        for dst in nodes:
            if src != dst:
                graph.add_edge(src, dst, Edge.extracted(EdgeKind.CALLS))

    output = tmp_path / "graph.graphml"
    assert export_graphml(graph, str(output))["written"]
    labels = louvain(graph)
    expected = {node.qualified_name: labels[nid] for nid, node in graph.nodes()}
    actual = {}
    for element in ET.parse(output).iterfind(".//{*}node"):
        fields = {data.attrib["key"]: data.text for data in element}
        actual[fields["qname"]] = int(fields["comm"])
    assert actual == expected
