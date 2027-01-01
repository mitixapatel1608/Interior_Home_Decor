from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone

class Migration(migrations.Migration):
    dependencies = [('myapp', '0019_alter_portfolio_designerskill_and_more')]
    operations = [
        migrations.CreateModel(name='LoginRecord', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('email', models.EmailField(max_length=254)), ('role', models.CharField(max_length=10)),
            ('logged_in_at', models.DateTimeField(default=django.utils.timezone.now)),
            ('account', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='myapp.registermodel')),
        ]),
        migrations.CreateModel(name='CartItem', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('quantity', models.PositiveIntegerField(default=1)),
            ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)),
            ('customer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cart_items', to='myapp.registermodel')),
            ('package', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cart_items', to='myapp.packages')),
        ], options={'constraints': [
            models.UniqueConstraint(fields=('customer','package'), name='unique_customer_package_cart'),
            models.CheckConstraint(condition=models.Q(quantity__gte=1, quantity__lte=99), name='cart_quantity_1_99'),
        ]}),
    ]
