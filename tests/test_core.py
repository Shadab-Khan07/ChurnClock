import io
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from clock.predict import (
    FIELDS,
    HORIZONS,
    ROOT,
    batch,
    csv_bytes,
    load,
    predict,
    tier,
    trajectory,
)


def inputs(*rows):
    return (",".join(FIELDS) + "\n" + "\n".join(rows)).encode()


class Scoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = [
            load(p)
            for p in [ROOT / "demo/model.json", ROOT / "private/model.json"]
            if p.exists()
        ]

    def test_full_catalog_and_boundaries(self):
        for m in self.models:
            for code, key in m["mapping"].items():
                args = list(map(int, code.split("/")))
                s = m["segments"][key]["s"]
                for t in (
                    0,
                    1,
                    30,
                    90,
                    180,
                    365,
                    len(s) - 91,
                    len(s) - 31,
                    len(s) - 30,
                    len(s) - 1,
                    820,
                ):
                    z = predict(m, *args, t)
                    y = trajectory(m, *args, t)
                    if t < len(s):
                        self.assertEqual(y[0], 1)
                        self.assertTrue(all(0 <= b <= a <= 1 for a, b in zip(y, y[1:])))
                    else:
                        self.assertFalse(y)
                    self.assertEqual(
                        z["median"],
                        next((i for i, a in enumerate(y) if a <= 0.5), None),
                    )
                    for h in HORIZONS:
                        self.assertEqual(
                            z["risk"][h],
                            1 - s[t + h] / s[t] if t + h < len(s) else None,
                        )
                    for method in ["Cox PH", "Pooled KM"]:
                        comp = trajectory(m, *args, t, method)
                        self.assertTrue(
                            all(0 <= b <= a <= 1 for a, b in zip(comp, comp[1:]))
                        )

    def test_thresholds(self):
        self.assertEqual(
            [tier(p) for p in [0, 0.099, 0.1, 0.299, 0.30, 1, None]],
            ["Low", "Low", "Medium", "Medium", "High", "High", "Unscored"],
        )

    def test_manual_batch_and_export(self):
        raw = (ROOT / "examples/synthetic_customers.csv").read_bytes()
        for m in self.models:
            table = batch(m, raw)
            self.assertTrue(table.risk_30d.is_monotonic_decreasing)
            self.assertEqual(len(table), 8)
            self.assertTrue(table.status.eq("OK").all())
            out = pd.read_csv(io.BytesIO(csv_bytes(table)))
            for row in pd.read_csv(io.BytesIO(raw)).itertuples(index=False, name=None):
                k, *args, usd = row
                z = predict(m, *args)
                rec = out.set_index("customer_id").loc[k]
                for h in HORIZONS:
                    self.assertAlmostEqual(rec[f"risk_{h}d"], z["risk"][h], 7)
                self.assertEqual(round(z["risk"][30] * usd, 2), rec.exposure_usd)

    def test_invalid_rows(self):
        for m in self.models:
            b = batch(
                m,
                inputs(
                    "a,30,,1,90,10",
                    "b,30,149,2,3,0",
                    "c,30,149,0,-1,5",
                    "d,30,149,0,2,NaN",
                    "=2+2,30,149,0,3,8",
                    "a,999,1,0,3,0",
                    "q,3",
                    "e,30,0,1,2.5,5",
                ),
            )
            self.assertTrue(b.status.eq("Invalid").all())
            self.assertTrue(b.priority.isna().all())
            self.assertNotIn(b"=2+2", csv_bytes(b))

    def test_partial_duplicates_late(self):
        for m in self.models:
            t = m["segments"]["30/149/1"]["end"] - 30
            b = batch(
                m, inputs(f"a,30,149,1,{t},8", "a,30,149,1,0,4", "b,30,149,1,820,9")
            )
            self.assertEqual(list(b.status), ["Partial", "Invalid", "Unsupported"])
            self.assertTrue(b.risk_60d.isna().all())

    def test_schema(self):
        for raw in [
            b"",
            b"\xff",
            inputs(),
            inputs('"bad'),
            b"a,b,c",
            b"x" * 2000001,
            inputs(*(["a,30,149,1,0,1"] * 10001)),
        ]:
            with self.assertRaises(ValueError):
                batch(self.models[0], raw)

    def test_validation_selection(self):
        for m in self.models:
            v = m["validation"]["models"]
            self.assertEqual(min(v, key=lambda k: v[k]["IBS"]), m["selected"])
            for x in m["tests"].values():
                self.assertLessEqual(x["n"], x["eligible"])
                self.assertEqual(sum(v[0] for v in x["tiers"].values()), x["n"])
                self.assertEqual(x["models"]["Pooled KM"]["C"], 0.5)

    def test_corruption(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "model.json"
            m = json.loads((ROOT / "demo/model.json").read_text(encoding="utf8"))
            m["segments"]["30/149/1"]["s"][5] = 2
            target.write_text(json.dumps(m))
            with self.assertRaises(ValueError):
                load(target)

    def test_boundary_errors(self):
        for args in [
            [30, 149, 1, -1],
            [30, 149, 1, 821],
            [30, 149, 2, 0],
            [30, 149, 1, 3.2],
            [999, 0, 1, 0],
        ]:
            with self.assertRaises(ValueError):
                predict(self.models[0], *args)
