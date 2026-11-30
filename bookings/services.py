from datetime import datetime, timedelta
from decimal import Decimal
from stadiums.models import Stadium, PriceRule


def calculate_booking_pricing(stadium: Stadium, target_date, start_time, end_time):
    """
    Berilgan sana va vaqt oralig'i uchun davomiylik (soat) va umumiy summani hisoblaydi.
    Agar PriceRule mavjud bo'lsa, har bir soat uchun mos narxni oladi.
    """
    start_dt = datetime.combine(target_date, start_time)
    end_dt = datetime.combine(target_date, end_time)

    if end_dt <= start_dt:
        raise ValueError("Tugash vaqti boshlanish vaqtidan kech bo'lishi kerak.")

    total_seconds = (end_dt - start_dt).total_seconds()
    duration_hours = Decimal(str(round(total_seconds / 3600, 2)))

    is_weekend = target_date.weekday() in (5, 6)  # Shanba = 5, Yakshanba = 6
    rules = list(stadium.price_rules.all())

    total_price = Decimal('0')
    current_dt = start_dt

    # Har bir 1 soatlik (yoki qolgan qism) bo'lak uchun narxni aniqlaymiz
    while current_dt < end_dt:
        next_dt = min(current_dt + timedelta(hours=1), end_dt)
        segment_hours = Decimal(str((next_dt - current_dt).total_seconds() / 3600))
        slot_time = current_dt.time()

        applied_price = stadium.default_price_per_hour

        # Avval dam olish kuniga mos qoidani, keyin umumiy qoidani tekshiramiz
        for rule in rules:
            if rule.is_weekend_only and not is_weekend:
                continue
            if rule.start_time <= slot_time < rule.end_time:
                applied_price = rule.price_per_hour
                if rule.is_weekend_only:
                    break

        total_price += applied_price * segment_hours
        current_dt = next_dt

    return duration_hours, total_price.quantize(Decimal('1'))