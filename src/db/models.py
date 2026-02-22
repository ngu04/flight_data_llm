"""ORM models for flight data storage."""

from datetime import datetime

from sqlalchemy import (
    Column, BigInteger, String, Float, Boolean, Integer,
    DateTime, Text, Index
)

from .database import Base


class FlightSnapshot(Base):
    """Represents a single aircraft state snapshot."""

    __tablename__ = "flight_snapshots"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    snapshot_time = Column(DateTime(timezone=True), nullable=False, index=True)

    # Aircraft identification
    icao24 = Column(String(6), nullable=False, index=True)
    callsign = Column(String(8), index=True)
    origin_country = Column(String(100))

    # Position
    latitude = Column(Float)
    longitude = Column(Float)
    altitude = Column(Float)  # Barometric altitude in meters
    geo_altitude = Column(Float)  # Geometric altitude in meters

    # Movement
    velocity = Column(Float)  # m/s
    heading = Column(Float)  # degrees
    vertical_rate = Column(Float)  # m/s

    # Status
    on_ground = Column(Boolean, default=False)
    squawk = Column(String(4))
    spi = Column(Boolean, default=False)
    position_source = Column(Integer)  # 0=ADS-B, 1=ASTERIX, 2=MLAT

    # Timestamps from API
    last_contact = Column(BigInteger)
    time_position = Column(BigInteger)

    __table_args__ = (
        Index("idx_snapshot_time_icao", "snapshot_time", "icao24"),
        Index("idx_callsign_time", "callsign", "snapshot_time"),
    )

    @property
    def altitude_feet(self) -> float | None:
        """Get altitude in feet."""
        if self.altitude is None:
            return None
        return self.altitude * 3.28084

    @property
    def speed_knots(self) -> float | None:
        """Get speed in knots."""
        if self.velocity is None:
            return None
        return self.velocity * 1.94384


class CollectionRun(Base):
    """Tracks data collection runs for monitoring."""

    __tablename__ = "collection_runs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    started_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime(timezone=True))
    flights_collected = Column(Integer, default=0)
    region = Column(String(50))
    status = Column(String(20), default="running")  # running, completed, failed
    error_message = Column(Text)
