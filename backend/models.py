from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class SmartphoneData(BaseModel):
    # The original table allows NULL for every field except id.
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    brand_name: str | None = None
    model: str | None = None
    price: int | None = None
    rating: Decimal | None = None
    has_5g: bool | None = None
    has_nfc: bool | None = None
    has_ir_blaster: bool | None = None
    processor_brand: str | None = None
    num_cores: Decimal | None = None
    processor_speed: Decimal | None = None
    battery_capacity: Decimal | None = None
    fast_charging_available: int | None = Field(default=None, ge=-32768, le=32767)
    fast_charging: Decimal | None = None
    ram_capacity: Decimal | None = None
    internal_memory: Decimal | None = None
    screen_size: Decimal | None = None
    refresh_rate: int | None = None
    num_rear_cameras: int | None = None
    num_front_cameras: Decimal | None = None
    os: str | None = None
    primary_camera_rear: Decimal | None = None
    primary_camera_front: Decimal | None = None
    extended_memory_available: int | None = Field(default=None, ge=-32768, le=32767)
    extended_upto: Decimal | None = None
    resolution_width: int | None = None
    resolution_height: int | None = None


class Smartphone(SmartphoneData):
    id: int
