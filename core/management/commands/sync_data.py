"""
Custom Django management command to sync data between databases
Handles updates without creating duplicates
"""
from django.core.management.base import BaseCommand
from django.core import serializers
from django.apps import apps
import json


class Command(BaseCommand):
    help = 'Export or import data with smart duplicate handling'

    def add_arguments(self, parser):
        parser.add_argument(
            'action',
            type=str,
            choices=['export', 'import'],
            help='Export data to file or import data from file'
        )
        parser.add_argument(
            '--file',
            type=str,
            default='data_sync.json',
            help='Filename for import/export (default: data_sync.json)'
        )
        parser.add_argument(
            '--app',
            type=str,
            default='core',
            help='App to sync (default: core)'
        )

    def handle(self, *args, **options):
        action = options['action']
        filename = options['file']
        app_label = options['app']

        if action == 'export':
            self.export_data(filename, app_label)
        elif action == 'import':
            self.import_data(filename)

    def export_data(self, filename, app_label):
        """Export data from specified app"""
        self.stdout.write(f'Exporting data from app: {app_label}...')
        
        # Get all models from the app
        app_models = apps.get_app_config(app_label).get_models()
        
        all_data = []
        for model in app_models:
            queryset = model.objects.all()
            count = queryset.count()
            self.stdout.write(f'  - {model.__name__}: {count} records')
            
            # Serialize the data
            data = serializers.serialize('json', queryset)
            all_data.extend(json.loads(data))
        
        # Write to file
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, indent=2, ensure_ascii=False)
        
        self.stdout.write(self.style.SUCCESS(f'Successfully exported to {filename}'))

    def import_data(self, filename):
        """Import data with smart duplicate handling"""
        self.stdout.write(f'Importing data from: {filename}...')
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f'✗ File not found: {filename}'))
            return
        
        created_count = 0
        updated_count = 0
        skipped_count = 0
        
        for item in data:
            model_name = item['model']
            pk = item['pk']
            fields = item['fields']
            
            try:
                # Get the model class
                app_label, model_class_name = model_name.split('.')
                model_class = apps.get_model(app_label, model_class_name)
                
                # Check if record exists
                try:
                    obj = model_class.objects.get(pk=pk)
                    # Update existing record
                    for field, value in fields.items():
                        setattr(obj, field, value)
                    obj.save()
                    updated_count += 1
                    self.stdout.write(f'  [UPDATE] {model_name} [id={pk}]')
                    
                except model_class.DoesNotExist:
                    # Create new record
                    obj = model_class(id=pk, **fields)
                    obj.save()
                    created_count += 1
                    self.stdout.write(f'  [CREATE] {model_name} [id={pk}]')
                    
            except Exception as e:
                skipped_count += 1
                self.stdout.write(
                    self.style.WARNING(f'  [SKIP] {model_name} [id={pk}]: {str(e)}')
                )
        
        self.stdout.write(self.style.SUCCESS(
            f'\nImport complete: {created_count} created, {updated_count} updated, {skipped_count} skipped'
        ))

