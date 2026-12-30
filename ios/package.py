"""Build the offline book and a self-contained iPhone project, without signing."""
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ios = Path(__file__).resolve().parent
root = ios.parent
app = ios / 'Shacharit'
reader = app / 'Reader'
archive = ios / 'Shacharit-iPhone.zip'


def package():
    subprocess.run([sys.executable, str(root / 'build.py')], check=True, cwd=root)
    reader.mkdir(exist_ok=True)
    resources = [root / 'Shacharit.html', root / 'fonts/culmus.txt', root / 'fonts/frankruhllibre.txt']
    for source in resources:
        shutil.copyfile(source, reader / source.name)

    assets = app / 'Assets.xcassets'
    files = [
        ios / 'Shacharit.xcodeproj/project.pbxproj', app / 'ShacharitApp.swift',
        assets / 'Contents.json', assets / 'AppIcon.appiconset/Contents.json',
        assets / 'AppIcon.appiconset/Sunrise.png',
        *(reader / source.name for source in resources),
    ]
    with ZipFile(archive, 'w', ZIP_DEFLATED) as project:
        for path in files:
            project.write(path, 'Shacharit/' + path.relative_to(ios).as_posix())
    print(archive)


if __name__ == '__main__':
    package()
