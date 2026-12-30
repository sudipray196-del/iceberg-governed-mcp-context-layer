# ADR-001: Governed MCP Context & Semantic Layer over Apache Iceberg

* **Status:** Proposed (Proof-of-Work Reference Architecture)
* **Target Domain:** Multi-Tenant Financial Data & AI Platform
* **Author:** Sudip Ray

## 1. Context & Problem Statement
Exposing small-business financial lakehouses directly to LLM agents via generic text-to-SQL tools introduces three systemic risks:
1. **Cross-Tenant Data Leakage:** Prompt injection or malformed SQL predicates can bypass application-level filters.
2. **Financial Hallucinations:** LLMs invent inconsistent aggregation logic for regulated terms (e.g., *Net Cash Flow*, *Overdue Receivables*).
3. **Uncontrolled PII Exposure:** Sensitive identifiers (e.g., ABN/NZBN tax IDs, bank account numbers) leak into LLM context windows and third-party model logs.

## 2. Architectural Decision
We implement a **Three-Layer Governed Agent Context Architecture** decoupled from proprietary compute engines:
1. **Open Storage Core (Apache Iceberg):** Stores multi-tenant ledger tables with ACID snapshot isolation, partition pruning (`tenant_id`), and non-breaking schema evolution.
2. **Zero-Trust MCP Enforcement Gateway:** Intercepts every agent tool call, resolves caller identity claims (`tenant_id`, `role`), pushes row-level predicates directly into the Iceberg scan plan, and prunes PII columns *before* data enters memory.
3. **Declarative Semantic Metrics Layer (YAML + DuckDB/Trino):** Prohibits arbitrary SQL generation by agents. Agents invoke version-controlled semantic metrics (`query_governed_metric`) validated in CI/CD via Governance-as-Code checks.

## 3. Key Trade-Offs Evaluated

| Decision Area | Chosen Approach | Alternative Considered | Trade-Off & Rationale |
| :--- | :--- | :--- | :--- |
| **Query Flexibility** | Constrained YAML Semantic Metrics | Free-form Text-to-SQL | Sacrifices ad-hoc query flexibility in exchange for **100% deterministic financial definitions** and zero SQL-injection surface. |
| **RBAC Enforcement** | Catalog/Scan-Level Predicate Pushdown | Post-Query Python Filtering | Requires tight IdP token integration in the MCP server, but prevents sensitive bytes from ever being materialized in memory. |
| **Auditability** | Iceberg `snapshot_id` + SHA-256 Digest | Standard Application Logs | Adds ~2ms serialization overhead per tool call, enabling point-in-time reproducibility for financial audits. |

## 4. Scalability & Production Path
* **Local to Distributed:** Replaces SQLite catalog and local DuckDB execution with REST Catalog (Polaris / Unity Catalog / Glue) and distributed Trino/Spark clusters without changing MCP tool contracts.
* **FinOps & SLO Controls:** Iceberg partition stats enable pre-execution byte-scan estimation to reject runaway agent queries before cluster dispatch.
