from pydantic import BaseModel, Field, model_validator

class DeliveryZone(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=120)
    enabled: bool = True
    polygon: list[list[float]] = Field(min_length=3, max_length=500)  # [longitude, latitude]
    fee_mode: str = Field(default="distance", pattern="^(distance|fixed)$")
    fixed_fee: float = Field(default=0, ge=0, le=1000000)
    base_fee: float | None = Field(default=None, ge=0, le=1000000)
    per_km_fee: float | None = Field(default=None, ge=0, le=100000)
    minimum_fee: float | None = Field(default=None, ge=0, le=1000000)
    max_radius_km: float | None = Field(default=None, ge=0, le=10000)
    free_delivery_over: float | None = Field(default=None, ge=0, le=100000000)

    @model_validator(mode="after")
    def validate_polygon(self):
        for point in self.polygon:
            if len(point) != 2 or not (-180 <= point[0] <= 180) or not (-90 <= point[1] <= 90):
                raise ValueError("Polygon coordinates must be [longitude, latitude] within valid ranges")
        return self

class DeliveryQuoteRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    subtotal: float = Field(ge=0, le=100000000)

class DeliverySettingsUpdate(BaseModel):
    origin_latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    origin_longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    base_fee: float = Field(default=100, ge=0, le=1000000)
    per_km_fee: float = Field(default=25, ge=0, le=100000)
    minimum_fee: float = Field(default=100, ge=0, le=1000000)
    max_radius_km: float = Field(default=30, ge=0, le=10000)
    free_delivery_over: float = Field(default=5000, ge=0, le=100000000)
    road_factor: float = Field(default=1.25, ge=1, le=3)
    enabled: bool = True
    zones: list[DeliveryZone] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def validate_origin_pair(self):
        if (self.origin_latitude is None) != (self.origin_longitude is None):
            raise ValueError("Origin latitude and longitude must be provided together")
        if len({z.id for z in self.zones}) != len(self.zones):
            raise ValueError("Delivery zone ids must be unique")
        return self

class SavedAddressCreate(BaseModel):
    label: str = Field(default="Адрес", min_length=1, max_length=80)
    address: str = Field(min_length=3, max_length=1000)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    comment: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def coordinate_pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be provided together")
        return self

class PickupPointCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    address: str = Field(min_length=3, max_length=1000)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    opening_hours: str | None = Field(default=None, max_length=250)
    phone: str | None = Field(default=None, max_length=40)
    comment: str | None = Field(default=None, max_length=1000)
    is_active: bool = True
