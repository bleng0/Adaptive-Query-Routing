# Ledgerly Contract Summary

**Document ID:** CNT-LDG-2025 | **Effective Date:** 1 April 2025 | **Review Cycle:** Annual

This summary captures key technical, security, and data-handling terms from the master services agreement with Ledgerly.

## Scope and Data Processing
Ledgerly processes salaries, tax deductions, and employee personal data including Permanent Account Numbers (PAN) and bank account numbers for all full-time staff at Halcyon Widgetworks Pvt Ltd. Access to payroll records is restricted to authorized finance personnel via role-based access control.

## Infrastructure and Data Residency
Ledgerly's integration with Halcyon runs on CloudNest infrastructure. All payroll databases, audit logs, and encrypted backups are stored in the Mumbai region to satisfy Indian data residency expectations and minimize latency for the Bengaluru office.

## Security, Continuity, and Payroll Schedule
Ledgerly enforces AES-256 encryption at rest and TLS 1.3 encryption in transit, maintains an active SOC 2 Type II certification, and commits to a 24-hour breach notification SLA. Disaster recovery targets are a Recovery Point Objective (RPO) of 1 hour and a Recovery Time Objective (RTO) of 4 hours. The monthly payroll cutoff for attendance and reimbursement inputs is the 25th of each month.

## Support and Availability
Standard support covers business hours in IST, with a dedicated escalation queue during the last five working days of each month when payroll runs are finalized.
