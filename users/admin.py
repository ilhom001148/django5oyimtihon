from django.contrib import admin
from .models import *
admin.site.register([CustomUser,EmailCode,Wishlist,Cart,Order,OrderItem])

from django.contrib import admin
from .models import Coupon

@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_percent', 'active']
    list_filter = ['active']
    search_fields = ['code']
