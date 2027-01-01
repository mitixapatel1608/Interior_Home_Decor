from django.urls import path
from . import views
app_name = 'custom_admin'
urlpatterns = [
    path('',views.custom_login,name='custom_admin'),
    path('custom1',views.dashboard,name='dashboard'),
    path('data/<str:model_name>/',views.model_list,name='model_list'),
    path('data/<str:model_name>/add/',views.record_form,name='record_add'),
    path('data/<str:model_name>/<int:pk>/edit/',views.record_form,name='record_edit'),
    path('data/<str:model_name>/<int:pk>/delete/',views.record_delete,name='record_delete'),
    path('logout/',views.admin_logout,name='logout'),
]

