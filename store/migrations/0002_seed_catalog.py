from django.db import migrations


CATEGORIES = [
    ("Home & Living", "home-living", "Thoughtful touches for your favourite spaces."),
    ("Jewellery", "jewellery", "Little details that make a look your own."),
    ("Beauty & Care", "beauty-care", "Everyday rituals, made a little lovelier."),
    ("Bags & Accessories", "bags-accessories", "Useful companions with a bit of personality."),
    ("Stationery", "stationery", "Fresh pages for all the things you dream up."),
]

PRODUCTS = [
    ("home-living", "Terracotta Table Vase", "A hand-finished little vase for fresh stems or a quiet shelf.", "849.00", 14, "🏺"),
    ("home-living", "Sunrise Cushion Cover", "Soft cotton with a warm woven pattern to brighten a sofa.", "699.00", 20, "🧶"),
    ("home-living", "Everyday Ceramic Mug", "A gently curved ceramic mug for slow mornings and strong chai.", "449.00", 32, "☕"),
    ("jewellery", "Daisy Stud Earrings", "Lightweight floral studs with a golden finish for everyday wear.", "599.00", 18, "🌼"),
    ("jewellery", "Golden Hour Bracelet", "A delicate adjustable bracelet with a softly polished charm.", "749.00", 12, "✨"),
    ("jewellery", "Pearl Drop Necklace", "A simple pearl-inspired pendant on a fine, easy-to-layer chain.", "999.00", 9, "📿"),
    ("beauty-care", "Rose & Oat Hand Cream", "A nourishing pocket-sized hand cream with a gentle rose scent.", "299.00", 25, "🌹"),
    ("beauty-care", "Neem Wood Hair Comb", "A smooth, durable comb made from naturally finished neem wood.", "349.00", 16, "🌿"),
    ("bags-accessories", "Weekend Canvas Tote", "A roomy, sturdy cotton canvas tote for errands and little adventures.", "799.00", 21, "👜"),
    ("bags-accessories", "Colour Pop Pouch", "A lined zip pouch to keep daily essentials neatly together.", "399.00", 19, "👝"),
    ("stationery", "Little Things Journal", "A lay-flat, 160-page journal for lists, plans, sketches, and ideas.", "499.00", 30, "📔"),
    ("stationery", "Garden Notes Set", "A cheerful set of illustrated notecards for notes worth sending.", "279.00", 24, "✉️"),
]


def seed_catalog(apps, schema_editor):
    Category = apps.get_model("store", "Category")
    Product = apps.get_model("store", "Product")
    for name, slug, description in CATEGORIES:
        Category.objects.using(schema_editor.connection.alias).get_or_create(
            slug=slug,
            defaults={"name": name, "description": description},
        )
    categories = {
        category.slug: category
        for category in Category.objects.using(schema_editor.connection.alias).filter(
            slug__in=[item[1] for item in CATEGORIES]
        )
    }
    for category_slug, name, description, price, stock, emoji in PRODUCTS:
        Product.objects.using(schema_editor.connection.alias).get_or_create(
            slug=name.lower().replace(" ", "-").replace("&", "and"),
            defaults={
                "category_id": categories[category_slug].pk,
                "name": name,
                "description": description,
                "price": price,
                "stock": stock,
                "emoji": emoji,
                "is_active": True,
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_catalog, migrations.RunPython.noop),
    ]

