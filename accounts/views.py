from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import Http404
from .forms import InternshipRequestForm, RegisterForm
from .models import InternshipRequest
from .roles import can_review, is_admin, is_student, role_name


def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Account created. Please log in.")
        return redirect('login')
    return render(request, 'accounts/register.html', {'form': form})


def user_logout(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


@login_required
def dashboard(request):
    user = request.user
    return render(request, 'accounts/dashboard.html', {
        'role': role_name(user),
        'show_student': is_student(user),
        'show_reviewer': can_review(user),
        'show_admin': is_admin(user),
        'my_requests': user.internship_requests.all(),
    })


@login_required
def profile(request):
    return render(request, 'accounts/profile.html', {'role': role_name(request.user)})


@login_required
def create_request(request):
    if not is_student(request.user):
        raise PermissionDenied
    form = InternshipRequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        internship = form.save(commit=False)
        internship.student = request.user  # never taken from the form
        internship.save()
        messages.success(request, "Internship request submitted.")
        return redirect('dashboard')
    return render(request, 'accounts/request_form.html', {'form': form})


@login_required
def lecturer_dashboard(request):
    # Lecturers and admins only
    if not can_review(request.user):
        raise PermissionDenied  # Triggers 403 Forbidden Response
    requests = InternshipRequest.objects.select_related('student')
    return render(request, 'accounts/lecturer_dashboard.html', {'requests': requests})


@require_POST
@login_required
def review_request(request, pk, decision):
    if not can_review(request.user):
        raise PermissionDenied
    status = {'approve': 'APPROVED', 'reject': 'REJECTED'}.get(decision)
    if status is None:
        raise Http404
    internship = get_object_or_404(InternshipRequest, pk=pk, status='PENDING')
    internship.status = status
    internship.save(update_fields=['status'])
    messages.success(request, f"Request from {internship.student.username} {status.lower()}.")
    return redirect('lecturer_dashboard')
