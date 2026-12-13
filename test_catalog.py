"""Golden checks on the committed catalog.xlsx. Each expected value was checked by hand against the datasheet PDF.

    python test_catalog.py        (or: pytest test_catalog.py)

Runs without the PDFs. After re-running ingest.py, run this to catch a regression in the values that matter
most in the demo.
"""
from pathlib import Path

import openpyxl
import pandas as pd

XLSX = Path(__file__).with_name("catalog.xlsx")
SHEETS = pd.read_excel(XLSX, sheet_name=None)
P = SHEETS["products"].set_index("product_id")
LONG = SHEETS["specs_long"]


def v(pid, col):
    return P.at[pid, col]


def test_shape():
    assert list(SHEETS) == ["read_me", "products", "specs_long", "data_dictionary", "qa_flags"]
    assert len(P) == 20 and P.product_name.is_unique


def test_lifecycle_eol_active_and_blank():
    lc = P.set_index("product_name").lifecycle
    assert set(lc[lc == "EOL"].index) == {"NRU-120S", "Jetson TX2", "reComputer Industrial J2012"}
    assert set(lc[lc == "Active"].index) == {"AIB-MN33-S1", "EAC-2100"}
    assert lc.isna().sum() == 15  # blank = not stated, never "Active"


def test_orin_nx_16gb_power_base_vs_super():
    pid = "nvidia_jetson_orin_nx_16gb"
    assert (v(pid, "power_min_w"), v(pid, "power_max_w")) == (10, 25)
    assert (v(pid, "power_super_min_w"), v(pid, "power_super_max_w")) == (10, 40)


def test_tops_basis_kept_separate():
    assert v("nvidia_jetson_agx_orin_64gb", "ai_tops") == 275
    assert v("nvidia_jetson_agx_orin_64gb", "ai_tops_basis") == "INT8 TOPS (sparse)"
    assert v("nvidia_jetson_agx_orin_64gb", "ai_tops_basis_source") == "description"
    thor = "nvidia_jetson_agx_thor_t5000"
    assert (v(thor, "ai_tops"), v(thor, "fp4_tflops")) == (1035, 2070)
    assert pd.isna(v(thor, "ai_tops_basis"))  # not stated, must not be guessed
    assert v("nvidia_igx_orin_700", "ai_tops") == 1705


def test_partner_systems():
    vecow, aetina = "vecow_eac_2100", "aetina_aib_mn33_s1"
    assert (v(vecow, "power_input_min_v"), v(vecow, "power_input_max_v")) == (9, 50)
    assert (v(vecow, "op_temp_min_c"), v(vecow, "op_temp_max_c")) == (-20, 65)
    assert v(vecow, "cooling") == "Fanless" and v(vecow, "gmsl_camera_inputs") == 4 and v(vecow, "poe_ports") == 2
    assert v(vecow, "shock_rating").startswith("MIL-STD-810G, Method 516.7")
    assert (v(aetina, "power_input_min_v"), v(aetina, "power_input_max_v")) == (12, 24)
    assert v(aetina, "max_power_consumption_w") == 78 and pd.isna(v(aetina, "cooling"))
    assert v("neousys_nru_120s", "ai_tops") == 22


def test_dev_kit_temperature_and_price():
    kit = "nvidia_jetson_orin_nano_super_developer_kit"
    assert (v(kit, "op_temp_min_c"), v(kit, "op_temp_max_c")) == (0, 35)
    assert v(kit, "price_usd") == 249
    assert P.price_usd.notna().sum() == 1  # the only price in any datasheet


def test_zero_only_where_printed():
    assert v("nvidia_jetson_nano", "tensor_cores") == 0 and v("nvidia_jetson_tx2", "tensor_cores") == 0
    assert pd.isna(v("nvidia_jetson_agx_thor_t5000", "tensor_cores"))


def test_every_value_has_a_source():
    assert LONG.source_file.notna().all()
    assert LONG[LONG.source_kind != "pdf_metadata"].page.notna().all()
    ws = openpyxl.load_workbook(XLSX)["products"]
    header = [c.value for c in ws[1]]
    skip = {"product_id", "product_name", "source_file", "pages", "description", "description_filled"}
    missing = [(ws.cell(c.row, 1).value, header[c.column - 1]) for row in ws.iter_rows(min_row=2) for c in row
               if c.value is not None and c.comment is None
               and header[c.column - 1] not in skip and not header[c.column - 1].endswith("_source")]
    assert not missing, f"products cells without a source note: {missing[:5]}"


if __name__ == "__main__":
    tests = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"\n{len(tests)} checks passed")
