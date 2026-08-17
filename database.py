import sqlite3
import threading
from datetime import datetime


class Veritabani:
    def __init__(self, db_adi="jobs.db"):
        self.db_adi = db_adi
        self.kilit = threading.Lock()
        self.tablo_olustur()

    def baglanti_olustur(self):
        return sqlite3.connect(
            self.db_adi,
            check_same_thread=False
        )

    def tablo_olustur(self):
        with self.baglanti_olustur() as baglanti:
            baglanti.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ad TEXT NOT NULL,
                    tur TEXT NOT NULL,
                    oncelik INTEGER NOT NULL DEFAULT 2,
                    durum TEXT NOT NULL DEFAULT 'BEKLIYOR',

                    idempotency_key TEXT NOT NULL UNIQUE,

                    retry_sayisi INTEGER NOT NULL DEFAULT 0,
                    max_retry INTEGER NOT NULL DEFAULT 3,
                    sonraki_deneme TEXT,

                    worker TEXT,
                    hata_mesaji TEXT,

                    olusturulma_zamani TEXT NOT NULL,
                    baslama_zamani TEXT,
                    bitis_zamani TEXT
                )
            """)

            baglanti.commit()

    def is_ekle(
        self,
        ad,
        tur,
        oncelik,
        idempotency_key,
        max_retry=3
    ):
        simdi = datetime.now().isoformat()

        try:
            with self.kilit:
                with self.baglanti_olustur() as baglanti:
                    cursor = baglanti.execute("""
                        INSERT INTO jobs (
                            ad,
                            tur,
                            oncelik,
                            durum,
                            idempotency_key,
                            retry_sayisi,
                            max_retry,
                            olusturulma_zamani
                        )
                        VALUES (?, ?, ?, 'BEKLIYOR', ?, 0, ?, ?)
                    """, (
                        ad,
                        tur,
                        oncelik,
                        idempotency_key,
                        max_retry,
                        simdi
                    ))

                    baglanti.commit()
                    return cursor.lastrowid

        except sqlite3.IntegrityError:
            return None

    def isleri_getir(self):
        with self.baglanti_olustur() as baglanti:
            baglanti.row_factory = sqlite3.Row

            cursor = baglanti.execute("""
                SELECT *
                FROM jobs
                ORDER BY
                    CASE durum
                        WHEN 'CALISIYOR' THEN 1
                        WHEN 'BEKLIYOR' THEN 2
                        WHEN 'RETRY_BEKLIYOR' THEN 3
                        WHEN 'BASARISIZ' THEN 4
                        WHEN 'TAMAMLANDI' THEN 5
                        ELSE 6
                    END,
                    oncelik DESC,
                    id DESC
            """)

            return [dict(satir) for satir in cursor.fetchall()]

    def is_getir(self, is_id):
        with self.baglanti_olustur() as baglanti:
            baglanti.row_factory = sqlite3.Row

            cursor = baglanti.execute(
                "SELECT * FROM jobs WHERE id = ?",
                (is_id,)
            )

            satir = cursor.fetchone()

            if satir is None:
                return None

            return dict(satir)

    def durum_guncelle(
        self,
        is_id,
        durum,
        worker=None,
        hata_mesaji=None,
        baslama_zamani=None,
        bitis_zamani=None
    ):
        with self.kilit:
            with self.baglanti_olustur() as baglanti:
                baglanti.execute("""
                    UPDATE jobs
                    SET
                        durum = ?,
                        worker = ?,
                        hata_mesaji = ?,
                        baslama_zamani =
                            COALESCE(?, baslama_zamani),
                        bitis_zamani =
                            COALESCE(?, bitis_zamani)
                    WHERE id = ?
                """, (
                    durum,
                    worker,
                    hata_mesaji,
                    baslama_zamani,
                    bitis_zamani,
                    is_id
                ))

                baglanti.commit()

    def retry_guncelle(
        self,
        is_id,
        retry_sayisi,
        sonraki_deneme,
        hata_mesaji
    ):
        with self.kilit:
            with self.baglanti_olustur() as baglanti:
                baglanti.execute("""
                    UPDATE jobs
                    SET
                        durum = 'RETRY_BEKLIYOR',
                        retry_sayisi = ?,
                        sonraki_deneme = ?,
                        hata_mesaji = ?,
                        worker = NULL
                    WHERE id = ?
                """, (
                    retry_sayisi,
                    sonraki_deneme,
                    hata_mesaji,
                    is_id
                ))

                baglanti.commit()

    def yarim_kalanlari_kurtar(self):
        with self.kilit:
            with self.baglanti_olustur() as baglanti:
                cursor = baglanti.execute("""
                    UPDATE jobs
                    SET
                        durum = 'BEKLIYOR',
                        worker = NULL,
                        baslama_zamani = NULL
                    WHERE durum = 'CALISIYOR'
                """)

                baglanti.commit()

                return cursor.rowcount
            