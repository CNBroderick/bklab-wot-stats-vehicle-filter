# -*- coding: utf-8 -*-
"""普通车库收益筛选。界面只提交状态，车辆判断在库存层完成。"""
import json
import logging

LOG = logging.getLogger('bklab.filter.native')
_INSTALLED = []
_SESSIONS = {}
_PROVIDER = '_VehicleFiltersDataProvider__'
_READY = 'bklabReady'
_LOCAL = 'bklabBenefits'
_KEYS = ('credits', 'xp')


def accepts(vehicle, keys):
    if 'bonds' in keys and not getattr(vehicle, 'isEarnCrystals', True):
        return False
    if 'credits' in keys or 'xp' in keys:
        if not getattr(vehicle, 'isPremium', True) or getattr(vehicle, 'isOnlyForEpicBattles', False):
            return False
        if 'credits' in keys and getattr(vehicle, 'isSpecial', False):
            return False
    return True


class Session(object):
    def __init__(self, inventory):
        self.inventory = inventory
        self.keys = frozenset()
        self.own = None
        self.live = False

    def apply(self, keys):
        from gui.shared.utils.requesters.ItemsRequester import PredicateCondition, RequestCriteria
        previous = self.inventory.criteria
        conditions = previous.getConditions()
        if keys == self.keys and (not keys or any(c is self.own for c in conditions)):
            return
        rest = [c for c in conditions if c is not self.own]
        own = None
        if keys:
            own = PredicateCondition(lambda vehicle: accepts(vehicle, keys))
            rest.append(own)
        try:
            self.inventory._setCriteria(RequestCriteria(*rest))
        except Exception:
            self.inventory._setCriteria(previous)
            raise
        self.keys, self.own = keys, own
        LOG.info('selection: %s', ','.join(sorted(keys)) or 'none')


def session(provider):
    carousel = getattr(provider, _PROVIDER + 'filter', None)
    return _SESSIONS.get(id(carousel))


def loading(base, view, *args, **kwargs):
    carousel = getattr(view, '_RandomHangar__carouselFilter', None)
    inventory = getattr(view, '_RandomHangar__randomInvVehicleFilter', None)
    if (carousel is None or not callable(getattr(inventory, '_setCriteria', None))
            or not callable(getattr(getattr(inventory, 'criteria', None), 'getConditions', None))):
        return base(view, *args, **kwargs)
    _SESSIONS[id(carousel)] = Session(inventory)
    LOG.info('bound to random hangar')
    try:
        return base(view, *args, **kwargs)
    except Exception:
        _SESSIONS.pop(id(carousel), None)
        raise


def closing(base, view, *args, **kwargs):
    _SESSIONS.pop(id(getattr(view, '_RandomHangar__carouselFilter', None)), None)
    return base(view, *args, **kwargs)


def update(base, provider):
    # __convertToModel 同时服务于默认值和当前值，不能把当前选择带入重置状态。
    state = session(provider)
    if not state:
        return base(provider)
    previous, state.live = state.live, True
    try:
        return base(provider)
    finally:
        state.live = previous


def convert(base, provider, filters):
    data = base(provider, filters)
    state = session(provider)
    if not state or not isinstance(data, dict):
        return data
    data = dict(data)
    data[_READY] = []
    if state.live:
        local = [k for k in _KEYS if k in state.keys]
        if local:
            data[_LOCAL] = local
        # 首次加载恢复原生债券开关。默认值和当前值使用相同的握手标记。
        sync(state, local, data)
    return data


def sync(state, local, data):
    keys = frozenset(k for k in _KEYS if k in local)
    if 'crystals' in data.get('specials', ()):
        keys = keys.union(['bonds'])
    try:
        state.apply(keys)
    except Exception:
        LOG.exception('Cannot apply inventory criteria')


def save(base, provider, args):
    raw = args.get('filters')
    if not isinstance(raw, basestring) or (_READY not in raw and _LOCAL not in raw):
        return base(provider, args)
    data = json.loads(raw)
    local = data.pop(_LOCAL, [])
    data.pop(_READY, None)
    state = session(provider)
    if state:
        sync(state, local if isinstance(local, list) else [], data)
    # 原生方法仅读取 filters，保留原生等级、收藏、债券、搜索和保存行为。
    return base(provider, {'filters': json.dumps(data)})


def reset(base, provider):
    state = session(provider)
    if state:
        sync(state, [], {})
    return base(provider)


def hook(cls, name, handler):
    original = getattr(cls, name)
    def wrapper(*args, **kwargs):
        return handler(original, *args, **kwargs)
    previous = cls.__dict__.get(name)
    setattr(cls, name, wrapper)
    _INSTALLED.append((cls, name, wrapper, previous))


def fini():
    for state in _SESSIONS.values():
        sync(state, [], {})
    _SESSIONS.clear()
    while _INSTALLED:
        cls, name, wrapper, previous = _INSTALLED.pop()
        if cls.__dict__.get(name) is wrapper:
            if previous is None:
                delattr(cls, name)
            else:
                setattr(cls, name, previous)


def init():
    if _INSTALLED:
        return
    try:
        from gui.impl.lobby.hangar.random.random_hangar import RandomHangar
        from gui.impl.lobby.hangar.presenters.vehicle_filters_presenter import VehicleFiltersDataProvider
        from gui.shared.utils.requesters.ItemsRequester import PredicateCondition, RequestCriteria
        hook(RandomHangar, '_onLoading', loading)
        hook(RandomHangar, '_finalize', closing)
        for name, handler in [('onSaveFilter', save), ('onResetFilter', reset),
                              ('convertToModel', convert), ('updateModel', update)]:
            hook(VehicleFiltersDataProvider, _PROVIDER + name, handler)
        LOG.info('installed')
    except Exception:
        fini()
        LOG.exception('Unsupported client')

# Register the independent Gameface module.
_ALIAS = 0x42564C46
_URL = 'coui://gui/gameface/_dist/production/mono/bklab_vehicle_filter/entry.js'


def register(base, presenter, *args, **kwargs):
    result = base(presenter, *args, **kwargs)
    if not _SESSIONS:
        return result
    try:
        from gui.impl.gen.view_models.views.lobby.hangar.user_missions_plugin_model import UserMissionsPluginModel
        with presenter.viewModel.transaction() as vm:
            plugins = vm.getPlugins()
            if _ALIAS not in plugins:
                model = UserMissionsPluginModel()
                model.setUrl(_URL)
                plugins.set(_ALIAS, model)
                LOG.info('registered UI module')
    except Exception:
        LOG.exception('Cannot register UI module')
    return result


_init_panel = init


def init():
    if _INSTALLED:
        return
    _init_panel()
    if _INSTALLED:
        try:
            from gui.impl.lobby.hangar.presenters.user_missions_presenter import UserMissionsPresenter
            hook(UserMissionsPresenter, '_updatePlugins', register)
        except Exception:
            fini()
            LOG.exception('Unsupported UI plugin loader')
