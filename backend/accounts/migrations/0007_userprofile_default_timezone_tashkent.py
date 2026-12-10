from django.db import migrations, models


def utc_to_tashkent(apps, schema_editor):
    # Profiles were created with a UTC default that almost no user chose on purpose.
    apps.get_model("accounts", "UserProfile").objects.filter(timezone="UTC").update(timezone="Asia/Tashkent")


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0006_userprofile_otp_attempts"),
    ]

    operations = [
        migrations.AlterField(
            model_name="userprofile",
            name="timezone",
            field=models.CharField(default="Asia/Tashkent", max_length=150),
        ),
        migrations.RunPython(utc_to_tashkent, migrations.RunPython.noop),
    ]
