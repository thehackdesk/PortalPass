---
name: portalpass
description: Make a photo or signature pass an upload form offline — exact pixels and exact kilobyte ceiling, verified, with batch mode. Use when a portal rejects an image for size or dimensions, or many application photos need preparing.
---

# PortalPass

Rejected for a few KB? Fix it locally. The image never leaves the machine.

## Run

```bash
pip install Pillow
python3 scripts/portalpass.py fit photo.jpg --preset passport-photo
python3 scripts/portalpass.py fit signature.jpg --preset signature
python3 scripts/portalpass.py batch ./applicants --preset square-profile
python3 scripts/portalpass.py check photo-ready.jpg --preset passport-photo
python3 scripts/portalpass.py fit photo.jpg --width 300 --height 400 --max-kb 50
python3 scripts/portalpass.py presets
```

## Rules

- Ask for the form's exact rules (pixels, KB ceiling/floor, format) if no preset matches. Never guess a portal's requirements.
- Report PASS/FAIL with measured pixels and KB from the tool output. Never claim a pass you did not measure.
- Never upload the user's ID photo anywhere to resize it.
- A minimum-size floor is never met by padding junk bytes; say so and suggest larger dimensions.
- Presets are starting points; remind the user to confirm against the form's own instructions.
