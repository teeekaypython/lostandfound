# found/views.py
import logging
import time
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.db.utils import OperationalError
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt

# Paynow SDK (ensure installed in your env)
from paynow import Paynow

from .forms import ReportFoundForm, ReportLostForm
from .models import Claim, DocumentType, FoundDocument, LostDocument, PoliceStation

logger = logging.getLogger(__name__)

# mapping for the choice values used in your forms -> readable names in DocumentType
DOCUMENT_TYPE_CODE_MAP = {
    'id': 'National ID',
    'passport': 'Passport',
    'driver': "Driver's Licence",
    'voter': "Voter's Card",
    'other': "Other",
}

# mapping for police station choice codes -> station display names (adjust if your names differ)
POLICE_STATION_CODE_MAP = {
    'harare_cbd': 'Harare CBD',
    'eaton_park': 'Eaton Park',
    'bulawayo': 'Bulawayo Central',
    # add more mappings if your form uses other slugs
}


def _resolve_document_type(value):
    """Resolve the form value to a DocumentType instance or None."""
    if not value:
        return None
    # if numeric id stored in form, try pk
    if str(value).isdigit():
        try:
            return DocumentType.objects.get(pk=int(value))
        except DocumentType.DoesNotExist:
            return None
    # try mapping codes -> friendly name
    name = DOCUMENT_TYPE_CODE_MAP.get(value)
    if name:
        try:
            return DocumentType.objects.get(name__iexact=name)
        except DocumentType.DoesNotExist:
            # fallback: try to find a similar name
            return DocumentType.objects.filter(name__icontains=value).first()
    # final fallback: try to find by name directly
    return DocumentType.objects.filter(name__icontains=value).first()


def _resolve_police_station(value):
    """Resolve the form value to a PoliceStation instance or None."""
    if not value:
        return None
    if str(value).isdigit():
        try:
            return PoliceStation.objects.get(pk=int(value))
        except PoliceStation.DoesNotExist:
            return None
    name = POLICE_STATION_CODE_MAP.get(value)
    if name:
        return PoliceStation.objects.filter(name__iexact=name).first()
    return PoliceStation.objects.filter(name__icontains=value).first()


def home(request):
    """
    Landing page. If DB tables aren't present, we catch OperationalError and show a helpful message.

    Behavior change: anonymous users are redirected to the public search page.
    """
    # If user is not logged in, redirect them to the search page
    if not request.user.is_authenticated:
        return redirect('found:search_found')

    try:
        recent_found = FoundDocument.objects.filter(status='available').order_by('-created_at')[:6]
        counts = {
            'found_count': FoundDocument.objects.count(),
            'lost_count': LostDocument.objects.count(),
            'available_count': FoundDocument.objects.filter(status='available').count(),
        }
        types = DocumentType.objects.all()
        return render(request, 'home.html', {
            'recent_found': recent_found,
            'counts': counts,
            'types': types,
        })
    except OperationalError:
        # Friendly message to the developer / admin: migrations not run
        msg = (
            "Database tables not found. Please run migrations:\n"
            "python manage.py makemigrations\npython manage.py migrate\n"
            "Also ensure 'found' is listed in INSTALLED_APPS in settings.py."
        )
        return HttpResponse(msg, content_type="text/plain", status=500)


def report_lost(request):
    """
    Accept the ReportLostForm (your form.Form). Convert cleaned_data and save to LostDocument.
    """
    try:
        if request.method == 'POST':
            form = ReportLostForm(request.POST)
            if form.is_valid():
                data = form.cleaned_data
                doc_type_val = data.get('document_type')
                doc_type_obj = _resolve_document_type(doc_type_val)

                ps_val = data.get('police_station') if 'police_station' in data else None
                police_station_obj = _resolve_police_station(ps_val)

                # map form fields -> model fields
                name_on_doc = data.get('full_name') or data.get('name_on_document') or ''
                reporter_contact = data.get('phone_number') or ''
                location_lost = data.get('last_seen_location') or ''
                description = data.get('additional_details') or ''

                lost = LostDocument(
                    document_type=doc_type_obj,
                    name_on_document=name_on_doc,
                    description=description,
                    location_lost=location_lost,
                    police_station=police_station_obj,
                    reporter_name=name_on_doc,
                    reporter_contact=reporter_contact,
                )
                if request.user.is_authenticated:
                    lost.reported_by = request.user

                lost.save()
                messages.success(request, "Your lost document report has been submitted. Thank you.")
                return redirect('found:home')
        else:
            form = ReportLostForm()
    except OperationalError:
        return HttpResponse(
            "DB error: missing tables. Run: python manage.py makemigrations && python manage.py migrate",
            content_type="text/plain",
            status=500
        )

    return render(request, 'found/report_lost.html', {'form': form})


def report_found(request):
    """
    Accept the ReportFoundForm (ModelForm) and save to FoundDocument.
    """
    try:
        if request.method == 'POST':
            form = ReportFoundForm(request.POST, request.FILES)
            if form.is_valid():
                # Use commit=False to allow extra processing before save
                fd = form.save(commit=False)

                # Build description from receiving officer / badge + additional_notes
                receiving_officer = form.cleaned_data.get('receiving_officer_name') or ''
                badge_number = form.cleaned_data.get('badge_number') or ''
                additional_notes = form.cleaned_data.get('additional_notes') or ''
                description_parts = [additional_notes]
                if receiving_officer:
                    description_parts.append(f"Receiving officer: {receiving_officer}")
                if badge_number:
                    description_parts.append(f"Badge: {badge_number}")
                fd.description = "\n".join([p for p in description_parts if p])

                # Optionally attach the reporting user if available
                if request.user.is_authenticated:
                    fd.reported_by = request.user

                fd.save()
                messages.success(request, "Found document registered. Thank you!")
                return redirect('found:search_found')
            else:
                # Let the template show errors
                messages.error(request, "Please fix the errors below and resubmit.")
        else:
            form = ReportFoundForm()
    except OperationalError:
        return HttpResponse(
            "DB error: missing tables. Run: python manage.py makemigrations && python manage.py migrate",
            content_type="text/plain",
            status=500
        )

    return render(request, 'found/report_found.html', {'form': form})


def search_found(request):
    """
    Search only by document number. If exactly one match is found redirect to detail.
    If multiple matches found, show small list. If none, show not-found message.
    """
    try:
        q = request.GET.get('q', '').strip()
        matches = None
        not_found = False

        if q:
            # exact-ish match for document number (case-insensitive)
            matches_qs = FoundDocument.objects.filter(document_number__iexact=q).order_by('-created_at')
            count = matches_qs.count()

            if count == 1:
                doc = matches_qs.first()
                return redirect('found:found_detail', doc.pk)
            elif count > 1:
                matches = matches_qs
            else:
                not_found = True

        context = {
            'q': q,
            'matches': matches,
            'not_found': not_found,
            'types': DocumentType.objects.all(),
            'stations': PoliceStation.objects.all(),
        }
        return render(request, 'found/search_found.html', context)

    except OperationalError:
        return HttpResponse(
            "DB error: missing tables. Run: python manage.py makemigrations && python manage.py migrate",
            content_type="text/plain",
            status=500
        )

# found/views.py (replace only the found_detail function)
def found_detail(request, pk):
    """
    Show a limited public view to anonymous users (keeps collection details hidden),
    but show a full detailed view to signed-in users (admins/staff).
    """
    try:
        doc = get_object_or_404(FoundDocument, pk=pk)

        # Friendly display value for the document type (works if it's a FK or string)
        if getattr(doc, "document_type", None):
            dt = getattr(doc.document_type, "name", None)
            doc_type_display = dt if dt else str(doc.document_type)
        else:
            doc_type_display = "Unknown"

        context = {
            'doc': doc,
            'doc_type_display': doc_type_display,
        }

        # If user is authenticated -> show full detailed page
        if request.user.is_authenticated:
            return render(request, 'found/found_detail_full.html', context)

        # Otherwise show the limited public view (existing template)
        return render(request, 'found/found_detail.html', context)

    except OperationalError:
        return HttpResponse(
            "DB error: missing tables. Run: python manage.py makemigrations && python manage.py migrate",
            content_type="text/plain",
            status=500
        )


def claim_document(request, pk):
    """
    Show verification/claim page (step 1). User sees amounts and Continue to Payment.
    """
    doc = get_object_or_404(FoundDocument, pk=pk)
    finder_reward = Decimal(getattr(settings, 'DEFAULT_FINDER_REWARD', 0.00))
    service_fee = Decimal(getattr(settings, 'DEFAULT_SERVICE_FEE', 3.00))
    total = finder_reward + service_fee

    context = {
        'doc': doc,
        'finder_reward': finder_reward,
        'service_fee': service_fee,
        'total_amount': total,
    }
    return render(request, 'found/claim.html', context)


def claim_pay(request, pk):
    if request.method != 'POST':
        return HttpResponseBadRequest("Method not allowed")

    # ensure settings exist
    integrator_id = getattr(settings, 'PAYNOW_INTEGRATOR_ID', None)
    api_key = getattr(settings, 'PAYNOW_API_KEY', None)
    site_url = getattr(settings, 'SITE_URL', None)

    if not integrator_id or not api_key or not site_url:
        msg = (
            "Paynow is not configured. Please add PAYNOW_INTEGRATOR_ID, PAYNOW_API_KEY and SITE_URL to settings.py.\n"
            "Example:\n"
            "PAYNOW_INTEGRATOR_ID = 'YOUR_PAYNOW_INTEGRATOR_ID'\n"
            "PAYNOW_API_KEY = 'YOUR_PAYNOW_API_KEY'\n"
            "SITE_URL = 'http://127.0.0.1:8000'  # or your ngrok https url when testing\n"
        )
        logger.error("Paynow settings missing: integrator_id=%s api_key_set=%s site_url=%s",
                     bool(integrator_id), bool(api_key), bool(site_url))
        return HttpResponse(msg, content_type="text/plain", status=500)

    doc = get_object_or_404(FoundDocument, pk=pk)

    # Use posted amounts if provided; fallback to settings defaults
    try:
        finder_reward = Decimal(request.POST.get('finder_reward', getattr(settings, 'DEFAULT_FINDER_REWARD', '0.00')))
    except Exception:
        finder_reward = Decimal(getattr(settings, 'DEFAULT_FINDER_REWARD', '0.00'))

    try:
        service_fee = Decimal(request.POST.get('service_fee', getattr(settings, 'DEFAULT_SERVICE_FEE', '0.00')))
    except Exception:
        service_fee = Decimal(getattr(settings, 'DEFAULT_SERVICE_FEE', '0.00'))

    total = finder_reward + service_fee

    reference = f"claim-{doc.pk}-{int(time.time())}"
    claim = Claim.objects.create(
        found_document=doc,
        reference=reference,
        finder_reward=finder_reward,
        service_fee=service_fee,
        total_amount=total,
        status='pending',
    )

    return_url = site_url + reverse('found:paynow_return')
    result_url = site_url + reverse('found:paynow_result')

    paynow = Paynow(integrator_id, api_key, return_url, result_url)
    user_email = request.user.email if request.user.is_authenticated else ''

    payment = paynow.create_payment(reference, user_email)
    payment.add('Finder Reward', str(finder_reward))
    payment.add('Service Fee', str(service_fee))

    try:
        response = paynow.send(payment)
    except Exception as e:
        logger.exception("Paynow send error")
        claim.status = 'failed'
        claim.save()
        return HttpResponse("Payment gateway error. Check logs.", status=500)

    if getattr(response, 'success', False):
        return redirect(response.redirect_url)
    else:
        claim.status = 'failed'
        claim.save()
        return HttpResponse("Payment gateway rejected request.", status=502)


@csrf_exempt
def paynow_result(request):
    """
    Paynow server->server result POST. Update Claim & FoundDocument.
    IMPORTANT: in production validate the payload properly with the SDK or signatures.
    """
    if request.method != 'POST':
        return HttpResponseBadRequest("Only POST allowed")

    reference = request.POST.get('reference') or request.POST.get('merchant_reference')
    status = request.POST.get('status') or request.POST.get('result')
    paynow_ref = request.POST.get('paynowreference') or request.POST.get('payment_reference')

    if not reference:
        logger.warning("Paynow result missing reference: %s", request.POST.dict())
        return HttpResponseBadRequest("Missing reference")

    try:
        claim = Claim.objects.get(reference=reference)
    except Claim.DoesNotExist:
        logger.warning("Claim not found for reference: %s", reference)
        return HttpResponse("Not Found", status=404)

    # Normalize status (depending on Paynow value). Common pattern: 'paid' or contains 'paid'
    if status and 'paid' in status.lower():
        claim.status = 'paid'
        claim.paynow_reference = paynow_ref
        claim.save()

        fd = claim.found_document
        fd.status = 'claimed'
        fd.save()
    else:
        claim.status = 'failed'
        claim.paynow_reference = paynow_ref
        claim.save()

    # Paynow expects a simple 200 text response to acknowledge receipt
    return HttpResponse("OK")


def paynow_return(request):
    """
    Browser redirect after the checkout. We show a friendly message and show the reference param.
    """
    reference = request.GET.get('reference') or request.GET.get('merchant_reference')
    return render(request, 'found/claim_success.html', {'reference': reference})


def my_reports(request):
    if not request.user.is_authenticated:
        return redirect('login')
    try:
        found_qs = request.user.found_reports.all()
        lost_qs = request.user.lost_reports.all()
        return render(request, 'found/my_reports.html', {'found': found_qs, 'lost': lost_qs})
    except OperationalError:
        return HttpResponse(
            "DB error: missing tables. Run: python manage.py makemigrations && python manage.py migrate",
            content_type="text/plain",
            status=500
        )
