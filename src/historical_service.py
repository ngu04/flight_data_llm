"""Historical flight query service using PostgreSQL storage."""

from typing import Optional

from .db import session_scope, FlightRepository


class HistoricalFlightService:
    """Service for querying historical flight data from PostgreSQL."""

    def get_aircraft_track(self, icao24: str, hours: int = 24) -> list[dict]:
        """
        Get historical track for an aircraft by ICAO24 address.

        Args:
            icao24: Aircraft ICAO24 address
            hours: Number of hours to look back

        Returns:
            List of position records
        """
        with session_scope() as session:
            repo = FlightRepository(session)
            snapshots = repo.get_aircraft_track(icao24, hours)
            return [self._snapshot_to_dict(s) for s in snapshots]

    def get_aircraft_track_by_callsign(
        self,
        callsign: str,
        hours: int = 24,
    ) -> list[dict]:
        """
        Get historical track for an aircraft by callsign.

        Args:
            callsign: Aircraft callsign
            hours: Number of hours to look back

        Returns:
            List of position records
        """
        with session_scope() as session:
            repo = FlightRepository(session)
            snapshots = repo.get_aircraft_track_by_callsign(callsign, hours)
            return [self._snapshot_to_dict(s) for s in snapshots]

    def get_regional_traffic(
        self,
        region: str,
        hours: int = 24,
        limit: int = 500,
    ) -> list[dict]:
        """
        Get historical traffic for a region.

        Args:
            region: Region name (usa, europe, asia, india)
            hours: Number of hours to look back
            limit: Maximum number of results

        Returns:
            List of flight records
        """
        with session_scope() as session:
            repo = FlightRepository(session)
            snapshots = repo.get_regional_traffic(region, hours, limit)
            return [self._snapshot_to_dict(s) for s in snapshots]

    def get_statistics(self, hours: int = 24) -> dict:
        """
        Get historical statistics.

        Args:
            hours: Number of hours to analyze

        Returns:
            Dictionary with statistics
        """
        with session_scope() as session:
            repo = FlightRepository(session)
            return repo.get_statistics(hours)

    def _snapshot_to_dict(self, snapshot) -> dict:
        """Convert a FlightSnapshot to a dictionary."""
        return {
            "snapshot_time": snapshot.snapshot_time.isoformat(),
            "icao24": snapshot.icao24,
            "callsign": snapshot.callsign,
            "origin_country": snapshot.origin_country,
            "latitude": snapshot.latitude,
            "longitude": snapshot.longitude,
            "altitude_feet": snapshot.altitude_feet,
            "velocity_knots": snapshot.speed_knots,
            "heading": snapshot.heading,
            "vertical_rate": snapshot.vertical_rate,
            "on_ground": snapshot.on_ground,
        }

    def format_track(self, track: list[dict]) -> str:
        """Format a flight track for display."""
        if not track:
            return "No historical data found for this aircraft."

        lines = [
            f"Historical Track ({len(track)} positions):",
            f"Aircraft: {track[0].get('icao24', 'N/A')} "
            f"({track[0].get('callsign', 'N/A')})",
            f"Period: {track[0].get('snapshot_time', 'N/A')} to "
            f"{track[-1].get('snapshot_time', 'N/A')}",
            "",
            "Time                      | Lat      | Lon       | Alt (ft) | Speed (kts)",
            "-" * 75,
        ]

        for pos in track[-20:]:  # Show last 20 positions
            time = pos.get("snapshot_time", "N/A")[:19]
            lat = f"{pos.get('latitude', 0):.4f}" if pos.get("latitude") else "N/A"
            lon = f"{pos.get('longitude', 0):.4f}" if pos.get("longitude") else "N/A"
            alt = f"{pos.get('altitude_feet', 0):.0f}" if pos.get("altitude_feet") else "N/A"
            spd = f"{pos.get('velocity_knots', 0):.0f}" if pos.get("velocity_knots") else "N/A"
            lines.append(f"{time} | {lat:>8} | {lon:>9} | {alt:>8} | {spd:>6}")

        if len(track) > 20:
            lines.append(f"\n(Showing last 20 of {len(track)} positions)")

        return "\n".join(lines)

    def format_regional_summary(
        self,
        traffic: list[dict],
        region: str,
        hours: int,
    ) -> str:
        """Format regional traffic summary."""
        if not traffic:
            return f"No historical traffic data for {region} in the last {hours} hours."

        # Count unique aircraft
        unique_aircraft = len(set(t["icao24"] for t in traffic))

        # Count by country
        countries: dict[str, int] = {}
        for t in traffic:
            country = t.get("origin_country", "Unknown")
            countries[country] = countries.get(country, 0) + 1

        top_countries = sorted(countries.items(), key=lambda x: x[1], reverse=True)[:10]

        lines = [
            f"Historical Regional Traffic: {region.upper()}",
            f"Time Period: Last {hours} hours",
            f"Total Snapshots: {len(traffic)}",
            f"Unique Aircraft: {unique_aircraft}",
            "",
            "Top Countries:",
        ]

        for country, count in top_countries:
            lines.append(f"  {country}: {count} snapshots")

        return "\n".join(lines)

    def format_statistics(self, stats: dict) -> str:
        """Format historical statistics for display."""
        lines = [
            f"Historical Flight Statistics (Last {stats['hours']} hours):",
            f"  Total Snapshots: {stats['total_snapshots']:,}",
            f"  Unique Aircraft Tracked: {stats['unique_aircraft']:,}",
            f"  Collection Runs: {stats['collection_runs']:,}",
            "",
            "Top Countries by Unique Aircraft:",
        ]

        for country, count in stats.get("top_countries", []):
            lines.append(f"  {country}: {count}")

        return "\n".join(lines)
