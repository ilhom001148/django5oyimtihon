from .models import Cart

def cart_data(request):
    if request.user.is_authenticated:
        cart_items = Cart.objects.filter(user=request.user)
        total_quantity = sum(item.quantity for item in cart_items)

        total_sum = sum(item.total_price for item in cart_items)
        return {
            'header_cart_items': cart_items,
            'total_quantity': total_quantity,
            'total_sum': total_sum,
        }
    return {
        'header_cart_items': [],
        'total_quantity': 0,
        'total_sum': 0,
    }