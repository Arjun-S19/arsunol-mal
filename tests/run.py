"""Deterministic browser regression suite; fixture controls are not live MAL integration."""
import argparse, json, shutil, sys, base64, io
from PIL import Image
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
VIEWPORTS=[(320,568),(360,640),(390,844),(430,932),(540,720),(541,720),(768,1024),(820,1180),(900,720),(901,720),(1024,768),(1100,768),(1101,768),(1366,768),(1440,900),(1920,1080),(2560,1440),(3440,1440),(844,390)]
# Approximate native default table widths / typography, applied before custom CSS.
NATIVE='''body{min-width:1060px;font:12px Verdana,Arial;background:white;color:#000}.cover-block{text-align:center}.list-table .list-table-data .data.title .add-edit-more{float:right;margin-right:10px} .status-menu-container .search-container #search-box{margin-top:13px;height:22px} #advanced-options{z-index:1101}.header{width:1060px;height:72px}.list-container{width:1058px;margin:0 auto;background:#fff}.cover-block{width:1024px;margin:auto}.status-menu-container{width:1058px;height:46px}.status-menu-container.fixed{position:fixed;top:0}.status-menu-container .status-menu{display:table;border-spacing:40px 0}.status-menu-container .status-menu .status-button{display:table-cell;font: bold 1.6em Arial;padding:12px 0}.search-container{position:absolute;right:15px;top:10px}#search-box{width:0;overflow:hidden}#search-box input{width:0}.list-unit{width:1024px}.list-table{width:100%;border-collapse:collapse}.list-table .list-table-data .data{display:table-cell;padding:4px 0;border-bottom:1px solid #ddd;text-align:center}.list-table .list-table-header .header-title{display:table-cell;height:36px;background:#eee;color:#222}.list-table .list-table-data .data.image .image{width:48px;height:68px}.list-table .list-table-data .data.title .link{font-weight:bold}.list-menu-float{position:fixed;width:50px;top:20%;left:0}.list-menu-float .icon-menu{width:50px;height:50px;display:block}.list-menu-float .icon-menu .text{position:absolute;left:50px;width:0;overflow:hidden}.list-status-title{height:38px;background:#456aba}.list-status-title .stats{position:absolute;right:4px}.list-stats{display:none}.more-info{display:none}#advanced-options{width:860px;position:absolute;left:50%;margin-left:-430px;background:#fff}.list-table .list-table-data .tags .edit{display:block;width:100%;text-align:center}.list-table .list-table-data .data.title .add-edit-more{font-size:10px}'''
MUTATE='''({manga,stress,visitor})=>{const q=s=>document.querySelector(s);document.body.dataset.owner=visitor?'0':'1';if(visitor){document.querySelectorAll('.add-edit-more .edit,.quick-add,.setting').forEach(e=>e.remove())}if(manga){document.body.classList.replace('anime','manga');document.body.dataset.work='manga';document.querySelector('h1').textContent="arsunol's manga list";document.querySelectorAll('.data.progress,.header-title.progress').forEach(e=>{e.classList.remove('progress');e.classList.add('chapter');if(e.tagName==='TH'){e.querySelector('a').textContent='chapters';e.querySelector('a').dataset.sort='chapter'}else e.textContent='103/140';let v=e.cloneNode(true);v.classList.replace('chapter','volume');if(v.tagName==='TH'){v.querySelector('a').textContent='volumes';v.querySelector('a').dataset.sort='volume'}else v.textContent='10/14';e.after(v)});document.querySelectorAll('.data.rated,.header-title.rated').forEach(e=>e.remove());document.querySelectorAll('.data.studio,.header-title.studio').forEach(e=>e.classList.replace('studio','magazine'));let names=['All Manga','Currently Reading','Completed','On Hold','Dropped','Plan to Read'];document.querySelectorAll('.status-button').forEach((e,i)=>{e.textContent=names[i];if(i===1)e.classList.add('reading');if(i===5)e.classList.add('plantoread')});}if(stress){let r=q('.list-table-data');r.querySelector('.data.title>a').textContent='A Very Long Anime Title: '+('UnbrokenLongTitle'.repeat(12));r.querySelector('.data.genre').innerHTML=['Action','Adventure','Avant Garde','Comedy','Drama','Fantasy','Mystery','Supernatural','Suspense'].map(g=>`<span>, <a href="#">${g}</a></span>`).join('');r.querySelector('.data.tags>div').innerHTML=['Favorite','tag with spaces','Rewatch','ReallyLongUnbrokenTagName'.repeat(4)].map(g=>`<span><a href="?tag=${g}">${g}</a></span>`).join('');r.querySelector('.data.studio,.data.magazine').textContent='A Very Long Studio Name & Another Extremely Long Production Company';r.querySelector('.data.started').textContent='31-12-2026';r.querySelector('.data.finished').textContent='';let h=q('.list-table-header');let extra=h.querySelector('.header-title.started').cloneNode(true);extra.querySelector('a').href='?order=14';extra.textContent='Air Start';extra.innerHTML='<a href="?order=14">Air Start</a>';h.append(extra);let premiere=document.createElement('th');premiere.className='header-title started';premiere.textContent='Premiered';h.append(premiere);let airEnd=document.createElement('th');airEnd.className='header-title finished';airEnd.innerHTML='<a href="?order=15">Air End</a>';h.append(airEnd);let lic=h.querySelector('.header-title.studio,.header-title.magazine').cloneNode(true);lic.textContent='Licensors';lic.className='header-title studio';h.append(lic);let storage=document.createElement('th');storage.className='header-title storage';h.append(storage);r.querySelector('.data.score .score-label').className='score-label score-10';r.querySelector('.data.score .score-label').textContent='10';}document.querySelectorAll('.data.progress').forEach(e=>{let v=e.textContent.trim().split('/');e.innerHTML=`<div><span><a href="#" class="link">${v[0]}</a> / </span><span>${v[1]}</span><a href="#" class="icon-add-episode" title="add episode">+</a></div>`});document.querySelectorAll('.list-table-data .data.title>a').forEach(e=>e.classList.add('link'));document.querySelectorAll('.list-table-data .data.image img').forEach(e=>e.classList.add('image'));}'''
GEOMETRY='''()=>{let issues=[];let rect=e=>e.getBoundingClientRect(),vis=e=>getComputedStyle(e).display!=='none'&&rect(e).width>0&&rect(e).height>0;let overlap=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1;let inside=(a,b)=>a.left>=b.left-1&&a.right<=b.right+1&&a.top>=b.top-1&&a.bottom<=b.bottom+1;let nav=document.querySelector('#status-menu'),nr=rect(nav),banner=rect(document.querySelector('.cover-block')),search=document.querySelector('.search-container'),bar=document.querySelector('.list-status-title'),avatar=document.querySelector('.icon-menu.profile');if(document.documentElement.scrollWidth>innerWidth+1)issues.push('page overflow '+document.documentElement.scrollWidth);if(vis(document.querySelector('.list-table-header'))&&getComputedStyle(document.querySelector('.list-table-header')).opacity!=='0')issues.push('column header visible');if(banner.top<nr.bottom)issues.push('banner beneath nav');if(innerWidth<=900||matchMedia('(max-width:1100px) and (hover:none) and (pointer:coarse)').matches){if(vis(search)||vis(bar)||vis(avatar))issues.push('mobile controls visible');let menu=nav.querySelector('.status-menu');if(getComputedStyle(menu).flexWrap!=='nowrap'||getComputedStyle(menu).overflowX!=='auto')issues.push('mobile nav not scrollable')}else{if(!inside(rect(search),rect(bar)))issues.push('search outside toolbar');if(overlap(rect(search),rect(bar.querySelector('.stats'))))issues.push('search overlaps filters');if(overlap(rect(avatar),banner))issues.push('avatar overlaps banner');let tabs=[...nav.querySelectorAll('.status-button')];for(let i=0;i<tabs.length;i++)for(let j=i+1;j<tabs.length;j++)if(overlap(rect(tabs[i]),rect(tabs[j])))issues.push('nav overlap')}for(let row of document.querySelectorAll('.list-table-data')){if(!vis(row))continue;let rr=rect(row);let cells=[...row.children].filter(e=>vis(e)&&!e.classList.contains('status'));for(let i=0;i<cells.length;i++){let a=cells[i],ra=rect(a);if(!inside(ra,rr))issues.push('cell outside '+a.className);if(a.scrollWidth>a.clientWidth+2)issues.push('cell content overflow '+a.className);for(let j=i+1;j<cells.length;j++)if(overlap(ra,rect(cells[j])))issues.push('cell overlap '+a.className+' / '+cells[j].className)} }return [...new Set(issues)]}'''

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--browsers',nargs='+',default=['chromium','firefox','webkit']);ap.add_argument('--quick',action='store_true');ap.add_argument('--require-all',action='store_true');ap.add_argument('--out',default='tests/results');ap.add_argument('--baseline',action='store_true');ap.add_argument('--compare',action='store_true',help='Compare deterministic screenshots to tests/golden for the same platform');ap.add_argument('--update-golden',action='store_true');a=ap.parse_args();out=ROOT/a.out;out.mkdir(parents=True,exist_ok=True)
    records=[]
    def result(engine,name,fn):
        try:fn();records.append(dict(browser=engine,test=name,status='pass'))
        except Exception as e:records.append(dict(browser=engine,test=name,status='fail',detail=__import__('traceback').format_exc()[-3500:]));print('FAIL',engine,name,str(e)[:350],flush=True)
    html=(ROOT/'preview/index.html').read_text().replace('<link rel="stylesheet" href="../theme.css">','<style>'+ (ROOT/'theme.css').read_text()+'</style>')
    for name in ['sakura-source.webp','sakura-ascii.webp']+[f'banner-{n}{suffix}.webp' for n in (7,1,2,3,4,6) for suffix in ('','-ascii')]:
        im=Image.open(ROOT/'assets'/name).convert('RGBA' if 'banner-' in name and '-ascii' in name else 'RGB');im.thumbnail((960,480) if 'banner-' in name else (480,320));buf=io.BytesIO();im.save(buf,format='WEBP',quality=80);data='data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode()+'#'+name
        html=html.replace('../assets/'+name,data).replace("'assets/"+name+"'","'"+data+"'").replace('https://arjun-s19.github.io/arsunol-mal/assets/'+name,data)
    with sync_playwright() as p:
        for engine in a.browsers:
            try:
                kw={};system=shutil.which('chromium') if engine=='chromium' else None
                if system and not Path(p.chromium.executable_path).exists():kw={'executable_path':system,'args':['--no-sandbox']}
                b=getattr(p,engine).launch(**kw)
            except Exception as e:records.append(dict(browser=engine,test='engine availability',status='skip',detail=str(e).splitlines()[0]));continue
            page=b.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce');page.set_default_timeout(3000)
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            def load(w,h,manga=False,stress=False,visitor=False,target=None):
                target=page if target is None else target
                target.set_viewport_size({'width':w,'height':h});target.set_content(html,wait_until='domcontentloaded');target.evaluate('(css)=>{const s=document.createElement("style");s.textContent=css;document.head.prepend(s)}',NATIVE);target.evaluate(MUTATE,dict(manga=manga,stress=stress,visitor=visitor));target.evaluate('document.fonts.ready');target.evaluate('window.scrollTo(0,0)');target.mouse.move(0,0)
            def geometry(w,h,manga,stress,visitor):
                load(w,h,manga,stress,visitor);issues=page.evaluate(GEOMETRY);assert not issues,'; '.join(issues)
            for w,h in (VIEWPORTS[::4] if a.quick else VIEWPORTS):
                for manga,stress,visitor in [(False,False,False),(False,True,True),(True,True,False)]:
                    result(engine,f'layout {w}x{h} {"manga" if manga else "anime"} {"stress" if stress else "normal"} {"visitor" if visitor else "owner"}',lambda w=w,h=h,m=manga,s=stress,v=visitor:geometry(w,h,m,s,v))
            if not a.baseline:
                def controls():
                    load(1440,900);q=page.locator;page.fill('#search-box input','Mob Psycho');assert q('.list-item:visible').count()==1;page.fill('#search-box input','');assert q('.list-item:visible').count()==7
                    for i,n in enumerate([7,2,5,0,0,0]):q('.status-button').nth(i).click();assert q('.list-item:visible').count()==n
                    q('.status-button').first.click();q('#advanced-options-button').click();q('#sort-select').select_option('score');assert q('.list-item .score-label').first.inner_text().strip()=='10';q('#sort-select').dispatch_event('change');assert q('.list-item .score-label').first.inner_text().strip()=='—';q('#close-filter').click()
                    q('#advanced-options-button').click();assert q('#advanced-options').is_visible();q('#filter-status').click();assert q('#advanced-options').is_visible();q('#filter-status').select_option('watching');assert q('#advanced-options').is_visible();assert q('.list-item:visible').count()==2;q('#close-filter').click();assert not q('#advanced-options').is_visible();q('.status-button').first.click();q('#show-stats-button').click();assert q('.list-stats').is_visible();q('#show-stats-button').click();assert not q('.list-stats').is_visible();q('.more-toggle').first.click();assert q('.more-info').first.is_visible();q('.more-toggle').first.click();assert not q('.more-info').first.is_visible()
                result(engine,'fixture search, all categories, sort both directions, filter, stats, more',controls)
                def styles():
                    # Separate desktop context: avoid depending on previous media emulation.
                    # Firefox headless GTK may report no pointer (Mozilla bug 2083712).
                    # Only override capabilities for this desktop test, not mobile tests.
                    desktop=b.new_context(viewport={'width':1440,'height':900},reduced_motion='no-preference',has_touch=False)
                    hover_browser=None
                    try:
                        hp=desktop.new_page()
                        mouse_query="matchMedia('(hover: hover) and (pointer: fine)').matches"
                        if engine=='firefox' and not hp.evaluate(mouse_query):
                            desktop.close()
                            hover_browser=p.firefox.launch(firefox_user_prefs={'ui.primaryPointerCapabilities':6,'ui.allPointerCapabilities':6})
                            desktop=hover_browser.new_context(viewport={'width':1440,'height':900},reduced_motion='no-preference',has_touch=False)
                            hp=desktop.new_page()
                        hp.set_default_timeout(3000)
                        load(1440,900,target=hp)
                        assert hp.evaluate(mouse_query), 'Desktop browser reports no fine hover-capable pointer'
                        assert hp.evaluate("matchMedia('(prefers-reduced-motion: no-preference)').matches"), 'Desktop motion preference not applied'
                        q=hp.locator;row=q('.list-table-data').first;score=row.locator('.score-label');img=row.locator('.data.image img')
                        assert img.evaluate('(e)=>getComputedStyle(e).filter')=='none'
                        row.locator('.data.title>a').hover()
                        try:
                            hp.wait_for_function('e=>Math.abs(Number(getComputedStyle(e,"::before").opacity)-.13)<.02',arg=row.element_handle(),timeout=5000)
                        except Exception as exc:
                            actual=row.evaluate('(e)=>({hover:e.matches(":hover"),opacity:getComputedStyle(e,"::before").opacity,motion:matchMedia("(prefers-reduced-motion: reduce)").matches})')
                            raise AssertionError(f'Row GIF hover opacity did not reach 0.13: {actual}') from exc
                        img.hover()
                        try:
                            hp.wait_for_function('e=>getComputedStyle(e).filter==="none"&&e.getBoundingClientRect().width>100',arg=img.element_handle(),timeout=5000)
                        except Exception as exc:
                            actual=img.evaluate('(e)=>({hover:e.matches(":hover"),filter:getComputedStyle(e).filter,width:e.getBoundingClientRect().width})')
                            raise AssertionError(f'Artwork hover enlargement or color did not activate: {actual}') from exc
                        hp.mouse.move(0,0)
                        for n,d in enumerate(['idk','kill me now','complete shit','bruh what','bad','meh','is alright','good','bussin','lit','PEAK']):
                            score.evaluate('(e,n)=>{e.className="score-label score-"+(n||"na");e.textContent=n||"—"}',n);assert score.evaluate('(e)=>getComputedStyle(e).getPropertyValue("--n").trim()')==str(n);assert score.evaluate('(e)=>getComputedStyle(e,"::before").content').strip('"')==d
                        assert row.locator('.data.progress').evaluate('(e)=>getComputedStyle(e,"::after").content')=='none'
                        hp.emulate_media(reduced_motion='reduce')
                        assert 'sakura-ascii' in q('body').evaluate('(e)=>getComputedStyle(e,"::before").backgroundImage');assert 'waves.webp' not in q('body').evaluate('(e)=>getComputedStyle(e,"::before").backgroundImage');assert row.evaluate('(e)=>getComputedStyle(e,"::before").backgroundImage')=='none'
                    finally:
                        desktop.close()
                        if hover_browser: hover_browser.close()
                result(engine,'hover artwork, GIF opacity, all score classes, numeric progress, reduced motion',styles)
                def keyboard():
                    load(1440,900);q=page.locator;q('#search-box input').focus();page.keyboard.press('Tab');q('#search-box input').focus();assert q('#search-box input').evaluate('(e)=>getComputedStyle(e).outlineStyle')=='none';assert q('#search-box input').evaluate('(e)=>getComputedStyle(e).boxShadow')!='none';q('#search-box input').fill('Grand Blue');assert q('.list-item:visible').count()==1;q('#search-box input').fill('');q('#advanced-options-button').focus();page.keyboard.press('Enter');assert q('#advanced-options').is_visible();q('#close-filter').focus();page.keyboard.press('Enter');assert not q('#advanced-options').is_visible();page.evaluate('window.scrollTo(0,document.body.scrollHeight)');assert abs(q('.status-button').first.bounding_box()['y']-8)<1
                result(engine,'keyboard controls and sticky navigation',keyboard)
                def assets():
                    load(1440,900);page.wait_for_function('Array.from(document.images).every(e=>e.complete&&e.naturalWidth>0)');assert page.locator('.data.image img').evaluate_all('(es)=>es.every(e=>e.complete&&e.naturalWidth>0)');assert page.locator('.cover-block').evaluate('(e)=>getComputedStyle(e,"::before").opacity')=='0.4';assert not errors,errors
                result(engine,'local assets and JavaScript errors',assets)
                def empty_and_missing():
                    load(1440,900);page.evaluate("document.querySelectorAll('.data.genre,.data.tags,.data.studio,.data.rated,.data.started,.data.finished').forEach(e=>e.remove())");assert not page.evaluate(GEOMETRY);page.fill('#search-box input','no matching anime');assert page.locator('.list-item:visible').count()==0;assert page.locator('#status-menu').is_visible();page.fill('#search-box input','');assert page.locator('.list-item:visible').count()==7
                result(engine,'missing optional columns and empty search result',empty_and_missing)
                def category_assets():
                    # Remove the preview's intentional URL overrides and inspect the real CSS variables.
                    load(1440,900);page.evaluate("document.querySelectorAll('head style').forEach(e=>{if(e.textContent.includes('.preview-note'))e.remove()})")
                    expected={7:'UknYY1W',1:'sdN6Llt',2:'Hfy48Im',3:'HWwrG5j',4:'67d8nq4',6:'H1VMP6L'}
                    for status,id in expected.items():
                        page.locator('body').evaluate('(e,n)=>e.dataset.query=JSON.stringify({status:n})',status);url=page.locator('body').evaluate('(e)=>getComputedStyle(e).getPropertyValue("--banner")');assert id in url or f'banner-{status}.webp' in url,(status,url)
                        assert page.locator('.cover-block').evaluate('(e)=>getComputedStyle(e).backgroundSize').split(',')[0]=='cover';assert page.locator('.cover-block').evaluate('(e)=>getComputedStyle(e,"::before").display')=='block';assert page.locator('.cover-block').evaluate('(e)=>getComputedStyle(e,"::before").backgroundSize')=='cover';assert f'banner-{status}-ascii.webp' in page.locator('.cover-block').evaluate('(e)=>getComputedStyle(e,"::before").backgroundImage')
                result(engine,'all six real category selectors and banner geometry',category_assets)
                def overlay_visible():
                    from PIL import ImageChops
                    load(1440,900);banner=page.locator('.cover-block')
                    for status in (7,1,2,3,4,6):
                        page.locator('body').evaluate('(e,n)=>e.dataset.query=JSON.stringify({status:n})',status)
                        page.wait_for_function("""async()=>{let s=getComputedStyle(document.querySelector('.cover-block'),'::before').backgroundImage;let url=s.slice(5,-2);let im=new Image();im.src=url;await im.decode();return im.naturalWidth>0}""")
                        before=Image.open(io.BytesIO(banner.screenshot())).convert('RGB')
                        style=page.add_style_tag(content='body.ownlist .cover-block::before{opacity:0!important}')
                        after=Image.open(io.BytesIO(banner.screenshot())).convert('RGB');style.evaluate('(e)=>e.remove()')
                        hist=ImageChops.difference(before,after).convert('L').histogram();changed=sum(hist[5:])/(before.width*before.height)
                        assert changed>.01,(status,changed)
                result(engine,'all six banner overlays visibly alter rendered pixels',overlay_visible)

                def touch():
                    context=b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=engine!='firefox',device_scale_factor=2,reduced_motion='reduce');mobile=context.new_page();mobile.set_content(html);mobile.evaluate('(css)=>{const s=document.createElement("style");s.textContent=css;document.head.prepend(s)}',NATIVE);assert not mobile.evaluate(GEOMETRY);assert not mobile.locator('.list-menu-float').is_visible();assert not mobile.locator('#advanced-options-button').is_visible();assert not mobile.locator('#search-box').is_visible();menu=mobile.locator('.status-menu');assert menu.evaluate('(e)=>e.scrollWidth>e.clientWidth');mobile.locator('.status-button').last.tap();assert mobile.locator('.status-button').last.evaluate('(e)=>e.classList.contains("on")');context.close()
                result(engine,'touch mobile context, horizontally scrolling tabs and hidden toolbar',touch)
                def touch_landscape():
                    context=b.new_context(viewport={'width':932,'height':430},has_touch=True,is_mobile=engine!='firefox',device_scale_factor=2,reduced_motion='reduce');mobile=context.new_page();mobile.set_content(html);mobile.evaluate('(css)=>{const s=document.createElement("style");s.textContent=css;document.head.prepend(s)}',NATIVE);assert not mobile.evaluate(GEOMETRY),mobile.evaluate(GEOMETRY);assert not mobile.locator('.list-menu-float').is_visible();assert not mobile.locator('#advanced-options-button').is_visible();assert not mobile.locator('#search-box').is_visible();assert mobile.locator('.status-menu').evaluate('(e)=>getComputedStyle(e).overflowX')=='auto';context.close()
                result(engine,'landscape phone at 932px uses compact layout',touch_landscape)
                def score_meter():
                    for w in [320,820,1440]:
                        load(w,900);s=page.locator('.score-label').first;assert s.evaluate('(e)=>getComputedStyle(e,"::after").content')=='none';assert s.evaluate('(e)=>getComputedStyle(e,"::before").fontStyle')=='italic';assert s.evaluate('(e)=>getComputedStyle(e,"::before").opacity')=='1'
                result(engine,'persistent italic score descriptors at each breakpoint',score_meter)
                def v3_design():
                    load(1440,900);q=page.locator;fav=q('.list-table-data').nth(1);assert fav.locator('.data.title>a').evaluate('(e)=>getComputedStyle(e).textShadow')!='none';assert not fav.locator('.data.tags a[href*=Favorite]').is_visible();assert fav.locator('.data.type').evaluate('(e)=>getComputedStyle(e,"::after").content')=='none';row=q('.list-table-data').first;start=row.locator('.data.started');end=row.locator('.data.finished');assert abs(start.bounding_box()['x']-end.bounding_box()['x'])<1;assert end.bounding_box()['y']-start.bounding_box()['y']<25;assert start.evaluate('(e)=>getComputedStyle(e,"::before").width')==end.evaluate('(e)=>getComputedStyle(e,"::before").width');plus=row.locator('.icon-add-episode');assert float(plus.evaluate('(e)=>parseFloat(getComputedStyle(e).marginLeft)'))>5;assert plus.evaluate('(e)=>getComputedStyle(e).borderTopStyle')=='solid';assert row.locator('.data.score').evaluate('(e)=>getComputedStyle(e,"::before").content')=='"score:"';assert row.locator('.data.progress').evaluate('(e)=>getComputedStyle(e,"::before").content')=='"progress:"';assert row.locator('.data.rated').evaluate('(e)=>getComputedStyle(e,"::before").content')=='"rated:"';chip=row.locator('.data.genre a').first;assert chip.evaluate('(e)=>getComputedStyle(e).paddingTop===getComputedStyle(e).paddingBottom');assert q('.list-table-header').evaluate('(e)=>getComputedStyle(e).opacity')=='0';page.evaluate('window.scrollTo(0,document.body.scrollHeight)');assert q('.status-button').first.bounding_box()['y']==8;assert q('.search-container').bounding_box()['y']<100
                result(engine,'v3 favorite glow, labels, plus control, aligned dates, chip spacing and sticky nav',v3_design)
                def v4_desktop():
                    load(1440,900);q=page.locator
                    assert not q('.header-title').first.is_visible()
                    tabs=q('.status-button');assert tabs.evaluate_all('(es)=>es.every(e=>{let s=getComputedStyle(e);return s.paddingLeft===s.paddingRight&&s.paddingLeft==="12px"})')
                    for i,name in enumerate(['all anime','currently watching','completed','on hold','dropped','plan to watch']):
                        tabs.nth(i).click();assert name in q('.cover-block').evaluate('(e)=>getComputedStyle(e,"::after").content')
                    tabs.first.click();chips=q('.list-table-data').nth(2).locator('.data.studio a');assert chips.count()==2;assert chips.nth(1).bounding_box()['y']>chips.first.bounding_box()['y'];assert chips.first.evaluate('(e)=>getComputedStyle(e).borderRadius')=='99px'
                    sort=q('.list-table>tbody:not(.list-item):has(>.list-table-header)');sort.hover();assert q('.list-table-header').evaluate('(e)=>getComputedStyle(e).opacity')=='1';q('.header-title.score a').click();assert q('.list-item .score-label').first.inner_text().strip()=='10';q('.header-title.score a').evaluate('(e)=>e.blur()');page.mouse.move(0,0);assert q('.list-table-header').evaluate('(e)=>getComputedStyle(e).opacity')=='0'
                    q('.header-title.score a').focus();assert q('.list-table-header').evaluate('(e)=>getComputedStyle(e).opacity')=='1'
                    load(1440,900,manga=True);assert "arsunol's manga list" in q('.cover-block').evaluate('(e)=>getComputedStyle(e,"::after").content')
                result(engine,'v4 category headings, tab padding, producer chips, distinct sort flyout and keyboard focus',v4_desktop)
                def v4_mobile():
                    load(390,844);q=page.locator;assert not q('.data.genre').first.is_visible();assert not q('.data.studio').first.is_visible();assert not q('.data.started').first.is_visible();assert not q('.data.finished').first.is_visible();assert not q('.list-table-header').is_visible()
                    if not page.evaluate("CSS.supports('animation-timeline:scroll()')&&CSS.supports('timeline-scope:--tab-scroll')"):return
                    nav=q('#status-menu');menu=q('.status-menu')
                    for pos,expected in [(0,(False,True)),(0.5,(True,True)),(1,(True,False))]:
                        menu.evaluate('(e,p)=>e.scrollLeft=(e.scrollWidth-e.clientWidth)*p',pos);page.wait_for_timeout(100);actual=nav.evaluate('(e)=>[getComputedStyle(e,"::before").opacity,getComputedStyle(e,"::after").opacity]').copy();assert tuple(float(x)>.1 for x in actual)==expected,(pos,actual)
                    load(820,1180);assert q('.status-menu').evaluate('(e)=>e.scrollWidth===e.clientWidth');assert all(float(x)==0 for x in q('#status-menu').evaluate('(e)=>[getComputedStyle(e,"::before").opacity,getComputedStyle(e,"::after").opacity]'))
                result(engine,'v4 hidden mobile metadata and bidirectional overflow arrows',v4_mobile)
                def v5_design():
                    for width in (390, 1440):
                        load(width,900);q=page.locator
                        row=q('.list-table-data').first;status=row.locator('.data.status')
                        for name,color in [('watching','rgb(45, 176, 57)'),('completed','rgb(71, 127, 225)'),('onhold','rgb(241, 200, 62)'),('dropped','rgb(220, 69, 69)'),('plantowatch','rgb(136, 136, 136)'),('reading','rgb(45, 176, 57)'),('plantoread','rgb(136, 136, 136)')]:
                            status.evaluate('(e,n)=>e.className="data status "+n',name)
                            assert status.evaluate('(e)=>getComputedStyle(e).backgroundColor')==color,name
                            assert status.bounding_box()['width']>=2,name
                        assert row.locator('.data.image img').evaluate('(e)=>getComputedStyle(e).filter')=='none'
                        assert q('.cover-block').evaluate('(e)=>getComputedStyle(e,"::after").textAlign')=='left'
                        assert q('.cover-block').evaluate('(e)=>getComputedStyle(e,"::before").display')=='block'
                        page.emulate_media(reduced_motion='no-preference')
                        assert q('body').evaluate('(e)=>getComputedStyle(e,"::before").backgroundImage').find('sakura-ascii')>=0
                        assert 'waves.webp' not in q('body').evaluate('(e)=>getComputedStyle(e,"::before").backgroundImage')
                        page.emulate_media(reduced_motion='reduce')
                        a=row.locator('.data.title>a').bounding_box();actions=row.locator('.add-edit-more').bounding_box()
                        assert actions['y']>=a['y']+a['height']-1 and abs(actions['x']-a['x'])<1,(a,actions)
                        more=q('.more-info').first;more.evaluate('(e)=>e.removeAttribute("style")');assert not more.is_visible()
                        more.evaluate('(e)=>e.style.display="table-row"');assert more.is_visible();more.evaluate('(e)=>e.style.display="none"');assert not more.is_visible()
                    q=page.locator;search=q('#search-box input');bar=q('.list-status-title').bounding_box();inp=search.bounding_box();assert abs(bar['y']+bar['height']/2-inp['y']-inp['height']/2)<1.1,(bar,inp)
                    search.click();assert search.evaluate('(e)=>getComputedStyle(e).outlineStyle')=='none'
                    assert not q('#show-stats-button i').is_visible()
                    q('.list-table>tbody:not(.list-item):has(>.list-table-header)').hover();assert not q('.header-title.genre').is_visible();assert not q('.header-title.studio').is_visible();assert q('.header-title.score').is_visible()
                    page.mouse.move(0,0)
                result(engine,'v5 status colors, original artwork, left heading, hidden detail rows, title actions and toolbar',v5_design)
                def modal_layers():
                    load(1440,900);q=page.locator;q('#advanced-options-button').click();dialog=q('#advanced-options');overlay=q('#fancybox-overlay');assert overlay.is_visible();assert dialog.is_visible()
                    assert page.evaluate("""()=>{const e=document.querySelector('#filter-status'),r=e.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e}""")
                    q('#filter-status').click();q('#filter-status').select_option('watching');assert dialog.is_visible();assert q('.list-item:visible').count()==2
                    q('#close-filter').click();assert not dialog.is_visible();assert not overlay.is_visible()
                    q('#advanced-options-button').click();page.mouse.click(4,4);assert not dialog.is_visible();assert not overlay.is_visible()
                result(engine,'v5 native-style modal layering, inside interaction and outside dismissal',modal_layers)
                axe=ROOT/'node_modules/axe-core/axe.min.js'
                if axe.exists():
                    def accessibility():
                        load(1440,900);page.add_script_tag(path=str(axe));report=page.evaluate('async()=>await axe.run()');(out/f'axe-{engine}.json').write_text(json.dumps(report,indent=2));assert not report['violations'],[v['id'] for v in report['violations']]
                    result(engine,'axe-core accessibility',accessibility)
                else:records.append(dict(browser=engine,test='axe-core accessibility',status='skip',detail='npm dependency not installed'))
                for w,h in [(390,844),(1440,900),(3440,1440)]:
                    load(w,h);page.wait_for_function('Array.from(document.images).every(e=>e.complete&&e.naturalWidth>0)');shot=out/f'{engine}-{w}.png';page.screenshot(path=str(shot),animations='allow');gold=ROOT/'tests/golden'/f'{engine}-{w}.png'
                    if a.update_golden:gold.parent.mkdir(exist_ok=True);shutil.copyfile(shot,gold)
                    if a.compare:
                        def visual():
                            from PIL import ImageChops
                            assert gold.exists(),f'Missing baseline {gold.name} (run --update-golden on this platform first)';old=Image.open(gold).convert('RGB');new=Image.open(shot).convert('RGB');assert old.size==new.size;diff=ImageChops.difference(old,new);hist=diff.convert('L').histogram();changed=sum(hist[12:])/(old.width*old.height);assert changed<=.005,f'{changed:.2%} of pixels differ beyond tolerance';diff.save(out/f'{engine}-{w}-diff.png')
                        result(engine,f'visual regression {w}px',visual)
            page.close();b.close()
    summary={s:sum(r['status']==s for r in records) for s in ['pass','fail','skip']};(out/'report.json').write_text(json.dumps(dict(summary=summary,results=records),indent=2));print(summary,flush=True);return int(summary['fail']>0 or (a.require_all and summary['skip']>0))
if __name__=='__main__':sys.exit(main())
