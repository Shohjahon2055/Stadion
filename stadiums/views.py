from datetime import datetime, timedelta
from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Stadium, Review
from .serializers import StadiumSerializer, ReviewSerializer
from bookings.services import calculate_booking_pricing
from bookings.models import Booking


class StadiumViewSet(viewsets.ModelViewSet):
    serializer_class = StadiumSerializer
    lookup_field = 'pk'

    def get_queryset(self):
        qs = Stadium.objects.prefetch_related('images', 'price_rules', 'reviews')
        if self.request.user and self.request.user.is_staff:
            return qs
        return qs.filter(is_active=True)

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'slots', 'add_review']:
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]

    @action(detail=True, methods=['get'])
    def slots(self, request, pk=None):
        """
        GET /api/stadiums/{id}/slots/?date=2026-11-29
        Tanlangan sana uchun soatlik slotlar va har birining narxini qaytaradi.
        """
        stadium = self.get_object()
        date_str = request.query_params.get('date')
        if not date_str:
            return Response({"error": "date parametri majburiy (YYYY-MM-DD)."}, status=400)

        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            return Response({"error": "Sana formati noto'g'ri. YYYY-MM-DD kiriting."}, status=400)

        active_bookings = Booking.objects.filter(
            stadium=stadium,
            date=target_date,
            status__in=['pending', 'confirmed', 'completed']
        )

        slots_list = []
        current_dt = datetime.combine(target_date, stadium.open_time)
        close_dt = datetime.combine(target_date, stadium.close_time)
        if close_dt <= current_dt:
            close_dt += timedelta(days=1)

        now_aware = timezone.localtime()

        while current_dt < close_dt:
            next_dt = min(current_dt + timedelta(hours=1), close_dt)
            slot_start = current_dt.time()
            slot_end = next_dt.time()

            _, slot_price = calculate_booking_pricing(
                stadium=stadium,
                target_date=target_date,
                start_time=slot_start,
                end_time=slot_end,
            )

            booking_status = None
            for b in active_bookings:
                if b.start_time < slot_end and b.end_time > slot_start:
                    booking_status = b.status
                    break

            slot_aware = timezone.make_aware(current_dt, timezone.get_current_timezone())
            is_past = slot_aware < now_aware

            if is_past:
                state = 'past'
            elif booking_status:
                state = booking_status  # 'pending', 'confirmed', 'completed'
            else:
                state = 'available'

            slots_list.append({
                "start_time": slot_start.strftime("%H:%M"),
                "end_time": slot_end.strftime("%H:%M"),
                "price": int(slot_price),
                "is_available": state == 'available',
                "is_past": is_past,
                "status": state,
            })
            current_dt = next_dt

        return Response(slots_list)

    @action(detail=True, methods=['post'], url_path='reviews')
    def add_review(self, request, pk=None):
        """POST /api/stadiums/{id}/reviews/"""
        stadium = self.get_object()
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(stadium=stadium)
        return Response(serializer.data, status=status.HTTP_201_CREATED)