from __future__ import annotations

import logging

from django.utils.dateparse import parse_date
from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import views
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.response import Response
from vng_api_common.serializers import FoutSerializer, ValidatieFoutSerializer

from openafval.afval.models import Klant

from .serializers import AfvalProfielSerializer

logger = logging.getLogger(__name__)


class AfvalProfielAPIView(views.APIView):
    @extend_schema(
        summary=_("Retrieve afval profiel for a klant by BSN"),
        tags=["Afval profiel"],
        description=_(
            "Returns the complete afval profiel for a specific klant. "
            "This is a detail view returning a single profiel object with "
            "all containers, all container locations, and ledigingen."
        ),
        parameters=[
            OpenApiParameter(
                name="afval-type",
                type=str,
                description="Filter containers by waste type",
                required=False,
            ),
            OpenApiParameter(
                name="adres",
                type=str,
                description="Filter container locations by address (repeatable for multiple)",
                required=False,
            ),
            OpenApiParameter(
                name="startdatum",
                type=str,
                description="Filter ledigingen from this date (YYYY-MM-DD)",
                required=False,
            ),
            OpenApiParameter(
                name="einddatum",
                type=str,
                description="Filter ledigingen until this date (YYYY-MM-DD)",
                required=False,
            ),
        ],
        responses={
            200: AfvalProfielSerializer,
            400: OpenApiResponse(
                response=ValidatieFoutSerializer,
                description=_("Invalid query parameters"),
            ),
            404: OpenApiResponse(
                response=FoutSerializer,
                description=_("Klant not found"),
            ),
        },
    )
    def get(self, request, bsn: str, *args, **kwargs):
        try:
            klant = Klant.objects.get(bsn=bsn)
        except Klant.DoesNotExist:
            raise NotFound(_("Klant not found"), code="klant_not_found") from None

        params = request.GET

        startdatum = params.get("startdatum")
        einddatum = params.get("einddatum")
        afval_type = params.get("afval-type")

        errors = {}
        if startdatum and parse_date(startdatum) is None:
            errors["startdatum"] = _("Enter a valid date in YYYY-MM-DD format.")
        if einddatum and parse_date(einddatum) is None:
            errors["einddatum"] = _("Enter a valid date in YYYY-MM-DD format.")
        if errors:
            raise ValidationError(errors)

        profiel = klant.afval_profiel(
            startdatum=startdatum,
            einddatum=einddatum,
            afval_type=afval_type,
            container_locaties=params.getlist("adres") or None,
        )

        try:
            serializer = AfvalProfielSerializer(profiel)
        except (KeyError, AttributeError, TypeError) as exc:
            logger.exception("Serialization for afval profiel failed")
            raise APIException(
                _("Internal error building afval profiel. Please contact support.")
            ) from exc

        return Response(serializer.data)
