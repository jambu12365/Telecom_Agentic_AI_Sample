"""Digital hub tools: a single place to fetch customer information."""

CUSTOMERS = {
    "C001": {
        "name": "Jambugeswari Veerakumar", "phone": "+919876543210", "plan": "Unlimited 5G 599",
        "region": "Chennai", "data_limit_gb": 100, "data_used_gb": 92,
        "bill_amount": 599.0, "bill_due_date": "2026-12-20", "bill_status": "UNPAID",
    },
    "C002": {
        "name": "Ashok Kumar", "phone": "+919812345678", "plan": "Postpaid 399",
        "region": "Mumbai", "data_limit_gb": 50, "data_used_gb": 12,
        "bill_amount": 399.0, "bill_due_date": "2026-12-25", "bill_status": "PAID",
    },
    "C003": {
        "name": "Manish Gupta", "phone": "+919700011122", "plan": "Prepaid 299",
        "region": "Delhi", "data_limit_gb": 60, "data_used_gb": 58,
        "bill_amount": 299.0, "bill_due_date": "2026-12-15", "bill_status": "UNPAID",
    },
}


def get_customer_profile(customer_id: str) -> dict:
    c = CUSTOMERS.get(customer_id.upper())
    if not c:
        return {"error": f"Customer {customer_id} not found"}
    return {"customer_id": customer_id.upper(), "name": c["name"],
            "phone": c["phone"], "plan": c["plan"], "region": c["region"]}


def get_usage_summary(customer_id: str) -> dict:
    c = CUSTOMERS.get(customer_id.upper())
    if not c:
        return {"error": f"Customer {customer_id} not found"}
    pct = round(c["data_used_gb"] / c["data_limit_gb"] * 100, 1)
    return {"data_used_gb": c["data_used_gb"], "data_limit_gb": c["data_limit_gb"],
            "usage_percent": pct, "near_limit": pct >= 80}


def get_bill_summary(customer_id: str) -> dict:
    c = CUSTOMERS.get(customer_id.upper())
    if not c:
        return {"error": f"Customer {customer_id} not found"}
    return {"amount": c["bill_amount"], "due_date": c["bill_due_date"],
            "status": c["bill_status"]}