# NVIDIA Marketplace: product catalog and AI agent demo

A pre-sales demo for **NVIDIA Marketplace**, which sells Jetson and IGX modules, dev kits and partner systems from
Aetina, AI Blox, Neousys, Seeed Studio and Vecow. Their applications engineers spend their day answering the same
questions: *which product fits this spec, how do these two compare, where is this value in the datasheet.* This repo
turns 20 datasheets into a traceable Excel catalog and sets up an agent that answers those questions from the
catalog alone, with a page citation for every value.

| File | What it is |
|---|---|
| [`ingest.py`](ingest.py) | The pipeline: PDFs → `catalog.xlsx`. Deterministic; **no LLM or AI calls**. One file. |
| [`catalog.xlsx`](catalog.xlsx) | Generated catalog: 20 products, 533 sourced values, 76 QA flags. Opens on a `read_me` sheet; hover any `products` cell for its source. |
| [`test_catalog.py`](test_catalog.py) | 8 golden checks on values hand-checked against the PDFs, plus "every value has a source". Runs without the PDFs. |
| [`agent/system_prompt.md`](agent/system_prompt.md) | System prompt + setup for a Claude Project / custom GPT. |
| [`Demo Pack/demo_queries.md`](Demo%20Pack/demo_queries.md) · [PDF](Demo%20Pack/demo_queries.pdf) · [HTML](Demo%20Pack/demo_queries.html) | 8 user-voice queries, 5 picked, with answer key and citations. |
| [`Demo Pack/agent_answers.md`](Demo%20Pack/agent_answers.md) · [PDF](Demo%20Pack/agent_answers.pdf) · [HTML](Demo%20Pack/agent_answers.html) | The agent's real answers to all 8 queries (plus a warm-up), reviewed against the catalog. |
| [`Demo Pack/demo_pack.md`](Demo%20Pack/demo_pack.md) · [PDF](Demo%20Pack/demo_pack.pdf) · [HTML](Demo%20Pack/demo_pack.html) | Pre-call brief for the Sales rep. |

### Videos

| Video | Link |
|---|---|
| Loom 1: walking through my solution (approach, what didn't work, what I'd automate) | [Watch on Google Drive](https://drive.google.com/file/d/1TMq52__gQa90GWBnSmnEuZcWDP_LFs1G/view?usp=sharing) |
| Loom 2: the simulated demo call for NVIDIA Marketplace | [Watch on Google Drive](https://drive.google.com/file/d/1IhDIzICjjmde-_8mo1113tAlTAkfcCuB/view?usp=sharing) |

### Where each requirement of the brief is met

| The brief asks for | Where |
|---|---|
| Understand the datasheets; explain what information matters and why | [What information I picked, and why](#what-information-i-picked-and-why) |
| Python pipeline: PDFs in, one Excel catalog out, in a single run | [`ingest.py`](ingest.py) · [How to run](#how-to-run) |
| No LLM between the PDFs and the Excel file | [`ingest.py`](ingest.py) imports only pdfplumber, pandas, openpyxl and the standard library |
| The source (datasheet + page) of every value | `specs_long` sheet (file + page per row) and a hover note on every `products` cell; enforced by [`test_catalog.py`](test_catalog.py) |
| Catalog format, and why | [Catalog format, and why](#catalog-format-and-why) |
| README: how to run · end-to-end diagram | [How to run](#how-to-run) · [End-to-end workflow](#end-to-end-workflow) |
| README: where extraction fell short | [Where the extraction falls short](#where-the-extraction-falls-short) |
| README: what breaks with another layout · where an LLM would help | [Different layouts](#what-would-break-if-datasheets-came-in-a-different-layout) · [Where an LLM would help](#where-an-llm-would-have-helped-and-why-it-isnt-in-the-pipeline) |
| README: what I noticed reviewing my catalog, and what I'd change | [What I noticed](#what-i-noticed-reviewing-my-own-catalog-and-what-i-changed) |
| An agent on any platform, prompted to behave like Rapidflare's agent | [`agent/system_prompt.md`](agent/system_prompt.md) (Claude Project / custom GPT, catalog as its only knowledge) |
| 5 demo queries of different types, with the answer to each | [Agent answers](Demo%20Pack/agent_answers.md): lookup, compare, filter, recommend, not in the catalog, plus 3 backups |
| Demo Pack: catalog link, use cases, queries + answers, questions and assumptions | [Demo Pack](Demo%20Pack/demo_pack.md) ([PDF](Demo%20Pack/demo_pack.pdf)) |
| A realistic plan for what to automate for many companies | [Scaling to thousands of datasheets](#scaling-to-thousands-of-datasheets-what-to-automate) |
| Excel catalog in the repo, PDFs not | [`catalog.xlsx`](catalog.xlsx) · [`.gitignore`](.gitignore) |

## How to run

```bash
pip install -r requirements.txt          # pdfplumber, pandas, openpyxl; Python 3.10+
python ingest.py --input ../datasheets --output catalog.xlsx
python test_catalog.py                   # golden checks on the catalog (no PDFs needed)
```

The run takes about 4 s for 20 PDFs. It runs a unit-parser self-check first (assert-based, inside `ingest.py`),
then prints a validation report, writes the workbook, and exits non-zero if validation fails:

```
Unit parser self-check: OK
PDFs found: 20 (expected 20)   Products: 20 (20 unique names)
specs_long rows: 533  (table 466, description 52, pdf_metadata 15)
Rows missing page: 0   Duplicate (product, attribute, value) rows: 0
No TOPS figure: ai_blox_blox_mx1010_1, nvidia_igx_t5000, nvidia_igx_thor_developer_kit_mini, nvidia_jetson_nano, nvidia_jetson_tx2
EOL: neousys_nru_120s, nvidia_jetson_tx2, seeed_studio_recomputer_industrial_j2012
Flags by severity/check: ...
VALIDATION PASSED (0 errors)
```

The datasheet PDFs are not committed (`.gitignore`). Point `--input` at the folder that contains them.

**Agent:** follow the setup note at the top of [`agent/system_prompt.md`](agent/system_prompt.md). In short: paste
the prompt, upload `catalog.xlsx`, then test it against [`Demo Pack/demo_queries.md`](Demo%20Pack/demo_queries.md).

## End-to-end workflow

<p align="center">
  <img src="Demo%20Pack/workflow.svg" width="100%" alt="End-to-end workflow: 20 datasheet PDFs are extracted, normalized and checked by ingest.py (deterministic, no LLM) into catalog.xlsx (products, specs_long, data_dictionary, qa_flags, with file and page for every value). The catalog is the agent's only knowledge. The agent answers customers, distributors, Sales and applications engineers with citations, and is tested against an answer key with prompt fixes fed back.">
</p>

## Catalog format, and why

| Sheet | Rows | Purpose |
|---|---|---|
| `read_me` | | How to read the workbook: what each sheet is for, what the cell colours mean, what blank means. Opens first. |
| `products` | 20 × 97 | One row per product, wide and typed (`memory_gb`, `power_min_w`/`power_max_w`, `ai_tops` + `ai_tops_basis`, `op_temp_min_c` …). For **filtering and comparing**. |
| `specs_long` | 533 | One row per extracted value: `raw_value`, parsed `value_min`/`value_max`, `unit`, `catalog_column`, `source_file`, `page`, `source_kind` (table / description / pdf_metadata). **Lossless, and gives provenance for every value.** |
| `data_dictionary` | 97 | Meaning and unit of each column, plus *computed* coverage (how many products, of which type, have a value). |
| `qa_flags` | 76 | Issues the pipeline found automatically: 21 WARN, 55 INFO. For example: TOPS basis unstated, description vs table conflict, system vs module mismatch, EOL, value taken from the description. |

Why this design:
- **Two shapes, because the questions have two shapes.** "≥ 64 GB and ≥ 200 TOPS" needs typed columns. "Where
  does it say that?" needs a value-level row with a page number. Extra provenance columns would double the wide
  sheet, so the long sheet carries it, and every filled `products` cell also has a **hover note** with the file,
  page and original text.
- **The colour of a `products` cell says where its value came from.** No colour = spec table, yellow = description
  paragraph, blue = PDF metadata, grey = derived by a rule. A reviewer can spot the less certain values at a glance.
- **Blank means "not stated".** It is never 0, "No" or "Active". A 0 appears only where the datasheet prints 0
  (Tensor Cores on Nano and TX2). This one rule prevents most hallucinated answers downstream.
- **Values that look comparable but aren't get separate columns.**
  - AI performance: base / Super mode / FP4 / FP32 / FP16, each with its own basis column.
  - Power: module envelope vs system consumption vs input voltage.
  - Temperature: ambient operating range vs module TTP vs module junction.
- **The relationship between systems and modules is captured.** `compute_module_product_id` links a partner
  system to its module's row when that datasheet is in the set. This drives the cross-document check.
- **Every derived value records its source.** `manufacturer_source`, `device_type_source`, `ai_tops_basis_source`
  and `description_filled` say whether a value came from the table, the description, or the PDF metadata.

### What information I picked, and why

I picked fields from the questions their applications engineers get ("which fits, how do they compare, where is
it stated"), not from what happened to be in the PDFs:

| Question users ask | Fields that answer it |
|---|---|
| Is it powerful enough? | `ai_tops` **plus its basis** (INT8 sparse/dense, FP4, Super mode), FP32/FP16, CUDA/Tensor cores, memory and bandwidth |
| Will it fit my power budget? | Module power envelope (min/max), system input voltage and consumption, kept apart |
| Will it survive my environment? | Ambient operating temperature (systems), module TTP/junction (kept separate), cooling/fanless |
| Can I connect my sensors? | Camera inputs, Ethernet/PoE, CAN, USB, PCIe, serial, DIO |
| Can I buy and design it in? | Lifecycle/EOL, part number, price, form factor, device type, which module a system uses |
| Where does it say that? | `source_file` + `page` + `raw_value` for every value |

Everything else in the tables is still kept in `specs_long` (lossless), so nothing is dropped just because it has no
typed column.

## How the extraction works

1. **pdfplumber** reads the title (first line), the description (text before "Specifications") and every table
   row with its page number. Repeated header rows on page 2 are skipped, and wrapped cell text is joined
   (`"Max AI Performance, Super mode\n(TOPS)"`).
2. **A normalization map** (`ATTR`, ~80 entries) assigns each attribute a kind (`num` / `range` / `dims` / `text`),
   an expected unit, and its target column. An unknown attribute still goes to `specs_long`, plus a WARN flag. It
   is never dropped.
3. **The unit parser** is regex-based. It handles en-dash ranges, `-25 °C`, thousands separators, `×` dimensions,
   and units inside the attribute name (`Memory Bandwidth (GB/s)`). A unit that doesn't match the expected unit
   raises an ERROR.
4. **Description regex** pulls a small set of facts: price, part number(s), lifecycle years, FP16, "up to N W",
   TOPS/FP4 claims (which supply the basis when the table lacks one), GbE speed, PCIe gen, and verbatim feature
   clauses (functional safety, ECC, ConnectX-7…). A description value fills a column only if the table has none,
   and that is logged.
5. **Checks:**
   - Numbers repeated in the description must match the table. A Super-mode match is recognized as INFO, not a
     conflict.
   - Each system is compared with its module.
   - Missing key specs per device type, and EOL.
6. **Validation:**
   - All 20 PDFs are processed, with 20 unique product names.
   - Every table/description row has a page, and every row has a source file. The 15 `pdf_metadata` rows
     (manufacturer, for datasheets whose table has no Manufacturer row) have no page on purpose: the value comes
     from the PDF's document properties, not from a printed page.
   - There are no duplicate rows and no ERROR flags.

**Verified outside the pipeline:** every `products` value round-trips to its `specs_long` row (0 mismatches),
and every one of the 518 table/description `raw_value`s appears verbatim on its cited page.

## Where the extraction falls short

- **The description parsing is shallow by design.** Facts such as "HDMI 2.0", "Wi-Fi 6E", "safety MCU" and "QSFP28
  4x25GbE" are kept as verbatim clauses in `description_features`, not as typed columns. Filtering on them is
  text search.
- **Ports vs speed.** "4x 25GbE" sets `max_ethernet_gbps = 25` but not `ethernet_ports`. On a QSFP28 cage, lanes
  are not ports, and I won't guess.
- **Some things I deliberately left unparsed.** "dual 100Gb/s ConnectX-7" on IGX Orin 700 is *not* recorded as
  Ethernet, because the datasheet doesn't say Ethernet. Device type is blank for NRU-120S because its datasheet
  never says what it is.
- **The TOPS basis is unknowable for 9 products**, because the datasheet doesn't state it. The catalog flags this;
  it can't fix it.
- **Dimensions keep the printed order** (`dim1/2/3_mm`), because vendors don't use a consistent L×W×H axis order.
- **These are sample datasheets.** The PDF metadata says "(sample)" and every file uses one clean, uniform,
  text-based layout. Real vendor PDFs are messier.

## What would break if datasheets came in a different layout

| Change | What happens | Caught? |
|---|---|---|
| New attribute name or synonym ("Operating Temperature" instead of "Max Operating Temp (device)") | Value lands in `specs_long` only; the typed column stays blank | ✅ WARN "unmapped attribute" |
| New value format ("15 to 60 W", "60W max") | Parse failure | ✅ ERROR "parse failure" |
| Unit change ("°F", "MB") | Wrong number in a column | ✅ ERROR "unit mismatch" (no conversion yet) |
| Two-column spec table, or specs as key: value text (no table) | Table rows not found, so near-empty product | ⚠️ Only via "missing key spec" WARNs |
| Multi-product datasheet (one PDF, several SKUs in columns) | Wrong: one product, mixed values | ❌ Not detected |
| Scanned PDF (no text layer) | Empty title and table | ⚠️ Missing name / zero rows; needs OCR |
| Title not on the first line, or no "Specifications" heading | Wrong product name or description | ⚠️ Partially (name uniqueness check) |
| Description phrased differently ("INT8 TOPS, sparse") | Basis not picked up from the description | ⚠️ Stays "unstated" (safe, but less complete) |

The pipeline is meant to **fail loudly, not silently**. Most layout drift surfaces as flags rather than wrong
values. The two real holes are multi-SKU tables and non-table layouts.

## Where an LLM would have helped (and why it isn't in the pipeline)

The pipeline must be deterministic and auditable: the same PDFs always give the same catalog, and every value is
tied to a rule. An LLM would help **around** it, not inside it:
- **Growing the attribute map.** It could propose mappings for new or unmapped attribute names, with a human
  approving them into `ATTR`. That's the biggest maintenance cost at scale.
- **Description facts.** It could turn free-text claims ("4x 25GbE", "functional safety", "extended temp") into
  candidate typed values, written as `source_kind = llm_suggested` for review, never directly into the catalog.
- **Classification.** It could normalize device type (e.g. "carrier board + … platform" → system) for faceted
  search.
- **Reviewing the output.** It could act as a second reader that flags suspicious values for a human.

In this project I used AI to write and review the code, not to extract values.

## What I noticed reviewing my own catalog (and what I changed)

I reviewed the catalog as a skeptical applications engineer would. The extraction was right, but
**several numbers looked comparable when they weren't**:
1. **TOPS figures are on at least 4 different bases:** INT8 sparse, INT8 dense, INT8 with sparsity unstated, and no
   basis at all. Sorting by `ai_tops` is meaningless. → I split out the basis and its source, and the agent
   rule says to rank only figures with the same basis.
2. **IGX Orin 700's 1,705 TOPS has the same CUDA/Tensor core counts as AGX Orin 64GB (275 TOPS).** The difference
   is almost certainly a dGPU, but the datasheet doesn't say. → I added a WARN flag and a mandatory caveat in the
   agent prompt.
3. **NRU-120S lists 22 TOPS (INT8 dense) for an AGX Xavier 32GB, whose own datasheet says 32 INT8 TOPS.** →
   I added the cross-document system vs module check.
4. **Several key facts were only in the description:** 25GbE, PCIe Gen5, ECC, functional safety. → I added
   description regex with logged fill-ins, then fixed my first version of it, which had turned "100Gb/s
   ConnectX-7" into "100 GbE". That was an inference, not a stated fact.
5. **Module TTP/junction limits (75–115 °C) are not ambient ratings**, and only systems state an ambient range.
   → These are separate columns, and the agent has a rule about them.
6. **Descriptions quote Super-mode numbers while the table's base row shows lower ones** (Orin NX 16GB "10–40W" vs
   the table's 10–25 W). → The consistency check knows about Super mode and records it as INFO.
7. **Lifecycle is blank for 15 of 20.** → Blank stays blank, and is never "Active".

**What I'd change next:**
- Add an `ai_perf_comparable_group` column, so filters can match like-for-like automatically.
- Add a typed `features` table (safety, ECC, NIC) with human-reviewed values.
- Convert units instead of only flagging them.
- Add a regression test that compares each catalog run with the previous one.

## Scaling to thousands of datasheets: what to automate

- **Layout detection and routing.** Fingerprint each PDF (table structure, headings, vendor) and send it to the
  matching parser profile. Unknown layouts go to a review queue instead of producing half-filled rows.
- **An attribute map maintained as data.** Keep the synonym table in a reviewed CSV/DB with LLM-suggested
  mappings. Track the unmapped-attribute rate as a health metric.
- **A golden set and diffs.** Hand-verify ~50 datasheets as regression fixtures. On every run, diff the catalog
  against the last one and alert on changed values, especially for the same product across datasheet revisions.
- **OCR fallback** for scanned PDFs, using a confidence score per value.
- **Lifecycle, pricing and availability from source systems** (PIM/ERP), not from PDFs.
- **Incremental runs.** Hash each PDF and re-extract only what changed. Keep a version history for each value, so
  the agent can say "as of datasheet rev X".
- **Agent evaluation.** Turn `Demo Pack/demo_queries.md` into an automated eval suite, including "must refuse" cases,
  and run it whenever the catalog or the prompt changes.
