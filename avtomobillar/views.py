import uuid
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from .forms import AvtomobilForm, BuyurtmaForm, MijozRoyxatdanOtishForm, ProfilForm
from .models import Avtomobil, AvtomobilRasmi, Buyurtma, Kategoriya, Sevimli


def _avtomobil_egasi_yoki_admin(request, avtomobil):
    return avtomobil.egasi == request.user or request.user.is_superuser


def avtomobillar_royxati(request):
    avtomobillar = (
        Avtomobil.objects
        .select_related('kategoriya', 'egasi')
        .filter(holat='faol')
    )

    q = request.GET.get('q', '').strip()
    kategoriya_id = request.GET.get('kategoriya', '').strip()
    shahar = request.GET.get('shahar', '').strip()
    yil_dan = request.GET.get('yil_dan', '').strip()
    narx_gacha = request.GET.get('narx_gacha', '').strip()
    saralash = request.GET.get('saralash', 'yangi').strip()

    if q:
        avtomobillar = avtomobillar.filter(
            Q(marka__icontains=q)
            | Q(model__icontains=q)
            | Q(shahar__icontains=q)
            | Q(tavsif__icontains=q)
        )

    if kategoriya_id.isdigit():
        avtomobillar = avtomobillar.filter(kategoriya_id=int(kategoriya_id))

    if shahar:
        avtomobillar = avtomobillar.filter(shahar__icontains=shahar)

    if yil_dan.isdigit():
        avtomobillar = avtomobillar.filter(yil__gte=int(yil_dan))

    if narx_gacha.isdigit():
        avtomobillar = avtomobillar.filter(narx__lte=int(narx_gacha))

    saralash_xaritasi = {
        'yangi': ['-created_at', '-id'],
        'arzon': ['narx', '-id'],
        'qimmat': ['-narx', '-id'],
        'yil_yangi': ['-yil', '-id'],
    }
    avtomobillar = avtomobillar.order_by(*saralash_xaritasi.get(saralash, ['-created_at', '-id']))

    sevimli_ids = set()
    if request.user.is_authenticated:
        sevimli_ids = set(
            Sevimli.objects.filter(user=request.user).values_list('avtomobil_id', flat=True)
        )

    shaharlar = (
        Avtomobil.objects.filter(holat='faol')
        .exclude(shahar='')
        .values_list('shahar', flat=True)
        .distinct()
        .order_by('shahar')
    )

    return render(request, 'avtomobillar/royxat.html', {
        'avtomobillar': avtomobillar,
        'kategoriyalar': Kategoriya.objects.all().order_by('nomi'),
        'shaharlar': shaharlar,
        'sevimli_ids': sevimli_ids,
        'filtr': {
            'q': q,
            'kategoriya': kategoriya_id,
            'shahar': shahar,
            'yil_dan': yil_dan,
            'narx_gacha': narx_gacha,
            'saralash': saralash,
        },
    })


class AvtomobilListView(ListView):
    model = Avtomobil
    template_name = 'avtomobillar/royxat.html'
    context_object_name = 'avtomobillar'

    def get_queryset(self):
        return Avtomobil.objects.select_related('kategoriya').filter(holat='faol')


def avtomobil_detail(request, id):
    avtomobil = get_object_or_404(
        Avtomobil.objects.select_related('kategoriya', 'egasi').prefetch_related('rasmlar'),
        id=id
    )

    xaridor_mi = (
        request.user.is_authenticated
        and hasattr(avtomobil, 'buyurtma')
        and avtomobil.buyurtma.xaridor == request.user
    )

    if avtomobil.holat != 'faol' and not (
        request.user.is_authenticated
        and (_avtomobil_egasi_yoki_admin(request, avtomobil) or xaridor_mi)
    ):
        raise Http404("Ushbu avtomobil sotilgan yoki e'londan olingan.")

    if avtomobil.holat == 'faol' and (not request.user.is_authenticated or request.user != avtomobil.egasi):
        Avtomobil.objects.filter(pk=avtomobil.pk).update(views_count=F('views_count') + 1)
        avtomobil.refresh_from_db(fields=['views_count'])

    sevimli_mi = False
    if request.user.is_authenticated:
        sevimli_mi = Sevimli.objects.filter(user=request.user, avtomobil=avtomobil).exists()

    return render(request, 'avtomobillar/detail.html', {
        'avtomobil': avtomobil,
        'sevimli_mi': sevimli_mi,
    })


@login_required
def avtomobil_sotib_olish(request, id):
    avtomobil = get_object_or_404(
        Avtomobil.objects.select_related('kategoriya', 'egasi'),
        id=id
    )

    if avtomobil.holat != 'faol' or hasattr(avtomobil, 'buyurtma'):
        messages.warning(request, "Kechirasiz, bu avtomobil allaqachon sotilgan yoki e'londan olingan.")
        return redirect('avtomobillar_royxati')

    if avtomobil.egasi == request.user:
        messages.warning(request, "Siz o'zingiz joylagan avtomobilni sotib ololmaysiz.")
        return redirect('avtomobil_detail', id=avtomobil.id)

    initial = {
        'xaridor_ismi': request.user.get_full_name().strip() or request.user.username,
        'xaridor_telefon': request.user.profil.telefon if hasattr(request.user, 'profil') else '',
    }

    if request.method == 'POST':
        form = BuyurtmaForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                qulflangan = Avtomobil.objects.select_for_update().get(id=id)
                if qulflangan.holat != 'faol' or Buyurtma.objects.filter(avtomobil=qulflangan).exists():
                    messages.warning(request, "Bu avtomobil hozirgina boshqa xaridor tomonidan sotib olindi.")
                    return redirect('avtomobillar_royxati')

                tolov_turi = form.cleaned_data['tolov_turi']
                tolov_holati = 'tolangan' if tolov_turi in ('visa', 'karta') else 'kutilmoqda'

                muddat_oy = None
                boshlangich_tolov = None
                if tolov_turi == 'nasiya':
                    muddat_oy = int(form.cleaned_data.get('muddat_oy') or 24)
                    foiz = Decimal(form.cleaned_data.get('boshlangich_foiz') or '30')
                    boshlangich_tolov = (qulflangan.narx * foiz / Decimal('100')).quantize(Decimal('0.01'))

                raqam = f"AVT-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
                buyurtma = Buyurtma.objects.create(
                    buyurtma_raqami=raqam,
                    avtomobil=qulflangan,
                    xaridor=request.user,
                    tolov_turi=tolov_turi,
                    tolov_holati=tolov_holati,
                    summa=qulflangan.narx,
                    valyuta=qulflangan.valyuta,
                    xaridor_ismi=form.cleaned_data['xaridor_ismi'].strip(),
                    xaridor_telefon=form.cleaned_data['xaridor_telefon'].strip(),
                    karta_oxirgi_4=form.cleaned_data.get('karta_oxirgi_4', ''),
                    muddat_oy=muddat_oy,
                    boshlangich_tolov=boshlangich_tolov,
                    izoh=form.cleaned_data.get('izoh', '').strip(),
                )

                qulflangan.holat = 'sotildi'
                qulflangan.save(update_fields=['holat'])
                Sevimli.objects.filter(avtomobil=qulflangan).delete()

            messages.success(request, f"Tabriklaymiz! {qulflangan} bo'yicha buyurtmangiz rasmiylashtirildi.")
            return redirect('buyurtma_chek', raqam=buyurtma.buyurtma_raqami)
    else:
        form = BuyurtmaForm(initial=initial)

    return render(request, 'avtomobillar/sotib_olish.html', {
        'avtomobil': avtomobil,
        'form': form,
    })


@login_required
def buyurtma_chek(request, raqam):
    buyurtma = get_object_or_404(
        Buyurtma.objects.select_related('avtomobil', 'avtomobil__kategoriya', 'avtomobil__egasi', 'xaridor'),
        buyurtma_raqami=raqam
    )

    ruxsat = (
        buyurtma.xaridor == request.user
        or buyurtma.avtomobil.egasi == request.user
        or request.user.is_staff
    )
    if not ruxsat:
        raise Http404("Buyurtma topilmadi.")

    oylik_tolov = None
    if buyurtma.tolov_turi == 'nasiya' and buyurtma.muddat_oy and buyurtma.boshlangich_tolov is not None:
        qoldiq = buyurtma.summa - buyurtma.boshlangich_tolov
        oylik_tolov = (qoldiq / Decimal(buyurtma.muddat_oy)).quantize(Decimal('0.01'))

    tasdiqlay_oladi = (
        buyurtma.avtomobil.egasi == request.user or request.user.is_staff
    )

    return render(request, 'avtomobillar/buyurtma_chek.html', {
        'buyurtma': buyurtma,
        'oylik_tolov': oylik_tolov,
        'tasdiqlay_oladi': tasdiqlay_oladi,
    })


@login_required
@require_POST
def buyurtma_tasdiqlash(request, raqam):
    buyurtma = get_object_or_404(
        Buyurtma.objects.select_related('avtomobil', 'avtomobil__egasi'),
        buyurtma_raqami=raqam
    )
    if buyurtma.avtomobil.egasi != request.user and not request.user.is_staff:
        messages.error(request, "Sizda bu buyurtmani tasdiqlash huquqi yo'q.")
        return redirect('dashboard')

    buyurtma.tolov_holati = 'tolangan'
    buyurtma.save(update_fields=['tolov_holati'])
    messages.success(request, f"{buyurtma.buyurtma_raqami} buyurtmasi tasdiqlandi!")

    keyingi = request.POST.get('next') or 'dashboard'
    if keyingi == 'chek':
        return redirect('buyurtma_chek', raqam=buyurtma.buyurtma_raqami)
    return redirect('dashboard')


@login_required
@require_POST
def buyurtma_bekor_qilish(request, raqam):
    buyurtma = get_object_or_404(
        Buyurtma.objects.select_related('avtomobil', 'avtomobil__egasi'),
        buyurtma_raqami=raqam
    )
    if buyurtma.avtomobil.egasi != request.user and not request.user.is_staff:
        messages.error(request, "Sizda bu buyurtmani bekor qilish huquqi yo'q.")
        return redirect('dashboard')

    with transaction.atomic():
        avtomobil = buyurtma.avtomobil
        buyurtma.delete()
        avtomobil.holat = 'faol'
        avtomobil.save(update_fields=['holat'])

    messages.info(request, f"Buyurtma bekor qilindi va {avtomobil} yana sotuvga qaytarildi.")
    return redirect('dashboard')


@login_required
@require_POST
def buyurtma_oy_tolash(request, raqam):
    with transaction.atomic():
        buyurtma = get_object_or_404(
            Buyurtma.objects.select_for_update().select_related('avtomobil'),
            buyurtma_raqami=raqam
        )
        ruxsat = (
            buyurtma.xaridor == request.user
            or buyurtma.avtomobil.egasi == request.user
            or request.user.is_staff
        )
        if not ruxsat:
            messages.error(request, "Sizda bu to'lovni belgilash huquqi yo'q.")
            return redirect('dashboard')

        if buyurtma.tolov_turi != 'nasiya' or buyurtma.tolov_holati != 'tolangan' or not buyurtma.muddat_oy:
            messages.warning(request, "Avval boshlang‘ich to‘lov tasdiqlanishi kerak.")
            return redirect('dashboard')

        if buyurtma.tolangan_oylar < buyurtma.muddat_oy:
            buyurtma.tolangan_oylar += 1
            buyurtma.save(update_fields=['tolangan_oylar'])
            messages.success(
                request,
                f"✅ {buyurtma.tolangan_oylar}-oy to‘lovi ({buyurtma.formatted_oylik_tolov}) to‘landi!"
            )

    keyingi = request.POST.get('next') or 'dashboard'
    if keyingi == 'chek':
        return redirect('buyurtma_chek', raqam=buyurtma.buyurtma_raqami)
    return redirect('dashboard')


@login_required
def dashboard(request):
    if request.method == 'POST':
        profil_form = ProfilForm(request.POST, user=request.user)
        if profil_form.is_valid():
            profil_form.save()
            messages.success(request, "Profil ma'lumotlaringiz yangilandi.")
            return redirect('dashboard')
    else:
        profil_form = ProfilForm(user=request.user)

    mening_avtomobillarim = (
        Avtomobil.objects
        .filter(egasi=request.user)
        .select_related('kategoriya', 'buyurtma')
        .prefetch_related('rasmlar')
    )

    sevimli_avtomobillar = (
        Avtomobil.objects
        .filter(sevimli_foydalanuvchilar__user=request.user, holat='faol')
        .select_related('kategoriya')
    )

    mening_xaridlarim = (
        Buyurtma.objects
        .filter(xaridor=request.user)
        .select_related('avtomobil', 'avtomobil__kategoriya')
    )

    if request.user.is_staff:
        kutilayotgan_buyurtmalar = (
            Buyurtma.objects
            .filter(tolov_holati='kutilmoqda')
            .select_related('avtomobil', 'xaridor')
        )
    else:
        kutilayotgan_buyurtmalar = (
            Buyurtma.objects
            .filter(tolov_holati='kutilmoqda', avtomobil__egasi=request.user)
            .select_related('avtomobil', 'xaridor')
        )

    statistika = {
        'jami': mening_avtomobillarim.count(),
        'faol': mening_avtomobillarim.filter(holat='faol').count(),
        'sotildi': mening_avtomobillarim.filter(holat='sotildi').count(),
        'korishlar': mening_avtomobillarim.aggregate(jami=Sum('views_count'))['jami'] or 0,
        'sevimlilar': sevimli_avtomobillar.count(),
        'xaridlar': mening_xaridlarim.count(),
    }

    return render(request, 'avtomobillar/dashboard.html', {
        'mening_avtomobillarim': mening_avtomobillarim,
        'sevimli_avtomobillar': sevimli_avtomobillar,
        'mening_xaridlarim': mening_xaridlarim,
        'kutilayotgan_buyurtmalar': kutilayotgan_buyurtmalar,
        'statistika': statistika,
        'profil_form': profil_form,
    })


@login_required
def avtomobil_qoshish(request):
    initial = {}
    if hasattr(request.user, 'profil'):
        initial = {
            'telefon': request.user.profil.telefon,
            'telegram': request.user.profil.telegram,
            'shahar': request.user.profil.shahar,
        }

    if request.method == 'POST':
        form = AvtomobilForm(request.POST, request.FILES)
        if form.is_valid():
            avtomobil = form.save(commit=False)
            avtomobil.egasi = request.user
            avtomobil.save()

            for fayl in form.cleaned_data.get('galereya') or []:
                AvtomobilRasmi.objects.create(
                    avtomobil=avtomobil,
                    rasm=fayl,
                    turi='tashqi',
                )

            messages.success(request, f"{avtomobil} e'loni muvaffaqiyatli joylandi!")
            return redirect('dashboard')
    else:
        form = AvtomobilForm(initial=initial)

    return render(request, 'avtomobillar/avtomobil_form.html', {
        'form': form,
        'tahrirlash': False,
    })


@login_required
def avtomobil_tahrirlash(request, id):
    avtomobil = get_object_or_404(Avtomobil, id=id)
    if not _avtomobil_egasi_yoki_admin(request, avtomobil):
        messages.error(request, "Siz faqat o'zingiz joylagan e'lonlarni tahrirlay olasiz.")
        return redirect('dashboard')

    if request.method == 'POST':
        form = AvtomobilForm(request.POST, request.FILES, instance=avtomobil)
        if form.is_valid():
            avtomobil = form.save()

            ochiriladigan_ids = request.POST.getlist('ochirish_rasm')
            if ochiriladigan_ids:
                AvtomobilRasmi.objects.filter(
                    avtomobil=avtomobil,
                    id__in=ochiriladigan_ids
                ).delete()

            for fayl in form.cleaned_data.get('galereya') or []:
                AvtomobilRasmi.objects.create(
                    avtomobil=avtomobil,
                    rasm=fayl,
                    turi='tashqi',
                )

            messages.success(request, f"{avtomobil} e'loni yangilandi.")
            return redirect('dashboard')
    else:
        form = AvtomobilForm(instance=avtomobil)

    return render(request, 'avtomobillar/avtomobil_form.html', {
        'form': form,
        'avtomobil': avtomobil,
        'tahrirlash': True,
    })


@login_required
def avtomobil_ochirish(request, id):
    avtomobil = get_object_or_404(Avtomobil, id=id)
    if not _avtomobil_egasi_yoki_admin(request, avtomobil):
        messages.error(request, "Siz faqat o'zingiz joylagan e'lonlarni o'chira olasiz.")
        return redirect('dashboard')

    if request.method == 'POST':
        nom = str(avtomobil)
        avtomobil.delete()
        messages.success(request, f"{nom} e'loni o'chirildi.")
        return redirect('dashboard')

    return render(request, 'avtomobillar/avtomobil_confirm_delete.html', {
        'avtomobil': avtomobil,
    })


@login_required
@require_POST
def avtomobil_holat(request, id):
    avtomobil = get_object_or_404(Avtomobil, id=id)
    if not _avtomobil_egasi_yoki_admin(request, avtomobil):
        messages.error(request, "Ruxsat berilmagan.")
        return redirect('dashboard')

    yangi_holat = request.POST.get('holat')
    ruxsat_etilgan = {choice[0] for choice in Avtomobil.HOLAT_TANLOV}
    if yangi_holat in ruxsat_etilgan:
        avtomobil.holat = yangi_holat
        avtomobil.save(update_fields=['holat'])
        messages.success(request, f"E'lon holati '{avtomobil.get_holat_display()}' ga o'zgartirildi.")

    return redirect('dashboard')


@login_required
@require_POST
def sevimli_almashtir(request, id):
    avtomobil = get_object_or_404(Avtomobil, id=id)
    sevimli, yaratildi = Sevimli.objects.get_or_create(
        user=request.user,
        avtomobil=avtomobil
    )
    if not yaratildi:
        sevimli.delete()
        messages.info(request, f"{avtomobil} sevimlilardan olib tashlandi.")
    else:
        messages.success(request, f"{avtomobil} sevimlilarga qo'shildi.")

    keyingi = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if keyingi:
        return redirect(keyingi)
    return redirect('avtomobil_detail', id=avtomobil.id)


def royxatdan_otish(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = MijozRoyxatdanOtishForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Xush kelibsiz! Hisobingiz yaratildi va shaxsiy kabinetingiz ochildi.")
            return redirect('dashboard')
    else:
        form = MijozRoyxatdanOtishForm()

    return render(request, 'registration/signup.html', {'form': form})
