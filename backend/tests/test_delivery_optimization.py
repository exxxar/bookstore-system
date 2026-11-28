import pytest
from app.services.delivery_optimization import haversine_km, assignment_score, greedy_route

def test_haversine_known_city_distance_and_missing_values():
    assert haversine_km(48.2082,16.3738,48.2100,16.3800) == pytest.approx(0.5, abs=0.15)
    assert haversine_km(None,1,2,3) is None

def test_assignment_score_prefers_nearby_and_lower_workload():
    assert assignment_score(2,0,1) < assignment_score(10,0,1)
    assert assignment_score(2,0,1) < assignment_score(2,3,1)
    assert assignment_score(2,0,1) < assignment_score(2,0,0.1)

def test_greedy_route_uses_nearest_next_stop():
    points=[{'latitude':48.22,'longitude':16.40},{'latitude':48.21,'longitude':16.38},{'latitude':48.25,'longitude':16.42}]
    assert greedy_route(points,48.2082,16.3738)==[1,0,2]

def test_greedy_route_handles_missing_coordinates_without_crash():
    points=[{'latitude':None,'longitude':None},{'latitude':48.21,'longitude':16.38}]
    assert sorted(greedy_route(points,48.2,16.37))==[0,1]
