"""Agent 06: Dependency Analyst — NetworkX topology analysis & Failure Propagation Map."""

import time
from typing import Any, Dict, List
import networkx as nx
from sqlalchemy.orm import Session

from backend.agents.common import record_step
from backend.database.models import MonitoredService
from backend.investigation.tool_registry import tool_registry
from backend.orchestration.state import InvestigationState


def agent_06_dependency_analyst(state: InvestigationState, db: Session) -> Dict[str, Any]:
    """Use NetworkX to map upstream/downstream propagation without marking unverified nodes as confirmed."""
    t0 = time.perf_counter()
    sig = state["normalized_signal"]
    service = sig["service_name"]
    inc_id = state["incident_id"]
    inv_id = state.get("investigation_id")
    evidence = state.get("evidence_records", [])
    is_genuine = bool(state.get("is_genuine_incident", True))

    dep_env = tool_registry.execute_tool(
        db,
        "inspect_service_dependencies_readonly",
        {"service_name": service, "limit": 80},
        actor="agent:dependency_analyst",
        incident_id=inc_id,
        investigation_id=inv_id,
    )
    tool_calls = state.get("tool_calls_count", 0) + 1

    edges: List[Dict[str, Any]] = list(dep_env.records)
    G = nx.DiGraph()
    G.add_node(service)

    for e in edges:
        G.add_edge(
            e["upstream_service"],
            e["downstream_service"],
            relationship_type=e.get("relationship_type", "calls"),
            confidence_type=e.get("confidence_type", "CONFIRMED"),
        )

    # Infer trace-observed downstream edges only if directly observed in trace evidence
    confirmed_error_targets = set()
    healthy_targets = set()
    for ev in evidence:
        if ev.get("source_type") == "trace":
            payload = (ev.get("raw_observation") or {}).get("payload") or {}
            target = payload.get("downstream_target")
            if target:
                if payload.get("status_code") == "ERROR":
                    confirmed_error_targets.add(target)
                elif payload.get("status_code") == "OK":
                    healthy_targets.add(target)
                if not G.has_edge(service, target):
                    G.add_edge(service, target, relationship_type="trace_inferred_call", confidence_type="INFERRED")
                    edges.append({
                        "relationship_id": f"DEP-INF-{ev['evidence_id']}",
                        "incident_id": inc_id,
                        "upstream_service": service,
                        "downstream_service": target,
                        "relationship_type": "trace_inferred_call",
                        "upstream_type": "service",
                        "downstream_type": "service",
                        "confidence_type": "INFERRED",
                        "evidence_id": ev["evidence_id"],
                        "latency_impact_ms": payload.get("duration_ms"),
                    })

    # Query monitored_services metadata for component types (source_db, etl_job, warehouse, api, dashboard)
    service_rows = {
        s.service_name: s for s in db.query(MonitoredService).filter(MonitoredService.service_name.in_(list(G.nodes))).all()
    }

    upstream_services = sorted(nx.ancestors(G, service)) if service in G else []
    downstream_services = sorted(nx.descendants(G, service)) if service in G else []

    # Check if schema/deployment evidence explicitly names an upstream origin producer
    upstream_origin_candidate = None
    for ev in evidence:
        if ev.get("source_type") in {"schema", "deployment", "config"}:
            p = (ev.get("raw_observation") or {}).get("payload") or {}
            cand = p.get("upstream_entity") or p.get("producer_service")
            if cand and cand in G.nodes:
                upstream_origin_candidate = cand
                break

    suspected_origin = upstream_origin_candidate or service

    nodes = []
    for n in sorted(G.nodes):
        svc_meta = service_rows.get(n)
        comp_type = svc_meta.component_type if svc_meta else "service"
        if not is_genuine:
            status = "HEALTHY"
            role = "healthy"
        elif n == suspected_origin:
            status = "SUSPECTED_ORIGIN"
            role = "origin_suspected"
        elif n == service or n in confirmed_error_targets:
            status = "CONFIRMED_FAILURE"
            role = "confirmed_failure"
        elif n in healthy_targets:
            status = "HEALTHY"
            role = "healthy"
        elif n in downstream_services:
            # Never mark downstream nodes CONFIRMED_FAILURE without direct evidence
            status = "DOWNSTREAM_AFFECTED"
            role = "downstream_impacted"
        elif n in upstream_services:
            status = "HEALTHY"
            role = "upstream"
        else:
            status = "UNKNOWN"
            role = "unknown"

        try:
            hop_dist = nx.shortest_path_length(G, suspected_origin, n) if nx.has_path(G, suspected_origin, n) else None
        except Exception:
            hop_dist = None

        nodes.append({
            "id": n,
            "label": n,
            "component_type": comp_type,
            "role": role,
            "status": status,
            "hop_distance_from_origin": hop_dist,
            "in_degree": G.in_degree(n),
            "out_degree": G.out_degree(n),
        })

    propagation_paths = []
    for target in downstream_services[:6]:
        if nx.has_path(G, suspected_origin, target):
            propagation_paths.append(nx.shortest_path(G, suspected_origin, target))

    graph = {
        "suspected_origin": suspected_origin,
        "primary_failing_service": service,
        "upstream_services": upstream_services,
        "downstream_services": downstream_services,
        "propagation_paths": propagation_paths,
        "nx_metrics": {
            "node_count": G.number_of_nodes(),
            "edge_count": G.number_of_edges(),
            "blast_radius_count": len(downstream_services),
        },
        "nodes": nodes,
        "edges": edges,
    }

    updates = record_step(
        state,
        agent_name="Agent 06: Dependency Analyst",
        step_order=6,
        started=t0,
        input_summary=f"Service={service}",
        output_summary=(
            f"NetworkX DiGraph: {len(nodes)} nodes, {len(edges)} edges; "
            f"origin={suspected_origin}, blast_radius={len(downstream_services)}"
        ),
        reasoning_note=(
            "Constructed directed dependency graph via NetworkX, traced upstream/downstream reachability, "
            "and strictly distinguished CONFIRMED_FAILURE (evidence-backed) from DOWNSTREAM_AFFECTED and UNKNOWN."
        ),
        tokens_used=125,
    )
    updates["dependency_graph"] = graph
    updates["tool_calls_count"] = tool_calls
    return updates
