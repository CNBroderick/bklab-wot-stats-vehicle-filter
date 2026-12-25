# -*- coding: utf-8 -*-
import logging
import imp
import itertools
import marshal
import subprocess
import sys
import types
import zipfile
from build import BUNDLE, OUT, MODULE, HTML, read_resource


class Presenter(object):
    def _toModelItem(self, vehicle):
        return {'id': 1}


class Vehicle(object):
    pass


with zipfile.ZipFile(OUT) as package:
    assert package.testzip() is None
    assert all(i.compress_type == zipfile.ZIP_STORED for i in package.infolist())
    data = package.read('res/scripts/client/gui/mods/' + MODULE + '.pyc')
    assert data[:4] == imp.get_magic()
    assert 'res/' + BUNDLE not in package.namelist()
    html = package.read('res/' + HTML)
    loader = package.read('res/' + HTML.replace('main.html', 'bklab-vehicle-filter.js'))
    assert 'bklab-vehicle-filter.js' in html and 'bundle.js' not in html
    source = read_resource(sys.argv[1], BUNDLE)
    proc = subprocess.Popen(['node', 'compatibility.cjs'], stdin=subprocess.PIPE)
    proc.communicate(loader + '\0' + source)
    assert proc.returncode == 0
    proc = subprocess.Popen(['node', 'runtime.cjs'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    js = proc.communicate(html + '\0' + loader + '\0' + source)[0]
    assert proc.returncode == 0 and len(js) > len(source)
path = 'gui.impl.lobby.common.presenters.vehicles_info_presenter'
for i in range(1,len(path.split('.'))+1):
    name = '.'.join(path.split('.')[:i])
    sys.modules[name] = types.ModuleType(name)
    sys.modules[name].__path__ = []
sys.modules[path].VehiclesInfoPresenter = Presenter
logging.basicConfig()
scope = {}
exec marshal.loads(data[8:]) in scope
scope['init']()
v = Vehicle()
for flags in itertools.product([False, True], repeat=3):
    v.isPremium, v.isOnlyForEpicBattles, v.isSpecial = flags
    assert Presenter()._toModelItem(v) == {'id': 1, 'bklabCredits': flags == (True, False, False),
        'bklabExperience': flags[:2] == (True, False)}

assert Presenter()._toModelItem(Vehicle()) == {'id': 1}
assert Presenter()._toModelItem(vehicle=v)['bklabExperience'] is False
del Presenter._toModelItem
scope['init']()
assert not hasattr(Presenter, '_toModelItem')

for cmd in (['node', '--input-type=module', '--check'], ['node', 'test.cjs']):
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    proc.communicate(js)
    assert proc.returncode == 0
print('OK')





from packaging_wbp import WBP_ID, VERSION, artifact
import json
import xml.etree.ElementTree as ET

with open('dist/latest.json','rb') as f:
    release = json.load(f)
wbp = 'dist/' + release['wbp']['fileName']
assert release['version'] == VERSION and artifact(wbp) == release['wbp']
assert all(release[k] == v for k,v in artifact(OUT).items())
with zipfile.ZipFile(wbp) as archive:
    member = 'Files/' + release['fileName']
    assert sorted(archive.namelist()) == [member, 'wbpimg.jpg', 'wbpinfo']
    assert archive.testzip() is None and archive.read('wbpimg.jpg').startswith(b'\xff\xd8')
    with open(OUT, 'rb') as f:
        assert archive.read(member) == f.read()
    root = ET.fromstring(archive.read('wbpinfo').decode('gb2312').split('?>')[1].encode('utf8'))
    assert root.findtext('Summary').splitlines()[-2:] == [
        u'更新网址：https://wot.ly.run/vehicle-filter',
        u'源码网址：https://github.com/CNBroderick/bklab-wot-stats-vehicle-filter']
    assert root.findtext('ID') == WBP_ID and root.findtext('Version') == release['wotVersion']
    assert root.find('EscapePath/File').get('Name') == 'mods\\%s\\%s' % (release['wotVersion'], release['fileName'])
print('WBP OK')
