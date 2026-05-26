---
name: read-image
description: Use when the user provides an image file path and asks to view, analyze, or describe it. Triggers on "看图", "读图", "看看这张图", "图片分析", "这张图", or when user attaches a .png/.jpg/.gif/.webp path. Also use when the Read tool returns "[Unsupported Image]" — this skill provides fallback approaches.
---

# Read Image

## Overview

Read image files and describe their content. When direct Read tool fails, fall back to Python/Pillow for conversion or metadata extraction.

## When to Use

- User provides an image path and asks "你看看" / "看图" / "读图"
- User says "图片分析" or asks about a screenshot
- Read tool returns `[Unsupported Image]`
- Need to debug why an image can't be viewed

## Workflow

```
Read(image_path) → success? → Done
                 → "[Unsupported Image]"?
                   → Bash: check file type + size
                   → Try Pillow conversion to PNG
                   → Try extracting EXIF/metadata
                   → Fallback: pixel statistics
```

## Quick Reference

| Step | Tool | What to check |
|------|------|---------------|
| 1 | Read | Direct read (works for most PNG/JPG) |
| 2 | Bash `file` | Verify it's actually an image |
| 3 | Bash `python -c "from PIL import Image..."` | Convert format / resize |
| 4 | Bash `python -c "from PIL import Image..."` | Extract metadata (size, mode, EXIF) |

## Implementation

### Step 1: Try Read tool directly

Always try Read tool first — the multimodal model can handle most images.

### Step 2: If Read fails, diagnose the file

```bash
file "image_path"              # Confirm it's an image
ls -la "image_path"            # Check file size
```

### Step 3: Convert with Pillow

```bash
python -c "
from PIL import Image
img = Image.open('image_path')
print(f'Format: {img.format}, Size: {img.size}, Mode: {img.mode}')
# Convert to PNG for better compatibility
img.save('_converted.png', 'PNG')
print('Saved as _converted.png')
"
```

Then try `Read` on `_converted.png`.

### Step 4: If still failing, extract metadata

```bash
python -c "
from PIL import Image
img = Image.open('image_path')
print(f'Format: {img.format}')
print(f'Size: {img.size[0]}x{img.size[1]} pixels')
print(f'Mode: {img.mode}')
# Check for EXIF
exif = img.getexif()
if exif:
    for k, v in exif.items():
        print(f'EXIF {k}: {v}')
# Sample pixel colors
if img.mode == 'RGBA':
    img = img.convert('RGB')
colors = img.getcolors(maxcolors=10)
if colors:
    print('Top colors:', sorted(colors, reverse=True)[:5])
"
```

## Common Mistakes

- **Forgetting to check file exists** — always `ls` first
- **Not converting format** — some tools choke on WebP/GIF, convert to PNG first
- **Reading too-large images** — resize to max 2000px before read: `img.thumbnail((2000, 2000))`
- **Not cleaning up** — always `rm _converted.png` after done
