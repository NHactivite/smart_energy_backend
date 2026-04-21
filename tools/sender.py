import time
import random
import requests

API = "http://127.0.0.1:8000/ingest"
ROOM = 1
INTERVAL = 10 # seconds

base_energy = {1: 250, 2: 350, 3: 420}

presence = 0
co2_val = 450

def gen_payload(room: int):
    global presence, co2_val

    # toggle presence sometimes
    if random.random() < 0.02:
        presence = 1 - presence

    pir = 1 if (presence and random.random() < 0.75) else 0
    if (not presence) and random.random() < 0.05:
        pir = 1

    # co2 rises/falls with presence
    prev = co2_val
    if presence:
        co2_val += 5 + random.random() * 10
    else:
        co2_val -= 3 + random.random() * 7
    co2_val = max(400, min(1600, co2_val))
    co2_slope = round(co2_val - prev, 2)

    # noise depends on presence
    noise = round((0.35 + random.random() * 0.55), 2) if presence else round((0.05 + random.random() * 0.20), 2)

    spike = random.choice([0, 0, 0, 150, 250, 300])
    energy_w = base_energy[room] + (random.random() * 50 - 25) + spike

    return {
        "room": room,
        "device_id": f"room{room}-sim",
        "energy_w": round(energy_w, 2),
        "temp_c": round(22 + random.random() * 18, 2),
        "co2_ppm": int(co2_val),
        "noise": noise,
        "extra": {
            "simulated": True,
            "pir": pir,
            "presence_label": presence,
            "co2_slope": co2_slope
        }
    }

def main():
    print(f"🚀 Sending to {API} (CTRL+C to stop)")
    while True:
        payload = gen_payload(ROOM)
        try:
            r = requests.post(API, json=payload, timeout=5)
            if r.status_code == 403:
                print(f"[ROOM {ROOM}] ❌ BLOCKED -> stopping")
                break
            out = r.json()
            print(f"[ROOM {ROOM}] {payload['energy_w']}W | {out.get('status')}")
        except Exception as e:
            print("ERROR:", e)

        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()