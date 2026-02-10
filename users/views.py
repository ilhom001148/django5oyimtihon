from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect,get_object_or_404
from django.views import View
from django.contrib.auth import authenticate, login, logout
from django.core.mail import send_mail
from django.conf import settings
from .utils import generate_code
from .models import CustomUser, EmailCode,Wishlist,Cart, Order, OrderItem,Profile,Coupon, Product
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin
from decimal import Decimal
from django.contrib import messages
from django.views.generic import ListView, DeleteView
from django.urls import reverse_lazy
from django.db import transaction
from products.models import Category
from .forms import UserUpdateForm




class RegisterView(View):
    def get(self, request):
        return render(request, 'auth/register.html')

    def post(self, request):
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')



        if CustomUser.objects.filter(email=email).exists():
            return render(request, 'auth/register.html', {
                'error': 'Bu email allaqachon ishlatilgan'
            })

        if password != confirm_password:
            return render(request, 'auth/register.html', {
                'error': 'Parollar mos emas'
            })

        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_active=False
        )

        code = generate_code()

        send_mail(
            "Tasdiqlash kodi",
            f"Sizning tasdiqlash kodingiz: {code}",
            settings.EMAIL_HOST_USER,
            [email],
            fail_silently=False,
        )

        EmailCode.objects.create(user=user, code=code)

        request.session['user_id'] = user.id

        return redirect('verify_email')




class LoginView(View):
    def get(self, request):
        return render(request, 'auth/login.html')

    def post(self, request):
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is None:
            return render(request, 'auth/login.html', {
                'error': 'Username yoki parol noto‘g‘ri'
            })

        if not user.is_active:
            return render(request, 'auth/login.html', {
                'error': 'Email tasdiqlanmagan'
            })

        login(request, user)
        return redirect('home')


def logout_(request):
    logout(request)
    return redirect('login')



class Verify_EmailView(View):
    def get(self, request):
        return render(request, 'auth/verify_email.html')

    def post(self, request):
        code = request.POST.get('code')
        user_id = request.session.get('user_id')

        if not user_id:
            return redirect('register')

        otp = EmailCode.objects.filter(
            user_id=user_id,
            code=code,
            is_activated=False
        ).last()


        if not otp:
            return render(request, 'auth/verify_email.html', {
                'error': 'Kod noto‘g‘ri yoki eskirgan'
            })


        if otp.is_expired():
            return render(request, 'auth/verify_email.html', {
                'error': 'Kodning muddati tugagan. Yangi kod so‘rang.'
            })


        otp.is_activated = True
        otp.save()

        user = otp.user
        user.is_active = True
        user.save()

        return redirect('login')





class ResendCodeView(View):
    def get(self, request):
        user_id = request.session.get('user_id')

        if not user_id:
            return redirect('register')

        user = CustomUser.objects.get(id=user_id)

        EmailCode.objects.filter(user=user,is_activated=False).delete()


        EmailCode.objects.filter(user=user, is_activated=False).delete()

        code = generate_code()

        send_mail(
            "Yangi tasdiqlash kodi",
            f"Yangi kodingiz: {code}",
            settings.EMAIL_HOST_USER,
            [user.email],
            fail_silently=False,
        )

        EmailCode.objects.create(user=user, code=code)

        return render(request, 'auth/verify_email.html', {
            'success': 'Yangi kod emailingizga yuborildi'
        })





class HomeView(View):
    def get(self, request):

        return render(request, 'index.html', self.get_context(request))

    def post(self, request):
        context = self.get_context(request)

        if 'apply_promo' in request.POST:
            code = request.POST.get('promo_code')
            try:
                coupon = Coupon.objects.get(code__iexact=code, active=True)
                discount = coupon.discount_percent
                total = context['total_price']
                savings = (total * discount) / 100
                context['total_price'] = total - savings
                context['discount'] = discount
                context['savings'] = savings
            except Coupon.DoesNotExist:
                context['message'] = "Promo-kod xato yoki muddati o'tgan!"

        elif 'confirm_payment' in request.POST:
            pass

        return render(request, 'index.html', context)

    def get_context(self, request):
        return {
            'user': request.user,
            'high_discount_product': Product.objects.order_by('-percent').first(),
            'categories': Category.objects.all(),
            'total_price': 100,
        }



@login_required
def add_to_cart(request, product_id):
    product = Product.objects.get(id=product_id)

    quantity = request.POST.get('quantity') or request.GET.get('quantity') or 1

    try:
        quantity = int(quantity)
    except (ValueError, TypeError):
        quantity = 1

    cart_item = Cart.objects.filter(user=request.user, product=product).first()

    if cart_item:
        cart_item.quantity += quantity
        cart_item.save()
    else:
        Cart.objects.create(
            user=request.user,
            product=product,
            quantity=quantity
        )

    return redirect('cart_detail')




class CheckoutView(View):
    template_name = 'checkout.html'

    def get(self, request):
        cart_items = Cart.objects.filter(user=request.user)

        if not cart_items:
            messages.warning(request, "Savat bo'sh, buyurtma berish uchun mahsulot qo'shing.")
            return redirect('home')

        total_price = sum(item.total_price for item in cart_items)

        context = {
            'cart_items': cart_items,
            'total_price': total_price
        }
        return render(request, self.template_name, context)

    def post(self, request):
        cart_items = Cart.objects.filter(user=request.user)
        total_price = sum(item.total_price for item in cart_items)

        if request.user.balance < total_price:
            messages.error(request, f"Mablag' yetarli emas Sizga yana ${total_price - request.user.balance} kerak.")
            return redirect('home')

        try:
            with transaction.atomic():

                order = Order.objects.create(user=request.user)


                for item in cart_items:
                    OrderItem.objects.create(
                        product=item.product,
                        order=order,
                        quantity=item.quantity,
                        price=item.product.price
                    )

                request.user.balance -= total_price
                request.user.save()


                cart_items.delete()

            messages.success(request, "Buyurtma muvaffaqiyatli yakunlandi!")
            return redirect('home')

        except Exception as e:
            messages.error(request, "Xatolik yuz berdi. Qaytadan urinib ko'ring.")
            return redirect('home')



class WishlistView(LoginRequiredMixin, ListView):
    model = Wishlist
    template_name = 'wishlist.html'
    context_object_name = 'wishlist_items'

    def get_queryset(self):
        return Wishlist.objects.filter(user=self.request.user)



class ToggleWishlistView(LoginRequiredMixin, View):
    def get(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)
        wishlist_item, created = Wishlist.objects.get_or_create(
            user=request.user,
            product=product
        )

        if not created:
            wishlist_item.delete()

        return redirect('wishlist_view')


class ToggleWishlistView(LoginRequiredMixin, View):
    def post(self, request, product_id):

        product = get_object_or_404(Product, id=product_id)


        wishlist_item, created = Wishlist.objects.get_or_create(
            user=request.user,
            product=product
        )

        if not created:
            wishlist_item.delete()


        return redirect('wishlist_view')



@login_required
def cart_detail(request):
    cart_items = Cart.objects.filter(user=request.user)
    total_sum = sum(item.total_price for item in cart_items)

    context = {
        'cart_items': cart_items,
        'total_sum': total_sum,
    }
    return render(request, 'cart_detail.html', context)



@login_required
def remove_from_cart(request,item_id):
    cart_item = get_object_or_404(Cart, id=item_id, user=request.user)
    cart_item.delete()
    return redirect('cart_detail')


class AddBalanceView(View):
    def post(self, request):
        amount = request.POST.get('amount')

        clean_amount = Decimal(amount)

        if clean_amount > 0:
            user = request.user
            user.balance += clean_amount
            user.save()

        return redirect('home')


@login_required
def profile_view(request):
    return render(request, 'profile.html')



@login_required
def edit_profile(request):
    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, instance=profile)

        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            return redirect('profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=profile)

    return render(request, 'edit_profile.html', {
        'u_form': u_form,
        'p_form': p_form
    })



@login_required
def profile_update(request):
    if request.method == 'POST':
        form = UserUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = UserUpdateForm(instance=request.user)

    return render(request, 'update_profile.html', {'form': form})