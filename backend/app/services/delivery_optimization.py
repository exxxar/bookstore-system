"""Heuristic courier assignment and delivery analytics helpers (no external routing API)."""
from math import radians, sin, cos, asin, sqrt

EARTH_KM = 6371.0088

def haversine_km(lat1, lon1, lat2, lon2):
    if None in (lat1, lon1, lat2, lon2):
        return None
    dlat, dlon = radians(float(lat2)-float(lat1)), radians(float(lon2)-float(lon1))
    a = sin(dlat/2)**2 + cos(radians(float(lat1))) * cos(radians(float(lat2))) * sin(dlon/2)**2
    return 2 * EARTH_KM * asin(sqrt(min(1.0, a)))

def assignment_score(distance_km, active_load, reliability=0.9):
    """Lower is better. Distance dominates; load and reliability are tie-breakers."""
    distance = float(distance_km) if distance_km is not None else 12.0
    load = max(0, int(active_load))
    reliability = min(1.0, max(0.0, float(reliability)))
    return distance + load * 3.5 + (1.0-reliability) * 5.0

def greedy_route(points, start_lat=None, start_lon=None):
    """Greedy nearest-next ordering for stop objects; returns original indices."""
    remaining = list(range(len(points)))
    order=[]
    lat,lon=start_lat,start_lon
    while remaining:
        def distance(i):
            p=points[i]
            d=haversine_km(lat,lon,p.get('latitude'),p.get('longitude')) if lat is not None and lon is not None else 0
            return d if d is not None else float('inf')
        nxt=min(remaining,key=distance)
        order.append(nxt); remaining.remove(nxt)
        lat,lon=points[nxt].get('latitude'),points[nxt].get('longitude')
    return order
