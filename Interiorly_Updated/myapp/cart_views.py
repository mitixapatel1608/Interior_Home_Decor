from functools import wraps
from decimal import Decimal
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.db import transaction
from .models import registermodel, packages, CartItem, Packagecategory, Portfoliocategory

def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(request,*args,**kwargs):
            account = registermodel.objects.filter(pk=request.session.get('log_id')).first()
            if not account:
                return redirect('login')
            if account.Role.strip().lower() not in roles:
                from django.core.exceptions import PermissionDenied
                raise PermissionDenied
            request.account = account
            return view(request,*args,**kwargs)
        return wrapped
    return decorator

customer_required = role_required('client','customer')
designer_required = role_required('designer')

@customer_required
def cart(request):
    items = list(CartItem.objects.filter(customer=request.account).select_related('package').order_by('-updated_at'))
    return render(request,'cart.html',{'items':items,'total':sum((i.subtotal for i in items),Decimal('0.00')),'package':Packagecategory.objects.all(),'portfolio':Portfoliocategory.objects.all()})

@customer_required
@require_POST
@transaction.atomic
def cart_add(request, package_id):
    package = get_object_or_404(packages,pk=package_id)
    # Serialize updates for the same customer, including first insert.
    registermodel.objects.select_for_update().get(pk=request.account.pk)
    item,created = CartItem.objects.get_or_create(customer=request.account,package=package)
    if not created:
        item.quantity = min(99,item.quantity+1)
        item.save()
    messages.success(request,'Package added to your cart.')
    return redirect('cart')

@customer_required
@require_POST
def cart_update(request, item_id):
    item = get_object_or_404(CartItem,pk=item_id,customer=request.account)
    try:
        quantity = int(request.POST.get('quantity',''))
        if not 1 <= quantity <= 99: raise ValueError
    except ValueError:
        messages.error(request,'Quantity must be between 1 and 99.')
    else:
        item.quantity=quantity
        item.save()
        messages.success(request,'Cart updated.')
    return redirect('cart')

@customer_required
@require_POST
def cart_remove(request,item_id):
    get_object_or_404(CartItem,pk=item_id,customer=request.account).delete()
    messages.success(request,'Package removed.')
    return redirect('cart')
