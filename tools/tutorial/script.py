"""What the tutorial does, chapter by chapter. Plan coordinates are feet: x right, y down; the room is 16 x 13."""


def aim_only(r, name):
    """Click Aim at buttons until only `name` is on (a selected chip carries a check mark)."""
    pg = r.pg
    for _ in range(3):
        state = pg.eval_on_selector_all('button[data-act="aimto"]', 'bs=>bs.map(b=>[b.textContent.trim(),b.getAttribute("aria-pressed")==="true"])')
        todo = [t for t, on in state if t != 'Nobody' and (on != (t == name))]
        if not todo:
            return
        r.click(r.el(f'button[data-act="aimto"]:has-text("{todo[0]}")'), after=.7)


def script(r):
    pg = r.pg

    # ------------------------------------------------------------ 1
    r.chapter(1, 'Start a plan', 'start')
    r.say('Overheads plans camera coverage from above: the room, the people, and what each camera sees.')
    r.say('Plans are saved in this browser. Start with a blank room.', lead=.8)
    r.click(r.el('#emptyNew'))
    r.say('Name the location, then give its width and depth in feet.')
    r.click(r.el('#nr-name'), after=.2); r.type('Living room')
    r.click(r.el('#nr-w'), after=.2); r.type('16')
    r.click(r.el('#nr-d'), after=.2); r.type('13')
    r.say('Click Create, and the walls are drawn for you.')
    r.click(r.btn('Create'), after=1.2)

    # ------------------------------------------------------------ 2
    r.chapter(2, 'Build the room', 'room')
    r.say('Set is the room itself: walls, windows, doors and furniture. These buttons add each one.')
    r.move(*r.btn('Room'), sec=1.0); r.move(*r.btn('Furniture'), sec=.8); r.move(*r.btn('Light'), sec=.8); r.hold(.4)
    r.say('Add a window from the Room menu.')
    r.click(r.btn('Room')); r.click(r.btn('Window'))
    r.say('It lands in the middle of the room. Drag it to a wall and it snaps into the wall.')
    r.move(*r.item('window'))
    r.drag(r.px(0, 6.5), sec=1.3)
    r.say('Type a width to size it. This one is six feet.')
    r.field('#f-w', '6')
    r.say('Add a door the same way, then drag it onto the wall by the corner.')
    r.click(r.btn('Room')); r.click(r.btn('Door'))
    r.move(*r.item('door'))
    r.drag(r.px(12, 13), sec=1.3)
    r.say('Furniture works the same way. Pick a piece from the Furniture menu.')
    r.click(r.btn('Furniture')); r.click(r.btn('Sofa'))
    r.say('Drag the sofa against the back wall.')
    r.move(*r.item('sofa'))
    r.drag(r.px(8, 1.8), sec=1.1)
    r.say('Add an armchair and set it across from the sofa.')
    r.click(r.btn('Furniture')); r.click(r.btn('Armchair'))
    r.move(*r.item('armchair'))
    r.drag(r.px(7.5, 9.5), sec=1.1)
    r.say('Pull the small dot to turn it, so the chair faces the sofa.')
    h = r.el('circle[data-handle="rot"]')
    r.move(*h)
    cx, cy = r.item('armchair')
    rad = cy - h[1]
    r.drag((cx + rad * .75, cy - rad * .65), (cx + rad, cy), (cx + rad * .7, cy + rad * .7), (cx, cy + rad), sec=.45)
    print('armchair turned to', pg.evaluate("window.__shotplans.cur().items.find(i=>i.shape==='armchair').r"), flush=True)
    r.click(r.px(13.5, 3), after=.4)   # empty floor: deselect

    # ------------------------------------------------------------ 3
    r.chapter(3, 'Light the room', 'light')
    r.say('Lights live in Set too. A broad source is a softbox, a book light, or a big diffused unit.')
    r.click(r.btn('Light')); r.click(r.btn('Broad source', exact=False))
    r.say('Drag it into place beside the sofa.')
    r.move(*r.item('broad'))
    r.drag(r.px(13, 5.5), sec=1.1)
    r.say('Pull its dot to aim it. The light falls across the room and shows up in every camera frame.')
    h = r.el('circle[data-handle="rot"]')
    r.move(*h)
    cx, cy = r.item('broad')
    rad = cy - h[1]
    import math
    a = math.radians(-58)   # point up and to the left, toward the sofa
    r.drag((cx + math.sin(a) * rad, cy - math.cos(a) * rad), sec=.9)
    r.say('Output sets how bright it is.')
    s = pg.locator('#f-level').bounding_box()
    val = float(pg.eval_on_selector('#f-level', 'e=>(e.value-e.min)/(e.max-e.min)'))
    r.move(s['x'] + s['width'] * val, s['y'] + s['height'] / 2)
    r.drag((s['x'] + s['width'] * .9, s['y'] + s['height'] / 2), sec=1.0)
    r.click(r.px(3, 11), after=.6)

    # ------------------------------------------------------------ 4
    r.chapter(4, 'Place the talent', 'talent')
    r.say('Shots holds the people and cameras. Switch to Shots.')
    r.click(r.btn('Shots'), after=1.0)
    r.say('Add talent by name. Each person keeps the same name and color in every shot.')
    r.click(r.btn('Talent'))
    r.click(r.el('#cast-name'), after=.2); r.type('Maya')
    r.click(r.btn('Add and place'), after=.8)
    r.say('Drop her on the sofa and she sits.')
    r.move(*r.item('Maya'))
    r.drag(r.px(8.4, 2.0), sec=1.0, after=.8)
    r.say('Add the interviewer and drop him in the armchair.')
    r.click(r.btn('Talent'), after=.8)
    r.click(r.el('#cast-name'), after=.2); r.type('Interviewer')
    r.click(r.btn('Add and place'), after=.8)
    r.move(*r.item('Interviewer'))
    r.drag(r.px(7.5, 9.6), sec=1.0, after=.8)
    r.say('Set who he faces. He turns toward Maya and keeps facing her when she moves.')
    r.click(r.el('button[data-act="look"]:has-text("Maya")'), after=1.0)
    r.click(r.px(13.5, 11), after=.5)

    # ------------------------------------------------------------ 5
    r.chapter(5, 'Add cameras', 'cameras')
    r.say('Add a camera. The panel on the right shows what its lens sees.')
    r.click(r.btn('Camera'), after=1.2)
    r.say("Drag it behind the interviewer's shoulder.")
    r.move(*r.item('A'))
    r.drag(r.px(9.2, 10.7), sec=1.3, after=1.0)
    r.say('Aim at picks who the camera follows. It is on Maya, so it stays on her wherever she goes.')
    aim_only(r, 'Maya')
    r.move(*r.el('button[data-act="aimto"]:has-text("Maya")'), sec=1.0); r.hold(1.2)
    r.say('Type a focal length, or drag the lens slider. This is a 35mm.')
    r.field('#f-lensmm', '35', after=1.4)
    r.say('Add a second camera for another angle. Cameras are lettered A, B, C as you add them.')
    r.click(r.px(13.5, 11), after=.3)
    r.click(r.btn('Camera'), after=.8)
    r.click(r.btn('New camera'), after=1.0)
    r.move(*r.item('B'))
    r.drag(r.px(13.2, 8.2), sec=1.3, after=.6)
    aim_only(r, 'Maya')
    r.say('Click the empty floor to see every camera frame side by side.')
    r.click(r.px(3, 11.5), after=2.0)

    # ------------------------------------------------------------ 6
    r.chapter(6, 'Block a move with beats', 'beats')
    r.say('A beat is a moment in the shot. Add one, and everyone carries over from the last.')
    r.click(r.el('#addBeat'), after=1.0)
    r.say('In beat 2, Maya gets up and walks to the window.')
    r.move(*r.item('Maya'))
    r.drag(r.px(2.0, 6.0), sec=1.6, after=1.0)
    r.say('The faint figure is where she was. The interviewer turns to follow her.')
    r.click(r.px(13.5, 11.5), after=1.5)
    r.say('Both cameras are locked off, so their frames tell you if she stays in the shot.')
    r.hold(1.0)
    r.say('Press play to watch the move in every camera.')
    r.click(r.el('#playBtn'), after=3.0)
    r.say("The red notes under the frames say one locked-off frame can't hold her in both beats.")
    r.move(*r.el('#side'), sec=1.0); r.hold(.8)
    r.say('Select a camera and set Beats to Moves per beat. It re-aims for each beat, the way an operator would.')
    r.click(r.item('A'), after=.8)
    r.click(r.btn('Moves per beat'), after=1.0)
    r.click(r.item('B'), after=.8)
    r.click(r.btn('Moves per beat'), after=1.0)
    r.say('Now both cameras keep her in frame through the move.')
    r.click(r.px(3, 11.5), after=.5)
    r.click(r.el('#playBtn'), after=3.0)

    # ------------------------------------------------------------ 7
    r.chapter(7, 'Add shots', 'shots')
    r.say('Every shot gets a slate code: the scene number, then a letter. This is 1A.')
    r.move(*r.el('#shotBtn'), sec=1.0)
    r.say('Open the shot list to add a shot. Duplicate this one to set up the reverse.')
    r.click(r.el('#shotBtn'), after=1.0)
    r.click(r.btn('Duplicate shot', exact=False), after=1.2)
    r.say('Now you are in 1B. Move camera A across the room to cover the interviewer.')
    r.move(*r.item('A'))
    r.drag(r.px(8.2, 4.6), sec=1.4, after=.8)
    aim_only(r, 'Interviewer')
    r.hold(1.0)
    r.say('The arrows step through shots. Each one keeps its own cameras, people and beats.')
    r.click(r.px(13.5, 11.5), after=.4)
    r.click(r.el('#shotPrev'), after=1.4)
    r.click(r.el('#shotNext'), after=1.4)

    # ------------------------------------------------------------ 8
    r.chapter(8, 'Export and share', 'export')
    r.say('Share holds the exports: a PDF of every shot, a shot list, a spreadsheet, and the plan file.')
    r.click(r.el('#moreBtn'), after=1.0)
    r.move(*r.el('[data-m="pdf"]'), sec=.8); r.move(*r.el('[data-m="list"]'), sec=.5)
    r.move(*r.el('[data-m="csv"]'), sec=.5); r.move(*r.el('[data-m="export"]'), sec=.5); r.hold(.6)
    r.say('PDF: all shots makes a page with every shot on the overhead, then a page for each setup.')
    got = []
    pg.on('download', lambda d: got.append(d))
    r.click(r.el('[data-m="pdf"]'), after=.5)
    for _ in range(int(8 * 30)):
        if got:
            break
        r.frame()
    import os, subprocess, base64, glob
    pdf = os.path.join(os.path.dirname(__file__), 'out', 'tutorial-plan.pdf')
    os.makedirs(os.path.dirname(pdf), exist_ok=True)
    got[0].save_as(pdf)
    for f in glob.glob(pdf[:-4] + '-p*.png'):
        os.remove(f)
    subprocess.run(['pdftoppm', '-png', '-r', '72', '-f', '1', '-l', '2', pdf, pdf[:-4] + '-p'], check=True)
    pages = sorted(glob.glob(pdf[:-4] + '-p*.png'))
    srcs = ['data:image/png;base64,' + base64.b64encode(open(f, 'rb').read()).decode() for f in pages]
    r.hold(.5)
    r.say('These are its first two pages. The plan is drawn the way you set it up.', lead=.3)
    r.show(srcs, 5.5)

    r.say('Copy for AI puts the whole plan on your clipboard, with instructions any AI chat can follow.')
    r.click(r.el('#moreBtn'), after=.8)
    r.click(r.el('[data-m="ai"]'), after=1.5)
    if pg.locator('#sheet:visible button:has-text("Done")').count():
        r.click(r.btn('Done'), after=.5)
    r.say('Paste it into an AI chat and ask for a change, like adding a wide camera in the doorway.')
    r.hold(1.0)
    text = pg.evaluate('navigator.clipboard.readText()')
    reply = ai_reply(pg, text)
    r.say("Bring the reply back with Paste overhead. Words around the plan don't matter.")
    r.click(r.el('#moreBtn'), after=.8)
    r.click(r.el('[data-m="paste"]'), after=1.0)
    r.click(r.el('#ovPaste'), after=.4)
    pg.fill('#ovPaste', reply)
    r.hold(1.5)
    r.say('It tells you what changed. Replace swaps in the new version, and Undo brings back the old one.')
    r.move(*r.el('#ovPrev'), sec=1.0); r.hold(1.5)
    r.click(r.el('#sheet button[data-c="replace"]'), after=1.5)
    r.say('Camera C is now in the doorway. Click it to see its frame.')
    r.click(r.item('C'), after=2.5)

    # ------------------------------------------------------------ 9
    r.chapter(9, 'Take it with you', 'phone')
    r.say('Overheads is free and open source. It lives at jessedana.github.io/overheads.')
    r.say('On a phone, open that link and add it to your home screen. It works offline once it has loaded.')
    r.click(r.px(3, 11.5), after=.3)
    r.say('Your plans stay on the device you made them on. Share › Plan file saves a copy you can open anywhere.')
    r.click(r.el('#moreBtn'), after=.8)
    r.move(*r.el('[data-m="export"]'), sec=1.0)
    r.hold(2.0)


def ai_reply(pg, text):
    """The kind of reply an AI sends back: a sentence and the edited plan. Built from the copied plan, plus camera C."""
    import json, re
    plan = json.loads(text[text.index('Plan:') + 5:].strip())
    shot = pg.evaluate('window.__shotplans.S.shotId')
    sh = next(s for s in plan['shots'] if s['id'] == shot)
    nb = len(sh['beats'])
    maya = next(i for i in plan['items'] if i['kind'] == 'char' and i.get('shot') == shot and i.get('name') == 'Maya')
    plan['rig'].append({'id': 'camC', 'name': 'C', 'color': '#e0a24a'})
    pose = {'x': 11.9, 'y': 12.2, 'r': 0, 'f': 24, 'aim': maya['id'], 'h': 5}
    plan['items'].append({'id': 'camC-1', 'kind': 'cam', 'name': 'C', 'color': '#e0a24a', 'shot': shot, 'held': True,
                          'rig': 'camC', 'k': [dict(pose) for _ in range(nb)]})
    return ('Here is the plan with a wide camera C in the doorway, 24mm at 5 feet, aimed at Maya:\n\n```json\n'
            + json.dumps(plan) + '\n```')
