from datetime import datetime
from rest_framework import serializers
from .models import Booking
from .services import calculate_booking_pricing


class BookingSerializer(serializers.ModelSerializer):
    stadium_name = serializers.ReadOnlyField(source='stadium.name')
    remaining_amount = serializers.ReadOnlyField()

    class Meta:
        model = Booking
        fields = [
            'id', 'booking_code', 'stadium', 'stadium_name', 'user',
            'customer_name', 'customer_phone', 'telegram_username',
            'telegram_chat_id', 'notes', 'date', 'start_time', 'end_time',
            'duration_hours', 'total_price', 'paid_amount', 'remaining_amount',
            'payment_status', 'payment_method', 'status', 'source',
            'cancellation_reason', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'booking_code', 'user', 'duration_hours', 'total_price',
            'remaining_amount', 'created_at', 'updated_at'
        ]

    def validate(self, data):
        instance = self.instance

        stadium = data.get('stadium', instance.stadium if instance else None)
        date = data.get('date', instance.date if instance else None)
        start_time = data.get('start_time', instance.start_time if instance else None)
        end_time = data.get('end_time', instance.end_time if instance else None)
        status_val = data.get('status', instance.status if instance else 'pending')

        if start_time >= end_time:
            raise serializers.ValidationError({
                "end_time": "Tugash vaqti boshlanish vaqtidan kech bo'lishi kerak."
            })

        if stadium:
            open_dt = datetime.combine(date, stadium.open_time)
            close_dt = datetime.combine(date, stadium.close_time)
            req_start_dt = datetime.combine(date, start_time)
            req_end_dt = datetime.combine(date, end_time)

            if close_dt <= open_dt:
                close_dt = close_dt.replace(day=close_dt.day + 1)
            if req_end_dt <= req_start_dt:
                req_end_dt = req_end_dt.replace(day=req_end_dt.day + 1)

            if req_start_dt < open_dt or req_end_dt > close_dt:
                raise serializers.ValidationError({
                    "start_time": (
                        f"Stadion ish vaqti {stadium.open_time.strftime('%H:%M')} dan "
                        f"{stadium.close_time.strftime('%H:%M')} gacha."
                    )
                })

        if status_val in ['pending', 'confirmed', 'completed']:
            overlapping = Booking.objects.filter(
                stadium=stadium,
                date=date,
                status__in=['pending', 'confirmed', 'completed'],
                start_time__lt=end_time,
                end_time__gt=start_time,
            )
            if instance:
                overlapping = overlapping.exclude(pk=instance.pk)

            if overlapping.exists():
                raise serializers.ValidationError(
                    "Kechirasiz, tanlangan sana va vaqt oralig'i allaqachon band qilingan."
                )

        return data

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            validated_data['user'] = request.user

        duration_hours, total_price = calculate_booking_pricing(
            stadium=validated_data['stadium'],
            target_date=validated_data['date'],
            start_time=validated_data['start_time'],
            end_time=validated_data['end_time'],
        )
        validated_data['duration_hours'] = duration_hours
        validated_data['total_price'] = total_price
        return super().create(validated_data)

    def update(self, instance, validated_data):
        stadium = validated_data.get('stadium', instance.stadium)
        date = validated_data.get('date', instance.date)
        start_time = validated_data.get('start_time', instance.start_time)
        end_time = validated_data.get('end_time', instance.end_time)

        if any(k in validated_data for k in ['stadium', 'date', 'start_time', 'end_time']):
            duration_hours, total_price = calculate_booking_pricing(
                stadium=stadium,
                target_date=date,
                start_time=start_time,
                end_time=end_time,
            )
            validated_data['duration_hours'] = duration_hours
            validated_data['total_price'] = total_price

        return super().update(instance, validated_data)