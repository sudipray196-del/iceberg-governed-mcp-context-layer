# Governed MCP Context & Semantic Layer over Apache Iceberg

Reference proof-of-work architecture demonstrating how enterprise Data & AI platforms expose multi-tenant small-business financial data to AI agents via **Model Context Protocol (MCP)** over an open **Apache Iceberg** lakehouse—without cross-tenant leakage, PII exposure, or financial hallucinations.

## Architecture Overview

```mermaid
flowchart LR
    Agent["AI Agent / Copilot Client"] -->|"MCP Tool Call + IdP Token"| Gateway["Zero-Trust MCP Gateway\n(src/mcp_server.py)"]
    Gateway -->|"1. Validate Metric Contract"| Metrics["YAML Semantic Layer\n(metrics/financial_metrics.yaml)"]
    Gateway -->|"2. Push Down tenant_id & Prune PII"| Iceberg["Apache Iceberg Catalog\n(ledger.transactions)"]
    Iceberg -->|"Arrow Slice (No PII)"| DuckDB["Deterministic Compute\n(DuckDB / Trino)"]
    DuckDB -->|"Aggregated Result + Snapshot Lineage"| Agent
```


## Key Capabilities
- **Zero-Trust Tenant Isolation:** Resolves caller `tenant_id` from identity claims and pushes row predicates directly into the Iceberg scan plan.
- **Automatic PII Column Pruning:** Strips sensitive identifiers (`customer_tax_id`) via Iceberg column projection before bytes enter memory.
- **Hallucination-Free Semantic Metrics:** Prohibits raw text-to-SQL; agents only invoke version-controlled YAML financial metrics (`net_cash_flow`, `overdue_receivables`).
- **Cryptographic Audit Lineage:** Returns the exact Iceberg `snapshot_id` and a SHA-256 audit digest with every tool response.
- **Governance-as-Code CI:** Automated GitHub Actions checks enforce `require_tenant_id: true` and `pii_exposed: false` on every PR.

## Architectural Rationale
See [ADR-001: Governed MCP Context & Semantic Layer over Apache Iceberg](docs/ADR-001-governed-mcp-iceberg-context.md).

