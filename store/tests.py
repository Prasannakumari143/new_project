from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Address, Category, Order, OrderItem, Product, WishlistItem

User = get_user_model()


class StorefrontTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.get(slug="home-and-kitchen")
        cls.product = Product.objects.create(
            category=cls.category,
            name="Ceramic Mug",
            slug="ceramic-mug-test",
            description="A lovely mug for morning tea.",
            price=Decimal("449.00"),
            stock=8,
        )

    def test_search_finds_product_name(self):
        response = self.client.get(reverse("store:home"), {"q": "ceramic"})

        self.assertContains(response, "Ceramic Mug")
        self.assertNotContains(response, "No matches just yet")

    def test_search_finds_category(self):
        response = self.client.get(reverse("store:home"), {"q": "Home & Kitchen"})

        self.assertContains(response, "Ceramic Mug")

    def test_storefront_uses_elora_brand_and_product_photography(self):
        response = self.client.get(reverse("store:home"))

        self.assertContains(response, "Elora")
        self.assertContains(response, "Stainless Steel Water Bottle")
        self.assertContains(response, 'class="product-image"')
        self.assertContains(response, "store/images/water-bottle.jpg")
        self.assertNotContains(response, "product-emoji")

    def test_category_filter_shows_matching_products(self):
        response = self.client.get(
            reverse("store:home"),
            {"category": self.category.slug},
        )

        self.assertContains(response, "Ceramic Mug")
        self.assertEqual(response.context["selected_category"], self.category)

    def test_search_without_matches_shows_empty_state(self):
        response = self.client.get(reverse("store:home"), {"q": "not-a-real-item"})

        self.assertContains(response, "No matches just yet")
        self.assertContains(response, "Browse all products")

    def test_new_collections_link_to_available_products(self):
        response = self.client.get(reverse("store:home"))

        self.assertContains(response, "Hair &amp; Self-Care")
        self.assertContains(response, "Bags &amp; Purses")
        self.assertContains(response, "Journals &amp; Pretty Plans")
        self.assertContains(response, "Soft Home Decor")
        self.assertTrue(
            Product.objects.filter(category__slug="hair-and-self-care", is_active=True).exists()
        )
        self.assertTrue(
            Product.objects.filter(category__slug="bags-and-purses", is_active=True).exists()
        )

    def test_hair_and_self_care_collection_filters_products(self):
        response = self.client.get(
            reverse("store:home"),
            {"category": "hair-and-self-care"},
        )

        self.assertContains(response, "Silky Hair Repair Mask")
        self.assertContains(response, "Hair &amp; Self-Care")


class ShoppingFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="shopper", password="StrongPass123!")
        self.category = Category.objects.create(name="Accessories", slug="accessories-test")
        self.product = Product.objects.create(
            category=self.category,
            name="Canvas Tote",
            slug="canvas-tote-test",
            description="A useful everyday bag.",
            price=Decimal("799.00"),
            stock=5,
        )
        self.address = Address.objects.create(
            user=self.user,
            label="Home",
            full_name="A Shopper",
            phone="9876543210",
            street="12 Market Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
        )
        self.client.force_login(self.user)

    def test_add_update_and_remove_cart_item(self):
        add_url = reverse("store:cart_add", args=[self.product.pk])
        self.client.post(add_url)
        self.client.post(add_url, {"quantity": "2"})

        self.assertEqual(self.client.session["cart"][str(self.product.pk)], 3)

        self.client.post(reverse("store:cart_update", args=[self.product.pk]), {"quantity": "4"})
        self.assertEqual(self.client.session["cart"][str(self.product.pk)], 4)

        self.client.post(reverse("store:cart_remove", args=[self.product.pk]))
        self.assertNotIn(str(self.product.pk), self.client.session.get("cart", {}))

    def test_cart_rejects_quantity_above_inventory(self):
        response = self.client.post(
            reverse("store:cart_add", args=[self.product.pk]),
            {"quantity": "6"},
        )

        self.assertRedirects(response, reverse("store:home"))
        self.assertNotIn(str(self.product.pk), self.client.session.get("cart", {}))

    def test_checkout_creates_order_snapshots_address_and_decrements_stock(self):
        self.client.post(reverse("store:cart_add", args=[self.product.pk]), {"quantity": "2"})

        response = self.client.post(
            reverse("store:checkout"),
            {"address": self.address.pk},
        )

        order = Order.objects.get(user=self.user)
        self.assertRedirects(response, reverse("store:orders"))
        self.assertEqual(order.total, Decimal("1598.00"))
        self.assertIn("Pune", order.shipping_address)
        self.assertEqual(order.items.get().product_name, self.product.name)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(self.client.session["cart"], {})

    def test_checkout_requires_login(self):
        self.client.post(reverse("store:cart_add", args=[self.product.pk]))
        self.client.logout()

        response = self.client.get(reverse("store:checkout"))

        self.assertRedirects(
            response,
            f"{reverse('store:login')}?next={reverse('store:checkout')}",
        )

    def test_wishlist_toggle_saves_and_removes_item(self):
        toggle_url = reverse("store:wishlist_toggle", args=[self.product.pk])

        self.client.post(toggle_url)
        self.assertTrue(WishlistItem.objects.filter(user=self.user, product=self.product).exists())

        self.client.post(toggle_url)
        self.assertFalse(WishlistItem.objects.filter(user=self.user, product=self.product).exists())

    def test_return_request_is_available_for_delivered_order(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.Status.DELIVERED,
            total=self.product.price,
            shipping_address=self.address.formatted_address(),
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=1,
        )

        response = self.client.post(
            reverse("store:order_request", args=[order.pk, Order.RequestType.RETURN]),
            {"note": "The colour was different"},
        )

        order.refresh_from_db()
        self.assertRedirects(response, reverse("store:orders"))
        self.assertEqual(order.request_type, Order.RequestType.RETURN)
        self.assertEqual(order.request_note, "The colour was different")

    def test_account_details_can_be_edited(self):
        response = self.client.post(
            reverse("store:account"),
            {"username": "shopper-new", "email": "shopper@example.com"},
        )

        self.user.refresh_from_db()
        self.assertRedirects(response, reverse("store:account"))
        self.assertEqual(self.user.username, "shopper-new")
        self.assertEqual(self.user.email, "shopper@example.com")

    def test_address_cannot_be_edited_by_another_user(self):
        another_user = User.objects.create_user(username="someone-else", password="StrongPass123!")
        self.client.force_login(another_user)

        response = self.client.get(reverse("store:address_edit", args=[self.address.pk]))

        self.assertEqual(response.status_code, 404)

    def test_account_removal_requires_correct_password(self):
        response = self.client.post(
            reverse("store:account_delete"),
            {"password": "not-the-password"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
