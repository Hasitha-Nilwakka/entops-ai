# NordicWorks Group — Compensation, Bonus & Executive Severance Policy (FY2026)

**Document ID:** NW-DOC-003  
**Version:** 2026.1  
**Classification:** Restricted — Human Resources & Executive Management Only  
**Allowed Roles:** `hr`, `management`  
**Owner:** Chief People Officer (Gothenburg HQ)  
**Effective Date:** January 1, 2026  

> **RESTRICTED ACCESS WARNING:** This document contains strictly restricted salary bands, bonus multiplier formulas, on-call hazard rates, and executive severance terms. Access is limited to verified **HR** (`hr`) and **Management** (`management`) personnel. Unauthorized disclosure to Sales, Engineering, or Support staff is a serious breach of NordicWorks data governance (`NW-HR-COMP-2026`).

---

## 1. Nordic Grading Structure & Annual Base Salary Bands (`NW-HR-BND-26`)

All full-time roles across Sweden (`SE-GOT-01`), Norway (`NO-OSL-02`), Finland (`FI-HEL-03`), and Denmark (`DK-CPH-04`) map to seven standardized job grades (`L1`–`L7`). All figures below represent **annual gross base salary in EUR** (prior to employer social contributions and variable bonus).

| Job Grade | Title / Level Benchmark | Band Minimum (EUR) | Band Midpoint (EUR) | Band Maximum (EUR) | Target Annual Bonus (% of Base) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **L1** | Junior Technician / Associate Support Specialist | **44,000 EUR** | **49,500 EUR** | **55,000 EUR** | **5%** |
| **L2** | Support Engineer / Field Technician / Junior Developer | **54,000 EUR** | **61,000 EUR** | **68,000 EUR** | **8%** |
| **L3** | Mid-Level Hardware/Firmware Engineer / Account Executive | **66,000 EUR** | **75,000 EUR** | **84,000 EUR** | **12%** *(or Sales OTE Plan)* |
| **L4** | Senior Engineer / Senior Account Executive / HR Partner | **82,000 EUR** | **93,000 EUR** | **104,000 EUR** | **15%** *(or Sales OTE Plan)* |
| **L5** | Staff / Principal Engineer / Regional Department Manager | **102,000 EUR** | **115,000 EUR** | **128,000 EUR** | **20%** |
| **L6** | Director / VP of Engineering, Sales, or Operations | **130,000 EUR** | **148,000 EUR** | **166,000 EUR** | **30%** |
| **L7** | C-Suite Executive (CEO, CFO, CTO, CPO) | **175,000 EUR** | **205,000 EUR** | **235,000 EUR** | **45%** |

### 1.1 Regional Cost-of-Living Multipliers (`COL-MOD`)
The table above reflects the **Gothenburg & Helsinki baseline (`1.00x`)**. For contracts domiciled in higher-cost Nordic hubs, HR applies a localized band multiplier:
- **Gothenburg (`SE-GOT-01`) & Helsinki (`FI-HEL-03`):** **`1.00x`** baseline.
- **Oslo (`NO-OSL-02`):** **`1.08x`** (+8% band adjustment).
- **Copenhagen (`DK-CPH-04`):** **`1.06x`** (+6% band adjustment).

### 1.2 Offer Placement & Compa-Ratio Rules
- **New Hire Placement Cap:** Standard external offers must be positioned between **0.90 and 1.05 Compa-Ratio** (90% to 105% of Band Midpoint).
- **Above-Midpoint Approval:** Any offer exceeding **1.05 Compa-Ratio** requires joint written sign-off from the **Chief People Officer** and the relevant **L6/L7 Department Head**.
- **Sign-On Bonuses:** Permitted only for `L4` and above up to a maximum of **12,000 EUR**, subject to a **100% clawback** if the employee voluntarily resigns within 12 months of start date.

---

## 2. Annual Performance Bonus & Sales Commission Formulas

### 2.1 Corporate & Engineering Annual Bonus Formula (`NW-HR-BON-01`)
For non-commissioned staff (`Engineering`, `Support`, `HR`, `Management`), the annual cash bonus is paid in **March** following the fiscal year audit using the multiplicative formula:

$$\text{Annual Bonus Payout} = \text{Base Salary} \times \text{Target Bonus \%} \times \text{Company EBITDA Factor} \times \text{Individual Performance Multiplier}$$

- **Company EBITDA Factor (`C_f`):**
  - Below 85% of annual EBITDA target: **`0.0x`** (Corporate bonus gate fails; zero payout for `L5`–`L7`, discretionary 0.5x floor pool for `L1`–`L4`).
  - At 100% of annual EBITDA target (**18.5M EUR** for FY2026): **`1.0x`**.
  - At or above 120% of annual EBITDA target (**22.2M EUR**): **`1.35x`** (hard ceiling).
- **Individual Performance Multiplier (`I_f`):**
  - *Rating 1 (Below Expectations):* **`0.0x`** (ineligible for bonus or merit increase).
  - *Rating 2 (Developing):* **`0.60x`**.
  - *Rating 3 (Meets Expectations — Core Calibration):* **`1.00x`**.
  - *Rating 4 (Exceeds Expectations):* **`1.25x`**.
  - *Rating 5 (Distinguished Impact — capped at top 10% of org):* **`1.50x`**.

### 2.2 Commercial Sales Commission & Accelerator Plan (`NW-HR-COM-02`)
Account Executives (`L3` and `L4` in `Sales`) operate on a **70/30 Base-to-Variable On-Target Earnings (OTE)** split instead of the corporate bonus plan:
- **Standard Annual Quota (`L3` AE):** **1,200,000 EUR** in net recognized hardware + SLA bookings.
- **Standard Annual Quota (`L4` Senior AE):** **1,800,000 EUR** in net recognized bookings.
- **Base Commission Rate (0%–100% of Quota):** **3.2%** of net order value (or **4.0%** if gross margin on the deal exceeds 44%).
- **Over-Quota Accelerator (100.1%–140% of Quota):** **5.5%** of net order value on incremental bookings above 100% quota.
- **Super-Accelerator (Above 140% of Quota):** **7.0%** of net order value.
- **Margin Floor Penalty:** If a CFO-approved exception deal closes below the product's **Minimum Gross Margin Floor** (e.g., below 34% on `SKU-ND-X400-M`), the commission rate on that transaction is cut by **50%** (to **1.6%**).

---

## 3. On-Call, Overtime & Offshore Hazard Allowances

To compensate `Engineering` and `Support` staff (`L1`–`L4`) for 24/7 `ArcticPlatinum` coverage and offshore commissioning:

1. **Primary 24/7 On-Call Standby Stipend (`ALLOW-ONCALL-P`):**
   - Weekday night shift (18:00–07:30 CET): **75 EUR flat per night**.
   - Weekend or National Public Holiday (24h window): **190 EUR flat per day**.
   - Active incident call-out response (Severity 1/2): Billed at **1.75x hourly base rate** in minimum 1-hour increments.
2. **Offshore & Sub-Arctic Field Hazard Premium (`ALLOW-HAZ-OFF`):**
   - Engineers deployed to offshore wind platforms or marine vessels receive an additional **240 EUR per day hazard allowance** on top of base salary and the standard 65 EUR travel per diem.

---

## 4. Annual Merit Review & Promotion Cycle

- **Annual Merit Cycle Date:** Effective **April 1** each year.
- **FY2026 Merit Budget Pool:** **4.2%** of total department base payroll.
- **Promotion Increase Guidelines:**
  - Promotion across grades (`L2 -> L3`, `L3 -> L4`, etc.) requires a minimum **8.0% base salary increase** OR adjustment to at least **0.92 Compa-Ratio** of the new grade, whichever is greater.
  - Out-of-cycle promotions are limited to once per year in **October** and cannot exceed **5% of department headcount**.

---

## 5. Executive Severance, Notice Periods & Change-of-Control Policy (`NW-HR-SEV-99`)

### 5.1 Standard Employee Notice Periods (`L1`–`L5`)
Follows statutory Nordic labor law and collective agreements:
- Less than 2 years of service: **1 month** mutual notice.
- 2 to 5 years of service: **3 months** employer notice / **2 months** employee notice.
- Over 5 years of service: **6 months** employer notice / **3 months** employee notice.

### 5.2 Executive Severance Terms (`L6` Directors/VPs & `L7` C-Suite)
In the event of termination by NordicWorks without cause (excluding gross misconduct or breach of fiduciary duty):
- **`L6` (Directors & VPs):**
  - **6 months contractual notice period** on full base pay, PLUS a lump-sum severance payment equal to **6 months of base salary** (**12 months total cash protection**).
  - Pro-rata target bonus payout for completed quarters in the fiscal year, plus **12 months non-solicitation covenant** covering NordicWorks strategic accounts (`BalticGrid AB`, `Oslo Marine Systems`, `Copenhagen Wind Energy`).
- **`L7` (C-Suite Executives — CEO, CFO, CTO, CPO):**
  - **6 months contractual notice period**, PLUS a lump-sum severance payment equal to **12 months of base salary** (**18 months total cash protection**).
  - Full (100%) target annual bonus for the active fiscal year and **18 months non-compete** across direct Nordic industrial drive competitors (*VestasDrive*, *ScandiFlow Hydraulics*).

### 5.3 Double-Trigger Change-of-Control Clause (`COC-2026`)
If NordicWorks Group undergoes a change of control (>50% voting equity acquisition) OR acquires a strategic target where executive duties are materially diminished within **18 months** of closing:
- All unvested Long-Term Incentive Plan (`LTIP-2024/2026`) phantom equity units for `L6` and `L7` leaders undergo **100% accelerated vesting** ("Double-Trigger Acceleration").
- The retention pool allocated for key `L5` Principal Engineers during M&A integration is fixed at **35,000 EUR per designated key technical holder**, payable 50% at closing and 50% at 12 months post-close.
