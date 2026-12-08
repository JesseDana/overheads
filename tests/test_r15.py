"""v45: where new things land, trackpad and slider gestures, handles over other pieces, size checks, paste preview words."""
import json
import math


def room():
    return {'name': 'Place test', 'schemaVersion': 2, 'cast': [{'id': 'c1', 'name': 'Maya', 'color': '#e5675f'}, {'id': 'c2', 'name': 'Ben', 'color': '#5b8def'}],
            'rig': [{'id': 'rA', 'name': 'A'}],
            'shots': [{'id': 's1', 'name': '', 'beats': [{'id': 'b1', 'name': ''}]}],
            'items': [{'id': 'w1', 'kind': 'wall', 'x1': 0, 'y1': 0, 'x2': 20, 'y2': 0, 't': .45}, {'id': 'w2', 'kind': 'wall', 'x1': 20, 'y1': 0, 'x2': 20, 'y2': 16, 't': .45},
                      {'id': 'w3', 'kind': 'wall', 'x1': 20, 'y1': 16, 'x2': 0, 'y2': 16, 't': .45}, {'id': 'w4', 'kind': 'wall', 'x1': 0, 'y1': 16, 'x2': 0, 'y2': 0, 't': .45},
                      {'id': 'm', 'kind': 'char', 'shot': 's1', 'cast': 'c1', 'k': [{'x': 10, 'y': 5, 'r': 180, 'ps': 'stand'}]},
                      {'id': 'A', 'kind': 'cam', 'shot': 's1', 'rig': 'rA', 'k': [{'x': 10, 'y': 13, 'r': 0, 'f': 35, 'h': 5, 'aim': 'm'}]},
                      {'id': 'sofa', 'kind': 'furn', 'shape': 'sofa', 'x': 4, 'y': 3, 'w': 7, 'h': 3, 'r': 0}]}


def seg_d(px, py, x1, y1, x2, y2):
    ex, ey = x2 - x1, y2 - y1
    L = ex * ex + ey * ey or 1
    u = max(0, min(1, ((px - x1) * ex + (py - y1) * ey) / L))
    return math.hypot(px - x1 - ex * u, py - y1 - ey * u)


def add(app, kind, opt=None):
    return app.js("([k,o])=>{const P=window.__shotplans;P.addItem(k,o||{});return P.cur().items.slice(-1)[0]}", [kind, opt])


def test_set_pieces_spread_out(open_app):
    app = open_app({'p': room()})
    app.space('set')
    spots = [(it['x'], it['y']) for it in (add(app, 'furn', {'shape': 'armchair'}) for _ in range(4))]
    assert len(set(spots)) == 4, spots
    for i, a in enumerate(spots):
        for b in spots[i + 1:]:
            assert math.hypot(a[0] - b[0], a[1] - b[1]) >= 2.8, spots
    for x, y in spots:
        assert not (abs(x - 4) < 3.5 + 1.4 and abs(y - 3) < 1.5 + 1.4), 'armchair landed on the sofa'


def test_doors_and_windows_go_on_a_wall(open_app):
    app = open_app({'p': room()})
    app.space('set')
    walls = [(0, 0, 20, 0), (20, 0, 20, 16), (20, 16, 0, 16), (0, 16, 0, 0)]
    wins = [add(app, 'window') for _ in range(3)]
    for w in wins:
        assert min(seg_d(w['x'], w['y'], *s) for s in walls) < .05, w
    cs = [(w['x'], w['y']) for w in wins]
    for i, a in enumerate(cs):
        for b in cs[i + 1:]:
            assert math.hypot(a[0] - b[0], a[1] - b[1]) >= 3, cs
    d = add(app, 'door')
    assert min(seg_d(d['x'], d['y'], *s) for s in walls) < .05, d


def test_new_talent_lands_out_of_the_cameras_line(open_app):
    app = open_app({'p': room()})
    app.space('shots')
    p = app.js("()=>{const P=window.__shotplans,sc=P.cur();return P.landingPose(sc,'c2')}")
    assert seg_d(p['x'], p['y'], 10, 13, 10, 5) > 1.4, p


def test_trackpad_pans_and_pinch_zooms(open_app):
    app = open_app({'p': room()})
    pg = app.page
    pg.mouse.move(600, 400)
    v0 = app.js("()=>({...window.__shotplans.S.view})")
    pg.mouse.wheel(40, 30)
    app.wait(100)
    v1 = app.js("()=>({...window.__shotplans.S.view})")
    assert v1['s'] == v0['s'] and v1['x'] > v0['x'] and v1['y'] > v0['y'], (v0, v1)
    pg.keyboard.down('Control')
    pg.mouse.wheel(0, -20)
    pg.keyboard.up('Control')
    app.wait(100)
    assert app.js("()=>window.__shotplans.S.view.s") > v1['s']


def test_vertical_swipe_on_the_lens_slider_keeps_the_lens(open_app):
    app = open_app({'p': room()}, device='phone')
    app.space('shots')
    app.select('A')
    app.wait(400)
    el = app.page.locator('#insp-m #f-lens')
    bb = el.bounding_box()
    x, y = bb['x'] + bb['width'] * .3, bb['y'] + bb['height'] / 2
    cdp = app.page.context.new_cdp_session(app.page)

    def swipe(dx, dy):
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
        for i in range(1, 9):
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x + dx * i / 8, 'y': y + dy * i / 8}]})
            app.wait(16)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        app.wait(300)
    swipe(3, -110)
    assert app.pose('A')['f'] == 35


def test_handle_wins_over_a_piece_on_top(open_app):
    sc = room()
    sc['items'].append({'id': 'neg', 'kind': 'frame', 'type': 'neg', 'size': 4, 'x': 7.6, 'y': 4.6, 'r': 0})
    app = open_app({'p': sc}, device='phone')
    app.space('set')
    app.select('sofa')
    app.set_view(s=30, x=-1, y=-1)
    app.wait(500)
    h = app.js("()=>{const h=document.querySelector('#overG .hnd[data-handle=\"size\"]'),r=document.querySelector('#cv').getBoundingClientRect();return [r.left+ +h.getAttribute('cx'),r.top+ +h.getAttribute('cy')]}")
    app.touch_drag(h[0], h[1], h[0] + 40, h[1] + 12)
    app.wait(300)
    assert app.item('sofa')['w'] > 7.5 and app.S('sel') == 'sofa'


def test_sizes_are_held_to_a_range(open_app):
    app = open_app({'p': room()})
    app.space('set')
    app.select('sofa')
    app.wait(300)
    f = app.page.locator('#insp-d #f-w')
    f.fill('-3')
    f.press('Enter')
    app.wait(200)
    assert app.item('sofa')['w'] > 0
    f = app.page.locator('#insp-d #f-w')
    f.fill('900')
    f.press('Enter')
    app.wait(200)
    assert app.item('sofa')['w'] <= 500


def test_paste_preview_names_what_changed(open_app):
    app = open_app({'p': room()})
    d = app.js("()=>JSON.parse(JSON.stringify(window.__shotplans.cur()))")
    d['items'].append({'id': 'lamp1', 'kind': 'furn', 'shape': 'lamp', 'x': 15, 'y': 12, 'w': 1.2, 'h': 1.2, 'r': 0})
    app.open_more('paste')
    app.page.fill('#ovPaste', json.dumps(d))
    app.wait(200)
    t = app.page.inner_text('#ovPrev')
    assert 'added Floor lamp' in t and 'brought back' not in t and 'location settings' not in t and 'scenes' not in t.split('changed:')[1], t
