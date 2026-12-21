import io
import logging
import uuid
from datetime import date

from django import forms
from django.contrib import admin, messages
from django.contrib.postgres.expressions import ArraySubquery
from django.core.exceptions import PermissionDenied
from django.db.models import CharField, Min, OuterRef, Value
from django.db.models.functions import Concat
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.formats import number_format
from django.utils.html import format_html, format_html_join
from django.utils.text import smart_split, unescape_string_literal
from django.utils.translation import gettext_lazy as _

from .models import Container, ContainerLocation, Klant, Lediging
from .profiel_display import format_afval_profiel
from .services.exceptions import CSVImportError
from .services.import_services import import_from_csv_stream

logger = logging.getLogger(__name__)

# ASCII "unit separator" control character. Used to join a container's public ID and
# afval type into a single aggregated string; unlike e.g. "|", it can't occur in real data.
CONTAINER_LABEL_SEPARATOR = "\x1f"


class CSVImportForm(forms.Form):
    csv_file = forms.FileField(
        label="CSV bestand",
        help_text="Upload een CSV bestand met afvalgegevens.",
    )

    def clean_csv_file(self):
        csv_file = self.cleaned_data["csv_file"]
        if not csv_file.name.endswith(".csv"):
            raise forms.ValidationError("Alleen CSV bestanden zijn toegestaan.")
        return csv_file


class ReadOnlyMixin:
    self: admin.ModelAdmin

    def has_change_permission(self, request: HttpRequest, obj=None):
        return False

    def has_add_permission(self, request: HttpRequest):
        return False

    def has_delete_permission(self, request: HttpRequest, obj=None):
        return False


@admin.register(ContainerLocation)
class ContainerLocationAdmin(ReadOnlyMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "adres",
    )


@admin.register(Klant)
class KlantAdmin(ReadOnlyMixin, admin.ModelAdmin):
    list_display = ("id", "naam", "adressen", "containers")
    exclude = ("bsn",)
    # Skip the extra unfiltered COUNT(*) over all klanten on every search.
    show_full_result_count = False
    search_fields = (
        "naam",
        "ledigingen__container_location__adres",
        "ledigingen__container__public_container_id",
    )
    readonly_fields = ("afval_profiel_link",)
    change_form_template = "admin/afval/klant/change_form.html"

    def get_search_results(self, request: HttpRequest, queryset, search_term: str):
        if not search_term:
            return super().get_search_results(request, queryset, search_term)

        # Each word must match naam, an adres or a container ID. Rather than
        # `naam OR EXISTS(...)`, which Postgres can only evaluate by scanning
        # every lediging, collect the matching klant IDs as a UNION of three
        # queries that can each use their own trigram index.
        for bit in smart_split(search_term):
            if bit.startswith(('"', "'")) and bit[0] == bit[-1]:
                bit = unescape_string_literal(bit)
            matching_klant_ids = (
                Klant.objects.filter(naam__icontains=bit)
                .order_by()
                .values("pk")
                .union(
                    Lediging.objects.filter(container_location__adres__icontains=bit)
                    .order_by()
                    .values("klant_id"),
                    Lediging.objects.filter(container__public_container_id__icontains=bit)
                    .order_by()
                    .values("klant_id"),
                )
            )
            queryset = queryset.filter(pk__in=matching_klant_ids)

        return queryset, False

    def get_readonly_fields(self, request: HttpRequest, obj: Klant | None = None):
        fields = super().get_readonly_fields(request, obj)
        if not request.user.has_perm("afval.view_afval_profiel"):
            fields = tuple(f for f in fields if f != "afval_profiel_link")
        return fields

    def get_queryset(self, request: HttpRequest):
        qs = super().get_queryset(request)
        # Correlated subqueries rather than ArrayAgg over a join: an aggregate
        # makes the changelist (and its COUNT queries) join and GROUP BY every
        # lediging of every matching klant before paginating, whereas a
        # subquery in the SELECT list only runs for the rows on the page.
        ledigingen = Lediging.objects.filter(klant=OuterRef("pk")).order_by()
        return qs.annotate(
            _adressen=ArraySubquery(
                ledigingen.filter(container_location__adres__gt="")
                .values("container_location__adres")
                .distinct()
            ),
            _container_labels=ArraySubquery(
                ledigingen.filter(container__public_container_id__gt="")
                .annotate(
                    label=Concat(
                        "container__public_container_id",
                        Value(CONTAINER_LABEL_SEPARATOR),
                        "container__afval_type",
                        output_field=CharField(),
                    )
                )
                .values("label")
                .distinct()
            ),
        )

    @admin.display(description=_("adressen"))
    def adressen(self, obj: Klant) -> str:
        values = sorted(getattr(obj, "_adressen", None) or [])
        if not values:
            return "-"
        return format_html(
            "<ul>{}</ul>", format_html_join("", "<li>{}</li>", ((value,) for value in values))
        )

    @admin.display(description=_("containers"))
    def containers(self, obj: Klant) -> str:
        labels = getattr(obj, "_container_labels", None) or []
        items = sorted(label.split(CONTAINER_LABEL_SEPARATOR, 1) for label in labels)
        if not items:
            return "-"
        return format_html(
            "<ul>{}</ul>",
            format_html_join("", "<li>{} ({})</li>", ((pid, label) for pid, label in items)),
        )

    @admin.display(description=_("afval profiel"))
    def afval_profiel_link(self, obj: Klant | None) -> str:
        if obj is None or obj.pk is None:
            return "-"
        url = reverse("admin:afval_klant_afval_profiel", args=[obj.pk])
        return format_html('<a href="{}">{}</a>', url, _("Bekijk afval profiel"))

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "<uuid:object_id>/afval-profiel/",
                self.admin_site.admin_view(self.afval_profiel_view),
                name="afval_klant_afval_profiel",
            ),
        ]
        return custom_urls + urls

    def afval_profiel_view(self, request: HttpRequest, object_id: uuid.UUID) -> HttpResponse:
        klant = get_object_or_404(Klant, pk=object_id)
        if not request.user.has_perm("afval.view_afval_profiel"):
            raise PermissionDenied

        eerste_jaar = Lediging.objects.for_klant(klant).aggregate(eerste=Min("geleegd_op_datum"))[
            "eerste"
        ]
        huidig_jaar = timezone.now().year
        jaren = list(range(eerste_jaar.year, huidig_jaar + 1)) if eerste_jaar else []

        geselecteerd_jaar: int | None = None
        raw_jaar = request.GET.get("jaar")
        if raw_jaar and raw_jaar.isdigit() and int(raw_jaar) in jaren:
            geselecteerd_jaar = int(raw_jaar)

        startdatum = einddatum = None
        if geselecteerd_jaar:
            startdatum = date(geselecteerd_jaar, 1, 1).isoformat()
            einddatum = date(geselecteerd_jaar, 12, 31).isoformat()

        profiel = klant.afval_profiel(startdatum=startdatum, einddatum=einddatum)
        context = {
            **self.admin_site.each_context(request),
            "title": _("Afval profiel"),
            "klant": klant,
            "container_locaties": format_afval_profiel(profiel),
            "jaren": jaren,
            "geselecteerd_jaar": geselecteerd_jaar,
        }
        return render(request, "admin/afval/klant/afval_profiel.html", context)


@admin.register(Container)
class ContainerAdmin(ReadOnlyMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "afval_type",
        "is_verzamelcontainer",
        "heeft_sleutel",
    )


@admin.register(Lediging)
class LedigingAdmin(ReadOnlyMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "container",
        "klant",
        "container_location",
        "formatted_gewicht",
        "geleegd_op",
        "kosten",
    )
    fields = (
        "id",
        "container",
        "klant",
        "container_location",
        "formatted_gewicht",
        "geleegd_op",
        "kosten",
    )
    change_list_template = "admin/afval/lediging/change_list.html"

    @admin.display(description=_("gewicht"), ordering="gewicht")
    def formatted_gewicht(self, obj: Lediging) -> str:
        return number_format(obj.gewicht, decimal_pos=2, force_grouping=False)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "import-csv/",
                self.admin_site.admin_view(self.import_csv_view),
                name="afval_lediging_import_csv",
            ),
        ]
        return custom_urls + urls

    def import_csv_view(self, request: HttpRequest) -> HttpResponse:
        if not request.user.is_superuser:
            raise PermissionDenied("Only superusers can import CSV files.")

        if request.method == "POST":
            form = CSVImportForm(request.POST, request.FILES)
            if form.is_valid():
                csv_file = form.cleaned_data["csv_file"]

                try:
                    csv_content = csv_file.read().decode("utf-8")
                    csv_stream = io.StringIO(csv_content)

                    import_from_csv_stream(csv_stream)

                    self.message_user(
                        request,
                        "CSV import succesvol voltooid!",
                        messages.SUCCESS,
                    )
                    return redirect("admin:afval_lediging_changelist")
                except CSVImportError as exc:
                    logger.exception("CSV import failed")
                    self.message_user(
                        request,
                        f"Fout bij importeren: {exc.message}",
                        messages.ERROR,
                    )
        else:
            form = CSVImportForm()

        context = {
            "form": form,
            "title": "CSV Import",
            "site_title": self.admin_site.site_title,
            "site_header": self.admin_site.site_header,
            "has_permission": True,
        }
        return render(request, "admin/afval/import_csv.html", context)
