import mimetypes
import os
from urllib.parse import urljoin

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils._os import safe_join
from django.utils.deconstruct import deconstructible
from django.utils.encoding import filepath_to_uri


def normalizar_ruta_media(name: str) -> str:
    """Normaliza una ruta relativa dentro de media/ usando barras inclinadas POSIX."""
    if not name:
        return ''
    return str(name).replace('\\', '/').lstrip('/')


def leer_bytes_media(ruta: str):
    """Lee un archivo multimedia desde PostgreSQL (ArchivoMedia) con fallback al disco MEDIA_ROOT.

    Retorna una tupla (bytes_contenido, content_type) o (None, None) si no existe.
    """
    norm = normalizar_ruta_media(ruta)
    if not norm or '..' in norm.split('/'):
        return None, None

    # 1. Buscar primero en PostgreSQL (persiste tras redeploys en Render)
    try:
        from usuarios.models import ArchivoMedia
        registro = ArchivoMedia.objects.filter(ruta=norm).values('contenido', 'content_type').first()
        if registro is not None and registro['contenido'] is not None:
            ctype = registro['content_type'] or mimetypes.guess_type(norm)[0] or 'image/jpeg'
            return bytes(registro['contenido']), ctype
    except Exception:
        pass

    # 2. Fallback a disco local MEDIA_ROOT (imágenes semilla versionadas en Git o caché local)
    try:
        ruta_completa = safe_join(str(settings.MEDIA_ROOT), *norm.split('/'))
        if os.path.isfile(ruta_completa):
            with open(ruta_completa, 'rb') as fp:
                datos = fp.read()
            ctype = mimetypes.guess_type(ruta_completa)[0] or 'image/jpeg'
            return datos, ctype
    except Exception:
        pass

    return None, None


@deconstructible
class DatabaseMediaStorage(Storage):
    """Backend híbrido de Django Storage que persiste archivos en PostgreSQL (ArchivoMedia)
    y mantiene compatibilidad transparente con archivos locales en MEDIA_ROOT.
    """

    def _local_path(self, name: str) -> str:
        norm = normalizar_ruta_media(name)
        return safe_join(str(settings.MEDIA_ROOT), *norm.split('/'))

    def _save(self, name, content):
        norm = normalizar_ruta_media(name)

        if hasattr(content, 'seek'):
            try:
                content.seek(0)
            except Exception:
                pass

        data = content.read()
        if isinstance(data, str):
            data = data.encode('utf-8')

        ctype = getattr(content, 'content_type', None) or mimetypes.guess_type(norm)[0] or 'image/jpeg'

        from usuarios.models import ArchivoMedia
        ArchivoMedia.objects.update_or_create(
            ruta=norm,
            defaults={
                'contenido': data,
                'content_type': ctype,
                'tamano': len(data),
            },
        )

        # Copia best-effort en disco local como caché rápida para la instancia actual
        try:
            ruta_local = self._local_path(norm)
            os.makedirs(os.path.dirname(ruta_local), exist_ok=True)
            with open(ruta_local, 'wb') as fp:
                fp.write(data)
        except Exception:
            pass

        return norm

    def _open(self, name, mode='rb'):
        norm = normalizar_ruta_media(name)
        datos, _ = leer_bytes_media(norm)
        if datos is None:
            raise FileNotFoundError(f"No se encontró el archivo multimedia: {norm}")
        return ContentFile(datos, name=norm)

    def exists(self, name):
        norm = normalizar_ruta_media(name)
        if not norm:
            return False
        try:
            from usuarios.models import ArchivoMedia
            if ArchivoMedia.objects.filter(ruta=norm).exists():
                return True
        except Exception:
            pass
        try:
            return os.path.exists(self._local_path(norm))
        except Exception:
            return False

    def delete(self, name):
        norm = normalizar_ruta_media(name)
        if not norm:
            return
        try:
            from usuarios.models import ArchivoMedia
            ArchivoMedia.objects.filter(ruta=norm).delete()
        except Exception:
            pass
        try:
            ruta_local = self._local_path(norm)
            if os.path.isfile(ruta_local):
                os.remove(ruta_local)
        except Exception:
            pass

    def size(self, name):
        norm = normalizar_ruta_media(name)
        try:
            from usuarios.models import ArchivoMedia
            tam = ArchivoMedia.objects.filter(ruta=norm).values_list('tamano', flat=True).first()
            if tam is not None:
                return int(tam)
        except Exception:
            pass
        return os.path.getsize(self._local_path(norm))

    def url(self, name):
        norm = normalizar_ruta_media(name)
        base_url = settings.MEDIA_URL or '/media/'
        if not base_url.endswith('/'):
            base_url += '/'
        return urljoin(base_url, filepath_to_uri(norm))

    def path(self, name):
        """Retorna la ruta local en MEDIA_ROOT, materializando desde PostgreSQL si el archivo fue limpiado del disco."""
        norm = normalizar_ruta_media(name)
        ruta_local = self._local_path(norm)
        if not os.path.exists(ruta_local):
            try:
                from usuarios.models import ArchivoMedia
                raw = ArchivoMedia.objects.filter(ruta=norm).values_list('contenido', flat=True).first()
                if raw is not None:
                    os.makedirs(os.path.dirname(ruta_local), exist_ok=True)
                    with open(ruta_local, 'wb') as fp:
                        fp.write(bytes(raw))
            except Exception:
                pass
        return ruta_local
