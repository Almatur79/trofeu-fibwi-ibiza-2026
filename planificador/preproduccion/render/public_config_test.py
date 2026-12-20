"""Exercise the pure configuration gate without loading database dependencies."""
import ast
import pathlib
import unittest

path = pathlib.Path(__file__).with_name('servicio.py')
parsed = ast.parse(path.read_text(encoding='utf-8'))
function = next(node for node in parsed.body if isinstance(node, ast.FunctionDef) and node.name == 'spectator_flags')
namespace = {}
exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), 'exec'), namespace)
flags = namespace['spectator_flags']


class PublicConfiguration(unittest.TestCase):
    def test_explicit_and_default_modes(self):
        for env, expected in (
            ({}, []),
            ({'TROFEU_PUBLIC_VIEW': 'off'}, []),
            ({'TROFEU_PUBLIC_VIEW': 'on', 'TROFEU_PUBLIC_UNTIL': '2026-12-30T00:00:00Z'},
             ['-render-public-view','-render-public-until','2026-12-30T00:00:00Z']),
            ({'TROFEU_PUBLIC_VIEW': 'on', 'TROFEU_PUBLIC_UNTIL': '2026-12-30T00:00:00Z', 'TROFEU_PUBLIC_SQUADS': 'on'},
             ['-render-public-view','-render-public-until','2026-12-30T00:00:00Z','-render-public-squads']),
        ):
            with self.subTest(env=env):
                self.assertEqual(flags(env), expected)

    def test_reject_ambiguous_values(self):
        for env in (
            {'TROFEU_PUBLIC_VIEW': 'invalid'},
            {'TROFEU_PUBLIC_VIEW': 'on'},
            {'TROFEU_PUBLIC_UNTIL': '2026-12-30T00:00:00Z'},
            {'TROFEU_PUBLIC_SQUADS': 'on'},
            {'TROFEU_PUBLIC_VIEW': 'on', 'TROFEU_PUBLIC_SQUADS': 'invalid'},
        ):
            with self.subTest(env=env), self.assertRaises(ValueError):
                flags(env)


if __name__ == '__main__':
    unittest.main()
