from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.text import slugify


class Stadium(models.Model):
    SURFACE_CHOICES = (
        ('artificial', "Sun'iy chim"),
        ('indoor', "Yopiq zal (Futzal)"),
        ('natural', "Tabiiy chim"),
    )

    SIZE_CHOICES = (
        ('5v5', "5x5 (Mini-futbol)"),
        ('6v6', "6x6"),
        ('7v7', "7x7"),
        ('11v11', "11x11 (Katta maydon)"),
    )

    name = models.CharField(max_length=200, verbose_name="Stadion nomi")
    slug = models.SlugField(max_length=220, unique=True, blank=True, verbose_name="URL nomi (Slug)")
    city = models.CharField(max_length=100, default="Ohangaron", verbose_name="Shahar / Tuman")
    address = models.CharField(max_length=300, verbose_name="To'liq manzil")
    description = models.TextField(blank=True, verbose_name="Stadion haqida batafsil")

    latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True, verbose_name="Kenglik (Latitude)")
    longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True, verbose_name="Uzunlik (Longitude)")

    default_price_per_hour = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        validators=[MinValueValidator(0)],
        verbose_name="Standart 1 soatlik narx (so'm)",
    )
    open_time = models.TimeField(default="08:00", verbose_name="Ochilish vaqti")
    close_time = models.TimeField(default="23:00", verbose_name="Yopilish vaqti")

    surface_type = models.CharField(max_length=20, choices=SURFACE_CHOICES, default='artificial', verbose_name="Qoplama turi")
    field_size = models.CharField(max_length=10, choices=SIZE_CHOICES, default='5v5', verbose_name="Maydon o'lchami")
    has_shower = models.BooleanField(default=True, verbose_name="Dush va yechinish xonasi")
    has_parking = models.BooleanField(default=True, verbose_name="Avtoturargoh")
    has_lighting = models.BooleanField(default=True, verbose_name="Kechki yoritish tizimi")
    has_tribune = models.BooleanField(default=False, verbose_name="Tomoshabinlar o'rindig'i")

    contact_phone = models.CharField(max_length=20, blank=True, verbose_name="Stadion ma'muri telefoni")
    main_image = models.ImageField(upload_to='stadiums/main/', blank=True, null=True, verbose_name="Asosiy rasm")
    is_active = models.BooleanField(default=True, verbose_name="Saytda faolmi (ko'rinadimi)")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Stadion"
        verbose_name_plural = "Stadionlar"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['city', 'is_active']),
            models.Index(fields=['slug']),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "stadium"
            slug = base_slug
            counter = 1
            while Stadium.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.city})"


class StadiumImage(models.Model):
    stadium = models.ForeignKey(Stadium, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='stadiums/gallery/', verbose_name="Qo'shimcha rasm")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Stadion rasmi"
        verbose_name_plural = "Stadion rasmlari"


class PriceRule(models.Model):
    stadium = models.ForeignKey(Stadium, on_delete=models.CASCADE, related_name='price_rules')
    start_time = models.TimeField(verbose_name="Boshlanish vaqti")
    end_time = models.TimeField(verbose_name="Tugash vaqti")
    price_per_hour = models.DecimalField(max_digits=10, decimal_places=0, verbose_name="Shu vaqtdagi narx (so'm)")
    is_weekend_only = models.BooleanField(default=False, verbose_name="Faqat shanba/yakshanba kunlari uchunmi")

    class Meta:
        verbose_name = "Maxsus narx qoidasi"
        verbose_name_plural = "Maxsus narx qoidalari"

    def __str__(self):
        return f"{self.stadium.name}: {self.start_time}-{self.end_time} -> {self.price_per_hour} so'm"


class Review(models.Model):
    stadium = models.ForeignKey(Stadium, on_delete=models.CASCADE, related_name='reviews')
    author_name = models.CharField(max_length=100, verbose_name="Mijoz ismi")
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Baho (1-5)",
    )
    comment = models.TextField(blank=True, verbose_name="Izoh")
    is_approved = models.BooleanField(default=True, verbose_name="Saytda ko'rinsinmi")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Sharh"
        verbose_name_plural = "Sharhlar"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.stadium.name} - {self.rating}★ ({self.author_name})"