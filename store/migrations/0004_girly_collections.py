from django.db import migrations


CATEGORIES = [
    ("Hair & Self-Care", "hair-and-self-care", "Pretty little rituals for your everyday reset."),
    ("Bags & Purses", "bags-and-purses", "Sweet, practical carry-alls for days out and daily errands."),
    ("Journals & Pretty Plans", "journals-and-pretty-plans", "Lovely paper goods for lists, plans, and big ideas."),
    ("Soft Home Decor", "soft-home-decor", "Cosy finishing touches for your favourite spaces."),
]

PRODUCTS = [
    (
        "silky-hair-repair-mask",
        "Silky Hair Repair Mask",
        "A weekly conditioning treatment to make wash-day feel like a little self-care ritual.",
        "599.00",
        "hair-and-self-care",
        "store/images/hair-care.jpg",
        15,
    ),
    (
        "everyday-hair-conditioner",
        "Everyday Softening Conditioner",
        "A gentle rinse-out conditioner for smooth, easy-to-manage everyday hair.",
        "449.00",
        "hair-and-self-care",
        "store/images/hair-care.jpg",
        20,
    ),
    (
        "blush-everyday-shoulder-bag",
        "Blush Everyday Shoulder Bag",
        "A roomy, easy-to-style shoulder bag for your phone, wallet, and daily essentials.",
        "1299.00",
        "bags-and-purses",
        "store/images/shoulder-bag.jpg",
        10,
    ),
    (
        "mini-day-out-purse",
        "Mini Day-Out Purse",
        "A compact purse with space for the little essentials you like to keep close.",
        "899.00",
        "bags-and-purses",
        "store/images/shoulder-bag.jpg",
        12,
    ),
    (
        "blush-weekly-planner",
        "Blush Weekly Planner",
        "An undated weekly planner for appointments, goals, meal plans, and to-dos.",
        "499.00",
        "journals-and-pretty-plans",
        "store/images/pretty-plans.jpg",
        24,
    ),
    (
        "pocket-notes-journal",
        "Pocket Notes Journal",
        "A portable lined journal for thoughts, reminders, lists, and little ideas.",
        "299.00",
        "journals-and-pretty-plans",
        "store/images/pretty-plans.jpg",
        30,
    ),
    (
        "cosy-living-room-cushion",
        "Cosy Living Room Cushion",
        "A soft accent cushion for making a reading chair or sofa feel extra welcoming.",
        "799.00",
        "soft-home-decor",
        "store/images/home-decor.jpg",
        16,
    ),
    (
        "everyday-bedroom-throw",
        "Everyday Bedroom Throw",
        "A lightweight throw for a cosy layer at the end of the bed or on a favourite chair.",
        "1099.00",
        "soft-home-decor",
        "store/images/home-decor.jpg",
        11,
    ),
]


def add_collections(apps, schema_editor):
    Category = apps.get_model("store", "Category")
    Product = apps.get_model("store", "Product")
    database = schema_editor.connection.alias

    categories = {}
    for name, slug, description in CATEGORIES:
        category, _ = Category.objects.using(database).get_or_create(
            slug=slug,
            defaults={"name": name, "description": description},
        )
        categories[slug] = category.pk

    for slug, name, description, price, category_slug, image_path, stock in PRODUCTS:
        Product.objects.using(database).get_or_create(
            slug=slug,
            defaults={
                "name": name,
                "description": description,
                "price": price,
                "category_id": categories[category_slug],
                "image_path": image_path,
                "stock": stock,
                "is_active": True,
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0003_elora_everyday_catalog"),
    ]

    operations = [
        migrations.RunPython(add_collections, migrations.RunPython.noop),
    ]

