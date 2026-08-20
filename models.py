from dataclasses import dataclass
from typing import Optional


# Sistemdeki bir işin sahip olduğu bilgileri tutar
@dataclass
class Is:
    id: Optional[int]
    ad: str
    tur: str
    oncelik: int
    durum: str
    idempotency_key: str
    retry_sayisi: int = 0
    max_retry: int = 3
    sonraki_deneme: Optional[str] = None
    worker: Optional[str] = None
    hata_mesaji: Optional[str] = None
    olusturulma_zamani: Optional[str] = None
    baslama_zamani: Optional[str] = None
    bitis_zamani: Optional[str] = None

    # Veritabanından gelen sözlük verisini Is nesnesine dönüştürür
    @staticmethod
    def sozlukten_olustur(veri):
        return Is(
            id=veri.get("id"),
            ad=veri.get("ad"),
            tur=veri.get("tur"),
            oncelik=veri.get("oncelik"),
            durum=veri.get("durum"),
            idempotency_key=veri.get("idempotency_key"),
            retry_sayisi=veri.get("retry_sayisi", 0),
            max_retry=veri.get("max_retry", 3),
            sonraki_deneme=veri.get("sonraki_deneme"),
            worker=veri.get("worker"),
            hata_mesaji=veri.get("hata_mesaji"),
            olusturulma_zamani=veri.get("olusturulma_zamani"),
            baslama_zamani=veri.get("baslama_zamani"),
            bitis_zamani=veri.get("bitis_zamani")
        )