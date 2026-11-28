from pydantic import BaseModel, Field, model_validator

class AssignCourierRequest(BaseModel):
    courier_id: int = Field(gt=0)
    note: str | None = Field(default=None, max_length=500)

class CourierStatusRequest(BaseModel):
    status: str = Field(pattern="^(accepted|picked_up|out_for_delivery|delivered)$")
    confirmation_code: str | None = Field(default=None, min_length=4, max_length=8)
    note: str | None = Field(default=None, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    @model_validator(mode="after")
    def coordinate_pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be supplied together")
        return self

class CourierLocationRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(default=None, ge=0, le=10000)
    heading: float | None = Field(default=None, ge=0, le=360)
    speed_mps: float | None = Field(default=None, ge=0, le=100)

class DispatchPlanRequest(BaseModel):
    order_ids: list[int] = Field(min_length=1, max_length=50)
    courier_ids: list[int] = Field(min_length=1, max_length=20)
    max_stops_per_courier: int = Field(default=8, ge=1, le=20)
    apply_assignments: bool = False

class DispatchPlanApplyItem(BaseModel):
    order_id: int
    courier_id: int
    route_sequence: int = Field(ge=1, le=100)

class DispatchPlanApplyRequest(BaseModel):
    assignments: list[DispatchPlanApplyItem] = Field(min_length=1, max_length=100)
