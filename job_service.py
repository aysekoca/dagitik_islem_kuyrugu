import threading
import time
import uuid
from datetime import datetime


class IsServisi:
    def __init__(
        self,
        veritabani,
        is_kuyrugu
    ):
        self.veritabani = veritabani
        self.is_kuyrugu = is_kuyrugu

        self.retry_thread = None
        self.retry_kontrol_calisiyor = False

    def is_olustur(
        self,
        ad,
        tur,
        oncelik,
        idempotency_key=None,
        max_retry=3
    ):
        ad = ad.strip()

        if not ad:
            return False, "Görev adı boş bırakılamaz."

        if idempotency_key is None:
            idempotency_key = str(uuid.uuid4())

        is_id = self.veritabani.is_ekle(
            ad=ad,
            tur=tur,
            oncelik=oncelik,
            idempotency_key=idempotency_key,
            max_retry=max_retry
        )

        if is_id is None:
            return (
                False,
                "Aynı idempotency key ile "
                "bir görev zaten mevcut."
            )

        self.is_kuyrugu.kuyruga_ekle(is_id)

        return (
            True,
            f"Görev kuyruğa eklendi. ID: {is_id}"
        )

    def retry_kontrolunu_baslat(self):
        if self.retry_kontrol_calisiyor:
            return

        self.retry_kontrol_calisiyor = True

        self.retry_thread = threading.Thread(
            target=self.retry_kontrol_dongusu,
            daemon=True
        )

        self.retry_thread.start()

    def retry_kontrolunu_durdur(self):
        self.retry_kontrol_calisiyor = False

    def retry_kontrol_dongusu(self):
        while self.retry_kontrol_calisiyor:

            isler = self.veritabani.isleri_getir()

            simdi = datetime.now()

            for veri in isler:

                if veri["durum"] != "RETRY_BEKLIYOR":
                    continue

                sonraki_deneme = veri["sonraki_deneme"]

                if not sonraki_deneme:
                    continue

                try:
                    zaman = datetime.fromisoformat(
                        sonraki_deneme
                    )

                except ValueError:
                    continue

                if zaman <= simdi:

                    self.veritabani.durum_guncelle(
                        veri["id"],
                        "BEKLIYOR",
                        worker=None
                    )

                    self.is_kuyrugu.kuyruga_ekle(
                        veri["id"]
                    )

            time.sleep(1)