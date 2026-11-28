import pytest
from app.services.route_optimizer import build_fallback_matrix, best_insertion, plan_multi_courier


def sample_points():
    return [
        {'latitude':48.2082,'longitude':16.3738,'label':'depot'},
        {'order_id':101,'order_number':'A','address':'A','latitude':48.2100,'longitude':16.3800},
        {'order_id':102,'order_number':'B','address':'B','latitude':48.2200,'longitude':16.3900},
        {'order_id':103,'order_number':'C','address':'C','latitude':48.2300,'longitude':16.4000},
        {'order_id':104,'order_number':'D','address':'D','latitude':48.2400,'longitude':16.4100},
    ]


def test_fallback_matrix_is_symmetric_and_has_zero_diagonal():
    distances, durations=build_fallback_matrix(sample_points())
    assert distances[0][0]==0
    assert distances[0][1]==pytest.approx(distances[1][0])
    assert durations[0][1]>0


def test_best_insertion_returns_low_cost_position():
    matrix=[[0,2,4,3],[2,0,2,1],[4,2,0,2],[3,1,2,0]]
    pos,delta=best_insertion([1,2],3,matrix)
    assert pos in (0,1,2)
    assert delta>=0


def test_multi_courier_planning_distributes_with_capacity_and_eta():
    points=sample_points()
    matrix=build_fallback_matrix(points)
    routes,missing=plan_multi_courier(points,[11,22],matrix,max_stops=2)
    assert not missing
    assert sum(r['stop_count'] for r in routes)==4
    assert all(r['stop_count']<=2 for r in routes)
    assert all(r['stops'][i]['sequence']==i+1 for r in routes for i in range(r['stop_count']))
    assert all(r['stops'][i]['eta_minutes_from_start']>=r['stops'][i-1]['eta_minutes_from_start'] for r in routes for i in range(1,r['stop_count']))


def test_multi_courier_plan_reports_unassigned_when_capacity_too_small():
    routes,missing=plan_multi_courier(sample_points(),[5],build_fallback_matrix(sample_points()),max_stops=2)
    assert routes[0]['stop_count']==2
    assert len(missing)==2
    assert set(missing).issubset({101,102,103,104})


def test_active_load_counts_against_courier_capacity():
    points=sample_points()
    routes,missing=plan_multi_courier(points,[7],build_fallback_matrix(points),max_stops=3,initial_loads={7:2})
    assert routes[0]['existing_active_load']==2
    assert routes[0]['stop_count']==1
    assert len(missing)==3


def test_osrm_table_response_parsing(monkeypatch):
    import json
    from app.services import route_optimizer
    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def read(self): return json.dumps({'code':'Ok','distances':[[0,1500],[1500,0]],'durations':[[0,180],[180,0]]}).encode()
    monkeypatch.setattr(route_optimizer.urllib.request,'urlopen',lambda request,timeout: FakeResponse())
    points=[{'latitude':48.2,'longitude':16.3},{'latitude':48.21,'longitude':16.31}]
    distances,durations=route_optimizer.fetch_osrm_matrix(points,'https://example.test',2)
    assert distances[0][1]==pytest.approx(1.5)
    assert durations[0][1]==pytest.approx(3.0)


def test_dispatch_request_validation_limits():
    from app.schemas.logistics import DispatchPlanRequest
    payload=DispatchPlanRequest(order_ids=[1],courier_ids=[2],max_stops_per_courier=5)
    assert payload.apply_assignments is False
    with pytest.raises(Exception):
        DispatchPlanRequest(order_ids=[],courier_ids=[2])
