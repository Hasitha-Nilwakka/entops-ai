# NordicWorks Group — Engineering & Support Incident Runbook (`NordOS` & Field Hardware)

**Document ID:** NW-DOC-004  
**Version:** 2026.3  
**Classification:** Confidential — Engineering & Technical Support  
**Allowed Roles:** `engineering`, `support`, `management`  
**Owner:** VP of Hardware & Embedded Engineering (`SE-GOT-01` & `FI-HEL-03`)  
**Effective Date:** January 1, 2026  

> **OPERATIONAL NOTICE:** This runbook contains production firmware rollback commands, fault code diagnostics (`ERR-402`, `ERR-519`, `ERR-608`, `ERR-711`), and hardware safety bypass thresholds. Authorized for **Engineering**, **Support**, and **Management** roles only.

---

## 1. Fault Code Reference & Triage Matrix

When a customer telemetry alert arrives via **NordSense Gateway G1 (`SKU-NS-G1-LTE`)** or the 24/7 Support Desk (`#4200`), use the table below to classify severity and initiate immediate containment.

| Fault Code | Affected Hardware | Subsystem | Fault Description | Default Severity | Immediate Automated Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`ERR-402`** | **NordDrive X400** (`SKU-ND-X400-M/W`) | DC Bus & IGBT Inverter | **DC Bus Over-Voltage Spike (>820V DC)** or Regenerative Braking Chopper Desync | **Severity 1 (Critical)** | Trips main contactor within 4 ms; locks rotor brake; enters `SAFE-HALT`. |
| **`ERR-519`** | **NordDrive X400** (`SKU-ND-X400-M/W`) | `NordOS v4.3.2` CANopen / Modbus Watchdog | **Telemetry Heartbeat Timeout (>1,500 ms)** caused by ring-buffer memory leak in `NordOS v4.3.2` | **Severity 2 (Degraded)** | Drops remote SCADA control; falls back to local constant-RPM governor mode. |
| **`ERR-608`** | **ArcticPump S2** (`SKU-AP-S2-STD/HD`) | `HeatGuard-II` Seal Heater | **Sub-Zero Seal Heater Open-Circuit** or Primary RTD Sensor Drift below **-28°C** | **Severity 2 (Degraded)** | Switches automatically to Secondary Seal Heater Channel B; caps flow at **850 L/min**. |
| **`ERR-711`** | **ArcticPump S2** (`SKU-AP-S2-STD/HD`) | Hydraulic Manifold | **Cavitation / Suction Pressure Collapse (<1.4 bar)** for >10 consecutive seconds | **Severity 1 (Critical)** | Emergency pump shutdown to prevent silicon-carbide impeller shattering. |
| **`ERR-804`** | **NordSense Gateway G1** (`SKU-NS-G1-LTE`) | LTE-M Modem / TLS Cert | **MQTT Broker Handshake Failure (`TLS-EXPIRED-CA2`)** on cellular backhaul | **Severity 3 (Minor)** | Spools telemetry to local 72h NVMe ring buffer (`/var/nvme/spool`). |

---

## 2. Standard Operating Procedure: `ERR-402` (NordDrive X400 DC Bus Over-Voltage)

### 2.1 Root Cause & Field Symptoms
`ERR-402` occurs when rapid deceleration of an offshore wind yaw motor or marine thruster feeds regenerative energy back into the `NordDrive X400` DC bus faster than the braking resistor bank can dissipate it, pushing DC link voltage above the **820V DC hardware trip threshold** (nominal bus voltage is **690V AC / 930V DC peak transient**).

Common triggers:
1. Open-circuit or glazed external braking resistor bank (`R-BRK-400`, nominal resistance **1.8 Ohms ±5%**).
2. Regression bug in **`NordOS v4.3.2`** where PWM chopper duty cycle saturates at 65% during sub-zero operation below **-20°C** (tracked under engineering bug **`NW-BUG-2026-114`**).

### 2.2 Step-by-Step Diagnostic & Recovery Procedure
1. **Verify Lockout / Tagout (`LOTO`) if On-Site:** Before opening any `NordDrive X400` cabinet, follow `NW-SAFE-09`—engage physical breaker padlock, wait **5 minutes** for DC bus bleed resistors to discharge below **12V DC**, and confirm with a multimeter across terminals `DC+` and `DC-`.
2. **Pull Remote Telemetry Snapshot (Tier-1/Tier-2 Support):**
   Connect via the customer's `NordSense Gateway G1` SSH bastion:
   ```bash
   nordctl --host <gateway-ip> --unit <drive-id> diag dump --fault ERR-402 --last 300s
   ```
3. **Check Braking Resistor Impedance & Chopper Telemetry:**
   - Look at `chopper_duty_pct` and `bus_voltage_vdc` in the diagnostic JSON output.
   - If `bus_voltage_vdc > 820` while `chopper_duty_pct <= 65.5` and `firmware_version == "4.3.2"`, the unit is hitting **`NW-BUG-2026-114`** and requires an immediate **firmware rollback to `NordOS v4.2.9-LTS`** (see Section 3).
   - If `chopper_duty_pct == 100.0` and `ib_chopper_amps < 2.0`, the external braking resistor (`R-BRK-400`) has failed open-circuit. Dispatch field service with replacement part **`PRT-ND-BRK400-R2`** from the Copenhagen warehouse (`DK-CPH-04`).

---

## 3. NordDrive X400 Firmware Rollback Procedure (`NordOS v4.3.2` -> `v4.2.9-LTS`)

> **WARNING:** Never execute a firmware rollback while the drive motor shaft is rotating (`rpm > 0`). Ensure the unit is in **`SAFE-HALT`** or **`MAINTENANCE-BYPASS`** mode before running `nordfw`.

### 3.1 Dual-Bank Partition Architecture
The `NordDrive X400` controller board (`PCB-ND400-CTRL-REV-C`) uses redundant A/B flash partitions:
- **Bank A (`/dev/mtdblock2`):** Active production firmware slot.
- **Bank B (`/dev/mtdblock3`):** Fallback factory/LTS firmware slot (preloaded with **`NordOS v4.2.9-LTS`**, SHA-256 checksum: `8f4e2b91c0d3a715e6b4f129d80a33c19e72b5410a6d8c3e11f904b27c6a105d`).

### 3.2 Rollback Execution Steps (Addresses `ERR-402` & `ERR-519`)

1. **Place the Drive in Maintenance Lock:**
   ```bash
   nordctl --unit <drive-id> state set MAINTENANCE-LOCK --reason "Rollback NW-BUG-2026-114"
   ```
   Verify output reads `rotor_rpm: 0.0` and `contactor_state: OPEN`.

2. **Verify Fallback Partition Integrity on Bank B:**
   ```bash
   nordfw --unit <drive-id> verify --slot B --expected-sha256 8f4e2b91c0d3a715e6b4f129d80a33c19e72b5410a6d8c3e11f904b27c6a105d
   ```
   *(If Bank B does not contain `v4.2.9-LTS`, first stage the signed image from the Gothenburg artifact mirror: `nordfw push --slot B /opt/nordos/releases/nordos-4.2.9-lts-signed.fw`.)*

3. **Switch Active Boot Vector to Bank B & Reboot Controller:**
   ```bash
   nordfw --unit <drive-id> activate --slot B --reboot-controller
   ```
   The embedded controller reboots in **18–22 seconds**. Notice that the 120-second hardware watchdog stays armed; if Bank B fails to post `HEALTHY` within 45 seconds, the bootloader halts in fail-safe mode.

4. **Post-Rollback Validation Checklist:**
   - Run `nordctl --unit <drive-id> status` and confirm:
     - `firmware_version: "4.2.9-LTS"`
     - `active_slot: "B"`
     - `canopen_watchdog_ms: < 25` (confirms `ERR-519` memory leak is cleared)
     - `chopper_self_test: "PASS"` (confirms 100% PWM chopper range restored for `ERR-402`)
   - Clear latched fault registers and return unit to operational standby:
     ```bash
     nordctl --unit <drive-id> fault clear --code ALL --auth-ticket <INC-ID>
     nordctl --unit <drive-id> state set READY
     ```

---

## 4. ArcticPump S2 Diagnostics (`ERR-608` & `ERR-711`)

### 4.1 `ERR-608` — `HeatGuard-II` Sub-Zero Seal Heater Fault
- **Symptom:** Triggered during cold starts below **-28°C** when Primary Seal Heater Channel A draws `< 0.4A` (normal draw is **3.8A at 24V DC**) or RTD sensor `RTD-SEAL-A` diverges by more than **6.0°C** from `RTD-SEAL-B`.
- **Action:**
  1. Confirm the controller automatically switched to **Channel B (`HEATER_CH_B: ACTIVE`)**. The pump can safely operate on Channel B for up to **14 days** at the derated flow cap (**850 L/min**).
  2. Schedule a planned maintenance window with the customer to replace the seal assembly using **Cold-Climate Spare Seal Kit (`SKU-SPR-HG2-KIT`)**.
  3. Do **not** override the 850 L/min flow cap while running on a single heater channel below -25°C, or ice crystal abrasion will score the silicon-carbide seal face within 6 hours.

### 4.2 `ERR-711` — Hydraulic Cavitation / Suction Collapse
- **Symptom:** Inlet transducer `PT-IN-01` drops below **1.4 bar** for >10 seconds.
- **Action:**
  1. Inspect intake strainer basket (`STR-AP-200`) for frazil ice blockage or pulp-mill fiber fouling.
  2. Bleed trapped air from the top manifold bleed valve (`VLV-BLD-02`) before clearing `ERR-711`.
  3. Note: Remote reset of `ERR-711` is hardware-blocked after **2 consecutive trips within 60 minutes** to prevent catastrophic impeller damage; a local technician must physically press the manifold reset button after strainer inspection.

---

## 5. Incident Escalation Matrix & On-Call Contacts (`NW-ENG-ESC-05`)

All customer-impacting incidents must follow strict time-bound escalation according to the customer's active SLA tier (`Standard Care`, `ArcticGold`, or `ArcticPlatinum 24/7`):

| Escalation Level | Owner / Team | Trigger Threshold | Contact Channel & PagerDuty |
| :--- | :--- | :--- | :--- |
| **L1 — Triage** | 24/7 Customer Support Desk (Søren Lindholm / Shift Roster) | Immediate upon ticket or MQTT alert (`0 min`) | Ext. `#4200` / `support@nordicworks.example` |
| **L2 — Field & Systems** | Support Engineering Specialist (`DK-CPH-04` / `NO-OSL-02`) | Unresolved after **15 min** (Sev 1) or **2 hours** (Sev 2) | PagerDuty service `nw-support-tier2` / Ext. `#4250` |
| **L3 — Embedded & Hardware R&D** | Principal/Senior Firmware Engineering (Freja Lindström, `SE-GOT-01`) | Firmware rollback failure, `ERR-402` repeat trip, or custom patch needed (**30 min** Sev 1) | PagerDuty service `nw-eng-core-oncall` / Ext. `#1440` |
| **L4 — Executive Incident Commander** | VP of Engineering & Operations / Management (`ingrid@nordicworks.example`) | Any `ArcticPlatinum 24/7` outage exceeding **60 minutes** or safety/LOTO event | PagerDuty `nw-exec-sev1` / Ext. `#1010` |

### 5.1 Active Customer Fleet Advisory Notes (Q1–Q4 2026)
- **BalticGrid AB (`ACC-SE-101`):** Runs 14× `SKU-ND-X400-W` units at the Bothnian Offshore Wind Array. Units `#01` through `#10` are already patched to `NordOS v4.2.9-LTS`; units `#11`–`#14` are scheduled for maintenance window rollback on Thursday 02:00 CET.
- **Helsinki Timber Tech (`ACC-FI-103`):** Operates 6× `SKU-AP-S2-STD` units. Logged recurring `ERR-608` warning on Pump Unit `#03` last week; replacement `SKU-SPR-HG2-KIT` seal kit is staged for next service visit.
