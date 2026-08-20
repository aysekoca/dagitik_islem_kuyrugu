import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

def yuvarlak_dikdortgen(canvas, x1, y1, x2, y2, r=12, **kwargs):
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    if r < 0:
        r = 0

    noktalar = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]

    return canvas.create_polygon(
        noktalar,
        smooth=True,
        splinesteps=24,
        **kwargs
    )


# =======================================================
# YARDIMCI WIDGET: YUVARLAK KÖŞELİ BUTON
# =======================================================

class YuvarlakButon(tk.Canvas):
    def __init__(
        self,
        parent,
        text,
        komut,
        renk,
        hover_renk,
        yazi_renk="white",
        radius=10,
        font=("Segoe UI", 11, "bold"),
        yukseklik=42
    ):
        zemin = parent["bg"]

        super().__init__(
            parent,
            height=yukseklik,
            bg=zemin,
            highlightthickness=0,
            bd=0,
            cursor="hand2"
        )

        self.text = text
        self.komut = komut
        self.renk = renk
        self.hover_renk = hover_renk
        self.aktif_renk = renk
        self.yazi_renk = yazi_renk
        self.radius = radius
        self.font = font
        self.etkin = True

        self.bind("<Configure>", self._ciz)
        self.bind("<Enter>", self._uzerine_gel)
        self.bind("<Leave>", self._uzerinden_ayril)
        self.bind("<Button-1>", self._tikla)

    def _ciz(self, event=None):
        self.delete("all")

        w = self.winfo_width()
        h = self.winfo_height()

        if w < 4 or h < 4:
            return

        renk = self.aktif_renk if self.etkin else "#334155"
        yazi = self.yazi_renk if self.etkin else "#94A3B8"

        yuvarlak_dikdortgen(
            self, 1, 1, w - 1, h - 1,
            r=self.radius,
            fill=renk,
            outline=""
        )

        self.create_text(
            w / 2, h / 2,
            text=self.text,
            fill=yazi,
            font=self.font
        )

    def _uzerine_gel(self, event=None):
        if self.etkin:
            self.aktif_renk = self.hover_renk
            self._ciz()

    def _uzerinden_ayril(self, event=None):
        self.aktif_renk = self.renk
        self._ciz()

    def _tikla(self, event=None):
        if self.etkin and self.komut:
            self.komut()

    def durum_ayarla(self, etkin):
        self.etkin = etkin
        self._ciz()


# =======================================================
# YARDIMCI WIDGET: DURUM ROZETİ (PILL BADGE)
# =======================================================

class DurumRozeti(tk.Canvas):
    def __init__(
        self,
        parent,
        text,
        renk,
        soft_renk,
        genislik=126,
        yukseklik=26,
        font=("Segoe UI", 9, "bold")
    ):
        zemin = parent["bg"]

        super().__init__(
            parent,
            width=genislik,
            height=yukseklik,
            bg=zemin,
            highlightthickness=0,
            bd=0
        )

        self.genislik = genislik
        self.yukseklik = yukseklik
        self.font = font

        self.guncelle(text, renk, soft_renk)

    def guncelle(self, text, renk, soft_renk):
        self.delete("all")

        w, h = self.genislik, self.yukseklik

        yuvarlak_dikdortgen(
            self, 0, 0, w, h,
            r=h / 2,
            fill=soft_renk,
            outline=""
        )

        self.create_oval(
            12, h / 2 - 3.5, 19, h / 2 + 3.5,
            fill=renk,
            outline=""
        )

        self.create_text(
            (w + 18) / 2, h / 2,
            text=text,
            fill=renk,
            font=self.font
        )


class KuyrukArayuzu:
    def __init__(
        self,
        root,
        veritabani,
        is_servisi,
        worker_havuzu,
        is_kuyrugu
    ):
        self.root = root
        self.veritabani = veritabani
        self.is_servisi = is_servisi
        self.worker_havuzu = worker_havuzu
        self.is_kuyrugu = is_kuyrugu

        self.onceki_durumlar = {}

        self.root.title("Dağıtık İşlem Kuyruğu")
        self.root.geometry("1420x870")
        self.root.minsize(1140, 720)

        self.renkler = {
            "arka": "#0B1220",
            "panel": "#141B2D",
            "panel_acik": "#1C2438",
            "panel_kenar": "#252E44",
            "yazi": "#F1F5F9",
            "ikincil": "#8B96AB",

            "mavi": "#3B82F6",
            "mavi_hover": "#2563EB",
            "mavi_soft": "#132038",

            "yesil": "#22C55E",
            "yesil_hover": "#16A34A",
            "yesil_soft": "#122A1C",

            "sari": "#F59E0B",
            "sari_hover": "#D97706",
            "sari_soft": "#2A2113",

            "kirmizi": "#EF4444",
            "kirmizi_hover": "#DC2626",
            "kirmizi_soft": "#2C1518",

            "mor": "#A855F7",
            "mor_hover": "#9333EA",
            "mor_soft": "#20172E",

            "gri_soft": "#1C2438",
        }

        self.root.configure(bg=self.renkler["arka"])

        self.stil_ayarla()
        self.arayuzu_olustur()

        self.tabloyu_yenile()
        self.workerlari_yenile()

        self.root.after(1000, self.otomatik_yenile)

    # -------------------------------------------------
    # STİL
    # -------------------------------------------------

    def stil_ayarla(self):
        style = ttk.Style()

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Treeview",
            background=self.renkler["panel"],
            foreground=self.renkler["yazi"],
            fieldbackground=self.renkler["panel"],
            rowheight=38,
            borderwidth=0,
            font=("Segoe UI", 11)
        )

        style.configure(
            "Treeview.Heading",
            background=self.renkler["panel_acik"],
            foreground=self.renkler["ikincil"],
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            borderwidth=0
        )

        style.map(
            "Treeview.Heading",
            background=[("active", self.renkler["panel_acik"])]
        )

        style.map(
            "Treeview",
            background=[("selected", "#1D3A63")],
            foreground=[("selected", "white")]
        )

        style.configure(
            "TCombobox",
            padding=7,
            font=("Segoe UI", 11),
            fieldbackground=self.renkler["panel_acik"],
            background=self.renkler["panel_acik"],
            foreground=self.renkler["yazi"],
            arrowcolor=self.renkler["ikincil"],
            bordercolor=self.renkler["panel_kenar"],
            lightcolor=self.renkler["panel_acik"],
            darkcolor=self.renkler["panel_acik"]
        )

        style.map(
            "TCombobox",
            fieldbackground=[("readonly", self.renkler["panel_acik"])],
            background=[("readonly", self.renkler["panel_acik"])],
            foreground=[("readonly", self.renkler["yazi"])]
        )

        style.configure(
            "Vertical.TScrollbar",
            background=self.renkler["panel_acik"],
            troughcolor=self.renkler["panel"],
            bordercolor=self.renkler["panel"],
            arrowcolor=self.renkler["ikincil"],
            relief="flat"
        )

        self.root.option_add("*TCombobox*Listbox.background", self.renkler["panel_acik"])
        self.root.option_add("*TCombobox*Listbox.foreground", self.renkler["yazi"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", self.renkler["mavi"])
        self.root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 11))

    # -------------------------------------------------
    # ANA ARAYÜZ
    # -------------------------------------------------

    def arayuzu_olustur(self):
        self.baslik_olustur()
        self.istatistik_alani_olustur()

        ana_alan = tk.Frame(
            self.root,
            bg=self.renkler["arka"]
        )

        ana_alan.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=(5, 20)
        )

        # SOL PANEL
        sol_container = tk.Frame(
            ana_alan,
            bg=self.renkler["arka"],
            width=330
        )

        sol_container.pack(
            side="left",
            fill="y",
            padx=(0, 18)
        )

        sol_container.pack_propagate(False)

        self.sol_canvas = tk.Canvas(
            sol_container,
            bg=self.renkler["arka"],
            highlightthickness=0
        )

        # Görünür kaydırma çubuğu yok — fare imleci bu alanın
        # üzerine geldiğinde tekerlekle kaydırma aktif olur.
        self.sol_canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.sol_canvas.bind(
            "<Enter>",
            lambda e: self.sol_canvas.bind_all(
                "<MouseWheel>", self.mouse_scroll
            )
        )

        self.sol_canvas.bind(
            "<Leave>",
            lambda e: self.sol_canvas.unbind_all("<MouseWheel>")
        )

        sol_panel = tk.Frame(
            self.sol_canvas,
            bg=self.renkler["arka"]
        )

        self.sol_canvas_window = self.sol_canvas.create_window(
            (0, 0),
            window=sol_panel,
            anchor="nw"
        )

        sol_panel.bind(
            "<Configure>",
            self.sol_scroll_guncelle
        )

        self.sol_canvas.bind(
            "<Configure>",
            self.sol_genislik_guncelle
        )

        # SAĞ PANEL
        sag_panel = tk.Frame(
            ana_alan,
            bg=self.renkler["arka"]
        )

        sag_panel.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.gorev_formu_olustur(sol_panel)
        self.worker_paneli_olustur(sol_panel)

        self.tablo_olustur(sag_panel)
        self.log_paneli_olustur(sag_panel)

    def sol_scroll_guncelle(self, event=None):
        self.sol_canvas.configure(
            scrollregion=self.sol_canvas.bbox("all")
        )

    def sol_genislik_guncelle(self, event):
        self.sol_canvas.itemconfig(
            self.sol_canvas_window,
            width=event.width
        )

    def mouse_scroll(self, event):
        if event.delta > 0:
            self.sol_canvas.yview_scroll(-1, "units")
        elif event.delta < 0:
            self.sol_canvas.yview_scroll(1, "units")

    def _tablo_scroll(self, event):
        if event.delta > 0:
            self.tablo.yview_scroll(-2, "units")
        elif event.delta < 0:
            self.tablo.yview_scroll(2, "units")

    # -------------------------------------------------
    # KART ÇERÇEVESİ (genel amaçlı, sabit yükseklikli)
    # -------------------------------------------------

    def kart_cercevesi(self, parent, **pack_opts):
        """Kenarlıklı, sade bir kart çerçevesi döndürür (içine widget
        eklenir). Not: önceki sürümde köşeler otomatik yükseklik
        hesaplayan bir Canvas ile yuvarlatılıyordu; bu, kaydırılabilir
        panel içinde sürekli <Configure> tetikleyip titremeye (jitter)
        yol açtığından kaldırıldı. Basit ve kararlı bir Frame kullanılır."""

        dis = tk.Frame(
            parent,
            bg=self.renkler["panel"],
            highlightthickness=1,
            highlightbackground=self.renkler["panel_kenar"]
        )

        dis.pack(fill="x", **pack_opts)

        return dis

    # -------------------------------------------------
    # BAŞLIK
    # -------------------------------------------------

    def baslik_olustur(self):
        alan = tk.Frame(
            self.root,
            bg=self.renkler["arka"]
        )

        alan.pack(
            fill="x",
            padx=25,
            pady=(20, 12)
        )

        sol = tk.Frame(alan, bg=self.renkler["arka"])
        sol.pack(side="left")

        rozet_canvas = tk.Canvas(
            sol,
            width=46,
            height=46,
            bg=self.renkler["arka"],
            highlightthickness=0
        )

        rozet_canvas.pack(side="left", padx=(0, 14))

        yuvarlak_dikdortgen(
            rozet_canvas, 1, 1, 45, 45,
            r=13,
            fill=self.renkler["mavi_soft"],
            outline=self.renkler["mavi"],
            width=1
        )

        rozet_canvas.create_text(
            23, 23,
            text="⚙",
            font=("Segoe UI", 19, "bold"),
            fill=self.renkler["mavi"]
        )

        yazi_alan = tk.Frame(sol, bg=self.renkler["arka"])
        yazi_alan.pack(side="left")

        tk.Label(
            yazi_alan,
            text="Dağıtık İşlem Kuyruğu",
            font=("Segoe UI", 23, "bold"),
            bg=self.renkler["arka"],
            fg=self.renkler["yazi"]
        ).pack(anchor="w")

        self.sistem_durum = DurumRozeti(
            alan,
            "Sistem Hazır",
            self.renkler["sari"],
            self.renkler["sari_soft"],
            genislik=150,
            yukseklik=32,
            font=("Segoe UI", 10, "bold")
        )

        self.sistem_durum.pack(side="right", pady=4)

    # -------------------------------------------------
    # İSTATİSTİKLER
    # -------------------------------------------------

    def istatistik_alani_olustur(self):
        alan = tk.Frame(
            self.root,
            bg=self.renkler["arka"]
        )

        alan.pack(
            fill="x",
            padx=25,
            pady=(5, 18)
        )

        self.toplam_label = self.stat_karti(
            alan, "Toplam İş", "▤", self.renkler["mavi"]
        )

        self.bekleyen_label = self.stat_karti(
            alan, "Bekleyen", "⏱", self.renkler["sari"]
        )

        self.calisan_label = self.stat_karti(
            alan, "Çalışan", "⚙", self.renkler["mor"]
        )

        self.tamamlanan_label = self.stat_karti(
            alan, "Tamamlanan", "✓", self.renkler["yesil"]
        )

        self.basarisiz_label = self.stat_karti(
            alan, "DLQ / Başarısız", "⚠", self.renkler["kirmizi"]
        )

    def stat_karti(self, parent, baslik, ikon, renk):
        dis = tk.Frame(parent, bg=self.renkler["arka"])

        dis.pack(
            side="left",
            fill="both",
            expand=True,
            padx=6
        )

        canvas = tk.Canvas(
            dis,
            bg=self.renkler["arka"],
            highlightthickness=0,
            height=98
        )

        canvas.pack(fill="both", expand=True)

        icerik = tk.Frame(canvas, bg=self.renkler["panel"])

        ikon_canvas = tk.Canvas(
            icerik,
            width=38,
            height=38,
            bg=self.renkler["panel"],
            highlightthickness=0
        )

        ikon_canvas.pack(anchor="w")

        yuvarlak_dikdortgen(
            ikon_canvas, 0, 0, 38, 38,
            r=11,
            fill=self._soft_renk(renk),
            outline=""
        )

        ikon_canvas.create_text(
            19, 20,
            text=ikon,
            font=("Segoe UI", 14, "bold"),
            fill=renk
        )

        tk.Label(
            icerik,
            text=baslik,
            font=("Segoe UI", 10),
            bg=self.renkler["panel"],
            fg=self.renkler["ikincil"]
        ).pack(anchor="w", pady=(8, 0))

        sayi_label = tk.Label(
            icerik,
            text="0",
            font=("Segoe UI", 25, "bold"),
            bg=self.renkler["panel"],
            fg=self.renkler["yazi"]
        )

        sayi_label.pack(anchor="w")

        pencere = {"id": None}

        def ciz(event=None):
            canvas.delete("bg")
            w = canvas.winfo_width()
            h = canvas.winfo_height()

            if w < 4 or h < 4:
                return

            yuvarlak_dikdortgen(
                canvas, 1, 1, w - 1, h - 1,
                r=16,
                fill=self.renkler["panel"],
                outline=self.renkler["panel_kenar"],
                width=1,
                tags="bg"
            )

            canvas.tag_lower("bg")

            if pencere["id"] is None:
                pencere["id"] = canvas.create_window(
                    18, h / 2, window=icerik, anchor="w"
                )
            else:
                canvas.coords(pencere["id"], 18, h / 2)

        canvas.bind("<Configure>", ciz)

        return sayi_label

    def _soft_renk(self, renk):
        eslesme = {
            self.renkler["mavi"]: self.renkler["mavi_soft"],
            self.renkler["sari"]: self.renkler["sari_soft"],
            self.renkler["mor"]: self.renkler["mor_soft"],
            self.renkler["yesil"]: self.renkler["yesil_soft"],
            self.renkler["kirmizi"]: self.renkler["kirmizi_soft"],
        }

        return eslesme.get(renk, self.renkler["gri_soft"])

    # -------------------------------------------------
    # GÖREV FORMU
    # -------------------------------------------------

    def gorev_formu_olustur(self, parent):
        parent_bg_ref = tk.Frame(parent, bg=self.renkler["arka"])
        parent_bg_ref.pack(fill="x")

        icerik = self.kart_cercevesi(parent_bg_ref)

        tk.Label(
            icerik,
            text="Yeni Görev",
            font=("Segoe UI", 15, "bold"),
            bg=self.renkler["panel"],
            fg=self.renkler["yazi"]
        ).pack(anchor="w", padx=20, pady=(18, 3))

        tk.Label(
            icerik,
            text="Yeni bir işi kuyruğa ekle",
            font=("Segoe UI", 10),
            bg=self.renkler["panel"],
            fg=self.renkler["ikincil"]
        ).pack(anchor="w", padx=20, pady=(0, 16))

        self.form_label(icerik, "Görev Adı")

        self.ad_entry = tk.Entry(
            icerik,
            bg=self.renkler["panel_acik"],
            fg=self.renkler["yazi"],
            insertbackground="white",
            relief="flat",
            font=("Segoe UI", 12),
            highlightthickness=1,
            highlightbackground=self.renkler["panel_kenar"],
            highlightcolor=self.renkler["mavi"]
        )

        self.ad_entry.pack(fill="x", padx=20, ipady=9)

        self.form_label(icerik, "Görev Türü")

        self.tur_combo = ttk.Combobox(
            icerik,
            state="readonly",
            values=[
                "Dosya İşle",
                "Rapor Oluştur",
                "E-posta Gönder",
                "Hata Testi"
            ]
        )

        self.tur_combo.current(0)
        self.tur_combo.pack(fill="x", padx=20)

        self.form_label(icerik, "Öncelik")

        self.oncelik_combo = ttk.Combobox(
            icerik,
            state="readonly",
            values=["Düşük", "Orta", "Yüksek"]
        )

        self.oncelik_combo.current(1)
        self.oncelik_combo.pack(fill="x", padx=20)

        self.form_label(icerik, "Idempotency Key (isteğe bağlı)")

        self.key_entry = tk.Entry(
            icerik,
            bg=self.renkler["panel_acik"],
            fg=self.renkler["yazi"],
            insertbackground="white",
            relief="flat",
            font=("Segoe UI", 11),
            highlightthickness=1,
            highlightbackground=self.renkler["panel_kenar"],
            highlightcolor=self.renkler["mavi"]
        )

        self.key_entry.pack(fill="x", padx=20, ipady=8)

        tk.Label(
            icerik,
            text="Boş bırakırsan otomatik benzersiz key üretilir.",
            font=("Segoe UI", 9),
            bg=self.renkler["panel"],
            fg=self.renkler["ikincil"],
            wraplength=270,
            justify="left"
        ).pack(anchor="w", padx=20, pady=(5, 16))

        buton_alan = tk.Frame(icerik, bg=self.renkler["panel"])
        buton_alan.pack(fill="x", padx=20, pady=(4, 20))

        YuvarlakButon(
            buton_alan,
            "GÖREVİ KUYRUĞA EKLE",
            self.gorev_ekle,
            self.renkler["mavi"],
            self.renkler["mavi_hover"],
            radius=8,
            font=("Segoe UI", 10, "bold"),
            yukseklik=32
        ).pack(fill="x")

    def form_label(self, parent, text):
        tk.Label(
            parent,
            text=text,
            font=("Segoe UI", 10, "bold"),
            bg=self.renkler["panel"],
            fg=self.renkler["ikincil"]
        ).pack(anchor="w", padx=20, pady=(10, 6))

    # -------------------------------------------------
    # WORKER PANELİ
    # -------------------------------------------------

    def worker_paneli_olustur(self, parent):
        wrap = tk.Frame(parent, bg=self.renkler["arka"])
        wrap.pack(fill="x", pady=(15, 20))

        icerik = self.kart_cercevesi(wrap)

        tk.Label(
            icerik,
            text="Worker Havuzu",
            font=("Segoe UI", 15, "bold"),
            bg=self.renkler["panel"],
            fg=self.renkler["yazi"]
        ).pack(anchor="w", padx=20, pady=(18, 14))

        self.worker_rozetleri = []

        for i in range(self.worker_havuzu.worker_sayisi):
            satir = tk.Frame(icerik, bg=self.renkler["panel_acik"])
            satir.pack(fill="x", padx=20, pady=4)

            tk.Label(
                satir,
                text=f"Worker-{i + 1}",
                font=("Segoe UI", 10, "bold"),
                bg=self.renkler["panel_acik"],
                fg=self.renkler["yazi"]
            ).pack(side="left", padx=12, pady=8)

            rozet = DurumRozeti(
                satir,
                "Kapalı",
                self.renkler["kirmizi"],
                self.renkler["kirmizi_soft"],
                genislik=100,
                yukseklik=24
            )

            rozet.pack(side="right", padx=10, pady=6)

            self.worker_rozetleri.append(rozet)

        buton_alan = tk.Frame(icerik, bg=self.renkler["panel"])
        buton_alan.pack(fill="x", padx=20, pady=(16, 20))

        # Worker havuzu tek butonla başlatılıp durdurulur
        self.worker_butonu = YuvarlakButon(
            buton_alan,
            "▶  Workerları Başlat",
            self.worker_ac_kapat,
            self.renkler["yesil"],
            self.renkler["yesil_hover"],
            yukseklik=40
        )

        self.worker_butonu.pack(fill="x")

    # -------------------------------------------------
    # TABLO
    # -------------------------------------------------

    def tablo_olustur(self, parent):
        ust = tk.Frame(parent, bg=self.renkler["arka"])
        ust.pack(fill="x", pady=(0, 10))

        tk.Label(
            ust,
            text="İş Kuyruğu",
            font=("Segoe UI", 16, "bold"),
            bg=self.renkler["arka"],
            fg=self.renkler["yazi"]
        ).pack(side="left")

        self.kuyruk_sayisi_label = tk.Label(
            ust,
            text="Kuyruk: 0",
            font=("Segoe UI", 10),
            bg=self.renkler["arka"],
            fg=self.renkler["ikincil"]
        )

        self.kuyruk_sayisi_label.pack(side="right")

        tablo_dis = tk.Frame(
            parent,
            bg=self.renkler["panel"],
            highlightthickness=1,
            highlightbackground=self.renkler["panel_kenar"]
        )

        tablo_dis.pack(fill="both", expand=True)

        tablo_frame = tk.Frame(tablo_dis, bg=self.renkler["panel"])
        tablo_frame.pack(fill="both", expand=True, padx=1, pady=1)

        sutunlar = ("id", "ad", "tur", "oncelik", "durum", "retry", "worker")

        self.tablo = ttk.Treeview(
            tablo_frame,
            columns=sutunlar,
            show="headings"
        )

        basliklar = {
            "id": "ID",
            "ad": "Görev",
            "tur": "Tür",
            "oncelik": "Öncelik",
            "durum": "Durum",
            "retry": "Retry",
            "worker": "Worker"
        }

        for sutun in sutunlar:
            self.tablo.heading(sutun, text=basliklar[sutun])

        self.tablo.column("id", width=50, anchor="center")
        self.tablo.column("ad", width=220)
        self.tablo.column("tur", width=140)
        self.tablo.column("oncelik", width=90, anchor="center")
        self.tablo.column("durum", width=140, anchor="center")
        self.tablo.column("retry", width=70, anchor="center")
        self.tablo.column("worker", width=100, anchor="center")

        self.tablo.pack(side="left", fill="both", expand=True)

        # Görünür kaydırma çubuğu yok — fare imleci tablonun
        # üzerine geldiğinde tekerlekle kaydırma aktif olur.
        self.tablo.bind(
            "<Enter>",
            lambda e: self.tablo.bind_all(
                "<MouseWheel>", self._tablo_scroll
            )
        )

        self.tablo.bind(
            "<Leave>",
            lambda e: self.tablo.unbind_all("<MouseWheel>")
        )

        # Zebra (çift/tek satır) arka planları — önce tanımlanır ki
        # durum etiketleri (son eklenen tag) öncelikli olsun.
        self.tablo.tag_configure("cift", background=self.renkler["panel"])
        self.tablo.tag_configure("tek", background="#171F33")

        self.tablo.tag_configure(
            "TAMAMLANDI", foreground="#86EFAC"
        )

        self.tablo.tag_configure(
            "CALISIYOR",
            foreground="#D8B4FE",
            background=self.renkler["mor_soft"]
        )

        self.tablo.tag_configure(
            "BEKLIYOR", foreground="#FCD34D"
        )

        self.tablo.tag_configure(
            "RETRY_BEKLIYOR", foreground="#FB923C"
        )

        self.tablo.tag_configure(
            "BASARISIZ",
            foreground="#FCA5A5",
            background=self.renkler["kirmizi_soft"]
        )

    # -------------------------------------------------
    # LOG PANELİ
    # -------------------------------------------------

    def log_paneli_olustur(self, parent):
        alan = tk.Frame(
            parent,
            bg=self.renkler["panel"],
            height=155,
            highlightthickness=1,
            highlightbackground=self.renkler["panel_kenar"]
        )

        alan.pack(fill="x", pady=(14, 0))
        alan.pack_propagate(False)

        baslik = tk.Frame(alan, bg=self.renkler["panel"])
        baslik.pack(fill="x", padx=16, pady=(12, 6))

        tk.Label(
            baslik,
            text="Sistem Logları",
            font=("Segoe UI", 12, "bold"),
            bg=self.renkler["panel"],
            fg=self.renkler["yazi"]
        ).pack(side="left")

        tk.Button(
            baslik,
            text="Temizle",
            command=self.log_temizle,
            bg=self.renkler["panel_acik"],
            fg=self.renkler["ikincil"],
            activebackground=self.renkler["panel_kenar"],
            activeforeground=self.renkler["yazi"],
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 9)
        ).pack(side="right")

        self.log_text = tk.Text(
            alan,
            bg=self.renkler["panel"],
            fg=self.renkler["ikincil"],
            insertbackground="white",
            relief="flat",
            height=5,
            font=("Consolas", 10),
            state="disabled",
            wrap="word"
        )

        self.log_text.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        self.log_text.tag_configure("basari", foreground=self.renkler["yesil"])
        self.log_text.tag_configure("hata", foreground=self.renkler["kirmizi"])
        self.log_text.tag_configure("uyari", foreground=self.renkler["sari"])
        self.log_text.tag_configure("bilgi", foreground=self.renkler["mavi"])
        self.log_text.tag_configure("normal", foreground=self.renkler["ikincil"])
        self.log_text.tag_configure("zaman", foreground="#5B6479")

        self.log_yaz("Sistem arayüzü başlatıldı.")

    # -------------------------------------------------
    # GÖREV EKLE
    # -------------------------------------------------

    def gorev_ekle(self):
        ad = self.ad_entry.get().strip()

        if not ad:
            messagebox.showwarning(
                "Eksik Bilgi",
                "Lütfen görev adı gir."
            )
            return

        tur_map = {
            "Dosya İşle": "DOSYA_ISLE",
            "Rapor Oluştur": "RAPOR_OLUSTUR",
            "E-posta Gönder": "EPOSTA_GONDER",
            "Hata Testi": "HATA_TEST"
        }

        oncelik_map = {
            "Düşük": 1,
            "Orta": 2,
            "Yüksek": 3
        }

        tur = tur_map[self.tur_combo.get()]
        oncelik = oncelik_map[self.oncelik_combo.get()]

        key = self.key_entry.get().strip()

        if not key:
            key = None

        basarili, mesaj = self.is_servisi.is_olustur(
            ad=ad,
            tur=tur,
            oncelik=oncelik,
            idempotency_key=key
        )

        if basarili:
            self.log_yaz(f"Görev eklendi: {ad}")

            self.ad_entry.delete(0, tk.END)
            self.key_entry.delete(0, tk.END)

            self.tabloyu_yenile()

        else:
            self.log_yaz(f"Görev eklenemedi: {mesaj}")

            messagebox.showerror("Görev Eklenemedi", mesaj)

    # -------------------------------------------------
    # WORKER KONTROL
    # -------------------------------------------------

    # Worker havuzunu tek butonla açıp kapatır
    def worker_ac_kapat(self):
        if self.worker_havuzu.calisiyor:
            self.worker_havuzu.durdur()
            self.is_servisi.retry_kontrolunu_durdur()

            self.sistem_durum.guncelle(
                "Sistem Durduruldu",
                self.renkler["kirmizi"],
                self.renkler["kirmizi_soft"]
            )

            self.log_yaz("Worker havuzu durduruldu.")

        else:
            self.worker_havuzu.baslat()
            self.is_servisi.retry_kontrolunu_baslat()

            self.sistem_durum.guncelle(
                "Sistem Çalışıyor",
                self.renkler["yesil"],
                self.renkler["yesil_soft"]
            )

            self.log_yaz(
                f"{self.worker_havuzu.worker_sayisi} worker başlatıldı."
            )

        self.workerlari_yenile()
        self.tabloyu_yenile()

    # Worker butonunun yazısını ve rengini duruma göre günceller
    def worker_butonu_guncelle(self):
        if not hasattr(self, "worker_butonu"):
            return

        if self.worker_havuzu.calisiyor:
            self.worker_butonu.text = "■  Workerları Durdur"
            self.worker_butonu.renk = self.renkler["kirmizi"]
            self.worker_butonu.hover_renk = self.renkler["kirmizi_hover"]
            self.worker_butonu.aktif_renk = self.renkler["kirmizi"]
        else:
            self.worker_butonu.text = "▶  Workerları Başlat"
            self.worker_butonu.renk = self.renkler["yesil"]
            self.worker_butonu.hover_renk = self.renkler["yesil_hover"]
            self.worker_butonu.aktif_renk = self.renkler["yesil"]

        self.worker_butonu.durum_ayarla(True)

    # -------------------------------------------------
    # TABLO YENİLEME
    # -------------------------------------------------

    def tabloyu_yenile(self):
        isler = self.veritabani.isleri_getir()

        secili = self.tablo.selection()
        secili_id = None

        if secili:
            secili_id = self.tablo.item(secili[0], "values")[0]

        for oge in self.tablo.get_children():
            self.tablo.delete(oge)

        toplam = len(isler)
        bekleyen = 0
        calisan = 0
        tamamlanan = 0
        basarisiz = 0

        tur_gorunum = {
            "DOSYA_ISLE": "Dosya İşle",
            "RAPOR_OLUSTUR": "Rapor",
            "EPOSTA_GONDER": "E-posta",
            "HATA_TEST": "Hata Testi"
        }

        oncelik_gorunum = {
            1: "Düşük",
            2: "Orta",
            3: "Yüksek"
        }

        durum_gorunum = {
            "BEKLIYOR": "Bekliyor",
            "CALISIYOR": "Çalışıyor",
            "TAMAMLANDI": "Tamamlandı",
            "RETRY_BEKLIYOR": "Retry Bekliyor",
            "BASARISIZ": "DLQ"
        }

        for sira, veri in enumerate(isler):
            durum = veri["durum"]

            if durum in ["BEKLIYOR", "RETRY_BEKLIYOR"]:
                bekleyen += 1
            elif durum == "CALISIYOR":
                calisan += 1
            elif durum == "TAMAMLANDI":
                tamamlanan += 1
            elif durum == "BASARISIZ":
                basarisiz += 1

            zebra_tag = "cift" if sira % 2 == 0 else "tek"

            item_id = self.tablo.insert(
                "",
                "end",
                values=(
                    veri["id"],
                    veri["ad"],
                    tur_gorunum.get(veri["tur"], veri["tur"]),
                    oncelik_gorunum.get(veri["oncelik"], veri["oncelik"]),
                    durum_gorunum.get(durum, durum),
                    f"{veri['retry_sayisi']}/{veri['max_retry']}",
                    veri["worker"] or "-"
                ),
                tags=(zebra_tag, durum)
            )

            if secili_id is not None and str(veri["id"]) == str(secili_id):
                self.tablo.selection_set(item_id)

            self.durum_degisimini_kontrol_et(veri)

        self.toplam_label.config(text=str(toplam))
        self.bekleyen_label.config(text=str(bekleyen))
        self.calisan_label.config(text=str(calisan))
        self.tamamlanan_label.config(text=str(tamamlanan))
        self.basarisiz_label.config(text=str(basarisiz))

        self.kuyruk_sayisi_label.config(
            text=f"Kuyrukta bekleyen: {self.is_kuyrugu.kuyruk_boyutu()}"
        )

    # -------------------------------------------------
    # LOG DURUM DEĞİŞİMİ
    # -------------------------------------------------

    def durum_degisimini_kontrol_et(self, veri):
        is_id = veri["id"]
        yeni_durum = veri["durum"]

        eski_durum = self.onceki_durumlar.get(is_id)

        if eski_durum is not None and eski_durum != yeni_durum:
            mesajlar = {
                "CALISIYOR": f"{veri['ad']} işlenmeye başladı.",
                "TAMAMLANDI": f"{veri['ad']} başarıyla tamamlandı.",
                "RETRY_BEKLIYOR": f"{veri['ad']} başarısız oldu, tekrar denenecek.",
                "BASARISIZ": f"{veri['ad']} DLQ'ya gönderildi.",
                "BEKLIYOR": f"{veri['ad']} tekrar kuyruğa alındı."
            }

            mesaj = mesajlar.get(yeni_durum)

            if mesaj:
                self.log_yaz(mesaj)

        self.onceki_durumlar[is_id] = yeni_durum

    # -------------------------------------------------
    # WORKER DURUMLARI
    # -------------------------------------------------

    def workerlari_yenile(self):
        isler = self.veritabani.isleri_getir()

        aktif_workerlar = {}

        for veri in isler:
            if veri["durum"] == "CALISIYOR" and veri["worker"]:
                aktif_workerlar[veri["worker"]] = veri["ad"]

        for i, rozet in enumerate(self.worker_rozetleri):
            worker_adi = f"Worker-{i + 1}"

            if worker_adi in aktif_workerlar:
                rozet.guncelle(
                    "Çalışıyor",
                    self.renkler["yesil"],
                    self.renkler["yesil_soft"]
                )
            elif self.worker_havuzu.calisiyor:
                rozet.guncelle(
                    "Boşta",
                    self.renkler["ikincil"],
                    self.renkler["gri_soft"]
                )
            else:
                rozet.guncelle(
                    "Kapalı",
                    self.renkler["kirmizi"],
                    self.renkler["kirmizi_soft"]
                )

        # Başlat/Durdur butonu da worker durumuna göre yenilenir
        self.worker_butonu_guncelle()

    # -------------------------------------------------
    # OTOMATİK YENİLEME
    # -------------------------------------------------

    def otomatik_yenile(self):
        self.tabloyu_yenile()
        self.workerlari_yenile()

        self.root.after(1000, self.otomatik_yenile)

    # -------------------------------------------------
    # LOG
    # -------------------------------------------------

    def _log_etiketi_belirle(self, mesaj):
        mesaj_kucuk = mesaj.lower()

        if "tamamlandı" in mesaj_kucuk or "başlatıldı" in mesaj_kucuk:
            return "basari"
        if "başarısız" in mesaj_kucuk or "dlq" in mesaj_kucuk or "eklenemedi" in mesaj_kucuk:
            return "hata"
        if "retry" in mesaj_kucuk or "durduruldu" in mesaj_kucuk or "tekrar" in mesaj_kucuk:
            return "uyari"
        if "eklendi" in mesaj_kucuk or "işlenmeye" in mesaj_kucuk:
            return "bilgi"

        return "normal"

    def log_yaz(self, mesaj):
        zaman = datetime.now().strftime("%H:%M:%S")
        etiket = self._log_etiketi_belirle(mesaj)

        self.log_text.config(state="normal")

        self.log_text.insert(tk.END, f"[{zaman}] ", "zaman")
        self.log_text.insert(tk.END, f"{mesaj}\n", etiket)

        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")

    def log_temizle(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state="disabled")
