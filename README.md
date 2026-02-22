# Flight Data LLM

A conversational flight data assistant powered by LangChain and the OpenSky Network API. Query real-time and historical flight information using natural language.

## Features

**Real-Time Data:**
- Live flight tracking worldwide or by region (USA, Europe, Asia, India)
- Search flights by callsign, country, or altitude
- Airport arrivals and departures
- Flight statistics and high-altitude tracking

**Historical Data:**
- Track aircraft positions over time (up to a week)
- Regional traffic pattern analysis
- Collection statistics and trends

## Requirements

- Python 3.10+
- PostgreSQL (for historical data)
- Ollama or OpenAI API key

## Installation

1. Clone and setup:
   ```bash
   cd flight_data_llm
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Configure environment:
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

3. Setup PostgreSQL (for historical data):
   ```bash
   createdb flight_data_open_sky
   python scripts/collect_flights.py --init-db
   ```

## Configuration

Edit `.env` to configure:

```bash
# LLM Provider: "ollama" or "openai"
LLM_PROVIDER=ollama

# Ollama (default)
OLLAMA_MODEL=mistral
OLLAMA_BASE_URL=http://localhost:11434

# OpenAI (if using)
OPENAI_API_KEY=your-key-here
OPENAI_MODEL=gpt-4

# PostgreSQL
DATABASE_URL=postgresql://localhost/flight_data_open_sky
```

## Usage

### Interactive Chat

```bash
python main.py
```

Example queries:
- "Show me live flights over Europe"
- "What's the current position of UAL123?"
- "Get airport traffic at KJFK"
- "Show flights from Germany"

### Historical Data Collection

Start the collector to build historical data:

```bash
# Single collection
python scripts/collect_flights.py

# Continuous (every 5 minutes)
python scripts/collect_flights.py --continuous

# Specific region
python scripts/collect_flights.py --continuous --region usa
```

**Running in background:**
```bash
nohup python scripts/collect_flights.py --continuous > collector.log 2>&1 &
```

**Using cron (recommended):**
```bash
*/5 * * * * cd /path/to/flight_data_llm && .venv/bin/python scripts/collect_flights.py
```

### Historical Queries

Once data is collected:
- "Show the historical track for aircraft a1b2c3"
- "What was UAL123's flight path yesterday?"
- "Show historical traffic patterns over Europe in the last 24 hours"
- "Get flight statistics for the past week"

## Project Structure

```
flight_data_llm/
├── src/
│   ├── agent.py            # LangChain agent setup
│   ├── flight_service.py   # Flight data service
│   ├── historical_service.py # Historical query service
│   ├── opensky_client.py   # OpenSky API client
│   ├── tools.py            # LangChain tools
│   └── db/
│       ├── database.py     # SQLAlchemy setup
│       ├── models.py       # ORM models
│       └── repository.py   # Data access layer
├── scripts/
│   └── collect_flights.py  # Data collector
├── main.py                 # CLI entry point
├── demo.py                 # Demo script
└── requirements.txt
```

## Database Schema

**flight_snapshots** - Aircraft position snapshots
- `id`, `snapshot_time`, `icao24`, `callsign`, `origin_country`
- `latitude`, `longitude`, `altitude`, `geo_altitude`
- `velocity`, `heading`, `vertical_rate`
- `on_ground`, `squawk`, `spi`, `position_source`

**collection_runs** - Collection monitoring
- `id`, `started_at`, `completed_at`, `flights_collected`
- `region`, `status`, `error_message`

## API Rate Limits

OpenSky Network anonymous limits:
- 10 seconds between requests
- ~400 requests/day

For higher limits, register at [OpenSky Network](https://opensky-network.org/).

## License

MIT
