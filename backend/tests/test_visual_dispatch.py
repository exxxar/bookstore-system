from app.schemas.logistics import DispatchPlanApplyRequest
from app.models.logistics import DeliveryAssignment


def test_visual_dispatch_payload_accepts_route_sequences():
    payload = DispatchPlanApplyRequest(assignments=[
        {"order_id": 101, "courier_id": 7, "route_sequence": 1},
        {"order_id": 102, "courier_id": 7, "route_sequence": 2},
        {"order_id": 103, "courier_id": 8, "route_sequence": 1},
    ])
    assert len(payload.assignments) == 3
    assert payload.assignments[1].route_sequence == 2


def test_delivery_assignment_persists_route_metadata():
    assert "route_sequence" in DeliveryAssignment.__table__.columns
    assert "route_batch_id" in DeliveryAssignment.__table__.columns
    assert DeliveryAssignment.route_sequence.nullable
    assert DeliveryAssignment.route_batch_id.nullable
