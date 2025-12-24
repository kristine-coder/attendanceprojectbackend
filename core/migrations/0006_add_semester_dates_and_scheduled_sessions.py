from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0005_alter_user_managers_remove_user_username_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='course',
            name='semester_start_date',
            field=models.DateField(blank=True, help_text='Start date of the semester', null=True),
        ),
        migrations.AddField(
            model_name='course',
            name='semester_end_date',
            field=models.DateField(blank=True, help_text='End date of the semester', null=True),
        ),
        migrations.AddField(
            model_name='session',
            name='scheduled_date',
            field=models.DateField(blank=True, help_text='The date this session is scheduled for', null=True),
        ),
        migrations.AddField(
            model_name='session',
            name='is_started',
            field=models.BooleanField(default=False, help_text='Whether this session has been manually started by professor'),
        ),
        migrations.AlterField(
            model_name='session',
            name='qr_code',
            field=models.CharField(blank=True, max_length=255, null=True, unique=True),
        ),
        migrations.AlterField(
            model_name='session',
            name='qr_secret',
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
        migrations.AlterField(
            model_name='session',
            name='expires_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name='session',
            name='is_active',
            field=models.BooleanField(default=False),
        ),
    ]
