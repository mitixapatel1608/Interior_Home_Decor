from django import forms
from django.contrib.auth.hashers import make_password
from myapp.models import registermodel

class AccountForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, required=False, help_text='Required for new accounts. Leave blank when editing to keep the current password.')
    Role = forms.ChoiceField(choices=[('Client','Customer'),('Designer','Designer')])
    Identy_Card = forms.ImageField(required=False)
    class Meta:
        model = registermodel
        fields = ['fullname','email','password','phone','Identy_Card','Role']
    def clean_password(self):
        value = self.cleaned_data['password']
        if not self.instance.pk and not value:
            raise forms.ValidationError('Enter a password for a new account.')
        if value and len(value) < 8:
            raise forms.ValidationError('Use at least 8 characters.')
        return value
    def save(self, commit=True):
        original = registermodel.objects.filter(pk=self.instance.pk).values_list('password',flat=True).first() if self.instance.pk else None
        obj = super().save(commit=False)
        obj.password = make_password(self.cleaned_data['password']) if self.cleaned_data['password'] else original
        if commit:
            obj.save()
        return obj
