
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView
from django.contrib.auth.decorators import login_required

from .models import Avtomobil
from .forms import AvtomobilForm, MijozRoyxatdanOtishForm


# Avtomobillar ro'yxati (faqat login qilganlar uchun)
@login_required
def avtomobillar_royxati(request):
    avtomobillar = Avtomobil.objects.select_related(
        'kategoriya'
    ).all()

    return render(request, 'avtomobillar/royxat.html', {
        'avtomobillar': avtomobillar
    })


# Class-based View
class AvtomobilListView(ListView):
    model = Avtomobil
    template_name = 'avtomobillar/royxat.html'
    context_object_name = 'avtomobillar'

    def get_queryset(self):
        return Avtomobil.objects.select_related('kategoriya').all()


# Bitta avtomobilni ko'rsatish
def avtomobil_detail(request, id):
    avtomobil = get_object_or_404(
        Avtomobil.objects.select_related(
            'kategoriya'
        ).prefetch_related('rasmlar'),
        id=id
    )

    return render(request, 'avtomobillar/detail.html', {
        'avtomobil': avtomobil
    })


# Yangi avtomobil qo'shish
def avtomobil_qoshish(request):
    if request.method == 'POST':
        form = AvtomobilForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            return redirect('avtomobillar_royxati')
    else:
        form = AvtomobilForm()

    return render(request, 'avtomobillar/avtomobil_form.html', {
        'form': form
    })


# Foydalanuvchini ro'yxatdan o'tkazish
def royxatdan_otish(request):
    if request.method == 'POST':
        form = MijozRoyxatdanOtishForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = MijozRoyxatdanOtishForm()

    return render(
        request,
        'registration/signup.html',
        {'form': form}
    )
