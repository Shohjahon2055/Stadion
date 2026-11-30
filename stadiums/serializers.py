from rest_framework import serializers
from .models import Stadium, StadiumImage, PriceRule, Review


class StadiumImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = StadiumImage
        fields = ['id', 'image', 'uploaded_at']


class PriceRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceRule
        fields = ['id', 'start_time', 'end_time', 'price_per_hour', 'is_weekend_only']


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['id', 'author_name', 'rating', 'comment', 'created_at']
        read_only_fields = ['created_at']


class StadiumSerializer(serializers.ModelSerializer):
    images = StadiumImageSerializer(many=True, read_only=True)
    price_rules = PriceRuleSerializer(many=True, read_only=True)
    reviews = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()

    class Meta:
        model = Stadium
        fields = [
            'id', 'name', 'slug', 'city', 'address', 'description',
            'latitude', 'longitude', 'default_price_per_hour',
            'open_time', 'close_time', 'surface_type', 'field_size',
            'has_shower', 'has_parking', 'has_lighting', 'has_tribune',
            'contact_phone', 'main_image', 'is_active',
            'images', 'price_rules', 'reviews', 'average_rating',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['slug', 'created_at', 'updated_at']

    def get_reviews(self, obj):
        approved = obj.reviews.filter(is_approved=True)
        return ReviewSerializer(approved, many=True).data

    def get_average_rating(self, obj):
        approved = obj.reviews.filter(is_approved=True)
        if not approved.exists():
            return None
        total = sum(r.rating for r in approved)
        return round(total / approved.count(), 1)