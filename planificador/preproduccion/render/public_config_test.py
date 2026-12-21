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


class RenderOriginConfiguration(unittest.TestCase):
    def test_exact_alias_and_same_origin_for_writes(self):
        # Exercise the actual beginning of PrivateHandler.dispatch without a DB.
        import types
        from urllib.parse import urlsplit

        class Rejected(Exception):
            pass

        class Handler:
            def preview_origin_for_host(self, host):
                return self.server.preview_origin

        cls = next(node for node in parsed.body if isinstance(node, ast.ClassDef) and node.name == 'PrivateHandler')
        funcs = [node for node in cls.body if node.name in ('preview_origin_for_host', 'dispatch')]
        del funcs[1].body[6:]
        cls.body = funcs
        scope = {'Handler': Handler, 'ApiError': Rejected, 'urlsplit': urlsplit}
        exec(compile(ast.Module(body=[cls], type_ignores=[]), str(path), 'exec'), scope)
        handler = scope['PrivateHandler']()
        handler.path = '/sandbox/auth/v1/token'
        canonical = 'https://trofeu-ibiza-preproduccion.onrender.com'
        official = 'https://app.trofeuibiza.com'
        handler.server = types.SimpleNamespace(preview_origin=canonical)
        for actual, origin in ((canonical, canonical), (official, official)):
            handler.headers = {'Host': urlsplit(actual).netloc, 'Origin': origin}
            handler.dispatch('POST')
        for actual, origin in ((official, canonical), (canonical, official), (official, ''), (official+'.invalid.test', official)):
            handler.headers = {'Host': urlsplit(actual).netloc, 'Origin': origin}
            with self.assertRaises(Rejected):
                handler.dispatch('POST')
        handler.server.preview_origin = 'https://fixture.onrender.com'
        handler.headers = {'Host': urlsplit(official).netloc, 'Origin': official}
        with self.assertRaises(Rejected):
            handler.dispatch('POST')


if __name__ == '__main__':
    unittest.main()
