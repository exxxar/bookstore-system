import pytest
from app.services.logistics import COURIER_TRANSITIONS, generate_delivery_code
from app.schemas.logistics import AssignCourierRequest, CourierStatusRequest

def test_courier_transition_sequence_is_linear():
    assert COURIER_TRANSITIONS["assigned"] == {"accepted"}
    assert COURIER_TRANSITIONS["accepted"] == {"picked_up"}
    assert COURIER_TRANSITIONS["picked_up"] == {"out_for_delivery"}
    assert COURIER_TRANSITIONS["out_for_delivery"] == {"delivered"}
    assert "cancelled" not in COURIER_TRANSITIONS

def test_confirmation_code_is_six_digits():
    code=generate_delivery_code()
    assert code.isdigit() and len(code)==6

def test_assignment_requires_positive_courier_id():
    assert AssignCourierRequest(courier_id=12).courier_id==12
    with pytest.raises(Exception): AssignCourierRequest(courier_id=0)

def test_courier_status_payload_validates_code_and_coordinates():
    assert CourierStatusRequest(status="delivered",confirmation_code="123456").confirmation_code=="123456"
    with pytest.raises(Exception): CourierStatusRequest(status="delivered",confirmation_code="1")
    with pytest.raises(Exception): CourierStatusRequest(status="picked_up",latitude=48.2,longitude=None)
    with pytest.raises(Exception): CourierStatusRequest(status="something")

from app.schemas.logistics import CourierLocationRequest

def test_location_payload_bounds_and_optional_metadata():
    payload=CourierLocationRequest(latitude=48.2,longitude=16.3,accuracy_m=8,heading=180,speed_mps=2.4)
    assert payload.latitude==48.2 and payload.accuracy_m==8
    with pytest.raises(Exception): CourierLocationRequest(latitude=91,longitude=16.3)
    with pytest.raises(Exception): CourierLocationRequest(latitude=48.2,longitude=181)
    with pytest.raises(Exception): CourierLocationRequest(latitude=48.2,longitude=16.3,accuracy_m=-1)
