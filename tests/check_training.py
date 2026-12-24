"""Extra assertions requiring the optional training dependencies."""

import unittest

import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter

from clock.evaluation import products
from clock.features import D, E


class Training(unittest.TestCase):
    def test_km_ties(self):
        df = pd.DataFrame({D: [1, 1, 3, 4] * 50, E: [1, 0, 1, 0] * 50})
        curves = products(df)
        km = KaplanMeierFitter().fit(df[D], df[E])
        np.testing.assert_allclose(curves["s"][:5], km.predict(range(5)))
        self.assertAlmostEqual(curves["g"][1], 2 / 3)
        self.assertEqual(curves["end"], 3)

    def test_censoring_only(self):
        df = pd.DataFrame({D: [10] * 100, E: [0] * 100})
        curves = products(df)
        self.assertTrue((curves["s"] == 1).all())
        self.assertEqual(curves["end"], 9)
