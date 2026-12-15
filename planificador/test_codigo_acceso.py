import unittest
from unittest.mock import patch

from codigo_acceso import LoginAttempts, decode, encode, revocation_until
from servidor import ApiError, Handler
from types import SimpleNamespace


class PersonalCodeTests(unittest.TestCase):
    def setUp(self):
        self.password = 'A' * 40
        self.email = 'test@trofeu.example.invalid'
        self.code = encode(self.email, self.password)

    def test_roundtrip_and_reject_invalid_codes(self):
        self.assertEqual(decode(self.code), (self.email, self.password))
        for bad in ('123456', self.code.replace('T1.', 'T0.'), self.code[:-35], 'x' * 451):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                decode(bad)

    def test_attempts_are_bounded_and_reset(self):
        limits = LoginAttempts()
        self.assertTrue(all(limits.admit('one', 0) for _ in range(5)))
        self.assertFalse(limits.admit('one', 59))
        self.assertTrue(limits.admit('two', 59))
        self.assertTrue(limits.admit('one', 60))
        limits.success('two')
        self.assertTrue(limits.admit('two', 60))

    def test_global_window_caps_rotating_selectors(self):
        limits = LoginAttempts()
        self.assertTrue(all(limits.admit(str(i), 0) for i in range(90)))
        self.assertFalse(limits.admit('fresh', 59))
        self.assertTrue(limits.admit('fresh', 60))

    def test_rotation_invalidates_old_code_in_login_flow(self):
        current = self.password
        def provider(path, body):
            if body['password'] != current:
                raise ApiError(401, 'Credenciales inválidas.')
            return {'user':{'id':'same-user'},'access_token':'fixture',
                    'token_type':'bearer','expires_in':3600}

        body = {'code':self.code}
        fake = SimpleNamespace(
            body=lambda: body,
            server=SimpleNamespace(auth_url='test',integrated=True,personal_login=True,
                                   db_path='test',personal_login_trial=False,login_attempts=LoginAttempts()),
            supabase_auth=provider,
            json=lambda value: value,
        )
        with patch('servidor.connect') as connect:
            connect.return_value.__enter__.return_value.execute.return_value=[{'role':'field_operator'}]
            self.assertEqual(Handler.login(fake)['user']['id'],'same-user')
            current = 'B' * 40
            with self.assertRaises(ApiError) as error:
                Handler.login(fake)
            self.assertEqual(error.exception.status,401)
            body['code'] = encode(self.email,current)
            self.assertEqual(Handler.login(fake)['user']['id'],'same-user')

    def test_revocation_covers_full_provider_lifetime(self):
        import base64
        claims = base64.urlsafe_b64encode(b'{"exp": 4600}').decode().rstrip('=')
        self.assertEqual(revocation_until(f'x.{claims}.y', 1000), 4660)
        self.assertEqual(revocation_until('invalid', 1000), 87400)

    def test_only_operational_roles_use_code(self):
        identity = 'fixture-id'
        for role in ('admin', 'field_operator', 'superadmin', 'competition', 'communication', 'advertising', None):
            for with_code in (True, False):
                with self.subTest(role=role, with_code=with_code):
                    fake = SimpleNamespace(
                        body=lambda: {'code': self.code} if with_code else {'email': self.email,'password': self.password},
                        server=SimpleNamespace(auth_url='test',integrated=True,personal_login=True,
                                               db_path='test',personal_login_trial=False,login_attempts=LoginAttempts()),
                        supabase_auth=lambda path, body: {'user':{'id':identity},'access_token':'fixture',
                                                         'token_type':'bearer','expires_in':3600},
                        json=lambda value: value,
                    )
                    with patch('servidor.connect') as connect:
                        db = connect.return_value.__enter__.return_value
                        db.execute.return_value = [] if role is None else [{'role':role}]
                        if role is not None and with_code == (role in ('admin','field_operator')):
                            self.assertEqual(Handler.login(fake)['user']['id'], identity)
                        else:
                            with self.assertRaises(ApiError) as error:
                                Handler.login(fake)
                            self.assertEqual(error.exception.status, 401)


if __name__ == '__main__':
    unittest.main()
