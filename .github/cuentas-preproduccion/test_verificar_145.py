"""Regression for the iPhone-friendly JSON secret, using only synthetic credentials."""
import base64
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from uuid import UUID

import verificar_145 as runner


def sample(with_codes=True):
    rows=[]
    for i,pitch in enumerate([*runner.APP_FIELDS,None,None]):
        email=f'operador{i}@fixture.invalid'
        password=f'Fixture_{i:02}_'+'x'*32
        row={'role':'field_operator' if pitch else 'admin','pitch_id':pitch}
        if with_codes:
            row.update(code=runner.encode(email,password))
        else:
            row.update(email=email,password=password,user_id=str(UUID(int=i+1)))
        rows.append(row)
    return rows


class SecretTests(unittest.TestCase):
    def test_multiline_export_masks_codes_and_components(self):
        rows=sample()
        with patch.object(runner,'mask') as mask:
            invitation,accounts=runner.config('fixture-invitation\r\n'+json.dumps(rows,indent=2))
        self.assertEqual(invitation,'fixture-invitation')
        self.assertEqual(len(accounts),11)
        masked={item.args[0] for item in mask.call_args_list}
        for row in rows:
            self.assertTrue({row['code'],*runner.decode(row['code'])}<=masked)

    def test_accepts_utf8_marker_and_copied_json_fence(self):
        payload=json.dumps(sample(),indent=2)
        for text in ('\ufeff'+payload,'```json\n'+payload+'\n```'):
            _,accounts=runner.config('fixture-invitation\r\n'+text)
            self.assertEqual(len(accounts),11)

    def test_original_export_derives_codes_and_keeps_identity(self):
        rows=sample(False)
        _,accounts=runner.config('fixture-invitation\n'+json.dumps(rows))
        for row,account in zip(rows,accounts):
            self.assertEqual(account['uid'],row['user_id'])
            self.assertEqual(account['code'],runner.encode(row['email'],row['password']))

    def test_rejects_duplicate_identity_and_wrong_fields(self):
        for mutation in ('duplicate','wrong field'):
            rows=sample()
            if mutation=='duplicate':
                rows[1]['code']=rows[0]['code']
            else:
                rows[1]['pitch_id']=rows[0]['pitch_id']
            with self.assertRaises(runner.CheckFailed):
                runner.config('fixture-invitation\n'+json.dumps(rows))

    def test_invalid_input_never_reaches_network_or_logs_payload(self):
        output=StringIO()
        with (patch.dict(os.environ,{'TROFEU_PREPROD_145_TEST_INPUT':'fixture-invitation\n{bad-fixture'}),
             patch.object(runner,'http') as request,redirect_stdout(output),redirect_stderr(output)):
            with self.assertRaisesRegex(runner.CheckFailed,'no es JSON válido'):
                runner.main()
        request.assert_not_called()
        self.assertEqual(output.getvalue(),'')

    def test_encrypted_export_decrypts_without_plaintext_files(self):
        phrase='Synthetic long phrase for isolated regression'
        for with_codes in (True,False):
            with tempfile.TemporaryDirectory() as home:
                command=['gpg','--homedir',home,'--batch','--pinentry-mode','loopback',
                         '--passphrase',phrase,'--symmetric','--cipher-algo','AES256']
                encrypted=subprocess.run(command,input=json.dumps(sample(with_codes)).encode(),
                                         capture_output=True,check=True).stdout
            encoded=base64.encodebytes(encrypted).decode()
            invitation,accounts=runner.encrypted_config('fixture-invitation\n'+phrase,encoded)
            self.assertEqual(invitation,'fixture-invitation')
            self.assertEqual(len(accounts),11)
            with self.assertRaisesRegex(runner.CheckFailed,'No se pudo descifrar'):
                runner.encrypted_config('fixture-invitation\nwrong phrase',encoded)

    def test_rejects_invalid_ciphertext_transport(self):
        with self.assertRaisesRegex(runner.CheckFailed,'Base64'):
            runner.encrypted_config('fixture-invitation\nphrase','%%%')

    def test_auth_identity_and_role_mismatch(self):
        _,accounts=runner.config('fixture-invitation\n'+json.dumps(sample(False)))
        account=accounts[0]
        payload=base64.urlsafe_b64encode(json.dumps({'sub':account['uid'],'email':account['email']}).encode()).decode().rstrip('=')
        runner.verify_identity(account,account['uid'],account['role'],f'x.{payload}.y')
        with self.assertRaises(runner.CheckFailed):
            runner.verify_identity(account,account['uid'],'admin',f'x.{payload}.y')


if __name__=='__main__':
    unittest.main()
