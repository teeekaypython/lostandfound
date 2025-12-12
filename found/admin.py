from django.contrib import admin
from .models import DocumentType, PoliceStation, FoundDocument, LostDocument, Claim

admin.site.register(DocumentType)
admin.site.register(PoliceStation)
admin.site.register(FoundDocument)
admin.site.register(LostDocument)
admin.site.register(Claim)
