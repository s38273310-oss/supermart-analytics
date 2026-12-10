"""Data loading and cleaning tests. Expected values are computed independently with plain pandas."""
import io

import pandas as pd
import pytest

from utils.config import resolve_data_path
from utils.data_cleaning import DataValidationError, clean_dataset, parse_order_dates
from utils.data_loader import load_dataset, load_raw


@pytest.fixture(scope="module")
def loaded():
    return load_dataset()


def test_csv_exists():
    assert resolve_data_path().exists()


def test_all_9994_records_accounted_for(loaded):
    raw, res = loaded
    assert len(raw) == 9994
    assert len(res.data) + len(res.rejected) == len(raw)
    assert res.report["reconciles"]
    assert len(res.data) == 9994


def test_raw_is_not_modified(loaded):
    raw, _ = loaded
    assert list(raw.columns)[:3] == ["Order ID", "Customer Name", "Category"]
    assert raw["Order Date"].iloc[0] == "11-08-2017"          # still the original text
    assert raw["Sales"].dtype == object or str(raw["Sales"].dtype).startswith("str")


def test_dataset_constraints(loaded):
    _, res = loaded
    r = res.report
    assert (r["n_categories"], r["n_sub_categories"], r["n_cities"]) == (7, 23, 24)
    assert r["states"] == ["Tamil Nadu"]
    assert r["region_counts"]["North"] == 1
    assert r["duplicate_rows"] == 0 and r["duplicate_order_ids"] == 0
    assert all(v == 0 for v in r["missing_by_column"].values())


def test_date_parsing_is_month_first():
    s = pd.Series(["11-08-2017", "1/3/2017", "12/31/2016", "06-12-2017"])
    d = parse_order_dates(s)
    assert list(d.dt.strftime("%Y-%m-%d")) == ["2017-11-08", "2017-01-03", "2016-12-31", "2017-06-12"]


def test_every_date_parses_and_range(loaded):
    raw, res = loaded
    assert res.data["Order Date"].notna().all()
    assert res.data["Order Date"].min() == pd.Timestamp("2015-01-03")
    assert res.data["Order Date"].max() == pd.Timestamp("2018-12-30")
    assert res.report["date_evidence"]["first_part_gt_12"] == 0


def test_date_features(loaded):
    d = loaded[1].data
    assert (d["Year"] == d["Order Date"].dt.year).all()
    assert d["Quarter"].isin(["Q1", "Q2", "Q3", "Q4"]).all()
    assert d["Month"].between(1, 12).all()
    assert d["Discount Band"].notna().all()


def test_missing_column_raises():
    bad = io.StringIO("Order ID,Sales\nOD1,10\n")
    with pytest.raises(DataValidationError):
        load_dataset(bad)


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_raw("/nonexistent/file.csv")


def test_bad_rows_are_quarantined_not_dropped():
    raw = load_raw().head(5).copy()
    raw.loc[0, "Sales"] = "abc"
    raw.loc[1, "Order Date"] = "not a date"
    res = clean_dataset(raw)
    assert len(res.rejected) == 2
    assert len(res.data) + len(res.rejected) == 5


def test_input_frame_unchanged_by_cleaning():
    raw = load_raw().head(20)
    before = raw.copy(deep=True)
    clean_dataset(raw)
    pd.testing.assert_frame_equal(raw, before)
