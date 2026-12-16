from django.db import migrations, models


CATEGORIES = {
    "home-living": ("Home & Kitchen", "home-and-kitchen", "Useful essentials for cooking, dining, and daily routines."),
    "jewellery": ("Personal Care", "personal-care", "Simple, thoughtful essentials for your everyday routine."),
    "beauty-care": ("Bags & On-the-go", "bags-on-the-go", "Practical companions for errands, commutes, and day trips."),
    "bags-accessories": ("Work & Study", "work-and-study", "Handy tools for notes, plans, and the workday."),
    "stationery": ("Home Organization", "home-organization", "Small essentials that help keep home life in order."),
}

PRODUCTS = {
    "terracotta-table-vase": (
        "stainless-steel-water-bottle",
        "Stainless Steel Water Bottle",
        "A sturdy, reusable bottle for your desk, commute, and daily errands.",
        "749.00",
        "home-and-kitchen",
        "store/images/water-bottle.jpg",
    ),
    "sunrise-cushion-cover": (
        "cotton-kitchen-towels",
        "Cotton Kitchen Towel Set",
        "Soft, absorbent everyday towels for drying dishes and keeping the kitchen tidy.",
        "399.00",
        "home-and-kitchen",
        "store/images/home-lifestyle.jpg",
    ),
    "everyday-ceramic-mug": (
        "ceramic-chai-mug",
        "Ceramic Chai Mug",
        "A comfortable everyday mug for chai, coffee, and slow mornings.",
        "399.00",
        "home-and-kitchen",
        "store/images/chai-mug.jpg",
    ),
    "daisy-stud-earrings": (
        "bamboo-toothbrush-set",
        "Bamboo Toothbrush Set",
        "A practical set of soft-bristle toothbrushes with smooth bamboo handles.",
        "249.00",
        "personal-care",
        "store/images/personal-care.jpg",
    ),
    "golden-hour-bracelet": (
        "everyday-hand-cream",
        "Everyday Hand Cream",
        "A nourishing, travel-friendly cream to keep hands feeling comfortable.",
        "299.00",
        "personal-care",
        "store/images/personal-care.jpg",
    ),
    "pearl-drop-necklace": (
        "gentle-face-cleanser",
        "Gentle Daily Cleanser",
        "A mild daily cleanser for a simple, comfortable skincare routine.",
        "349.00",
        "personal-care",
        "store/images/personal-care.jpg",
    ),
    "rose-and-oat-hand-cream": (
        "reusable-cotton-tote",
        "Reusable Cotton Tote",
        "A strong, roomy cotton tote for groceries, books, and everyday errands.",
        "499.00",
        "bags-on-the-go",
        "store/images/cotton-tote.jpg",
    ),
    "neem-wood-hair-comb": (
        "insulated-lunch-bag",
        "Insulated Lunch Bag",
        "A reusable carry bag to keep your lunch and snacks together on the go.",
        "649.00",
        "bags-on-the-go",
        "store/images/cotton-tote.jpg",
    ),
    "weekend-canvas-tote": (
        "weekly-planner-notebook",
        "Weekly Planner Notebook",
        "A handy undated planner for appointments, shopping lists, and weekly plans.",
        "449.00",
        "work-and-study",
        "store/images/weekly-planner.jpg",
    ),
    "colour-pop-pouch": (
        "daily-notebook",
        "Everyday Notebook",
        "A simple lined notebook for reminders, notes, and ideas on the go.",
        "299.00",
        "work-and-study",
        "store/images/weekly-planner.jpg",
    ),
    "little-things-journal": (
        "glass-food-storage-set",
        "Glass Food Storage Set",
        "Reusable containers for storing prepared meals, snacks, and leftovers.",
        "699.00",
        "home-organization",
        "store/images/lunch-food.jpg",
    ),
    "garden-notes-set": (
        "reusable-food-wraps",
        "Reusable Food Wraps",
        "Washable wraps for packing sandwiches, fruit, and everyday snacks.",
        "349.00",
        "home-organization",
        "store/images/lunch-food.jpg",
    ),
}


def update_catalog(apps, schema_editor):
    Category = apps.get_model("store", "Category")
    Product = apps.get_model("store", "Product")
    database = schema_editor.connection.alias

    for old_slug, (name, slug, description) in CATEGORIES.items():
        Category.objects.using(database).filter(slug=old_slug).update(
            name=name,
            slug=slug,
            description=description,
        )

    categories = {
        category.slug: category.pk
        for category in Category.objects.using(database).filter(
            slug__in=[values[1] for values in CATEGORIES.values()]
        )
    }

    for old_slug, details in PRODUCTS.items():
        slug, name, description, price, category_slug, image_path = details
        Product.objects.using(database).filter(slug=old_slug).update(
            slug=slug,
            name=name,
            description=description,
            price=price,
            category_id=categories[category_slug],
            image_path=image_path,
        )


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0002_seed_catalog"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="image_path",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.RemoveField(
            model_name="product",
            name="emoji",
        ),
        migrations.RunPython(update_catalog, migrations.RunPython.noop),
    ]

