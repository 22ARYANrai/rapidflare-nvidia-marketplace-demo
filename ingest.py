"""Deterministic datasheet -> Excel catalog pipeline. No LLM / AI calls.

    python ingest.py --input ../datasheets --output catalog.xlsx

Rule: a catalog value exists only if a PDF states it. Every value is written to
specs_long with its source file, page and source kind (table / description /
pdf_metadata). Blank = not stated. Zeros only where the datasheet prints 0.
"""
import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import pdfplumber
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

NUM = r"-?\d[\d,]*(?:\.\d+)?"
HEADER = ["Spec type", "Attribute", "Value"]

# normalized attribute -> (kind, expected unit, catalog column(s)); no column = specs_long only
ATTR = {
    "device type": ("text", None, "device_type"),
    "manufacturer": ("text", None, "manufacturer"),
    "product line": ("text", None, "product_line"),
    "lifecycle status": ("text", None, "lifecycle"),
    "compute platforms": ("text", None, "compute_platform"),
    "compute module families": ("text", None, "module_family"),
    "compute modules": ("text", None, "compute_module"),
    "application domains": ("text", None, "application_domains"),
    "max ai performance (tops)": ("num", "TOPS", "ai_tops"),
    "max ai performance, super mode (tops)": ("num", "TOPS", "ai_tops_super"),
    "ai performance basis": ("text", None, "ai_tops_basis"),
    "max fp4 ai performance (tflops)": ("num", "TFLOPS", "fp4_tflops"),
    "max fp32 tflops": ("num", "TFLOPS", "fp32_tflops"),
    "max fp32 tflops, super mode": ("num", "TFLOPS", "fp32_tflops_super"),
    "cpu cores": ("num", "", "cpu_cores"),
    "gpu cuda cores": ("num", "", "cuda_cores"),
    "tensor cores": ("num", "", "tensor_cores"),
    "nvdla engines": ("num", "", "nvdla_engines"),
    "gpu architecture": ("text", None, "gpu_arch"),
    "memory": ("num", "GB", "memory_gb"),
    "memory type": ("text", None, "memory_type"),
    "memory bandwidth (gb/s)": ("num", "GB/s", "mem_bw_gbps"),
    "memory bandwidth, super mode (gb/s)": ("num", "GB/s", "mem_bw_super_gbps"),
    "power envelope": ("range", "W", "power_min_w", "power_max_w"),
    "power envelope, super mode": ("range", "W", "power_super_min_w", "power_super_max_w"),
    "max power consumption": ("num", "W", "max_power_consumption_w"),
    "power input": ("range", "V", "power_input_min_v", "power_input_max_v"),
    "poe standard": ("text", None, "poe_standard"),
    "poe total power budget (w)": ("num", "W", "poe_budget_w"),
    "min operating temp (device)": ("num", "°C", "op_temp_min_c"),
    "max operating temp (device)": ("num", "°C", "op_temp_max_c"),
    "operating temp condition": ("text", None, "op_temp_condition"),
    "module max ttp temperature": ("num", "°C", "module_ttp_max_c"),
    "module max junction temperature": ("num", "°C", "module_tj_max_c"),
    "cooling": ("text", None, "cooling"),
    "ip rating": ("text", None, "ip_rating"),
    "shock rating": ("text", None, "shock_rating"),
    "vibration rating": ("text", None, "vibration_rating"),
    "humidity rating": ("text", None, "humidity_rating"),
    "certifications": ("text", None, "certifications"),
    "mounting type": ("text", None, "mounting"),
    "ethernet ports": ("num", "", "ethernet_ports"),
    "max ethernet speed": ("num", "GbE", "max_ethernet_gbps"),
    "poe": ("text", None, "poe"),
    "poe port count": ("num", "", "poe_ports"),
    "sfp/qsfp ports": ("num", "", "sfp_qsfp_ports"),
    "usb ports": ("num", "", "usb_ports"),
    "can bus": ("text", None),
    "can port count": ("num", "", "can_ports"),
    "serial com": ("text", None),
    "serial port count": ("num", "", "serial_ports"),
    "digital io": ("text", None),
    "digital i/o channels (total)": ("num", "", "dio_channels"),
    "digital input channels": ("num", "", "di_channels"),
    "digital output channels": ("num", "", "do_channels"),
    "mipi camera inputs": ("num", "", "mipi_camera_inputs"),
    "gmsl camera inputs": ("num", "", "gmsl_camera_inputs"),
    "hdmi": ("text", None, "hdmi"),
    "displayport": ("text", None, "displayport"),
    "m.2 slot": ("text", None, "m2_slot"),
    "m.2 slot count": ("num", "", "m2_slots"),
    "m.2 slots (key / size)": ("text", None, "m2_keys"),
    "mpcie": ("text", None),
    "mini-pcie slot count": ("num", "", "mpcie_slots"),
    "pcie max generation": ("num", "", "pcie_max_gen"),
    "sim slot": ("text", None, "sim_slot"),
    "sd/tf card": ("text", None, "sd_card"),
    "wifi/bluetooth": ("text", None, "wifi_bt"),
    "cellular": ("text", None, "cellular"),
    "form factor": ("text", None, "form_factor"),
    "dimensions": ("dims", "mm", "dim1_mm", "dim2_mm", "dim3_mm"),
    "weight": ("num", "g", "weight_g"),
    "onboard storage": ("num", "GB", "onboard_storage_gb"),
    '2.5" drive bays': ("num", "", "drive_bays_2_5in"),
    "sdk support": ("text", None, "sdk_support"),
    "marketplace listings": ("text", None),
    "partner programs": ("text", None),
}

# (column, meaning, unit) -> products sheet order + data_dictionary
COLUMNS = [
    ("product_id", "Stable key (from file name); joins all sheets", ""),
    ("product_name", "Title line of the datasheet", ""),
    ("manufacturer", "Manufacturer; table row if present, else PDF metadata Title", ""),
    ("manufacturer_source", "table | pdf_metadata", ""),
    ("product_line", "Vendor product line / series", ""),
    ("device_type", "Device type as worded in the datasheet (table, else description phrase)", ""),
    ("device_type_source", "table | description | blank = not stated anywhere", ""),
    ("compute_platform", "NVIDIA platform (NVIDIA Jetson / NVIDIA IGX)", ""),
    ("module_family", "Compute module family", ""),
    ("compute_module", "Exact module inside a partner system (systems only, when stated)", ""),
    ("compute_module_product_id", "product_id of compute_module if that module is in this catalog", ""),
    ("lifecycle", "Lifecycle Status as stated (Active / EOL). Blank = not stated, NOT assumed active", ""),
    ("lifecycle_note", "Lifecycle wording from description (e.g. 10-year lifecycle)", ""),
    ("ai_tops", "Max AI Performance (TOPS), base/standard mode. Basis varies - see ai_tops_basis", "TOPS"),
    ("ai_tops_basis", "Precision/sparsity of ai_tops as stated (blank = unstated; do not compare)", ""),
    ("ai_tops_basis_source", "table | description | unstated", ""),
    ("ai_tops_super", "Max AI Performance in Super mode", "TOPS"),
    ("ai_tops_super_basis", "Basis of ai_tops_super if stated in description", ""),
    ("fp4_tflops", "Max FP4 AI performance (Blackwell/Thor). Not comparable with INT8 TOPS", "TFLOPS"),
    ("fp4_basis", "Sparsity qualifier for fp4_tflops if stated in description", ""),
    ("fp32_tflops", "Max FP32 TFLOPS (base mode)", "TFLOPS"),
    ("fp32_tflops_super", "Max FP32 TFLOPS in Super mode", "TFLOPS"),
    ("fp16_perf", "FP16 figure from description (only perf figure for Nano/TX2)", ""),
    ("fp16_tflops", "fp16_perf converted to TFLOPS (GFLOPS/1000)", "TFLOPS"),
    ("cpu_cores", "CPU cores", "count"),
    ("cuda_cores", "GPU CUDA cores", "count"),
    ("tensor_cores", "Tensor cores (0 only where datasheet prints 0)", "count"),
    ("nvdla_engines", "NVDLA engines (0 only where datasheet prints 0)", "count"),
    ("gpu_arch", "GPU architecture", ""),
    ("memory_gb", "Memory capacity", "GB"),
    ("memory_type", "Memory type", ""),
    ("mem_bw_gbps", "Memory bandwidth, base mode", "GB/s"),
    ("mem_bw_super_gbps", "Memory bandwidth, Super mode", "GB/s"),
    ("power_min_w", "Module power envelope min (TDP range, not system draw)", "W"),
    ("power_max_w", "Module power envelope max", "W"),
    ("power_super_min_w", "Power envelope min, Super mode", "W"),
    ("power_super_max_w", "Power envelope max, Super mode", "W"),
    ("power_note", "Power wording found only in description", ""),
    ("max_power_consumption_w", "System max power consumption (systems)", "W"),
    ("power_input_min_v", "DC input voltage min", "V"),
    ("power_input_max_v", "DC input voltage max", "V"),
    ("poe_standard", "PoE standard (802.3af/at)", ""),
    ("poe_budget_w", "Total PoE power budget", "W"),
    ("op_temp_min_c", "Device operating temperature min (ambient, systems/kits)", "°C"),
    ("op_temp_max_c", "Device operating temperature max", "°C"),
    ("op_temp_condition", "Conditions attached to the operating temp range", ""),
    ("module_ttp_max_c", "Module max thermal transfer plate temp (NOT ambient)", "°C"),
    ("module_tj_max_c", "Module max junction temp (NOT ambient)", "°C"),
    ("cooling", "Cooling (Fanless / Fan)", ""),
    ("ip_rating", "Ingress protection", ""),
    ("shock_rating", "Shock spec as stated", ""),
    ("vibration_rating", "Vibration spec as stated", ""),
    ("humidity_rating", "Humidity spec as stated", ""),
    ("certifications", "Certifications as stated", ""),
    ("mounting", "Mounting options", ""),
    ("ethernet_ports", "Ethernet port count", "count"),
    ("max_ethernet_gbps", "Fastest Ethernet port", "Gb/s"),
    ("poe", "PoE supported (Yes as stated)", ""),
    ("poe_ports", "PoE port count", "count"),
    ("sfp_qsfp_ports", "SFP/QSFP cage count", "count"),
    ("usb_ports", "USB port count", "count"),
    ("can_ports", "CAN port count", "count"),
    ("serial_ports", "Serial (COM) port count", "count"),
    ("dio_channels", "Digital I/O channels total", "count"),
    ("di_channels", "Digital input channels", "count"),
    ("do_channels", "Digital output channels", "count"),
    ("mipi_camera_inputs", "MIPI CSI camera inputs", "count"),
    ("gmsl_camera_inputs", "GMSL camera inputs", "count"),
    ("hdmi", "HDMI output (Yes as stated)", ""),
    ("displayport", "DisplayPort output (Yes as stated)", ""),
    ("m2_slot", "M.2 slot present (Yes as stated)", ""),
    ("m2_slots", "M.2 slot count", "count"),
    ("m2_keys", "M.2 keys / sizes", ""),
    ("mpcie_slots", "Mini-PCIe slot count", "count"),
    ("pcie_max_gen", "Max PCIe generation", ""),
    ("sim_slot", "SIM slot (Yes as stated)", ""),
    ("sd_card", "SD/TF card slot (Yes as stated)", ""),
    ("wifi_bt", "Wi-Fi/Bluetooth (Yes as stated)", ""),
    ("cellular", "Cellular option (4G/LTE, 5G)", ""),
    ("form_factor", "Module form factor (on dev kits this describes the module)", ""),
    ("dimensions_raw", "Dimensions as printed", ""),
    ("dim1_mm", "1st dimension in printed order (axis order not standardized)", "mm"),
    ("dim2_mm", "2nd dimension in printed order", "mm"),
    ("dim3_mm", "3rd dimension in printed order", "mm"),
    ("weight_g", "Weight", "g"),
    ("onboard_storage_gb", "Onboard storage", "GB"),
    ("drive_bays_2_5in", '2.5" drive bays', "count"),
    ("sdk_support", "SDK support as stated", ""),
    ("jetpack", "JetPack version parsed from sdk_support", ""),
    ("part_number", "First P/N in description (the product's own)", ""),
    ("price_usd", "Price from description", "USD"),
    ("application_domains", "Application domains", ""),
    ("description_features", "Feature clauses quoted verbatim from the description (safety, ECC, networking, dGPU...)", ""),
    ("description_filled", "Columns whose value came from the description because the table had none", ""),
    ("description", "Description paragraph (verbatim, line wraps joined)", ""),
    ("source_file", "Datasheet PDF", ""),
    ("pages", "Page count of the datasheet", ""),
]


def clean(s):
    return " ".join(str(s).split()) if s is not None else ""


def to_num(s):
    v = float(s.replace(",", ""))
    return int(v) if v.is_integer() else v


def parse(raw, kind, attr=""):
    """-> (min, max, unit) or (dims list, None, unit). Raises ValueError on no match."""
    unit_in_name = re.search(r"\((GB/s|TOPS|TFLOPS|W)\)\s*$", attr)
    if kind == "dims":
        m = re.fullmatch(rf"({NUM})\s*[×x]\s*({NUM})\s*[×x]\s*({NUM})\s*(\S+)", raw)
        if not m:
            raise ValueError(raw)
        return [to_num(m[i]) for i in (1, 2, 3)], None, m[4]
    if kind == "range":
        m = re.fullmatch(rf"({NUM})\s*[–\-~]\s*({NUM})\s*(\S*)", raw)
        if not m:
            raise ValueError(raw)
        return to_num(m[1]), to_num(m[2]), m[3]
    m = re.fullmatch(rf"({NUM})\s*(.*)", raw)
    if not m:
        raise ValueError(raw)
    unit = m[2] or (unit_in_name[1] if unit_in_name else "")
    return to_num(m[1]), to_num(m[1]), unit


def selfcheck():
    assert parse("15–60 W", "range") == (15, 60, "W")
    assert parse("7.5–15 W", "range") == (7.5, 15, "W")
    assert parse("-25 °C", "num") == (-25, -25, "°C")
    assert parse("2,048", "num") == (2048, 2048, "")
    assert parse("204.8", "num", "Memory Bandwidth (GB/s)") == (204.8, 204.8, "GB/s")
    assert parse("1,705 TOPS", "num") == (1705, 1705, "TOPS")
    assert parse("1GbE", "num") == (1, 1, "GbE")
    assert parse("7", "num", "Digital I/O Channels (Total)") == (7, 7, "")
    assert parse("128 × 96.75 × 27.44 mm", "dims") == ([128, 96.75, 27.44], None, "mm")
    for bad, kind in (("Yes", "num"), ("15 W", "range"), ("100x87", "dims")):
        try:
            parse(bad, kind)
            raise AssertionError(f"should fail: {bad}")
        except ValueError:
            pass


def read_pdf(path):
    """-> title, description, [(spec_type, attribute, value, page)], n_pages, metadata title"""
    with pdfplumber.open(path) as pdf:
        p1 = pdf.pages[0].extract_text() or ""
        lines = p1.splitlines()
        title = clean(lines[0]) if lines else ""
        desc = clean(p1.split("Specifications", 1)[0].split("\n", 1)[1]) if "\n" in p1 else ""
        rows = []
        for pno, page in enumerate(pdf.pages, 1):
            for table in page.extract_tables():
                for r in table:
                    r = [clean(c) for c in r]
                    if r == HEADER or not any(r):
                        continue
                    rows.append((*(r + ["", "", ""])[:3], pno))
        return title, desc, rows, len(pdf.pages), clean(pdf.metadata.get("Title", ""))


FEATURE_KEYWORDS = ("functional safety", "ECC", "ConnectX", "BMC", "MIG", "safety MCU", "Wi-Fi",
                    "HDMI 2.0", "PCIe Gen", "dGPU", "NVDEC", "extended temp", "pin-compatible", "GbE", "Gb/s")


def description_facts(desc):
    """Regex facts from the description -> [(attribute, raw, min, max, unit, column)]."""
    out = []
    for m in re.finditer(r"\$(\d[\d,]*(?:\.\d+)?)", desc):
        out.append(("Price (description)", m[0], to_num(m[1]), to_num(m[1]), "USD", "price_usd"))
    for i, m in enumerate(re.finditer(r"P/N ([\d-]+)", desc)):
        out.append(("Part number (description)" if i == 0 else f"Related part number {i} (description)",
                    m[0] if i else m[1], None, None, "", "part_number" if i == 0 else None))
    for m in re.finditer(r"\d+-year lifecycle(?: \([^)]*\))?", desc):
        out.append(("Lifecycle (description)", m[0], None, None, "", "lifecycle_note"))
    for m in re.finditer(rf"({NUM})\s*(GFLOPS|TFLOPS) FP16", desc):
        v = to_num(m[1]) / (1000 if m[2] == "GFLOPS" else 1)
        out.append(("FP16 performance (description)", m[0], v, v, "TFLOPS", "fp16_perf"))
    for m in re.finditer(rf"up to ({NUM}) ?W\b[^,;.]*", desc):
        out.append(("Power (description)", m[0], to_num(m[1]), to_num(m[1]), "W", "power_note"))
    # perf claims: matched against table columns later (basis + consistency)
    for m in re.finditer(rf"({NUM})\s*(INT8 TOPS|FP4 TFLOPS|TOPS)(?:\s*\(([^)]*)\))?", desc):
        out.append(("AI performance claim (description)", m[0], to_num(m[1]), to_num(m[1]), m[2], None))
    for m in re.finditer(r"(?:\d+\s*x\s*)?(\d+)\s*GbE", desc):  # only explicit "GbE"; "100Gb/s ConnectX-7" is not stated as Ethernet
        out.append(("Ethernet speed (description)", m[0], to_num(m[1]), to_num(m[1]), "Gb/s", "max_ethernet_gbps"))
    for m in re.finditer(r"PCIe Gen\s*(\d+)", desc):
        out.append(("PCIe generation (description)", m[0], to_num(m[1]), to_num(m[1]), "", "pcie_max_gen"))
    for clause in re.split(r"[,;](?![^()]*\))|\.\s+", desc):  # verbatim clause (keeps "no dGPU support"); no split inside (...)
        if any(k in clause for k in FEATURE_KEYWORDS):
            out.append(("Feature (description)", clause.strip(" ."), None, None, "", "description_features"))
    # device type wording, used only when the table has no Device Type row
    for pat in (r"carrier board \+ [^,]*? platform", r"edge AI (?:system|computer)"):
        if m := re.search(pat, desc):
            out.append(("Device type (description)", m[0], None, None, "", None))
            break
    return out


def build(input_dir):
    files = sorted(Path(input_dir).glob("*.pdf"))
    long, products, flags = [], [], []

    def flag(pid, sev, check, detail, src):
        flags.append(dict(product_id=pid, severity=sev, check=check, detail=detail, source_file=src))

    for f in files:
        pid = f.stem.replace("_datasheet", "").lower()
        title, desc, rows, n_pages, meta_title = read_pdf(f)
        row = {"product_id": pid, "product_name": title, "description": desc,
               "source_file": f.name, "pages": n_pages}
        seen = {}

        def add(kind_src, spec_type, attr, raw, vmin, vmax, unit, col, page):
            long.append(dict(product_id=pid, product_name=title, source_kind=kind_src,
                             spec_type=spec_type, attribute=attr, raw_value=raw,
                             value_min=vmin, value_max=vmax, unit=unit,
                             catalog_column=col, source_file=f.name, page=page))

        for spec_type, attr, raw, page in rows:
            key = attr.lower()
            if key in seen:
                sev = "INFO" if seen[key] == raw else "ERROR"
                flag(pid, sev, "duplicate attribute", f"{attr}: {seen[key]!r} vs {raw!r}", f.name)
                continue
            seen[key] = raw
            spec = ATTR.get(key)
            if spec is None:
                flag(pid, "WARN", "unmapped attribute", f"{spec_type} / {attr} = {raw!r} (specs_long only)", f.name)
                add("table", spec_type, attr, raw, None, None, "", None, page)
                continue
            kind, exp_unit, *cols = spec
            vmin = vmax = None
            unit = ""
            if kind != "text":
                try:
                    vmin, vmax, unit = parse(raw, kind, attr)
                except ValueError:
                    flag(pid, "ERROR", "parse failure", f"{attr} = {raw!r} (expected {kind})", f.name)
                    add("table", spec_type, attr, raw, None, None, "", None, page)
                    continue
                if unit != exp_unit:
                    flag(pid, "ERROR", "unit mismatch", f"{attr} = {raw!r}: unit {unit!r}, expected {exp_unit!r}", f.name)
            if kind == "dims":
                row["dimensions_raw"] = raw
                row.update(zip(cols, vmin))
                add("table", spec_type, attr, raw, None, None, unit, ",".join(cols), page)
                continue
            if kind == "text" and cols:
                row[cols[0]] = raw
            elif kind == "num":
                row[cols[0]] = vmin
            elif kind == "range":
                row[cols[0]], row[cols[1]] = vmin, vmax
            add("table", spec_type, attr, raw, vmin, vmax, unit, ",".join(cols) or None, page)

        # manufacturer: table row, else the PDF's own metadata Title ("<Maker> <Product> datasheet")
        meta_maker = meta_title.split(title)[0].strip() if title and title in meta_title else ""
        if row.get("manufacturer"):
            row["manufacturer_source"] = "table"
            if meta_maker and meta_maker != row["manufacturer"]:
                flag(pid, "WARN", "manufacturer conflict", f"table {row['manufacturer']!r} vs metadata {meta_maker!r}", f.name)
        elif meta_maker:
            row["manufacturer"], row["manufacturer_source"] = meta_maker, "pdf_metadata"
            add("pdf_metadata", "Identity", "Manufacturer (PDF metadata Title)", meta_title, None, None, "", "manufacturer", None)
        else:
            flag(pid, "WARN", "manufacturer not stated", "no table row and no usable metadata title", f.name)

        # description facts
        claims, desc_num = [], defaultdict(list)
        for attr, raw, vmin, vmax, unit, col in description_facts(desc):
            if attr == "AI performance claim (description)":
                claims.append((vmin, unit, raw))
                add("description", "Description", attr, raw, vmin, vmax, unit, None, 1)
                continue
            if attr == "Device type (description)":
                if row.get("device_type"):
                    continue
                row["device_type"], row["device_type_source"] = raw, "description"
                col = "device_type"
            elif col in ("max_ethernet_gbps", "pcie_max_gen"):
                desc_num[col].append((vmin, raw, len(long)))
                add("description", "Description", attr, raw, vmin, vmax, unit, None, 1)
                continue
            elif col == "description_features":
                row[col] = f"{row[col]} | {raw}" if row.get(col) else raw
            elif col == "fp16_perf":
                row["fp16_perf"], row["fp16_tflops"] = raw, vmin
            elif col:
                row[col] = vmin if col == "price_usd" else raw
            add("description", "Description", attr, raw, vmin, vmax, unit, col, 1)
        for col, hits in desc_num.items():
            best = max(v for v, _, _ in hits)
            if row.get(col) is None:
                row[col] = best
                row["description_filled"] = ", ".join(filter(None, [row.get("description_filled"), col]))
                for v, raw, i in hits:
                    if v == best:
                        long[i]["catalog_column"] = col
                flag(pid, "INFO", "value from description", f"{col} = {best} (table has no row)", f.name)
            elif best > row[col]:
                flag(pid, "WARN", "description/table conflict", f"description {col} {best} > table {row[col]}", f.name)
        if row.get("device_type") and not row.get("device_type_source"):
            row["device_type_source"] = "table"
        if any(x["product_id"] == pid and x["attribute"].startswith("Related part number") for x in long):
            flag(pid, "INFO", "multiple P/N in description", "first P/N taken as the product's own; others refer to related SKUs", f.name)

        # perf claims -> basis + consistency
        if row.get("ai_tops") is not None:
            row["ai_tops_basis_source"] = "table" if row.get("ai_tops_basis") else "unstated"
        for v, metric, raw in claims:
            if metric == "FP4 TFLOPS":
                if v == row.get("fp4_tflops"):
                    q = re.search(r"\(([^)]*)\)", raw)
                    if q:
                        row["fp4_basis"] = q[1]
                else:
                    flag(pid, "WARN", "description/table conflict", f"description {raw!r} vs table fp4_tflops={row.get('fp4_tflops')}", f.name)
            elif v == row.get("ai_tops"):
                basis = raw.split(" ", 1)[1]
                if basis != "TOPS" and not row.get("ai_tops_basis"):
                    row["ai_tops_basis"], row["ai_tops_basis_source"] = basis, "description"
                elif row.get("ai_tops_basis") and row["ai_tops_basis_source"] == "table" and basis != "TOPS":
                    flag(pid, "INFO", "basis wording differs", f"table {row['ai_tops_basis']!r} vs description {raw!r}", f.name)
            elif v == row.get("ai_tops_super"):
                basis = raw.split(" ", 1)[1]
                if basis != "TOPS":
                    row["ai_tops_super_basis"] = basis
                flag(pid, "INFO", "description quotes Super mode", f"description {raw!r} = Super-mode value, not base", f.name)
            else:
                flag(pid, "WARN", "description/table conflict", f"description {raw!r} matches no TOPS value in table", f.name)
        products.append(row)
        check_description(row, desc, flag)

    # relationships
    by_name = {p["product_name"]: p["product_id"] for p in products}
    for p in products:
        if p.get("sdk_support") and (m := re.search(r"JetPack\s*([\d.]+)", p["sdk_support"])):
            p["jetpack"] = m[1]
        if p.get("compute_module"):
            if p["compute_module"] in by_name:
                p["compute_module_product_id"] = by_name[p["compute_module"]]
            else:
                flag(p["product_id"], "INFO", "module not in catalog", f"{p['compute_module']!r} has no datasheet in this set", p["source_file"])
    by_id = {p["product_id"]: p for p in products}
    for p in products:
        mod = by_id.get(p.get("compute_module_product_id"))
        for c in ("memory_gb", "ai_tops", "fp32_tflops") if mod else ():
            if p.get(c) is not None and mod.get(c) is not None and p[c] != mod[c]:
                basis = f" (system basis: {p.get('ai_tops_basis') or 'unstated'}; module basis: {mod.get('ai_tops_basis') or 'unstated'})" if c == "ai_tops" else ""
                flag(p["product_id"], "WARN", "system vs module mismatch",
                     f"{c}: system {p[c]} vs module {mod['product_id']} {mod[c]}{basis}; both as stated", p["source_file"])
    for p in products:
        quality_flags(p, flag)

    prod = pd.DataFrame(products).reindex(columns=[c for c, _, _ in COLUMNS])
    long = pd.DataFrame(long)
    for df, cols in ((prod, prod.columns), (long, ["page"])):
        for c in cols:  # whole-number float columns (float only because of blanks) -> nullable int
            s = df[c]
            if s.dtype == float and s.dropna().apply(float.is_integer).all():
                df[c] = s.astype("Int64")
    return files, prod, long, pd.DataFrame(flags)


def check_description(row, desc, flag):
    """Numbers repeated in the description must match the table (base or Super mode)."""
    src, pid = row["source_file"], row["product_id"]

    def chk(label, val, allowed):
        allowed = [a for a in allowed if a is not None]
        if not allowed:
            flag(pid, "INFO", "value only in description", f"{label} {val} (no table row)", src)
        elif val not in allowed:
            flag(pid, "WARN", "description/table conflict", f"description {label} {val} vs table {allowed}", src)
        elif len(allowed) > 1 and val == allowed[1] and allowed[0] != allowed[1]:
            flag(pid, "INFO", "description quotes Super mode", f"description {label} {val} = Super-mode value, not base", src)

    for m in re.finditer(rf"({NUM})\s*[–\-]\s*({NUM})\s*W\b", desc):
        v = (to_num(m[1]), to_num(m[2]))
        chk("power", v, [(row.get("power_min_w"), row.get("power_max_w")) if row.get("power_max_w") is not None else None,
                         (row.get("power_super_min_w"), row.get("power_super_max_w")) if row.get("power_super_max_w") is not None else None])
    for m in re.finditer(rf"({NUM})\s*GB/s", desc):
        chk("bandwidth GB/s", to_num(m[1]), [row.get("mem_bw_gbps"), row.get("mem_bw_super_gbps")])
    for m in re.finditer(r"(\d+)\s*GB\s+LPDDR", desc):
        chk("memory GB", to_num(m[1]), [row.get("memory_gb")])
    for m in re.finditer(rf"({NUM})(?: CUDA|-core \w+ GPU)", desc):
        chk("CUDA cores", to_num(m[1]), [row.get("cuda_cores")])


def quality_flags(p, flag):
    pid, src, dt = p["product_id"], p["source_file"], (p.get("device_type") or "")
    has = lambda c: p.get(c) is not None and p.get(c) == p.get(c)  # noqa: E731  (NaN-safe)
    if has("ai_tops") and not has("ai_tops_basis"):
        flag(pid, "WARN", "TOPS basis unstated", f"{p['ai_tops']} TOPS with no INT8/sparse/dense basis; not comparable", src)
    if not has("ai_tops") and not has("fp4_tflops"):
        alt = f"only {p['fp16_perf']}" if has("fp16_perf") else (f"only FP32 {p['fp32_tflops']} TFLOPS" if has("fp32_tflops") else "no AI performance figure")
        flag(pid, "WARN", "no TOPS figure", alt, src)
    if not has("ai_tops") and has("fp4_tflops"):
        flag(pid, "INFO", "FP4 only", f"{p['fp4_tflops']} FP4 TFLOPS, no TOPS figure; not comparable with INT8 TOPS", src)
    if has("ai_tops") and has("fp4_tflops"):
        flag(pid, "INFO", "two AI metrics", f"{p['ai_tops']} TOPS (basis unstated) and {p['fp4_tflops']} FP4 TFLOPS", src)
    if has("ai_tops") and "dGPU" in (p.get("description") or ""):
        flag(pid, "WARN", "TOPS may include dGPU", f"{p['ai_tops']} TOPS; description mentions dGPU, table does not say if included", src)
    if p.get("lifecycle") == "EOL":
        flag(pid, "WARN", "EOL product", "Lifecycle Status = EOL; do not recommend for new designs", src)
    elif not has("lifecycle"):
        flag(pid, "INFO", "lifecycle not stated", "blank; not assumed Active", src)
    if not has("memory_gb"):
        flag(pid, "WARN", "missing key spec", "memory_gb", src)
    if dt == "System-on-Module":
        for c in ("power_max_w", "mem_bw_gbps"):
            if not has(c):
                flag(pid, "WARN", "missing key spec", c, src)
    elif not has("op_temp_max_c"):
        flag(pid, "WARN", "missing key spec", "op_temp_min_c/op_temp_max_c (device operating temperature)", src)
    if not dt:
        flag(pid, "WARN", "device type not stated", "no Device Type row and no type wording in description", src)
    elif p.get("device_type_source") == "description":
        flag(pid, "INFO", "device type from description", f"{dt!r}", src)
    if p.get("manufacturer_source") == "pdf_metadata":
        flag(pid, "INFO", "manufacturer from PDF metadata", f"{p['manufacturer']!r}", src)
    if "Kit" in dt and has("form_factor"):
        flag(pid, "INFO", "form factor describes module", f"{p['form_factor']!r} is the module, not the kit", src)
    if has("module_family") and not has("compute_module") and dt not in ("System-on-Module", "Developer Kit", "Board Kit"):
        flag(pid, "INFO", "module variant not stated", f"family {p['module_family']!r}, exact module not stated", src)


def validate(files, prod, long, flags):
    print(f"PDFs found:            {len(files)}  (expected 20)")
    print(f"Products:              {len(prod)}  unique names: {prod['product_name'].nunique()}")
    print(f"specs_long rows:       {len(long)}  by source: {dict(Counter(long['source_kind']))}")
    no_page = long[(long.source_kind != "pdf_metadata") & long.page.isna()]
    print(f"Rows missing page:     {len(no_page)}   missing source_file: {long.source_file.isna().sum()}")
    dup = long.duplicated(["product_id", "attribute", "raw_value"]).sum()
    print(f"Duplicate (product, attribute, value) rows: {dup}")
    print("\nRows per product:")
    for pid, n in long.groupby("product_id").size().items():
        print(f"  {n:3d}  {pid}")
    print("\nNo TOPS figure:", ", ".join(prod[prod.ai_tops.isna()].product_id))
    print("TOPS basis unstated:", ", ".join(prod[prod.ai_tops.notna() & prod.ai_tops_basis.isna()].product_id))
    print("EOL:", ", ".join(prod[prod.lifecycle == "EOL"].product_id))
    print("\nFlags by severity/check:")
    for (sev, chk), n in flags.groupby(["severity", "check"]).size().items():
        print(f"  {sev:5s} {n:3d}  {chk}")
    errors = (flags.severity == "ERROR").sum() if len(flags) else 0
    ok = len(files) == 20 and len(prod) == 20 and prod.product_name.nunique() == 20 and len(no_page) == 0 and dup == 0 and errors == 0
    print(f"\nVALIDATION {'PASSED' if ok else 'FAILED'} ({errors} errors)")
    return ok


def data_dictionary(prod):
    rows = []
    for col, meaning, unit in COLUMNS:
        filled = prod[prod[col].notna()]
        by_type = Counter(filled.device_type.fillna("(type not stated)"))
        rows.append(dict(column=col, meaning=meaning, unit=unit, populated=f"{len(filled)}/{len(prod)}",
                         applies_to="; ".join(f"{t} ({n})" for t, n in by_type.most_common())))
    return pd.DataFrame(rows)


FILL = {"description": "FFF4CC", "pdf_metadata": "DDEBF7", "derived": "EDEDED"}  # table = no fill
NOT_SOURCED = {"product_id", "product_name", "source_file", "pages", "description", "description_filled"}
SAME_SOURCE = {"dimensions_raw": "dim1_mm", "fp16_tflops": "fp16_perf", "jetpack": "sdk_support"}

READ_ME = [
    ("NVIDIA Marketplace product catalog", "Built from 20 datasheet PDFs by ingest.py. No LLM or AI calls."),
    ("", ""),
    ("Sheet", "What it is for"),
    ("products", "One row per product, typed columns. Use it to filter and compare."),
    ("specs_long", "One row per extracted value: raw text, parsed number, unit, source_file, page."),
    ("data_dictionary", "Meaning and unit of each products column, and how many products have it."),
    ("qa_flags", "Caveats the pipeline found: unstated TOPS basis, EOL, conflicts between datasheets..."),
    ("", ""),
    ("How to read products", ""),
    ("Hover a cell", "The note shows the datasheet file, page and original text for that value."),
    ("No colour", "Value from the datasheet's spec table."),
    ("Yellow", "Value from the datasheet's description paragraph (used only when the table has none)."),
    ("Blue", "Value from the PDF's document properties (manufacturer only); no page number."),
    ("Grey", "Derived by a rule from other values (e.g. compute_module_product_id links a system to its module); see the *_source columns."),
    ("Blank", "Not stated in the datasheet. Never 0, No or Active."),
    ("", ""),
    ("Comparing AI performance", "Compare ai_tops only between rows with the same ai_tops_basis."),
    ("Temperatures", "op_temp_* is the ambient range; module_ttp_max_c and module_tj_max_c are module limits."),
]


def annotate_products(ws, prod, long):
    """Source note on every filled products cell, coloured by where the value came from."""
    src = defaultdict(list)
    for r in long.dropna(subset=["catalog_column"]).itertuples():
        for col in str(r.catalog_column).split(","):
            src[(r.product_id, col.strip())].append(r)
    for r in long[long.attribute == "AI performance claim (description)"].itertuples():
        for col in ("ai_tops_basis", "ai_tops_super_basis", "fp4_basis"):  # basis parsed from the claim text
            src.setdefault((r.product_id, col), [r])
    for i, row in enumerate(prod.itertuples(index=False), 2):
        for j, col in enumerate(prod.columns, 1):
            if col in NOT_SOURCED or col.endswith("_source") or pd.isna(getattr(row, col)):
                continue
            rows = src.get((row.product_id, SAME_SOURCE.get(col, col)))
            if rows:
                kind = "description" if all(r.source_kind == "description" for r in rows) else rows[0].source_kind
                text = "\n".join(f'{r.source_file}, {"p. " + str(int(r.page)) if pd.notna(r.page) else "PDF metadata"}'
                                 f'\n"{r.raw_value}" ({r.source_kind})' for r in rows[:3])
            else:
                kind, text = "derived", "Derived by a rule from other values in this row (see the *_source columns)."
            cell = ws.cell(i, j)
            if kind in FILL:
                cell.fill = PatternFill("solid", fgColor=FILL[kind])
            cell.comment = Comment(text, "ingest.py", width=320, height=60 + 40 * min(len(rows or []), 3))


def write(path, sheets):
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        pd.DataFrame(READ_ME).to_excel(xw, sheet_name="read_me", index=False, header=False)
        rm = xw.sheets["read_me"]
        rm["A1"].font = Font(bold=True, size=14)
        for r in (3, 9):
            rm.cell(r, 1).font = rm.cell(r, 2).font = Font(bold=True)
        for r, kind in ((12, "description"), (13, "pdf_metadata"), (14, "derived")):
            rm.cell(r, 1).fill = PatternFill("solid", fgColor=FILL[kind])
        rm.column_dimensions["A"].width, rm.column_dimensions["B"].width = 28, 100
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name, index=False)
            ws = xw.sheets[name]
            ws.freeze_panes = "C2" if name == "products" else "A2"
            ws.auto_filter.ref = ws.dimensions
            for c in ws[1]:
                c.font = Font(bold=True, color="FFFFFF")
                c.fill = PatternFill("solid", fgColor="76B900")
            for i, col in enumerate(df.columns, 1):
                width = max([len(str(col))] + [len(str(v)) for v in df[col].head(200)])
                ws.column_dimensions[get_column_letter(i)].width = min(max(width + 2, 8), 60)
        annotate_products(xw.sheets["products"], sheets["products"], sheets["specs_long"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", default="../datasheets")
    ap.add_argument("--output", default="catalog.xlsx")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    selfcheck()
    print("Unit parser self-check: OK\n")
    files, prod, long, flags = build(a.input)
    ok = validate(files, prod, long, flags)
    write(a.output, {"products": prod, "specs_long": long,
                     "data_dictionary": data_dictionary(prod), "qa_flags": flags})
    print(f"Wrote {a.output}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
