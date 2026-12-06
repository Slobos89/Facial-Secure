from django.contrib import admin
from django.conf import settings
from django.contrib.auth.views import LogoutView
from django.conf.urls.static import static
from django.urls import path, include, re_path
from django.views.static import serve
from .views import login_view, logout_view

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
    path('media/secure/<path:ruta>', __import__('usuarios.views').views.ver_foto_segura, name='ver_foto_segura'),
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )