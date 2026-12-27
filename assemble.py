"""Seal an existing fresh local PyInstaller build for private verification."""
import hashlib
import shutil
import sys
from importlib.metadata import distribution
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from pdc import VERSION


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def assemble(output):
    root = output / 'portable' / 'PDC'
    exe = root / 'PDC.exe'
    archive = output / f'PDC-{VERSION}-win64.zip'
    if not exe.is_file() or archive.exists() or (root / 'MANIFEST.sha256').exists():
        raise ValueError('Use a fresh local build directory')
    for asset in ('windows.ps1', 'mark.ico'):
        if digest(root / '_internal' / 'pdc' / asset) != digest(Path('pdc') / asset):
            raise ValueError('Stale resource')
    for name in ('LICENSE', 'QUICKSTART.md', 'LIMITATIONS.md', 'THIRD_PARTY_NOTICES.md', 'CHANGELOG.md'):
        shutil.copyfile(name, root / name)
    (root / 'VERSION').write_text(VERSION + '\n', encoding='utf8')
    legal = root / 'licenses'
    legal.mkdir()
    for name in ('OpenSSL', 'LGPL-3.0-only', 'GPL-3.0-only'):
        source = output / 'legal' / (name + '.txt')
        if source.stat().st_size < 5000:
            raise ValueError('Incomplete license text')
        shutil.copyfile(source, legal / source.name)
    shutil.copyfile(Path(sys.base_prefix) / 'LICENSE.txt', legal / 'Python.txt')
    for package, filename in [('psutil', 'LICENSE'), ('PyInstaller', 'COPYING.txt')]:
        record = next(f for f in distribution(package).files if f.name == filename)
        shutil.copyfile(record.locate(), legal / (package + '.txt'))

    files = sorted(f for f in root.rglob('*') if f.is_file())
    manifest = root / 'MANIFEST.sha256'
    lines = [f'{digest(f)}  {f.relative_to(root).as_posix()}\n' for f in files]
    manifest.write_text(''.join(lines), encoding='utf8')
    files.append(manifest)
    with ZipFile(archive, 'x', ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(root.parent))
    with ZipFile(archive) as z:
        if len(z.namelist()) != len(files) or z.testzip() is not None:
            raise ValueError('ZIP integrity failure')
        for f in files:
            with z.open(f.relative_to(root.parent).as_posix()) as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != digest(f):
                    raise ValueError('Archived content mismatch')
    sums = ''.join(f'{digest(f)}  {f.relative_to(output).as_posix()}\n' for f in (archive, exe, manifest))
    (output / 'SHA256SUMS').write_text(sums, encoding='ascii')
    print(len(files), 'files;', sum(f.stat().st_size for f in files), 'bytes;', archive.stat().st_size, 'compressed')
    print(sums)


if __name__ == '__main__':
    assemble(Path(sys.argv[1]).resolve(strict=True))
