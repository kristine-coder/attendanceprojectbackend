# Generated manually to prepare for email-based authentication
from django.db import migrations


def fix_user_data(apps, schema_editor):
    """
    Fix user data before applying schema changes.
    Uses raw SQL to handle cases where the schema might be in an inconsistent state.
    """
    # Check if username column still exists
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*)
            FROM information_schema.columns 
            WHERE table_schema = DATABASE()
            AND table_name = 'core_user' 
            AND column_name = 'username'
        """)
        username_exists = cursor.fetchone()[0] > 0
        
        if username_exists:
            # Update empty emails using username if it exists
            cursor.execute("""
                UPDATE core_user 
                SET email = CONCAT(username, '@temporary.email')
                WHERE email = '' OR email IS NULL
            """)
        else:
            # Username column doesn't exist, use user ID
            cursor.execute("""
                UPDATE core_user 
                SET email = CONCAT('user', id, '@temporary.email')
                WHERE email = '' OR email IS NULL
            """)
        
        # Update empty first names
        cursor.execute("""
            UPDATE core_user 
            SET first_name = COALESCE(
                NULLIF(first_name, ''),
                SUBSTRING_INDEX(email, '@', 1),
                CONCAT('User', id)
            )
            WHERE first_name = '' OR first_name IS NULL
        """)
        
        # Update empty last names
        cursor.execute("""
            UPDATE core_user 
            SET last_name = 'UpdateRequired'
            WHERE last_name = '' OR last_name IS NULL
        """)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0003_add_nonce_to_session'),
    ]

    operations = [
        migrations.RunPython(fix_user_data, migrations.RunPython.noop),
    ]

