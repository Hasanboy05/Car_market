import calendar
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone


class Kategoriya(models.Model):
    nomi = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"

    def __str__(self):
        return self.nomi


class FoydalanuvchiProfili(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profil'
    )
    telefon = models.CharField(max_length=20, blank=True)
    telegram = models.CharField(max_length=100, blank=True)
    shahar = models.CharField(max_length=100, blank=True, default='Toshkent')

    class Meta:
        verbose_name = "Foydalanuvchi profili"
        verbose_name_plural = "Foydalanuvchi profillari"

    def __str__(self):
        return f"{self.user.username} profili"


class Avtomobil(models.Model):

    VALYUTA_TANLOV = [
        ('UZS', "So'm"),
        ('USD', 'Dollar ($)'),
    ]

    HOLAT_TANLOV = [
        ('faol', 'Sotuvda'),
        ('sotildi', 'Sotildi'),
        ('nofaol', 'Nofaol'),
    ]

    UZATMA_TANLOV = [
        ('avtomat', 'Avtomat'),
        ('mexanika', 'Mexanika'),
        ('variator', 'Variator'),
        ('robot', 'Robot'),
    ]

    egasi = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='avtomobillar'
    )

    marka = models.CharField(max_length=100)
    model = models.CharField(max_length=100)

    kategoriya = models.ForeignKey(
        Kategoriya,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='avtomobillar'
    )

    yil = models.PositiveIntegerField()

    narx = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    valyuta = models.CharField(
        max_length=3,
        choices=VALYUTA_TANLOV,
        default='UZS'
    )

    rasm = models.ImageField(
        upload_to='avtomobillar/',
        blank=True,
        null=True
    )

    yurgan_masofa = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Kilometr hisobida"
    )

    yoqilgi_turi = models.CharField(
        max_length=50,
        blank=True
    )

    uzatmalar_qutisi = models.CharField(
        max_length=20,
        choices=UZATMA_TANLOV,
        blank=True
    )

    rangi = models.CharField(
        max_length=50,
        blank=True
    )

    shahar = models.CharField(
        max_length=100,
        blank=True,
        default='Toshkent'
    )

    tavsif = models.TextField(blank=True)

    telefon = models.CharField(
        max_length=20,
        blank=True
    )

    telegram = models.CharField(
        max_length=100,
        blank=True,
        help_text="Telegram username, masalan: @username"
    )

    holat = models.CharField(
        max_length=20,
        choices=HOLAT_TANLOV,
        default='faol'
    )

    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = "Avtomobil"
        verbose_name_plural = "Avtomobillar"

    @property
    def formatted_narx(self):
        butun = int(self.narx)
        if self.narx == butun:
            son_str = f"{butun:,}".replace(",", " ")
        else:
            son_str = f"{self.narx:,.2f}".replace(",", " ")
        if self.valyuta == 'USD':
            return f"$ {son_str}"
        return f"{son_str} so'm"

    def __str__(self):
        return f"{self.marka} {self.model}".strip()


class AvtomobilRasmi(models.Model):

    RASM_TURLARI = [
        ('tashqi', 'Tashqi ko‘rinishi'),
        ('ichki', 'Ichki salon'),
        ('shina', 'Shinalar va disklar'),
    ]

    avtomobil = models.ForeignKey(
        Avtomobil,
        on_delete=models.CASCADE,
        related_name='rasmlar'
    )

    rasm = models.ImageField(
        upload_to='avtomobillar/galereya/'
    )

    turi = models.CharField(
        max_length=20,
        choices=RASM_TURLARI,
        default='tashqi'
    )

    class Meta:
        verbose_name = "Avtomobil rasmi"
        verbose_name_plural = "Avtomobil rasmlari"

    def __str__(self):
        return f"{self.avtomobil} - {self.get_turi_display()}"


class Sevimli(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sevimlilar'
    )
    avtomobil = models.ForeignKey(
        Avtomobil,
        on_delete=models.CASCADE,
        related_name='sevimli_foydalanuvchilar'
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('user', 'avtomobil')
        verbose_name = "Sevimli avtomobil"
        verbose_name_plural = "Sevimli avtomobillar"

    def __str__(self):
        return f"{self.user.username} - {self.avtomobil}"


class Buyurtma(models.Model):
    TOLOV_TURLARI = [
        ('visa', 'Visa / Mastercard (Demo)'),
        ('karta', 'Uzcard / Humo (Demo)'),
        ('naqd', 'Naqd pul (Salonda / Uchrashuvda)'),
        ('nasiya', 'Avtokredit / Muddatli to‘lov (Demo)'),
    ]

    TOLOV_HOLATLARI = [
        ('tolangan', "To'langan (Tasdiqlangan)"),
        ('kutilmoqda', "Naqd / Kredit tasdiqlanishi kutilmoqda"),
    ]

    buyurtma_raqami = models.CharField(max_length=32, unique=True)
    avtomobil = models.OneToOneField(
        Avtomobil,
        on_delete=models.CASCADE,
        related_name='buyurtma'
    )
    xaridor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='xaridlar'
    )
    tolov_turi = models.CharField(max_length=20, choices=TOLOV_TURLARI)
    tolov_holati = models.CharField(
        max_length=20,
        choices=TOLOV_HOLATLARI,
        default='tolangan'
    )
    summa = models.DecimalField(max_digits=12, decimal_places=2)
    valyuta = models.CharField(max_length=3, choices=Avtomobil.VALYUTA_TANLOV)
    xaridor_ismi = models.CharField(max_length=150)
    xaridor_telefon = models.CharField(max_length=20)
    karta_oxirgi_4 = models.CharField(max_length=4, blank=True)
    muddat_oy = models.PositiveIntegerField(null=True, blank=True)
    boshlangich_tolov = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    tolangan_oylar = models.PositiveIntegerField(default=0)
    izoh = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar"

    def _format_pul(self, qiymat):
        if qiymat is None:
            return "-"
        butun = int(qiymat)
        if qiymat == butun:
            son_str = f"{butun:,}".replace(",", " ")
        else:
            son_str = f"{qiymat:,.2f}".replace(",", " ")
        if self.valyuta == 'USD':
            return f"$ {son_str}"
        return f"{son_str} so'm"

    @property
    def formatted_summa(self):
        return self._format_pul(self.summa)

    @property
    def formatted_boshlangich_tolov(self):
        return self._format_pul(self.boshlangich_tolov)

    @property
    def qoldiq_summa(self):
        if self.tolov_turi != 'nasiya' or self.boshlangich_tolov is None:
            return Decimal('0.00')
        asosiy_qarz = max(Decimal('0.00'), self.summa - self.boshlangich_tolov)
        if not self.muddat_oy or self.tolangan_oylar <= 0:
            return asosiy_qarz
        if self.tolangan_oylar >= self.muddat_oy:
            return Decimal('0.00')
        oylik = (asosiy_qarz / Decimal(self.muddat_oy)).quantize(Decimal('0.01'))
        return max(Decimal('0.00'), asosiy_qarz - (oylik * self.tolangan_oylar))

    @property
    def formatted_qoldiq_summa(self):
        return self._format_pul(self.qoldiq_summa)

    @property
    def oylik_tolov(self):
        if self.tolov_turi != 'nasiya' or not self.muddat_oy or self.boshlangich_tolov is None:
            return None
        asosiy_qarz = max(Decimal('0.00'), self.summa - self.boshlangich_tolov)
        return (asosiy_qarz / Decimal(self.muddat_oy)).quantize(Decimal('0.01'))

    @property
    def formatted_oylik_tolov(self):
        return self._format_pul(self.oylik_tolov)

    @property
    def tolov_foizi(self):
        if not self.muddat_oy:
            return 0
        return min(100, round((self.tolangan_oylar / self.muddat_oy) * 100))

    @property
    def barchasi_tolangan(self):
        return bool(self.muddat_oy and self.tolangan_oylar >= self.muddat_oy)

    @property
    def keyingi_oy_raqami(self):
        if not self.muddat_oy or self.tolangan_oylar >= self.muddat_oy:
            return None
        return self.tolangan_oylar + 1

    @staticmethod
    def _add_months(boshlangich_sana, oylar):
        jami_oy = boshlangich_sana.month - 1 + oylar
        yil = boshlangich_sana.year + jami_oy // 12
        oy = jami_oy % 12 + 1
        oxirgi_kun = calendar.monthrange(yil, oy)[1]
        kun = min(boshlangich_sana.day, oxirgi_kun)
        return date(yil, oy, kun)

    @property
    def keyingi_tolov_sanasi(self):
        if self.tolov_turi != 'nasiya' or not self.muddat_oy or self.barchasi_tolangan:
            return None
        sana = timezone.localtime(self.created_at).date() if timezone.is_aware(self.created_at) else self.created_at.date()
        return self._add_months(sana, self.tolangan_oylar + 1)

    @staticmethod
    def _navbatdagi_holat(sana, bugun):
        farq = (sana - bugun).days
        if farq < 0:
            return ('otgan', '🚨', f"Muddati {abs(farq)} kun o‘tgan")
        if farq <= 7:
            if farq == 0:
                return ('yaqin', '⏰', "Bugun to‘lov kuni!")
            return ('yaqin', '⏰', f"Yaqinlashmoqda ({farq} kun qoldi)")
        return ('navbatdagi', '⏳', "Navbatdagi to‘lov")

    @property
    def keyingi_tolov_holati(self):
        if self.barchasi_tolangan:
            return {'kodi': 'tugagan', 'emoji': '🎉', 'matn': "Barcha oylar to‘liq to‘landi!"}
        sana = self.keyingi_tolov_sanasi
        if not sana:
            return None
        bugun = timezone.localdate()
        kodi, emoji, matn = self._navbatdagi_holat(sana, bugun)
        return {'kodi': kodi, 'emoji': emoji, 'matn': matn}

    @property
    def tolov_jadvali(self):
        if self.tolov_turi != 'nasiya' or not self.muddat_oy or self.oylik_tolov is None:
            return []
        bosh_sana = timezone.localtime(self.created_at).date() if timezone.is_aware(self.created_at) else self.created_at.date()
        bugun = timezone.localdate()
        oylik_str = self.formatted_oylik_tolov
        jadval = []
        for i in range(1, self.muddat_oy + 1):
            sana = self._add_months(bosh_sana, i)
            if i <= self.tolangan_oylar:
                kodi, emoji, holat_matn = 'tolangan', '✅', "To‘landi"
            elif i == self.tolangan_oylar + 1:
                kodi, emoji, holat_matn = self._navbatdagi_holat(sana, bugun)
            else:
                kodi, emoji, holat_matn = 'kutilmoqda', '🗓️', "Rejalashtirilgan"

            jadval.append({
                'oy': i,
                'sana': sana,
                'summa': oylik_str,
                'kodi': kodi,
                'emoji': emoji,
                'holat_matn': holat_matn,
                'navbatdagi_mi': (i == self.tolangan_oylar + 1),
            })
        return jadval

    def __str__(self):
        return f"{self.buyurtma_raqami} - {self.avtomobil}"

