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


def test_slug_spells_sharp_s_as_ss():
    """Ruling 295: German writes "ss" for "ß" where it cannot be used."""
    assert Category.objects.create(name="Spaß am Basteln").slug == "spass-am-basteln"
    assert Category.objects.create(name="GROẞ UND KLEIN").slug == "gross-und-klein"
    assert Category.objects.create(name="Spass am Basteln!").slug == "spass-am-basteln-2"
    assert Category.objects.create(name="Über Mütter").slug == "uber-mutter"  # the rest as before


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


@pytest.mark.parametrize("other", [
    "ältere kinder",           # SQLite's LOWER() folds only A-Z
    "ÄLTERE KINDER",
    "  Ältere   Kinder ",       # spaces around and between
    "Ältere Kinder",     # "Ä" typed as "A" and a combining mark
    "Ältere Kinder",      # a no-break space
])
def test_one_name_whatever_its_letters(other):
    """Ruling 291: the name as people read it is the name that is unique."""
    Category.objects.create(name="Ältere Kinder")
    with translation.override("en"):
        with pytest.raises(ValidationError) as error:
            Category(name=other).full_clean()
        assert error.value.message_dict == {"name": ["A category with this name already exists."]}
    with pytest.raises(IntegrityError), transaction.atomic():
        Category.objects.create(name=other)
    assert Category.objects.count() == 1
    Category(name="Altere Kinder").full_clean()  # without the dots it is another word
    Category(name="Ältere Kinder und Eltern").full_clean()


def test_name_key_is_the_folded_name_and_follows_a_rename():
    category = Category.objects.create(name="  Groß  und\tKlein ")
    assert category.name_key == "gross und klein"
    category.name = "Für Eltern"
    category.save()
    assert Category.objects.get().name_key == "für eltern"
    category.name = "FÜR KINDER"
    category.save(update_fields=["name"])
    assert Category.objects.get().name_key == "für kinder"
    field = Category._meta.get_field("name_key")
    assert field.unique and not field.editable


def test_a_kept_duplicate_keeps_its_key_until_renamed():
    """The migration gives a later duplicate `<key>#<pk>` (Ruling 291). Saving it again,
    say with a new order, must not take the first one's key; a new name gets its own."""
    first = Category.objects.create(name="Ältere Kinder")
    kept = Category.objects.create(name="Kinder")
    Category.objects.filter(pk=kept.pk).update(name="ältere kinder", name_key=f"ältere kinder#{kept.pk}")
    kept.refresh_from_db()
    kept.order = 4
    kept.save()
    assert Category.objects.get(pk=kept.pk).name_key == f"ältere kinder#{kept.pk}"
    with translation.override("en"):
        with pytest.raises(ValidationError) as error:
            kept.full_clean()  # its own page asks for another name
        assert error.value.message_dict == {"name": ["A category with this name already exists."]}
    kept.full_clean(exclude=["name"])  # the list, which edits the order only, does not
    kept.name = "Ältere Kinder (Montag)"
    kept.save()
    assert Category.objects.get(pk=kept.pk).name_key == "ältere kinder (montag)"
    assert Category.objects.get(pk=first.pk).name_key == "ältere kinder"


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


def test_demo_takes_the_clubs_category_whatever_its_spacing(settings):
    """`demo._category` looks up by the folded name (Ruling 291)."""
    settings.LANGUAGE_CODE = "en"
    own = Category.objects.create(name="WHOLE  family", order=7)
    demo.create_examples()
    assert Category.objects.filter(name_key="whole family").get() == own
    assert names_of("Forest afternoon with campfire") == ["WHOLE  family"]
    assert Category.objects.count() == 3


def test_remove_examples_keeps_an_example_category_a_real_session_uses(settings):
    settings.LANGUAGE_CODE = "en"
    demo.create_examples()
    real = make_session(title="Real")
    real.categories.add(Category.objects.get(name="Whole family"))
    demo.remove_examples()
    assert list(Category.objects.values_list("name", flat=True)) == ["Whole family"]
    assert list(real.categories.all()) == [Category.objects.get()]
    # It is the club's own now: the next Remove examples leaves it alone (Ruling 299).
    assert not Category.objects.get().is_example


def test_remove_examples_can_leave_the_categories(settings):
    """Without permission to delete categories, Remove examples leaves them (Ruling 299)."""
    settings.LANGUAGE_CODE = "en"
    demo.create_examples()
    real = make_session(title="Real")
    real.categories.add(Category.objects.get(name="Toddlers"))
    assert demo.remove_all_examples(categories=False) == (5, True)
    assert list(Category.objects.values_list("name", "is_example")) == [
        ("Toddlers", False), ("School children", True), ("Whole family", True),
    ]
