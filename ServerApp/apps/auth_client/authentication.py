import requests
from django.conf import settings
from django.utils import timezone
from rest_framework import authentication
from rest_framework import exceptions
from auth_client.models import UserProfile
from django.contrib.auth import get_user_model

User = get_user_model()

class OAuth2Authentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        print("\n[OAuth2Authentication]")
        print("\n[AUTH] Iniciando autenticação OAuth2...")

        # Obter o token do header Authorization
        auth = request.headers.get('Authorization')
        if not auth:
            print("[AUTH] Sem header Authorization")
            return None

        try:
            # Aceita tanto "Bearer" quanto "Token" como prefixo
            if auth.startswith('Bearer '):
                token = auth.split(' ')[1]
            elif auth.startswith('Token '):
                token = auth.split(' ')[1]
            else:
                print("[AUTH] Header não começa com Bearer ou Token")
                return None
                
            print(f"[AUTH] Token extraído: {token}")
            
            # Primeiro tenta encontrar o token no cache local
            try:
                profile = UserProfile.objects.get(access_token=token)
                user = profile.user
                
                # Se o token ainda é válido, usa o cache local
                if not profile.is_token_expired():
                    print("[AUTH] Token válido encontrado no cache local")
                    return (user, token)
                    
                print("[AUTH] Token local expirou, tentando renovar...")
                # Token expirou, tenta renovar
                new_token = profile.get_valid_token()
                if new_token:
                    print("[AUTH] Token renovado com sucesso")
                    return (user, new_token)
                    
            except UserProfile.DoesNotExist:
                print("[AUTH] Token não encontrado no cache local")
                
            # Se chegou aqui, precisa validar com o ServerOAuth
            print("[AUTH] Validando token com ServerOAuth...")
            userinfo_url = f"{settings.OAUTH_SERVER_URL}/api/oauth/user-info/"
            headers = {'Authorization': f'Bearer {token}'}
            
            response = requests.get(userinfo_url, headers=headers)
            if response.status_code != 200:
                print("[AUTH] Token inválido ou expirado")
                raise exceptions.AuthenticationFailed('Token inválido')
                
            # Token é válido, atualiza ou cria o perfil
            user_data = response.json()
            user_info = user_data['user']
            
            print("[AUTH] Dados do usuário:", user_info)

            # Cria ou atualiza o usuário com todos os dados
            try:
                user = User.objects.get(username=user_info['username']) 
            except User.DoesNotExist:
                # Cria um novo usuário com todos os dados
                user = User.objects.create(
                    username=user_info['username'],
                    email=user_info.get('email', ''),
                    first_name=user_info.get('first_name', ''),
                    last_name=user_info.get('last_name', '')
                )
            
            # Cria ou atualiza o perfil
            profile, _ = UserProfile.objects.get_or_create(user=user)
            
            # Atualiza os dados do perfil
            profile.access_token = token
            profile.server_roles = user_data.get('roles', [])
            profile.server_applications = user_data.get('applications', [])
            profile.token_expires = timezone.now() + timezone.timedelta(minutes=10)
            profile.save()
            
            print(f"[AUTH] Usuário autenticado: {user.username}")
            return (user, token)
            
        except requests.RequestException as e:
            print(f"[AUTH] Erro ao validar token: {str(e)}")
            raise exceptions.AuthenticationFailed('Erro ao validar token com o ServerOAuth')
        except Exception as e:
            print(f"[AUTH] Erro inesperado: {str(e)}")
            raise exceptions.AuthenticationFailed('Erro inesperado na autenticação')
    
    def authenticate_header(self, request):
        return 'Bearer'  