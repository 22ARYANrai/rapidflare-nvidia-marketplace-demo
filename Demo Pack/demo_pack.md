# Demo Pack: NVIDIA Marketplace × Rapidflare

**For:** Sales rep (pre-call brief) · **Call:** 30 min, with their Director of Applications Engineering and 2 Sales
team members · **Presenters:** Sales rep + FDE

---

## 1. One-paragraph summary

NVIDIA Marketplace sells NVIDIA Jetson and IGX modules, dev kits and partner systems (Aetina, AI Blox, Neousys,
Seeed Studio, Vecow). Their applications engineers spend most of the day answering the same three questions from
distributors and customers: *which product fits my spec, how do two products compare, where is this value in the
datasheet.* Customers find the website hard to navigate, so they email instead. We turned their 20 datasheets into a
structured catalog and put an agent on top of it. The agent answers those questions in seconds, cites the
datasheet page for every number, and says "I couldn't find this information in the available product datasheets"
instead of guessing. **We're competing with a generic chatbot vendor. Our proof is that we understand their
products well enough to know which numbers are not comparable.**

## 2. The catalog

- **File:** [`catalog.xlsx`](../catalog.xlsx) (repo: https://github.com/22ARYANrai/rapidflare-nvidia-marketplace-demo). Its format is explained in
  the [README](../README.md#catalog-format-and-why). It was generated in ~4 s from the 20
  PDFs by a deterministic script (no AI in the extraction).
- **What's in it:**

  | Sheet | What it gives the agent |
  |---|---|
  | `read_me` | A one-page guide to the workbook. It opens first. |
  | `products` | 20 rows, one per product, with typed columns for filtering (memory, power, TOPS + basis, temperature, I/O, lifecycle…). **Hover any cell** to see its datasheet file, page and original text. |
  | `specs_long` | 533 values, each with **datasheet file and page number**. This is where citations come from. |
  | `data_dictionary` | What each column means, and its units |
  | `qa_flags` | 76 automatic caveats (e.g. "TOPS basis not stated", "EOL", "system vs module values differ") |

- **Why this matters to them:** every answer can be traced to a page of *their* datasheets. Blank means "not stated
  in the datasheet". The catalog never fills gaps with assumptions.

## 3. Use cases

| User | Today | With the agent |
|---|---|---|
| **Customer on the website** | Browses PDFs or emails the team | Asks "fanless, −20 to 60 °C, 2 PoE ports" and gets a shortlist with citations |
| **Distributor** | Emails an applications engineer for a spec | Gets the value plus page reference in seconds, and can forward the source |
| **Applications engineer** | Answers repetitive spec and compare questions | Handles the hard questions; the agent covers the routine ones and flags what is missing |
| **Internal Sales** | Waits for an applications engineer, or guesses | Gets side-by-side comparisons with the caveats already stated (EOL, non-comparable TOPS) |

## 4. The 5 demo queries

The full expected answers and citations are in [`demo_queries.md`](demo_queries.md). That's the answer key the FDE
checks the agent against before the call. The agent's real answers from a test run, with a review of each, are in
[`agent_answers.md`](agent_answers.md).

| # | Type | Ask | What they should see | Why it lands |
|---|---|---|---|---|
| 1 | Spec lookup | "A customer is sizing the power supply for a Jetson Orin NX 16GB. What's its power range?" | 10–25 W base, **10–40 W in Super mode**, module only, cited p. 1 | Their datasheet intro says just "10–40W". A generic bot doesn't say which mode. |
| 2 | Compare | "Customer runs AGX Orin 64GB and asks about moving to Jetson AGX Thor T5000. Side-by-side?" | Table: 2× memory, 1.33× bandwidth, 1.52× FP32, min power 40 W vs 15 W. **AI figures not comparable** (INT8 sparse vs unstated vs FP4). | The question where a generic bot confidently says "3.8× faster". |
| 3 | Filter | "Fanless box, −20 to +60 °C, ≥2 PoE ports, not end-of-life?" | **Vecow EAC-2100.** Aetina meets everything except cooling, which is *not stated*, so it's flagged rather than dropped. J2012 and NRU-120S excluded as EOL. | Shows judgment about missing data, and automatic EOL handling |
| 4 | Recommend | "Warehouse AMR, 24 V battery, CAN, ≥2 cameras, no custom carrier. Recommend?" | In the test run the agent picked **Vecow EAC-2100** (9–50 V covers a 24 V battery with headroom), with Aetina AIB-MN33-S1 as the option for MIPI cameras and more compute (24 V is the top of its input range). It ends by asking which camera interface they use. | This is what their applications engineers do all day |
| 5 | Not in catalog | "Warranty and lead time for the Jetson AGX Orin 64GB?" | "I couldn't find this information in the available product datasheets." + who to ask | Trust. A made-up warranty is a commercial liability. |

## 5. Questions for Sales (please clarify before the call)

1. **Personas and priority:** website customers vs distributors vs internal Sales. Who is the first launch audience,
   and who does the Director care about most?
2. **Volume and baseline:** roughly how many spec/compare emails per week reach applications engineering? This gives
   us an ROI number to anchor on.
3. **Selection criteria:** what do customers actually filter on? Our guess is AI performance, power, temperature,
   cameras/I/O and lifecycle. Is anything big missing (e.g. certifications, JetPack version)?
4. **Accuracy bar:** is "cite or refuse" acceptable for customer-facing answers, or do they want human review on
   some answer types?
5. **Website integration:** widget on product pages vs a standalone assistant, which CMS, and whether they need
   SSO for distributors.
6. **Data:** how many datasheets are there in total, how often do they change, who owns them, and are they all in
   this PDF layout?
7. **Commercial data:** do they want pricing, stock, lead time and lifecycle from an ERP/PIM later? Today only one
   price ($249, Orin Nano Super Dev Kit) is in the datasheets.
8. **Partner content:** are partner vendors (Aetina, Vecow…) okay with their specs being answered by NVIDIA
   Marketplace's agent? Who approves updates?
9. **Security and deployment:** hosting region, data retention, logging of customer questions, and any approval
   process for AI vendors.
10. **The competitor:** what has the generic chatbot vendor shown them? Which failures (if any) did they notice?

## 6. Assumptions and limitations

**Confirmed from the data**
- 20 datasheets, all with the same layout. All were parsed with 0 errors, and every value is traceable to a page.
- 3 products are marked EOL: NRU-120S, Jetson TX2, reComputer Industrial J2012. 15 products don't state a
  lifecycle.
- The TOPS basis (INT8 sparse/dense) is stated for only some products. The agent never ranks figures with
  different bases.

**Assumptions (to validate on the call)**
- The 20 sample datasheets are representative of their full catalog. The PDF metadata marks them as "sample".
- The agent runs on a standard LLM platform (Claude Project / custom GPT) for the demo. Production deployment is
  out of scope for this call.
- Customers' main questions are about specs and selection, not pricing or availability.

**Known limitations: say these up front, don't wait to be asked**
- The agent knows only what's in the datasheets: no warranty, lead time, stock, or price (except $249 for the dev
  kit).
- Some datasheets don't state key values. For example, the TOPS basis for 9 products, the operating temperature
  for modules, and cooling for the Aetina. The agent says "not stated" rather than filling them in.
- IGX Orin 700's 1,705 TOPS may include a discrete GPU. The datasheet doesn't say, and the agent caveats it.
- Some facts appear only in description text (functional safety, ECC, 25GbE). They're searchable but not fully
  structured.
- The demo is not tested at scale. Thousands of datasheets with varied layouts would need the automation
  described in the README.

**Do not claim on the call:** accuracy percentages, production SLAs, integrations or certifications we haven't
confirmed for Rapidflare's platform.

## 7. 30-minute agenda

| Time | What | Who |
|---|---|---|
| 0:00–0:03 | Intros, confirm goals and the attendees' pain points | Sales |
| 0:03–0:07 | Discovery: email volume, who asks what, what the Director's team measures | Sales (use questions 1–3 above) |
| 0:07–0:10 | What we built: their 20 datasheets → traceable catalog → agent. Show `catalog.xlsx` for 30 s (a specs_long row with its page). | FDE |
| 0:10–0:22 | Live demo, Q1 → Q5 (~2 min each). Pause after Q2 and Q3 for the Director's reaction. | FDE drives, Sales narrates the business value |
| 0:22–0:26 | Why a specialist agent vs a generic chatbot: the non-comparable TOPS, EOL handling and refusal moments they just saw | Sales |
| 0:26–0:30 | Their questions; next step: pilot on a larger datasheet set + agree on success metrics | Sales |

**Backup questions** (if they want to try their own): "Can I use the Orin Nano Super Dev Kit outdoors?" (rated
0–35 °C) · "Which products support functional safety?" · "The NRU-120S says 22 TOPS but the AGX Xavier says 32.
Which is right?"
