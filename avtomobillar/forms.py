from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Avtomobil, Buyurtma, FoydalanuvchiProfili


class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleImageInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_clean = super().clean
        if not data:
            return []
        if isinstance(data, (list, tuple)):
            return [single_clean(item, initial) for item in data if item]
        return [single_clean(data, initial)]


class AvtomobilForm(forms.ModelForm):
    galereya = MultipleImageField(
        required=False,
        label="Galereya rasmlari (bir nechta tanlash mumkin)",
        help_text="Tashqi ko'rinish, salon va boshqa rasmlarni birdan yuklang."
    )

    class Meta:
        model = Avtomobil
        fields = [
            'marka',
            'model',
            'kategoriya',
            'yil',
            'narx',
            'valyuta',
            'yurgan_masofa',
            'yoqilgi_turi',
            'uzatmalar_qutisi',
            'rangi',
            'shahar',
            'telefon',
            'telegram',
            'rasm',
            'tavsif',
        ]
        labels = {
            'marka': 'Marka',
            'model': 'Model',
            'kategoriya': 'Kategoriya',
            'yil': 'Ishlab chiqarilgan yili',
            'narx': 'Narxi',
            'valyuta': 'Valyuta',
            'yurgan_masofa': 'Yurgan masofasi (km)',
            'yoqilgi_turi': "Yoqilg'i turi",
            'uzatmalar_qutisi': 'Uzatmalar qutisi',
            'rangi': 'Rangi',
            'shahar': 'Shahar / Hudud',
            'telefon': 'Telefon raqam',
            'telegram': 'Telegram username',
            'rasm': 'Asosiy rasm',
            'tavsif': "Qo'shimcha tavsif",
        }
        widgets = {
            'marka': forms.TextInput(attrs={'placeholder': 'Masalan: Chevrolet, BMW, Kia'}),
            'model': forms.TextInput(attrs={'placeholder': 'Masalan: Malibu Premier, K5, M5'}),
            'yil': forms.NumberInput(attrs={'placeholder': '2023', 'min': 1950, 'max': 2030}),
            'narx': forms.NumberInput(attrs={'placeholder': '25000'}),
            'yurgan_masofa': forms.NumberInput(attrs={'placeholder': '45000'}),
            'yoqilgi_turi': forms.TextInput(attrs={'placeholder': 'Benzin, Elektr, Gibrid, Metan'}),
            'rangi': forms.TextInput(attrs={'placeholder': 'Qora, Oq, Kulrang'}),
            'shahar': forms.TextInput(attrs={'placeholder': 'Toshkent'}),
            'telefon': forms.TextInput(attrs={'placeholder': '+998 90 123 45 67'}),
            'telegram': forms.TextInput(attrs={'placeholder': '@username'}),
            'tavsif': forms.Textarea(attrs={'rows': 4, 'placeholder': "Avtomobil holati, komplektatsiyasi va qo'shimcha ma'lumotlar..."}),
        }


class ProfilForm(forms.Form):
    first_name = forms.CharField(label="Ism", max_length=150)
    last_name = forms.CharField(label="Familiya", max_length=150)
    email = forms.EmailField(label="Email")
    telefon = forms.CharField(label="Telefon raqam", max_length=20, required=False)
    telegram = forms.CharField(label="Telegram username", max_length=100, required=False)
    shahar = forms.CharField(label="Shahar / Hudud", max_length=100, required=False)

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user and not self.is_bound:
            profil, _ = FoydalanuvchiProfili.objects.get_or_create(user=user)
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['email'].initial = user.email
            self.fields['telefon'].initial = profil.telefon
            self.fields['telegram'].initial = profil.telegram
            self.fields['shahar'].initial = profil.shahar

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.user:
            qs = qs.exclude(pk=self.user.pk)
        if qs.exists():
            raise forms.ValidationError("Bu email boshqa hisobda allaqachon ro'yxatdan o'tgan.")
        return email

    def save(self):
        user = self.user
        user.first_name = self.cleaned_data['first_name'].strip()
        user.last_name = self.cleaned_data['last_name'].strip()
        user.email = self.cleaned_data['email'].strip().lower()
        user.save()

        profil, _ = FoydalanuvchiProfili.objects.get_or_create(user=user)
        profil.telefon = self.cleaned_data.get('telefon', '').strip()
        profil.telegram = self.cleaned_data.get('telegram', '').strip()
        profil.shahar = self.cleaned_data.get('shahar', '').strip() or 'Toshkent'
        profil.save()
        return user


class MijozRoyxatdanOtishForm(UserCreationForm):
    first_name = forms.CharField(label="Ism", max_length=150)
    last_name = forms.CharField(label="Familiya", max_length=150)
    email = forms.EmailField(label="Email")
    telefon = forms.CharField(
        label="Telefon raqam (ixtiyoriy)",
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '+998 90 123 45 67'})
    )

    class Meta:
        model = User
        fields = (
            'first_name',
            'last_name',
            'email',
            'telefon',
            'password1',
            'password2',
        )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Bu email bilan avval ro'yxatdan o'tilgan. Kirish sahifasidan kiring.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name'].strip()
        user.last_name = self.cleaned_data['last_name'].strip()
        user.email = self.cleaned_data['email'].strip().lower()

        username = user.email.split('@')[0] or 'user'
        base_username = username
        raqam = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{raqam}"
            raqam += 1
        user.username = username

        if commit:
            user.save()
            FoydalanuvchiProfili.objects.create(
                user=user,
                telefon=self.cleaned_data.get('telefon', '').strip()
            )
        return user


class EmailYokiUsernameAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="Email yoki foydalanuvchi nomi",
        widget=forms.TextInput(attrs={'autofocus': True, 'placeholder': 'email@example.com yoki username'})
    )

    def clean(self):
        login_id = self.cleaned_data.get('username', '').strip()
        if login_id and '@' in login_id:
            user_obj = User.objects.filter(email__iexact=login_id).order_by('id').first()
            if user_obj:
                self.cleaned_data['username'] = user_obj.username
        return super().clean()


class BuyurtmaForm(forms.Form):
    tolov_turi = forms.ChoiceField(
        label="To‘lov usulini tanlang",
        choices=Buyurtma.TOLOV_TURLARI,
        initial='visa',
        widget=forms.RadioSelect
    )
    xaridor_ismi = forms.CharField(
        label="Ism va familiyangiz",
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Ali Valiyev'})
    )
    xaridor_telefon = forms.CharField(
        label="Bog‘lanish uchun telefon raqam",
        max_length=20,
        widget=forms.TextInput(attrs={'placeholder': '+998 90 123 45 67'})
    )
    karta_raqami = forms.CharField(
        label="Demo karta raqami",
        max_length=25,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '4242 4242 4242 4242'})
    )
    karta_muddat = forms.CharField(
        label="Amal qilish muddati",
        max_length=7,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '12/28'})
    )
    karta_cvv = forms.CharField(
        label="CVV / CVC",
        max_length=4,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '123'})
    )
    muddat_oy = forms.ChoiceField(
        label="Bo‘lib to‘lash muddati",
        required=False,
        choices=[('12', '12 oy'), ('24', '24 oy'), ('36', '36 oy')],
        initial='24'
    )
    boshlangich_foiz = forms.ChoiceField(
        label="Boshlang‘ich to‘lov",
        required=False,
        choices=[('20', '20% boshlang‘ich'), ('30', '30% boshlang‘ich'), ('50', '50% boshlang‘ich')],
        initial='30'
    )
    izoh = forms.CharField(
        label="Qo‘shimcha izoh (ixtiyoriy)",
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Uchrashuv vaqti yoki boshqa istaklar...'})
    )

    def clean(self):
        cleaned = super().clean()
        tolov_turi = cleaned.get('tolov_turi')

        if tolov_turi in ('visa', 'karta'):
            raqamlar = ''.join(ch for ch in (cleaned.get('karta_raqami') or '') if ch.isdigit())
            if len(raqamlar) < 16:
                self.add_error('karta_raqami', "Demo karta raqami 16 ta raqamdan iborat bo‘lishi kerak.")
            else:
                cleaned['karta_oxirgi_4'] = raqamlar[-4:]

            muddat = (cleaned.get('karta_muddat') or '').strip()
            if len(muddat) < 4:
                self.add_error('karta_muddat', "Karta muddatini kiriting (masalan: 12/28).")

            if tolov_turi == 'visa':
                cvv = ''.join(ch for ch in (cleaned.get('karta_cvv') or '') if ch.isdigit())
                if len(cvv) < 3:
                    self.add_error('karta_cvv', "Visa/Mastercard uchun 3 xonali demo CVV kiriting.")
        else:
            cleaned['karta_oxirgi_4'] = ''

        return cleaned

