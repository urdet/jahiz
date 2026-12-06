"""Fetch licensed Tajawal body weights for the web only; never writes mobile assets."""
from pathlib import Path
import urllib.request

def main():
    from fontTools.ttLib import TTFont  # Optional asset-tooling dependency, not a runtime dependency.
    target = Path(__file__).resolve().parents[1] / 'web/public/fonts'
    base = 'https://raw.githubusercontent.com/google/fonts/main/ofl/tajawal/'
    for name in ('Tajawal-Regular', 'Tajawal-Medium'):
        with urllib.request.urlopen(base + name + '.ttf', timeout=30) as response:
            data = response.read()
        if data[:4] != b'\x00\x01\x00\x00':
            raise RuntimeError('Unexpected font format')
        path = target / (name + '.ttf')
        path.write_bytes(data)
        font = TTFont(path)
        font.flavor = 'woff2'
        font.save(target / (name + '.woff2'))
        print(name, 'downloaded and encoded', flush=True)

if __name__ == '__main__':
    main()
