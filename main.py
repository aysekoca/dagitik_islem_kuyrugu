import tkinter as tk

from database import Veritabani
from job_queue import IsKuyrugu
from job_service import IsServisi
from worker import WorkerHavuzu
from gui import KuyrukArayuzu


def main():

    print("Uygulama başlatılıyor...")

    # Veritabanını oluştur / bağlan
    veritabani = Veritabani()

    # Önceki çalışmada yarım kalan işleri kurtar
    kurtarilan = veritabani.yarim_kalanlari_kurtar()

    if kurtarilan > 0:
        print(
            f"{kurtarilan} yarım kalan iş kurtarıldı."
        )

    # Öncelikli iş kuyruğunu oluştur
    is_kuyrugu = IsKuyrugu(
        veritabani
    )

    # Veritabanındaki bekleyen işleri tekrar kuyruğa yükle
    yuklenen = is_kuyrugu.bekleyen_isleri_yukle()

    if yuklenen > 0:
        print(
            f"{yuklenen} bekleyen iş yeniden kuyruğa yüklendi."
        )

    # İş servisi
    is_servisi = IsServisi(
        veritabani,
        is_kuyrugu
    )

    # 3 paralel worker oluştur
    worker_havuzu = WorkerHavuzu(
        veritabani,
        is_kuyrugu,
        worker_sayisi=3
    )

    # Tkinter ana pencere
    root = tk.Tk()

    print("Arayüz oluşturuluyor...")

    KuyrukArayuzu(
        root,
        veritabani,
        is_servisi,
        worker_havuzu,
        is_kuyrugu
    )

    # Pencere kapatıldığında thread'leri durdur
    def uygulamayi_kapat():
        print("Uygulama kapatılıyor...")

        worker_havuzu.durdur()
        is_servisi.retry_kontrolunu_durdur()

        root.destroy()

    root.protocol(
        "WM_DELETE_WINDOW",
        uygulamayi_kapat
    )

    print("Sistem hazır.")

    # Arayüz döngüsünü başlat
    root.mainloop()


if __name__ == "__main__":
    main()