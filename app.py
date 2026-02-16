from flask import Flask, request, jsonify
from sqlalchemy import create_engine, text

DATABASE_URL = "postgresql+psycopg://prueba:123@localhost:5432/beacon_prueba"
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

app = Flask(__name__)

@app.get("/events")
def events():
    limit = int(request.args.get("limit", 50))
    addr = request.args.get("addr")

    if addr:
        q = text("""
          select id, ts, beacon_addr, rssi, payload
          from ble_raw_events
          where beacon_addr = :addr
          order by ts desc
          limit :limit
        """)
        params = {"addr": addr, "limit": limit}
    else:
        q = text("""
          select id, ts, beacon_addr, rssi, payload
          from ble_raw_events
          order by ts desc
          limit :limit
        """)
        params = {"limit": limit}

    with engine.begin() as conn:
        rows = conn.execute(q, params).mappings().all()

    return jsonify([dict(r) for r in rows])

if __name__ == "__main__":
    app.run(debug=True, port=5000)
