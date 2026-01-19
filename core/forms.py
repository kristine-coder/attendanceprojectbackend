from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from .utils import generate_unique_email
from .models import Session, Timetable
from datetime import datetime, timedelta

User = get_user_model()


class CustomUserCreationForm(UserCreationForm):
    """Custom user creation form with auto-generated email"""
    
    class Meta:
        model = User
        # Note: password1 and password2 are form fields from UserCreationForm, NOT model fields
        # They should NOT be included here - UserCreationForm handles them automatically
        fields = ('first_name', 'last_name', 'email')
    
    email = forms.EmailField(
        required=False,  # Will be auto-generated if empty
        widget=forms.EmailInput(attrs={
            'class': 'vTextField',
            'style': 'background-color: #f0f0f0;',
            'placeholder': 'Email will be generated automatically'
        }),
        help_text='Email will be auto-generated based on first name and last name. You can also enter it manually.'
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Explicitly set email as not required - it will be auto-generated in clean_email
        if 'email' in self.fields:
            self.fields['email'].required = False
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        
        # Reorder fields
        self.field_order = ['first_name', 'last_name', 'email', 'password1', 'password2']
    
    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        
        # If email is empty, auto-generate it from first_name and last_name
        if not email:
            first_name = self.cleaned_data.get('first_name', '').strip()
            last_name = self.cleaned_data.get('last_name', '').strip()
            if first_name and last_name:
                try:
                    email = generate_unique_email(first_name, last_name)
                    # Store the generated email back in cleaned_data
                    self.cleaned_data['email'] = email
                except Exception as e:
                    raise forms.ValidationError(f'Failed to generate email: {str(e)}')
            else:
                raise forms.ValidationError('Please enter first name and last name. Email will be auto-generated.')
        
        # Check if email already exists (for updates)
        if email:
            if self.instance and self.instance.pk:
                if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
                    raise forms.ValidationError('This email is already in use.')
            else:
                # For new users
                if User.objects.filter(email__iexact=email).exists():
                    # This shouldn't happen if generate_unique_email works correctly, but just in case
                    raise forms.ValidationError('This email is already in use. Please click "Generate Email" again.')
        
        return email
    
    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data.get('email')
        if email:
            user.email = email
        else:
            # Auto-generate if not provided
            first_name = self.cleaned_data.get('first_name', '')
            last_name = self.cleaned_data.get('last_name', '')
            if first_name and last_name:
                user.email = generate_unique_email(first_name, last_name)
        
        if commit:
            user.save()
        return user


class SessionAdminForm(forms.ModelForm):
    """Custom form for Session admin to make expires_at optional"""
    
    class Meta:
        model = Session
        fields = ['timetable', 'is_active', 'expires_at']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make expires_at optional - it will be auto-generated if not provided
        if 'expires_at' in self.fields:
            self.fields['expires_at'].required = False
            self.fields['expires_at'].help_text = 'Leave empty to auto-generate (2 hours from now)'


class TimetableAdminForm(forms.ModelForm):
    """Custom form for Timetable admin with duration dropdown"""
    
    DURATION_CHOICES = [
        (2, '2 hours'),
        (3, '3 hours'),
    ]
    
    duration_hours = forms.ChoiceField(
        choices=DURATION_CHOICES,
        initial=2,
        widget=forms.Select(attrs={'class': 'duration-selector'}),
        help_text='Select the duration of the class'
    )
    
    class Meta:
        model = Timetable
        fields = ['course', 'day_of_week', 'start_time', 'room']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # If editing an existing timetable, calculate the duration from start and end times
        if self.instance and self.instance.pk:
            if self.instance.start_time and self.instance.end_time:
                # Calculate duration in hours
                start = datetime.combine(datetime.today(), self.instance.start_time)
                end = datetime.combine(datetime.today(), self.instance.end_time)
                duration_delta = end - start
                duration_hours = int(duration_delta.total_seconds() / 3600)
                
                # Set initial value if it matches one of our choices
                if duration_hours in [2, 3]:
                    self.fields['duration_hours'].initial = duration_hours
        
        # Add custom widget attributes for start_time
        self.fields['start_time'].widget.attrs.update({
            'class': 'start-time-input',
            'type': 'time'
        })
    
    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        duration_hours = cleaned_data.get('duration_hours')
        
        if start_time and duration_hours:
            # Calculate end_time based on start_time and duration
            start_datetime = datetime.combine(datetime.today(), start_time)
            end_datetime = start_datetime + timedelta(hours=int(duration_hours))
            cleaned_data['end_time'] = end_datetime.time()
        
        return cleaned_data
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Set the end_time based on start_time and duration
        if 'end_time' in self.cleaned_data:
            instance.end_time = self.cleaned_data['end_time']
        
        if commit:
            instance.save()
        
        return instance

