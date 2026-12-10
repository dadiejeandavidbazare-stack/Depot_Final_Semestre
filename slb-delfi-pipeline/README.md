# Well Telemetry Dashboard — Volve well data pipeline

Personal project inspired by DELFI, not affiliated with SLB.
Data: Volve (Equinor, public dataset). The data file is not included in this repository.

![Dashboard: key figures](image.png)
![Oil output and water cut over time](image-1.png)
![Pressure and temperature gauges](image-2.png)
![Storage panel and field map](image-3.png)

## What the code does

1. **Cleaning** (`src/transformer.py`): drops rows whose downhole pressure, oil volume or water volume is negative or missing, converts dates and sorts them per well.
2. **Water cut**: `water / (oil + water)`, in %.
3. **Storage** (`main.py`): writes the cleaned data as an Apache Parquet file (Snappy) to MinIO, an S3-compatible object store run with Docker Compose.
4. **Dashboard** (`app.py`, Streamlit and Plotly): well selection, mean downhole pressure and temperature, water cut, total oil production in Sm³ (the unit of the Volve dataset), charts, gauges, field location and the measured Parquet/CSV size gain. If MinIO is unreachable, a CSV or Parquet file can be imported and goes through the same cleaning.

## Run it

Put the Volve production export at `data/raw_well_data.csv` (`;` separator, decimal comma), then copy `.env.example` to `.env`.

```bash
cd slb-delfi-pipeline
docker-compose up -d              # MinIO (console: http://localhost:9001)
pip install -r requirements.txt
python main.py                    # cleaning, water cut, Parquet upload
streamlit run app.py              # http://localhost:8501
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest tests
```

## Repository structure

```
config/settings.py    MinIO endpoint, credentials from the environment, data folder
src/transformer.py    file reading, cleaning, water cut, dates
main.py               pipeline: CSV -> cleaned Parquet -> MinIO
app.py                Streamlit dashboard
tests/                import tests
docker-compose.yml    local MinIO
```
