# SF_IP_Tracker

Local Streamlit app for adding a `City` column to a CSV that contains an `IP address` column.

## Current status

The app can now:

- upload a CSV
- read the `IP address` column
- look up city values with MaxMind
- reuse results from a local SQLite cache
- download a new CSV with a `City` column

You still need to install dependencies and add MaxMind credentials before running it.

## Planned stack

- Python
- Streamlit
- pandas
- SQLite
- MaxMind GeoIP City web service

## Files

- `app.py`: Streamlit entry point
- `src/ip_tracker/config.py`: environment-based settings
- `src/ip_tracker/cache.py`: SQLite cache
- `src/ip_tracker/geolocation.py`: MaxMind client wrapper
- `src/ip_tracker/processor.py`: CSV processing and output naming

## Local setup

1. Create a virtual environment.
2. Install dependencies from `requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Add MaxMind credentials to `.env`.
5. Run `streamlit run app.py`.
