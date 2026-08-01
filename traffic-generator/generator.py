import json
import os
import random
import time
import httpx

BASE = "http://api:8000"
rng = random.Random(20260731)
USERS = ["support@noclab.local", "engineer@noclab.local", "manager@noclab.local"]


def log(event, **fields):
    print(
        json.dumps({"service": "traffic-generator", "event": event, **fields}),
        flush=True,
    )


def main():
    enabled = os.getenv("TRAFFIC_GENERATOR_ENABLED", "true").lower() == "true"
    rpm = max(1, int(os.getenv("TRAFFIC_REQUESTS_PER_MINUTE", "30")))
    client = httpx.Client(timeout=8)
    while True:
        if not enabled:
            time.sleep(5)
            continue
        try:
            login = client.post(
                BASE + "/api/v1/auth/login",
                json={"email": rng.choice(USERS), "password": "training123"},
            ).json()
            token = login.get("access_token")
            headers = {
                "Authorization": f"Bearer {token}",
                "X-Request-ID": f"tg-{rng.randrange(1_000_000)}",
            }
            action = rng.randrange(7)
            if action < 3:
                response = client.get(
                    BASE + f"/api/v1/deliveries/{rng.randint(1, 10000)}",
                    headers=headers,
                )
            elif action == 3:
                response = client.get(
                    BASE + f"/api/v1/routes/{rng.randint(1, 600)}", headers=headers
                )
            elif action == 4:
                response = client.get(
                    BASE + "/api/v1/analytics/summary", headers=headers
                )
            elif action == 5:
                response = client.post(
                    BASE + f"/api/v1/deliveries/{rng.randint(1, 10000)}/complete",
                    headers=headers,
                    json={
                        "latitude": 35.1,
                        "longitude": -96.1,
                        "photo_url": "https://training.invalid/proof.jpg",
                        "signature_name": "Synthetic Recipient",
                    },
                )
            else:
                response = client.get(
                    BASE + "/api/v1/deliveries/999999", headers=headers
                )
            log(
                "request",
                status_code=response.status_code,
                request_id=response.headers.get("X-Request-ID"),
            )
        except Exception as exc:
            log("generator_error", error=str(exc)[:120])
        time.sleep(60 / rpm * rng.uniform(0.7, 1.3))


if __name__ == "__main__":
    main()
