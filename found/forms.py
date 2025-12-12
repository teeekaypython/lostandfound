from django import forms
from django.core.validators import RegexValidator

DOCUMENT_TYPE_CHOICES = [
    ('', 'Select document type'),
    ('id', "National ID"),
    ('passport', "Passport"),
    ('driver', "Driver's Licence"),
    ('voter', "Voter's Card"),
    ('other', "Other"),
]

phone_validator = RegexValidator(
    regex=r'^\+?[0-9\s-]{7,20}$',
    message="Enter a valid phone number (digits, spaces, hyphens allowed)."
)

# found/forms.py
from django import forms
from django.core.validators import RegexValidator

# --- Robust imports with sensible fallbacks ---------------------------------
# Try to import DOCUMENT_TYPE_CHOICES from local choices.py, otherwise use defaults.
try:
    from .choices import DOCUMENT_TYPE_CHOICES
except Exception:
    DOCUMENT_TYPE_CHOICES = [
        ("id", "ID Card"),
        ("passport", "Passport"),
        ("driver_license", "Driver's License"),
        ("other", "Other"),
    ]

# Try to import phone_validator from local validators.py, otherwise use a simple regex validator.
try:
    from .validators import phone_validator
except Exception:
    phone_validator = RegexValidator(
        regex=r'^\+?\d[\d\s-]{7,}$',
        message="Enter a valid phone number (e.g. +263 77 123 4567)."
    )
# ---------------------------------------------------------------------------

# Tailwind-style input class used for all widgets
TAILWIND_INPUT = (
    "block w-full rounded-lg border border-gray-200 bg-white px-4 py-3 "
    "placeholder-gray-400 text-sm focus:outline-none focus:ring-2 focus:ring-yellow-300 "
    "focus:border-yellow-400"
)

class ReportLostForm(forms.Form):
    document_type = forms.ChoiceField(
        choices=DOCUMENT_TYPE_CHOICES,
        required=True,
        widget=forms.Select(attrs={
            'class': TAILWIND_INPUT + " appearance-none pr-8",
            'aria-label': 'Document Type',
        }),
        label="Document Type *"
    )

    document_number = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': TAILWIND_INPUT,
            'placeholder': 'e.g. 63-123456-A-42',
            'aria-label': 'Document Number (if known)',
        }),
        label="Document Number (if known)"
    )

    full_name = forms.CharField(
        required=True,
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': TAILWIND_INPUT,
            'placeholder': 'Enter your full name as it appears on the document',
            'aria-label': 'Full Name on Document',
        }),
        label="Full Name on Document *"
    )

    phone_number = forms.CharField(
        required=True,
        validators=[phone_validator],
        widget=forms.TextInput(attrs={
            'class': TAILWIND_INPUT,
            'placeholder': '+263 77 123 4567',
            'aria-label': 'Phone Number',
        }),
        label="Phone Number *"
    )

    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': TAILWIND_INPUT,
            'placeholder': 'your@email.com',
            'aria-label': 'Email Address',
        }),
        label="Email Address"
    )

    last_seen_location = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': TAILWIND_INPUT,
            'placeholder': 'e.g. Harare CBD, First Street',
            'aria-label': 'Last Seen Location',
        }),
        label="Last Seen Location"
    )

    date_lost = forms.DateField(
        required=False,
        input_formats=['%d/%m/%Y'],
        widget=forms.DateInput(attrs={
            'class': TAILWIND_INPUT + " pr-10",
            'placeholder': 'dd/mm/yyyy',
            'aria-label': 'Date Lost',
            'autocomplete': 'off',
            'type': 'text',   # keep text to allow dd/mm/yyyy format if you prefer
        }, format='%d/%m/%Y'),
        label="Date Lost"
    )

    additional_details = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': TAILWIND_INPUT + " resize-none",
            'placeholder': 'Any other details that might help identify your document...',
            'rows': 5,
            'aria-label': 'Additional Details',
        }),
        label="Additional Details"
    )

    def clean_full_name(self):
        name = self.cleaned_data.get('full_name', '').strip()
        return ' '.join(name.split())

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '').strip()
        phone = ' '.join(phone.split())
        return phone




# found/forms.py
from django import forms
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError

# Example choices (adjust to your actual values)
DOCUMENT_TYPE_CHOICES = [
    ('', 'Select document type'),
    ('id', "National ID"),
    ('passport', "Passport"),
    ('driver', "Driver's Licence"),
    ('voter', "Voter's Card"),
    ('other', "Other"),
]

POLICE_STATION_CHOICES = [
    ('', 'Select police station'),
    ('harare_cbd', 'Harare CBD'),
    ('eaton_park', 'Eaton Park'),
    ('bulawayo', 'Bulawayo Central'),
    # add more stations...
]

phone_validator = RegexValidator(
    regex=r'^\+?[0-9\s-]{7,20}$',
    message="Enter a valid phone number (digits, spaces and hyphens allowed)."
)

def validate_image_size(image):
    max_mb = 5
    if image and image.size > max_mb * 1024 * 1024:
        raise ValidationError(f"Image file too large ( > {max_mb}MB ).")


# Shared Tailwind style used for inputs/selects/textareas
TAILWIND_INPUT = (
    "block w-full rounded-lg border border-gray-200 bg-white px-4 py-3 "
    "placeholder-gray-400 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-300 "
    "focus:border-emerald-400"
)

# found/forms.py
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import FoundDocument, DocumentType, PoliceStation

class ReportFoundForm(forms.ModelForm):
    # Ensure choices come from DB
    document_type = forms.ModelChoiceField(
        queryset=DocumentType.objects.all(),
        required=False,
        empty_label="Select document type",
        widget=forms.Select(attrs={
            "class": "block w-full rounded-md border-gray-300 shadow-sm focus:ring-emerald-500 focus:border-emerald-500 p-2",
        })
    )

    police_station = forms.ModelChoiceField(
        queryset=PoliceStation.objects.all(),
        required=False,
        empty_label="Select police station",
        widget=forms.Select(attrs={
            "class": "block w-full rounded-md border-gray-300 shadow-sm focus:ring-emerald-500 focus:border-emerald-500 p-2",
        })
    )

    # Keep the file input ID so your JS preview works
    document_photo = forms.ImageField(
        required=False,
        widget=forms.ClearableFileInput(attrs={
            "id": "id_document_photo",
            "class": "absolute inset-0 opacity-0 w-full h-full cursor-pointer",
            "accept": "image/*",
        })
    )

    document_number = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            "class": "block w-full rounded-md border-gray-300 shadow-sm p-2",
            "placeholder": "e.g. AB1234567"
        })
    )

    date_found = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            "type": "date",
            "class": "block w-full rounded-md border-gray-300 shadow-sm p-2",
        })
    )

    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            "type": "date",
            "class": "block w-full rounded-md border-gray-300 shadow-sm p-2",
        })
    )

    # Other fields shown in your template (make sure these exist on your model or update names accordingly)
    name_on_document = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "class": "block w-full rounded-md border-gray-300 shadow-sm p-2"
    }))
    location_found = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "class": "block w-full rounded-md border-gray-300 shadow-sm p-2",
        "placeholder": "City / area"
    }))
    finders_name = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "class": "block w-full rounded-md border-gray-300 shadow-sm p-2",
    }))
    finders_phone = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "class": "block w-full rounded-md border-gray-300 shadow-sm p-2",
        "placeholder": "+263 77 123 4567"
    }))
    receiving_officer_name = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "class": "block w-full rounded-md border-gray-300 shadow-sm p-2",
    }))
    badge_number = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "class": "block w-full rounded-md border-gray-300 shadow-sm p-2",
    }))
    additional_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "class": "block w-full rounded-md border-gray-300 shadow-sm p-2",
            "rows": 3
        })
    )

    class Meta:
        model = FoundDocument
        fields = [
            "document_type",
            "document_number",
            "name_on_document",
            "document_photo",
            "location_found",
            "date_found",
            "date_of_birth",
            "police_station",
            "finders_name",
            "finders_phone",
            "receiving_officer_name",
            "badge_number",
            "additional_notes",
        ]

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get("date_of_birth")
        if dob:
            today = timezone.localdate()
            if dob > today:
                raise ValidationError("Date of birth cannot be in the future.")
        return dob

    def clean_document_number(self):
        doc_no = self.cleaned_data.get("document_number")
        if doc_no:
            return doc_no.strip()
        return doc_no
