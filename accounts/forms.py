"""
Accounts Forms - Register, Login (email+phone), Profile, Address
"""
from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import get_user_model
from .models import UserProfile, Address

User = get_user_model()


class UserRegistrationForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'placeholder': 'Create password', 'class': 'form-control'}),
        min_length=8
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm password', 'class': 'form-control'})
    )

    class Meta:
        model  = User
        fields = ['first_name', 'last_name', 'email', 'phone']
        widgets = {
            'first_name': forms.TextInput(attrs={'placeholder': 'First name', 'class': 'form-control'}),
            'last_name':  forms.TextInput(attrs={'placeholder': 'Last name',  'class': 'form-control'}),
            'email':      forms.EmailInput(attrs={'placeholder': 'Email address', 'class': 'form-control'}),
            'phone':      forms.TextInput(attrs={'placeholder': '10-digit mobile number', 'class': 'form-control', 'maxlength': '10', 'pattern': '[0-9]{10}', 'inputmode': 'numeric'}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if phone:
            digits = ''.join(filter(str.isdigit, phone))
            if len(digits) != 10:
                raise forms.ValidationError('Enter a valid 10-digit mobile number.')
            if User.objects.filter(phone=digits).exists():
                raise forms.ValidationError('This mobile number is already registered.')
            return digits
        return None

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Passwords do not match.')
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class UserLoginForm(forms.Form):
    """Login with email OR phone number"""
    identifier = forms.CharField(
        label='Email or Mobile Number',
        widget=forms.TextInput(attrs={
            'placeholder': 'Email address or 10-digit mobile',
            'class': 'form-control',
            'autofocus': True,
            'autocomplete': 'username',
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Password',
            'class': 'form-control',
            'autocomplete': 'current-password',
        })
    )



class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name  = forms.CharField(max_length=150, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    phone      = forms.CharField(max_length=15, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model  = UserProfile
        fields = ['avatar', 'bio', 'gender', 'date_of_birth', 'newsletter_subscribed']
        widgets = {
            'bio':                   forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'gender':                forms.Select(attrs={'class': 'form-select'}),
            'date_of_birth':         forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'newsletter_subscribed': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user')
        super().__init__(*args, **kwargs)
        self.fields['first_name'].initial = self.user.first_name
        self.fields['last_name'].initial  = self.user.last_name
        self.fields['phone'].initial      = self.user.phone

    def save(self, commit=True):
        profile          = super().save(commit=False)
        self.user.first_name = self.cleaned_data['first_name']
        self.user.last_name  = self.cleaned_data['last_name']
        self.user.phone      = self.cleaned_data['phone']
        self.user.save()
        if commit:
            profile.save()
        return profile


class AddressForm(forms.ModelForm):
    class Meta:
        model  = Address
        fields = ['address_type','full_name','phone','address_line1','address_line2',
                  'city','state','postal_code','country','is_default']
        widgets = {
            'address_type':  forms.Select(attrs={'class': 'form-select'}),
            'full_name':     forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
            'phone':         forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone'}),
            'address_line1': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Address Line 1'}),
            'address_line2': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Address Line 2 (Optional)'}),
            'city':          forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'state':         forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State'}),
            'postal_code':   forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Postal Code'}),
            'country':       forms.TextInput(attrs={'class': 'form-control'}),
            'is_default':    forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class PasswordChangeForm(forms.Form):
    current_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Current password'}))
    new_password1    = forms.CharField(min_length=8, widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'New password'}))
    new_password2    = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm new password'}))

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        pwd = self.cleaned_data.get('current_password')
        if not self.user.check_password(pwd):
            raise forms.ValidationError('Current password is incorrect.')
        return pwd

    def clean(self):
        cleaned = super().clean()
        p1, p2  = cleaned.get('new_password1'), cleaned.get('new_password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('New passwords do not match.')
        return cleaned


class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Your email address'}))

