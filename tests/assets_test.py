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
            self.assertEqual(im.size,(2880,1920));self.assertEqual(im.mode,'RGB');r,g,b=im.split();self.assertEqual(r.tobytes(),g.tobytes());self.assertEqual(g.tobytes(),b.tobytes())
    def test_waves(self):
        with Image.open(ROOT/'assets/waves.webp') as im:
            self.assertEqual(im.size,(1152,728));self.assertEqual(im.n_frames,64);self.assertEqual(im.info['loop'],0);im.seek(0);first=im.convert('RGB').tobytes();im.seek(32);self.assertNotEqual(first,im.convert('RGB').tobytes())
    def test_transparent_colored_ascii(self):
        im=Image.new('RGB',(120,80),(210,75,20));art=build.ascii_image(im,cols=20,colored=True);self.assertEqual(art.mode,'RGBA');self.assertEqual(art.getchannel('A').getextrema(),(0,255));self.assertTrue(any(r>g>b for r,g,b,a in art.getdata() if a>0))
    def test_complete_remote_builder_mock(self):
        source=Image.new('RGB',(120,80),(210,75,20));buf=io.BytesIO();source.save(buf,format='PNG');png=buf.getvalue();buf=io.BytesIO();source.save(buf,format='GIF',save_all=True,append_images=[Image.new('RGB',(120,80),'blue')],duration=80,loop=0);gif=buf.getvalue()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);assets=root/'assets';assets.mkdir();(root/'theme.template.css').write_text((ROOT/'theme.template.css').read_text())
            with patch.object(build,'ROOT',root),patch.object(build,'ASSETS',assets),patch.object(build,'get',side_effect=lambda url:gif if 'giphy' in url else png):
                self.assertEqual(build.build_remote(),[]);build.emit('https://example.invalid/assets');css=(root/'theme.css').read_text();self.assertNotIn('@@',css)
                for s in build.BANNERS:
                    with Image.open(assets/f'banner-{s}.webp') as original,Image.open(assets/f'banner-{s}-ascii.webp') as overlay:
                        self.assertEqual(original.size,overlay.size);self.assertEqual(overlay.mode,'RGBA');self.assertEqual(overlay.getchannel('A').getextrema()[0],0);self.assertIn(f'https://example.invalid/assets/banner-{s}-ascii.webp',css)
                for name in ['avatar','hover']:
                    with Image.open(assets/f'{name}.gif') as im:self.assertEqual(im.n_frames,2)
                    self.assertTrue((assets/f'{name}-still.webp').is_file())
    def test_missing_assets_omit_nonexistent_overlay(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);assets=root/'assets';assets.mkdir();(root/'theme.template.css').write_text((ROOT/'theme.template.css').read_text())
            with patch.object(build,'ROOT',root),patch.object(build,'ASSETS',assets):
                build.emit('https://example.invalid/assets');css=(root/'theme.css').read_text();self.assertNotIn('@@',css);self.assertNotIn('-ascii.webp\')',css.replace('sakura-ascii.webp',''));self.assertIn('--banner-ascii:none',css);self.assertIn('--avatar-still:none',css)
if __name__=='__main__':unittest.main(verbosity=2)
