# -*- coding: utf-8 -*-
from __future__ import print_function
import glob, imp, json, marshal, os, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
import test as panel
from packaging_wbp import OUT, VERSION, package, write_entry
BUNDLE = 'gui/gameface/_dist/production/mono/hangar/main/bundle.js'
def read_resource(game, path):
    import glob
    for filename in sorted(glob.glob(os.path.join(game, 'res', 'packages', 'gui*.pkg'))):
        with zipfile.ZipFile(filename) as src:
            if path in src.namelist():
                return src.read(path)
    raise ValueError('Missing resource: ' + path)


def read(folder, name):
    with open(os.path.join(folder, name), 'rb') as f:
        return f.read()

def check(code, game, events):
    class Plugins(dict):
        def set(self, key, value):
            assert key not in self
            self[key] = value
    class Model(object):
        def setUrl(self, url): self.url = url
        def transaction(self): return self
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def getPlugins(self): return self.plugins
    class Presenter(object):
        viewModel = Model()
        def _updatePlugins(self):
            return 42
    original = Presenter._updatePlugins
    panel.module('gui.impl.lobby.hangar.presenters.user_missions_presenter').UserMissionsPresenter = Presenter
    panel.module('gui.impl.gen.view_models.views.lobby.hangar.user_missions_plugin_model').UserMissionsPluginModel = Model
    def verify(lab):
        assert len(lab._INSTALLED) == 7
        p = Presenter()
        m = p.viewModel.plugins = Plugins({1:'stock'})
        assert p._updatePlugins()==42 and len(m)==1
        lab._SESSIONS[0] = True
        p._updatePlugins()
        p._updatePlugins()
        assert len(m)==2 and m[1]=='stock' and m[lab._ALIAS].url==url
        del lab._SESSIONS[0]
    panel.test(code, game, events, verify)
    assert Presenter._updatePlugins == original

if __name__ == '__main__':
    assert sys.version_info[:2] == (2,7)
    game = sys.argv[1]
    source = read(HERE,'mod_bklab_vehicle_filter.py')
    assert ("_VERSION = '%s'" % VERSION) in source
    code = compile(source,panel.NAME+'.py','exec')
    pyc = imp.get_magic()+'\0'*4+marshal.dumps(code)
    url = next(x for x in code.co_consts if isinstance(x,str) and x.startswith('coui://'))
    entry = read(HERE,'entry.js')
    files = {url[7:]:entry,'scripts/client/gui/mods/'+panel.NAME+'.pyc':pyc}
    for path in glob.glob(os.path.join(game,'res','packages','*.pkg')):
        with zipfile.ZipFile(path) as archive:
            assert not set(files).intersection(archive.namelist())
    bundle = BUNDLE
    data = [read_resource(game,bundle.replace('main/bundle.js',f)) for f in
            ['main/bundle.js','chunks/lib.js','chunks/rolldown-runtime.js']]
    proc = subprocess.Popen(['node',os.path.join(HERE,'test.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    result = proc.communicate('\0'.join(data+[entry]))[0]
    assert proc.returncode==0
    check(code,game,json.loads(result))
    path = OUT
    if not os.path.isdir('dist'): os.makedirs('dist')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_STORED) as out:
        write_entry(out,'meta.xml',read(HERE,'meta.xml'))
        for key in sorted(files):
            write_entry(out,'res/'+key,files[key])
    with zipfile.ZipFile(path) as out:
        assert len(out.namelist())==3 and out.testzip() is None
        assert not any(e.compress_type for e in out.infolist())
        print(out.namelist(),os.path.getsize(path))
    package(game)
