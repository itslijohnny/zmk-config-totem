"""Regression checks and negative controls for the static DTS validator."""
import pathlib
import re
import subprocess
import unittest

from validate_keymap import ROOT, bindings, nodes, validate


class KeymapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / 'config/totem.keymap').read_text()

    def test_draft_is_valid(self):
        self.assertEqual(validate(self.text)['errors'], [])

    def test_matrix_has_38_positions(self):
        dtsi = (ROOT / 'config/boards/shields/totem/totem.dtsi').read_text()
        matrix = re.search(r'map\s*=\s*<(.*?)>', dtsi, re.S)
        assert matrix is not None
        self.assertEqual(len(re.findall(r'RC\(\d,\d\)', matrix[1])), 38)

    def test_original_checkout_fails_binding_validation(self):
        original = subprocess.check_output(['git', 'show', 'a60ac60fbb61102f3e43e73493f4de4828d64cd5:config/totem.keymap'], cwd=ROOT, text=True)
        counts = validate(original)['layer_counts']
        self.assertEqual(list(counts.values()), [37, 37, 37, 36, 37, 37])
        self.assertTrue(validate(original)['errors'])

    def test_missing_binding_is_detected(self):
        broken = self.text.replace('&kp Q ', '', 1)
        self.assertTrue(any('37 bindings' in error for error in validate(broken)['errors']))

    def test_bad_position_is_detected(self):
        broken = self.text.replace('key-positions = <1 0>', 'key-positions = <38 0>')
        self.assertTrue(any('out of range' in error for error in validate(broken)['errors']))

    def test_layer_overlap_is_detected(self):
        broken = self.text.replace('layers = <0 1 2 3 5>', 'layers = <0 1 2 3 4 5>')
        self.assertEqual(len(validate(broken)['combo_collisions']), 2)

    def test_unreachable_sys_is_detected(self):
        broken = self.text.replace('&mo 5', '&none')
        self.assertTrue(any('reachability' in error for error in validate(broken)['errors']))

    def test_thumb_muscle_memory_both_bases(self):
        layers = nodes(self.text, 'keymap')
        for name, backspace in [('base_layer', '&ltm2 2 0'), ('qwert_layer', '&ltm 2 BACKSPACE')]:
            self.assertEqual(bindings(layers[name])[32:], ['&ltm 4 ESCAPE', '&ltm 2 SPACE', '&ltm 3 TAB', '&ltm 3 ENTER', backspace, '&mo 5'])

    def test_no_custom_behaviors(self):
        self.assertFalse((ROOT / 'config/behaviors/num_word.dtsi').exists())
        self.assertNotIn('behavior-num-word', self.text)

    def test_versions_pinned(self):
        self.assertIn('revision: v0.3.0', (ROOT / 'config/west.yml').read_text())
        self.assertIn('build-user-config.yml@v0.3.0', (ROOT / '.github/workflows/build.yml').read_text())


if __name__ == '__main__':
    unittest.main()
