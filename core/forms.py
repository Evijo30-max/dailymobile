from django import forms

from .models import DemandeReprise


class RepriseForm(forms.ModelForm):
    class Meta:
        model = DemandeReprise
        fields = ['marque', 'modele', 'stockage', 'etat', 'details', 'nom_client', 'telephone']
        widgets = {
            'marque': forms.TextInput(attrs={'placeholder': 'Apple, Samsung, Tecno…'}),
            'modele': forms.TextInput(attrs={'placeholder': 'iPhone 13, Galaxy S21…'}),
            'stockage': forms.TextInput(attrs={'placeholder': '128 Go'}),
            'etat': forms.RadioSelect,
            'details': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Batterie, accessoires, réparations déjà faites…'}),
            'telephone': forms.TextInput(attrs={'inputmode': 'tel', 'autocomplete': 'tel', 'placeholder': '677 00 00 00'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['etat'].choices = DemandeReprise.Etat.choices
