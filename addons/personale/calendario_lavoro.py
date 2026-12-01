"""Giorni lavorativi: esclusi sabato, domenica e le festività nazionali italiane (il calendario è nel kernel)."""
import datetime

from core.calendario import FISSE, festivita, lavorativo, pasqua  # noqa: F401


def giorni_lavorativi(dal, al):
    """Quanti giorni lavorativi dal `dal` al `al` compresi."""
    if dal is None or al is None or al < dal:
        return 0
    return sum(1 for i in range((al - dal).days + 1) if lavorativo(dal + datetime.timedelta(days=i)))
