"""Multi-courier road-aware route planning with a graceful geographic fallback."""
from __future__ import annotations
import json
import urllib.parse
import urllib.request
from typing import Any
from app.services.delivery_optimization import haversine_km


def build_fallback_matrix(points: list[dict[str, Any]], road_factor: float = 1.25, average_speed_kmh: float = 25.0):
    n = len(points)
    distances = [[0.0] * n for _ in range(n)]
    durations = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j: continue
            km = haversine_km(points[i].get('latitude'), points[i].get('longitude'), points[j].get('latitude'), points[j].get('longitude'))
            km = (km or 0.0) * road_factor
            distances[i][j] = km
            durations[i][j] = km / max(1.0, average_speed_kmh) * 60.0
    return distances, durations


def fetch_osrm_matrix(points: list[dict[str, Any]], base_url: str, timeout: float = 3.5):
    """Fetch OSRM table matrix. Raises on provider/network failures; caller falls back."""
    coords = ';'.join(f"{float(p['longitude']):.6f},{float(p['latitude']):.6f}" for p in points)
    url = f"{base_url.rstrip('/')}/table/v1/driving/{coords}?annotations=distance,duration"
    request = urllib.request.Request(url, headers={'User-Agent': 'BookstoreLogistics/1.0'})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode('utf-8'))
    if payload.get('code') != 'Ok' or not payload.get('distances') or not payload.get('durations'):
        raise ValueError('OSRM table response is incomplete')
    return [[float(x or 0) / 1000 for x in row] for row in payload['distances']], [[float(x or 0) / 60 for x in row] for row in payload['durations']]


def best_insertion(route: list[int], order_idx: int, matrix: list[list[float]], start_idx: int = 0, end_idx: int | None = None):
    """Return position and added route cost for inserting a stop into an existing route."""
    end_idx = start_idx if end_idx is None else end_idx
    if not route:
        return 0, matrix[start_idx][order_idx] + matrix[order_idx][end_idx] - matrix[start_idx][end_idx]
    best_pos, best_delta = 0, float('inf')
    sequence = [start_idx, *route, end_idx]
    for pos in range(len(route) + 1):
        left, right = sequence[pos], sequence[pos + 1]
        delta = matrix[left][order_idx] + matrix[order_idx][right] - matrix[left][right]
        if delta < best_delta:
            best_pos, best_delta = pos, delta
    return best_pos, best_delta


def plan_multi_courier(points: list[dict[str, Any]], courier_ids: list[int], matrices: tuple[list[list[float]], list[list[float]]], max_stops: int = 8, depot_index: int = 0, initial_loads: dict[int, int] | None = None, start_indices: dict[int, int] | None = None, return_to_depot: bool = True):
    """Greedy cheapest-insertion distribution. Order points are identified by order_id."""
    distances, durations = matrices
    initial_loads = initial_loads or {}
    start_indices = start_indices or {}
    routes = {cid: [] for cid in courier_ids}
    loads = {cid: max(0, int(initial_loads.get(cid, 0))) for cid in courier_ids}
    unassigned = [i for i, p in enumerate(points) if p.get('order_id') is not None]
    # Allocate farther stops first to reduce greedy bias.
    unassigned.sort(key=lambda i: distances[depot_index][i], reverse=True)
    for idx in unassigned:
        candidates=[]
        for cid in courier_ids:
            if loads[cid] >= max_stops: continue
            start_idx=start_indices.get(cid, depot_index)
            pos, delta = best_insertion(routes[cid], idx, distances, start_idx, depot_index)
            candidates.append((delta + loads[cid] * 0.15, cid, pos, delta))
        if not candidates: break
        _, cid, pos, delta = min(candidates, key=lambda x:x[0])
        routes[cid].insert(pos, idx); loads[cid] += 1
    result=[]
    for cid in courier_ids:
        seq=routes[cid]; cursor=start_indices.get(cid, depot_index); total_distance=0.0; total_duration=0.0; stops=[]
        for sequence, idx in enumerate(seq, 1):
            km=distances[cursor][idx]; mins=durations[cursor][idx]
            total_distance += km; total_duration += mins
            p=points[idx]
            stops.append({**p, 'sequence':sequence, 'leg_distance_km':round(km,2), 'leg_duration_minutes':round(mins,1), 'eta_minutes_from_start':round(total_duration)})
            cursor=idx
        if seq and return_to_depot:
            total_distance += distances[cursor][depot_index]
            total_duration += durations[cursor][depot_index]
        result.append({'courier_id':cid,'stops':stops,'stop_count':len(stops),'existing_active_load':max(0,int(initial_loads.get(cid,0))),'estimated_distance_km':round(total_distance,2),'estimated_duration_minutes':round(total_duration,1),'unassigned_order_ids':[]})
    assigned={s['order_id'] for r in result for s in r['stops']}
    missing=[p['order_id'] for p in points if p.get('order_id') is not None and p['order_id'] not in assigned]
    return result, missing
