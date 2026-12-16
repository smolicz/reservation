"""Categories (Rulings 221, 226, 228; §8.7, §8.8): the model and the examples."""
import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import translation

from signups import demo
from signups.models import Category, Session
from tests.factories import make_session

pytestmark = pytest.mark.django_db


def test_slug_from_name_and_clash_suffixes():
    assert Category.objects.create(name="Für Eltern").slug == "fur-eltern"
    assert Category.objects.create(name="Für-Eltern").slug == "fur-eltern-2"
    assert Category.objects.create(name="Fur Eltern!").slug == "fur-eltern-3"
    assert Category.objects.create(name="???").slug == "category"
    assert Category.objects.create(name="!!!").slug == "category-2"


def test_slug_is_cut_so_the_suffix_fits():
    # "㎒" spells out as "MHz": forty of them give a slug longer than the field.
    first = Category.objects.create(name="㎒" * 40)
    second = Category.objects.create(name="㎒" * 39 + "!")
    assert first.slug == ("mhz" * 17)[:50]
    assert second.slug == ("mhz" * 17)[:48] + "-2"


def test_slug_survives_rename():
    category = Category.objects.create(name="Babys")
    category.name = "Babys und Kleinkinder"
    category.save()
    category.refresh_from_db()
    assert category.slug == "babys" and category.name == "Babys und Kleinkinder"


def test_name_unique_ignoring_case():
    Category.objects.create(name="Toddlers")
    with translation.override("en"):
        with pytest.raises(ValidationError) as error:
            Category(name="TODDLERS").full_clean()
        assert error.value.message_dict == {"name": ["A category with this name already exists."]}
    with pytest.raises(IntegrityError), transaction.atomic():
        Category.objects.create(name="toddlers")
    assert Category.objects.count() == 1
    Category(name="Toddlers and babies").full_clean()  # a longer name is another name


def test_a_failed_save_leaves_no_slug_behind():
    Category.objects.create(name="Toddlers")
    clash = Category(name="toddlers")
    with pytest.raises(IntegrityError), transaction.atomic():
        clash.save()
    assert clash.slug == "" and clash.pk is None


def test_ordering_by_order_then_name():
    Category.objects.create(name="Basteln", order=1)
    Category.objects.create(name="Wald")
    Category.objects.create(name="Ausflüge", order=1)
    assert [c.name for c in Category.objects.all()] == ["Wald", "Ausflüge", "Basteln"]
    assert str(Category.objects.get(name="Wald")) == "Wald"


def test_names_in_english():
    with translation.override("en"):
        assert Category._meta.verbose_name == "category"
        assert Category._meta.verbose_name_plural == "categories"
        assert Session._meta.get_field("categories").verbose_name == "categories"


def test_deleting_a_category_keeps_sessions():
    session = make_session()
    category = Category.objects.create(name="Toddlers")
    session.categories.add(category)
    assert list(category.sessions.all()) == [session]
    category.delete()
    assert Session.objects.filter(pk=session.pk).exists()
    assert list(session.categories.all()) == []


# ---- The examples (§8.8) ----

def names_of(title):
    return [c.name for c in Session.objects.get(title=title).categories.all()]


def test_demo_categories_and_remove(settings):
    settings.LANGUAGE_CODE = "en"
    demo.create_examples()
    assert names_of("Parent-and-child gym") == ["Toddlers", "Whole family"]
    assert names_of("Forest afternoon with campfire") == ["Whole family"]
    assert names_of("Lantern crafting") == ["School children"]
    assert names_of("Playground meet-up") == [] and names_of("Children's flea market") == []
    # In the order the row shows them: by age, then the whole family.
    assert list(Category.objects.values_list("name", "is_example")) == [
        ("Toddlers", True), ("School children", True), ("Whole family", True),
    ]
    assert demo.remove_all_examples() == (5, True)  # the return value is unchanged
    assert Category.objects.count() == 0


def test_remove_examples_keeps_a_category_not_marked(settings):
    settings.LANGUAGE_CODE = "en"
    own = Category.objects.create(name="toddlers", order=7)  # the club's own, any spelling
    demo.create_examples()
    assert names_of("Parent-and-child gym") == ["Whole family", "toddlers"]
    own.refresh_from_db()
    assert not own.is_example and own.order == 7 and own.name == "toddlers"
    assert Category.objects.filter(is_example=True).count() == 2
    demo.remove_examples()
    assert list(Category.objects.all()) == [own]


def test_remove_examples_keeps_an_example_category_a_real_session_uses(settings):
    settings.LANGUAGE_CODE = "en"
    demo.create_examples()
    real = make_session(title="Real")
    real.categories.add(Category.objects.get(name="Whole family"))
    demo.remove_examples()
    assert list(Category.objects.values_list("name", flat=True)) == ["Whole family"]
    assert list(real.categories.all()) == [Category.objects.get()]
