"""
tests/load_test/locustfile.py
Locust Load Testing Suite for Best Buy Catalog Comparison Agent.
Simulates 16 to 32 concurrent online shoppers evaluating consumer electronics.
"""
import random

from locust import HttpUser, between, task

COMPARISON_QUERIES = [
    {"query": "Compare Apple iPad Pro 11-inch M4 with Samsung Galaxy Tab S9"},
    {"query": "MacBook Pro 14 M3 Pro vs Dell XPS 14"},
    {"query": "iPhone 16 Pro vs Samsung Galaxy S24 Ultra"},
    {"query": "Sony WH-1000XM5 vs Bose QuietComfort Ultra"},
    {"query": "LG 65 C4 OLED TV vs Samsung 65 S90D OLED"},
    {"query": "Asus ROG Swift 32 4K OLED vs Alienware AW3225QF"},
    {"query": "Apple Watch Ultra 2 vs Garmin Epix Pro Gen 2"},
    {"query": "Sony A7 IV vs Canon EOS R6 Mark II"},
    {"product_a": "Apple iPad Pro 11-inch", "product_b": "Samsung Galaxy Tab S9"},
    {"product_a": "Apple MacBook Pro 14-inch", "product_b": "Dell XPS 14"}
]

SUGGESTION_TERMS = ["iPad", "MacBook", "Galaxy", "Sony", "Dell", "OLED", "Watch", "Camera"]

class ShopperUser(HttpUser):
    wait_time = between(0.5, 2.0)

    @task(5)
    def compare_products_turn(self):
        """Execute head-to-head product comparison query."""
        payload = random.choice(COMPARISON_QUERIES)
        headers = {"Content-Type": "application/json"}
        with self.client.post("/api/versus/compare", json=payload, headers=headers, catch_response=True) as response:
            if response.status_code == 200:
                data = response.json()
                if "citations" in data or "response_markdown" in data:
                    response.success()
                else:
                    response.failure(f"Unexpected response structure: {data}")
            else:
                response.failure(f"Failed with status code {response.status_code}")

    @task(3)
    def autocomplete_typeahead(self):
        """Execute typeahead search suggestion."""
        term = random.choice(SUGGESTION_TERMS)
        with self.client.get(f"/api/suggestions?q={term}", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Suggestion failed: {response.status_code}")

    @task(1)
    def telemetry_poll(self):
        """Poll telemetry endpoint."""
        self.client.get("/api/telemetry?limit=20")

    @task(1)
    def health_check(self):
        """Poll service health check."""
        self.client.get("/healthz")
