# -*- coding: utf-8 -*-
import logging

_log = logging.getLogger('bklab.vehicle.filter')


def _extend(original):
    def to_model(self, *args, **kwargs):
        item = original(self, *args, **kwargs)
        vehicle = args[0] if args else kwargs.get('vehicle')
        try:
            # 车辆详情的 EXPERIENCE、CREDITS 权益。债券沿用原生 crystalEarning。
            experience = bool(vehicle.isPremium and not vehicle.isOnlyForEpicBattles)
            credits = experience and not vehicle.isSpecial
            if not isinstance(item, dict):
                raise TypeError('unexpected vehicle model')
        except (AttributeError, TypeError):
            if not to_model.warned:
                _log.warning('Unsupported vehicle model, keeping native fields')
                to_model.warned = True
            return item
        item['bklabExperience'] = experience
        item['bklabCredits'] = credits
        return item
    to_model.warned = False
    to_model._bklab_vehicle_filter = True
    return to_model


def init():
    try:
        from gui.impl.lobby.common.presenters.vehicles_info_presenter import VehiclesInfoPresenter
        original = VehiclesInfoPresenter._toModelItem
    except (ImportError, AttributeError):
        _log.warning('Vehicle presenter unavailable')
        return
    if callable(original) and not getattr(original, '_bklab_vehicle_filter', False):
        VehiclesInfoPresenter._toModelItem = _extend(original)


init()
