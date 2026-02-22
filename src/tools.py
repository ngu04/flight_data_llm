"""LangChain tools for real-time flight data operations using OpenSky Network."""

from typing import Optional
from langchain.tools import tool
from langchain_core.tools import ToolException

from .flight_service import FlightService


flight_service = FlightService()


@tool
def get_live_flights(region: Optional[str] = None, limit: int = 20) -> str:
    """
    Get currently active flights in real-time from OpenSky Network.

    Args:
        region: Optional region filter - one of: usa, europe, asia, india (leave empty for worldwide)
        limit: Maximum number of flights to return (default 20)

    Returns:
        List of currently airborne flights with callsign, country, altitude, speed, heading
    """
    try:
        flights = flight_service.get_live_flights(region=region, limit=limit)
        if not flights:
            return "No live flights found. The API may be rate-limited, try again in a few seconds."
        return flight_service.format_flights(flights)
    except Exception as e:
        raise ToolException(f"Error fetching live flights: {str(e)}")


@tool
def search_flights(
    callsign: Optional[str] = None,
    origin_country: Optional[str] = None,
    region: Optional[str] = None,
    min_altitude: Optional[float] = None,
    max_altitude: Optional[float] = None,
) -> str:
    """
    Search for flights based on various criteria.

    Args:
        callsign: Flight callsign to search for (e.g., UAL123, BAW456)
        origin_country: Country of origin (e.g., United States, Germany)
        region: Region filter - one of: usa, europe, asia, india
        min_altitude: Minimum altitude in feet
        max_altitude: Maximum altitude in feet

    Returns:
        List of matching flights with details
    """
    try:
        flights = flight_service.search_flights(
            callsign=callsign,
            origin_country=origin_country,
            region=region,
            min_altitude=min_altitude,
            max_altitude=max_altitude,
        )
        if not flights:
            return "No flights found matching the criteria."
        return flight_service.format_flights(flights)
    except Exception as e:
        raise ToolException(f"Error searching flights: {str(e)}")


@tool
def get_flight_details(callsign: str) -> str:
    """
    Get detailed information about a specific flight by its callsign.

    Args:
        callsign: The flight callsign (e.g., UAL123, BAW456, DLH789)

    Returns:
        Detailed flight information including position, altitude, speed, heading
    """
    try:
        flight = flight_service.get_flight_by_callsign(callsign)
        if not flight:
            return f"Flight with callsign '{callsign}' not found. It may not be airborne right now."
        return flight_service.format_flight_details(flight)
    except Exception as e:
        raise ToolException(f"Error getting flight details: {str(e)}")


@tool
def get_flight_position(callsign: str) -> str:
    """
    Get current real-time position and tracking data for a flight.

    Args:
        callsign: The flight callsign (e.g., UAL123)

    Returns:
        Current position (lat/lon), altitude, speed, and heading
    """
    try:
        flight = flight_service.get_flight_by_callsign(callsign)
        if not flight:
            return f"Flight '{callsign}' not found or not currently airborne."
        if flight.on_ground:
            return f"Flight '{callsign}' is currently on the ground."
        return flight_service.format_position(flight)
    except Exception as e:
        raise ToolException(f"Error getting flight position: {str(e)}")


@tool
def get_airport_traffic(airport_code: str) -> str:
    """
    Get recent arrivals and departures at an airport.

    Args:
        airport_code: ICAO airport code (e.g., KJFK, EGLL, EDDF)

    Returns:
        Recent arrivals and departures at the airport
    """
    try:
        arrivals = flight_service.get_airport_arrivals(airport_code)
        departures = flight_service.get_airport_departures(airport_code)
        return flight_service.format_airport_traffic(airport_code, arrivals, departures)
    except Exception as e:
        raise ToolException(f"Error getting airport traffic: {str(e)}")


@tool
def get_flights_by_country(country: str, limit: int = 30) -> str:
    """
    Get all currently airborne flights from a specific country.

    Args:
        country: Country name (e.g., United States, Germany, India, United Kingdom)
        limit: Maximum number of results (default 30)

    Returns:
        List of flights from that country
    """
    try:
        flights = flight_service.get_flights_by_country(country, limit)
        if not flights:
            return f"No flights found from {country}."
        return f"Flights from {country}:\n" + flight_service.format_flights(flights)
    except Exception as e:
        raise ToolException(f"Error getting flights by country: {str(e)}")


@tool
def get_flight_statistics(region: Optional[str] = None) -> str:
    """
    Get statistics about current global or regional flight traffic.

    Args:
        region: Optional region - one of: usa, europe, asia, india (leave empty for global)

    Returns:
        Statistics including total flights, countries, average altitude
    """
    try:
        stats = flight_service.get_statistics(region)
        return flight_service.format_statistics(stats)
    except Exception as e:
        raise ToolException(f"Error getting statistics: {str(e)}")


@tool
def get_high_altitude_flights(min_altitude: float = 40000) -> str:
    """
    Get flights currently flying at high altitude.

    Args:
        min_altitude: Minimum altitude in feet (default 40000)

    Returns:
        List of high-altitude flights
    """
    try:
        flights = flight_service.get_high_altitude_flights(min_altitude)
        if not flights:
            return f"No flights found above {min_altitude} feet."
        return f"Flights above {min_altitude} ft:\n" + flight_service.format_flights(flights)
    except Exception as e:
        raise ToolException(f"Error getting high altitude flights: {str(e)}")


# Historical data tools

@tool
def get_historical_flight_track(icao24: str, hours: int = 24) -> str:
    """
    Get the historical track of an aircraft by its ICAO24 address.

    This shows where the aircraft has been over the specified time period,
    including positions, altitudes, and speeds at each recorded point.

    Args:
        icao24: The ICAO24 hex address of the aircraft (e.g., a1b2c3)
        hours: Number of hours to look back (default 24, max 168 for a week)

    Returns:
        Historical track with timestamps, positions, altitudes, and speeds
    """
    try:
        track = flight_service.get_historical_track(icao24, hours)
        return flight_service.format_historical_track(track)
    except Exception as e:
        raise ToolException(f"Error getting historical track: {str(e)}")


@tool
def get_historical_flight_track_by_callsign(callsign: str, hours: int = 24) -> str:
    """
    Get the historical track of an aircraft by its callsign.

    This shows where the aircraft has been over the specified time period.

    Args:
        callsign: The flight callsign (e.g., UAL123, BAW456)
        hours: Number of hours to look back (default 24)

    Returns:
        Historical track with timestamps, positions, altitudes, and speeds
    """
    try:
        track = flight_service.get_historical_track_by_callsign(callsign, hours)
        return flight_service.format_historical_track(track)
    except Exception as e:
        raise ToolException(f"Error getting historical track: {str(e)}")


@tool
def get_historical_regional_traffic(region: str, hours: int = 24) -> str:
    """
    Get historical flight traffic patterns for a region.

    Shows aircraft that have been tracked in the region over the time period,
    including country breakdown and unique aircraft counts.

    Args:
        region: Region name - one of: usa, europe, asia, india
        hours: Number of hours to look back (default 24, max 168 for a week)

    Returns:
        Summary of historical regional traffic with statistics
    """
    try:
        traffic = flight_service.get_historical_regional_traffic(region, hours)
        return flight_service.format_historical_regional(traffic, region, hours)
    except Exception as e:
        raise ToolException(f"Error getting regional traffic: {str(e)}")


@tool
def get_historical_statistics(hours: int = 24) -> str:
    """
    Get historical flight collection statistics.

    Shows how many flights have been tracked, unique aircraft seen,
    and breakdown by country over the specified time period.

    Args:
        hours: Number of hours to analyze (default 24, max 168 for a week)

    Returns:
        Historical statistics including total snapshots, unique aircraft, and top countries
    """
    try:
        stats = flight_service.get_historical_statistics(hours)
        return flight_service.format_historical_statistics(stats)
    except Exception as e:
        raise ToolException(f"Error getting historical statistics: {str(e)}")


# Tools list for agent
flight_tools = [
    # Real-time tools
    get_live_flights,
    search_flights,
    get_flight_details,
    get_flight_position,
    get_airport_traffic,
    get_flights_by_country,
    get_flight_statistics,
    get_high_altitude_flights,
    # Historical data tools
    get_historical_flight_track,
    get_historical_flight_track_by_callsign,
    get_historical_regional_traffic,
    get_historical_statistics,
]
