from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.forms import modelform_factory
from django.shortcuts import render, redirect, get_object_or_404
from django.http import Http404
from django.contrib import messages
from django.contrib.auth import logout
from django.views.decorators.http import require_POST
from myapp.models import *
from .forms import AccountForm

# key: (label, model, CRUD permitted, role filter)
SECTIONS = {
    'customer-login': ('Customer Login Records', LoginRecord, True, 'client'),
    'designer-login': ('Designer Login Records', LoginRecord, True, 'designer'),
    'registermodel': ('Sign-up Records', registermodel, True, None),
    'portfolio': ('Portfolio', portfolio, True, None),
    'packages': ('Packages', packages, True, None),
    'contact': ('Contact Us Records', contact, False, None),
    'review': ('Review Records', review, False, None),
    'cartitem': ('Add to Cart Records', CartItem, False, None),
    'airoomdesign': ('AI Room Designer Records', AIRoomDesign, False, None),
    'booking': ('Bookings', booking, False, None),
    'payment': ('Payments', Payment, False, None),
    'category': ('Categories', category, True, None),
    'packagecategory': ('Package Categories', Packagecategory, True, None),
    'portfoliocategory': ('Portfolio Categories', Portfoliocategory, True, None),
    'designversion': ('Design Versions', DesignVersion, False, None),
}
HIDDEN = {'password','reset_otp','otp_created_at','razorpay_signature','Identy_Card'}
STAFF = staff_member_required(login_url='/admin/login/')

def section(key):
    if key not in SECTIONS:
        raise Http404('Unknown project table')
    return SECTIONS[key]

def records(key):
    label, model, crud, role = section(key)
    qs = model.objects.all()
    if model is registermodel:
        qs = qs.filter(Q(Role__iexact='client') | Q(Role__iexact='designer') | Q(Role__iexact='customer'))
    if role:
        qs = qs.filter(Q(role__iexact='client') | Q(role__iexact='customer')) if role == 'client' else qs.filter(role__iexact=role)
    return qs

def custom_login(request):
    return redirect('custom_admin:dashboard')

@STAFF
def dashboard(request):
    cards = [{'name': label, 'model_name': key, 'count': records(key).count()} for key,(label,model,crud,role) in SECTIONS.items()]
    recent = []
    for key,(label,model,crud,role) in SECTIONS.items():
        for obj in records(key).order_by('-pk')[:1]:
            recent.append({'model': label, 'pk': obj.pk, 'label': str(obj), 'model_name': key})
    return render(request,'custom_admin/dashboard.html',{'cards':cards,'total_records':sum(c['count'] for c in cards),'table_count':len(cards),'recent':recent[:8]})

@STAFF
def model_list(request, model_name):
    label, model, crud, role = section(model_name)
    fields = [f for f in model._meta.fields if f.name not in HIDDEN]
    qs = records(model_name).order_by('-pk')
    query = request.GET.get('q','').strip()
    if query:
        condition = Q()
        for f in fields:
            if f.get_internal_type() in ('CharField','TextField','EmailField'):
                condition |= Q(**{f'{f.name}__icontains':query})
        if query.isdigit() and len(query) <= 18:
            condition |= Q(pk=int(query))
        if model is CartItem:
            condition |= Q(customer__email__icontains=query) | Q(package__Designer_Name__icontains=query)
        if model is AIRoomDesign:
            condition |= Q(client__email__icontains=query)
        if condition:
            qs = qs.filter(condition)
    page = Paginator(qs,25).get_page(request.GET.get('page'))
    rows = []
    for obj in page:
        values = []
        for f in fields:
            value = getattr(obj,f.name)
            values.append(str(value) if value is not None else '—')
        if model is CartItem:
            values.append(str(obj.subtotal))
        rows.append({'pk':obj.pk,'values':values})
    return render(request,'custom_admin/model_list.html',{'model_label':label,'model_name':model_name,'crud':crud,'fields':fields,'rows':rows,'page_obj':page,'query':query,'is_cart':model is CartItem})

@STAFF
def record_form(request, model_name, pk=None):
    label, model, crud, role = section(model_name)
    if not crud: raise Http404()
    obj = get_object_or_404(records(model_name),pk=pk) if pk else None
    if model is registermodel:
        Form = AccountForm
    elif model is LoginRecord:
        Form = modelform_factory(model, fields=['account','logged_in_at'])
    else:
        Form = modelform_factory(model, exclude=['client_id'] if model in (portfolio,packages) else [])
    form = Form(request.POST if request.method == 'POST' else None, request.FILES if request.method == 'POST' else None, instance=obj)
    if model is LoginRecord:
        form.fields['account'].required = True
        form.fields['account'].queryset = registermodel.objects.filter(Role__iexact='Designer') if role == 'designer' else registermodel.objects.filter(Q(Role__iexact='Client') | Q(Role__iexact='Customer'))
    if model in (portfolio, packages):
        form.fields['Designerid'].queryset = registermodel.objects.filter(Role__iexact='Designer')
        if model is portfolio:
            form.fields['catid'].required = False
        if model is packages:
            form.fields['BhkType'].required = False
    if request.method == 'POST' and form.is_valid():
        entry = form.save(commit=False)
        if model is LoginRecord:
            entry.email, entry.role = entry.account.email, entry.account.Role
        entry.save()
        form.save_m2m()
        messages.success(request,'Record saved successfully.')
        return redirect('custom_admin:model_list',model_name=model_name)
    return render(request,'custom_admin/record_form.html',{'form':form,'model_name':model_name,'model_label':label,'editing':bool(pk)})

@STAFF
def record_delete(request, model_name, pk):
    label, model, crud, role = section(model_name)
    if not crud: raise Http404()
    obj = get_object_or_404(records(model_name),pk=pk)
    if request.method == 'POST':
        obj.delete()
        messages.success(request,'Record deleted.')
        return redirect('custom_admin:model_list',model_name=model_name)
    return render(request,'custom_admin/record_delete.html',{'object':obj,'model_name':model_name,'model_label':label})

@STAFF
@require_POST
def admin_logout(request):
    logout(request)
    return redirect('/admin/login/')
