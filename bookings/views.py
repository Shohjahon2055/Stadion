from datetime import datetime
from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Booking
from .serializers import BookingSerializer


def auto_complete_expired_bookings():
    now = timezone.localtime()
    today = now.date()
    tz = timezone.get_current_timezone()

    candidates = Booking.objects.filter(
        status__in=['pending', 'confirmed'],
        date__lte=today,
    )
    for b in candidates:
        end_dt = timezone.make_aware(datetime.combine(b.date, b.end_time), tz)
        if b.end_time <= b.start_time:
            end_dt += timezone.timedelta(days=1)
        if end_dt <= now:
            b.status = 'completed'
            b.save(update_fields=['status', 'updated_at'])


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.select_related('stadium', 'user').all()
    serializer_class = BookingSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [permissions.AllowAny()]
        if self.action == 'create':
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        auto_complete_expired_bookings()

        qs = super().get_queryset()
        user = self.request.user
        my_only = self.request.query_params.get('my') == 'true'
        stadium_id = self.request.query_params.get('stadium')
        date_str = self.request.query_params.get('date')
        status_filter = self.request.query_params.get('status')

        if my_only:
            if not user or not user.is_authenticated:
                return qs.none()
            qs = qs.filter(user=user)
        elif self.action == 'list' and not (user and user.is_staff):
            # Umumiy ro'yxatda (masalan band vaqtlarni ko'rishda) bekor qilingan bronlarni ko'rsatmaymiz
            qs = qs.exclude(status='cancelled')

        if stadium_id:
            qs = qs.filter(stadium_id=stadium_id)
        if date_str:
            qs = qs.filter(date=date_str)
        if status_filter:
            qs = qs.filter(status=status_filter)

        return qs

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """POST /api/bookings/{id}/confirm/"""
        booking = self.get_object()
        if not request.user.is_staff and booking.user != request.user:
            return Response({"detail": "Ruxsat yo'q."}, status=status.HTTP_403_FORBIDDEN)
        booking.status = 'confirmed'
        booking.save(update_fields=['status', 'updated_at'])
        return Response(BookingSerializer(booking).data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """POST /api/bookings/{id}/cancel/"""
        booking = self.get_object()
        if not request.user.is_staff and booking.user != request.user:
            return Response({"detail": "Ruxsat yo'q."}, status=status.HTTP_403_FORBIDDEN)
        reason = request.data.get('cancellation_reason', '')
        booking.status = 'cancelled'
        if reason:
            booking.cancellation_reason = reason
        booking.save(update_fields=['status', 'cancellation_reason', 'updated_at'])
        return Response(BookingSerializer(booking).data)