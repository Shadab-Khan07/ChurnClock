import unittest

from streamlit.testing.v1 import AppTest

from clock.predict import ROOT


class Pages(unittest.TestCase):
    def test_navigation_and_controls(self):
        a = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        for i in [0, 1, 2, 3, 4, 5, 0]:
            a.button(key=f"nav{i}").click().run()
            if i == 1:
                a.selectbox[0].set_value(7).run()
                a.number_input[0].set_value(820).run()
                self.assertTrue(any("Support ends" in w.value for w in a.warning))
            if i == 2:
                a.checkbox[0].check().run()
                self.assertEqual(len(a.dataframe[0].value), 8)
            if i == 3:
                for name in ["Overall", "Auto-renew", "Plan duration"]:
                    a.radio[0].set_value(name).run()
                    self.assertFalse(a.exception)
            if i == 4:
                for name in a.radio[0].options:
                    a.radio[0].set_value(name).run()
                    self.assertFalse(a.exception)
                a.radio[1].set_value("90").run()
            self.assertFalse(a.exception)
            self.assertFalse(a.error)
