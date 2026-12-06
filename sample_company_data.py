from typing import Dict, List

from core import ingest_content
from database import list_documents

COMPANY_DEMO_RECORDS: List[Dict[str, str]] = [
    {
        "doc_id": "demo_checkout_postmortem",
        "filename": "INC-204_checkout_db_postmortem.md",
        "title": "INC-204: Checkout Service Peak Latency & Connection Exhaustion Postmortem",
        "source_type": "Incident Report",
        "project": "Checkout-Service",
        "department": "Engineering",
        "author": "Arjun Patel",
        "doc_date": "2026-04-14",
        "access_level": "Public",
        "text": """INCIDENT REPORT INC-204 - CHECKOUT SERVICE DATABASE OUTAGE
Date: 2026-04-14
Owner: Arjun Patel
Systems: PostgreSQL, PgBouncer, Redis

Summary:
During the Q2 flash sale, Checkout-Service experienced p99 latency spikes above 4.8 seconds and database connection exhaustion on PostgreSQL.

Root Cause:
Investigation of EXPLAIN ANALYZE query plans revealed unindexed filter columns on orders(customer_id, created_at) combined with microservices opening direct connections without connection pooling.

Decision: Add composite index on orders(customer_id, created_at) and route all PostgreSQL traffic through PgBouncer transaction pooling with max_connections=100.
Reasoning: Pooled connections eliminated handshake overhead and reduced database CPU from 94% to 28% under 3x load.
Supporting Evidence: EXPLAIN ANALYZE showed sequential scans on 14M order rows and 480 idle client backends on PostgreSQL.
Alternatives Considered: Vertical scaling to db.r6g.4xlarge was evaluated and rejected due to higher cost without fixing connection churn.
Expected Outcome: Keep p99 checkout latency under 250ms and database CPU below 35% during flash sales.
Recommendation: Any team experiencing slow PostgreSQL queries during peak traffic must inspect query execution plans for missing indexes and enforce PgBouncer pooling before scaling instance size.""",
    },
    {
        "doc_id": "demo_migration_may",
        "filename": "RFC-019_core_db_migration_q2.txt",
        "title": "RFC-019: Core Platform PostgreSQL 16 Migration Review (Q2)",
        "source_type": "Meeting Transcript",
        "project": "Core-Platform-Migration",
        "department": "Engineering",
        "author": "Priya Sharma",
        "doc_date": "2026-05-12",
        "access_level": "Public",
        "text": """CORE PLATFORM ARCHITECTURE MEETING TRANSCRIPT
Date: 2026-05-12
Owner: Priya Sharma
Participants: Priya Sharma, Maya Lin, Arjun Patel
Systems: PostgreSQL, Kubernetes, Terraform

Discussion:
The platform team reviewed readiness for upgrading the primary cluster from PostgreSQL 14 to PostgreSQL 16.
Load testing showed replication lag during bulk ledger writes, and the automated rollback script had not been verified in staging.

Decision: Postpone the PostgreSQL 16 production database migration until load testing and rollback verification pass.
Reasoning: Zero-downtime guarantees for enterprise billing require a tested sub-5-minute rollback path before any production cutover.
Action Item: Priya Sharma to author a canary cutover and rollback risk report for Q3 review.""",
    },
    {
        "doc_id": "demo_vendor_tls_feb",
        "filename": "vendor_webhook_onboarding_2026.txt",
        "title": "Partner Webhook Integration Guide & Legacy API v1 Support",
        "source_type": "Email Thread",
        "project": "Partner-Gateway",
        "department": "Product",
        "author": "Maya Lin",
        "doc_date": "2026-02-10",
        "access_level": "Public",
        "text": """EMAIL THREAD: PARTNER WEBHOOK INTEGRATION & API SUPPORT
Date: 2026-02-10
Owner: Maya Lin
Systems: API Gateway, REST API, TLS 1.2

Summary:
Enterprise retail partners asked whether legacy webhook endpoints and older TLS handshakes remain supported during onboarding.

Decision: TLS 1.2 is supported as acceptable default for partner webhooks and Legacy API v1 remains active until further notice.
Reasoning: Three Tier-1 retail partners have legacy Java middleware that has not yet upgraded to TLS 1.3 or API v2.""",
    },
    {
        "doc_id": "demo_migration_sept_update",
        "filename": "RFC-031_core_db_migration_q3_update.md",
        "title": "RFC-031: Core Platform PostgreSQL 16 Migration Approved (Q3 Follow-Up)",
        "source_type": "Architecture RFC",
        "project": "Core-Platform-Migration",
        "department": "Engineering",
        "author": "Priya Sharma",
        "doc_date": "2026-09-18",
        "access_level": "Public",
        "text": """RFC-031 FOLLOW-UP UPDATE: CORE PLATFORM POSTGRESQL 16 MIGRATION
Date: 2026-09-18
Owner: Priya Sharma
Systems: PostgreSQL, PgBouncer, Kubernetes, Terraform

Context:
This RFC updates and supersedes the Q2 postponement (RFC-019). Staging soak tests completed at 4x traffic with 0% packet loss and a verified 90-second DNS/replica rollback.

Decision: Approved proceeding with the PostgreSQL 16 migration using blue-green read-replica canary cutover.
Reasoning: Read-replica canary routing decouples schema verification from live checkout traffic and satisfies the sub-5-minute rollback requirement.""",
    },
    {
        "doc_id": "demo_security_tls_oct",
        "filename": "SEC-2026-09_soc2_zerotrust_mandate.md",
        "title": "SEC-2026-09: SOC2 Zero-Trust Transport & API v1 Sunset Policy",
        "source_type": "Policy Doc",
        "project": "SOC2-Compliance",
        "department": "Security",
        "author": "Elena Rostova",
        "doc_date": "2026-10-05",
        "access_level": "Public",
        "text": """SECURITY & COMPLIANCE MANDATE SEC-2026-09
Date: 2026-10-05
Owner: Elena Rostova
Systems: API Gateway, TLS 1.3, OAuth2, SOC2

Policy:
To pass the Q4 SOC2 Type II external audit, all external and internal service endpoints must enforce modern transport cryptography and retire unauthenticated legacy schemas.

Decision: TLS 1.3 is mandatory only across all API Gateway and webhook endpoints, and Legacy API v1 is deprecated for immediate removal.
Reasoning: External auditors flagged TLS 1.2 cipher suites and unversioned API v1 tokens as high-severity compliance risks.""",
    },
    {
        "doc_id": "demo_kafka_internal",
        "filename": "ENG-ONLY_kafka_consumer_rebalance.md",
        "title": "ENG-312: Kafka Consumer Lag & Partition Rebalance Deep-Dive",
        "source_type": "Incident Report",
        "project": "Telemetry-Pipeline",
        "department": "Engineering",
        "author": "Arjun Patel",
        "doc_date": "2026-10-22",
        "access_level": "Engineering",
        "text": """INTERNAL ENGINEERING POSTMORTEM ENG-312
Date: 2026-10-22
Owner: Arjun Patel
Systems: Kafka, Kubernetes, Redis

Summary:
Telemetry-Pipeline experienced a 40-minute consumer lag spike after Kubernetes autoscaling triggered rapid pod churn.

Decision: Switch Kafka consumers to CooperativeStickyAssignor and increase session.timeout.ms to 45000 while capping max.poll.interval.ms.
Reasoning: Eager rebalancing paused all partitions during rolling deploys, causing duplicate downstream alerts.""",
    },
    {
        "doc_id": "demo_security_audit_restricted",
        "filename": "SEC-CONFIDENTIAL_vendor_risk_findings.txt",
        "title": "SEC-CONFIDENTIAL: Q4 Vendor Risk & Key Rotation Audit",
        "source_type": "Policy Doc",
        "project": "SOC2-Compliance",
        "department": "Security",
        "author": "Elena Rostova",
        "doc_date": "2026-11-10",
        "access_level": "Security",
        "text": """CONFIDENTIAL SECURITY AUDIT MEMO
Date: 2026-11-10
Owner: Elena Rostova
Systems: SOC2, OAuth2, Snowflake, S3

Findings:
Two third-party analytics connectors still use static 90-day OAuth2 client secrets instead of short-lived mTLS certificates.
Decision: Mandate 24-hour automated key rotation via AWS KMS and revoke static vendor tokens before December 20, 2026.
Reasoning: Reduces blast radius of compromised partner credentials under SOC2 CC6.1 controls.""",
    },
    {
        "doc_id": "demo_billing_current_issue",
        "filename": "SLACK_billing_engine_latency_thread.txt",
        "title": "Slack Escalation: Billing-Engine Invoice Generation Slowdown",
        "source_type": "Slack/Teams Log",
        "project": "Billing-Engine",
        "department": "Engineering",
        "author": "Priya Sharma",
        "doc_date": "2026-11-28",
        "access_level": "Public",
        "text": """SLACK ENGINEERING THREAD #inc-billing-perf
Date: 2026-11-28
Owner: Priya Sharma
Systems: PostgreSQL, FastAPI, Redis

Discussion:
@Priya Sharma: Billing-Engine invoice batch jobs are timing out during end-of-month peak usage. PostgreSQL CPU is spiking to 90% and direct connections are queuing.
We are considering upgrading the RDS instance size to db.r6g.4xlarge to buy headroom.
Action Item: Investigate query execution plans on invoice_items(account_id, billing_cycle) and check whether PgBouncer pooling is enabled.""",
    },
]


def seed_company_dataset(force: bool = False) -> Dict[str, int]:
    """Seeds realistic NexusCore Technologies records if DB is empty (or force=True)."""
    existing = list_documents(["*"])
    existing_ids = {d["doc_id"] for d in existing}
    if existing and not force:
        return {"seeded": 0, "skipped": len(existing)}

    seeded = 0
    for rec in COMPANY_DEMO_RECORDS:
        if not force and rec["doc_id"] in existing_ids:
            continue
        ingest_content(
            doc_id=rec["doc_id"],
            filename=rec["filename"],
            title=rec["title"],
            pages=[{"text": rec["text"], "page": 1}],
            source_type=rec["source_type"],
            project=rec["project"],
            department=rec["department"],
            author=rec["author"],
            doc_date=rec["doc_date"],
            access_level=rec["access_level"],
        )
        seeded += 1
    return {"seeded": seeded, "total": len(list_documents(["*"]))}
