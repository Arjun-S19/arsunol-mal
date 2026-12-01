"""Check actual generated assets and the remote-asset build using synthetic inputs."""
import sys, io, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import build
class Assets(unittest.TestCase):
    def test_sakura(self):
        with Image.open(ROOT/'assets/sakura-ascii.webp') as im:
            self.assertEqual(im.size,(2880,1920));self.assertEqual(im.mode,'RGB');r,g,b=im.split();self.assertNotEqual(r.tobytes(),g.tobytes())
    def test_static_background(self):
        css=(ROOT/'theme.css').read_text();self.assertIn('sakura-ascii.webp',css);self.assertNotIn('waves.webp',css)
    def test_existing_banner_overlays(self):
        for n in build.BANNERS:
            with Image.open(ROOT/f'assets/banner-{n}.webp') as base, Image.open(ROOT/f'assets/banner-{n}-ascii.webp') as art:
                self.assertEqual(base.size,art.size);self.assertEqual(art.mode,'RGBA');self.assertEqual(art.getchannel('A').getextrema(),(0,255))
    def test_transparent_colored_ascii(self):
        im=Image.new('RGB',(120,80),(210,75,20));art=build.ascii_image(im,cols=20,colored=True);self.assertEqual(art.mode,'RGBA');self.assertEqual(art.getchannel('A').getextrema(),(0,255));self.assertTrue(any(r>g>b for r,g,b,a in art.get_flattened_data() if a>0))
    def test_complete_remote_builder_mock(self):
        source=Image.new('RGB',(120,80),(210,75,20));buf=io.BytesIO();source.save(buf,format='PNG');png=buf.getvalue();buf=io.BytesIO();source.save(buf,format='GIF',save_all=True,append_images=[Image.new('RGB',(120,80),'blue')],duration=80,loop=0);gif=buf.getvalue()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);assets=root/'assets';assets.mkdir();(root/'theme.template.css').write_text((ROOT/'theme.template.css').read_text())
            with patch.object(build,'ROOT',root),patch.object(build,'ASSETS',assets),patch.object(build,'get',side_effect=lambda url:gif if 'giphy' in url else png):
                self.assertEqual(build.build_remote(),[]);build.emit('https://example.invalid/assets');css=(root/'theme.css').read_text();self.assertNotIn('@@',css)
                for s in build.BANNERS:
                    with Image.open(assets/f'banner-{s}.webp') as original:
                        self.assertEqual(original.size,(120,80));self.assertEqual(original.mode,'RGB');self.assertIn(f'https://example.invalid/assets/banner-{s}.webp',css)
                    with Image.open(assets/f'banner-{s}-ascii.webp') as art:
                        self.assertEqual(art.size,(120,80));self.assertEqual(art.mode,'RGBA');self.assertIn(f'banner-{s}-ascii.webp',css)
                for name in ['avatar','hover']:
                    with Image.open(assets/f'{name}.gif') as im:self.assertEqual(im.n_frames,2)
                    self.assertTrue((assets/f'{name}-still.webp').is_file())
    def test_missing_assets_omit_nonexistent_overlay(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);assets=root/'assets';assets.mkdir();(root/'theme.template.css').write_text((ROOT/'theme.template.css').read_text())
            with patch.object(build,'ROOT',root),patch.object(build,'ASSETS',assets):
                build.emit('https://example.invalid/assets');css=(root/'theme.css').read_text();self.assertNotIn('@@',css);self.assertNotIn('-ascii.webp\')',css.replace('sakura-ascii.webp',''));self.assertIn('--banner-ascii:none',css);self.assertIn('--avatar-still:none',css)
if __name__=='__main__':unittest.main(verbosity=2)
