"""İstek iş parçacığında yürüyen analiz için ilerleme ve iptal."""
from contextvars import ContextVar
from threading import Event, Lock


class Iptal(Exception):
    pass


_aktif = {}
_kilit = Lock()
_mevcut = ContextVar("analiz", default=None)


def basla(kimlik):
    durum = {"asama": "Video hazırlanıyor", "kare": 0, "toplam": 0, "iptal": Event()}
    with _kilit:
        if kimlik:
            _aktif[kimlik] = durum
    return _mevcut.set(durum)


def bitir(kimlik, token):
    with _kilit:
        _aktif.pop(kimlik, None)
    _mevcut.reset(token)


def durum(kimlik, durdur=False):
    with _kilit:
        d = _aktif.get(kimlik)
        if not d:
            return None
        if durdur and d["asama"] != "Kaydediliyor":
            d["iptal"].set()
        return dict(asama=d["asama"], kare=d["kare"], toplam=d["toplam"], iptal=d["iptal"].is_set())


def bildir(asama, kare=0, toplam=0):
    d = _mevcut.get()
    if d:
        with _kilit:
            if d["iptal"].is_set():
                raise Iptal()
            d.update(asama=asama, kare=kare, toplam=toplam)
