"""Flight data service using OpenSky Network API."""

import time
from typing import Optional

from .opensky_client import OpenSkyClient, FlightState
from .historical_service import HistoricalFlightService


class FlightService:
    """Service for querying real-time flight data from OpenSky Network."""

    def __init__(self, username: Optional[str] = None, password: Optional[str] = None):
        """
        Initialize flight service.

        Args:
            username: Optional OpenSky username for higher rate limits
            password: Optional OpenSky password
        """
        self.client = OpenSkyClient(username, password)
        self._cache: list[FlightState] = []
        self._cache_time: float = 0
        self._cache_ttl: float = 15  # Cache for 15 seconds
        self._historical_service: Optional[HistoricalFlightService] = None

    @property
    def historical(self) -> HistoricalFlightService:
        """Get the historical flight service (lazy initialized)."""
        if self._historical_service is None:
            self._historical_service = HistoricalFlightService()
        return self._historical_service

    def _get_cached_states(self, region: Optional[str] = None) -> list[FlightState]:
        """Get states with caching to avoid rate limits."""
        now = time.time()
        if now - self._cache_time > self._cache_ttl or not self._cache:
            if region:
                self._cache = self.client.get_states_by_region(region)
            else:
                self._cache = self.client.get_all_states()
            self._cache_time = now
        return self._cache

    def get_live_flights(
        self,
        region: Optional[str] = None,
        limit: int = 50,
    ) -> list[FlightState]:
        """
        Get current live flights.

        Args:
            region: Optional region filter (usa, europe, asia, india)
            limit: Maximum number of flights to return

        Returns:
            List of FlightState objects
        """
        states = self._get_cached_states(region)
        # Filter out ground aircraft and those without callsigns
        airborne = [s for s in states if not s.on_ground and s.callsign]
        return airborne[:limit]

    def search_flights(
        self,
        callsign: Optional[str] = None,
        origin_country: Optional[str] = None,
        region: Optional[str] = None,
        min_altitude: Optional[float] = None,
        max_altitude: Optional[float] = None,
    ) -> list[FlightState]:
        """
        Search flights by various criteria.

        Args:
            callsign: Callsign pattern to search for
            origin_country: Country of origin
            region: Region filter (usa, europe, asia, india)
            min_altitude: Minimum altitude in feet
            max_altitude: Maximum altitude in feet

        Returns:
            List of matching FlightState objects
        """
        states = self._get_cached_states(region)
        results = []

        for state in states:
            if state.on_ground:
                continue

            if callsign and callsign.upper() not in (state.callsign or "").upper():
                continue

            if origin_country and origin_country.lower() not in state.origin_country.lower():
                continue

            alt_feet = state.altitude_feet
            if min_altitude and (alt_feet is None or alt_feet < min_altitude):
                continue
            if max_altitude and (alt_feet is None or alt_feet > max_altitude):
                continue

            results.append(state)

        return results[:100]  # Limit results

    def get_flight_by_callsign(self, callsign: str) -> Optional[FlightState]:
        """Get a specific flight by callsign."""
        states = self._get_cached_states()
        callsign = callsign.upper().strip()
        for state in states:
            if (state.callsign or "").strip().upper() == callsign:
                return state
        return None

    def get_flight_by_icao24(self, icao24: str) -> Optional[FlightState]:
        """Get a specific flight by ICAO24 address."""
        states = self._get_cached_states()
        icao24 = icao24.lower().strip()
        for state in states:
            if state.icao24.lower() == icao24:
                return state
        return None

    def get_airport_arrivals(self, airport_code: str, hours: int = 2) -> list[dict]:
        """
        Get recent arrivals at an airport.

        Args:
            airport_code: ICAO airport code (e.g., KJFK)
            hours: Number of hours to look back

        Returns:
            List of arrival records
        """
        end = int(time.time())
        begin = end - (hours * 3600)
        return self.client.get_arrivals_by_airport(airport_code.upper(), begin, end)

    def get_airport_departures(self, airport_code: str, hours: int = 2) -> list[dict]:
        """
        Get recent departures from an airport.

        Args:
            airport_code: ICAO airport code (e.g., KJFK)
            hours: Number of hours to look back

        Returns:
            List of departure records
        """
        end = int(time.time())
        begin = end - (hours * 3600)
        return self.client.get_departures_by_airport(airport_code.upper(), begin, end)

    def get_flights_by_country(self, country: str, limit: int = 50) -> list[FlightState]:
        """Get flights from a specific country."""
        states = self._get_cached_states()
        results = [s for s in states if country.lower() in s.origin_country.lower() and not s.on_ground]
        return results[:limit]

    def get_high_altitude_flights(self, min_altitude: float = 35000) -> list[FlightState]:
        """Get flights above a certain altitude (in feet)."""
        states = self._get_cached_states()
        return [s for s in states if s.altitude_feet and s.altitude_feet >= min_altitude]

    # Historical query methods
    def get_historical_track(self, icao24: str, hours: int = 24) -> list[dict]:
        """Get historical track for an aircraft by ICAO24."""
        return self.historical.get_aircraft_track(icao24, hours)

    def get_historical_track_by_callsign(self, callsign: str, hours: int = 24) -> list[dict]:
        """Get historical track for an aircraft by callsign."""
        return self.historical.get_aircraft_track_by_callsign(callsign, hours)

    def get_historical_regional_traffic(
        self,
        region: str,
        hours: int = 24,
        limit: int = 500,
    ) -> list[dict]:
        """Get historical traffic for a region."""
        return self.historical.get_regional_traffic(region, hours, limit)

    def get_historical_statistics(self, hours: int = 24) -> dict:
        """Get historical collection statistics."""
        return self.historical.get_statistics(hours)

    def format_historical_track(self, track: list[dict]) -> str:
        """Format historical track for display."""
        return self.historical.format_track(track)

    def format_historical_regional(
        self,
        traffic: list[dict],
        region: str,
        hours: int,
    ) -> str:
        """Format historical regional summary."""
        return self.historical.format_regional_summary(traffic, region, hours)

    def format_historical_statistics(self, stats: dict) -> str:
        """Format historical statistics for display."""
        return self.historical.format_statistics(stats)

    # Formatting methods
    def format_flight(self, state: FlightState) -> str:
        """Format a single flight for display."""
        alt = f"{state.altitude_feet:.0f} ft" if state.altitude_feet else "N/A"
        speed = f"{state.speed_knots:.0f} kts" if state.speed_knots else "N/A"
        heading = f"{state.heading:.0f}°" if state.heading else "N/A"
        return (
            f"{state.callsign or 'N/A':8} | {state.origin_country:15} | "
            f"Alt: {alt:10} | Speed: {speed:8} | Heading: {heading}"
        )

    def format_flights(self, states: list[FlightState]) -> str:
        """Format multiple flights for display."""
        if not states:
            return "No flights found."
        lines = [self.format_flight(s) for s in states]
        return "\n".join(lines)

    def format_flight_details(self, state: FlightState) -> str:
        """Format detailed flight information."""
        return f"""
Callsign: {state.callsign or 'Unknown'}
ICAO24: {state.icao24}
Origin Country: {state.origin_country}

Position:
  Latitude: {state.latitude:.4f}° if state.latitude else 'N/A'
  Longitude: {state.longitude:.4f}° if state.longitude else 'N/A'
  Altitude: {state.altitude_feet:.0f} ft if state.altitude_feet else 'N/A'
  Geo Altitude: {state.geo_altitude * 3.28084:.0f} ft if state.geo_altitude else 'N/A'

Movement:
  Speed: {state.speed_knots:.0f} knots if state.speed_knots else 'N/A'
  Heading: {state.heading:.0f}° if state.heading else 'N/A'
  Vertical Rate: {state.vertical_rate:.0f} m/s if state.vertical_rate else 'N/A'

Status:
  On Ground: {'Yes' if state.on_ground else 'No'}
  Squawk: {state.squawk or 'N/A'}
  Position Source: {'ADS-B' if state.position_source == 0 else 'MLAT/Other'}
"""

    def format_position(self, state: FlightState) -> str:
        """Format position data for a flight."""
        return f"""
Flight {state.callsign} Position:
  Latitude: {state.latitude:.4f}°
  Longitude: {state.longitude:.4f}°
  Altitude: {state.altitude_feet:.0f} ft
  Speed: {state.speed_knots:.0f} knots
  Heading: {state.heading:.0f}°
  Vertical Rate: {state.vertical_rate or 0:.0f} m/s
"""

    def format_airport_traffic(self, airport: str, arrivals: list, departures: list) -> str:
        """Format airport traffic data."""
        lines = [f"Airport: {airport}", "", "RECENT ARRIVALS:"]

        if arrivals:
            for arr in arrivals[:10]:
                callsign = arr.get("callsign", "N/A")
                origin = arr.get("estDepartureAirport", "N/A")
                lines.append(f"  {callsign} from {origin}")
        else:
            lines.append("  No recent arrivals found")

        lines.extend(["", "RECENT DEPARTURES:"])

        if departures:
            for dep in departures[:10]:
                callsign = dep.get("callsign", "N/A")
                dest = dep.get("estArrivalAirport", "N/A")
                lines.append(f"  {callsign} to {dest}")
        else:
            lines.append("  No recent departures found")

        return "\n".join(lines)

    def get_statistics(self, region: Optional[str] = None) -> dict:
        """Get statistics about current flights."""
        states = self._get_cached_states(region)
        airborne = [s for s in states if not s.on_ground]

        countries = {}
        for s in airborne:
            countries[s.origin_country] = countries.get(s.origin_country, 0) + 1

        top_countries = sorted(countries.items(), key=lambda x: x[1], reverse=True)[:10]

        altitudes = [s.altitude_feet for s in airborne if s.altitude_feet]
        avg_altitude = sum(altitudes) / len(altitudes) if altitudes else 0

        return {
            "total_tracked": len(states),
            "airborne": len(airborne),
            "on_ground": len(states) - len(airborne),
            "top_countries": top_countries,
            "average_altitude_ft": avg_altitude,
        }

    def format_statistics(self, stats: dict) -> str:
        """Format statistics for display."""
        lines = [
            "Flight Statistics:",
            f"  Total Aircraft Tracked: {stats['total_tracked']}",
            f"  Currently Airborne: {stats['airborne']}",
            f"  On Ground: {stats['on_ground']}",
            f"  Average Altitude: {stats['average_altitude_ft']:.0f} ft",
            "",
            "Top Countries by Aircraft:",
        ]
        for country, count in stats["top_countries"]:
            lines.append(f"  {country}: {count}")
        return "\n".join(lines)
