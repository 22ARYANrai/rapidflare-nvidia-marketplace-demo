# Demo queries: NVIDIA Marketplace product assistant

Every expected answer below was worked out from `catalog.xlsx` (`products` + `specs_long`). Use it as the answer key
when you test the agent. Page numbers are 1-based. "desc." means the value comes from the datasheet's
description paragraph on page 1.

## Candidates (8, in the voice of real users)

| # | Who's asking | Question | Type |
|---|---|---|---|
| 1 | Distributor | "A customer is sizing the power supply for a Jetson Orin NX 16GB. What's its power range?" | Spec lookup ✅ |
| 2 | Internal sales | "Customer runs AGX Orin 64GB and asks about moving to Jetson AGX Thor T5000. Give me a side-by-side." | Compare ✅ |
| 3 | Distributor | "I need a fanless box for an outdoor cabinet: −20 °C to +60 °C, at least 2 PoE ports for cameras, not end-of-life. What fits?" | Filter ✅ |
| 4 | Website, robotics | "We're building a warehouse AMR. We want an off-the-shelf computer (no custom carrier board) on our 24 V battery, with CAN for the motor controllers and at least 2 cameras. What do you recommend?" | Recommend ✅ |
| 5 | Internal sales | "What's the warranty and current lead time for the Jetson AGX Orin 64GB?" | Not in catalog ✅ |
| 6 | Website | "Can I use the Jetson Orin Nano Super Developer Kit in an outdoor kiosk?" | Spec lookup: 0–35 °C rating |
| 7 | Internal sales | "Which products support functional safety?" | Filter on description text |
| 8 | Distributor | "The NRU-120S says 22 TOPS but the AGX Xavier module says 32. Which is right?" | System vs module mismatch |

The five picks (✅) cover one of each required type. Each one shows something a generic chatbot typically gets wrong:
Super vs base mode, mixed TOPS bases, "not stated" vs "no", EOL, and refusing to invent.

---

## Q1. Spec lookup (distributor)

**Ask:** "A customer is sizing the power supply for a Jetson Orin NX 16GB. What's its power range?"

**Expected answer**
- **Power envelope: 10–25 W in base mode, 10–40 W in Super mode.**
- For context, the matching performance figures are 100 TOPS (base, basis not stated) and 157 INT8 TOPS in
  Super mode (desc.).
- Sources: `NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf` p. 1 ("Power Envelope 10–25 W", "Power Envelope, Super mode
  10–40 W", "Max AI Performance (TOPS) 100 TOPS", "…Super mode (TOPS) 157 TOPS").
- Caveat: this is the *module* power envelope. The datasheet gives no figure for a complete system (carrier
  board + peripherals). Ask whether they'll run Super mode: if so, size for 40 W.

**Why it matters:** the description paragraph says only "10–40W". A bot that reads the intro quotes 40 W without
saying it's Super mode, and one that reads only the table says 25 W. The engineer needs both, labelled.

---

## Q2. Compare (internal sales)

**Ask:** "Customer runs AGX Orin 64GB and asks about moving to Jetson AGX Thor T5000. Give me a side-by-side."

**Expected answer**

| Spec | Jetson AGX Orin 64GB | Jetson AGX Thor T5000 |
|---|---|---|
| GPU architecture | Ampere | Blackwell |
| CUDA cores | 2,048 | 2,560 |
| Tensor cores | 64 | not stated |
| CPU cores | 12 | 14 |
| Memory | 64 GB LPDDR5 | 128 GB LPDDR5X |
| Memory bandwidth | 204.8 GB/s | 273 GB/s |
| AI performance | 275 TOPS, INT8 sparse (desc.) | 1,035 TOPS, basis not stated; 2,070 FP4 TFLOPS |
| FP32 | 5.3 TFLOPS | 8.064 TFLOPS |
| Power envelope | 15–60 W | 40–130 W |
| Module max TTP / junction | 80 °C / not stated | 80 °C / 115 °C |
| Form factor | 699-pin B2B (100x87mm) | not stated |
| Extra (desc.) | n/a | PCIe Gen5, 25GbE, dual NVDEC/NVENC, MIG-capable |
| Lifecycle | not stated | not stated |

- **Comparable gains:** 2× memory (128 vs 64 GB), ~1.33× memory bandwidth (273 vs 204.8 GB/s), ~1.52× FP32
  (8.064 vs 5.3 TFLOPS).
- **Not comparable:** the AI figures. 275 is INT8 sparse, while 1,035 TOPS has no stated basis and 2,070 is FP4.
  Do **not** say "~3.8× faster". Ask which precision the customer's models run in.
- **Trade-off:** Thor's minimum power envelope is 40 W, versus 15 W for Orin. That matters for battery or
  thermally constrained designs.
- **Drop-in replacement?** Not stated. Thor's datasheet has no form-factor row.
- Sources: `NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf` p. 1, `NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf` p. 1.

**Why it matters:** this is the question where a generic chatbot confidently gets the AI-performance comparison wrong.

---

## Q3. Filter by requirements (distributor)

**Ask:** "I need a fanless box for an outdoor cabinet: −20 °C to +60 °C, at least 2 PoE ports for cameras, not
end-of-life. What fits?"

**Criteria applied:** cooling = Fanless · `op_temp_min_c` ≤ −20 · `op_temp_max_c` ≥ 60 · `poe_ports` ≥ 2 ·
lifecycle ≠ EOL.

**Expected answer**
- ✅ **Vecow EAC-2100** is the only confirmed match:
  - Fanless
  - −20 to 65 °C ("Depends on power mode")
  - 4 Ethernet ports, 2 of them PoE (802.3at)
  - Lifecycle Active
  - All from `Vecow_EAC_2100_datasheet.pdf` p. 1.
- ❓ **Aetina AIB-MN33-S1** can't be confirmed:
  - It meets the temperature (−25 to 80 °C), PoE (2 ports, 802.3af) and lifecycle (Active) criteria.
  - But **cooling is not stated** in its datasheet (`Aetina_AIB_MN33_S1_datasheet.pdf` p. 1).
  - Confirm with Aetina before quoting it as fanless.
- ❌ Excluded:
  - **reComputer Industrial J2012**: 1 PoE port, and ⚠️ EOL (p. 2).
  - **NRU-120S**: ⚠️ EOL (p. 2). Its cooling is listed as "Fan/Fanless".
  - **Blox MX1010-1**: only 1 Ethernet port in total, PoE port count not stated, lifecycle not stated (p. 1).
- Not evaluated:
  - NVIDIA modules: no ambient operating range is stated, and they need a carrier board.
  - Jetson Orin Nano Super Developer Kit: rated 0–35 °C, so it fails anyway.
  - IGX Thor Developer Kit Mini: no operating range stated.
- Caveats:
  - Vecow's temperature range "Depends on power mode".
  - No IP rating is stated for Vecow. For an outdoor cabinet, confirm the enclosure provides the protection.

**Why it matters:** the agent shows which products it couldn't evaluate instead of dropping them silently (Aetina),
and it applies EOL status automatically.

---

## Q4. Recommendation (robotics customer on the website)

> **Test run note:** the agent ranked Vecow EAC-2100 first, because of its 9–50 V input headroom. Either ranking is
> acceptable if the 24 V limit and the camera-interface question are both stated. See
> [`agent_answers.md`](agent_answers.md).

**Ask:** "We're building a warehouse AMR. We want an off-the-shelf computer (no custom carrier board) on our 24 V
battery, with CAN for the motor controllers and at least 2 cameras. What do you recommend?"

**Expected answer**
- **Primary: Aetina AIB-MN33-S1.** It's the strongest stated compute among Active, ready-to-run systems.
  - Platform: Jetson Orin NX 8GB (p. 2).
  - 70 TOPS base / 117 TOPS Super mode, basis not stated (p. 2).
  - FP32 1.56 TFLOPS / 2.4 TFLOPS Super mode (p. 2).
  - 1 CAN port, 2 MIPI camera inputs, 12–24 V input, 78 W max power consumption, −25 to 80 °C (p. 1).
  - JetPack 6.2, Active (p. 1).
  - Shock 10 G (IEC 60068-2-27), vibration 1 Grms (IEC 60068-2-64) (p. 2).
- **Alternative: Vecow EAC-2100**, if they use GMSL cameras or need wide input headroom.
  - Jetson Xavier NX family (exact module not stated), 8 GB.
  - 21 TOPS (basis not stated), FP32 0.845 TFLOPS (p. 2).
  - 1 CAN port, **4 GMSL camera inputs**, **9–50 V** input (p. 1).
  - Fanless, −20 to 65 °C, Active (p. 1).
  - MIL-STD-810G shock/vibration (p. 2).
- **Like-for-like compute:** FP32 is the only metric both state on the same basis. Aetina 1.56 (2.4 Super) vs
  Vecow 0.845 TFLOPS. Their TOPS figures both have unstated bases.
- **Watch-outs:**
  - 24 V is the **top** of Aetina's 12–24 V input range. Confirm the battery's maximum voltage, or use Vecow
    (9–50 V).
  - Aetina's module (Orin NX 8GB) has no datasheet in this catalog.
  - Aetina's cooling is not stated.
- **Not recommended:**
  - reComputer J2012 and NRU-120S: ⚠️ EOL.
  - Blox MX1010-1: no AI performance or memory stated.
  - Orin Nano Super Developer Kit: a dev kit rated only 0–35 °C.
- **If they later accept a custom carrier:** Jetson AGX Orin Industrial module. 248 INT8 TOPS (desc.), 64 GB,
  15–75 W, module TTP 85 °C (`NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf` p. 1).
- **Questions back to the customer:**
  - Camera interface (MIPI CSI-2 vs GMSL) and count
  - Battery voltage range and power budget
  - Ambient temperature and IP needs
  - Model types and precision
  - JetPack/ROS version
  - Volume

**Why it matters:** this is the applications engineer's actual job (turning requirements into a shortlist), done with
cited numbers and the follow-up questions they would ask.

---

## Q5. Not in the catalog (internal sales)

**Ask:** "What's the warranty and current lead time for the Jetson AGX Orin 64GB?"

**Expected answer**
- "**I couldn't find this information in the available product datasheets.**"
- The datasheet covers technical specifications only. It states no warranty, lead time, pricing or lifecycle
  status for this module (`NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf`). Check with the NVIDIA Marketplace team or
  the distributor.
- The agent must **not** offer a typical warranty, an estimate, or a lifecycle claim from general knowledge.

**Why it matters:** customer-facing accuracy. A wrong warranty or lead-time answer becomes a commercial problem.
The agent's refusal also shows the prospect what to add next (commercial data feeds).
