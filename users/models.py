from datetime import datetime
from datetime import timedelta
from django.db import models
from django.contrib.auth.models import AbstractUser
from products.models import Product
from django.conf import settings


class CustomUser(AbstractUser):
    address=models.CharField(max_length=50,null=True,blank=True)
    phone=models.CharField(max_length=13,null=True,blank=True)
    email=models.EmailField(unique=True)
    image=models.ImageField(upload_to='user_images/', null=True,blank=True)
    age=models.IntegerField(null=True,blank=True)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)


    def __str__(self):
        return self.username



class EmailCode(models.Model):
    user=models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name='email_codes')
    code=models.CharField(max_length=6)
    created_at=models.DateTimeField(auto_now_add=True)
    is_activated=models.BooleanField(default=False)
    expires_at=models.DateTimeField(null=True,blank=False)

    def is_expired(self, *args,**kwargs):
        self.expires_at=datetime.now()+timedelta(minutes=2)
        super(EmailCode,self).save(*args,**kwargs)


class Wishlist(models.Model):
    user=models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name='wishlist')
    product=models.ForeignKey(Product,on_delete=models.CASCADE,related_name='wishlists')

class Cart(models.Model):
    user=models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name='cart')
    product=models.ForeignKey(Product,on_delete=models.CASCADE,related_name='cart_items')
    quantity=models.IntegerField(default=1)
    total_price=models.DecimalField(max_digits=10,decimal_places=2)

    def save(self, *args, **kwargs):
        percent = self.product.percent or 0
        quantity = int(self.quantity)
        if percent > 0:
            self.total_price = self.product.discount_price * quantity
        else:
            self.total_price = self.product.price * quantity

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.title} - {self.quantity} dona"



class Order(models.Model):
    user=models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name='orders')
    created_at=models.DateTimeField(auto_now_add=True)


class OrderItem(models.Model):
    product=models.ForeignKey(Product,on_delete=models.CASCADE,related_name='orders')
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='order_items')
    quantity=models.IntegerField(default=1)
    price=models.DecimalField(max_digits=10,decimal_places=2)

    def __str__(self):
        return f'{self.order.user.username} -> {self.product.title}'


from django.db import models


class Coupon(models.Model):
    code = models.CharField(max_length=50, unique=True)
    discount_percent = models.PositiveIntegerField(help_text="Chegirma foizi (0-100)")
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.code



class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return f"{self.user.username} profili"