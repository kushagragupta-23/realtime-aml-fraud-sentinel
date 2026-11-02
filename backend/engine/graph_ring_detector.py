from typing import Optional, List, Tuple, Dict, Set, Any
import networkx as nx
from backend.models.schemas import Transaction, AnomalyDetail

class GraphRingDetector:
    """
    Constructs a directed transaction network in real-time.
    Uses NetworkX graph algorithms to detect:
    1. Circular Invoicing / Carousel Tax Fraud (A -> B -> C -> A)
    2. Reciprocal ping-pong transfers (A -> B -> A)
    3. Fan-In Money Mule Aggregation (N -> 1 funneling)
    4. Fan-Out Structuring / Smurfing (1 -> N distribution)
    5. Hardware & Device Sybil Fingerprint Collisions
    """

    def __init__(self, max_nodes: int = 5000):
        self.graph = nx.DiGraph()
        self.max_nodes = max_nodes
        self.device_map: Dict[str, Set[str]] = {}
        self.ip_map: Dict[str, Set[str]] = {}
        self.sender_destinations: Dict[str, Set[str]] = {}

    def evaluate(self, txn: Transaction) -> Tuple[AnomalyDetail, bool, Optional[List[str]]]:
        u = txn.sender_account
        v = txn.receiver_account
        fp = getattr(txn, "device_fingerprint", None) or "fp_default_992"
        ip = getattr(txn, "ip_address", None) or "192.168.1.1"

        # Track device & IP associations
        if fp not in self.device_map:
            self.device_map[fp] = set()
        self.device_map[fp].add(u)

        if ip not in self.ip_map:
            self.ip_map[ip] = set()
        self.ip_map[ip].add(u)

        if u not in self.sender_destinations:
            self.sender_destinations[u] = set()
        self.sender_destinations[u].add(v)

        # 1. Self-transaction check
        if u == v:
            return (
                AnomalyDetail(
                    detector="Graph Topology",
                    risk_score=95.0,
                    flagged=True,
                    description="Immediate self-loop anomaly: Sender and Receiver account are identical.",
                    extra={"topology": "SELF_LOOP", "adverse_code": "TOPOLOGY-SELF-TRANSFER"}
                ),
                True,
                [u, v]
            )

        detected_cycle: Optional[List[str]] = None
        is_ring = False
        score = 0.0
        desc = "Normal peer-to-peer transaction topology."
        adverse_code = "STANDARD-TOPOLOGY-CLEAR"

        # 2. Directed Cycle Detection (Carousel Ring)
        if self.graph.has_node(v) and self.graph.has_node(u):
            try:
                if nx.has_path(self.graph, v, u):
                    path = nx.shortest_path(self.graph, v, u)
                    cycle = path + [v]
                    detected_cycle = cycle
                    is_ring = True
                    cycle_len = len(path)

                    if cycle_len == 2:
                        score = 88.0
                        desc = f"Reciprocal ping-pong loop detected between {u} and {v}."
                        adverse_code = "GRAPH-RECIPROCAL-PINGPONG"
                    else:
                        score = 98.0
                        cycle_str = " -> ".join(cycle)
                        desc = f"Coordinated circular carousel fraud ring detected: {cycle_str} (Hops: {cycle_len})."
                        adverse_code = "GRAPH-CAROUSEL-CYCLE"
            except Exception:
                pass

        # 3. Fan-In Money Mule Aggregator Detection (Structuring Collector)
        in_deg = self.graph.in_degree(v) if self.graph.has_node(v) else 0
        if in_deg >= 3 and score < 75.0:
            score = max(score, 78.0)
            desc = f"Fan-In Money Mule Aggregation: Receiver {v} funneling inflows from {in_deg + 1} distinct remitters."
            adverse_code = "AML-STRUCTURING-FANIN"

        # 4. Fan-Out Structuring Detection (Smurfing Master Account)
        out_deg = len(self.sender_destinations.get(u, set()))
        if out_deg >= 3 and 9200.0 <= txn.amount <= 9999.0 and score < 75.0:
            score = max(score, 82.0)
            desc = f"Fan-Out Structuring / Smurfing: Account {u} distributing structured sub-$10k transfers to {out_deg} receivers."
            adverse_code = "AML-STRUCTURING-FANOUT"

        # 5. Hardware Device Sybil Collision Check
        device_accounts_count = len(self.device_map.get(fp, set()))
        if device_accounts_count >= 3 and score < 75.0:
            score = max(score, 80.0)
            desc = f"Device Sybil Collision: {device_accounts_count} disparate user accounts operating on same hardware fingerprint ({fp})."
            adverse_code = "DEVICE-SYBIL-COLLISION"

        # Add the transaction edge into graph
        self.graph.add_edge(u, v, amount=txn.amount, txn_id=txn.txn_id)

        # Prune oldest nodes if graph exceeds capacity
        if self.graph.number_of_nodes() > self.max_nodes:
            oldest_nodes = list(self.graph.nodes)[:100]
            self.graph.remove_nodes_from(oldest_nodes)

        flagged = score >= 45.0
        return (
            AnomalyDetail(
                detector="Graph Topology",
                risk_score=round(score, 1),
                flagged=flagged,
                description=desc,
                extra={"adverse_code": adverse_code, "in_degree": in_deg, "out_degree": out_deg}
            ),
            is_ring,
            detected_cycle
        )

    def get_topology_graph(self, max_nodes: int = 50) -> Dict[str, Any]:
        """Extracts directed topology nodes and links with in/out degree and centrality metrics."""
        sub_nodes = list(self.graph.nodes)[-max_nodes:] if self.graph.number_of_nodes() > max_nodes else list(self.graph.nodes)
        subgraph = self.graph.subgraph(sub_nodes)

        nodes = []
        for n in subgraph.nodes:
            in_d = subgraph.in_degree(n)
            out_d = subgraph.out_degree(n)
            # Identify node role
            if in_d >= 3:
                role = "MONEY_MULE_COLLECTOR"
            elif out_d >= 3:
                role = "SMURFING_DISTRIBUTOR"
            elif in_d > 0 and out_d > 0:
                role = "INTERMEDIARY_HOP"
            else:
                role = "STANDARD_PEER"

            nodes.append({
                "id": n,
                "label": n,
                "in_degree": in_d,
                "out_degree": out_d,
                "total_degree": in_d + out_d,
                "role": role,
                "is_hub": (in_d >= 3 or out_d >= 3)
            })

        links = []
        for u, v, data in subgraph.edges(data=True):
            links.append({
                "source": u,
                "target": v,
                "amount": data.get("amount", 0.0),
                "txn_id": data.get("txn_id", "")
            })

        return {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "nodes": nodes,
            "links": links
        }
