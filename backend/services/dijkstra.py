"""Dijkstra's algorithm for finding safest routes using crime risk as edge weights."""

import heapq
import math
import numpy as np
from ml.model import predictor


def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two points on Earth in kilometers."""
    R = 6371  # Earth's radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.asin(math.sqrt(a))
    return R * c


def create_grid_graph(start_lat, start_lng, end_lat, end_lng, grid_density=12):
    """
    Create a grid-based graph between start and end points.
    Returns: nodes (list of (lat, lng)), adjacency list
    """
    # Expand bounding box by 30% for route alternatives
    lat_min = min(start_lat, end_lat)
    lat_max = max(start_lat, end_lat)
    lng_min = min(start_lng, end_lng)
    lng_max = max(start_lng, end_lng)

    lat_padding = (lat_max - lat_min) * 0.35 + 0.005
    lng_padding = (lng_max - lng_min) * 0.35 + 0.005

    lat_min -= lat_padding
    lat_max += lat_padding
    lng_min -= lng_padding
    lng_max += lng_padding

    # Create grid nodes
    lats = np.linspace(lat_min, lat_max, grid_density)
    lngs = np.linspace(lng_min, lng_max, grid_density)

    nodes = []
    node_index = {}

    for i, lat in enumerate(lats):
        for j, lng in enumerate(lngs):
            idx = len(nodes)
            nodes.append((float(lat), float(lng)))
            node_index[(i, j)] = idx

    # Add start and end as special nodes
    start_idx = len(nodes)
    nodes.append((start_lat, start_lng))
    end_idx = len(nodes)
    nodes.append((end_lat, end_lng))

    # Build adjacency list (8-directional connections)
    adj = {i: [] for i in range(len(nodes))}

    for i in range(len(lats)):
        for j in range(len(lngs)):
            current = node_index[(i, j)]
            # 8 directions
            for di in [-1, 0, 1]:
                for dj in [-1, 0, 1]:
                    if di == 0 and dj == 0:
                        continue
                    ni, nj = i + di, j + dj
                    if (ni, nj) in node_index:
                        neighbor = node_index[(ni, nj)]
                        adj[current].append(neighbor)

    # Connect start and end to nearest grid nodes
    def find_nearest_nodes(target_lat, target_lng, k=6):
        distances = []
        for idx, (lat, lng) in enumerate(nodes[:-2]):  # Exclude start/end
            d = haversine_distance(target_lat, target_lng, lat, lng)
            distances.append((d, idx))
        distances.sort()
        return [idx for _, idx in distances[:k]]

    start_neighbors = find_nearest_nodes(start_lat, start_lng)
    end_neighbors = find_nearest_nodes(end_lat, end_lng)

    for n in start_neighbors:
        adj[start_idx].append(n)
        adj[n].append(start_idx)

    for n in end_neighbors:
        adj[end_idx].append(n)
        adj[n].append(end_idx)

    return nodes, adj, start_idx, end_idx


def dijkstra(nodes, adj, start_idx, end_idx, hour=12, day_of_week=0, month=1,
             risk_weight=1.0, penalized_edges=None):
    """
    Run Dijkstra's algorithm with crime-risk-weighted edges.

    Parameters:
        nodes: list of (lat, lng) tuples
        adj: adjacency list
        start_idx: start node index
        end_idx: end node index
        hour, day_of_week, month: time context for risk prediction
        risk_weight: multiplier for risk factor in edge weight
        penalized_edges: set of (from, to) edges to penalize (for alternative routes)

    Returns:
        path: list of node indices, total_cost: float
    """
    n = len(nodes)
    dist = [float('inf')] * n
    prev = [-1] * n
    dist[start_idx] = 0

    # Priority queue: (cost, node_index)
    pq = [(0, start_idx)]
    visited = set()

    while pq:
        cost, u = heapq.heappop(pq)

        if u in visited:
            continue
        visited.add(u)

        if u == end_idx:
            break

        for v in adj[u]:
            if v in visited:
                continue

            lat1, lon1 = nodes[u]
            lat2, lon2 = nodes[v]

            # Base distance cost
            distance = haversine_distance(lat1, lon1, lat2, lon2)

            # Get risk at midpoint of edge
            mid_lat = (lat1 + lat2) / 2
            mid_lon = (lon1 + lon2) / 2
            risk = predictor.predict(mid_lat, mid_lon, hour, day_of_week, month)
            risk_score = risk["risk_score"] / 100.0  # Normalize to 0-1

            # Edge weight = distance * (1 + risk_weight * risk_score)
            edge_weight = distance * (1 + risk_weight * risk_score * 3)

            # Apply penalty if edge is in penalized set
            if penalized_edges and (u, v) in penalized_edges:
                edge_weight *= 2.5

            new_cost = cost + edge_weight

            if new_cost < dist[v]:
                dist[v] = new_cost
                prev[v] = u
                heapq.heappush(pq, (new_cost, v))

    # Reconstruct path
    if dist[end_idx] == float('inf'):
        return [], float('inf')

    path = []
    current = end_idx
    while current != -1:
        path.append(current)
        current = prev[current]
    path.reverse()

    return path, dist[end_idx]


def find_routes(start_lat, start_lng, end_lat, end_lng,
                hour=12, day_of_week=0, month=1):
    """
    Find multiple route alternatives with different risk/distance tradeoffs.
    Returns 3 routes: Safest, Balanced, Fastest.
    """
    nodes, adj, start_idx, end_idx = create_grid_graph(
        start_lat, start_lng, end_lat, end_lng
    )

    routes = []

    # Route 1: Safest (high risk weight)
    path1, cost1 = dijkstra(nodes, adj, start_idx, end_idx,
                            hour, day_of_week, month, risk_weight=2.0)

    if path1:
        route1 = build_route_info(nodes, path1, hour, day_of_week, month,
                                  route_id=1, label="Safest Route", color="#10b981")
        routes.append(route1)

        # Get penalized edges from safest route
        penalized = set()
        for i in range(len(path1) - 1):
            penalized.add((path1[i], path1[i + 1]))
            penalized.add((path1[i + 1], path1[i]))

        # Route 2: Balanced (medium risk weight, avoid safest path)
        path2, cost2 = dijkstra(nodes, adj, start_idx, end_idx,
                                hour, day_of_week, month, risk_weight=1.0,
                                penalized_edges=penalized)
        if path2:
            route2 = build_route_info(nodes, path2, hour, day_of_week, month,
                                      route_id=2, label="Balanced Route", color="#f59e0b")
            routes.append(route2)

            # Add second route edges to penalized
            penalized2 = penalized.copy()
            for i in range(len(path2) - 1):
                penalized2.add((path2[i], path2[i + 1]))
                penalized2.add((path2[i + 1], path2[i]))

            # Route 3: Fastest (low risk weight, avoid both previous)
            path3, cost3 = dijkstra(nodes, adj, start_idx, end_idx,
                                    hour, day_of_week, month, risk_weight=0.2,
                                    penalized_edges=penalized2)
            if path3:
                route3 = build_route_info(nodes, path3, hour, day_of_week, month,
                                          route_id=3, label="Shortest Route", color="#ef4444")
                routes.append(route3)

    return routes


def build_route_info(nodes, path, hour, day_of_week, month, route_id, label, color):
    """Build detailed route information with risk scores per point."""
    points = []
    total_risk = 0
    total_distance = 0

    for i, node_idx in enumerate(path):
        lat, lng = nodes[node_idx]
        risk = predictor.predict(lat, lng, hour, day_of_week, month)
        points.append({
            "lat": round(lat, 6),
            "lng": round(lng, 6),
            "risk_score": risk["risk_score"]
        })
        total_risk += risk["risk_score"]

        if i > 0:
            prev_lat, prev_lng = nodes[path[i - 1]]
            total_distance += haversine_distance(prev_lat, prev_lng, lat, lng)

    avg_risk = total_risk / len(points) if points else 0

    if avg_risk < 33:
        risk_level = "low"
    elif avg_risk < 66:
        risk_level = "medium"
    else:
        risk_level = "high"

    return {
        "route_id": route_id,
        "label": label,
        "points": points,
        "total_risk": round(total_risk, 2),
        "avg_risk": round(avg_risk, 2),
        "risk_level": risk_level,
        "distance_km": round(total_distance, 2),
        "color": color
    }
