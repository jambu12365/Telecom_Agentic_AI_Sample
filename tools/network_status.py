"""Network status tool: checks for outages in a region."""

NETWORK = {
    "Chennai": {"status": "OPERATIONAL", "details": "All services normal"},
    "Mumbai": {"status": "DEGRADED", "details": "Fiber cut near Andheri, ETA 3 hrs"},
    "Delhi": {"status": "OPERATIONAL", "details": "All services normal"},
}


def check_network_status(region: str) -> dict:
    info = NETWORK.get(region.title())
    if not info:
        return {"error": f"No data for region {region}"}
    return {"region": region.title(), **info}