from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from oauth2_provider.models import Application
from server_oauth.models import ApplicationAccess, UserRole, UserRoleAssignment


class Command(BaseCommand):
    help = 'Initialize ServerCas with default user, OAuth app and permissions'

    def handle(self, *args, **options):
        self.stdout.write('=' * 60)
        self.stdout.write('Initializing ServerCas OAuth2')
        self.stdout.write('=' * 60)
        
        # Create admin user
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@localhost',
                'first_name': 'Admin',
                'last_name': 'User',
                'is_superuser': True,
                'is_staff': True,
            }
        )
        
        if created:
            admin_user.set_password('123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS('✓ Admin user created'))
        else:
            self.stdout.write(self.style.SUCCESS('✓ Admin user already exists'))
        
        # Create OAuth application
        app, created = Application.objects.get_or_create(
            client_id='app-client-local',
            defaults={
                'name': 'ServerApp',
                'client_secret': 'local-secret',
                'client_type': Application.CLIENT_CONFIDENTIAL,
                'authorization_grant_type': Application.GRANT_AUTHORIZATION_CODE,
                'redirect_uris': 'http://localhost:4200/oauth/callback',
                'skip_authorization': True,
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS('✓ OAuth application created'))
        else:
            self.stdout.write(self.style.SUCCESS('✓ OAuth application already exists'))
        
        # Create roles
        admin_role, _ = UserRole.objects.get_or_create(
            name='admin',
            defaults={'description': 'Administrator with full access'}
        )
        
        user_role, _ = UserRole.objects.get_or_create(
            name='user',
            defaults={'description': 'Regular user'}
        )
        
        # Assign admin role
        UserRoleAssignment.objects.get_or_create(
            user=admin_user,
            role=admin_role
        )
        
        # Grant application access
        ApplicationAccess.objects.get_or_create(
            user=admin_user,
            application=app,
            defaults={'is_active': True}
        )
        
        self.stdout.write('')
        self.stdout.write('=' * 60)
        self.stdout.write(self.style.SUCCESS('Setup completed successfully!'))
        self.stdout.write('=' * 60)
        self.stdout.write('')
        self.stdout.write('Login credentials:')
        self.stdout.write('  Username: admin')
        self.stdout.write('  Password: 123')
        self.stdout.write('')
        self.stdout.write('ServerApp configuration (.env):')
        self.stdout.write('  OAUTH_SERVER_URL=http://127.0.0.1:9004')
        self.stdout.write('  CLIENT_ID=app-client-local')
        self.stdout.write('  CLIENT_SECRET=local-secret')
        self.stdout.write('  REDIRECT_URI=http://localhost:4200/oauth/callback')
        self.stdout.write('=' * 60)
