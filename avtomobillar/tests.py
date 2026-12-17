import io
import shutil
import tempfile
from PIL import Image
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Avtomobil, AvtomobilRasmi, Buyurtma, FoydalanuvchiProfili, Kategoriya, Sevimli

TEMP_MEDIA_ROOT = tempfile.mkdtemp()


def make_test_image(name='test.png'):
    buf = io.BytesIO()
    Image.new('RGB', (40, 30), color=(255, 255, 255)).save(buf, format='PNG')
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type='image/png')


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class AvtobozorFlowTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
    def setUp(self):
        self.kat_sedan = Kategoriya.objects.create(nomi='Sedan')
        self.kat_ev = Kategoriya.objects.create(nomi='Elektromobil')

        self.user1 = User.objects.create_user(
            username='ali',
            email='ali@example.com',
            password='Password123!',
            first_name='Ali',
            last_name='Valiyev',
        )
        FoydalanuvchiProfili.objects.create(user=self.user1, telefon='+998901112233', shahar='Toshkent')

        self.user2 = User.objects.create_user(
            username='vali',
            email='vali@example.com',
            password='Password123!',
        )

        self.car1 = Avtomobil.objects.create(
            egasi=self.user1,
            marka='Chevrolet',
            model='Malibu Premier',
            kategoriya=self.kat_sedan,
            yil=2022,
            narx=24000,
            valyuta='USD',
            shahar='Toshkent',
            holat='faol',
        )
        self.car_hidden = Avtomobil.objects.create(
            egasi=self.user1,
            marka='BYD',
            model='Han',
            kategoriya=self.kat_ev,
            yil=2024,
            narx=38000,
            valyuta='USD',
            shahar='Samarqand',
            holat='nofaol',
        )

    def test_public_catalog_and_filters(self):
        resp = self.client.get(reverse('avtomobillar_royxati'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Chevrolet Malibu Premier')
        self.assertNotContains(resp, 'BYD Han')

        resp_search = self.client.get(reverse('avtomobillar_royxati'), {'q': 'Malibu', 'kategoriya': self.kat_sedan.id})
        self.assertEqual(resp_search.status_code, 200)
        self.assertContains(resp_search, 'Chevrolet Malibu Premier')

        resp_empty = self.client.get(reverse('avtomobillar_royxati'), {'q': 'Porsche'})
        self.assertEqual(resp_empty.status_code, 200)
        self.assertNotContains(resp_empty, 'Chevrolet Malibu Premier')

    def test_detail_increments_views_for_visitors_only(self):
        url = reverse('avtomobil_detail', args=[self.car1.id])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.car1.refresh_from_db()
        self.assertEqual(self.car1.views_count, 1)

        self.client.force_login(self.user1)
        self.client.get(url)
        self.car1.refresh_from_db()
        self.assertEqual(self.car1.views_count, 1)

        # Hidden car returns 404 for another user
        self.client.force_login(self.user2)
        resp_hidden = self.client.get(reverse('avtomobil_detail', args=[self.car_hidden.id]))
        self.assertEqual(resp_hidden.status_code, 404)

    def test_signup_auto_login_and_redirects_to_dashboard(self):
        resp = self.client.post(reverse('royxatdan_otish'), {
            'first_name': 'Sardor',
            'last_name': 'Karimov',
            'email': 'sardor@example.com',
            'telefon': '+998907778899',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertRedirects(resp, reverse('dashboard'))
        new_user = User.objects.get(email='sardor@example.com')
        self.assertEqual(new_user.profil.telefon, '+998907778899')

    def test_login_with_email_redirects_to_dashboard(self):
        resp = self.client.post(reverse('login'), {
            'username': 'ali@example.com',
            'password': 'Password123!',
        })
        self.assertRedirects(resp, reverse('dashboard'))

    def test_dashboard_requires_login_and_updates_profile(self):
        resp_anon = self.client.get(reverse('dashboard'))
        self.assertEqual(resp_anon.status_code, 302)

        self.client.force_login(self.user1)
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Chevrolet Malibu Premier')

        resp_post = self.client.post(reverse('dashboard'), {
            'first_name': 'Ali',
            'last_name': 'Valiyev',
            'email': 'ali@example.com',
            'telefon': '+998909998877',
            'telegram': '@aliv',
            'shahar': 'Buxoro',
        })
        self.assertRedirects(resp_post, reverse('dashboard'))
        self.user1.profil.refresh_from_db()
        self.assertEqual(self.user1.profil.shahar, 'Buxoro')
        self.assertEqual(self.user1.profil.telegram, '@aliv')

    def test_create_edit_status_and_delete_car_with_ownership(self):
        self.client.force_login(self.user1)

        resp_create = self.client.post(reverse('avtomobil_qoshish'), {
            'marka': 'Kia',
            'model': 'K5',
            'kategoriya': self.kat_sedan.id,
            'yil': 2023,
            'narx': '31000',
            'valyuta': 'USD',
            'shahar': 'Toshkent',
            'rasm': make_test_image('main.png'),
            'galereya': [make_test_image('g1.png'), make_test_image('g2.png')],
        })
        self.assertRedirects(resp_create, reverse('dashboard'))
        kia = Avtomobil.objects.get(marka='Kia', model='K5')
        self.assertEqual(kia.egasi, self.user1)
        self.assertEqual(kia.rasmlar.count(), 2)

        # User2 cannot edit or delete user1's car
        self.client.force_login(self.user2)
        resp_forbidden_edit = self.client.post(reverse('avtomobil_tahrirlash', args=[kia.id]), {
            'marka': 'Hacked',
            'model': 'Car',
            'yil': 2020,
            'narx': '100',
            'valyuta': 'USD',
        })
        self.assertRedirects(resp_forbidden_edit, reverse('dashboard'))
        kia.refresh_from_db()
        self.assertEqual(kia.marka, 'Kia')

        resp_forbidden_del = self.client.post(reverse('avtomobil_ochirish', args=[kia.id]))
        self.assertRedirects(resp_forbidden_del, reverse('dashboard'))
        self.assertTrue(Avtomobil.objects.filter(id=kia.id).exists())

        # Owner can update status, edit, and delete
        self.client.force_login(self.user1)
        resp_status = self.client.post(reverse('avtomobil_holat', args=[kia.id]), {'holat': 'sotildi'})
        self.assertRedirects(resp_status, reverse('dashboard'))
        kia.refresh_from_db()
        self.assertEqual(kia.holat, 'sotildi')

        resp_del = self.client.post(reverse('avtomobil_ochirish', args=[kia.id]))
        self.assertRedirects(resp_del, reverse('dashboard'))
        self.assertFalse(Avtomobil.objects.filter(id=kia.id).exists())

    def test_favorite_toggle(self):
        self.client.force_login(self.user2)
        resp = self.client.post(reverse('sevimli_almashtir', args=[self.car1.id]), {'next': reverse('dashboard')})
        self.assertRedirects(resp, reverse('dashboard'))
        self.assertTrue(Sevimli.objects.filter(user=self.user2, avtomobil=self.car1).exists())

        self.client.post(reverse('sevimli_almashtir', args=[self.car1.id]), {'next': reverse('dashboard')})
        self.assertFalse(Sevimli.objects.filter(user=self.user2, avtomobil=self.car1).exists())

    def test_owner_cannot_buy_own_car(self):
        self.client.force_login(self.user1)
        resp = self.client.get(reverse('avtomobil_sotib_olish', args=[self.car1.id]))
        self.assertRedirects(resp, reverse('avtomobil_detail', args=[self.car1.id]))

    def test_buy_car_with_visa_removes_from_listings_and_creates_receipt(self):
        self.client.force_login(self.user2)
        Sevimli.objects.create(user=self.user2, avtomobil=self.car1)

        resp_get = self.client.get(reverse('avtomobil_sotib_olish', args=[self.car1.id]))
        self.assertEqual(resp_get.status_code, 200)

        resp_post = self.client.post(reverse('avtomobil_sotib_olish', args=[self.car1.id]), {
            'tolov_turi': 'visa',
            'xaridor_ismi': 'Vali Olimov',
            'xaridor_telefon': '+998901234567',
            'karta_raqami': '4242 4242 4242 4242',
            'karta_muddat': '12/28',
            'karta_cvv': '123',
        })
        buyurtma = Buyurtma.objects.get(avtomobil=self.car1)
        self.assertRedirects(resp_post, reverse('buyurtma_chek', args=[buyurtma.buyurtma_raqami]))
        self.assertEqual(buyurtma.tolov_holati, 'tolangan')
        self.assertEqual(buyurtma.karta_oxirgi_4, '4242')

        self.car1.refresh_from_db()
        self.assertEqual(self.car1.holat, 'sotildi')
        self.assertFalse(Sevimli.objects.filter(avtomobil=self.car1).exists())

        # Purchased car disappears from public listings
        resp_list = self.client.get(reverse('avtomobillar_royxati'))
        self.assertNotContains(resp_list, 'Chevrolet Malibu Premier')

        # Unrelated user cannot view sold car detail or buy it again
        self.client.logout()
        resp_detail_anon = self.client.get(reverse('avtomobil_detail', args=[self.car1.id]))
        self.assertEqual(resp_detail_anon.status_code, 404)

        # Buyer sees purchase in dashboard and receipt
        self.client.force_login(self.user2)
        resp_dash = self.client.get(reverse('dashboard'))
        self.assertContains(resp_dash, buyurtma.buyurtma_raqami)
        resp_buy_again = self.client.get(reverse('avtomobil_sotib_olish', args=[self.car1.id]))
        self.assertRedirects(resp_buy_again, reverse('avtomobillar_royxati'))

    def test_buy_car_with_naqd_and_nasiya(self):
        car_naqd = Avtomobil.objects.create(
            egasi=self.user1,
            marka='Kia',
            model='K5',
            kategoriya=self.kat_sedan,
            yil=2023,
            narx=30000,
            valyuta='USD',
            holat='faol',
        )
        self.client.force_login(self.user2)
        resp_naqd = self.client.post(reverse('avtomobil_sotib_olish', args=[car_naqd.id]), {
            'tolov_turi': 'naqd',
            'xaridor_ismi': 'Vali Olimov',
            'xaridor_telefon': '+998901234567',
        })
        b_naqd = Buyurtma.objects.get(avtomobil=car_naqd)
        self.assertRedirects(resp_naqd, reverse('buyurtma_chek', args=[b_naqd.buyurtma_raqami]))
        self.assertEqual(b_naqd.tolov_holati, 'kutilmoqda')

        car_nasiya = Avtomobil.objects.create(
            egasi=self.user1,
            marka='BYD',
            model='Song Plus',
            kategoriya=self.kat_ev,
            yil=2024,
            narx=30000,
            valyuta='USD',
            holat='faol',
        )
        resp_nasiya = self.client.post(reverse('avtomobil_sotib_olish', args=[car_nasiya.id]), {
            'tolov_turi': 'nasiya',
            'xaridor_ismi': 'Vali Olimov',
            'xaridor_telefon': '+998901234567',
            'boshlangich_foiz': '20',
            'muddat_oy': '24',
        })
        b_nasiya = Buyurtma.objects.get(avtomobil=car_nasiya)
        self.assertRedirects(resp_nasiya, reverse('buyurtma_chek', args=[b_nasiya.buyurtma_raqami]))
        self.assertEqual(float(b_nasiya.boshlangich_tolov), 6000.0)
        self.assertEqual(b_nasiya.muddat_oy, 24)
        self.assertEqual(float(b_nasiya.oylik_tolov), 1000.0)
        self.assertIsNotNone(b_nasiya.keyingi_tolov_sanasi)
        self.assertEqual(len(b_nasiya.tolov_jadvali), 24)

        resp_dash = self.client.get(reverse('dashboard'))
        self.assertContains(resp_dash, 'Navbatdagi to‘lov:')
        self.assertContains(resp_dash, '$ 1 000')
        self.assertContains(resp_dash, b_nasiya.keyingi_tolov_sanasi.strftime('%d.%m.%Y'))

        # Admin confirms installment order, then buyer marks 1st month paid
        admin_user = User.objects.create_superuser(username='admin_nasiya', email='admn@example.com', password='Password123!')
        self.client.force_login(admin_user)
        self.client.post(reverse('buyurtma_tasdiqlash', args=[b_nasiya.buyurtma_raqami]))
        b_nasiya.refresh_from_db()
        self.assertEqual(b_nasiya.tolov_holati, 'tolangan')

        self.client.force_login(self.user2)
        resp_pay = self.client.post(reverse('buyurtma_oy_tolash', args=[b_nasiya.buyurtma_raqami]))
        self.assertRedirects(resp_pay, reverse('dashboard'))
        b_nasiya.refresh_from_db()
        self.assertEqual(b_nasiya.tolangan_oylar, 1)
        self.assertEqual(b_nasiya.keyingi_oy_raqami, 2)
        self.assertEqual(float(b_nasiya.qoldiq_summa), 23000.0)

    def test_seller_and_staff_can_confirm_or_cancel_pending_order(self):
        car = Avtomobil.objects.create(
            egasi=None,
            marka='BMW',
            model='X5',
            kategoriya=self.kat_sedan,
            yil=2022,
            narx=70000,
            valyuta='USD',
            holat='faol',
        )
        self.client.force_login(self.user2)
        self.client.post(reverse('avtomobil_sotib_olish', args=[car.id]), {
            'tolov_turi': 'naqd',
            'xaridor_ismi': 'Vali',
            'xaridor_telefon': '+998901234567',
        })
        buyurtma = Buyurtma.objects.get(avtomobil=car)

        # Buyer cannot confirm their own pending order
        self.client.post(reverse('buyurtma_tasdiqlash', args=[buyurtma.buyurtma_raqami]))
        buyurtma.refresh_from_db()
        self.assertEqual(buyurtma.tolov_holati, 'kutilmoqda')

        # Staff/superadmin can see and confirm it in dashboard
        admin_user = User.objects.create_superuser(username='boss', email='boss@example.com', password='Password123!')
        self.client.force_login(admin_user)
        resp_dash = self.client.get(reverse('dashboard'))
        self.assertContains(resp_dash, buyurtma.buyurtma_raqami)

        self.client.post(reverse('buyurtma_tasdiqlash', args=[buyurtma.buyurtma_raqami]))
        buyurtma.refresh_from_db()
        self.assertEqual(buyurtma.tolov_holati, 'tolangan')

        # Cancel returns car back to active listings
        self.client.post(reverse('buyurtma_bekor_qilish', args=[buyurtma.buyurtma_raqami]))
        self.assertFalse(Buyurtma.objects.filter(pk=buyurtma.pk).exists())
        car.refresh_from_db()
        self.assertEqual(car.holat, 'faol')


