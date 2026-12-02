# RouteLens — Complete Question Catalog

A complete reference of **55+ questions** you can ask **RouteLens** against the *Halcyon Widgetworks Pvt Ltd* corpus (`data/docs/*.md`), grouped by expected routing behavior.

---

## 1. Single-Document Fact Questions (`HYBRID` — Fast, No Graph)

These questions are answered directly from a single document. In **Auto** mode, RouteLens normally answers them via **Hybrid Search (BM25 + ChromaDB)** without invoking GraphRAG.

| # | Question | Expected Route | Expected Answer | Source Doc |
|---|---|---|---|---|
| 1 | How many days of annual leave do employees get? | `HYBRID` | 24 days | `policy_leave.md` |
| 2 | What is CloudNest's uptime SLA? | `HYBRID` | 99.9% | `cloudnest_sla.md` |
| 3 | Within how many days must expense claims be submitted? | `HYBRID` | 30 days | `policy_expense.md` |
| 4 | When does the Ledgerly contract renew? | `HYBRID` | 31 March 2027 | `vendor_register.md` |
| 5 | What is the resignation notice period? | `HYBRID` | 60 days | `policy_leave.md` |
| 6 | How many days of annual leave can be carried forward? | `HYBRID` | 10 days | `policy_leave.md` |
| 7 | In which region is Ledgerly data stored? | `HYBRID` | Mumbai | `ledgerly_contract_summary.md` |
| 8 | What is the service credit per 0.1% below CloudNest's SLA? | `HYBRID` | 10% | `cloudnest_sla.md` |
| 9 | How many quotes are needed for purchases above ₹2,00,000? | `HYBRID` | 3 | `policy_procurement.md` |
| 10 | How long did the 12 August 2026 outage last? | `HYBRID` | 4 hours | `incident_INC-2026-014.md` |
| 11 | Above what amount do expense claims require Head of Finance approval? | `HYBRID` | ₹50,000 | `policy_expense.md` |
| 12 | What category is SwiftCab in the vendor register? | `HYBRID` | Corporate travel booking | `vendor_register.md` |
| 13 | Who is the CTO of Halcyon Widgetworks? | `HYBRID` | Anita Desai | `org_chart.md` |
| 14 | What personal data does Ledgerly process? | `HYBRID` | PAN, bank account numbers | `ledgerly_contract_summary.md` |
| 15 | What is the policy code for the Corporate Travel Policy? | `HYBRID` | POL-TRV-04 | `policy_travel.md` |
| 16 | How many full-time employees work at Halcyon Widgetworks, and what is the hybrid schedule? | `HYBRID` | 142 employees; 3 days/week in-office | `org_chart.md` |
| 17 | What is CloudNest's Severity-1 initial response time and secondary DR zone? | `HYBRID` | 15 minutes; Hyderabad | `cloudnest_sla.md` |
| 18 | When is CloudNest's scheduled maintenance window? | `HYBRID` | Sundays 02:00–04:00 IST | `cloudnest_sla.md` |
| 19 | What encryption standard and RPO does Ledgerly use? | `HYBRID` | AES-256 at rest, TLS 1.3 in transit; RPO 1 hour | `ledgerly_contract_summary.md` |
| 20 | What is the monthly payroll cutoff date for Ledgerly? | `HYBRID` | 25th of each month | `ledgerly_contract_summary.md` |
| 21 | What is the daily domestic and international meal cap? | `HYBRID` | ₹1,500 domestic / ₹4,500 international | `policy_expense.md` |
| 22 | Within how many business days are approved expense reimbursements paid out? | `HYBRID` | 10 business days | `policy_expense.md` |
| 23 | What are Halcyon's standard corporate payment terms and vendor KYC timeline? | `HYBRID` | Net 30 days; 5 business days for KYC/GST | `policy_procurement.md` |
| 24 | What are the remediation SLAs for Critical, High, and Medium vendor security findings? | `HYBRID` | 7 days (Critical), 30 days (High), 90 days (Medium) | `policy_vendor_security.md` |
| 25 | How many weeks of maternity and paternity leave do employees get? | `HYBRID` | 26 weeks maternity, 4 weeks paternity | `policy_leave.md` |
| 26 | How many days of sick leave are provided, and when is a medical certificate required? | `HYBRID` | 12 days/year; >2 consecutive days | `policy_leave.md` |
| 27 | What are the hotel nightly rate caps for Tier-1 and other Indian cities? | `HYBRID` | ₹7,500 Tier-1 / ₹5,000 other cities | `policy_travel.md` |
| 28 | How far in advance must domestic flights be booked? | `HYBRID` | At least 7 days in advance (economy class) | `policy_travel.md` |
| 29 | What was the root cause and SLA credit claimed for INC-2026-014? | `HYBRID` | Primary DB failover stall in Mumbai AZ-1; 10% credit | `incident_INC-2026-014.md` |
| 30 | What are the annual contract values of Ledgerly, CloudNest, and SwiftCab? | `HYBRID` | ₹18L, ₹72L, ₹12L per year | `vendor_register.md` |

---

## 2. Multi-Document Reasoning Questions (`HYBRID → GRAPH` — Evidence Graph)

Policies refer to **roles**, the vendor register maps **vendors → roles**, and the org chart maps **roles → people**. These questions require connecting 2–4 documents via the knowledge graph.

| # | Question | Expected Route | Expected Answer | Hop Chain / Source Docs |
|---|---|---|---|---|
| 31 | Who, by name, performs the annual security review of the payroll software vendor? | `HYBRID → GRAPH` | Vikram Shah | `vendor_register` → `ledgerly_contract_summary` → `policy_vendor_security` → `org_chart` |
| 32 | Who, by name, owns the contract of the vendor whose outage delayed payroll in August 2026? | `HYBRID → GRAPH` | Anita Desai | `incident_INC-2026-014` → `vendor_register` → `org_chart` |
| 33 | Who must approve international travel for Vikram Shah? | `HYBRID → GRAPH` | Anita Desai | `org_chart` → `policy_travel` |
| 34 | Who, by name, signs off a purchase of ₹3,00,000? | `HYBRID → GRAPH` | Karthik Rao | `policy_procurement` → `org_chart` |
| 35 | If Ledgerly fails its security review, who by name must pause its renewal? | `HYBRID → GRAPH` | Rohan Kulkarni | `policy_vendor_security` → `vendor_register` → `org_chart` |
| 36 | Who, by name, approves an expense claim of ₹75,000? | `HYBRID → GRAPH` | Priya Nair | `policy_expense` → `org_chart` |
| 37 | Who, by name, is Halcyon's escalation contact for CloudNest outages? | `HYBRID → GRAPH` | Vikram Shah | `cloudnest_sla` → `org_chart` |
| 38 | Who, by name, was the incident commander for INC-2026-014? | `HYBRID → GRAPH` | Vikram Shah | `incident_INC-2026-014` → `org_chart` |
| 39 | Who, by name, owns the contract for the company's travel booking vendor? | `HYBRID → GRAPH` | Meera Joshi | `vendor_register` → `org_chart` |
| 40 | Who must approve international travel for Karthik Rao? | `HYBRID → GRAPH` | Meera Joshi | `org_chart` → `policy_travel` |
| 41 | Which vendor must all corporate travel be booked through? | `HYBRID → GRAPH` | SwiftCab | `policy_travel` → `vendor_register` |
| 42 | Who does the contract owner of Ledgerly report to, by name? | `HYBRID → GRAPH` | Priya Nair | `vendor_register` → `org_chart` |
| 43 | Who does the incident commander of INC-2026-014 report to, by name? | `HYBRID → GRAPH` | Anita Desai | `incident_INC-2026-014` → `org_chart` |
| 44 | If CloudNest fails its annual security review, who by name must pause its renewal? | `HYBRID → GRAPH` | Anita Desai | `policy_vendor_security` → `vendor_register` → `org_chart` |
| 45 | What is the name of the cloud hosting provider whose infrastructure runs Ledgerly's integration? | `HYBRID → GRAPH` | CloudNest | `ledgerly_contract_summary` → `vendor_register` |
| 46 | Who, by name, must co-sign an emergency or sole-source procurement waiver? | `HYBRID → GRAPH` | Priya Nair and Anita Desai | `policy_procurement` → `org_chart` |
| 47 | What is the annual contract value of the vendor whose outage caused INC-2026-014? | `HYBRID → GRAPH` | ₹72,00,000/yr | `incident_INC-2026-014` → `vendor_register` |
| 48 | Who, by name, must pause SwiftCab's renewal if it fails a security review? | `HYBRID → GRAPH` | Meera Joshi | `policy_vendor_security` → `vendor_register` → `org_chart` |
| 49 | Within how many days must Critical findings on Ledgerly be remediated, and who by name conducts the review? | `HYBRID → GRAPH` | 7 days; Vikram Shah | `policy_vendor_security` → `org_chart` |
| 50 | Which Tier-1 critical vendors require annual penetration testing, and who by name owns their contracts? | `HYBRID → GRAPH` | Ledgerly (Rohan Kulkarni) & CloudNest (Anita Desai) | `policy_vendor_security` → `vendor_register` → `org_chart` |

---

## 3. Out-of-Corpus / Safe Refusal Questions (`NOT_FOUND`)

These questions test that RouteLens refuses cleanly instead of hallucinating when the answer is not in the documents.

| # | Question | Expected Output |
|---|---|---|
| 51 | What is the Wi-Fi password for the Bengaluru office? | `I couldn't find this in the documents.` |
| 52 | What is the CEO's annual salary at Halcyon Widgetworks? | `I couldn't find this in the documents.` |
| 53 | Does Halcyon Widgetworks offer stock options or ESOPs? | `I couldn't find this in the documents.` |
| 54 | What is the phone number for SwiftCab customer support? | `I couldn't find this in the documents.` |
| 55 | Which bank does Halcyon Widgetworks use for corporate accounts? | `I couldn't find this in the documents.` |

---

## 4. Professor Presentation Tips

1. **Show a Single-Doc Question first** (e.g., #1 or #17) in **Auto** mode: point out the high confidence score, lime **Answered by hybrid** chip, empty graph pane (`No graph needed`), and low token count.
2. **Show a Multi-Doc Question next** (e.g., #38 or #43) in **Auto** mode: point out the confidence breakdown, violet **Escalated at retrieval** chip, and the Cytoscape evidence graph connecting the incident, role, and person.
3. **Prove why routing matters (A/B test):** Switch the top-bar mode to **Hybrid only** and re-run #38 — Hybrid alone misses *Vikram Shah* because the incident report only mentions *"IT Security Lead"*.
4. **Show the Eval tab:** Click **Eval** in the top bar to display the 4-route comparison (`vector`, `graph`, `auto`, `oracle`) and the threshold sweep chart.
