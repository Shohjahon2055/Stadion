from datetime import datetime
from django.core.management.base import BaseCommand
from django.utils import timezone
from bookings.models import Booking


class Command(BaseCommand):
    help = "Vaqti o'tib ketgan faol bronlarni 'completed' holatiga o'tkazadi"

    def handle(self, *args, **options):
        now = timezone.localtime()
        today = now.date()
        current_time = now.time()

        bookings = Booking.objects.filter(
            status__in=['pending', 'confirmed'],
            date__lte=today,
        )

        updated_count = 0
        for b in bookings:
            end_dt = timezone.make_aware(
                datetime.combine(b.date, b.end_time),
                timezone.get_current_timezone(),
            )
            # Agar tugash vaqti boshlanish vaqtidan kichik bo'lsa (yarim tundan o'tsa)
            if b.end_time <= b.start_time:
                end_dt += timezone.timedelta(days=1)

            if end_dt <= now:
                b.status = 'completed'
                b.save(update_fields=['status', 'updated_at'])
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"Yangilangan bronlar soni: {updated_count}")
        )