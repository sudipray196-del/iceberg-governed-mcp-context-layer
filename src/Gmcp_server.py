import os
import json
import hashlib
from datetime import datetime, timezone
import yaml
import duckdb
from pyiceberg.catalog.sql import SqlCatalog
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Governed-Iceberg-Context-Layer")

WAREHOUSE_PATH = os.path.abspath("./warehouse")
METRICS_PATH = os.path.abspath("./metrics/financial_metrics.yaml")

AUTHORIZED_SESSIONS = {
    "token_alice_au": {"user_id": "u_alice", "tenant_id": "org_au_101", "role": "ADVISOR"},
    "token_bob_nz": {"user_id": "u_bob", "tenant_id": "org_nz_202", "role": "OWNER"},
}

def load_metrics():
    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["metrics"]

def get_iceberg_table():
    catalog = SqlCatalog(
        "xero_demo_catalog",
        **{
            "uri": f"sqlite:///{WAREHOUSE_PATH}/iceberg_catalog.db",
            "warehouse": f"file://{WAREHOUSE_PATH}",
        },
    )
    return catalog.load_table("ledger.transactions")

@mcp.tool()
def query_governed_metric(session_token: str, metric_name: str, fiscal_quarter: str = "FY26-Q3") -> str:
    """
    Executes a standardized financial metric against Apache Iceberg with strict tenant RBAC,
    automatic PII column projection pruning, and lineage citation generation.
    """
    claims = AUTHORIZED_SESSIONS.get(session_token)
    if not claims:
        return json.dumps({"error": "UNAUTHORIZED: Invalid or expired session token."})

    metrics = load_metrics()
    if metric_name not in metrics:
        return json.dumps({"error": f"GOVERNANCE_BLOCK: Metric '{metric_name}' is not certified."})

    metric_def = metrics[metric_name]
    tenant_id = claims["tenant_id"]

    table = get_iceberg_table()
    snapshot_id = table.current_snapshot().snapshot_id
    safe_columns = ("tenant_id", "invoice_id", "entry_type", "status", "amount", "currency", "fiscal_quarter")

    arrow_slice = table.scan(
        row_filter=f"tenant_id == '{tenant_id}' and fiscal_quarter == '{fiscal_quarter}'",
        selected_fields=safe_columns,
    ).to_arrow()

    con = duckdb.connect()
    con.register("tenant_ledger", arrow_slice)
    sql = f"SELECT currency, {metric_def['sql_expression']} AS metric_value FROM tenant_ledger GROUP BY currency"
    rows = con.execute(sql).fetchall()

    audit_payload = f"{claims['user_id']}|{tenant_id}|{metric_name}|{snapshot_id}|{datetime.now(timezone.utc).isoformat()}"
    audit_digest = hashlib.sha256(audit_payload.encode()).hexdigest()[:16]

    return json.dumps({
        "metric": metric_name,
        "tenant_id": tenant_id,
        "fiscal_quarter": fiscal_quarter,
        "results": [{"currency": r[0], "value": r[1]} for r in rows],
        "governance_metadata": {
            "iceberg_table": "ledger.transactions",
            "iceberg_snapshot_id": snapshot_id,
            "pii_columns_pruned": ["customer_tax_id"],
            "audit_digest": audit_digest,
        },
    }, indent=2)

if __name__ == "__main__":
    mcp.run()
