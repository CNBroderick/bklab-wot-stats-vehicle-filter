# -*- coding: utf-8 -*-
"""普通车库收益筛选。界面只提交状态，车辆判断在库存层完成。"""
import json
import logging
import os
import re
import time
import Queue
import threading

LOG = logging.getLogger('bklab.filter.native')
_INSTALLED = []
_SESSIONS = {}
_PROVIDER = '_VehicleFiltersDataProvider__'
_READY = 'bklabReady'
_LOCAL = 'bklabBenefits'
_KEYS = ('credits', 'xp')


_CACHE = {}
_TASKS = Queue.Queue()
_THREAD = None


_VERSION = '0.0.3'
_CDN = 'https://wot-cdn.ly.run/plugin/vehicle-filter/'
_DOWNLOAD_PAGE = 'https://wot.ly.run/vehicle-filter'
_HISTORY = _DOWNLOAD_PAGE + '-changelog'
_CONFIG = os.path.join(u'mods', u'configs', u'bklab_vehicle_filter')
_UPDATE_LOCK = threading.Lock()
_NOTICES = {}
_CHECKED = set()


def write_json(path, data):
    folder = os.path.dirname(path)
    if not os.path.isdir(folder):
        try:
            os.makedirs(folder)
        except OSError:
            if not os.path.isdir(folder):
                raise
    tmp = path + u'.tmp'
    with open(tmp, 'wb') as out:
        out.write(json.dumps(data))
    # Embedded Python 2.7 has neither ctypes nor os.replace.
    backup = path + u'.prev'
    if os.path.isfile(path):
        if os.path.isfile(backup):
            os.remove(backup)
        os.rename(path, backup)
    try:
        os.rename(tmp, path)
    except Exception:
        if os.path.isfile(backup) and not os.path.isfile(path):
            os.rename(backup, path)
        raise
    if os.path.isfile(backup):
        os.remove(backup)


def read_settings(path):
    try:
        current = path if os.path.isfile(path) else path + u'.prev'
        with open(current, 'rb') as src:
            data = json.loads(src.read(4096))
        if isinstance(data, dict):
            return data
    except (IOError, ValueError):
        pass
    return {}


def fetch_release():
    # Public manifest only. No account headers, cookies, redirects or curlrc.
    import subprocess
    curl = os.path.join(os.environ.get('SystemRoot', 'C:\\Windows'), 'System32', 'curl.exe')
    proc = subprocess.Popen([curl, '-q', '-fsS', '--max-time', '8', '--max-filesize',
                             '16384', _CDN + 'latest.json'], creationflags=0x08000000,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    body, _ = proc.communicate()
    if not proc.returncode and len(body) <= 16384:
        return json.loads(body.decode('utf-8'))


def download_url(version):
    return _CDN + 'bklab.wot.vehicle.filter_' + str(version) + '.wotmod'


def available(data, client):
    if not client or not isinstance(data, dict) or data.get('wotVersion') != client:
        return
    version = data.get('version')
    if not isinstance(version, basestring) or not re.match(r'^[0-9]{1,8}(?:\.[0-9]{1,8}){2}\Z', version):
        return
    if (tuple(map(int, version.split('.'))) > tuple(map(int, _VERSION.split('.')))
            and data.get('downloadUrl') == download_url(version)):
        return str(version)


def check_release(uid, day):
    with open('version.xml', 'rb') as src:
        match = re.search(r'<version>[^<]*?\b([0-9]+(?:\.[0-9]+){3})(?![0-9.])', src.read(8192))
    if not match:
        return
    client = match.group(1)
    path = os.path.join(_CONFIG, u'update.json')
    cache = read_settings(path)
    if cache.get('day') != day:
        # Reserve this day before making the request, even on timeout or restart.
        cache = dict(day=day, wotVersion=client)
        write_json(path, cache)
        version = available(fetch_release(), client)
        if version:
            cache.update(version=version, downloadUrl=download_url(version))
            write_json(path, cache)
    version = available(cache, client)
    if version:
        prefs = read_settings(os.path.join(_CONFIG, unicode(uid), u'notice.json'))
        if prefs.get('ignored') != version and prefs.get('shown') != [day, version]:
            return version


def background(work, reply=None):
    # A slow version request must never hold up saving the hangar filters.
    def run():
        result = None
        try:
            with _UPDATE_LOCK:
                result = work()
        except Exception:
            LOG.debug('Update check or notice storage unavailable')
        finally:
            if reply is not None:
                reply.append(result)
    worker = threading.Thread(target=run, name='BenefitUpdate')
    worker.daemon = True
    worker.start()


def preference(uid, key, value):
    def store():
        path = os.path.join(_CONFIG, unicode(uid), u'notice.json')
        data = read_settings(path)
        data[key] = value
        write_json(path, data)
    background(store)


def message(text):
    from gui import SystemMessages
    SystemMessages.pushMessage(text, type=SystemMessages.SM_TYPE.Information)


def notification(base, handler, model, typeID, entityID, actionName):
    if not isinstance(actionName, basestring) or not actionName.startswith('benefits:'):
        return base(handler, model, typeID, entityID, actionName)
    try:
        import BigWorld
        uid = account()
        version = _NOTICES.get(uid)
        if not version:
            return
        if actionName == 'benefits:ignore:' + version:
            preference(uid, 'ignored', version)
            _NOTICES.pop(uid, None)
            message(u'坦克收益筛选 · 已忽略 v%s，后续新版本仍会提醒。' % version)
        elif actionName in ('benefits:history:' + version, 'benefits:download:' + version):
            url = _HISTORY if actionName.startswith('benefits:history:') else _DOWNLOAD_PAGE
            if BigWorld.wg_openWebBrowser(url) is False:
                message(u'无法打开浏览器，请访问 https://wot.ly.run/vehicle-filter')
    except Exception:
        LOG.debug('Benefit notification action unavailable')


def show_release(uid, day, version):
    from notification.actions_handlers import NotificationsActionsHandlers
    if not any(cls is NotificationsActionsHandlers for cls, name, fn, old in _INSTALLED):
        hook(NotificationsActionsHandlers, 'handleAction', notification)
    _NOTICES[uid] = version
    links = [u'<a href="event:benefits:%s:%s"><b>[%s]</b></a>' % (action, version, label)
             for action, label in [('history', u'查看更新'), ('download', u'立即下载'),
                                   ('ignore', u'忽略此版本')]]
    message(u'履迹 · 坦克收益筛选有新版 v%s（当前 v%s）\n'
            u'适用于当前游戏版本。请前往官网选择 WOTMOD 或 WBP 增强包。\n\n%s'
            % (version, _VERSION, u'  '.join(links)))
    preference(uid, 'shown', [day, version])


def schedule_update(state, carousel):
    import BigWorld
    reply = []
    def live():
        return _SESSIONS.get(id(carousel)) is state
    def begin():
        if not live():
            return
        try:
            uid = account()
            day = time.strftime('%Y-%m-%d')
            if not uid or (uid, day) in _CHECKED:
                return
            background(lambda: check_release(uid, day), reply)
            def poll(attempt=0):
                if not live() or account() != uid:
                    return
                try:
                    if reply:
                        if reply[0]:
                            show_release(uid, day, reply[0])
                        _CHECKED.add((uid, day))
                    elif attempt < 60:
                        BigWorld.callback(.25, lambda: poll(attempt+1))
                except Exception:
                    LOG.debug('Update notification unavailable')
            poll()
        except Exception:
            LOG.debug('Update check unavailable')
    BigWorld.callback(8., begin)


def account():
    try:
        import BigWorld
        number = int(BigWorld.player().databaseID)
        if number > 0:
            return str(number)
    except Exception:
        pass


def storage():
    # One writer. Never access the client or the UI on this thread.
    while True:
        uid, keys, reply = _TASKS.get()
        try:
            folder = os.path.join(u'mods', u'configs', u'bklab_vehicle_filter', unicode(uid))
            path = os.path.join(folder, u'benefits.json')
            if reply is not None:
                # Interrupted replacement leaves the previous complete file.
                current = path if os.path.isfile(path) else path + u'.prev'
                if os.path.isfile(current):
                    with open(current, 'rb') as src:
                        saved = json.loads(src.read(512))
                    if isinstance(saved, list):
                        keys = frozenset(k for k in _KEYS + ('bonds',) if k in saved)
            else:
                write_json(path, sorted(keys))
        except Exception:
            LOG.exception('Benefit storage failed')
        finally:
            if reply is not None:
                reply.append(keys)
            _TASKS.task_done()


def submit(uid, keys, reply=None):
    global _THREAD
    if _THREAD is None:
        worker = threading.Thread(target=storage, name='BenefitStorage')
        worker.daemon = True
        worker.start()
        _THREAD = worker
    _TASKS.put((uid, keys, reply))


def remember(state):
    state.edited = True
    if state.uid:
        _CACHE[state.uid] = state.keys
        try:
            submit(state.uid, state.keys)
        except Exception:
            LOG.exception('Cannot schedule benefit save')


def restore(state, carousel):
    import BigWorld
    reply = []
    def poll(attempt=0):
        if _SESSIONS.get(id(carousel)) is not state:
            return
        try:
            if not state.uid:
                state.uid = account()
                if state.uid:
                    if state.edited:
                        remember(state)
                        return
                    if state.uid in _CACHE:
                        reply.append(_CACHE[state.uid])
                    else:
                        submit(state.uid, None, reply)
            if state.edited and state.uid:
                return
            if not reply:
                if attempt < 200:
                    BigWorld.callback(.1, lambda: poll(attempt+1))
                return
            if reply[0] is None or account() != state.uid:
                return
            keys = _CACHE.setdefault(state.uid, reply[0])
            if bool(carousel.getFilters().get('crystals')) != ('bonds' in keys):
                carousel.update({'crystals': 'bonds' in keys}, save=False)
            state.apply(keys)
            if state.provider is not None:
                getattr(state.provider, _PROVIDER + 'updateModel')()
        except Exception:
            LOG.exception('Cannot restore benefit selection')
    poll()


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
        self.uid = self.provider = None
        self.edited = False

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
    state = _SESSIONS[id(carousel)] = Session(inventory)
    LOG.info('bound to random hangar')
    try:
        result = base(view, *args, **kwargs)
    except Exception:
        _SESSIONS.pop(id(carousel), None)
        raise
    try:
        restore(state, carousel)
    except ImportError:
        pass
    try:
        schedule_update(state, carousel)
    except Exception:
        LOG.debug('Update scheduling unavailable')
    return result


def closing(base, view, *args, **kwargs):
    state = _SESSIONS.pop(id(getattr(view, '_RandomHangar__carouselFilter', None)), None)
    if state:
        sync(state, [], {})
    return base(view, *args, **kwargs)


def update(base, provider):
    # __convertToModel 同时服务于默认值和当前值，不能把当前选择带入重置状态。
    state = session(provider)
    if not state:
        return base(provider)
    state.provider = provider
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
        return True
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
    if state and sync(state, local if isinstance(local, list) else [], data):
        remember(state)
    # 原生方法仅读取 filters，保留原生等级、收藏、债券、搜索和保存行为。
    return base(provider, {'filters': json.dumps(data)})


def reset(base, provider):
    state = session(provider)
    if state and sync(state, [], {}):
        remember(state)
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
    _NOTICES.clear()
    _CHECKED.clear()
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
