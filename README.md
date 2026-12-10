<p align="center"><img src="docs/logo.svg" width="96" alt=""></p>

# Overheads

Plan camera coverage from overhead and see what each camera frames while you block. Draw the room, put your talent and cameras in it, step through the beats of each shot, and every camera's frame updates as you move things: lens, height, tilt, who's in frame and how they're cut, and how far each person is from the plane of focus.

It's one HTML file. There's no build step, no server and no account. It runs in a browser on a phone, tablet or laptop, saves to that device, and can be installed as an app that works offline.

![Overheads on a laptop](docs/screenshot-desktop.png)

<img src="docs/screenshot-phone.png" width="320" alt="Overheads on a phone">

## Watch the tutorial

[![The tutorial: building a scene in Overheads from a blank start](docs/tutorial/poster.jpg)](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4)

A seven-minute walkthrough that starts from the empty screen and builds one scene: a living room, a light, an interview with two people and two cameras, a move, a second shot, the PDF, and the round trip through an AI chat. Captions explain each step, and there's no sound. Chapters:

- [Start a plan](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4#t=0) 0:00
- [Build the room](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4#t=32) 0:32
- [Light the room](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4#t=99) 1:39
- [Place the talent](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4#t=134) 2:14
- [Add cameras](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4#t=176) 2:56
- [Block a move with beats](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4#t=229) 3:49
- [Add shots](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4#t=300) 5:00
- [Export and share](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4#t=338) 5:38
- [Take it with you](https://jessedana.github.io/overheads/docs/tutorial/overheads-tutorial.mp4#t=413) 6:53

The AI reply pasted in the export chapter was written for the video, to show the steps; it isn't a real AI's answer.

## Use it

Open it at **https://jessedana.github.io/overheads/**, or open `index.html` from this repo in any browser.

To keep it on your phone as an app: on an iPhone, open the link in Safari, tap **Share**, then **Add to Home Screen**. On Android, open it in Chrome, tap the three-dot menu, then **Add to Home screen** (or **Install app**). It opens full screen, and once it has been opened with a connection it also works with no signal, which helps on set.

Plans are saved in the browser or installed app you made them in, after every change. On an iPhone, the Home Screen app and Safari keep separate storage. To move a plan to another device, or to keep a copy you control, use **Share → Plan file**, then **Import plan file…** in the production menu.

To have plans follow you between devices, connect Dropbox: production menu → **Dropbox** → **Connect Dropbox…**, and sign in. Overheads can only see its own folder, `Dropbox/Apps/Overheads`. Each production gets a folder there with its plan (`plan.json`), its scout photos (`photos/`) and its room scans (`scans/`). Connect the same Dropbox on another device and the productions appear there. Changes are checked when the app comes back to the front and every two minutes; when two devices change the same production, the changes merge, and where both changed the same thing the device that saves last keeps its version and Undo shows the other. Deleting a production on one device leaves its folder in Dropbox. Photos and scans are also kept on each device, so they open with no signal.

## What it does

- **Productions, scenes, shots and beats.** Scenes run in story order. Each scene picks a location, and each shot has beats for the moves inside it. Shot codes follow the slate: 25A, 25B and so on, skipping I and O.
- **Locations.** Walls, doors and windows belong to a location and are shared by the scenes set there; a scene can keep its own copy when the room changes in the story. Furniture, lights and diffusion belong to each scene. You can bring them in from any other scene, which is how you reuse a day look or a night look.
- **Cameras.** Real sensor sizes for common bodies, recording modes, anamorphic desqueeze and aspect ratios. Aim at one or more people, place them in frame, and match focus distances. A camera is either locked off or moves per beat.
- **Talent.** Pictogram figures that stand, walk or sit, face a camera or another person, and move along curved paths between beats.
- **Lighting.** Lights and diffusion frames are drawn on the plan, and their effect shows in the frames.
- **Room scans.** Import a textured mesh scan of the location (a `.glb` export from an iPhone LiDAR app such as Scaniverse): production menu → **From a room scan…** for a new production, or **Room → Room scan** for the current location. It shows from above under the plan, can draw the room's walls for you, and appears behind the talent in each camera's frame. A scan is kept on the device that imported it, and in Dropbox when it's connected.
- **Output.** A PDF for crew, with an overview of every setup at each location, a page per beat and a shot list grouped by scene. You can also export a text shot list, or copy and download the shot list as a spreadsheet. When a production has scout photos or a room scan, the spreadsheet adds **Scout photos** and **Room scan** columns saying where each is kept (its Dropbox path, or this device). A spreadsheet shot list (Scene, Shot, Int/Ext, Time, Location, Shot Type, Shot Description, Special Tools, Synopsis, Notes) can be imported as well.

## Using it with an AI

Any chat AI can edit a plan. **Share → Copy for AI** copies the current plan as JSON, with a short set of instructions that explain the format. Paste that into ChatGPT, Claude or another assistant and ask for what you want, for example "add a two-shot from the window side" or "block scene 4 like scene 2, but at night". Then copy its whole reply and use **Share → Paste overhead…**. Overheads finds the plan in the reply and shows what changed. You can replace the current production with it, or add it as a new one. Undo takes a replacement back.

The full plan format is documented in [docs/FORMAT.md](docs/FORMAT.md), for scripts and for anyone who wants an AI model to write plans from scratch.

## Privacy

Nothing is sent anywhere unless you connect Dropbox, and then only to your own Dropbox, straight from your browser. Plans, and a tally of which controls get used, are kept in your browser's storage; with Dropbox connected, the sign-in is kept there too. The page loads jsPDF from cdnjs for PDF export, three.js from jsDelivr for room scans, and the Inter typeface from Google Fonts.

## Development

All the code is in `index.html`. The regression suite drives that file in headless Chrome with Playwright:

```
cd tests
npm install                      # jsPDF, served to the page under test
pip install -r requirements.txt  # pytest, playwright
python -m pytest -q              # about 9 minutes
```

Dropbox needs an app key, registered at dropbox.com/developers (Scoped access, App folder, `files.content.read` and `files.content.write`, your page's address as a redirect URI). It's the `DBX_KEY` constant in `index.html`; with it empty, the Dropbox item doesn't appear. The key isn't secret: sign-in uses PKCE, with no app secret.

Chrome is expected at `/usr/bin/google-chrome`; set `OVERHEADS_CHROME` to use another browser binary. The suite also runs the page with a stub of the claude.ai host runtime, which is where the app started: inside claude.ai it can share plans across devices and let Claude read and write them.

The tutorial video is rendered from the app itself by `tools/tutorial`: a script drives the page in headless Chromium, draws the cursor and writes a captioned clip per chapter. What happens on screen is in `tools/tutorial/script.py`, so after a change to the interface the video can be made again rather than re-recorded. Setup is at the top of `tools/tutorial/tutorial.py`.

## Origins

Built by Jesse Dana, a documentary director and cinematographer, for planning his own shoots. The code was written with Claude.

The figures are drawn from the AIGA / US Department of Transportation Symbol Signs (1974), which are in the public domain.

## Licence

Copyright (C) 2026 Jesse Dana.

Licensed under the GNU Affero General Public License v3.0 only. See [LICENSE](LICENSE). In short, you may use, change and share it, but if you distribute a modified version, or run one as a service for other people, you must publish its source under the same licence.
