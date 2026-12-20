"""Release-only analytics and Streamlit interaction checks."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from synthetic_demo import CATEGORIES, STORES, analyze, breakdown, examples


@pytest.mark.parametrize("store", ["All", *STORES])
@pytest.mark.parametrize("category", ["All", *CATEGORIES])
def test_sql_matches_fixture(store, category):
    rows = [x for x in examples() if store in ("All", x[0]) and category in ("All", x[1])]
    result = analyze(store, category)
    assert result.reviews.sum() == len(rows)
    assert result.satisfied.sum() == sum(r[3] >= 4 for r in rows)
    assert result.flagged.sum() == sum(r[4] is not None for r in rows)
    assert result.stars.sum() == sum(r[3] for r in rows)
    assert breakdown(result, "month").month.tolist() == list(range(1, 7))


def test_bound_filter():
    assert analyze("unknown'").empty


def test_demo_filter_and_reset():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60)
    app.run()
    assert not app.exception
    assert len(app.metric) == 4
    initial = [m.value for m in app.metric]
    app.selectbox[0].select(STORES[0])
    app.selectbox[1].select(CATEGORIES[1]).run()
    assert not app.exception
    assert app.metric[0].value == str(analyze(STORES[0], CATEGORIES[1]).reviews.sum())
    app.button[0].click().run()
    assert not app.exception
    assert [m.value for m in app.metric] == initial
    assert all(s.value == "All" for s in app.selectbox)


def test_cloud_runtime():
    import tomllib

    root = Path(__file__).resolve().parents[1]
    demo = (root / "requirements-demo.txt").read_text().splitlines()
    assert (root / "requirements.txt").read_text().splitlines() == demo
    assert {item.split("==")[0] for item in demo} == {"streamlit", "pandas"}
    config = tomllib.loads((root / ".streamlit/config.toml").read_text())
    assert not {"address", "port"}.intersection(config.get("server", {}))
    assert not any((root / name).exists() for name in ("uv.lock", "Pipfile", "environment.yml", "pyproject.toml"))


def test_demo_disclosure_and_kpis():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=90)
    app.run()
    assert not app.exception
    assert any("fictional" in item.value for item in app.markdown)
    for store, category in [("All", "All"), (STORES[1], CATEGORIES[2])]:
        app.selectbox[0].select(store)
        app.selectbox[1].select(category).run()
        assert not app.exception
        sample = [r for r in examples() if store in ("All", r[0]) and category in ("All", r[1])]
        count = len(sample)
        assert [m.value for m in app.metric] == [
            f"{count:,}",
            f"{sum(r[3] for r in sample) / count:.2f} / 5",
            f"{100 * sum(r[3] >= 4 for r in sample) / count:.1f}%",
            str(sum(r[4] is not None for r in sample)),
        ]
        assert len(app.dataframe) == 2
        assert app.dataframe[1].value["Reviews"].sum() == count
