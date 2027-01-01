from django.core.management.base import BaseCommand
from myapp.models import Packagecategory, Portfoliocategory, category

class Command(BaseCommand):
    help = 'Create starter categories without overwriting existing records.'
    def handle(self,*args,**kwargs):
        for name in ['Residential','Commercial']:
            Packagecategory.objects.get_or_create(Packcatname=name)
        for name in ['Modern','Minimalist','Luxury','Scandinavian','Industrial','Traditional']:
            Portfoliocategory.objects.get_or_create(Portcatname=name)
        for name in ['Living Room','Bedroom','Kitchen','Bathroom','Study Room','Office']:
            category.objects.get_or_create(catname=name)
        self.stdout.write(self.style.SUCCESS('Starter categories ready.'))
