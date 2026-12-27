"""Matplotlib ile canlı grafik. Okuma ayrı iş parçacığında çalışır, grafik yalnızca bellekteki son değerleri çizer."""
from __future__ import annotations

import threading
import time


def ciz(ax, k):
    """Kaydedicideki son pencereyi çizer (hem canlı grafik hem sabit görüntü için)."""
    ax.clear()
    zaman = list(k.zaman)
    for ad, d in k.degerler.items():
        d = list(d)
        ax.plot(zaman[-len(d):], d, label=ad, linewidth=1.6)
    ax.set_xlabel("Geçen süre (sn)")
    ax.set_ylabel("Değer")
    ax.grid(alpha=.3)
    if k.degerler:
        ax.legend(loc="upper left")
    i = k.istatistik
    ax.set_title(f"Kayıt: {i.kayit}   Hatalı satır: {i.hatali}")


def canli(kaydedici, kaynak, sure=None, hz=None, aralik_ms=200):
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    dur = threading.Event()

    def oku():
        bas = time.monotonic()
        for satir in kaynak.satirlar():
            if dur.is_set() or (sure and time.monotonic() - bas >= sure):
                break
            kaydedici.isle(satir)
            if hz:
                time.sleep(1 / hz)
        dur.set()

    is_parcasi = threading.Thread(target=oku, daemon=True)
    is_parcasi.start()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    fig.canvas.mpl_connect("close_event", lambda e: dur.set())

    def guncelle(_):
        ciz(ax, kaydedici)
        if dur.is_set():
            anim.event_source.stop()

    anim = FuncAnimation(fig, guncelle, interval=aralik_ms, cache_frame_data=False)
    plt.tight_layout()
    plt.show()
    dur.set()
