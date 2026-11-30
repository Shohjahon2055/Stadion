from django.contrib import admin
from .models import Booking


@admin.action(description="Tanlangan bronlarni TASDIQLASH")
def mark_confirmed(modeladmin, request, queryset):
    queryset.update(status='confirmed')


@admin.action(description="Tanlangan bronlarni YAKUNLANGAN deb belgilash")
def mark_completed(modeladmin, request, queryset):
    queryset.update(status='completed')


@admin.action(description="Tanlangan bronlarni BEKOR QILISH")
def mark_cancelled(modeladmin, request, queryset):
    queryset.update(status='cancelled')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'booking_code',
        'stadium',
        'customer_name',
        'customer_phone',
        'date',
        'start_time',
        'end_time',
        'total_price',
        'payment_status',
        'status',
    )
    list_editable = ('status', 'payment_status')
    list_filter = ('status', 'payment_status', 'date', 'stadium')
    search_fields = ('booking_code', 'customer_name', 'customer_phone', 'stadium__name')
    actions = [mark_confirmed, mark_completed, mark_cancelled]
    ordering = ('-date', '-start_time')