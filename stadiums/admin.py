from django.contrib import admin
from .models import Stadium, StadiumImage, PriceRule, Review

admin.site.register(Stadium)
admin.site.register(StadiumImage)
admin.site.register(PriceRule)
admin.site.register(Review)