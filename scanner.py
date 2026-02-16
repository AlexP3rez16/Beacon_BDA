import asyncio
import json
from datetime import datetime, timezone
from sqlalchemy import create_engine, text
from bleak import BleakScanner

DATABASE_URL = "postgresql+psycopg://prueba:123@localhost:5432/beacon_prueba"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

INSERT_SQL = text("""
insert into ble_raw_events (ts, beacon_addr, rssi, payload)
values (:ts, :addr, :rssi, cast(:payload as jsonb))
""")

def to_hex_dict(d: dict[int, bytes]) -> dict[str, str]:
    # manufacturer_data: {company_id: bytes}
    return {str(k): v.hex() for k, v in (d or {}).items()}

def to_hex_service_data(d: dict[str, bytes]) -> dict[str, str]:
    # service_data: {uuid: bytes}
    return {str(k): v.hex() for k, v in (d or {}).items()}

async def main():
    async def callback(device, adv):
        rssi = getattr(adv, "rssi", None)
        if rssi is None:
            rssi = getattr(device, "rssi", None)

        event = {
            "ts_utc": datetime.now(timezone.utc).isoformat(),
            "address": device.address,
            "name": getattr(device, "name", None),
            "rssi": rssi,
            "local_name": getattr(adv, "local_name", None),
            "tx_power": getattr(adv, "tx_power", None),
            "service_uuids": list(getattr(adv, "service_uuids", []) or []),
            "manufacturer_data": to_hex_dict(getattr(adv, "manufacturer_data", None)),
            "service_data": to_hex_service_data(getattr(adv, "service_data", None)),
            "platform_data": str(getattr(adv, "platform_data", None)) if getattr(adv, "platform_data", None) else None,
        }

        payload_json = json.dumps(event, ensure_ascii=False)

        with engine.begin() as conn:
            conn.execute(
                INSERT_SQL,
                {
                    "ts": datetime.now(timezone.utc),
                    "addr": device.address,
                    "rssi": rssi,
                    "payload": payload_json,
                },
            )

        print(payload_json)


    scanner = BleakScanner(callback)
    await scanner.start()
    print("Escaneando BLE... (Ctrl+C para salir)")
    try:
        while True:
            await asyncio.sleep(1)
    finally:
        await scanner.stop()

if __name__ == "__main__":
    asyncio.run(main())
