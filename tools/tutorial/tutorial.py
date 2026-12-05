"""Overheads tutorial: drives the real app from a blank start, draws a cursor, and writes one video per chapter.

Captions sit in a band under the app so they never cover the interface, and every caption stays up
long enough for a slow reader who is also watching the screen.

  npm install                        Barlow Semi Condensed for the camera letters
  python tutorial.py                 render every chapter to out/NN-name.mp4, then join them with ffmpeg
  STILLS=1 python tutorial.py        save a still at each caption change instead (fast check)

Needs Python with playwright and Pillow, Chromium for Playwright, ffmpeg, pdftoppm (poppler), the Inter
typeface installed (or INTER_DIR pointing at Inter-Medium.otf and Inter-SemiBold.otf), and jsPDF from
tests/ (cd tests && npm install). What happens on screen is in script.py.
"""
import base64, http.server, io, json, math, os, re, subprocess, sys, threading, functools
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get('OVERHEADS_ROOT') or os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'out')
FPS = 30
DT = 1000 / FPS
VW, VH, SCALE = 1280, 640, 1.5          # app viewport -> 1920x960
W, H = 1920, 1080
BAND = H - int(VH * SCALE)              # 120 px caption band
STILLS = os.environ.get('STILLS')
ONLY = os.environ.get('ONLY')           # e.g. "1,2" renders only those chapters (earlier ones still run, unrecorded)

# ---------------------------------------------------------------- caption band
FI = os.environ.get('INTER_DIR', '/usr/share/fonts/opentype/inter').rstrip('/') + '/'
F_CAP = ImageFont.truetype(FI + 'Inter-Medium.otf', 36)
F_TITLE = ImageFont.truetype(FI + 'Inter-SemiBold.otf', 40)
F_CH = ImageFont.truetype(FI + 'Inter-SemiBold.otf', 21)
BG, FG, MUTED, ACC = (27, 31, 35), (244, 245, 241), (138, 146, 154), (91, 155, 224)


def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if font.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


@functools.lru_cache(maxsize=64)
def band(chapter, text, title):
    im = Image.new('RGB', (W, BAND), BG)
    d = ImageDraw.Draw(im)
    if chapter:
        d.text((44, BAND / 2), chapter.upper(), font=F_CH, fill=MUTED, anchor='lm')
    if text:
        f = F_TITLE if title else F_CAP
        lines = wrap(text, f, 1380)
        lh = 50
        y0 = BAND / 2 - (len(lines) - 1) * lh / 2
        for i, ln in enumerate(lines):
            d.text((W / 2 + 120, y0 + i * lh), ln, font=f, fill=FG, anchor='mm')
    return im


# ---------------------------------------------------------------- in-page cursor
OVERLAY = r"""
(() => {
  const css = document.createElement('style');
  css.textContent = `
  #tcur{position:fixed;left:0;top:0;width:26px;height:26px;z-index:2147483647;pointer-events:none;
        transform-origin:3px 2px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))}
  #tring{position:fixed;z-index:2147483646;pointer-events:none;border-radius:50%;border:2.5px solid #5b9be0;opacity:0}
  #tshow{position:fixed;inset:0;z-index:2147483640;pointer-events:none;opacity:0;background:rgba(27,31,35,.55);
         display:flex;align-items:center;justify-content:center;gap:28px}
  #tshow img{max-height:520px;max-width:44vw;object-fit:contain;box-shadow:0 12px 40px rgba(0,0,0,.35);background:#fff}`;
  document.head.appendChild(css);
  const c = document.createElement('div'); c.id = 'tcur';
  c.innerHTML = '<svg width="26" height="26" viewBox="0 0 26 26"><path d="M3 2 L3 20.5 L7.6 16.3 L10.6 23 L13.8 21.6 L10.9 15 L17.2 15 Z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  const r = document.createElement('div'); r.id = 'tring';
  const s = document.createElement('div'); s.id = 'tshow';
  document.body.append(s, r, c);
  window.__t = {
    cur(x, y, k) { c.style.transform = `translate(${x-3}px,${y-2}px) scale(${k})`; },
    ring(x, y, p) { const d = 14 + 34*p; Object.assign(r.style, {left:(x-d/2)+'px', top:(y-d/2)+'px', width:d+'px', height:d+'px', opacity: p>=1?0:(1-p)*.9}); },
    show(srcs) { s.innerHTML = srcs.map(u => `<img src="${u}">`).join(''); },
    showo(o) { s.style.opacity = o; },
  };
})();
"""


def ease(t):
    return 4 * t * t * t if t < .5 else 1 - (-2 * t + 2) ** 3 / 2


def words(t):
    return len(re.findall(r"[\w'’.:/-]+", t))


def need(t):
    """Seconds a caption stays up: an unhurried reader who is also watching the interface."""
    return max(3.4, 1.8 + 0.42 * words(t))


class Rec:
    def __init__(self, pg):
        self.pg = pg
        self.x, self.y = VW / 2, VH / 2
        self.down = False
        self.ring = None
        self.n = 0                 # frame count in this chapter
        self.total = 0
        self.ff = None
        self.chap = ''
        self.cap = ('', False)     # what is shown
        self.prev_band = band('', '', False)
        self.fade = 1.0
        self.cap_since = 0         # frame the current caption appeared
        self.cap_need = 0
        self.recording = False
        self.tmp = self.final = None
        self.still_no = 0

    # ---- chapters / output
    def chapter(self, num, title, slug):
        self.end_chapter()
        self.chap = f'{num} · {title}'
        self.recording = (not ONLY) or str(num) in ONLY.split(',')
        if self.recording and not STILLS:
            os.makedirs(OUT, exist_ok=True)
            self.final = os.path.join(OUT, f'{num:02d}-{slug}.mp4')
            self.tmp = self.final[:-4] + '.part.mp4'
            self.ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                                        '-s', f'{W}x{H}', '-framerate', str(FPS), '-i', '-', '-c:v', 'libx264',
                                        '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS),
                                        '-movflags', '+faststart', self.tmp], stdin=subprocess.PIPE)
        self.n = 0
        self.prev_band = band(self.chap, '', False)
        self.cap = ('', False)
        self.fade = 1.0
        self.say(title, title=True)

    def end_chapter(self):
        if self.cap[0]:
            self.settle()
            self.hold(.3)
        if self.ff:
            self.ff.stdin.close()
            if self.ff.wait() == 0:
                os.replace(self.tmp, self.final)
                print('wrote', self.final, f'{self.n / FPS:.1f}s', flush=True)
            self.ff = None

    # ---- captions
    def settle(self):
        """Hold until the caption on screen has been up long enough to read."""
        left = self.cap_need - (self.n - self.cap_since) / FPS
        if left > 0:
            self.hold(left)

    def say(self, text, title=False, lead=1.0):
        if self.cap[0]:
            self.settle()
        self.prev_band = band(self.chap, *self.cap) if self.cap[0] else band(self.chap, '', False)
        self.cap = (text, title)
        self.fade = 0.0
        self.cap_since = self.n
        self.cap_need = need(text) + (0.6 if title else 0)
        if STILLS:
            self._still_due = True
        self.hold(lead)

    # ---- frames
    def frame(self):
        pg = self.pg
        rp = 1.0
        if self.ring:
            rp = min(1, (self.n - self.ring[2]) / 14)
        pg.evaluate('([x,y,s,rx,ry,rp])=>{__t.cur(x,y,s);__t.ring(rx,ry,rp)}',
                    [self.x, self.y, .88 if self.down else 1, *(self.ring[:2] if self.ring else (0, 0)), rp])
        pg.clock.run_for(int(DT))
        self.fade = min(1.0, self.fade + 1 / 9)
        want = self.recording and (not STILLS or getattr(self, '_still_due', False) and self.n - self.cap_since >= int(FPS * .9))
        if want:
            shot = Image.open(io.BytesIO(pg.screenshot(type='jpeg', quality=92))).convert('RGB')
            b = band(self.chap, *self.cap)
            if self.fade < 1:
                b = Image.blend(self.prev_band, b, ease(self.fade))
            canvas = Image.new('RGB', (W, H), BG)
            canvas.paste(shot, (0, 0))
            canvas.paste(b, (0, H - BAND))
            if STILLS:
                self.still_no += 1
                canvas.save(os.path.join(HERE, 'stills', f'{self.still_no:03d}.jpg'), quality=85)
                self._still_due = False
            else:
                self.ff.stdin.write(canvas.tobytes())
        self.n += 1
        self.total += 1

    def hold(self, sec):
        for _ in range(max(0, round(sec * FPS))):
            self.frame()

    # ---- geometry
    def px(self, x, y):
        return self.pg.evaluate("([x,y])=>{const S=window.__shotplans.S,r=document.querySelector('#cv').getBoundingClientRect();return [r.left+(x-S.view.x)*S.view.s,r.top+(y-S.view.y)*S.view.s]}", [x, y])

    def item(self, match):
        """Screen position of the first item whose name, label, shape or type matches."""
        return self.pg.evaluate("""m=>{const P=window.__shotplans,S=P.S,sc=P.cur(),r=document.querySelector('#cv').getBoundingClientRect();
          const it=sc.items.find(i=>[i.name,i.label,i.shape,i.type,i.kind].includes(m));if(!it)return null;
          let q=it;if(it.kind==='char'||it.kind==='cam')q=P.poseT(sc,it,S.beat);
          return [r.left+(q.x-S.view.x)*S.view.s,r.top+(q.y-S.view.y)*S.view.s]}""", match)

    def el(self, sel, nth=0):
        loc = self.pg.locator(sel).nth(nth)
        loc.scroll_into_view_if_needed()
        b = loc.bounding_box()
        return b['x'] + b['width'] / 2, b['y'] + b['height'] / 2

    def btn(self, text, exact=True):
        """A visible button by its text; exact unless told otherwise (has-text alone matches 'Living room' for 'Room')."""
        pat = re.compile(r'^[\s+]*' + re.escape(text) + (r'\s*$' if exact else ''), re.I)
        loc = self.pg.locator('button:visible').filter(has_text=pat).first
        loc.scroll_into_view_if_needed(timeout=5000)
        b = loc.bounding_box()
        return b['x'] + b['width'] / 2, b['y'] + b['height'] / 2

    # ---- cursor
    def move(self, x, y, sec=None, bow=True):
        x0, y0 = self.x, self.y
        dist = math.hypot(x - x0, y - y0)
        if dist < 1:
            return
        if sec is None:
            sec = min(1.5, max(.6, dist / 650))
        n = max(1, round(sec * FPS))
        nx, ny = -(y - y0), (x - x0)
        L = math.hypot(nx, ny) or 1
        b = min(40, dist * .08) if bow else 0
        for i in range(1, n + 1):
            t = ease(i / n)
            k = math.sin(math.pi * t) * b
            self.x = x0 + (x - x0) * t + nx / L * k
            self.y = y0 + (y - y0) * t + ny / L * k
            self.pg.mouse.move(self.x, self.y)
            self.frame()

    def press(self):
        self.pg.mouse.move(self.x, self.y)
        self.pg.mouse.down(); self.down = True
        self.ring = (self.x, self.y, self.n)
        self.hold(.15)

    def release(self):
        self.pg.mouse.up(); self.down = False
        self.hold(.12)

    def click(self, pos, after=.6, sec=None):
        self.move(*pos, sec=sec)
        self.hold(.2)
        self.press(); self.release()
        self.hold(after)

    def drag(self, *path, sec=None, after=.5):
        """Press here, pass through each point, release on the last."""
        self.press()
        for p in path:
            self.move(*p, sec=sec, bow=False)
        self.hold(.15)
        self.release()
        self.hold(after)

    def type(self, text, cps=11, clear=True):
        if clear:
            self.pg.keyboard.press('Control+A')
            self.pg.keyboard.press('Backspace')
            self.hold(.15)
        every = max(1, round(FPS / cps))
        for ch in text:
            self.pg.keyboard.type(ch)
            self.hold(every / FPS)
        self.hold(.35)

    def field(self, sel, text, after=.5):
        self.click(self.el(sel), after=.2)
        self.type(text)
        self.pg.keyboard.press('Tab')
        self.hold(after)

    # ---- shows a picture over the page (the exported PDF)
    def show(self, srcs, sec):
        self.pg.evaluate('s=>__t.show(s)', srcs)
        for i in range(10):
            self.pg.evaluate('o=>__t.showo(o)', (i + 1) / 10); self.frame()
        self.hold(sec)
        for i in range(10):
            self.pg.evaluate('o=>__t.showo(o)', 1 - (i + 1) / 10); self.frame()


# ---------------------------------------------------------------- serve the app over http (clipboard needs an origin)
def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{srv.server_address[1]}/index.html'


def faces_css():
    fdir = os.path.join(HERE, 'node_modules/@fontsource/barlow-semi-condensed/files')
    css = ''
    for w in (400, 500, 600, 700):
        b64 = base64.b64encode(open(f'{fdir}/barlow-semi-condensed-latin-{w}-normal.woff2', 'rb').read()).decode()
        css += f"@font-face{{font-family:'Barlow Semi Condensed';font-weight:{w};src:url(data:font/woff2;base64,{b64}) format('woff2')}}\n"
    for w in (400, 500, 600):
        css += f"@font-face{{font-family:'Inter';font-weight:{w};src:local('Inter')}}\n"
    return css


def main():
    if STILLS:
        os.makedirs(os.path.join(HERE, 'stills'), exist_ok=True)
        for f in os.listdir(os.path.join(HERE, 'stills')):
            os.remove(os.path.join(HERE, 'stills', f))
    url = serve()
    jspdf = os.environ.get('OVERHEADS_JSPDF') or os.path.join(ROOT, 'tests', 'node_modules', 'jspdf', 'dist', 'jspdf.umd.min.js')
    assert os.path.exists(jspdf), jspdf
    css = faces_css()
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': VW, 'height': VH}, device_scale_factor=SCALE, accept_downloads=True,
                            service_workers='block')
        ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=url.rsplit('/', 1)[0])
        pg = ctx.new_page()
        pg.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(status=200, body=css, content_type='text/css'))
        pg.route('**/cdnjs.cloudflare.com/**', lambda r: r.fulfill(status=200, path=jspdf, content_type='text/javascript'))
        pg.clock.install()
        pg.goto(url)
        pg.clock.run_for(800)
        pg.evaluate('document.fonts.ready')
        # the app's rAF animations read the timestamp argument; keep it on the same fake clock
        pg.evaluate('(()=>{const r=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>r(()=>cb(performance.now()))})()')
        pg.evaluate(OVERLAY)
        r = Rec(pg)
        pg.mouse.move(r.x, r.y)
        from script import script
        script(r)
        r.end_chapter()
        b.close()


if __name__ == '__main__':
    main()
