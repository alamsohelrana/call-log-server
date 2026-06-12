# AndroidCallLogSync — Remote Endpoint

A minimal Alpine-based Docker container that receives call log syncs from the
[AndroidCallLogSync](https://github.com/MarkoBL/AndroidCallLogSync) app and
stores them in a SQLite database.

## Quick Start

```bash
# Build & run with docker-compose
docker-compose up -d

# Or plain docker
docker build -t calllogsync .
docker run -d -p 5000:5000 -v calllog-data:/data --name calllogsync calllogsync
```

Point the Android app to `http://<your-server-ip>:5000/calls`.

## API Endpoints

| Method | Path       | Description                          |
|--------|------------|--------------------------------------|
| POST   | /calls     | Receive call log from the Android app |
| GET    | /calls     | List stored calls (optional `?token=`, `?limit=`, `?offset=`) |
| GET    | /devices   | List known devices                   |
| GET    | /health    | Health check                         |

## Request Format (sent by the app)

**Headers**
- `Device-Name`   — device display name
- `Device-Token`  — unique device identifier
- `Device-Number` — phone number (optional)
- `Test-Run`      — present only during endpoint testing

**Body** — JSON array:
```json
[
  { "ID": 1, "NUMBER": "004912345", "TYPE": 1, "DATE": 1642421186000, "DURATION": 10 }
]
```

## Database

SQLite is stored at `/data/calllogs.db` inside the container.
The `/data` path is declared as a Docker volume — mount it to persist across restarts.

```bash
# Inspect the database directly
docker exec -it calllogsync sqlite3 /data/calllogs.db ".tables"
docker exec -it calllogsync sqlite3 /data/calllogs.db "SELECT * FROM call_logs LIMIT 10;"
```
