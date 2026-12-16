from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from django.db.models import F, Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import AddressForm, CheckoutForm, DeleteAccountForm, ProfileForm
from .models import Address, Category, Order, OrderItem, Product, WishlistItem


def home(request: HttpRequest) -> HttpResponse:
    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    products = Product.objects.filter(is_active=True, stock__gt=0).select_related("category")
    selected_category = None

    if category_slug:
        selected_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=selected_category)
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    wishlist_ids = set()
    if request.user.is_authenticated:
        wishlist_ids = set(
            WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True)
        )

    return render(
        request,
        "store/home.html",
        {
            "products": products,
            "categories": Category.objects.all(),
            "query": query,
            "selected_category": selected_category,
            "wishlist_ids": wishlist_ids,
        },
    )


def cart_items_for(request: HttpRequest) -> tuple[list[dict], Decimal]:
    cart = request.session.get("cart", {})
    if not isinstance(cart, dict):
        request.session["cart"] = {}
        return [], Decimal("0.00")

    valid_cart = {}
    for product_id, quantity in cart.items():
        try:
            parsed_id = int(product_id)
            parsed_quantity = int(quantity)
        except (TypeError, ValueError):
            continue
        if parsed_id > 0 and parsed_quantity > 0:
            valid_cart[str(parsed_id)] = parsed_quantity

    products = Product.objects.filter(
        pk__in=[int(product_id) for product_id in valid_cart],
        is_active=True,
    )
    product_map = {str(product.pk): product for product in products}
    lines = []
    total = Decimal("0.00")
    cleaned_cart = {}
    for product_id, quantity in valid_cart.items():
        product = product_map.get(product_id)
        if product is None:
            continue
        line_total = product.price * quantity
        total += line_total
        cleaned_cart[product_id] = quantity
        lines.append(
            {
                "product": product,
                "quantity": quantity,
                "line_total": line_total,
            }
        )
    if cleaned_cart != cart:
        request.session["cart"] = cleaned_cart
    return lines, total


def cart_view(request: HttpRequest) -> HttpResponse:
    lines, total = cart_items_for(request)
    return render(request, "store/cart.html", {"lines": lines, "total": total})


def safe_next_redirect(request: HttpRequest, fallback: str = "store:home") -> HttpResponse:
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect(fallback)


@require_POST
def cart_add(request: HttpRequest, product_id: int) -> HttpResponse:
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    try:
        quantity = int(request.POST.get("quantity", "1"))
    except (TypeError, ValueError):
        messages.error(request, "Enter a valid quantity.")
        return safe_next_redirect(request)
    if quantity < 1:
        messages.error(request, "Quantity must be at least one.")
        return safe_next_redirect(request)

    cart = request.session.get("cart", {})
    if not isinstance(cart, dict):
        cart = {}
    current_quantity = cart.get(str(product.pk), 0)
    if not isinstance(current_quantity, int):
        current_quantity = 0
    new_quantity = current_quantity + quantity
    if product.stock < new_quantity:
        messages.error(request, f"Only {product.stock} of {product.name} are currently available.")
    else:
        cart[str(product.pk)] = new_quantity
        request.session["cart"] = cart
        messages.success(request, f"{product.name} added to your bag.")
    return safe_next_redirect(request)


@require_POST
def cart_update(request: HttpRequest, product_id: int) -> HttpResponse:
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    try:
        quantity = int(request.POST.get("quantity", ""))
    except (TypeError, ValueError):
        messages.error(request, "Enter a valid quantity.")
        return redirect("store:cart")
    if quantity < 1 or quantity > product.stock:
        messages.error(request, f"Choose a quantity between 1 and {product.stock}.")
        return redirect("store:cart")
    cart = request.session.get("cart", {})
    if not isinstance(cart, dict) or str(product.pk) not in cart:
        messages.error(request, "That item is no longer in your bag.")
    else:
        cart[str(product.pk)] = quantity
        request.session["cart"] = cart
        messages.success(request, "Your bag has been updated.")
    return redirect("store:cart")


@require_POST
def cart_remove(request: HttpRequest, product_id: int) -> HttpResponse:
    cart = request.session.get("cart", {})
    if isinstance(cart, dict) and cart.pop(str(product_id), None) is not None:
        request.session["cart"] = cart
        messages.success(request, "Item removed from your bag.")
    return redirect("store:cart")


@login_required
def checkout(request: HttpRequest) -> HttpResponse:
    lines, total = cart_items_for(request)
    if not lines:
        messages.info(request, "Your bag is empty. Add something lovely before checkout.")
        return redirect("store:home")

    if request.method == "POST":
        form = CheckoutForm(request.POST, user=request.user)
        if form.is_valid():
            address = form.cleaned_data["address"]
            with transaction.atomic():
                locked_products = {
                    str(product.pk): product
                    for product in Product.objects.select_for_update().filter(
                        pk__in=[line["product"].pk for line in lines],
                        is_active=True,
                    )
                }
                unavailable = [
                    line["product"].name
                    for line in lines
                    if str(line["product"].pk) not in locked_products
                    or locked_products[str(line["product"].pk)].stock < line["quantity"]
                ]
                if unavailable:
                    messages.error(
                        request,
                        "Stock changed while you were checking out. Please review: "
                        + ", ".join(unavailable),
                    )
                    return redirect("store:cart")

                current_total = sum(
                    (
                        locked_products[str(line["product"].pk)].price * line["quantity"]
                        for line in lines
                    ),
                    Decimal("0.00"),
                )
                order = Order.objects.create(
                    user=request.user,
                    total=current_total,
                    shipping_address=address.formatted_address(),
                )
                for line in lines:
                    product = locked_products[str(line["product"].pk)]
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        unit_price=product.price,
                        quantity=line["quantity"],
                    )
                    Product.objects.filter(pk=product.pk).update(stock=F("stock") - line["quantity"])
            request.session["cart"] = {}
            messages.success(request, f"Order #{order.pk} is confirmed. Payment is cash on delivery.")
            return redirect("store:orders")
    else:
        form = CheckoutForm(user=request.user)

    if not Address.objects.filter(user=request.user).exists():
        messages.info(request, "Add a delivery address to continue.")
        return redirect("store:address_add")
    return render(request, "store/checkout.html", {"form": form, "lines": lines, "total": total})


@login_required
@require_POST
def wishlist_toggle(request: HttpRequest, product_id: int) -> HttpResponse:
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    item, created = WishlistItem.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.delete()
        messages.success(request, f"{product.name} removed from your wishlist.")
    else:
        messages.success(request, f"{product.name} saved to your wishlist.")
    return safe_next_redirect(request, "store:wishlist")


@login_required
def wishlist(request: HttpRequest) -> HttpResponse:
    items = WishlistItem.objects.filter(user=request.user).select_related("product", "product__category")
    return render(request, "store/wishlist.html", {"items": items})


@login_required
def orders(request: HttpRequest) -> HttpResponse:
    user_orders = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "store/orders.html", {"orders": user_orders})


@login_required
@require_POST
def order_request(request: HttpRequest, order_id: int, request_type: str) -> HttpResponse:
    if request_type not in {Order.RequestType.RETURN, Order.RequestType.EXCHANGE}:
        messages.error(request, "Choose a valid order option.")
        return redirect("store:orders")

    order = get_object_or_404(Order, pk=order_id, user=request.user)
    if order.status != Order.Status.DELIVERED:
        messages.error(request, "Returns and exchanges are available after delivery.")
    elif order.request_type:
        messages.error(request, "A return or exchange request has already been submitted for this order.")
    else:
        order.request_type = request_type
        order.request_note = request.POST.get("note", "").strip()[:240]
        order.request_at = timezone.now()
        order.save(update_fields=["request_type", "request_note", "request_at"])
        messages.success(request, f"{order.get_request_type_display()} for order #{order.pk}.")
    return redirect("store:orders")


@login_required
@require_POST
def order_cancel(request: HttpRequest, order_id: int) -> HttpResponse:
    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update().prefetch_related("items"),
            pk=order_id,
            user=request.user,
        )
        if order.status != Order.Status.PLACED:
            messages.error(request, "Only orders that have not shipped can be cancelled.")
        else:
            for item in order.items.all():
                if item.product_id:
                    Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)
            order.status = Order.Status.CANCELLED
            order.save(update_fields=["status"])
            messages.success(request, f"Order #{order.pk} has been cancelled.")
    return redirect("store:orders")


def register(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("store:home")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your account is ready. Happy browsing!")
        return redirect("store:home")
    return render(request, "store/register.html", {"form": form})


def login_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("store:home")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )
        if user is not None:
            login(request, user)
            next_url = request.POST.get("next", "")
            if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("store:orders")
    return render(
        request,
        "store/login.html",
        {"form": form, "next": request.GET.get("next", request.POST.get("next", ""))},
    )


@login_required
@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    logout(request)
    return redirect("store:home")


@login_required
def account(request: HttpRequest) -> HttpResponse:
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your account details have been updated.")
        return redirect("store:account")
    addresses = Address.objects.filter(user=request.user)
    return render(request, "store/account.html", {"form": form, "addresses": addresses})


@login_required
def address_add(request: HttpRequest) -> HttpResponse:
    form = AddressForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        address = form.save(commit=False)
        address.user = request.user
        address.save()
        messages.success(request, "Delivery address added.")
        return redirect("store:account")
    return render(request, "store/address_form.html", {"form": form, "page_title": "Add an address"})


@login_required
def address_edit(request: HttpRequest, address_id: int) -> HttpResponse:
    address = get_object_or_404(Address, pk=address_id, user=request.user)
    form = AddressForm(request.POST or None, instance=address)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Delivery address updated.")
        return redirect("store:account")
    return render(
        request,
        "store/address_form.html",
        {"form": form, "page_title": "Edit address", "address": address},
    )


@login_required
@require_POST
def address_delete(request: HttpRequest, address_id: int) -> HttpResponse:
    address = get_object_or_404(Address, pk=address_id, user=request.user)
    address.delete()
    messages.success(request, "Delivery address removed.")
    return redirect("store:account")


@login_required
def account_delete(request: HttpRequest) -> HttpResponse:
    form = DeleteAccountForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, "Your account and personal shop data have been removed.")
        return redirect("store:home")
    return render(request, "store/account_delete.html", {"form": form})
