from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import EmailYokiUsernameAuthenticationForm

urlpatterns = [
    path('', views.avtomobillar_royxati, name='home'),
    path('avtomobillar/', views.avtomobillar_royxati, name='avtomobillar_royxati'),
    path('avtomobillar-listview/', views.AvtomobilListView.as_view(), name='avtomobillar_listview'),

    path('avtomobil/<int:id>/', views.avtomobil_detail, name='avtomobil_detail'),
    path('avtomobil/<int:id>/sotib-olish/', views.avtomobil_sotib_olish, name='avtomobil_sotib_olish'),
    path('buyurtma/<str:raqam>/', views.buyurtma_chek, name='buyurtma_chek'),
    path('buyurtma/<str:raqam>/tasdiqlash/', views.buyurtma_tasdiqlash, name='buyurtma_tasdiqlash'),
    path('buyurtma/<str:raqam>/bekor-qilish/', views.buyurtma_bekor_qilish, name='buyurtma_bekor_qilish'),
    path('buyurtma/<str:raqam>/oy-tolash/', views.buyurtma_oy_tolash, name='buyurtma_oy_tolash'),
    path('avtomobil-qoshish/', views.avtomobil_qoshish, name='avtomobil_qoshish'),
    path('avtomobil/<int:id>/tahrirlash/', views.avtomobil_tahrirlash, name='avtomobil_tahrirlash'),
    path('avtomobil/<int:id>/ochirish/', views.avtomobil_ochirish, name='avtomobil_ochirish'),
    path('avtomobil/<int:id>/holat/', views.avtomobil_holat, name='avtomobil_holat'),
    path('avtomobil/<int:id>/sevimli/', views.sevimli_almashtir, name='sevimli_almashtir'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('royxatdan-otish/', views.royxatdan_otish, name='royxatdan_otish'),
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='registration/login.html',
            authentication_form=EmailYokiUsernameAuthenticationForm,
            redirect_authenticated_user=True,
        ),
        name='login'
    ),
    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout'
    ),
]
