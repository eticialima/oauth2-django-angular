from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.conf import settings
import requests


class AppPermission(models.Model):
    """
    Permissões específicas da aplicação.
    Na abordagem híbrida, cada aplicação gerencia suas próprias permissões.
    """
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.name


class RolePermission(models.Model):
    """
    Mapeamento entre papéis (roles) do ServerOAuth e permissões específicas da aplicação.
    Isso permite que a aplicação mapeie os papéis de alto nível do ServerOAuth para
    permissões específicas da aplicação.
    """
    role_name = models.CharField(max_length=100)
    permission = models.ForeignKey(AppPermission, on_delete=models.CASCADE)
    
    class Meta:
        unique_together = ('role_name', 'permission')
    
    def __str__(self):
        return f"{self.role_name} - {self.permission.name}"


class UserProfile(models.Model):
    """
    Perfil de usuário que armazena informações adicionais do ServerOAuth.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    server_id = models.IntegerField(null=True, blank=True)
    server_roles = models.JSONField(default=list)
    server_applications = models.JSONField(default=list)
    access_token = models.CharField(max_length=255, blank=True)
    refresh_token = models.CharField(max_length=255, blank=True, null=True)
    token_expires = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return self.user.username
    
    def has_role(self, role_name):
        """
        Verifica se o usuário tem um determinado papel (role).
        """
        return role_name in [role.get('name') for role in self.server_roles]
    
    def get_group_permissions(self):
        return self.user.get_group_permissions()
    
    def get_permissions(self):
        """
        Obtém todas as permissões do usuário com base em seus papéis (roles).
        """
        permissions = []
        for role in self.server_roles:
            role_perms = RolePermission.objects.filter(role_name=role.get('name'))
            for role_perm in role_perms:
                permissions.append(role_perm.permission) 
        return set(permissions)
    
    def has_permission(self, permission_name):
        """
        Verifica se o usuário tem uma determinada permissão.
        """
        return permission_name in [p.name for p in self.get_permissions()]
        
    def is_token_expired(self):
        """
        Verifica se o token de acesso expirou.
        """
        if not self.token_expires:
            return True
        return self.token_expires <= timezone.now()
        
    def get_valid_token(self):
        """
        Retorna um token válido, renovando-o se necessário.
        """
        print("\n[TOKEN] ====== Verificando Token ======")
        print(f"[TOKEN] Access Token atual: {self.access_token}")
        print(f"[TOKEN] Refresh Token: {self.refresh_token}")
        print(f"[TOKEN] Expira em: {self.token_expires}")
        print(f"[TOKEN] Token expirado? {self.is_token_expired()}")
        
        if not self.is_token_expired():
            print("[TOKEN] Token ainda válido")
            print("[TOKEN] ============================\n")
            return self.access_token
            
        if not self.refresh_token:
            return None
            
        # Tenta renovar o token
        try:
            refresh_url = f"{settings.OAUTH_SERVER_URL}/api/oauth/refresh-token/"
            response = requests.post(
                refresh_url,
                json={
                    'refresh_token': self.refresh_token,
                    'client_id': settings.CLIENT_ID,
                    'client_secret': settings.CLIENT_SECRET
                }
            )
            
            if response.status_code != 200:
                print(f"[TOKEN] Erro ao renovar token: {response.status_code} - {response.text}")
                return None
                
            token_data = response.json()
            print(f"[TOKEN] Resposta do servidor: {token_data}")
            
            self.access_token = token_data['access_token']
            self.refresh_token = token_data.get('refresh_token', self.refresh_token)
            self.token_expires = timezone.now() + timezone.timedelta(seconds=token_data.get('expires_in', 600))
            self.save()
            
            print("[TOKEN] Token renovado com sucesso!")
            print(f"[TOKEN] Novo Access Token: {self.access_token}")
            print(f"[TOKEN] Novo Refresh Token: {self.refresh_token}")
            print(f"[TOKEN] Nova data de expiração: {self.token_expires}")
            print("[TOKEN] ============================\n")
            
            return self.access_token
            
        except Exception as e:
            print(f"[TOKEN] Erro ao renovar token: {str(e)}")
            return None
