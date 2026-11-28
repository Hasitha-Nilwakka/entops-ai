# NordicWorks Group — Commercial Sales & Pricing Playbook (FY2026)

**Document ID:** NW-DOC-002  
**Version:** 2026.1  
**Classification:** Confidential — Commercial  
**Allowed Roles:** `sales`, `management`  
**Owner:** VP of Commercial Operations (Gothenburg & Oslo)  
**Effective Date:** January 1, 2026  

> **CONFIDENTIALITY NOTICE:** This playbook contains commercial list prices, gross margin floors, volume discount ceilings, and customer-specific renewal terms. It is strictly restricted to authorized **Sales** and **Management** personnel. Do not disclose margin floors or approval thresholds to customers, external partners, or non-commercial departments.

---

## 1. 2026 Hardware List Price Catalog & Margin Floors

All quotes must be issued in **EUR** using the standard unit list prices below. No sales representative may quote below the **Minimum Gross Margin Floor** without written CFO approval (`deal-desk@nordicworks.example`).

| Product Name | Model SKU | Unit List Price (EUR) | Unit COGS (EUR) | Target Gross Margin | Min. Gross Margin Floor |Standard Lead Time |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **NordDrive X400 (Marine)** | `SKU-ND-X400-M` | **42,000 EUR** | 23,100 EUR | 45.0% | **34.0%** | 6 weeks |
| **NordDrive X400 (Offshore Wind)** | `SKU-ND-X400-W` | **46,500 EUR** | 25,110 EUR | 46.0% | **35.0%** | 8 weeks |
| **ArcticPump S2 (Standard 18 bar)** | `SKU-AP-S2-STD` | **18,500 EUR** | 10,545 EUR | 43.0% | **32.0%** | 4 weeks |
| **ArcticPump S2 (High-Pressure 24 bar)** | `SKU-AP-S2-HD` | **22,800 EUR** | 12,540 EUR | 45.0% | **34.0%** | 5 weeks |
| **NordSense Gateway G1 (LTE-M/IoT)** | `SKU-NS-G1-LTE` | **3,400 EUR** | 1,700 EUR | 50.0% | **38.0%** | 2 weeks |

### 1.1 Mandatory Accessory & Commissioning Packages
- **Factory Acceptance Test (FAT) Witnessing (`SKU-SVC-FAT-01`):** **4,500 EUR** flat fee per order batch at `SE-GOT-01` (waived automatically on orders exceeding 250,000 EUR net).
- **On-Site Offshore Commissioning (`SKU-SVC-COMM-OFF`):** **2,800 EUR per day** per field engineer (minimum 3 days, excluding helicopter/vessel transit billed at cost).
- **Cold-Climate Spare Seal Kit (`SKU-SPR-HG2-KIT`):** **1,950 EUR** per kit (includes two `HeatGuard-II` silicon-carbide seal assemblies for `ArcticPump S2`).

---

## 2. Volume Discount Tiers & Approval Matrix (`NW-COM-DSC-26`)

Discounts are calculated against hardware list price before support SLA and shipping fees. Cumulative order value applies to single purchase orders or committed 12-month framework agreements.

| Discount Tier | Order Value Band (Net Hardware) | Max Hardware Discount | Approval Authority Required | Deal Desk SLA |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1 — Standard** | Up to **75,000 EUR** | **Up to 8%** | Account Executive (Self-Approved) | Instant in CRM |
| **Tier 2 — Growth** | **75,001 – 250,000 EUR** | **Up to 14%** | Regional Sales Manager | Within 4 business hours |
| **Tier 3 — Enterprise** | **250,001 – 600,000 EUR** | **Up to 20%** | VP of Commercial Operations | Within 24 business hours |
| **Tier 4 — Strategic Board** | Above **600,000 EUR** | **Up to 26% (Hard Cap)** | CEO + CFO Joint Sign-Off (`exec@nordicworks.example`) | Within 48 business hours |

### 2.1 Promotional & Bundle Rules
1. **Telemetry Attachment Incentive (`PROMO-NORDSENSE-26`):** When a customer purchases **4 or more** `NordDrive X400` or `ArcticPump S2` units on a single order, the Account Executive may apply a **50% discount** on one `NordSense Gateway G1` (`SKU-NS-G1-LTE`, reduced from 3,400 EUR to **1,700 EUR**) without counting against the hardware discount cap.
2. **Multi-Year Prepaid SLA Rebate:** Customers paying 36 months of `ArcticGold` or `ArcticPlatinum 24/7` upfront receive an automatic **10% rebate** on the SLA fee portion.
3. **Prohibited Discounting:** Field commissioning rates (`SKU-SVC-COMM-OFF`) and expedited air-freight surcharges may **never** be discounted without VP of Commercial Operations sign-off.

---

## 3. Enterprise Support SLA Pricing & Penalty Terms

Every hardware quote must explicitly specify a support tier. Annual SLA fees are priced as a percentage of the **undiscounted (gross) hardware list value** or the minimum annual floor, whichever is higher:

| Support Tier | Billing Code | Annual Fee (% of Gross Hardware List) | Minimum Annual Floor | Liquidated Damages / SLA Credit Cap |
| :--- | :--- | :--- | :--- | :--- |
| **Standard Care** | `SLA-STD-01` | **Included (0%)** during warranty; **6%/yr** post-warranty | 3,000 EUR/yr | No service credits applicable |
| **ArcticGold** | `SLA-GOLD-02` | **11% per year** | **12,500 EUR/yr** | Up to **15%** of quarterly SLA fee for missed 2h response |
| **ArcticPlatinum 24/7** | `SLA-PLAT-03` | **18% per year** | **28,000 EUR/yr** | Up to **30%** of quarterly SLA fee for missed 30m response |

### 3.1 SLA Credit & Penalty Clauses
- **Service Credit Trigger:** If NordicWorks misses the Severity 1 response target (`2 hours` for `ArcticGold`; `30 minutes` for `ArcticPlatinum 24/7`) twice within a calendar quarter, the customer is entitled to a **5% service credit** per additional breach against their next quarterly SLA invoice, capped at the limits in the table above.
- **Liability Ceiling:** Total aggregate contractual liability in any master supply agreement (`MSA`) must not exceed **100% of total fees paid by the customer in the preceding 12 months**. Any customer legal redline requesting uncapped consequential damages must be escalated immediately to General Counsel and Management.

---

## 4. Renewal Pricing Policy & Key Account Playbook

### 4.1 Standard Renewal Uplift Rules (`NW-COM-REN-08`)
- **Annual Indexation Cap:** Multi-year enterprise agreements include a standard annual CPI uplift of **3.5% per year** on recurring SLA and telemetry subscriptions.
- **Legacy Renewal Protection:** Existing Nordic accounts renewing before **60 days prior to contract expiration** ("Early Lock-In") qualify to cap their annual renewal increase at **1.5%** instead of 3.5%.
- **At-Risk / Competitive Displacement Concession:** If an existing customer presents a competing written bid from *VestasDrive* or *ScandiFlow Hydraulics*, the Regional Sales Manager may authorize a **one-time 12% renewal credit** or a free upgrade from `Standard Care` to `ArcticGold` for 12 months.

### 4.2 Active Nordic Strategic Accounts (2026 Reference Table)

Sales representatives must observe the negotiated commercial terms below when preparing quotes or logging CRM notes for active NordicWorks accounts:

| Account Code | Customer Name | Region | Tier | Assigned Rep | Negotiated Discount Ceiling | Active SLA Tier | Renewal Date & Key Commercial Terms |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ACC-SE-101** | **BalticGrid AB** | Sweden | Strategic | Astrid Lindqvist (`astrid@nordicworks.example`) | **18%** | `ArcticPlatinum 24/7` | **Oct 31, 2026** — 14× `SKU-ND-X400-W` deployed; Net-45 payment terms; eligible for 1.5% early renewal cap. |
| **ACC-NO-102** | **Oslo Marine Systems** | Norway | Enterprise | Astrid Lindqvist (`astrid@nordicworks.example`) | **15%** | `ArcticGold` | **Aug 15, 2026** — 8× `SKU-ND-X400-M` + 4× `SKU-NS-G1-LTE`; evaluating upgrade to `ArcticPlatinum 24/7` for Q3 vessel retrofit. |
| **ACC-FI-103** | **Helsinki Timber Tech** | Finland | Growth | Unassigned / Regional Pool | **10%** | `Standard Care` | **Dec 01, 2026** — 6× `SKU-AP-S2-STD`; Net-30 payment terms; experiencing delayed shipment on recent pump order. |
| **ACC-DK-104** | **Copenhagen Wind Energy** | Denmark | Strategic | Unassigned / Regional Pool | **20%** | `ArcticPlatinum 24/7` | **Nov 15, 2026** — 20× `SKU-ND-X400-W` + 10× `SKU-AP-S2-HD`; Net-60 grandfathered payment terms; requires FAT witnessing at Gothenburg HQ. |

---

## 5. Payment Terms, Credit Limits & Quote Hygiene

1. **Standard Payment Terms:** **Net-30 days** from invoice date.
   - **Net-45 days:** Permitted for `Enterprise` and `Strategic` accounts with annual spend above 150,000 EUR.
   - **Net-60 days:** Strictly prohibited for new contracts; only grandfathered for **Copenhagen Wind Energy (`ACC-DK-104`)**.
2. **Deposit Requirement:** First-time customers or orders exceeding **300,000 EUR** require a **25% upfront deposit** upon purchase order (`PO`) acceptance before assembly slot allocation at `SE-GOT-01`.
3. **Quote Validity:** All commercial proposals expire **30 calendar days** from issue date due to stainless steel (`316L`) and power-semiconductor commodity fluctuations.
4. **CRM Note Hygiene:** Every discount concession above Tier 1 (8%), renewal negotiation update, or delivery delay commitment must be recorded as a timestamped **CRM Note** on the customer account within **24 hours** of client communication.
