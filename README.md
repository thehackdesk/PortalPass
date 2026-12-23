<p align="center">
  <img src="assets/banner-animated.svg" alt="PortalPass — rejected for 12 KB? Never again" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-34d399" alt="MIT license">
  <img src="https://img.shields.io/badge/python-3.10%2B-a78bfa" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/upload-none-f472b6" alt="No upload">
  <img src="https://img.shields.io/badge/account-none-94a3b8" alt="No account">
  <img src="https://img.shields.io/badge/presets-8-22d3ee" alt="8 presets">
  <img src="https://img.shields.io/badge/tests-11%2F11-34d399" alt="Tests 11/11">
</p>

<p align="center"><strong>Your photo was rejected for being 12 KB too big. PortalPass makes it pass — offline.</strong></p>

Every application portal has its own secret recipe: *exactly* 600×600 pixels,
*under* 240 KB, JPEG only. Miss by a little and the form rejects you — usually
after you have filled in everything else. The usual fix is uploading your ID
photo to a random website, or paying a shop to resize it.

PortalPass does it on your own machine, in one command, and **verifies the
result before you upload**: exact pixels, exact kilobyte ceiling, highest
quality that still fits. Batch mode prepares a whole folder at once — for a
class, a team, or an office that processes applications all day.

<p align="center">
  <img src="assets/demo-animated.svg" alt="Animated PortalPass terminal demo" width="100%">
</p>

## Contents

- [Quickstart](#quickstart)
- [Commands](#commands)
- [Presets](#presets)
- [How it works](#how-it-works)
- [Privacy](#privacy)
- [Honest limits](#honest-limits)
- [Agent skill](#agent-skill)
- [Tests](#tests)
- [Contributing](#contributing)
- [License](#license)

## Quickstart

```bash
git clone https://github.com/thehackdesk/PortalPass
cd PortalPass
pip install Pillow

python3 portalpass.py fit photo.jpg --preset passport-photo
python3 portalpass.py fit signature.jpg --preset signature
python3 portalpass.py batch ./applicants --preset square-profile
python3 portalpass.py check photo-ready.jpg --preset passport-photo
```

Custom rules from any form:

```bash
python3 portalpass.py fit photo.jpg --width 300 --height 400 --max-kb 50
```

## Commands

| Command | What it does |
|---|---|
| `fit <image> --preset NAME` | Resize + compress to spec, verify, save `<name>-ready.jpg` |
| `fit <image> --width W --height H --max-kb N` | Same, with your form's exact rules |
| `check <image> --preset NAME` | Verify pixels, KB, and format. Changes nothing |
| `batch <folder> --preset NAME` | Fit every image in a folder, one pass/fail report |
| `presets` | List built-in presets |

Options: `--min-kb`, `--format jpeg|png|webp`, `--mode crop|contain`,
`--out PATH`, `--json`. Exit code is `0` only when everything passes, so it
drops straight into a script or CI job.

## Presets

| Preset | Pixels | Ceiling | For |
|---|---|---|---|
| `passport-photo` | 600×600 | 240 KB | Square ID photo |
| `square-profile` | 400×400 | 100 KB | Profile photo |
| `signature` | 300×80 | 60 KB | Signature strip, paper whitened |
| `signature-wide` | 600×200 | 100 KB | Wide signature, paper whitened |
| `document-scan` | 1200×1600 | 500 KB | Document page |
| `thumbnail` | 1280×720 | 200 KB | Video thumbnail |
| `avatar` | 256×256 | 50 KB | Small PNG avatar |
| `strict-20kb` | 300×300 | 20 KB | Strict portal photo |

Signature presets whiten the paper and darken the ink, so a phone photo of a
signature on grey paper comes out clean. Presets are starting points — always
confirm against your form's own instructions, and use `--width/--height/--max-kb`
when they differ. A preset for a portal you use is a welcome pull request:
name, pixels, ceiling, and a link to the official requirement.

## How it works

<p align="center">
  <img src="assets/architecture.svg" alt="PortalPass pipeline" width="100%">
</p>

1. **Load** — camera rotation is honoured, then EXIF metadata (including
   location) is dropped, never copied to the output.
2. **Resize exactly** — crop-to-fill for photos, contain-on-white for
   signatures and documents, so faces are never stretched.
3. **Search quality** — binary search finds the highest JPEG/WebP quality
   whose actual bytes fit under the ceiling. No guessing with sliders.
4. **Verify** — the saved file is measured again: pixels, kilobytes, format.
   `PASS` means the file on disk meets the spec, not that it should.

## Privacy

Everything runs locally. No upload, no account, no analytics, no watermark.
An ID photo is one of the most sensitive files a person owns — it should never
need to visit a stranger's server just to become 40 KB smaller.

## Honest limits

- PortalPass knows only the rules you give it. It cannot read your form, and
  no tool can guarantee a third party accepts a file.
- Some combinations are impossible (a detailed photo at huge pixels under a
  tiny ceiling). PortalPass then says so instead of silently breaking a rule.
- A minimum-size floor is never met by padding junk bytes into the file. If
  the honest output is below the floor, it tells you to raise the dimensions.
- Face position is not judged. Crop is centred; check the preview yourself
  for ID photos with strict head-position rules.

## Agent skill

`skill/portalpass/` contains an agent skill (`SKILL.md` + script). Copy that
folder into your agent's skills directory, or zip it as `portalpass.skill`,
then ask: *"Use portalpass to make this photo 600x600 and under 240 KB."*

## Tests

```bash
python3 -m unittest discover -s tests -v
```

11 tests: exact pixels, strict ceilings, signature whitening, check mode,
no-junk-padding, EXIF stripping, PNG avatars, batch JSON, custom specs.

## Contributing

Presets with an official source link, new formats, and edge-case fixes are
welcome. Keep it offline, keep it honest, and add a test for every fix.

## License

MIT — see [LICENSE](LICENSE).
