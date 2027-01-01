from django.contrib import messages
import razorpay
from django.conf import settings
from calendar import month
from os import remove
from django.http import request
from django.shortcuts import render, redirect, get_object_or_404
from .models import *
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from datetime import timedelta
import random
import secrets
import base64
from django.db.models import Max
from django.core.files.base import ContentFile
from .ai_service import generate_room_design
from django.db.models import Q
from django.contrib.auth import login, logout as auth_logout
from django.views.decorators.http import require_POST
from django.db import transaction, IntegrityError
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from .cart_views import customer_required, designer_required, role_required
from django.contrib.auth.models import User

def base():
    packages = Packagecategory.objects.all()
    portfolio = Portfoliocategory.objects.all()
    context = {
        "package": packages,
        "portfolio": portfolio
    }
    return context


# Create your views here.
def registerpage(request):
    context = base()
    print(context)
    return render(request, "Register.html", context)


@require_POST
def fetchregisterdata(request):
    fullname = request.POST.get('fullname','').strip()
    email = request.POST.get('email','').strip().lower()
    password = request.POST.get('password','')
    phone = request.POST.get('phone','')
    role = request.POST.get('role','')
    try:
        validate_email(email)
        if not fullname or len(fullname)>20 or len(password)<8 or password != request.POST.get('confirmpassword') or role not in ('Client','Designer') or not phone.isdigit() or len(phone)>15:
            raise ValidationError('Check your name, phone, role and matching password (at least 8 characters).')
        if registermodel.objects.filter(email__iexact=email).exists():
            raise ValidationError('This email is already registered.')
        from django.forms import ImageField
        image = ImageField(required=False).clean(request.FILES.get('Identy_Card'))
        registermodel.objects.create(fullname=fullname,email=email,password=make_password(password),phone=int(phone),Role=role,Identy_Card=image or '')
    except (ValidationError,IntegrityError) as exc:
        messages.error(request, ' '.join(exc.messages) if isinstance(exc,ValidationError) else 'This email is already registered.')
        return render(request,'Register.html',base())
    messages.success(request,'Account created. Please sign in.')
    return redirect('login')

def loginpage(request):
    context = base()
    print(context)
    return render(request, "login.html", context)


# register and login is same or not check to email and password
from django.contrib.auth.hashers import check_password

@require_POST
def checklogindata(request):
    email = request.POST.get('email','').strip()
    password = request.POST.get('password','')
    account = registermodel.objects.filter(email__iexact=email).first()
    if not account or not check_password(password,account.password):
        messages.error(request,'Invalid email or password')
        return render(request,'login.html',base())
    role = account.Role.strip().lower()
    # Privileged login must use Django's own staff credentials.
    if role not in ('client','customer','designer'):
        messages.error(request,'Use the dedicated staff login at /admin/login/.')
        return redirect('/admin/login/')
    user,created = User.objects.get_or_create(username=account.email,defaults={'email':account.email,'first_name':account.fullname})
    if user.is_staff or user.is_superuser or not user.is_active:
        messages.error(request,'This account cannot use the customer login.')
        return redirect('login')
    login(request,user)
    request.session.update({'log_id':account.pk,'log_name':account.fullname,'log_email':account.email,'log_role':'Designer' if role=='designer' else 'Client'})
    LoginRecord.objects.create(account=account,email=account.email,role=account.Role)
    return redirect('showportfolio')

def logout(request):
    auth_logout(request)
    return redirect('/')

def indexpage(request):
    context = base()
    print(context)
    return render(request, "index.html", context)


def aboutpage(request):
    context = base()
    print(context)
    return render(request, "about.html", context)


def Residentialpage(request):
    context = base()
    print(context)
    return render(request, "Residential.html", context)


def Commercialpage(request):
    context = base()
    print(context)
    return render(request, "Commercial.html", context)


@designer_required
def addportfoliopage(request):
    context = base()
    print(context)
    return render(request, "addportfolio.html", context)


@designer_required
@require_POST
def fetchportfoliodata(request):
    # fetch portfolio data
    Designer_Name = request.POST.get("Designer_Name")
    aboutyourself = request.POST.get("about")
    designstyle = request.POST.get("Design_style")
    designerskill = request.POST.get("skills")
    experience = request.POST.get("experience")
    sampleimage = request.FILES["work-upload"]

    # fetch sellerid from session variable
    Designerid = request.session["log_id"]

    # print portfolio data
    print("desinger name=", Designer_Name)
    print("aboutyourself=", aboutyourself)
    print("designstyle=", designstyle)
    print("category=", category)
    print("designerskill=", designerskill)
    print("experience=", experience)
    print("sampleimages", sampleimage)

    # query to store data into portfolio model

    insertquery = portfolio(Designer_Name=Designer_Name, aboutyourself=aboutyourself,
                            designstyle=Portfoliocategory(id=designstyle),
                            designerskill=designerskill, experience=experience, sampleimage=sampleimage,
                            Designerid=registermodel(id=Designerid))
    insertquery.save()
    messages.success(request, "Portfolio added successfully")

    print("success")

    return redirect("/manageportfolio")


@designer_required
def edit_portfolio(request, portfolio_id):
    edit_portfolio = get_object_or_404(portfolio, id=portfolio_id, Designerid=request.account)

    # Fetch all portfolio categories for dropdowns
    design_styles = Portfoliocategory.objects.all()

    return render(request, "editportfolio.html", {
        "edit_portfolio": edit_portfolio,
        "design_styles": design_styles,
    })


@designer_required
@require_POST
def update_portfolio(request, portfolio_id):
    edit_portfolio = get_object_or_404(portfolio, id=portfolio_id, Designerid=request.account)

    if request.method == "POST":
        edit_portfolio.Designer_Name = request.POST.get("Designer_Name")
        edit_portfolio.aboutyourself = request.POST.get("about")
        edit_portfolio.designstyle = Portfoliocategory.objects.get(id=request.POST.get("Design_style"))
        
        edit_portfolio.designerskill = request.POST.get("skills")
        edit_portfolio.experience = request.POST.get("experience")

        # If a new image is uploaded, update it
        if "work-upload" in request.FILES:
            edit_portfolio.sampleimage = request.FILES["work-upload"]

        edit_portfolio.save()
        messages.success(request, "Portfolio updated successfully!")

        return redirect(manageportfoliopage)

    return render(request, "editportfolio.html", {"edit_portfolio": edit_portfolio})


def showportfoliopage(request):
    # fetch portfolio data
    fetchportfolio = portfolio.objects.all()
    context = base()
    context.update({
        "Portfolio": fetchportfolio,
    })
    return render(request, "showportfolio.html", context)


def singleportfoliopage(request, id):
    # query to fetch single product data

    singledata = get_object_or_404(portfolio,id=id)
    fetchdata = category.objects.all()
    context = base()
    context.update({
        "data": singledata,
        "category": fetchdata,
    })
    return render(request, "singleportfolio.html", context)


def categorywiseportfolio(request, id):
    fetchdata = portfolio.objects.filter(designstyle=id)
    fetchcatdata = category.objects.all()
    context = base()
    context.update({
        "data": fetchdata,
        "category": fetchcatdata,
    })
    return render(request, "categorywiseprotfolio.html", context)


@designer_required
def manageportfoliopage(request):
    designer_id_loggedin = request.session["log_id"]
    fetchdata = portfolio.objects.filter(Designerid=designer_id_loggedin)
    context = {
        "data": fetchdata,
    }
    return render(request, "manageportfolio.html", context)


@designer_required
@require_POST
def deleteportfolio(request, id):
    context = base()
    print(context)
    print(id)

    # delete from portfolio where id=id
    get_object_or_404(portfolio,id=id,Designerid=request.account).delete()

    messages.success(request, "Portfolio deleted successfully.")
    return redirect("/manageportfolio")


@designer_required
def addpackagepage(request):
    context = base()
    return render(request, "addpackage.html", context)


@designer_required
@require_POST
def fetchpackagedata(request):  # insert data into  packagemodel
    # fetch package data
    context = base()
    Designer_Name = request.POST.get("Designer_Name")
    packagetype = request.POST.get("Package-type")
    designstyle = request.POST.get("Design_style")
    packagecategory = request.POST.get("category")
    BhkType = request.POST.get("bhkType")
    price = request.POST.get("price")
    timeduration = request.POST.get("duration")
    desc = request.POST.get("Package-desc")
    packageimg = request.FILES["Package-Images"]
    ExtraServices = request.POST.getlist("services[]")

    # fetch sellerid from session variable
    Designerid = request.session["log_id"]

    # print package data
    print("Designer Name", Designer_Name)
    print("packagetype=", packagetype)
    print("pakage design style=", designstyle)
    print("package category =", packagecategory)
    print("bhkType=", BhkType)
    print("price=", price)
    print("Time Duration=", timeduration)
    print("description=", desc)
    print("package image=", packageimg)
    print("services", ExtraServices)

    # query to store data into package model
    insertquery = packages(Designer_Name=Designer_Name, package_type=Packagecategory(id=packagetype),
                           package_design_style=designstyle, package_category=packagecategory, BhkType=BhkType,
                           package_price=price, time_duration=timeduration, package_desc=desc, package_img=packageimg,
                           ExtraServices=ExtraServices, Designerid=registermodel(id=Designerid))
    insertquery.save()
    messages.success(request, "Package added successfully")

    print("data is inserted ")
    return render(request, "addpackage.html", context)


@designer_required
def mypackages(request):
    uid = request.session["log_id"]
    # fetch package data
    context = base()
    fetchpackages = packages.objects.filter(Designerid=uid)  # package is a model name

    context.update({
        "packages": fetchpackages,
        # "category": fetchcategory,
    })

    return render(request, "showpackage.html", context)


@designer_required
def myportfolios(request):
    uid = request.session["log_id"]
    # fetch package data
    context = base()
    fetchpackages = portfolio.objects.filter(Designerid=uid)  # package is a model name

    context.update({
        "Portfolio": fetchpackages,
    })

    return render(request, "showportfolio.html", context)


def showpackage(request):
    # fetch package data
    context = base()
    fetchpackages = packages.objects.all()  # package is a model name
    # fetchcategory = category.objects.all()
    context.update({
        "packages": fetchpackages,
        # "category": fetchcategory,
    })

    return render(request, "showpackage.html", context)






def singlepackagepage(request, id):
    context = base()
    # quary to fetch single package data
    singledata = get_object_or_404(packages,id=id)  # package is a model name and id is required in a any one package differt id's are there
    fetchdata = category.objects.all()
    context.update({
        "data": singledata,
        "category": fetchdata,
    })
    print(context)
    return render(request, "singlepackage.html", context)


def categorywisepackagepage(request, id):
    # Quary to fetch products according to category
    fetchdata = packages.objects.filter(package_type=id)
    fetchcatdata = Packagecategory.objects.all()
    context = base()
    context.update({
        "data": fetchdata,
        "category": fetchcatdata,
    })
    return render(request, "categorywisepackage.html", context)


@designer_required
def managepackagepage(request):
    designer_id_loggedin = request.session["log_id"]

    fetchdata = packages.objects.filter(Designerid=designer_id_loggedin)
    context = {
        "data": fetchdata,
    }
    return render(request, "managepackage.html", context)


@designer_required
@require_POST
def deletepackage(request, id):
    context = base()
    print(context)
    print(id)

    # delete from package where id=id
    get_object_or_404(packages,id=id,Designerid=request.account).delete()

    messages.success(request, "Package deleted successfully.")
    return redirect("/managepackage")


@customer_required
def bookingpage(request, pack_id):
    context = base()
    packagesdetails = get_object_or_404(packages,id=pack_id)
    context.update({
        "data": packagesdetails,
        "quantity": (CartItem.objects.filter(customer=request.account,package=packagesdetails).values_list("quantity",flat=True).first() or 1) if request.GET.get("cart")=="1" else 1
    })
    print(context)
    return render(request, "booking.html", context)



# Initialize Razorpay client
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)) if settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET else None


@customer_required
@require_POST
def featchbooking(request):
    from decimal import Decimal, InvalidOperation
    from django.utils.dateparse import parse_datetime
    package=get_object_or_404(packages,pk=request.POST.get('package_id'))
    if razorpay_client is None:
        messages.error(request,'Payment is not configured. Your cart is unchanged.')
        return redirect('cart')
    prices={'Color Combination':500,'WallPaper':700,'POP Design':1000,'Wardrobe Furniture':1500,'Lighting Design':800,'Space Planning':1200}
    try:
        services=list(dict.fromkeys(request.POST.getlist('services')))
        if any(x not in prices for x in services): raise ValueError
        qty=int(request.POST.get('quantity',1))
        if not 1<=qty<=99: raise ValueError
        if qty!=1 and not CartItem.objects.filter(customer=request.account,package=package,quantity=qty).exists(): raise ValueError
        when=parse_datetime(request.POST.get('date',''))
        size=Decimal(request.POST.get('propertySize',''))
        location=request.POST.get('location','').strip()
        bhk=request.POST.get('bhkType','').strip()
        if not when or not size.is_finite() or size<=0 or not location or not bhk: raise ValueError
        total=(Decimal(str(package.package_price))*qty+sum(prices[x] for x in services)).quantize(Decimal('0.01'))
        if not total.is_finite() or total<=0: raise ValueError
        half=(total/2).quantize(Decimal('0.01'))
    except (ValueError,TypeError,InvalidOperation):
        messages.error(request,'Please enter valid booking details.')
        return redirect('/booking/'+str(package.pk))
    try:
        with transaction.atomic():
            obj=booking.objects.create(Client_Name=request.account.fullname,package_type=str(package.package_type or ''),design_style=package.package_design_style,package_category=package.package_category,quantity=qty,totalamount=total,date_time=when,location=location,BHKType=bhk,propertySize=size,Time_duration=package.time_duration,requirement=request.POST.get('requirement',''),status='Pending',services=services,package_id=package,client_id=request.account,Designerid=package.Designerid)
            order=razorpay_client.order.create({'amount':int(half*100),'currency':'INR','receipt':str(obj.pk),'payment_capture':1})
            Payment.objects.create(booking=obj,razorpay_order_id=order['id'],amount=half,status='Pending')
    except Exception:
        messages.error(request,'Could not start payment. Please try again.')
        return redirect('/booking/'+str(package.pk))
    return redirect('payment_page',order_id=order['id'])

@customer_required
def payment_history(request):
    context = base()
    payments = Payment.objects.filter(booking__client_id=request.account)  # Filter payments for this user
    context.update({'payments': payments})
    return render(request, 'paymenthistory.html', context)


@customer_required
def managebookingpage(request):
    context = base()

    fetchdata = booking.objects.filter(client_id=request.account)
    print(fetchdata)
    context.update({
        "data": fetchdata,
    })

    return render(request, "managebooking.html", context)


@designer_required
def desmanagebookingpage(request):
    context = base()
    client_id_loggedin = request.session["log_id"]
    fetchdata = booking.objects.filter(package_id__Designerid__id=client_id_loggedin)
    print(fetchdata)
    context = {
        "data": fetchdata,
    }

    return render(request, "managebooking.html", context)


@customer_required
@require_POST
def insertintobooking(request):
    from .cart_views import cart_add
    package = get_object_or_404(packages,pk=request.POST.get('package_id'))
    return cart_add(request,package.pk)

def showbooking(request):
    client_id = request.session["log_id"]
    fetchdata = booking.objects.filter(client_id=client_id)
    context = {
        "data": fetchdata,
    }

    return render(request, "booking.html", context)


@role_required('client','customer','designer')
@require_POST
def cancelbooking(request,id):
    qs = booking.objects.filter(package_id__Designerid=request.account) if request.account.Role.lower()=='designer' else booking.objects.filter(client_id=request.account)
    obj=get_object_or_404(qs,pk=id)
    if obj.status.lower()=='pending':
        obj.status='canceled'
        obj.save(update_fields=['status'])
    return redirect('/managebookings' if request.account.Role.lower()=='designer' else '/managebooking')

def contactpage(request):
    context = base()
    print(context)
    return render(request, "contact.html", context)


@require_POST
def fetchcontactdata(request):
    from django import forms
    class ContactForm(forms.ModelForm):
        class Meta:
            model=contact
            fields=['name','email','subject','phone_number','message']
    data=request.POST.copy()
    data['phone_number']=data.get('mno','')
    form=ContactForm(data)
    if form.is_valid():
        obj=form.save(commit=False)
        account=registermodel.objects.filter(pk=request.session.get('log_id')).first()
        if account:
            if account.Role.lower()=='designer': obj.Designerid=account
            else: obj.client_id=account
        obj.save()
        messages.success(request,'Contact message submitted.')
        return redirect('/contact')
    messages.error(request,'Please enter valid contact details.')
    return render(request,'contact.html',base())

def full_image_view(request, package_id):
    context = base()
    print(context)
    package = get_object_or_404(packages, id=package_id)  # Correct way to fetch the package
    return render(request, 'full_image.html', {**context,'package': package})  # Use singular name


@customer_required
def reviewpage(request):
    context = base()
    print(context)
    return render(request, "Review.html",context)


@customer_required
@require_POST
def fetchreviewdata(request):
    try:
        star=int(request.POST.get('star',''))
        text=request.POST.get('review','').strip()
        if not 1<=star<=5 or not text: raise ValueError
    except ValueError:
        messages.error(request,'Enter a review and choose 1 to 5 stars.')
        return redirect('/Review')
    review.objects.create(name=request.account.fullname,star=star,review=text,client_id=request.account)
    messages.success(request,'Review submitted successfully!')
    return redirect('/Review')

@customer_required
def managereviewpage(request):
    client_id_loggedin = request.session["log_id"]
    fetchdata = review.objects.filter(client_id=client_id_loggedin)
    context = {
        "data": fetchdata,
    }

    return render(request, "managereview.html", context)


def thankyoupage(request):
    context = base()
    print(context)
    return render(request, "thankyoupage.html")


from django.http import JsonResponse


@customer_required
@require_POST
def payment_success(request):
    if razorpay_client is None: return JsonResponse({'error':'Payment not configured'},status=503)
    params={key:request.POST.get(key,'') for key in ('razorpay_order_id','razorpay_payment_id','razorpay_signature')}
    if not all(params.values()): return JsonResponse({'error':'Missing payment details'},status=400)
    try:
        razorpay_client.utility.verify_payment_signature(params)
        with transaction.atomic():
            payment=Payment.objects.select_for_update().get(razorpay_order_id=params['razorpay_order_id'],booking__client_id=request.account)
            if payment.status!='Completed':
                payment.razorpay_payment_id=params['razorpay_payment_id']
                payment.razorpay_signature=params['razorpay_signature']
                payment.status='Completed'
                payment.save()
                payment.booking.status='Confirmed'
                payment.booking.save(update_fields=['status'])
                CartItem.objects.filter(customer=request.account,package=payment.booking.package_id,quantity=payment.booking.quantity).delete()
    except Exception:
        return JsonResponse({'error':'Payment verification failed'},status=400)
    return JsonResponse({'success':True})

@customer_required
def payment_page(request, order_id):
    try:
        payment = Payment.objects.get(razorpay_order_id=order_id,booking__client_id=request.account)
    except Payment.DoesNotExist:
        messages.error(request, "Invalid payment request.")
        return redirect("cart")

    context = {
        "order_id": payment.razorpay_order_id,
        "amount": int(payment.amount * 100),
        "finalamount": int(payment.amount),  # Convert to paisa
        "key": settings.RAZORPAY_KEY_ID,  # Your Razorpay Key
    }
    return render(request, "payment_page.html", context)


@designer_required
def edit_package(request, package_id):
    package = get_object_or_404(packages, id=package_id, Designerid=request.account)

    if request.method == "POST":
        package.Designer_Name = request.POST.get("Designer_Name")
        package.package_type = Packagecategory.objects.get(id=request.POST.get("Package-type"))
        package.package_design_style = request.POST.get("Design_style")
        package.package_category = request.POST.get("category")
        package.BhkType = request.POST.get("bhkType")
        package.package_price = request.POST.get("price")
        package.time_duration = request.POST.get("duration")
        package.package_desc = request.POST.get("Package-desc")

        if "Package-Images" in request.FILES:
            package.package_img = request.FILES["Package-Images"]

        package.ExtraServices = request.POST.getlist("services")
        package.save()

        messages.success(request, "Package updated successfully")
        return redirect(managepackagepage)  # Redirect to a package list or detail page

    return render(request, "editpackage.html", {"editpackage": package})


# def forgotpwd(request):
#     context = base()
#     print(context)
#     return render(request, "forgotpassword.html",context)


# def forgotpassword(request):
#     if request.method == 'POST':
#         username = request.POST.get('email')

#         try:
#             user = registermodel.objects.get(email=username)

#         except registermodel.DoesNotExist:
#             user = None

#         if user is not None:
#             #################### Password Generation ##########################
#             import random
import secrets
#             letters = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's',
#                        't', 'u', 'v', 'w', 'x', 'y', 'z', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L',
#                        'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z']
#             numbers = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9']
#             symbols = ['!', '#', '$', '%', '&', '(', ')', '*', '+']

#             nr_letters = 6
#             nr_symbols = 1
#             nr_numbers = 3
#             password_list = []

#             for char in range(1, nr_letters + 1):
#                 password_list.append(random.choice(letters))

#             for char in range(1, nr_symbols + 1):
#                 password_list += random.choice(symbols)

#             for char in range(1, nr_numbers + 1):
#                 password_list += random.choice(numbers)

#             print(password_list)
#             random.shuffle(password_list)
#             print(password_list)

#             password = ""  # we will get final password in this var.
#             for char in password_list:
#                 password += char

#             ##############################################################

#             msg = "hello here it is your new password  " + password  # this variable will be passed as message in mail

#             ############ code for sending mail ########################

#             from django.core.mail import send_mail

#             send_mail(
#                 'Your New Password',
#                 msg,
#                 'modidev747@gmail.com',
#                 [username],
#                 fail_silently=False,
#             )

#             # now update the password in model
#             cuser = registermodel.objects.get(email=username)
#             cuser.password = password
#             cuser.confirmpassword = password
#             cuser.save(update_fields=['password'])

#             print('Mail sent')
#             messages.info(request, 'mail is sent successfully to your registered email')
#             return redirect(indexpage)
#         else:
#             messages.info(request, 'This account does not exist')
#     return redirect(indexpage)


def forgot_password(request):

    if request.method == "POST":

        email = request.POST.get("email")

        try:
            user = registermodel.objects.get(email=email)

        except registermodel.DoesNotExist:
            messages.error(request, "Email not registered")
            return redirect("forgot_password")

        otp = str(secrets.randbelow(900000) + 100000)
        request.session.pop("otp_verified", None)

        user.reset_otp = otp
        user.otp_created_at = timezone.now()
        user.save()

        send_mail(
            "Password Reset OTP",
            f"Your OTP is: {otp}\n\nThis OTP is valid for 5 minutes.",
            settings.EMAIL_HOST_USER or "noreply@example.com",
            [email],
            fail_silently=False,
        )

        request.session["reset_email"] = email

        messages.success(request, "OTP sent successfully")

        return redirect("verify_otp")

    return render(request, "forgotpassword.html")


def verify_otp(request):

    email = request.session.get("reset_email")

    if not email:
        return redirect("forgot_password")

    user = registermodel.objects.filter(email=email).first()
    if not user: return redirect("forgot_password")

    if request.method == "POST":

        otp = request.POST.get("otp")

        if not user.reset_otp or not user.otp_created_at or user.reset_otp != otp:
            messages.error(request, "Invalid OTP")
            return redirect("verify_otp")

        if timezone.now() > user.otp_created_at + timedelta(minutes=5):
            messages.error(request, "OTP expired")
            return redirect("forgot_password")

        request.session["otp_verified"] = True

        return redirect("new_password")

    return render(request, "verifyotp.html")

def new_password(request):

    if not request.session.get("otp_verified"):
        return redirect("forgot_password")

    email = request.session.get("reset_email")

    user = registermodel.objects.filter(email=email).first()
    if not user: return redirect("forgot_password")

    if request.method == "POST":

        password = request.POST.get("password")
        confirm = request.POST.get("confirm")

        if not password or len(password)<8 or password != confirm:
            messages.error(request, "Passwords do not match")
            return redirect("new_password")

        user.password = make_password(password)
        user.reset_otp = None
        user.otp_created_at = None
        user.save()

        request.session.flush()

        messages.success(request, "Password changed successfully")

        return redirect("login")

    return render(request, "resetpassword.html")

def reset_password(request, uidb64, token):

    try:

        uid = urlsafe_base64_decode(
            uidb64
        ).decode()


        user = registermodel.objects.get(
            id=uid
        )


    except:

        user = None



    if user and default_token_generator.check_token(
        user,
        token
    ):


        if request.method == "POST":

            password = request.POST.get(
                "password"
            )


            user.password = make_password(
                password
            )


            user.save()


            messages.success(
                request,
                "Password changed successfully"
            )


            return redirect("login")



        return render(
            request,
            "resetpassword.html"
        )



    messages.error(
        request,
        "Invalid link"
    )

    return redirect(
        "forgot_password"
    )

def showreview(request):
    context = base()

    # Only prefetch client_id, not package (since it's not in your model)
    fetchreview = review.objects.select_related('client_id').all()

    # Optional: add a range for star rating display (like ⭐⭐⭐⭐)
    for r in fetchreview:
        r.star_range = range(r.star)

    context.update({
        "reviews": fetchreview,
    })

    return render(request, "showreview.html",context)

@role_required('client','customer','designer')
def ai_room_designer(request):

    if 'log_id' not in request.session:
        return redirect("login")

    if request.method == "POST":

        room_image = request.FILES.get("room_image")
        room_type = request.POST.get("room_type")
        design_style = request.POST.get("design_style")
        prompt = request.POST.get("prompt")
        color_theme = request.POST.get("color_theme")
        lighting = request.POST.get("lighting")
        budget = request.POST.get("budget")

        print("========== AI ROOM DESIGN ==========")
        print("Image:", room_image)
        print("Room Type:", room_type)
        print("Design Style:", design_style)
        print("Prompt:", prompt)
        print("User ID:", request.session["log_id"])
        print("====================================")

        if not room_image:

            messages.error(
                request,
                "Please upload an image of your room."
            )

            return redirect("ai_room_designer")

        design = None

        try:

            client = registermodel.objects.get(
                id=request.session["log_id"]
            )

            # Create database record
            design = AIRoomDesign.objects.create(
                client=client,
                original_image=room_image,
                room_type=room_type,
                design_style=design_style,
                color_theme=color_theme,
                lighting=lighting,
                budget=budget,
                prompt=prompt,
                status="processing",
                version=1,
                parent_design=None,
            )

            print("Design saved successfully!")
            print("Design ID:", design.id)

            # Generate image
            generated_image = generate_room_design(design)

            # Convert base64 → bytes
            image_bytes = base64.b64decode(
                generated_image
            )

            # Save generated image
            design.generated_image.save(
                f"room_design_{design.id}.png",
                ContentFile(image_bytes),
                save=False
            )

            design.status = "completed"

            design.save()

            print("====================================")
            print("AI DESIGN COMPLETED")
            print("Design ID:", design.id)
            print(
                "Generated:",
                design.generated_image.name
            )
            print("====================================")

            messages.success(
                request,
                "Your room design has been generated successfully!"
            )

            return redirect(
                "ai_room_result",
                design_id=design.id
            )

        except Exception as e:

            print("====================================")
            print("AI GENERATION ERROR")
            print(e)
            print("====================================")

            if design:

                design.status = "failed"

                design.save(
                    update_fields=["status"]
                )

            messages.error(
                request,
                "AI generation failed. Please try again."
            )

            return redirect("ai_room_designer")

    return render(
        request,
        "ai_room_designer.html"
    )

# def ai_room_result(request, design_id):

#     if 'log_id' not in request.session:
#         return redirect("login")
#     print("========== RESULT DEBUG ==========")
#     print("Requested design:", design_id)
#     print("Session log_id:", request.session["log_id"])
#     design = AIRoomDesign.objects.get(
#         id=design_id,
#         client_id=request.session["log_id"]
#     )

#     return render(
#         request,
#         "ai_room_result.html",
#         {
#             "design": design
#         }
#     )

@role_required('client','customer','designer')
def ai_room_result(request, design_id):

    if 'log_id' not in request.session:
        return redirect("login")

    print("RESULT DESIGN ID:", design_id)
    print("SESSION LOG ID:", request.session.get("log_id"))

    design = get_object_or_404(AIRoomDesign,id=design_id,client_id=request.session["log_id"])

    versions = design.design_versions.all()

    return render(
        request,
        "ai_room_result.html",
        {
            "design": design,
            "versions": versions,
        }
    )

@role_required('client','customer','designer')
def ai_room_history(request):

    if 'log_id' not in request.session:
        return redirect("login")
    
    print("HISTORY LOG ID:", request.session["log_id"])

    designs = AIRoomDesign.objects.filter(
        client_id=request.session["log_id"]
    ).order_by("-created_at")

    return render(
        request,
        "ai_room_history.html",
        {
            "designs": designs
        }
    )

@role_required('client','customer','designer')
def ai_room_edit(request, design_id):

    if 'log_id' not in request.session:
        return redirect("login")

    # ==========================================
    # GET CURRENT DESIGN
    # ==========================================

    old_design = get_object_or_404(
        AIRoomDesign,
        id=design_id,
        client_id=request.session["log_id"]
    )

    # ==========================================
    # POST
    # ==========================================

    if request.method == "POST":

        edit_prompt = request.POST.get(
            "edit_prompt",
            ""
        ).strip()

        if not edit_prompt:

            messages.error(
                request,
                "Please enter what you want to change."
            )

            return redirect(
                "ai_room_edit",
                design_id=design_id
            )

        # ==========================================
        # FIND ROOT DESIGN
        # ==========================================

        root_design = old_design

        while root_design.parent_design:

            root_design = root_design.parent_design

        # ==========================================
        # FIND NEXT VERSION
        # ==========================================

        last_version = AIRoomDesign.objects.filter(
            parent_design=root_design
        ).order_by("-version").first()

        if last_version:

            next_version = last_version.version + 1

        else:

            next_version = old_design.version + 1

        # ==========================================
        # CREATE NEW VERSION
        # ==========================================

        new_design = AIRoomDesign.objects.create(

            client=old_design.client,

            # Keep original room image
            original_image=old_design.original_image,

            room_type=old_design.room_type,

            design_style=old_design.design_style,

            color_theme=old_design.color_theme,

            lighting=old_design.lighting,

            budget=old_design.budget,

            prompt=edit_prompt,

            status="processing",

            # ======================================
            # VERSIONING
            # ======================================

            parent_design=root_design,

            version=next_version
        )

        print("====================================")
        print("AI VERSION GENERATION")
        print("Root Design:", root_design.id)
        print("Old Design:", old_design.id)
        print("New Design:", new_design.id)
        print("Version:", next_version)
        print("Edit Prompt:", edit_prompt)
        print("====================================")

        try:

            # ==========================================
            # GENERATE IMAGE
            # ==========================================

            generated_image = generate_room_design(
                new_design
            )

            print(
                "AI image generated successfully"
            )

            # ==========================================
            # BASE64 → BYTES
            # ==========================================

            image_bytes = base64.b64decode(
                generated_image
            )

            # ==========================================
            # SAVE IMAGE
            # ==========================================

            new_design.generated_image.save(

                f"room_design_{new_design.id}.png",

                ContentFile(image_bytes),

                save=False
            )

            # ==========================================
            # COMPLETE
            # ==========================================

            new_design.status = "completed"

            new_design.save()

            print("====================================")
            print("AI VERSION COMPLETED")
            print("Design ID:", new_design.id)
            print("Version:", new_design.version)
            print(
                "Generated:",
                new_design.generated_image.name
            )
            print("====================================")

            messages.success(
                request,
                f"Design version {new_design.version} created successfully!"
            )

            return redirect(
                "ai_room_result",
                design_id=new_design.id
            )

        except Exception as e:

            print("====================================")
            print("AI VERSION ERROR")
            print(e)
            print("====================================")

            new_design.status = "failed"

            new_design.save(
                update_fields=["status"]
            )

            messages.error(
                request,
                "AI generation failed. Please try again."
            )

            return redirect(
                "ai_room_result",
                design_id=new_design.id
            )

    # ==========================================
    # GET EDIT PAGE
    # ==========================================

    return render(
        request,
        "ai_room_edit.html",
        {
            "design": old_design
        }
    )

@role_required('client','customer','designer')
def save_ai_design(request, design_id):

    if 'log_id' not in request.session:
        return redirect("login")

    design = get_object_or_404(
        AIRoomDesign,
        id=design_id,
        client_id=request.session["log_id"]
    )

    design.is_saved = not design.is_saved

    design.save(
        update_fields=["is_saved"]
    )

    if design.is_saved:

        messages.success(
            request,
            "Design saved successfully!"
        )

    else:

        messages.success(
            request,
            "Design removed from saved designs."
        )

    return redirect(
        "ai_room_result",
        design_id=design.id
    )

@role_required('client','customer','designer')
def ai_saved_designs(request):

    if 'log_id' not in request.session:
        return redirect("login")

    designs = AIRoomDesign.objects.filter(
        client_id=request.session["log_id"],
        is_saved=True
    ).order_by("-created_at")

    return render(
        request,
        "ai_saved_designs.html",
        {
            "designs": designs
        }
    )

@role_required('client','customer','designer')
def ai_room_versions(request, design_id):

    if 'log_id' not in request.session:
        return redirect("login")

    design = get_object_or_404(
        AIRoomDesign,
        id=design_id,
        client_id=request.session["log_id"]
    )

    # ==========================================
    # FIND ROOT DESIGN
    # ==========================================

    root_design = design

    while root_design.parent_design:

        root_design = root_design.parent_design

    # ==========================================
    # GET ALL VERSIONS
    # ==========================================

    versions = AIRoomDesign.objects.filter(
        Q(id=root_design.id) |
        Q(parent_design=root_design)
    ).order_by("version")

    return render(
        request,
        "ai_room_versions.html",
        {
            "design": root_design,
            "versions": versions
        }
    )

@role_required('client','customer','designer')
def delete_ai_design(request, design_id):

    if 'log_id' not in request.session:
        return redirect("login")

    design = get_object_or_404(
        AIRoomDesign,
        id=design_id,
        client_id=request.session["log_id"]
    )

    if request.method == "POST":

        design.delete()

        messages.success(
            request,
            "Design deleted successfully."
        )

        return redirect("ai_room_history")

    return redirect(
        "ai_room_history"
    )

@role_required('client','customer','designer')
def restore_design_version(request, design_id, version_id):

    if "log_id" not in request.session:
        return redirect("login")

    design = get_object_or_404(
        AIRoomDesign,
        id=design_id,
        client_id=request.session["log_id"]
    )

    version = get_object_or_404(
        DesignVersion,
        id=version_id,
        design=design
    )

    # ---------------------------------
    # 1. Backup current design
    # ---------------------------------

    max_version = design.design_versions.aggregate(
        max_version=Max("version")
    )["max_version"]

    next_version = (max_version or 0) + 1

    backup_version = DesignVersion.objects.create(
        design=design,
        version=next_version,
        room_type=design.room_type,
        room_size=None,
        design_style=design.design_style,
        color_theme=design.color_theme,
        lighting=design.lighting,
        budget=design.budget,
        design_plan=design.prompt,
    )

    # Backup current image
    if design.generated_image:

        with design.generated_image.open("rb") as image_file:

            backup_version.generated_image.save(
                f"version_{next_version}.png",
                ContentFile(image_file.read()),
                save=True
            )

    # ---------------------------------
    # 2. Restore selected version
    # ---------------------------------

    design.room_type = version.room_type
    design.design_style = version.design_style
    design.color_theme = version.color_theme
    design.lighting = version.lighting
    design.budget = version.budget

    design.prompt = version.design_plan

    if version.generated_image:
        design.generated_image = version.generated_image

    design.status = "completed"

    design.save()

    return redirect(
        "ai_room_result",
        design_id=design.id
    )


def admin_required(request):
    role = request.session.get("log_role", "")
    return role.strip().lower() == "admin"


def admin_dashboard(request):
    return redirect('custom_admin:dashboard')

