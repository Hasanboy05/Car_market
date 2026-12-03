
from django import forms
from .models import Avtomobil
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class AvtomobilForm(forms.ModelForm):

    class Meta:
        model = Avtomobil

        fields = [
            'marka',
            'kategoriya',
            'yil',
            'narx',
            'valyuta',
            'rasm',
            'yurgan_masofa',
            'yoqilgi_turi',
            'rangi',
            'telefon',
            'telegram',
        ]





class MijozRoyxatdanOtishForm(UserCreationForm):
    first_name = forms.CharField(
        label="Ism",
        max_length=150
    )

    last_name = forms.CharField(
        label="Familiya",
        max_length=150
    )

    email = forms.EmailField(
        label="Email"
    )

    class Meta:
        model = User
        fields = (
            'first_name',
            'last_name',
            'email',
            'password1',
            'password2',
        )

    def save(self, commit=True):
        user = super().save(commit=False)

        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']

        # Username avtomatik yaratiladi
        username = self.cleaned_data['email'].split('@')[0]
        base_username = username
        raqam = 1

        while User.objects.filter(username=username).exists():
            username = f"{base_username}{raqam}"
            raqam += 1

        user.username = username

        if commit:
            user.save()

        return user

