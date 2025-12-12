from django.db import models
from django.conf import settings
from django.utils import timezone

class DocumentType(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['name']
    def __str__(self):
        return self.name

class PoliceStation(models.Model):
    name = models.CharField(max_length=150, unique=True)
    address = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ['name']
    def __str__(self):
        return self.name

REPORT_STATUS = [
    ('available', 'Available for collection'),
    ('claimed', 'Claimed'),
    ('returned', 'Returned to owner'),
    ('discarded', 'Discarded'),
]

class FoundDocument(models.Model):
    document_type = models.ForeignKey(DocumentType, on_delete=models.SET_NULL, null=True)

    # NEW FIELDS
    document_number = models.CharField("Document Number", max_length=100, blank=True)
    date_of_birth = models.DateField("Date of Birth", null=True, blank=True)

    name_on_document = models.CharField("Name on document", max_length=255, blank=True)
    description = models.TextField(blank=True)
    location_found = models.CharField(max_length=255, help_text="City/area where found")
    police_station = models.ForeignKey(PoliceStation, on_delete=models.SET_NULL, null=True, blank=True)
    photo = models.ImageField(upload_to='found_photos/', blank=True, null=True)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='found_reports'
    )
    status = models.CharField(max_length=20, choices=REPORT_STATUS, default='available')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.document_type} — {self.location_found} — {self.created_at.date()}"

class LostDocument(models.Model):
    document_type = models.ForeignKey(DocumentType, on_delete=models.SET_NULL, null=True)
    name_on_document = models.CharField("Name on document", max_length=255, blank=True)
    description = models.TextField(blank=True)
    location_lost = models.CharField(max_length=255, help_text="City/area where lost")
    police_station = models.ForeignKey(PoliceStation, on_delete=models.SET_NULL, null=True, blank=True)
    reporter_name = models.CharField(max_length=255, blank=True)
    reporter_contact = models.CharField(max_length=100, blank=True)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='lost_reports'
    )
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Lost: {self.document_type} — {self.location_lost} — {self.created_at.date()}"


from django.db import models
from django.conf import settings
from django.utils import timezone

# ... your existing models (DocumentType, PoliceStation, FoundDocument, LostDocument) ...

class Claim(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    ]

    found_document = models.ForeignKey(FoundDocument, on_delete=models.CASCADE, related_name='claims')
    reference = models.CharField(max_length=150, unique=True)   # local merchant reference
    finder_reward = models.DecimalField(max_digits=10, decimal_places=2)
    service_fee = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    paynow_reference = models.CharField(max_length=150, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Claim {self.reference} ({self.found_document_id})"
