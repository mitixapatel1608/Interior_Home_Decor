from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password, check_password
from .models import registermodel, packages, Packagecategory, CartItem, LoginRecord, contact, review, AIRoomDesign

class InteriorlyFeatureTests(TestCase):
    def setUp(self):
        self.customer=registermodel.objects.create(fullname='Test Customer',email='customer@example.com',password=make_password('ExamplePass123'),phone=1234567890,Role='Client')
        self.designer=registermodel.objects.create(fullname='Test Designer',email='designer@example.com',password=make_password('ExamplePass123'),phone=1234567891,Role='Designer')
        self.pkg=packages.objects.create(Designer_Name='Test Designer',package_type=Packagecategory.objects.create(Packcatname='Residential'),package_design_style='Modern',package_category='Living Room',BhkType='2BHK',package_price=1000,time_duration='2 weeks',package_desc='Test',package_img='photos/demo.jpg',ExtraServices=['Lighting Design'],Designerid=self.designer)
    def login_as(self,account):
        return self.client.post('/checklogindata',{'email':account.email,'password':'ExamplePass123'})
    def test_signup_login_and_cart(self):
        self.assertEqual(self.client.post('/fetchregisterdata',{'fullname':'New Customer','email':'new@example.com','password':'ExamplePass123','confirmpassword':'ExamplePass123','phone':'1234567890','role':'Client'}).status_code,302)
        self.assertTrue(check_password('ExamplePass123',registermodel.objects.get(email='new@example.com').password))
        self.assertEqual(self.login_as(self.customer).status_code,302)
        self.assertTrue(LoginRecord.objects.filter(account=self.customer).exists())
        url=reverse('cart_add',args=[self.pkg.pk])
        self.assertEqual(self.client.get(url).status_code,405)
        self.client.post(url)
        self.client.post(url)
        item=CartItem.objects.get(customer=self.customer,package=self.pkg)
        self.assertEqual(item.quantity,2)
        self.assertEqual(self.client.get(reverse('cart')).status_code,200)
        self.client.post(reverse('cart_update',args=[item.pk]),{'quantity':3})
        item.refresh_from_db()
        self.assertEqual(item.quantity,3)
        self.assertEqual(item.subtotal,3000)
        self.client.post(reverse('cart_remove',args=[item.pk]))
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())
    def test_role_and_cart_ownership(self):
        item=CartItem.objects.create(customer=self.customer,package=self.pkg)
        other=registermodel.objects.create(fullname='Other',email='other@example.com',password=make_password('ExamplePass123'),phone=1234567890,Role='Client')
        self.login_as(other)
        self.assertEqual(self.client.post(reverse('cart_remove',args=[item.pk])).status_code,404)
        self.client.get('/logout')
        self.login_as(self.designer)
        self.assertEqual(self.client.post(reverse('cart_add',args=[self.pkg.pk])).status_code,403)
        self.assertEqual(self.client.get(reverse('custom_admin:dashboard')).status_code,302)
    def test_admin_management(self):
        staff=User.objects.create_superuser('testadmin','admin@example.com','ExamplePass123')
        self.client.force_login(staff)
        self.assertEqual(self.client.get(reverse('custom_admin:dashboard')).status_code,200)
        for key in ['customer-login','designer-login','registermodel','portfolio','packages','contact','review','cartitem','airoomdesign']:
            self.assertEqual(self.client.get(reverse('custom_admin:model_list',args=[key])).status_code,200)
        self.assertEqual(self.client.post(reverse('custom_admin:record_add',args=['registermodel']),{'fullname':'Admin Created','email':'created@example.com','password':'ExamplePass123','phone':'1234567890','Role':'Client'}).status_code,302)
        account=registermodel.objects.get(email='created@example.com')
        self.assertTrue(check_password('ExamplePass123',account.password))
        url=reverse('custom_admin:record_edit',args=['registermodel',account.pk])
        self.assertEqual(self.client.post(url,{'fullname':'Edited','email':account.email,'password':'','phone':'1234567890','Role':'Client'}).status_code,302)
        account.refresh_from_db()
        self.assertEqual(account.fullname,'Edited')
        self.assertTrue(check_password('ExamplePass123',account.password))
        self.client.post(reverse('custom_admin:record_delete',args=['registermodel',account.pk]))
        self.assertFalse(registermodel.objects.filter(pk=account.pk).exists())
    def test_contact_review_records(self):
        self.login_as(self.customer)
        self.client.post('/fetchcontactdata',{'name':'Test','email':'customer@example.com','subject':'Question','mno':'1234567890','message':'Hello'})
        self.assertTrue(contact.objects.filter(client_id=self.customer).exists())
        self.client.post('/fetchratingpagedata',{'star':5,'review':'Great'})
        self.assertTrue(review.objects.filter(client_id=self.customer,star=5).exists())
