import time
import logging
from datetime import datetime
from typing import Any

import requests
from fastapi import FastAPI

logger = logging.getLogger(__name__)
app = FastAPI(title="Monitoring Service", version="1.0.0")

SERVICES = {
    "catalog": "http://catalog-service:8001",
    "orders": "http://order-service:8002",
    "payments": "http://payment-service:8003",
    "notifications": "http://notification-service:8004",
    "gateway": "http://gateway:8000",
    "analytics": "http://analytics-service:8010",
}


def check_service_health(name: str, base_url: str) -> dict[str, Any]:
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        response.raise_for_status()
        return {"service": name, "status": "healthy", "latency_ms": response.elapsed.total_seconds() * 1000}
    except requests.RequestException as e:
        return {"service": name, "status": "unhealthy", "error": str(e)}


def get_order_stats() -> dict[str, Any]:
    try:
        response = requests.get(f"{SERVICES['analytics']}/metrics/orders", timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logger.error("Failed to fetch order stats: %s", e)
        return {}


def get_revenue_snapshot() -> dict[str, Any]:
    try:
        response = requests.get(f"{SERVICES['analytics']}/reports/revenue", params={"days": 7}, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logger.error("Failed to fetch revenue: %s", e)
        return {}


def get_product_catalog_summary() -> dict[str, Any]:
    try:
        response = requests.get(f"{SERVICES['catalog']}/products", params={"page_size": 1}, timeout=10)
        response.raise_for_status()
        return {"total_products": response.json().get("total", 0)}
    except requests.RequestException as e:
        logger.error("Failed to fetch catalog summary: %s", e)
        return {}


def trigger_daily_report() -> dict[str, Any]:
    try:
        response = requests.post(f"{SERVICES['analytics']}/reports/daily", json={"date": datetime.now().isoformat()}, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logger.error("Failed to trigger daily report: %s", e)
        return {}


@app.get("/monitoring/health-check")
def full_health_check() -> dict[str, Any]:
    results = []
    for name, url in SERVICES.items():
        results.append(check_service_health(name, url))
    healthy = sum(1 for r in results if r["status"] == "healthy")
    return {"services": results, "healthy": healthy, "total": len(results)}


@app.get("/monitoring/dashboard")
def monitoring_dashboard() -> dict[str, Any]:
    return {
        "health": full_health_check(),
        "orders": get_order_stats(),
        "revenue": get_revenue_snapshot(),
        "catalog": get_product_catalog_summary(),
    }


@app.post("/monitoring/trigger-report")
def trigger_report() -> dict[str, Any]:
    return trigger_daily_report()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "monitoring"}
