import queue
import threading
from datetime import datetime

from models import Is


class IsKuyrugu:
    def __init__(self, veritabani):
        self.veritabani = veritabani
        self.kuyruk = queue.PriorityQueue()
        self.kilit = threading.Lock()

    def kuyruga_ekle(self, is_id):
        veri = self.veritabani.is_getir(is_id)

        if veri is None:
            return False

        is_nesnesi = Is.sozlukten_olustur(veri)

        if is_nesnesi.durum not in ["BEKLIYOR", "RETRY_BEKLIYOR"]:
            return False

        # PriorityQueue küçük sayıyı önce alır.
        # Bizde yüksek öncelik 3 olduğu için negatife çeviriyoruz.
        self.kuyruk.put(
            (
                -is_nesnesi.oncelik,
                is_nesnesi.id,
                is_nesnesi.id
            )
        )

        return True

    def siradaki_isi_al(self, timeout=1):
        try:
            _, _, is_id = self.kuyruk.get(timeout=timeout)
            return is_id

        except queue.Empty:
            return None

    def is_tamamlandi(self):
        self.kuyruk.task_done()

    def kuyruk_boyutu(self):
        return self.kuyruk.qsize()

    def bekleyen_isleri_yukle(self):
        isler = self.veritabani.isleri_getir()

        yuklenen = 0

        for veri in isler:
            if veri["durum"] == "BEKLIYOR":
                if self.kuyruga_ekle(veri["id"]):
                    yuklenen += 1

            elif veri["durum"] == "RETRY_BEKLIYOR":
                sonraki_deneme = veri.get("sonraki_deneme")

                if sonraki_deneme:
                    try:
                        zaman = datetime.fromisoformat(sonraki_deneme)

                        if zaman <= datetime.now():
                            self.veritabani.durum_guncelle(
                                veri["id"],
                                "BEKLIYOR"
                            )

                            if self.kuyruga_ekle(veri["id"]):
                                yuklenen += 1

                    except ValueError:
                        pass

        return yuklenen