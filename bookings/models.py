import uuid
from django.conf import settings
from django.db import models
from stadiums.models import Stadium


class Booking(models.Model):
    STATUS_CHOICES = (
        ('pending', "Kutilmoqda (Admin tasdiqlashi kerak)"),
        ('confirmed', "Tasdiqlangan"),
        ('completed', "Yakunlangan (O'ynab bo'lindi)"),
        ('cancelled', "Bekor qilingan"),
    )

    PAYMENT_STATUS_CHOICES = (
        ('unpaid', "To'lanmagan"),
        ('deposit_paid', "Zaklad to'langan"),
        ('fully_paid', "To'liq to'langan"),
    )

    PAYMENT_METHOD_CHOICES = (
        ('cash', "Naqd pul (Stadionda)"),
        ('card_transfer', "Karta orqali o'tkazma"),
        ('online', "Onlayn to'lov"),
    )

    SOURCE_CHOICES = (
        ('website', "Veb-sayt orqali"),
        ('telegram_bot', "Telegram bot orqali"),
        ('admin_manual', "Admin qo'lda kiritgan (Telefon orqali)"),
    )

    booking_code = models.CharField(max_length=10, unique=True, editable=False, verbose_name="Bron kodi")
    stadium = models.ForeignKey(Stadium, on_delete=models.CASCADE, related_name='bookings', verbose_name="Stadion")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookings',
        null=True,
        blank=True,
        verbose_name="Foydalanuvchi",
    )

    customer_name = models.CharField(max_length=150, verbose_name="Mijoz ismi")
    customer_phone = models.CharField(max_length=20, verbose_name="Telefon raqami")
    telegram_username = models.CharField(max_length=100, blank=True, null=True, verbose_name="Telegram username")
    telegram_chat_id = models.BigIntegerField(blank=True, null=True, verbose_name="Telegram Chat ID")
    notes = models.TextField(blank=True, verbose_name="Mijoz izohi")

    date = models.DateField(verbose_name="O'yin sanasi")
    start_time = models.TimeField(verbose_name="Boshlanish vaqti")
    end_time = models.TimeField(verbose_name="Tugash vaqti")
    duration_hours = models.DecimalField(max_digits=4, decimal_places=1, default=1.0, verbose_name="Davomiyligi (soat)")

    total_price = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name="Umumiy summa (so'm)")
    paid_amount = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name="To'langan summa (so'm)")
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='unpaid', verbose_name="To'lov holati")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='cash', verbose_name="To'lov turi")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Bron holati")
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='website', verbose_name="Buyurtma manbasi")
    cancellation_reason = models.CharField(max_length=255, blank=True, verbose_name="Bekor qilish sababi")

    admin_notified = models.BooleanField(default=False, verbose_name="Adminga yangi bron haqida xabar ketdimi")
    reminder_sent = models.BooleanField(default=False, verbose_name="O'yinga 1 soat qolganda eslatma yuborildimi")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Bron (Buyurtma)"
        verbose_name_plural = "Bronlar (Buyurtmalar)"
        ordering = ['-date', '-start_time']
        indexes = [
            models.Index(fields=['stadium', 'date', 'status']),
            models.Index(fields=['customer_phone']),
            models.Index(fields=['booking_code']),
        ]

    def save(self, *args, **kwargs):
        if not self.booking_code:
            self.booking_code = uuid.uuid4().hex[:6].upper()
        super().save(*args, **kwargs)

    @property
    def remaining_amount(self):
        return max(0, self.total_price - self.paid_amount)

    def __str__(self):
        return (
            f"[{self.booking_code}] {self.stadium.name} | {self.date} "
            f"({self.start_time.strftime('%H:%M')}-{self.end_time.strftime('%H:%M')}) - {self.customer_name}"
        )