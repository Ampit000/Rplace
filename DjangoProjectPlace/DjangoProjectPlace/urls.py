from django.contrib import admin
from django.urls import path, include
from place.view import CanvasView, IndexView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include("place.urls"), name='home'),

    path('set-pixel/', IndexView.as_view(), name='set-pixel'),
    path('canvas/', CanvasView.as_view(), name='canvas'),
]
