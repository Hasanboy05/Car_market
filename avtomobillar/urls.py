
from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    # Bosh sahifa
    path('', views.avtomobillar_royxati, name='home'),

    path('avtomobillar/', views.avtomobillar_royxati, name='avtomobillar_royxati'),

    path('avtomobillar-listview/', views.AvtomobilListView.as_view(), name='avtomobillar_listview'),

    path('avtomobil/<int:id>/', views.avtomobil_detail, name='avtomobil_detail'),

    path('avtomobil-qoshish/', views.avtomobil_qoshish, name='avtomobil_qoshish'),

    # Ro'yxatdan o'tish
    path('royxatdan-otish/', views.royxatdan_otish, name='royxatdan_otish'),

    # Login va Logout
    path(
        'login/',
        auth_views.LoginView.as_view(template_name='registration/login.html'),
        name='login'
    ),
    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout'
    ),
]
