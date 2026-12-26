from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group

from .models import CustomUser, InternshipRequest


class RegisterForm(UserCreationForm):
    email = forms.EmailField()
    student_id = forms.CharField(max_length=10, label='Student ID')
    faculty = forms.CharField(max_length=100)

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'email', 'student_id', 'faculty')

    def clean_student_id(self):
        student_id = self.cleaned_data['student_id']
        if CustomUser.objects.filter(student_id=student_id).exists():
            raise forms.ValidationError('This student ID is already registered.')
        return student_id

    def save(self, commit=True):
        user = super().save(commit)
        if commit:  # public sign-up only ever creates students
            user.groups.add(Group.objects.get_or_create(name='Student')[0])
        return user


class InternshipRequestForm(forms.ModelForm):
    class Meta:
        model = InternshipRequest
        fields = ('company_name', 'position')
