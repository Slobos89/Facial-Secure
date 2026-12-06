from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.views.decorators.cache import never_cache


@never_cache
def login_view(request):

    if request.user.is_authenticated:

        return redirect('dashboard')


    if request.method == 'POST':

        username = request.POST.get(
            'username'
        )

        password = request.POST.get(
            'password'
        )

        user = authenticate(

            request,

            username=username,

            password=password

        )

        if user:

            login(request,user)

            return redirect('dashboard')

        else:

            messages.error(

                request,

                'Usuario o contraseña incorrectos'

            )


    return render(
        request,
        'login.html'
    )


def logout_view(request):
    logout(request)
    return redirect("login")


def csrf_failure_view(request, reason=""):
    """Manejo amigable de expiración/desfase de token CSRF (muy común en Safari iOS)."""
    if request.path.startswith('/login'):
        messages.error(request, 'La sesión de seguridad se actualizó. Por favor ingresa tus credenciales nuevamente.')
        return redirect('login')
    return render(request, '403_csrf.html', {'reason': reason}, status=403)