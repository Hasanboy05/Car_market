from .models import Kategoriya


def kategoriyalar_context(request):
    return {
        'nav_kategoriyalar': Kategoriya.objects.all().order_by('nomi'),
    }
