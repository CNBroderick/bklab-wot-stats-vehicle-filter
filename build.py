# -*- coding: utf-8 -*-
import re
import imp
import marshal
import os
import sys
import zipfile

BUNDLE = 'gui/gameface/_dist/production/mono/hangar/main/bundle.js'
MODULE = 'mod_bklab_vehicle_filter'
from packaging_wbp import OUT, package, write_entry
HTML = BUNDLE.replace('bundle.js', 'main.html')


def read_resource(game, path):
    import glob
    for filename in sorted(glob.glob(os.path.join(game, 'res', 'packages', 'gui*.pkg'))):
        with zipfile.ZipFile(filename) as src:
            if path in src.namelist():
                return src.read(path)
    raise ValueError('Missing resource: ' + path)


def build(game):
    if sys.version_info[:2] != (2, 7):
        raise RuntimeError('Use Python 2.7')
    html = read_resource(game, HTML)
    with open('loader.js', 'rb') as src:
        loader = src.read()
    tags = re.findall(r'<script\b[^>]*>\s*</script>', html)
    matches = [tag for tag in tags if 'type="module"' in tag and
               ('src="../main/bundle.js"' in tag or 'src="./bundle.js"' in tag)]
    if len(matches) != 1:
        raise ValueError('Missing or ambiguous hangar entry')
    html = html.replace(matches[0], '<script defer src="./bklab-vehicle-filter.js"></script>')
    name = MODULE + '.py'
    with open(name, 'rb') as src:
        code = compile(src.read(), name, 'exec')
    pyc = imp.get_magic() + b'\0'*4 + marshal.dumps(code)
    if not os.path.isdir('dist'):
        os.mkdir('dist')
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_STORED) as out:
        with open('meta.xml','rb') as meta:
            write_entry(out,'meta.xml',meta.read())
        write_entry(out, 'res/scripts/client/gui/mods/' + MODULE + '.pyc', pyc)
        write_entry(out, 'res/' + HTML, html)
        write_entry(out, 'res/' + HTML.replace('main.html', 'bklab-vehicle-filter.js'), loader)
    print(OUT)
    package(game)


if __name__ == '__main__':
    build(sys.argv[1])




