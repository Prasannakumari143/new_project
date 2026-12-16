from django.urls import path

from . import views

app_name = "store"

# These paths are mounted at the site root in config/urls.py.
# Examples: /, /cart/, /checkout/, /orders/, /accounts/, /wishlist/.
urlpatterns = [
    path("", views.home, name="home"),
    path("cart/", views.cart_view, name="cart"),
    path("cart/add/<int:product_id>/", views.cart_add, name="cart_add"),
    path("cart/update/<int:product_id>/", views.cart_update, name="cart_update"),
    path("cart/remove/<int:product_id>/", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("wishlist/", views.wishlist, name="wishlist"),
    path("wishlist/toggle/<int:product_id>/", views.wishlist_toggle, name="wishlist_toggle"),
    path("orders/", views.orders, name="orders"),
    path("orders/<int:order_id>/cancel/", views.order_cancel, name="order_cancel"),
    path("orders/<int:order_id>/<str:request_type>/", views.order_request, name="order_request"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/login/", views.login_view, name="login"),
    path("accounts/logout/", views.logout_view, name="logout"),
    path("accounts/", views.account, name="account"),
    path("accounts/delete/", views.account_delete, name="account_delete"),
    path("accounts/addresses/add/", views.address_add, name="address_add"),
    path("accounts/addresses/<int:address_id>/edit/", views.address_edit, name="address_edit"),
    path("accounts/addresses/<int:address_id>/delete/", views.address_delete, name="address_delete"),
]
