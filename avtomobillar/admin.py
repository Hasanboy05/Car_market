from django import forms
from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Avtomobil,
    AvtomobilRasmi,
    Buyurtma,
    FoydalanuvchiProfili,
    Kategoriya,
    Sevimli,
)


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_clean = super().clean

        if isinstance(data, (list, tuple)):
            result = [single_clean(item, initial) for item in data]
        else:
            result = [single_clean(data, initial)]

        return [file for file in result if file]


class AvtomobilAdminForm(forms.ModelForm):
    galereya = MultipleFileField(
        required=False,
        label="Galereya rasmlari",
        help_text="Bir nechta rasmni birdan tanlang."
    )

    class Meta:
        model = Avtomobil
        fields = '__all__'


class AvtomobilRasmiInline(admin.TabularInline):
    model = AvtomobilRasmi
    extra = 1
    fields = ('rasm', 'turi', 'rasm_korish')
    readonly_fields = ('rasm_korish',)

    def rasm_korish(self, obj):
        if obj and obj.pk and obj.rasm:
            return format_html(
                '<img src="{}" width="120" height="80" '
                'style="object-fit:cover; border-radius:8px;" />',
                obj.rasm.url
            )
        return "Rasm yuklanmagan"

    rasm_korish.short_description = "Rasm ko‘rinishi"


@admin.register(Avtomobil)
class AvtomobilAdmin(admin.ModelAdmin):
    form = AvtomobilAdminForm

    list_display = (
        'marka',
        'model',
        'kategoriya',
        'yil',
        'narx',
        'valyuta',
        'holat',
        'egasi',
        'views_count',
    )

    list_filter = (
        'holat',
        'marka',
        'kategoriya',
        'yil',
        'valyuta',
        'shahar',
    )

    search_fields = (
        'marka',
        'model',
        'kategoriya__nomi',
        'telefon',
        'egasi__username',
    )

    inlines = [AvtomobilRasmiInline]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)

        for fayl in form.cleaned_data.get('galereya') or []:
            AvtomobilRasmi.objects.create(
                avtomobil=form.instance,
                rasm=fayl,
                turi='tashqi',
            )


@admin.register(Kategoriya)
class KategoriyaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nomi')
    search_fields = ('nomi',)


@admin.register(AvtomobilRasmi)
class AvtomobilRasmiAdmin(admin.ModelAdmin):
    list_display = ('avtomobil', 'turi')
    list_filter = ('turi',)
    search_fields = (
        'avtomobil__marka',
        'avtomobil__model',
        'avtomobil__kategoriya__nomi',
    )


@admin.register(FoydalanuvchiProfili)
class FoydalanuvchiProfiliAdmin(admin.ModelAdmin):
    list_display = ('user', 'telefon', 'telegram', 'shahar')
    search_fields = ('user__username', 'user__email', 'telefon')


@admin.register(Sevimli)
class SevimliAdmin(admin.ModelAdmin):
    list_display = ('user', 'avtomobil', 'created_at')
    search_fields = ('user__username', 'avtomobil__marka', 'avtomobil__model')


@admin.register(Buyurtma)
class BuyurtmaAdmin(admin.ModelAdmin):
    list_display = (
        'buyurtma_raqami',
        'avtomobil',
        'xaridor',
        'tolov_turi',
        'tolov_holati',
        'tolangan_oylar',
        'muddat_oy',
        'summa',
        'valyuta',
        'created_at',
    )
    list_filter = ('tolov_turi', 'tolov_holati', 'valyuta')
    search_fields = (
        'buyurtma_raqami',
        'avtomobil__marka',
        'avtomobil__model',
        'xaridor__username',
        'xaridor_telefon',
    )
    actions = ['tolovni_tasdiqlash']

    @admin.action(description="Tanlangan buyurtmalarni to'langan deb tasdiqlash")
    def tolovni_tasdiqlash(self, request, queryset):
        queryset.update(tolov_holati='tolangan')
