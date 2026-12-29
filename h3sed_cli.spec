from pathlib import Path

project = Path(SPECPATH)
a = Analysis(
    [str(project / "h3sed_entry.py")],
    pathex=[str(project)],
    binaries=[],
    datas=[],
    hiddenimports=["h3sed", "h3sed.main", "yaml"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["wx", "wx.*"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="h3sed",
    debug=False,
    strip=False,
    upx=False,
    console=True,
)
