from django.http import JsonResponse
from django.shortcuts import render

from apps.configuration.models import Institution

from .models import TourPoint

GRADES = ["Primero", "Segundo", "Tercero", "Cuarto", "Quinto", "Sexto"]


def home(request):
    return render(request, "public/home.html", {"grades": GRADES})


def tour(request):
    return render(request, "public/tour.html")


def points_api(request):
    """Datos públicos y no sensibles: solo los textos descriptivos del recorrido."""
    data = [{"key": p.key, "title": p.title, "description": p.description, "order": p.order,
             "conceptual": p.is_conceptual} for p in TourPoint.objects.all()]
    return JsonResponse({"points": data})
