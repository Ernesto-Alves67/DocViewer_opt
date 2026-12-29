# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import collect_all
from pathlib import Path
from PyInstaller.building.splash import Splash


class DocViewerSplash(Splash):
    def generate_script(self):
        base = super().generate_script()
        layout = Path(SPECPATH, 'DocViewerDesktop/resources/startup.tcl').read_text(encoding='utf-8')
        script = base + '\n' + layout
        Path(self.script_name).write_text(script, encoding='utf-8')
        return script

datas = [('DocViewerDesktop/ui/dark-high-v0.qss', 'ui'), ('DocViewerDesktop/resources/icons_svg', 'resources/icons_svg')]
binaries = []
hiddenimports = []
hiddenimports += collect_submodules('markdown.extensions')
tmp_ret = collect_all('notifypy')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['DocViewerDesktop/main.py'],
    pathex=['DocViewerDesktop'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
splash = DocViewerSplash('DocViewerDesktop/resources/startup.png', binaries=a.binaries,
                         datas=a.datas, always_on_top=True, max_img_size=(520, 204))

exe = EXE(
    pyz,
    a.scripts,
    splash,
    splash.binaries,
    a.binaries,
    a.datas,
    [],
    name='DocViewer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['DocViewerDesktop/resources/icons_svg/doc_icon.ico'],
)
