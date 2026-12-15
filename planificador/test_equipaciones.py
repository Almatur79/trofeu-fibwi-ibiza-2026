import base64
from io import BytesIO
import unittest

from PIL import Image
from equipaciones import normalize_crest, normalize_kit


class KitTests(unittest.TestCase):
    def image(self,width,height):
        output=BytesIO()
        Image.new('RGBA',(width,height),(20,40,120,255)).save(output,'PNG')
        return 'data:image/png;base64,'+base64.b64encode(output.getvalue()).decode()

    def test_downscales_and_reencodes(self):
        data=normalize_kit(self.image(800,400))
        self.assertTrue(data.startswith('data:image/webp;base64,'))
        with Image.open(BytesIO(base64.b64decode(data.split(',')[1]))) as image:
            self.assertEqual(image.size,(320,160))
            self.assertEqual(image.format,'WEBP')

    def test_crest_preserves_aspect_and_transparency(self):
        raw=BytesIO()
        Image.new('RGBA',(384,192),(20,40,120,0)).save(raw,'PNG')
        crest=normalize_crest('data:image/png;base64,'+base64.b64encode(raw.getvalue()).decode())
        with Image.open(BytesIO(base64.b64decode(crest.split(',')[1]))) as image:
            self.assertEqual(image.size,(192,96))
            self.assertEqual(image.getpixel((0,0))[3],0)
            self.assertEqual(image.format,'WEBP')

    def test_invalid_images(self):
        for value in (self.image(1025,2), self.image(1,1).replace('/png','/jpeg'),
                      'data:image/png;base64,PHN2Zz4=', 'https://example.test/kit.webp'):
            with self.subTest(value=value[:32]),self.assertRaises(ValueError):
                normalize_kit(value)

    def test_optional_image(self):
        self.assertIsNone(normalize_kit(None))
