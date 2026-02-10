from django.urls import path
from . import views

urlpatterns=[
    path('', views.HomeView.as_view(), name='index'),
    path('register/',views.RegisterView.as_view(),name='register'),
    path('login/',views.LoginView.as_view(),name='login'),
    path('logout/',views.logout_,name='logout'),
    path('verify_email/', views.Verify_EmailView.as_view(), name='verify_email'),
    path('resend-code/', views.ResendCodeView.as_view(), name='resend_code'),
    path('wishlist/', views.WishlistView.as_view(), name='wishlist_view'),
    path('wishlist/toggle/<int:product_id>/', views.ToggleWishlistView.as_view(), name='toggle_wishlist'),
    path('add_to_cart/<int:product_id>/',views.add_to_cart,name='add_to_cart'),
    path('cart_detail/',views.cart_detail,name='cart_detail'),
    path(' remove_from_cart/<int:item_id>/',views.remove_from_cart,name=' remove_from_cart'),
    path('remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.CheckoutView.as_view(), name='checkout'),
    path('add-balance/', views.AddBalanceView.as_view(), name='add_balance'),
    path('profile/', views.profile_view, name='profile'),
    path('edit/', views.edit_profile, name='edit_profile'),
    path('profile/update/', views.profile_update, name='profile_update'),


]