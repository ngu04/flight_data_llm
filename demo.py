"""Demo script showing real-time flight data from OpenSky Network."""

from src.flight_service import FlightService


def main():
    """Demonstrate flight service with live data."""
    print("=" * 60)
    print("  Flight Data - OpenSky Network Live Demo")
    print("=" * 60)
    print("\nConnecting to OpenSky Network API...")

    service = FlightService()

    # Get live flights
    print("\n1. LIVE FLIGHTS (First 10):")
    print("-" * 40)
        flights = service.get_live_flights(limit=10)
    if flights:
        print(service.format_flights(flights))
    else:
        print("No flights retrieved. API may be rate-limited.")

    # Get statistics
    print("\n2. GLOBAL FLIGHT STATISTICS:")
    print("-" * 40)
    stats = service.get_statistics()
    print(service.format_statistics(stats))

    # Get flights from a specific country
    print("\n3. FLIGHTS FROM UNITED STATES (First 10):")
    print("-" * 40)
    us_flights = service.get_flights_by_country("United States", limit=10)
    if us_flights:
        print(service.format_flights(us_flights))
    else:
        print("No US flights found in current data.")

    # Get high altitude flights
    print("\n4. HIGH ALTITUDE FLIGHTS (Above 40,000 ft):")
    print("-" * 40)
    high_flights = service.get_high_altitude_flights(min_altitude=40000)
    if high_flights:
        print(service.format_flights(high_flights[:10]))
    else:
        print("No flights above 40,000 ft found.")

    print("\n" + "=" * 60)
    print("Demo complete! Run 'python main.py' for interactive mode.")
    print("=" * 60)


if __name__ == "__main__":
    main()
