from django.urls import path
from . import views

urlpatterns = [
    path('', views.live_class_list, name='live_class_list'),
    path('create/', views.create_live_class, name='create_live_class'),
]