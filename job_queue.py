import queue
import threading
from datetime import datetime

from models import Is


class IsKuyrugu:
    def __init__(self, veritabani):
        self.veritabani = veritabani

        # Öncelikli iş kuyruğu oluşturuldu
        self.kuyruk = queue.PriorityQueue()
        self.kilit = threading.Lock()

    def kuyruga_ekle(self, is_id):
        # Kuyruğa eklenecek iş veritabanından alındı
        veri = self.veritabani.is_getir(is_id)

        if veri is None:
            return False

        is_nesnesi = Is.sozlukten_olustur(veri)

        # Sadece bekleyen veya retry bekleyen işlerin eklenmesi sağlandı
        if is_nesnesi.durum not in ["BEKLIYOR", "RETRY_BEKLIYOR"]:
            return False

        # Yüksek öncelikli işlerin önce alınması sağlandı
        # PriorityQueue küçük sayıyı önce aldığı için öncelik negatife çevrildi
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
            # Sıradaki iş kuyruktan alındı
            _, _, is_id = self.kuyruk.get(timeout=timeout)
            return is_id

        except queue.Empty:
            return None

    def is_tamamlandi(self):
        self.kuyruk.task_done()

    def kuyruk_boyutu(self):
        return self.kuyruk.qsize()

    def bekleyen_isleri_yukle(self):
        # Veritabanındaki mevcut işler alındı
        isler = self.veritabani.isleri_getir()

        yuklenen = 0

        for veri in isler:

            # Bekleyen işler tekrar kuyruğa yüklendi
            if veri["durum"] == "BEKLIYOR":
                if self.kuyruga_ekle(veri["id"]):
                    yuklenen += 1

            elif veri["durum"] == "RETRY_BEKLIYOR":
                sonraki_deneme = veri.get("sonraki_deneme")

                if sonraki_deneme:
                    try:
                        zaman = datetime.fromisoformat(sonraki_deneme)

                        # Retry zamanı gelen işler tekrar kuyruğa alındı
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