#!/usr/bin/env python3
"""setup_deps.py: installs and checks dependencies (assumes network access. No offline bundle)
Usage: python3 setup_deps.py          install, then check
       python3 setup_deps.py --check  check only (exit code 0 means pass)
Installs: pptxgenjs 3.12.0(npm), python-pptx, pypdf 6.19 or later, python-hwpx 7.3.1 or later and below 8, python-hwpx-automation 8.3.1 or later and below 9, pyhwp, markitdown(pip)
Checks: NanumGothic, node, soffice, pdftoppm (how an operating system level install is done and allowed differs by execution environment, so this script only checks these)
Viewing hwpx as PDF additionally needs rhwp(https://github.com/edwardkim/rhwp) or the LibreOffice H2Orestart extension
"""
import re
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYPDF_MIN = "6.19"  # Lowest version verified for PDF image extraction (decode_as_image). 3.x often fails to decode images
# Supported range of python-hwpx and python-hwpx-automation (lower bound inclusive, upper bound exclusive).
# Both packages remove public names only at a major boundary, so the upper bound is the next major. The lower bound is the version parse_input.py was verified with
HWPX_RANGES = {"python-hwpx": ("7.3.1", "8"), "python-hwpx-automation": ("8.3.1", "9")}
PIP_PKGS = ["python-pptx", f"pypdf>={PYPDF_MIN}", *(f"{name}>={low},<{high}" for name, (low, high) in HWPX_RANGES.items()),
            "pyhwp", "markitdown[all]", "pdfplumber", "pillow", "numpy", "lxml"]
NPM_PKG = "pptxgenjs@3.12.0"


def run(cmd, check=False):
    print("$", " ".join(cmd))
    return subprocess.run(cmd, check=check).returncode


def install():
    # Install package by package so a build failure in one package (e.g. pyhwp with its old setup.py) does not block the rest
    failed = [pkg for pkg in PIP_PKGS if run([sys.executable, "-m", "pip", "install", "-q", pkg]) != 0]
    if failed:
        print(f"pip install failed: {', '.join(failed)} (check the error log of each package. The other packages are installed)")
    if not (ROOT / "package.json").exists():
        run(["npm", "init", "-y"], check=False)
    run(["npm", "install", "--silent", "--save-exact", NPM_PKG], check=False)
    if not font_ok():
        print("NanumGothic not found. Install an operating system package (fonts-nanum on Debian-based systems and so on) or NanumGothic and NanumGothic Bold from https://hangeul.naver.com")


def version_tuple(text):
    """Converts a version string like "6.19.0" into a comparable tuple of numbers"""
    return tuple(int(p) for p in re.findall(r"\d+", text)[:3])


def font_ok():
    try:
        out = subprocess.run(["fc-list"], capture_output=True, text=True).stdout
        return "NanumGothic" in out
    except Exception:
        return False


def check():
    ok = True
    for mod in ("pptx", "hwpx", "hwpx_automation", "markitdown", "pdfplumber", "PIL", "numpy", "lxml"):
        try:
            __import__(mod)
            print(f"[OK] python {mod}")
        except Exception as e:
            ok = False
            print(f"[FAIL] python {mod}: {e}")
    try:
        pypdf_ver = version("pypdf")
        pypdf_ok = version_tuple(pypdf_ver) >= version_tuple(PYPDF_MIN)
    except PackageNotFoundError:
        pypdf_ver, pypdf_ok = "not installed", False
    print(f"[{'OK' if pypdf_ok else 'FAIL'}] python pypdf {pypdf_ver} ({PYPDF_MIN} or later required)")
    ok &= pypdf_ok
    for name, (low, high) in HWPX_RANGES.items():
        try:
            found = version(name)
            in_range = version_tuple(low) <= version_tuple(found) < version_tuple(high)
        except PackageNotFoundError:
            found, in_range = "not installed", False
        print(f"[{'OK' if in_range else 'FAIL'}] python {name} {found} ({low} or later and below {high} required)")
        ok &= in_range
    node_ok = subprocess.run(["node", "-e", "require('pptxgenjs')"], cwd=ROOT, capture_output=True).returncode == 0
    print("[OK] pptxgenjs" if node_ok else "[FAIL] pptxgenjs (npm install pptxgenjs@3.12.0 in skill root)")
    ok &= node_ok
    for tool in ("node", "soffice", "pdftoppm"):
        found = shutil.which(tool)
        print(f"[{'OK' if found else 'FAIL'}] {tool}")
        ok &= bool(found)
    f = font_ok()
    print("[OK] NanumGothic" if f else "[FAIL] NanumGothic font")
    ok &= f
    # Optional dependency used only for the hwpx layout-check PDF (parse_input.py --pdf). Not part of the pass verdict
    from parse_input import find_rhwp   # same search locations as parse_input.py --pdf
    rhwp = find_rhwp()
    print("[INFO] hwpx PDF conversion: rhwp " + ("found" if rhwp else "not found. Without the LibreOffice H2Orestart extension, --pdf conversion is not possible (the extension is not checked)"))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--check" not in sys.argv:
        install()
    sys.exit(check())
