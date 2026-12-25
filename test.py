# -*- coding: utf-8 -*-
from __future__ import print_function
import sys
import os
import imp
import marshal
import zipfile
import types
import json
import subprocess
from itertools import product

NAME = 'mod_bklab_filter_native'

def module(name):
    parent, _, child = name.rpartition('.')
    if name not in sys.modules:
        mod = sys.modules[name] = types.ModuleType(name)
        mod.__path__ = []
        if parent:
            setattr(module(parent), child, mod)
    return sys.modules[name]


class Stub(object):
    pass


def methods(package, filename, classname):
    # Load only named pure criteria methods; never import or run a game module.
    data = package.read('scripts/client/gui/'+filename+'.pyc')
    assert data[:4] == imp.get_magic()
    cls = next(c for c in marshal.loads(data[8:]).co_consts
               if getattr(c,'co_name',None)==classname)
    return {c.co_name:c for c in cls.co_consts if isinstance(c,types.CodeType)}


def test(code,game,events,verify=None):
    lab = module(NAME)
    exec code in lab.__dict__
    r=module('gui.shared.utils.requesters.ItemsRequester')
    with zipfile.ZipFile(os.path.join(game,'res','packages','scripts.pkg')) as pkg:
        for name, names in [('RequestCriteria',['__init__','__call__','getConditions']),
                            ('PredicateCondition',['__call__'])]:
            funcs=methods(pkg,'shared/utils/requesters/ItemsRequester',name)
            props={k:types.FunctionType(funcs[k],{'True':True,'False':False}) for k in names}
            if name=='PredicateCondition':
                props['__init__']=lambda self,p:setattr(self,'predicate',p)
            setattr(r,name,type(name,(object,),props))
        funcs=methods(pkg,'impl/lobby/hangar/base/vehicles_filter_component','VehiclesFilterComponent')
        update=types.FunctionType(funcs['_setCriteria'],{'set':set,'viewkeys':lambda d:d.viewkeys()})
        create=types.FunctionType(funcs['__createVehiclesDict'],{})
        provider=methods(pkg,'impl/lobby/hangar/presenters/vehicle_filters_presenter','VehicleFiltersDataProvider')
        assert '_onShown' in methods(pkg,'impl/lobby/hangar/random/random_hangar','RandomHangar')
    rows={}
    for i,values in enumerate(product([False,True],repeat=4)):
        v=rows[i]=Stub()
        v.isPremium,v.isSpecial,v.isOnlyForEpicBattles,v.isEarnCrystals=values
    class Inventory(object):
        _setCriteria=update
        _VehiclesFilterComponent__createVehiclesDict=create
        criteria=property(lambda self:self._VehiclesFilterComponent__criteria)
        _vehicles={}
        def onDiff(self,changed):
            self.changed=changed
    inv=Inventory()
    inv._itemsCache=Stub()
    inv._itemsCache.items=Stub()
    inv._itemsCache.items.getVehicles=lambda cond:{i:v for i,v in rows.items() if cond(v)}
    original=r.PredicateCondition(lambda v:True)
    inv._setCriteria(r.RequestCriteria(original))
    class Hangar(object):
        _RandomHangar__randomInvVehicleFilter=inv
        def __init__(self,carousel):
            self._RandomHangar__carouselFilter=carousel
        def _onLoading(self):pass
        def _finalize(self):pass

    class Carousel(object):
        def __init__(self): self.reset()
        def reset(self): self.values={}
        def clear(self,save=False): self.reset()
        def update(self,data,save=False): self.values.update(data)
        def save(self): self.saved=dict(self.values)
        def getFilters(self): return self.values

    class Model(object):
        def transaction(self):return self
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def setFilters(self,value):self.data=json.loads(value)
        def getNationsOrder(self):return self
        def clear(self):pass

    class Provider(object):
        def __init__(self,carousel):
            self.viewModel=Model()
            self._VehicleFiltersDataProvider__filter=carousel
            self._VehicleFiltersDataProvider__mapping={'specials':['favorite','crystals'],
                'levels':['level_8'],'text_search':['searchNameVehicle']}
    section=Stub()
    section.TEXTSEARCH=Stub()
    section.TEXTSEARCH.value='text_search'
    keys=Stub()
    keys.SEARCH_NAME_VEHICLE='searchNameVehicle'
    context={'json':json,'GUI_NATIONS':[],'FILTER_KEYS':keys,'FilterSection':section,
             'True':True,'False':False}
    for key in ('__onSaveFilter','__updateModel','__convertSection','__convertToModel','__onResetFilter'):
        setattr(Provider,'_VehicleFiltersDataProvider'+key,types.FunctionType(provider[key],context))
    module('gui.impl.lobby.hangar.random.random_hangar').RandomHangar=Hangar
    module('gui.impl.lobby.hangar.presenters.vehicle_filters_presenter').VehicleFiltersDataProvider=Provider
    lab.init()
    lab.init()
    if verify:
        verify(lab)
    else:
        assert len(lab._INSTALLED)==6
    carousel=Carousel()
    h=Hangar(carousel)
    p=Provider(carousel)
    other=Provider(Carousel())
    h._onLoading()
    assert other._VehicleFiltersDataProvider__convertToModel({})=={}
    assert p._VehicleFiltersDataProvider__convertToModel({})=={'bklabReady':[]}
    carousel.values['crystals']=True
    p._VehicleFiltersDataProvider__updateModel()
    assert len(inv._vehicles)==8
    assert len(events)==8
    for mask,event in enumerate(events):
        p._VehicleFiltersDataProvider__onSaveFilter(event)
        assert p.viewModel.data==json.loads(event['filters'])
        expected={'favorite':True,'level_8':True,'searchNameVehicle':'59'}
        if mask&4: expected['crystals']=True
        assert carousel.saved==expected
        assert len(inv.criteria.getConditions())==1+bool(mask)
        assert p._VehicleFiltersDataProvider__convertToModel({})=={'bklabReady':[]}
        for i,v in rows.items():
            assert (i in inv._vehicles)==((not mask&1 or i in (8,9)) and
                   (not mask&2 or i in (8,9,12,13)) and (not mask&4 or i%2==1))
    extra=r.PredicateCondition(lambda v:not v.isPremium)
    inv._setCriteria(r.RequestCriteria(*(inv.criteria.getConditions()+(extra,))))
    assert not inv._vehicles
    p._VehicleFiltersDataProvider__onResetFilter()
    assert len(inv._vehicles)==8 and inv.criteria.getConditions()==(original,extra)
    assert p.viewModel.data=={'bklabReady':[]}
    h._finalize()
    assert not lab._SESSIONS
    lab.fini()
    assert not lab._INSTALLED
    print('128 cases via actual onSaveFilter, conversion, inventory, reset and isolation OK')
