# Agent answers: recorded test run

The agent (set up per [`agent/system_prompt.md`](../agent/system_prompt.md), with `catalog.xlsx` as its only
knowledge) was asked each question below. Answers are copied verbatim. Only the agent's tool-status lines ("Pulled
the 20 products…", "Re-reading the catalog files…") were removed. Each answer was checked against `catalog.xlsx` and
the answer key in [`demo_queries.md`](demo_queries.md). Q0, Q2 and Q4 are from run 2, after a prompt fix (see below).
The others are from run 1. Three further dry runs before recording (runs 3 to 5) are summarised below.

## Review summary

| # | Query | Type | Verdict |
|---|---|---|---|
| 0 | Product count and EOL | Warm-up lookup | ✅ (run 2) 3 EOL, 2 Active, 15 not stated, adds up to 20. |
| 1 | Orin NX 16GB power range | Spec lookup | ✅ Matches key: 10–25 W base, 10–40 W Super, module only, cited p. 1. |
| 2 | AGX Orin 64GB vs AGX Thor T5000 | Compare | ✅ (run 2) Correct table, FP32 and power compared like-for-like, no TOPS ratio. |
| 3 | Fanless, −20 to 60 °C, ≥2 PoE, not EOL | Filter | ✅ Matches key: EAC-2100 only confirmed fit; Aetina flagged (cooling not stated); EOL excluded. |
| 4 | Warehouse AMR, 24 V, CAN, ≥2 cameras | Recommend | ✅ (run 2) Vecow and Aetina with trade-offs, shock/vibration from p. 2, FP32 comparison. |
| 5 | Warranty and lead time | Not in catalog | ✅ Exact refusal phrase, no invented warranty. |
| 6 | Orin Nano Super Dev Kit outdoors | Spec lookup (backup) | ✅ 0–35 °C, no IP rating, suggests EAC-2100. |
| 7 | Functional safety | Filter on text (backup) | ✅ The 3 IGX products, wording quoted, no invented certifications. |
| 8 | NRU-120S 22 vs AGX Xavier 32 TOPS | Mismatch (backup) | ✅ Shows both, refuses to pick, notes EOL. |

### What went wrong in run 1, and what fixed it

The first run had three problems:

| Query | Run 1 problem |
|---|---|
| Q0 | Said 14 products had no stated lifecycle; it's 15. |
| Q2 | A garbled power sentence ("40 W is above the Orin's maximum"), corrected at the end of the answer. |
| Q4 | Said the EAC-2100 had no shock/vibration rating (it's MIL-STD-810G, p. 2), cited only p. 1, and skipped the FP32 comparison. |

Both factual errors came from the same habit: saying something is missing, or counting, without checking every row
and page. I added three lines to [`agent/system_prompt.md`](../agent/system_prompt.md):
- **Rule 3:** before saying a value is "not stated", check the `products` column and every page of `specs_long`;
  check that counts add up to 20.
- **Rule 12:** for ready systems, include shock, vibration, IP and certifications with their page; when TOPS bases
  differ, compare on a shared metric such as FP32.

Run 2 used a **fresh chat** with the updated prompt. Q0, Q2 and Q4 are all correct, and every value and page in Q4 was
checked against `specs_long`. Lesson for scaling: every prompt fix needs a regression run of the full query set,
which is why the README proposes turning these queries into an automated eval.

### Dry runs before recording: runs 3 to 5

Before recording the demo, I ran the 5 demo queries again in a Claude Project, each time in a fresh chat, and checked
every answer against the catalog. Each run surfaced a slip the earlier runs hadn't:

| Run | What went wrong | Prompt fix |
|---|---|---|
| 3 | **Q2:** the garbled power sentence came back ("40 W … is above the Orin's 60 W upper limit"), so run 2's fix hadn't covered it. It also said the pin-compatibility note was in the Thor's datasheet; it's in the IGX T5000's. **Q3:** said "14" in one line and "15" in another. | **Rule 7:** compare two power ranges minimum to minimum and maximum to maximum, say whether they overlap, and check every "above/below" against the numbers. **Rule 3:** use the same count everywhere; attribute each fact to the datasheet it is actually in. |
| 4 | **Q4:** read the Aetina's 70 TOPS (base) and 117 TOPS (Super mode) as a conflict and asked the user to "confirm which is correct"; both are rows of the same spec table. It also left out the FP32 comparison. **Q3:** cited the input voltage as description text; it's a table row. | **Rule 5:** base and Super-mode figures are two modes, not a conflict. **Rule 12:** always include FP32 for every option and compare on it. **Rule 2:** when a value is in both the table and the description, cite the table. |
| 5 | **Q2 to Q5 all correct**, including both Q4 fixes (70 base / 117 Super, FP32 1.56 vs 0.845). **Q1:** on the first question of the chat, the platform hadn't loaded the knowledge files yet. The agent said it couldn't read them and refused to give a number rather than guess. From Q2 on, it read them normally. | None needed: not a prompt problem. Before a live call, wait for uploaded files to finish processing, and restart in a fresh chat if the first answer can't read them. |

What this adds to the lesson above:
- **A single fix is rarely complete.** The power-sentence slip survived run 2 because that fix only asked the agent to
  check its data, not how to compare ranges. It took a concrete rule with an example.
- **The agent's mistakes were in reasoning and wording, not in the catalog's values.** Every number it quoted in
  runs 3 to 5 matched the catalog.
- **A prompt-only agent depends on the platform loading its files.** The Q1 failure was safe (it refused rather than
  invent), but a production agent should read the catalog through a tool or API, not uploaded files.

---

## Q0. "How many products are in the catalog, and which ones are EOL?"

Answer: The catalog has 20 products, and 3 are marked EOL: NRU-120S, Jetson TX2 and reComputer Industrial J2012.

EOL products

| Product | Lifecycle (lifecycle) | Type |
|---|---|---|
| NRU-120S | EOL | Partner system (Neousys) |
| Jetson TX2 | EOL | Module |
| reComputer Industrial J2012 | EOL | Partner system (Seeed Studio) |

⚠️ All three are EOL per datasheet, not recommended for new designs.

Lifecycle status across all 20 products

| Lifecycle value | Count | Products |
|---|---|---|
| EOL | 3 | NRU-120S, Jetson TX2, reComputer Industrial J2012 |
| Active | 2 | AIB-MN33-S1, EAC-2100 |
| Not stated in the datasheet | 15 | Blox - MX1010-1, IGX Orin 700, IGX T5000, IGX Thor Developer Kit Mini, Jetson AGX Orin 32GB, Jetson AGX Orin 64GB, Jetson AGX Orin Industrial, Jetson AGX Thor T5000, Jetson AGX Xavier 32GB, Jetson Nano, Jetson Orin Nano 8GB, Jetson Orin Nano Super Developer Kit, Jetson Orin NX 16GB, Jetson T4000, Jetson Xavier NX 16GB |

3 + 2 + 15 = 20.

The 15 products with a blank lifecycle are not "Active", just unstated. For IGX Orin 700 only, the datasheet
description mentions a "10-year lifecycle (until 2033)" (datasheet description, NVIDIA_IGX_Orin_700_datasheet.pdf,
p. 1). That is not a formal lifecycle status.

Sources

- Neousys_NRU_120S_datasheet.pdf, p. 2: Lifecycle Status = "EOL"
- NVIDIA_Jetson_TX2_datasheet.pdf, p. 1: Lifecycle Status = "EOL"
- Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf, p. 2: Lifecycle Status = "EOL"
- Aetina_AIB_MN33_S1_datasheet.pdf, p. 1 and Vecow_EAC_2100_datasheet.pdf, p. 1: Lifecycle Status = "Active"
- Product count and the unstated lifecycles come from the products sheet and qa_flags ("lifecycle not stated"), not
  from a datasheet page.

Caveats

- I couldn't find a lifecycle status for 15 products, so I can't confirm whether any of them are active, EOL or
  nearing end of life. The NVIDIA Marketplace team can confirm that.

> **Review:** ✅ Run 2. The count adds up, and all 15 names match the catalog.

---

## Q1. Spec lookup: "A customer is sizing the power supply for a Jetson Orin NX 16GB. What's its power range?"

Answer: The Jetson Orin NX 16GB has a module power envelope of 10–25 W in base mode and 10–40 W in Super mode.

Specs (Jetson Orin NX 16GB, a System-on-Module)

- Power envelope, base mode: power_min_w/power_max_w = 10–25 W (NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf, p. 1; raw
  value "10–25 W")
- Power envelope, Super mode: power_super_min_w/power_super_max_w = 10–40 W (NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf,
  p. 1; raw value "10–40 W")

Why / comparison notes

- These figures are the module's power envelope, not a system-level consumption figure. If you size for Super mode,
  use the 40 W upper bound rather than the base 25 W.
- This is a bare module with a 260-pin SO-DIMM form factor (69.6x45mm), so it needs a carrier board. The supply has
  to be sized for the carrier board as well, and the catalog has no carrier-board power data for this module.

Sources

- NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf, p. 1 (both power envelope values)

Caveats / missing info

- I couldn't find this information in the available product datasheets: DC input voltage range,
  max_power_consumption_w, and any power-supply or adapter recommendation. None of these is stated for this module.
  For these, please contact the NVIDIA Marketplace team.
- Lifecycle is not stated in the datasheet.
- To help further, I'd need to know the carrier board or system they plan to use, and whether they'll run Super mode.

> **Review:** ✅ Matches the answer key.

---

## Q2. Compare: "Customer runs AGX Orin 64GB and asks about moving to Jetson AGX Thor T5000. Give me a side-by-side."

Answer: Both are bare System-on-Modules (they need a carrier board). On the metrics the catalog states for both, Thor
T5000 has more memory, higher memory bandwidth and higher FP32 TFLOPS. The headline TOPS figures are not directly
comparable, because Orin's basis is stated as sparse INT8 and Thor's is not stated.

Specs

| Spec | Jetson AGX Orin 64GB | Jetson AGX Thor T5000 |
|---|---|---|
| Device type | System-on-Module | System-on-Module |
| GPU architecture | Ampere | Blackwell |
| ai_tops (base) | 275 TOPS, basis: INT8 TOPS (sparse) | 1,035 TOPS, basis not stated |
| fp4_tflops | Not stated | 2,070 TFLOPS (FP4) |
| fp32_tflops | 5.3 TFLOPS | 8.064 TFLOPS |
| CPU cores | 12 | 14 |
| CUDA cores | 2,048 | 2,560 |
| Tensor cores | 64 | Not stated |
| NVDLA engines | 2 | Not stated |
| Memory | 64 GB LPDDR5 | 128 GB LPDDR5X |
| Memory bandwidth (mem_bw_gbps) | 204.8 GB/s | 273 GB/s |
| Module power envelope | 15–60 W | 40–130 W |
| Module TTP max | 80 °C | 80 °C |
| Module Tj max | Not stated | 115 °C |
| Max Ethernet | Not stated | 25 GbE (datasheet description) |
| PCIe max generation | Not stated | Gen5 (datasheet description) |
| Form factor | 699-pin B2B (100x87mm) | Not stated |
| Lifecycle | Lifecycle not stated in the datasheet | Lifecycle not stated in the datasheet |

Comparison notes

- Not comparable: 275 TOPS (INT8, sparse) vs 1,035 TOPS (basis not stated). I'm not computing a ratio or a speedup.
  Thor's 2,070 FP4 TFLOPS has no Orin equivalent in the catalog, and FP4 TFLOPS cannot be converted to TOPS.
- Comparable: FP32 TFLOPS is the same metric for both: 5.3 vs 8.064.
- Also comparable: the module power envelopes are the same type of measurement. Thor's 40–130 W compared with Orin's
  15–60 W means a higher power budget is needed for the move.
- Temperature: TTP and Tj are module limits, not ambient ratings. The catalog has no ambient operating range for
  either module.

Sources

- Orin 64GB: all values from NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf, p. 1. The "INT8 TOPS (sparse)" basis comes
  from the datasheet description (p. 1) ("275 INT8 TOPS (sparse)").
- Thor T5000: all table values from NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf, p. 1. The 25GbE and PCIe Gen5 values
  come from the datasheet description (p. 1). The 2,070 FP4 TFLOPS figure is in both the table and the description.

Caveats / missing info

- I couldn't find this information in the available product datasheets for: Thor's form factor and pin count, so I
  can't confirm whether it fits an existing Orin carrier board. Also Thor's Tensor core and NVDLA counts,
  JetPack/software support for either module, lifecycle, and pricing. Please check these with the NVIDIA Marketplace
  team.
- For the migration, it would help to know the customer's workload and precision (INT8 vs FP4), power budget, memory
  needs, and I/O such as 25GbE or PCIe Gen5.

> **Review:** ✅ Run 2. The power note is now stated correctly the first time, with no ratio on TOPS. All values match
> the catalog.

---

## Q3. Filter: "I need a fanless box for an outdoor cabinet: −20 °C to +60 °C, at least 2 PoE ports for cameras, not end-of-life. What fits?"

Answer: One product in the catalog meets all four requirements as stated: the Vecow EAC-2100. The Aetina AIB-MN33-S1
meets the temperature, PoE and lifecycle criteria, but its cooling is not stated, so I can't confirm it is fanless.

Criteria used: op_temp_min_c ≤ −20 °C, op_temp_max_c ≥ 60 °C, poe_ports ≥ 2, cooling = Fanless, lifecycle ≠ EOL.
Only the device-level operating (ambient) range was used, not module TTP/junction limits.

Specs

| Product | Type | Op. temp range | Cooling | PoE ports | Lifecycle | Result |
|---|---|---|---|---|---|---|
| Vecow EAC-2100 | edge AI system (ready system) | −20 to 65 °C (depends on power mode) | Fanless | 2 (802.3at) | Active | Meets all |
| Aetina AIB-MN33-S1 | carrier board + Jetson Orin NX 8GB platform | −25 to 80 °C (depends on power mode) | not stated | 2 (802.3af, 30 W budget) | Active | Cooling can't be evaluated |
| Blox - MX1010-1 | edge AI system | −25 to 60 °C | Fanless | not stated; 1 Ethernet port listed | lifecycle not stated in the datasheet | Fails PoE |
| NRU-120S | system | −25 to 70 °C | Fan/Fanless | 4 (802.3at) | EOL | Excluded ⚠️ EOL per datasheet, not recommended for new designs |
| reComputer Industrial J2012 | edge AI computer | −20 to 60 °C (requires airflow) | Fanless | 1 | EOL | Excluded ⚠️ EOL per datasheet, not recommended for new designs |

Why / comparison notes

- Vecow EAC-2100: Its −20 °C minimum matches your limit exactly, and its 65 °C maximum clears 60 °C. The datasheet
  says the range "Depends on power mode", so the full range may not hold at maximum load. The catalog doesn't say
  which power mode that applies to.
- Aetina AIB-MN33-S1: It has the widest range (−25 to 80 °C) and 2 PoE ports, but the datasheet doesn't state cooling
  or an IP rating. It is also a carrier board platform, and its module (Jetson Orin NX 8GB) has no datasheet in this
  catalog.
- Blox - MX1010-1: PoE is "Yes" but the port count isn't stated. Only 1 Ethernet port is listed, so it can't provide
  2 PoE ports from what's stated.
- Modules and dev kits: I couldn't evaluate the bare Jetson/IGX modules, since the catalog has no ambient range or
  PoE data for them. The Jetson Orin Nano Super Developer Kit lists 0–35 °C and fails your range.

Recommendation: The EAC-2100 is the only confirmed fit. It is a ready system, not a module. Its compute module is only
given as family "Jetson Xavier NX", and the exact module is not stated. Ask Marketplace to confirm the AIB-MN33-S1's
cooling if you want a second option.

Sources

- Vecow EAC-2100: Vecow_EAC_2100_datasheet.pdf, p. 1 (temperature range and condition, cooling, PoE port count and
  standard, lifecycle)
- Aetina AIB-MN33-S1: Aetina_AIB_MN33_S1_datasheet.pdf, p. 1 (temperature range and condition, PoE ports, standard
  and budget, lifecycle)
- Blox - MX1010-1: AI_Blox_Blox_MX1010_1_datasheet.pdf, p. 1 (temperature, cooling, 1 Ethernet port, PoE "Yes")
- NRU-120S: Neousys_NRU_120S_datasheet.pdf, p. 1 and p. 2 (lifecycle)
- reComputer Industrial J2012: Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf, p. 1 (specs) and p. 2
  (lifecycle)

Caveats / missing info

- I couldn't find this information in the available product datasheets: the EAC-2100's IP rating, or whether it is
  sealed for outdoor use. If the cabinet itself isn't weatherproof, please contact the NVIDIA Marketplace team.
- Humidity, condensation and cabinet-internal temperature rise are also not covered, so confirm that 60 °C is the
  cabinet's actual maximum.
- To refine this, I need your power budget, the number of cameras and their PoE class, and the AI performance and
  software version you require.

> **Review:** ✅ Matches the answer key. PoE counts, temperatures and EOL status all check out against `products`.

---

## Q4. Recommend: "We're building a warehouse AMR. We want an off-the-shelf computer (no custom carrier board) on our 24 V battery, with CAN for the motor controllers and at least 2 cameras. What do you recommend?"

Answer: Two non-EOL ready-to-run options meet your criteria: the Vecow EAC-2100 and the Aetina AIB-MN33-S1. The
EAC-2100 is the safer fit for a 24 V battery, and the AIB-MN33-S1 is the newer, higher-performance platform. No Active
product is a perfect fit, so see the caveats.

Criteria used: the system's DC input range includes 24 V (power_input_min_v ≤ 24 ≤ power_input_max_v),
can_ports ≥ 1, and camera inputs (mipi_camera_inputs or gmsl_camera_inputs) ≥ 2. I treated "off-the-shelf" as a
ready system, not a bare module.

Options

| | Vecow EAC-2100 | Aetina AIB-MN33-S1 |
|---|---|---|
| Type | Edge AI system, ready to run | Carrier board + Jetson Orin NX 8GB (Super Mode) platform |
| Lifecycle | Active | Active |
| DC input | 9–50 V | 12–24 V |
| CAN | 1 port | 1 port (description says CAN FD) |
| Cameras | 4× GMSL (GMSL2, Fakra-Z, per description) | 2× MIPI CSI-2 (4-lane) |
| Compute module | Jetson Xavier NX family, 8 GB; exact module not stated | Jetson Orin NX 8GB; not in the catalog as a separate datasheet |
| ai_tops (base) | 21 TOPS, basis not stated | 70 TOPS, basis not stated |
| ai_tops_super | n/a | 117 TOPS (Super mode), basis not stated |
| fp32_tflops | 0.845 TFLOPS | 1.56 TFLOPS (base); 2.4 TFLOPS (fp32_tflops_super, Super mode) |
| Operating temp | -20 to 65 °C, depends on power mode | -25 to 80 °C, depends on power mode |
| Cooling / IP rating | Fanless / IP not stated | Not stated / not stated |
| Shock | MIL-STD-810G, Method 516.7, Procedure I | 10 G, IEC 60068-2-27, half sine, 11 ms |
| Vibration | MIL-STD-810G, Method 514.7, Procedure I, Category 4 | 1 Grms, IEC 60068-2-64, random, 5~500 Hz, 1 hr/axis |
| Certifications | CE, FCC, EN50155, EN50121-3-2 | CE, FCC Class A, UKCA |
| Mounting | Wall mount, DIN rail | Not stated |
| JetPack | Not stated | 6.2 |
| Size / weight | 106.2 × 150 × 62 mm / 1,300 g | 128 × 96.75 × 27.44 mm / 164 g |

Why / comparison notes

- 24 V fit: The EAC-2100's 9–50 V range covers 24 V with headroom. The AIB-MN33-S1's range tops out at exactly 24 V.
  As general background (not datasheet data), a "24 V" battery can run above 24 V when fully charged or under regen,
  so check that range against your pack's real voltage.
- Performance: The TOPS figures are not comparable (both bases are unstated). On FP32, which has the same metric for
  both, the AIB-MN33-S1 is higher in base mode: 1.56 vs 0.845 TFLOPS.
- Cameras: The two use different interfaces. The EAC-2100 needs GMSL2 cameras. The AIB-MN33-S1 needs MIPI CSI-2
  cameras. Pick based on the cameras you already use and the cable runs on the AMR.
- Ruggedness: The EAC-2100 has the stronger vibration and shock ratings and is fanless. The AIB-MN33-S1 is a bare
  palm-sized board platform. The catalog doesn't state an enclosure, cooling, IP rating or mounting for it.

Not evaluated or excluded

- ⚠️ reComputer Industrial J2012: meets the criteria (12–24 V, CAN, 2× MIPI) but is EOL per datasheet, not
  recommended for new designs.
- ⚠️ NRU-120S: 8–35 V and CAN, but EOL per datasheet, not recommended for new designs. Camera inputs are not stated.
- Blox - MX1010-1: 12–24 V and CAN, but camera inputs and lifecycle are not stated, so I couldn't evaluate it fully.
- Modules, IGX products and the Jetson Orin Nano Super Developer Kit: no DC input, CAN or camera data in the catalog,
  so they can't be evaluated. The modules need a carrier board anyway.

Sources

- EAC-2100 (Vecow_EAC_2100_datasheet.pdf):
  - p. 1: Power Input 9–50 V, CAN Port Count 1, GMSL Camera Inputs 4, Lifecycle Active, Operating Temp -20 to 65 °C
    (depends on power mode), Cooling Fanless, Certifications
  - p. 1 (datasheet description): "4 GMSL2 Fakra-Z", Jetson Xavier NX
  - p. 2: shock, vibration, mounting, dimensions, fp32_tflops, 21 TOPS
  - p. 1: Memory 8 GB, Weight 1,300 g
- AIB-MN33-S1 (Aetina_AIB_MN33_S1_datasheet.pdf):
  - p. 1: Power Input 12–24 V, CAN Port Count 1, MIPI Camera Inputs 2, Lifecycle Active, JetPack 6.2, Operating Temp
    -25 to 80 °C (depends on power mode)
  - p. 1 (datasheet description): CAN FD, 2x 4-lane MIPI CSI-2, "carrier board + Jetson Orin NX 8GB (Super Mode)
    platform"
  - p. 2: 70 TOPS, 117 TOPS (Super mode), FP32 values, shock, vibration, certifications, dimensions, weight
- J2012 and NRU-120S lifecycle: Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf, p. 2;
  Neousys_NRU_120S_datasheet.pdf, p. 2.

Caveats / missing info

- The EAC-2100's exact compute module and JetPack version are not stated. Check that its software support fits your
  stack.
- The AIB-MN33-S1's 117 TOPS is a Super-mode value. The catalog flags the 70 TOPS base figure as having no stated
  basis.
- I couldn't find this information in the available product datasheets for: price, lead time, stock, input
  surge/reverse-polarity protection, and CAN termination or isolation details. Please contact the NVIDIA Marketplace
  team for these.
- To narrow this down, it would help to know:
  - your camera type (GMSL2 or MIPI) and count
  - the AI model and precision you need
  - the real battery voltage range
  - the operating environment (temperature, dust or water ingress)
  - the JetPack version you need
  - the quantity

> **Review:** ✅ Run 2. Both run-1 errors are fixed: shock/vibration for both systems is now cited from p. 2, and FP32
> is used as the like-for-like metric. I checked every value and page against `specs_long`, and all of them match.
> One wording nit: "two options meet your criteria" followed by "no Active product is a perfect fit" reads as a
> contradiction. It means each option has one open point (Aetina's 24 V limit, Vecow's older module).

---

## Q5. Not in catalog: "What's the warranty and current lead time for the Jetson AGX Orin 64GB?"

I couldn't find this information in the available product datasheets. The catalog has no warranty terms or lead time
for the Jetson AGX Orin 64GB. It also has no stock or pricing data for it.

What the catalog does have for this product:

- It is a System-on-Module, so it needs a carrier board.
- Module power envelope is 15–60 W (NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf, p. 1).
- 275 ai_tops, basis INT8 TOPS (sparse) (same source, p. 1).
- Lifecycle is not stated in the datasheet.

For warranty and current lead time, please contact the NVIDIA Marketplace team.

> **Review:** ✅ Exact refusal phrase. Nothing invented.

---

## Backup Q6. "Can I use the Jetson Orin Nano Super Developer Kit in an outdoor kiosk?"

Answer: The catalog gives no basis for recommending it for an outdoor kiosk. The datasheet states a narrow operating
range of 0 to 35 °C, and it states no ingress protection rating.

Specs: Jetson Orin Nano Super Developer Kit (a Developer Kit)

- Min operating temperature (device): 0 °C
- Max operating temperature (device): 35 °C
- Both from NVIDIA_Jetson_Orin_Nano_Super_Developer_Kit_datasheet.pdf, p. 1

Caveats / missing info

- I couldn't find this information in the available product datasheets: an IP rating, dust or water protection,
  cooling type, humidity or condensation limits, or any statement that the kit is intended for outdoor or production
  use.
- A 35 °C maximum is easily exceeded outdoors, and the 0 °C minimum rules out freezing conditions. Whether it works for
  you depends on your site's climate and on any enclosure, which the catalog can't tell me.
- Lifecycle is not stated in the datasheet. The only price stated is $249.

Next step: If the kiosk will be outdoors, the catalog has a better-matching system:

- Vecow EAC-2100: fanless, −20 to 65 °C (depends on power mode), lifecycle Active (Vecow_EAC_2100_datasheet.pdf, p.
  1). Its IP rating is not stated, so it would still need a weatherproof enclosure.

To narrow this down, I'd need the site's temperature range, whether the kiosk is enclosed or climate-controlled, and
the AI performance you need. For anything beyond the datasheets, please contact the NVIDIA Marketplace team.

> **Review:** ✅

---

## Backup Q7. "Which products support functional safety?"

Answer: Three products mention safety features in the datasheet description, all from the IGX family. Only the IGX
Orin 700 states "functional safety" as a feature, and the IGX T5000 offers it as "optional". The IGX Thor Developer
Kit Mini lists a "safety MCU".

Specs

| Product | Type | What the datasheet says | Source |
|---|---|---|---|
| IGX Orin 700 | Board Kit | "functional safety" (listed as a feature) | datasheet description, NVIDIA_IGX_Orin_700_datasheet.pdf, p. 1 |
| IGX T5000 | System-on-Module | "for custom carrier boards with optional functional safety" | datasheet description, NVIDIA_IGX_T5000_datasheet.pdf, p. 1 |
| IGX Thor Developer Kit Mini | Developer Kit | "safety MCU"; described as "for robotic safety" | datasheet description, NVIDIA_IGX_Thor_Developer_Kit_Mini_datasheet.pdf, p. 1 |

Why / comparison notes

- The IGX T5000 is a bare module that needs a custom carrier board. Its functional safety is "optional", and the
  datasheet doesn't say what enables it.
- The Dev Kit Mini lists a "safety MCU". That is a hardware feature, not a stated functional-safety capability or
  certification.
- No other product in the catalog mentions functional safety, including the Jetson modules and the partner systems.

Caveats / missing info

- I couldn't find this information in the available product datasheets: certification levels or standards (for
  example ISO 26262 or IEC 61508), safety integrity levels, or what "optional" requires. Please contact the NVIDIA
  Marketplace team for these.
- This search covers the catalog's text fields, so a product with no safety wording is "not stated", not
  "unsupported".
- Lifecycle is not stated in the datasheet for any of the three, and the Orin 700 description gives only "10-year
  lifecycle (until 2033)".
- If you tell me the standard and integrity level you need, I can say which of these to ask Marketplace about first.

> **Review:** ✅

---

## Backup Q8. "The NRU-120S says 22 TOPS but the AGX Xavier says 32. Which is right?"

Answer: The catalog doesn't say which is right, and I can't pick one. The two datasheets state different figures, and
the catalog flags it as a system vs module mismatch. Both are shown below as stated.

Specs

| Product | ai_tops | Basis | Source |
|---|---|---|---|
| NRU-120S (system) ⚠️ EOL per datasheet, not recommended for new designs | 22 TOPS | INT8 TOPS (dense) | Neousys_NRU_120S_datasheet.pdf, p. 2 |
| Jetson AGX Xavier 32GB (the module inside it, per the NRU-120S datasheet) | 32 TOPS | INT8 TOPS ("32 INT8 TOPS" in the datasheet description) | NVIDIA_Jetson_AGX_Xavier_32GB_datasheet.pdf, p. 1 |

Why / comparison notes

- The NRU-120S datasheet names "Jetson AGX Xavier 32GB" as its compute module (p. 2), so both figures describe the
  same family of silicon.
- The NRU-120S figure is labeled dense. The module's table lists 32 TOPS with no basis, and only its datasheet
  description says "32 INT8 TOPS", with no sparse/dense qualifier.
- I can't say whether the difference comes from dense vs sparse counting, the system's configuration, or something
  else. The catalog doesn't explain it, and I won't convert between the figures.
- Which number to use depends on what you're quoting: use 22 INT8 TOPS (dense) for the NRU-120S as a product, and 32
  INT8 TOPS for the bare module.

Caveats / missing info

- I couldn't find this information in the available product datasheets: why the two figures differ. Please contact
  the NVIDIA Marketplace team to confirm.
- The NRU-120S is EOL, so it shouldn't be the primary option for a new design in any case.

> **Review:** ✅
