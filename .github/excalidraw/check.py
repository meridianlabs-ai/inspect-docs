"""Convert each sample diagram to SVG with the extension's converter.

Usage: python3 check.py <path/to/excalidraw-to-svg.mjs>

Fails if a conversion exits non-zero or does not write an SVG that parses,
has a positive size and draws something.
"""

import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

SVG = "{http://www.w3.org/2000/svg}"
SAMPLES = sorted((Path(__file__).parent / "samples").glob("*.excalidraw"))
OPTION_SETS = [[], ["--theme", "dark", "--background"], ["--padding", "20", "--scale", "2"]]


def problem(svg_path: Path) -> str | None:
    if not svg_path.is_file() or svg_path.stat().st_size == 0:
        return "no SVG written"
    try:
        root = ET.parse(svg_path).getroot()
    except ET.ParseError as e:
        return f"not valid XML: {e}"
    if root.tag != f"{SVG}svg":
        return f"root element is {root.tag}, not svg"
    if not all(float(root.get(dim, "0")) > 0 for dim in ("width", "height")):
        return f"size is {root.get('width')} x {root.get('height')}"
    if not any(el.tag in (f"{SVG}path", f"{SVG}text") for el in root.iter()):
        return "draws no path or text"
    return None


def main(converter: str) -> int:
    if not SAMPLES:
        print("no sample diagrams found")
        return 1
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        for sample in SAMPLES:
            for i, options in enumerate(OPTION_SETS):
                svg_path = Path(tmp) / f"{sample.stem}-{i}.svg"
                label = " ".join([sample.name, *options])
                result = subprocess.run(
                    ["node", converter, str(sample), str(svg_path), *options],
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                error = (
                    f"exit {result.returncode}\n{result.stderr.strip()}"
                    if result.returncode != 0
                    else problem(svg_path)
                )
                if error:
                    failures += 1
                    print(f"FAIL {label}: {error}")
                else:
                    print(f"ok   {label} ({svg_path.stat().st_size} bytes)")
    print(f"{failures} of {len(SAMPLES) * len(OPTION_SETS)} conversions failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
