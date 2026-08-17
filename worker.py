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

    # -------------------------------------------------
    # WORKER HAVUZUNU BAŞLAT
    # -------------------------------------------------

    def baslat(self):
        if self.calisiyor:
            return

        self.calisiyor = True
        self.workerlar = []

        for i in range(self.worker_sayisi):
            worker_adi = f"Worker-{i + 1}"

            thread = threading.Thread(
                target=self.worker_dongusu,
                args=(worker_adi,),
                daemon=True
            )

            thread.start()
            self.workerlar.append(thread)

    # -------------------------------------------------
    # WORKER HAVUZUNU DURDUR
    # -------------------------------------------------

    def durdur(self):
        self.calisiyor = False

    # -------------------------------------------------
    # HER WORKER'IN SÜREKLİ ÇALIŞAN DÖNGÜSÜ
    # -------------------------------------------------

    def worker_dongusu(
        self,
        worker_adi
    ):
        while self.calisiyor:

            is_id = self.is_kuyrugu.siradaki_isi_al(
                timeout=1
            )

            if is_id is None:
                continue

            try:
                self.isi_calistir(
                    is_id,
                    worker_adi
                )

            finally:
                self.is_kuyrugu.is_tamamlandi()

    # -------------------------------------------------
    # İŞİ ÇALIŞTIR
    # -------------------------------------------------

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

        # İş artık bekleyen durumda değilse
        # ikinci kez çalıştırma.
        if veri["durum"] != "BEKLIYOR":
            return

        baslama_zamani = (
            datetime.now().isoformat()
        )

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
            self.gorevi_uygula(veri)

            bitis_zamani = (
                datetime.now().isoformat()
            )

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
            self.hata_isle(
                veri,
                worker_adi,
                str(hata)
            )

    # -------------------------------------------------
    # GÖREV TÜRÜNE GÖRE ÇALIŞTIR
    # -------------------------------------------------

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

    # -------------------------------------------------
    # ÖRNEK GÖREVLER
    # -------------------------------------------------

    def dosya_isle(self):
        time.sleep(3)

    def rapor_olustur(self):
        time.sleep(5)

    def eposta_gonder(self):
        time.sleep(2)

    # -------------------------------------------------
    # DLQ / RETRY TESTİ
    # -------------------------------------------------

    def hata_testi(self):
        time.sleep(2)

        # Test amacıyla bilinçli olarak
        # her zaman hata oluşturuyoruz.
        raise Exception(
            "Test amacıyla görev başarısız oldu."
        )

    # -------------------------------------------------
    # HATA + RETRY + EXPONENTIAL BACKOFF
    # -------------------------------------------------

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

            # Exponential Backoff
            #
            # 1. retry → 2 saniye
            # 2. retry → 4 saniye
            # 3. retry → 8 saniye
            bekleme_suresi = (
                2 ** retry_sayisi
            )

            sonraki_deneme = (
                datetime.now()
                + timedelta(
                    seconds=bekleme_suresi
                )
            )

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
            # Maksimum retry sayısını geçti.
            # İş artık Dead Letter Queue'ya düşer.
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