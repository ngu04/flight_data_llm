"""Flight data models and schemas."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class FlightStatus(str, Enum):
    SCHEDULED = "scheduled"
    ACTIVE = "active"
    LANDED = "landed"
    CANCELLED = "cancelled"
    DELAYED = "delayed"
    DIVERTED = "diverted"


class AircraftType(str, Enum):
    COMMERCIAL = "commercial"
    CARGO = "cargo"
    MILITARY = "military"
    PRIVATE = "private"


class FlightData(BaseModel):
    """Model representing flight information."""

    flight_id: str = Field(..., description="Unique flight identifier")
    flight_number: str = Field(..., description="Flight number (e.g., AA123)")
    airline: str = Field(..., description="Airline name")
    aircraft_type: AircraftType = Field(..., description="Type of aircraft")
    aircraft_model: str = Field(..., description="Aircraft model (e.g., Boeing 737)")

    departure_airport: str = Field(..., description="Departure airport code (ICAO)")
    arrival_airport: str = Field(..., description="Arrival airport code (ICAO)")

    scheduled_departure: datetime = Field(..., description="Scheduled departure time")
    scheduled_arrival: datetime = Field(..., description="Scheduled arrival time")
    actual_departure: Optional[datetime] = Field(None, description="Actual departure time")
    actual_arrival: Optional[datetime] = Field(None, description="Actual arrival time")

    status: FlightStatus = Field(..., description="Current flight status")

    altitude: Optional[float] = Field(None, description="Current altitude in feet")
    speed: Optional[float] = Field(None, description="Current speed in knots")
    heading: Optional[float] = Field(None, description="Current heading in degrees")
    latitude: Optional[float] = Field(None, description="Current latitude")
    longitude: Optional[float] = Field(None, description="Current longitude")

    passengers: Optional[int] = Field(None, description="Number of passengers")
    cargo_weight: Optional[float] = Field(None, description="Cargo weight in kg")


class MilitaryFlightData(FlightData):
    """Extended model for military flight operations."""

    mission_type: Optional[str] = Field(None, description="Type of mission")
    squadron: Optional[str] = Field(None, description="Squadron designation")
    callsign: Optional[str] = Field(None, description="Military callsign")
    fuel_remaining: Optional[float] = Field(None, description="Fuel remaining in gallons")
    weapons_status: Optional[str] = Field(None, description="Weapons configuration")
    clearance_level: Optional[str] = Field(None, description="Security clearance required")


class FlightQuery(BaseModel):
    """Model for flight search queries."""

    flight_number: Optional[str] = None
    departure_airport: Optional[str] = None
    arrival_airport: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    status: Optional[FlightStatus] = None
    aircraft_type: Optional[AircraftType] = None
