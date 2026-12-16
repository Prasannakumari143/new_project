from django import forms

from .models import Task


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "description"]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "e.g. Fresh strawberries",
                    "autocomplete": "off",
                    "maxlength": 200,
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "placeholder": "Brand, size, or anything else to remember",
                    "rows": 3,
                }
            ),
        }
