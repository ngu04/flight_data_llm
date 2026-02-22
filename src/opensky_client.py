"""OpenSky Network API client for real-time flight data."""

import time
from typing import Optional
from dataclasses import dataclass

import requests


@dataclass
class FlightState:
    """Represents a single aircraft state from OpenSky."""
    icao24: str  # Unique ICAO 24-bit address (hex)
    callsign: Optional[str]  # Callsign (8 chars)
    origin_country: str  # Country of origin
    time_position: Optional[int]  # Unix timestamp of last position update
    last_contact: int  # Unix timestamp of last contact
    longitude: Optional[float]  # WGS-84 longitude
    latitude: Optional[float]  # WGS-84 latitude
    altitude: Optional[float]  # Barometric altitude in meters
    on_ground: bool  # Whether aircraft is on ground
    velocity: Optional[float]  # Velocity in m/s
    heading: Optional[float]  # True track in degrees (0=north)
    vertical_rate: Optional[float]  # Vertical rate in m/s
    sensors: Optional[list]  # IDs of receivers
    geo_altitude: Optional[float]  # Geometric altitude in meters
    squawk: Optional[str]  # Transponder code
    spi: bool  # Special purpose indicator
    position_source: int  # 0=ADS-B, 1=ASTERIX, 2=MLAT

    @property
    def altitude_feet(self) -> Optional[float]:
        """Get altitude in feet."""
        if self.altitude is None:
            return None
        return self.altitude * 3.28084

    @property
    def speed_knots(self) -> Optional[float]:
        """Get speed in knots."""
        if self.velocity is None:
            return None
        return self.velocity * 1.94384

    @classmethod
    def from_api_response(cls, state: list) -> "FlightState":
        """Create FlightState from OpenSky API response array."""
        return cls(
            icao24=state[0] or "",
            callsign=(state[1] or "").strip(),
            origin_country=state[2] or "",
            time_position=state[3],
            last_contact=state[4] or 0,
            longitude=state[5],
            latitude=state[6],
            altitude=state[7],  # barometric
            on_ground=state[8] or False,
            velocity=state[9],
            heading=state[10],
            vertical_rate=state[11],
            sensors=state[12],
            geo_altitude=state[13],
            squawk=state[14],
            spi=state[15] or False,
            position_source=state[16] or 0,
        )


class OpenSkyClient:
    """Client for OpenSky Network REST API."""

    BASE_URL = "https://opensky-network.org/api"

    def __init__(self, username: Optional[str] = None, password: Optional[str] = None):
        """
        Initialize OpenSky client.

        Args:
            username: Optional OpenSky username for higher rate limits
            password: Optional OpenSky password
        """
        self.auth = (username, password) if username and password else None
        self.session = requests.Session()
        self._last_request_time = 0
        self._min_request_interval = 10  # seconds between requests (anonymous limit)

    def _rate_limit(self):
        """Ensure we don't exceed rate limits."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self._min_request_interval:
            time.sleep(self._min_request_interval - elapsed)
        self._last_request_time = time.time()

    def _get(self, endpoint: str, params: Optional[dict] = None) -> dict:
        """Make GET request to API."""
        self._rate_limit()
        url = f"{self.BASE_URL}{endpoint}"
        response = self.session.get(url, params=params, auth=self.auth, timeout=30)
        response.raise_for_status()
        return response.json()

    def get_all_states(
        self,
        bbox: Optional[tuple] = None,
        icao24: Optional[list] = None,
    ) -> list[FlightState]:
        """
        Get all current aircraft states.

        Args:
            bbox: Bounding box (min_lat, max_lat, min_lon, max_lon)
            icao24: List of ICAO24 addresses to filter

        Returns:
            List of FlightState objects
        """
        params = {}
        if bbox:
            params["lamin"] = bbox[0]
            params["lamax"] = bbox[1]
            params["lomin"] = bbox[2]
            params["lomax"] = bbox[3]
        if icao24:
            params["icao24"] = ",".join(icao24)

        try:
            data = self._get("/states/all", params)
            if not data or not data.get("states"):
                return []
            return [FlightState.from_api_response(s) for s in data["states"]]
        except requests.RequestException as e:
            print(f"API error: {e}")
            return []

    def get_flights_by_aircraft(
        self,
        icao24: str,
        begin: int,
        end: int,
    ) -> list[dict]:
        """
        Get flights for a specific aircraft in time range.

        Args:
            icao24: ICAO24 address of aircraft
            begin: Start time (Unix timestamp)
            end: End time (Unix timestamp)

        Returns:
            List of flight dictionaries
        """
        params = {"icao24": icao24, "begin": begin, "end": end}
        try:
            return self._get("/flights/aircraft", params) or []
        except requests.RequestException:
            return []

    def get_arrivals_by_airport(
        self,
        airport: str,
        begin: int,
        end: int,
    ) -> list[dict]:
        """
        Get arrivals at an airport.

        Args:
            airport: ICAO airport code
            begin: Start time (Unix timestamp)
            end: End time (Unix timestamp)

        Returns:
            List of arrival flight dictionaries
        """
        params = {"airport": airport, "begin": begin, "end": end}
        try:
            return self._get("/flights/arrival", params) or []
        except requests.RequestException:
            return []

    def get_departures_by_airport(
        self,
        airport: str,
        begin: int,
        end: int,
    ) -> list[dict]:
        """
        Get departures from an airport.

        Args:
            airport: ICAO airport code
            begin: Start time (Unix timestamp)
            end: End time (Unix timestamp)

        Returns:
            List of departure flight dictionaries
        """
        params = {"airport": airport, "begin": begin, "end": end}
        try:
            return self._get("/flights/departure", params) or []
        except requests.RequestException:
            return []

    def get_states_by_region(self, region: str) -> list[FlightState]:
        """
        Get flights in a predefined region.

        Args:
            region: Region name (usa, europe, asia)

        Returns:
            List of FlightState objects
        """
        regions = {
            "usa": (24.0, 50.0, -125.0, -66.0),
            "europe": (35.0, 72.0, -10.0, 40.0),
            "asia": (10.0, 55.0, 60.0, 150.0),
            "india": (6.0, 36.0, 68.0, 98.0),
        }
        bbox = regions.get(region.lower())
        if bbox:
            return self.get_all_states(bbox=bbox)
        return self.get_all_states()
