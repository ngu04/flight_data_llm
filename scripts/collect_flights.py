#!/usr/bin/env python3
"""
Flight data collector script.

Collects flight snapshots from OpenSky Network and stores them in PostgreSQL.

Usage:
    # Initialize database tables
    python scripts/collect_flights.py --init-db

    # Run single collection
    python scripts/collect_flights.py

    # Run single collection for a specific region
    python scripts/collect_flights.py --region usa

    # Run continuous collection (every 5 minutes)
    python scripts/collect_flights.py --continuous

    # Run continuous collection for a region
    python scripts/collect_flights.py --continuous --region europe
"""

import argparse
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv

load_dotenv()

from src.opensky_client import OpenSkyClient
from src.db import (
    init_db,
    session_scope,
    FlightRepository,
    CollectionRunRepository,
)


COLLECTION_INTERVAL = 300  # 5 minutes in seconds


def collect_flights(region: str | None = None) -> int:
    """
    Collect current flight data and store in database.

    Args:
        region: Optional region to collect (usa, europe, asia, india)

    Returns:
        Number of flights collected
    """
    client = OpenSkyClient()

    with session_scope() as session:
        flight_repo = FlightRepository(session)
        run_repo = CollectionRunRepository(session)

        # Start tracking this collection run
        run = run_repo.start_run(region=region)
        snapshot_time = datetime.now(timezone.utc)

        try:
            # Get flight states from OpenSky
            if region:
                print(f"Collecting flights for region: {region}")
                states = client.get_states_by_region(region)
            else:
                print("Collecting worldwide flights")
                states = client.get_all_states()

            if not states:
                print("No flights received from API")
                run_repo.complete_run(run, 0)
                return 0

            # Convert to dictionaries for storage
            snapshots = []
            for state in states:
                snapshots.append({
                    "icao24": state.icao24,
                    "callsign": state.callsign,
                    "origin_country": state.origin_country,
                    "latitude": state.latitude,
                    "longitude": state.longitude,
                    "altitude": state.altitude,
                    "geo_altitude": state.geo_altitude,
                    "velocity": state.velocity,
                    "heading": state.heading,
                    "vertical_rate": state.vertical_rate,
                    "on_ground": state.on_ground,
                    "squawk": state.squawk,
                    "spi": state.spi,
                    "position_source": state.position_source,
                    "last_contact": state.last_contact,
                    "time_position": state.time_position,
                })

            # Save to database
            count = flight_repo.save_snapshots(snapshots, snapshot_time)
            run_repo.complete_run(run, count)

            print(f"Collected {count} flights at {snapshot_time}")
            return count

        except Exception as e:
            run_repo.fail_run(run, str(e))
            print(f"Collection failed: {e}")
            raise


def continuous_collect(region: str | None = None):
    """Run continuous collection at the specified interval."""
    print(f"Starting continuous collection (interval: {COLLECTION_INTERVAL}s)")
    if region:
        print(f"Region: {region}")
    print("Press Ctrl+C to stop\n")

    while True:
        try:
            collect_flights(region)
        except KeyboardInterrupt:
            print("\nStopping collector...")
            break
        except Exception as e:
            print(f"Error during collection: {e}")
            # Continue collecting even after errors

        # Wait for next collection
        print(f"Next collection in {COLLECTION_INTERVAL} seconds...")
        time.sleep(COLLECTION_INTERVAL)


def main():
    parser = argparse.ArgumentParser(
        description="Collect flight data from OpenSky Network"
    )
    parser.add_argument(
        "--init-db",
        action="store_true",
        help="Initialize database tables",
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run continuous collection",
    )
    parser.add_argument(
        "--region",
        type=str,
        choices=["usa", "europe", "asia", "india"],
        help="Region to collect flights for",
    )

    args = parser.parse_args()

    if args.init_db:
        print("Initializing database tables...")
        init_db()
        print("Database tables created successfully!")
        return

    if args.continuous:
        continuous_collect(args.region)
    else:
        collect_flights(args.region)


if __name__ == "__main__":
    main()
