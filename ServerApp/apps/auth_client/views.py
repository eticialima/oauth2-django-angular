import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status

from urllib.parse import urlencode
from .models import UserProfile

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])  # Permite acesso anônimo
def auth_url_view(request):
    """
    Retorna a URL de autenticação do ServerOAuth para o frontend.
    """
    # Usar o endpoint de login personalizado no ServerOAuth
    auth_url = f"{settings.OAUTH_SERVER_URL}/api/oauth/login/"
    params = {
        'next': settings.REDIRECT_URI,  # URL para onde o usuário será redirecionado após o login
        'client_id': settings.CLIENT_ID  # ID do cliente registrado no ServerOAuth
    }
    
    print(params)

    # Construir a URL de login
    auth_url += '?' + '&'.join([f"{key}={value}" for key, value in params.items()])
    
    print("[AUTH_URL] URL de autenticação: ", auth_url)

    return Response({
        'auth_url': auth_url
    })


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def token_exchange_view(request):
    """
    Troca o código de autorização por tokens.
    """
    code = request.data.get('code')
    if not code:
        return Response({'error': 'Código de autorização não fornecido'}, status=400)

    # Troca o código por tokens
    token_url = f"{settings.OAUTH_SERVER_URL}/api/oauth/token-exchange/"
    token_data = {
        'code': code,
        'client_id': settings.CLIENT_ID,
        'client_secret': settings.CLIENT_SECRET,
        'grant_type': 'authorization_code'
    }

    try:
        response = requests.post(
            token_url,
            json=token_data,
            headers={'Content-Type': 'application/json'}
        )
        if response.status_code != 200:
            return Response({'error': 'Falha ao obter token'}, status=400)
            
        # Pega os tokens da resposta
        token_data = response.json()
        print("\n[TOKEN_EXCHANGE] ====== DEBUG ======")
        print(f"[TOKEN_EXCHANGE] Token data: {token_data}")
        
        # Obtém informações do usuário
        userinfo_url = f"{settings.OAUTH_SERVER_URL}/api/oauth/user-info/"
        userinfo_response = requests.get(
            userinfo_url,
            headers={'Authorization': f"Bearer {token_data['access_token']}"}
        )
        print(f"[TOKEN_EXCHANGE] User info response: {userinfo_response.status_code}")
        print(f"[TOKEN_EXCHANGE] User info data: {userinfo_response.json() if userinfo_response.status_code == 200 else None}")
        print("[TOKEN_EXCHANGE] ====================")
        
        if userinfo_response.status_code != 200:
            return Response({'error': 'Falha ao obter informações do usuário'}, status=400)
            
        user_data = userinfo_response.json()  
        user_info = user_data['user']

        print("[TOKEN_EXCHANGE] user_data: ", user_data)
        
        # Cria/atualiza usuário e perfil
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
            
        profile, _ = UserProfile.objects.get_or_create(user=user)
        
        # Atualiza dados do perfil
        profile.server_roles = user_data.get('roles', [])
        profile.server_applications = user_data.get('applications', [])
        profile.access_token = token_data['access_token']
        profile.refresh_token = token_data.get('refresh_token')
        profile.token_expires = timezone.now() + timezone.timedelta(seconds=token_data.get('expires_in', 600))
        profile.save()
        
        return Response({
            'access_token': token_data['access_token'],
            'token_type': 'Bearer',
            'expires_in': token_data.get('expires_in'),
            'refresh_token': token_data.get('refresh_token'),
            'user': {
                'username': user.username,
                'roles': user_data.get('roles', []),
                'applications': user_data.get('applications', [])
            }
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=500)



@api_view(['POST'])
@permission_classes([AllowAny])
def logout_view(request):
    """
    Realiza o logout do usuário no ServerOAuth.
    """
    try:
        # Obter o token do header
        auth = request.headers.get('Authorization')
        if not auth:
            return Response({"error": "Token não fornecido"}, status=400)
            
        # Extrair o token
        token = auth.split(' ')[1] if auth.startswith('Bearer ') or auth.startswith('Token ') else None
        if not token:
            return Response({"error": "Token inválido"}, status=400)
            
        # Fazer logout no ServerOAuth
        logout_url = f"{settings.OAUTH_SERVER_URL}/api/oauth/logout/"
        headers = {'Authorization': f'Bearer {token}'}
        
        print(f"[LOGOUT] Fazendo logout no ServerOAuth: {logout_url}")
        print(f"[LOGOUT] Token: {token}")
        
        response = requests.post(logout_url, headers=headers)
        print(f"[LOGOUT] Status code: {response.status_code}")
        print(f"[LOGOUT] Resposta: {response.text}")
        
        # Se o token foi invalidado ou já estava inválido, limpamos os dados locais
        if response.status_code in [200, 401]: 
            print("[LOGOUT] Perfil limpo com sucesso") 
            return Response({
                "message": "Logout realizado com sucesso",
                "details": response.json()
            })
        else:
            return Response({
                "error": "Erro ao fazer logout no ServerOAuth",
                "details": response.json()
            }, status=response.status_code)
            
    except Exception as e:
        print(f"[LOGOUT] Erro ao fazer logout: {str(e)}")
        return Response({
            "error": f"Erro ao fazer logout: {str(e)}",
            "details": "Erro interno no servidor"
        }, status=500)




@api_view(['GET'])
@permission_classes([AllowAny])
def user_info_view(request):
    """
    Retorna informações do usuário autenticado do Server Client (serverapp).
    """ 
    print("\n[USER INFO] ====== DEBUG ======")
    print(f"[USER INFO] Requisição recebida de: {request.user}")
    print(f"[USER INFO] Headers: {dict(request.headers)}")
    print(f"[USER INFO] Authorization: {request.headers.get('Authorization')}")
    print(f"[USER INFO] Usuário autenticado: {request.user.is_authenticated}")
    print("[USER INFO] ====================")
    
    try:
        # O request.user já está autenticado pelo OAuth2Authentication
        user = request.user
        profile = user.profile  # Usando o related_name 'profile' definido no modelo
        
        # Calcula tempo até expirar
        time_until_expiry = (profile.token_expires - timezone.now()).total_seconds() if profile.token_expires else 0
        
        # Tenta obter um token válido (isso fará o refresh se necessário)
        valid_token = profile.get_valid_token()
        
        # Debug no console do servidor
        print("\n[USER INFO] ====== Token Status ======")
        print("Token válido obtido:", bool(valid_token))
        print("Access Token:", profile.access_token)
        print("Refresh Token:", profile.refresh_token)
        print("Expira em:", profile.token_expires)
        print("Tempo até expirar:", time_until_expiry, "segundos")
        print("[USER INFO] ==========================\n")
        
        return Response({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'groups': [group.name for group in user.groups.all()],
                'permissions': list(user.get_all_permissions())
            }, 
            'roles': profile.server_roles,
            'applications': profile.server_applications,
            'token_debug': {
                'access_token': profile.access_token,
                'refresh_token': profile.refresh_token,
                'token_expires': profile.token_expires.isoformat() if profile.token_expires else None,
                'token_expired': profile.is_token_expired(),
                'token_refreshed': bool(valid_token),
                'time_until_expiry': time_until_expiry
            }
        })
        
    except Exception as e:
        print(f"[USER INFO] Erro: {str(e)}")
        return Response({
            'error': 'Erro ao obter informações do usuário',
            'details': str(e)
        }, status=500)