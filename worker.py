import threading
import time
from datetime import datetime, timedelta


class WorkerHavuzu:
    def __init__(
        self,
        veritabani,
        is_kuyrugu,
        worker_sayisi=3
    ):
        self.veritabani = veritabani
        self.is_kuyrugu = is_kuyrugu
        self.worker_sayisi = worker_sayisi

        self.workerlar = []
        self.calisiyor = False

    # Worker havuzunu başlatır
    def baslat(self):
        if self.calisiyor:
            return

        self.calisiyor = True
        self.workerlar = []

        # Worker sayısı kadar ayrı thread oluşturulur
        for i in range(self.worker_sayisi):
            worker_adi = f"Worker-{i + 1}"

            thread = threading.Thread(
                target=self.worker_dongusu,
                args=(worker_adi,),
                daemon=True
            )

            thread.start()
            self.workerlar.append(thread)

    # Worker havuzunu tamamen durdurur
    def durdur(self):
        if not self.calisiyor:
            return

        self.calisiyor = False

        # Çalışan worker threadlerinin kapanması beklenir
        for thread in self.workerlar:
            if thread.is_alive():
                thread.join(timeout=1.5)

        self.workerlar = []

    # Her workerın kuyruktan sürekli iş almasını sağlar
    def worker_dongusu(
        self,
        worker_adi
    ):
        while self.calisiyor:

            # Sıradaki iş kuyruktan alınır
            is_id = self.is_kuyrugu.siradaki_isi_al(
                timeout=0.2
            )

            if is_id is None:
                continue

            # Worker bu sırada durdurulduysa alınan iş tekrar kuyruğa bırakılır
            if not self.calisiyor:
                self.is_kuyrugu.kuyruga_ekle(is_id)
                self.is_kuyrugu.is_tamamlandi()
                break

            try:
                self.isi_calistir(
                    is_id,
                    worker_adi
                )

            finally:
                self.is_kuyrugu.is_tamamlandi()

    # Kuyruktan alınan işi çalıştırır
    def isi_calistir(
        self,
        is_id,
        worker_adi
    ):
        veri = self.veritabani.is_getir(
            is_id
        )

        if veri is None:
            return

        # Aynı işin ikinci kez çalıştırılması engellenir
        if veri["durum"] != "BEKLIYOR":
            return

        baslama_zamani = (
            datetime.now().isoformat()
        )

        # İş çalışıyor durumuna alınır ve worker bilgisi kaydedilir
        self.veritabani.durum_guncelle(
            is_id,
            "CALISIYOR",
            worker=worker_adi,
            hata_mesaji=None,
            baslama_zamani=baslama_zamani
        )

        print(
            f"[{worker_adi}] "
            f"{veri['ad']} çalıştırılıyor."
        )

        try:
            # Görev türüne göre ilgili işlem çalıştırılır
            self.gorevi_uygula(veri)

            bitis_zamani = (
                datetime.now().isoformat()
            )

            # Başarılı iş tamamlandı durumuna alınır
            self.veritabani.durum_guncelle(
                is_id,
                "TAMAMLANDI",
                worker=worker_adi,
                hata_mesaji=None,
                bitis_zamani=bitis_zamani
            )

            print(
                f"[{worker_adi}] "
                f"{veri['ad']} tamamlandı."
            )

        except Exception as hata:
            # Hata alan iş retry işlemine gönderilir
            self.hata_isle(
                veri,
                worker_adi,
                str(hata)
            )

    # Görev türüne göre hangi işlemin çalışacağını belirler
    def gorevi_uygula(
        self,
        veri
    ):
        tur = veri["tur"]

        if tur == "DOSYA_ISLE":
            self.dosya_isle()

        elif tur == "RAPOR_OLUSTUR":
            self.rapor_olustur()

        elif tur == "EPOSTA_GONDER":
            self.eposta_gonder()

        elif tur == "HATA_TEST":
            self.hata_testi()

        else:
            raise Exception(
                f"Bilinmeyen görev türü: {tur}"
            )

    # Dosya işleme görevini temsil eder
    def dosya_isle(self):
        time.sleep(3)

    # Rapor oluşturma görevini temsil eder
    def rapor_olustur(self):
        time.sleep(5)

    # Eposta gönderme görevini temsil eder
    def eposta_gonder(self):
        time.sleep(2)

    # Retry ve DLQ testi için bilinçli hata oluşturur
    def hata_testi(self):
        time.sleep(2)

        raise Exception(
            "Test amacıyla görev başarısız oldu."
        )

    # Hata alan işin retry ve DLQ sürecini yönetir
    def hata_isle(
        self,
        veri,
        worker_adi,
        hata_mesaji
    ):
        retry_sayisi = (
            veri["retry_sayisi"] + 1
        )

        max_retry = veri["max_retry"]

        if retry_sayisi <= max_retry:

            # Exponential backoff
            # 1 retry 2 saniye, 2 retry 4 saniye, 3 retry 8 saniye
            bekleme_suresi = (
                2 ** retry_sayisi
            )

            sonraki_deneme = (
                datetime.now()
                + timedelta(
                    seconds=bekleme_suresi
                )
            )

            # İş retry bekliyor durumuna alınır
            self.veritabani.retry_guncelle(
                veri["id"],
                retry_sayisi,
                sonraki_deneme.isoformat(),
                hata_mesaji
            )

            print(
                f"[{worker_adi}] "
                f"{veri['ad']} başarısız oldu. "
                f"Retry {retry_sayisi}/{max_retry}. "
                f"{bekleme_suresi} saniye sonra "
                f"tekrar denenecek."
            )

        else:
            # Retry hakkı biten iş DLQ durumuna alınır
            self.veritabani.durum_guncelle(
                veri["id"],
                "BASARISIZ",
                worker=None,
                hata_mesaji=hata_mesaji,
                bitis_zamani=(
                    datetime.now().isoformat()
                )
            )

            print(
                f"[{worker_adi}] "
                f"{veri['ad']} maksimum retry "
                f"sayısını aştı. "
                f"DLQ'ya gönderildi."
            )