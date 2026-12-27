# PyInstaller one-folder build. Qt libraries stay separate and replaceable.
a = Analysis(
    ['desktop.py'],
    datas=[('pdc/mark.ico', 'pdc'), ('pdc/windows.ps1', 'pdc'), ('LICENSE', '.')],
    hiddenimports=[],
    excludes=['tkinter', 'unittest'],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='PDC', icon='pdc/mark.ico', console=False, upx=False)
bundle = COLLECT(exe, a.binaries, a.datas, name='PDC', upx=False)
