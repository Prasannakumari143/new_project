from .models import WishlistItem


def shop_context(request):
    cart = request.session.get("cart", {})
    cart_count = sum(
        quantity for quantity in cart.values()
        if isinstance(quantity, int) and quantity > 0
    )
    wishlist_count = (
        WishlistItem.objects.filter(user=request.user).count()
        if request.user.is_authenticated
        else 0
    )
    return {"cart_count": cart_count, "wishlist_count": wishlist_count}

