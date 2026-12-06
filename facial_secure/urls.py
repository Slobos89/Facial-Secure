from django.contrib import admin
from django.urls import path, include, re_path
from .views import login_view, logout_view
from usuarios.views import ver_foto_segura, servir_media_persistente

urlpatterns = [
    path('login/', login_view, name='login'),
    path('admin/', admin.site.urls),
    path('', include('dashboard.urls')),
    path('usuarios/', include('usuarios.urls')),
    path('validacion/', include('validacion.urls')),
    path('accesos/', include('accesos.urls')),
    path('alertas/', include('alertas.urls')),
    path('monitoreo/', include('monitoreo.urls')),
    path("logout/", logout_view, name="logout"),
    path('media/secure/<path:ruta>', ver_foto_segura, name='ver_foto_segura'),
    re_path(r'^media/(?P<path>.*)$', servir_media_persistente, name='servir_media'),
]