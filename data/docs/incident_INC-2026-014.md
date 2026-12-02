# Incident Report: INC-2026-014

**Document ID:** INC-2026-014 | **Incident Date:** 12 August 2026 | **Severity:** Sev-1

This post-incident report documents the service disruption affecting payroll operations in August 2026.

## Timeline and Impact
On 12 August 2026, an outage at Halcyon's cloud hosting provider lasted 4 hours and delayed the monthly payroll run by one day. All employee salary disbursements for 142 staff were completed on 13 August 2026 once core database connectivity was restored, with zero data loss.

## Root Cause and SLA Credit
The root cause was a primary database cluster failover stall triggered by a storage controller fault in Mumbai AZ-1. Because monthly availability dropped below the 99.9% commitment, Halcyon claimed a 10% service credit on the monthly hosting invoice.

## Incident Command and Follow-Up
The designated incident commander for this event was the IT Security Lead, who coordinated status updates with Finance and initiated the post-mortem review with the provider. Three follow-up action items were assigned: quarterly automated failover drills, an automated payroll retry queue, and a warm read-replica in the Hyderabad disaster recovery zone.
