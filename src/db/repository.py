"""Data access layer for flight snapshots."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, desc
from sqlalchemy.orm import Session

from .models import FlightSnapshot, CollectionRun


class FlightRepository:
    """Repository for flight snapshot operations."""

    def __init__(self, session: Session):
        self.session = session

    def save_snapshots(self, snapshots: list[dict], snapshot_time: datetime) -> int:
        """
        Save multiple flight snapshots.

        Args:
            snapshots: List of snapshot dictionaries
            snapshot_time: Time of the snapshot collection

        Returns:
            Number of snapshots saved
        """
        count = 0
        for data in snapshots:
            snapshot = FlightSnapshot(
                snapshot_time=snapshot_time,
                icao24=data["icao24"],
                callsign=data.get("callsign"),
                origin_country=data.get("origin_country"),
                latitude=data.get("latitude"),
                longitude=data.get("longitude"),
                altitude=data.get("altitude"),
                geo_altitude=data.get("geo_altitude"),
                velocity=data.get("velocity"),
                heading=data.get("heading"),
                vertical_rate=data.get("vertical_rate"),
                on_ground=data.get("on_ground", False),
                squawk=data.get("squawk"),
                spi=data.get("spi", False),
                position_source=data.get("position_source"),
                last_contact=data.get("last_contact"),
                time_position=data.get("time_position"),
            )
            self.session.add(snapshot)
            count += 1

        self.session.flush()
        return count

    def get_aircraft_track(
        self,
        icao24: str,
        hours: int = 24,
    ) -> list[FlightSnapshot]:
        """
        Get historical positions for an aircraft.

        Args:
            icao24: Aircraft ICAO24 address
            hours: Number of hours to look back

        Returns:
            List of snapshots ordered by time
        """
        since = datetime.now(timezone.utc) - timedelta(hours=hours)
        return (
            self.session.query(FlightSnapshot)
            .filter(
                FlightSnapshot.icao24 == icao24.lower(),
                FlightSnapshot.snapshot_time >= since,
            )
            .order_by(FlightSnapshot.snapshot_time)
            .all()
        )

    def get_aircraft_track_by_callsign(
        self,
        callsign: str,
        hours: int = 24,
    ) -> list[FlightSnapshot]:
        """
        Get historical positions for an aircraft by callsign.

        Args:
            callsign: Aircraft callsign
            hours: Number of hours to look back

        Returns:
            List of snapshots ordered by time
        """
        since = datetime.now(timezone.utc) - timedelta(hours=hours)
        return (
            self.session.query(FlightSnapshot)
            .filter(
                FlightSnapshot.callsign == callsign.upper().strip(),
                FlightSnapshot.snapshot_time >= since,
            )
            .order_by(FlightSnapshot.snapshot_time)
            .all()
        )

    def get_regional_traffic(
        self,
        region: str,
        hours: int = 24,
        limit: int = 1000,
    ) -> list[FlightSnapshot]:
        """
        Get historical traffic for a region.

        Args:
            region: Region name (usa, europe, asia, india)
            hours: Number of hours to look back
            limit: Maximum number of results

        Returns:
            List of snapshots
        """
        regions = {
            "usa": (24.0, 50.0, -125.0, -66.0),
            "europe": (35.0, 72.0, -10.0, 40.0),
            "asia": (10.0, 55.0, 60.0, 150.0),
            "india": (6.0, 36.0, 68.0, 98.0),
        }

        bbox = regions.get(region.lower())
        if not bbox:
            return []

        min_lat, max_lat, min_lon, max_lon = bbox
        since = datetime.now(timezone.utc) - timedelta(hours=hours)

        return (
            self.session.query(FlightSnapshot)
            .filter(
                FlightSnapshot.snapshot_time >= since,
                FlightSnapshot.latitude >= min_lat,
                FlightSnapshot.latitude <= max_lat,
                FlightSnapshot.longitude >= min_lon,
                FlightSnapshot.longitude <= max_lon,
                FlightSnapshot.on_ground == False,  # noqa: E712
            )
            .order_by(desc(FlightSnapshot.snapshot_time))
            .limit(limit)
            .all()
        )

    def get_statistics(self, hours: int = 24) -> dict:
        """
        Get collection statistics for the time period.

        Args:
            hours: Number of hours to analyze

        Returns:
            Dictionary with statistics
        """
        since = datetime.now(timezone.utc) - timedelta(hours=hours)

        total_snapshots = (
            self.session.query(func.count(FlightSnapshot.id))
            .filter(FlightSnapshot.snapshot_time >= since)
            .scalar()
        )

        unique_aircraft = (
            self.session.query(func.count(func.distinct(FlightSnapshot.icao24)))
            .filter(FlightSnapshot.snapshot_time >= since)
            .scalar()
        )

        # Top countries
        top_countries = (
            self.session.query(
                FlightSnapshot.origin_country,
                func.count(func.distinct(FlightSnapshot.icao24)).label("count")
            )
            .filter(FlightSnapshot.snapshot_time >= since)
            .group_by(FlightSnapshot.origin_country)
            .order_by(desc("count"))
            .limit(10)
            .all()
        )

        # Collection runs in period
        collection_runs = (
            self.session.query(func.count(CollectionRun.id))
            .filter(CollectionRun.started_at >= since)
            .scalar()
        )

        return {
            "hours": hours,
            "total_snapshots": total_snapshots or 0,
            "unique_aircraft": unique_aircraft or 0,
            "collection_runs": collection_runs or 0,
            "top_countries": [(c, n) for c, n in top_countries if c],
        }


class CollectionRunRepository:
    """Repository for collection run tracking."""

    def __init__(self, session: Session):
        self.session = session

    def start_run(self, region: Optional[str] = None) -> CollectionRun:
        """Start a new collection run."""
        run = CollectionRun(
            started_at=datetime.now(timezone.utc),
            region=region,
            status="running",
        )
        self.session.add(run)
        self.session.flush()
        return run

    def complete_run(
        self,
        run: CollectionRun,
        flights_collected: int,
    ) -> CollectionRun:
        """Mark a collection run as completed."""
        run.completed_at = datetime.now(timezone.utc)
        run.flights_collected = flights_collected
        run.status = "completed"
        self.session.flush()
        return run

    def fail_run(self, run: CollectionRun, error: str) -> CollectionRun:
        """Mark a collection run as failed."""
        run.completed_at = datetime.now(timezone.utc)
        run.status = "failed"
        run.error_message = error
        self.session.flush()
        return run

    def get_recent_runs(self, limit: int = 10) -> list[CollectionRun]:
        """Get recent collection runs."""
        return (
            self.session.query(CollectionRun)
            .order_by(desc(CollectionRun.started_at))
            .limit(limit)
            .all()
        )
