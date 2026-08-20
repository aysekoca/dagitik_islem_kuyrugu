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

        # Retry kontrolü için gerekli değişkenler oluşturuldu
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

        # Görev adının boş olması engellendi
        if not ad:
            return False, "Görev adı boş bırakılamaz."

        # Idempotency key verilmezse benzersiz bir key oluşturuldu
        if idempotency_key is None:
            idempotency_key = str(uuid.uuid4())

        # Yeni görev veritabanına kaydedildi
        is_id = self.veritabani.is_ekle(
            ad=ad,
            tur=tur,
            oncelik=oncelik,
            idempotency_key=idempotency_key,
            max_retry=max_retry
        )

        # Aynı key ile tekrar görev eklenmesi engellendi
        if is_id is None:
            return (
                False,
                "Aynı idempotency key ile "
                "bir görev zaten mevcut."
            )

        # Kaydedilen görev iş kuyruğuna eklendi
        self.is_kuyrugu.kuyruga_ekle(is_id)

        return (
            True,
            f"Görev kuyruğa eklendi. ID: {is_id}"
        )

    def retry_kontrolunu_baslat(self):
        if self.retry_kontrol_calisiyor:
            return

        self.retry_kontrol_calisiyor = True

        # Retry kontrolü ayrı bir thread üzerinde başlatıldı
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

                # Sadece retry bekleyen işler kontrol edildi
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

                # Retry zamanı gelen iş tekrar bekliyor durumuna alındı
                if zaman <= simdi:

                    self.veritabani.durum_guncelle(
                        veri["id"],
                        "BEKLIYOR",
                        worker=None
                    )

                    # İş tekrar kuyruğa eklendi
                    self.is_kuyrugu.kuyruga_ekle(
                        veri["id"]
                    )

            # Retry kontrolü her saniye tekrarlandı
            time.sleep(1)