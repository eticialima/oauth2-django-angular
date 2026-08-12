from django.contrib.auth import authenticate, login
from django.contrib.auth.hashers import check_password
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.utils import timezone 
from django.shortcuts import render, redirect
from django.http import JsonResponse 
from django.db.models import Q 

from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action, api_view, permission_classes

from oauth2_provider.models import (
    AccessToken, RefreshToken, Grant, Application as OAuth2Application)
from oauth2_provider.settings import oauth2_settings 
from oauth2_provider.scopes import get_scopes_backend 
            
from datetime import datetime, timedelta
import uuid
import json

from server_oauth.models import (
    ApplicationAccess, UserRole, UserRoleAssignment
)
from server_oauth.serializers import (
    ApplicationSerializer, UserRoleSerializer, UserRoleAssignmentSerializer,
    ApplicationAccessSerializer, TokenSerializer, LoginSerializer
) 
 

class ApplicationViewSet(viewsets.ModelViewSet):
    """
    API endpoint para gerenciar aplicações OAuth2.
    """
    queryset = OAuth2Application.objects.all()
    serializer_class = ApplicationSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def perform_create(self, serializer):
        # Gerar client_id e client_secret automaticamente
        instance = serializer.save(
            client_id=str(uuid.uuid4()),
            client_secret=str(uuid.uuid4())
        )
        return instance
    
    @action(detail=True, methods=['post'])
    def reset_secret(self, request, pk=None):
        """
        Redefinir o client_secret de uma aplicação.
        """
        application = self.get_object()
        application.client_secret = str(uuid.uuid4())
        application.save()
        return Response({
            'client_secret': application.client_secret
        })

class ApplicationAccessViewSet(viewsets.ModelViewSet):
    """
    API endpoint para gerenciar acessos às aplicações.
    """
    queryset = ApplicationAccess.objects.all()
    serializer_class = ApplicationAccessSerializer
    permission_classes = [permissions.IsAdminUser]

class UserRoleViewSet(viewsets.ModelViewSet):
    """
    API endpoint para gerenciar papéis de usuários.
    """
    queryset = UserRole.objects.all()
    serializer_class = UserRoleSerializer
    permission_classes = [permissions.IsAdminUser]

class UserRoleAssignmentViewSet(viewsets.ModelViewSet):
    """
    API endpoint para gerenciar atribuições de papéis aos usuários.
    """
    queryset = UserRoleAssignment.objects.all()
    serializer_class = UserRoleAssignmentSerializer
    permission_classes = [permissions.IsAdminUser]



@csrf_protect
def login_view(request):
    """
    View personalizada para login no ServerOAuth.
    """
    print("[LOGIN] GET:", request.GET, "POST:", request.POST)


    error_message = None
    
    # Captura os parâmetros tanto do GET quanto do POST
    client_id = request.GET.get('client_id') or request.POST.get('client_id')
    
    application = None
    next_url = request.GET.get('next') or request.POST.get('next')
    if client_id:
        application = OAuth2Application.objects.filter(client_id=client_id).first()

    if application:
        next_url = application.redirect_uris
    elif not next_url:
        next_url = '/'
    
    # print("[LOGIN] Next URL:", next_url)
    
    # Verifica se o método é POST
    if request.method == 'POST':
        # print("[LOGIN] Recebido dados de login:", request.POST) 

        username = request.POST.get('username')
        password = request.POST.get('password')

        if not client_id:
            error_message = 'Erro na autenticação entre em contato com o suporte'
            return render(request, 'server_auth/login.html', {
                'next': next_url,
                'client_id': client_id,
                'error_message': error_message
            })
            
        try:
            # Autentica o usuário
            user = authenticate(request, username=username, password=password)
            
            # Se não conseguiu por username, tenta por email
            if not user:
                from django.contrib.auth import get_user_model
                User = get_user_model()
                try:
                    user_obj = User.objects.get(email=username)
                    if user_obj.check_password(password):
                        user = user_obj
                except User.DoesNotExist:
                    user = None
                    
            print("[LOGIN] Usuário autenticado:", user)
            
            if user is not None:
                # Verifica se o usuário tem acesso à aplicação específica
                application = OAuth2Application.objects.get(client_id=client_id)
                print("[LOGIN] Aplicação encontrada:", application)

                print("[LOGIN] Verificando acesso à aplicação...")

                # Verifica se o usuário tem acesso à aplicação
                user_groups = user.groups.all()
                has_access = ApplicationAccess.objects.filter(
                    Q(user=user) |
                    Q(group__in=user_groups),
                    application=application
                ).exists()

                print("[LOGIN] Acesso encontrado:", has_access)

                if not has_access:
                    error_message = 'Acesso negado à aplicação'
                    return render(request, 'server_auth/login.html', {
                        'next': next_url,
                        'client_id': client_id,
                        'error_message': error_message
                    })
                
                # Faz login do usuário
                login(request, user)
                 
                # Gera um código único
                code = uuid.uuid4().hex
                
                print("[LOGIN] Código de autorização gerado:", code)

                # Calcula a data de expiração
                expires_in = oauth2_settings.ACCESS_TOKEN_EXPIRE_SECONDS
                expires = datetime.now() + timedelta(seconds=expires_in)

                # Cria um Grant com o código
                grant = Grant.objects.create(
                    user=user,
                    code=str(code),
                    application=application,
                    expires=expires,
                    redirect_uri=application.redirect_uris,
                    scope=' '.join(get_scopes_backend().get_all_scopes().keys())
                )

                print("[LOGIN] Grant criado:", grant)

                # Redireciona para a URL de callback com o código
                redirect_uri = f"{application.redirect_uris}?code={str(code)}"
                print("[LOGIN] Redirecionando para:", redirect_uri)
                
                return redirect(redirect_uri)
            else:
                error_message = 'Credenciais inválidas. Por favor, tente novamente.'
                
        except OAuth2Application.DoesNotExist:
            error_message = 'Erro na autenticação entre em contato com o suporte'
        except Exception as e:
            error_message = f'Erro durante o login: {str(e)}'
            print(f"[LOGIN] Erro: {str(e)}")
    
    # Carregar Informações da Aplicação inicialmente (cada Servidor pode ter uma logo diferente)
    if application:
        print("[LOGIN] Aplicação encontrada:", application)
    elif client_id:
        error_message = error_message or 'Aplicação cliente não encontrada. Verifique o client_id.'
    else:
        error_message = error_message or 'client_id não informado.'


    return render(request, 'server_auth/login.html', {
        'next': next_url,
        'client_id': client_id,
        'error_message': error_message, 
    })


@csrf_exempt
def token_exchange_view(request):
    """
    Troca um código de autorização por tokens de acesso.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            data = request.POST.dict()

        code = data.get('code')
        client_id = data.get('client_id')
        client_secret = data.get('client_secret')
        
        print(f"[TOKEN_EXCHANGE] Recebido código: {code}")
        print(f"[TOKEN_EXCHANGE] Dados recebidos: {data}")
        
        if not code:
            return JsonResponse({
                'error': 'invalid_request',
                'error_description': 'Código de autorização não fornecido'
            }, status=400)
            
        try:
            # Verifica se o código é válido
            grant = Grant.objects.get(code=code, expires__gt=timezone.now())
            print(f"[TOKEN_EXCHANGE] Grant encontrado: {grant}")
            
            # Verifica se o client_id e client_secret estão corretos
            application = OAuth2Application.objects.get(client_id=client_id)
            print("[TOKEN_EXCHANGE] Application client_secret:", application.client_secret)
            print(f"[TOKEN_EXCHANGE] client_id da aplicação model: Application: {client_secret}")

            # Compatibilidade: aceita segredo em texto puro ou hash já persistido no DOT.
            secret_matches = (
                client_secret == application.client_secret or
                check_password(client_secret, application.client_secret)
            )
            if not secret_matches:
                return JsonResponse({
                    'error': 'invalid_client',
                    'error_description': 'Client secret inválido'
                }, status=401)

            print("[TOKEN_EXCHANGE] Verificando acesso à aplicação...") 
 
            user_groups = grant.user.groups.all()
            has_access = ApplicationAccess.objects.filter(
                Q(user=grant.user) |
                Q(group__in=user_groups),
                application=application
            ).exists()
            
            if not has_access:
                return JsonResponse({
                    'error': 'access_denied',
                    'error_description': 'Usuário não tem acesso à aplicação'
                }, status=403) 

            token = uuid.uuid4().hex
            expires_in = oauth2_settings.ACCESS_TOKEN_EXPIRE_SECONDS
            expires = timezone.now() + timedelta(seconds=expires_in)

            access_token = AccessToken.objects.create(
                user=grant.user,
                token=token,
                application=application,
                expires=expires,
                scope=grant.scope
            )

            # Criar refresh token junto com access token
            refresh_token_value = uuid.uuid4().hex
            refresh_token_expires = timezone.now() + timedelta(seconds=oauth2_settings.REFRESH_TOKEN_EXPIRE_SECONDS)
            
            refresh_token = RefreshToken.objects.create(
                user=grant.user,
                token=refresh_token_value,
                application=application,
                access_token=access_token
                # O modelo RefreshToken não tem campo 'expires'
            )

            print(f"[TOKEN_EXCHANGE] Token de acesso gerado: {token}")
            print(f"[TOKEN_EXCHANGE] Expira em: {expires}")
            print(f"[TOKEN_EXCHANGE] Refresh token gerado: {refresh_token_value}")
            print(f"[TOKEN_EXCHANGE] Refresh token expira em: {refresh_token_expires} (gerenciado pelo Django OAuth Toolkit)")
            
            # Invalida o grant usado
            grant.delete()

            return JsonResponse({
                'access_token': token,
                'token_type': 'Bearer',
                'expires_in': expires_in,
                'refresh_token': refresh_token_value,
                'refresh_token_expires_in': oauth2_settings.REFRESH_TOKEN_EXPIRE_SECONDS,
                'scope': grant.scope
            })

        except Grant.DoesNotExist:
            return JsonResponse({
                'error': 'invalid_grant',
                'error_description': 'Código de autorização inválido ou expirado'
            }, status=400)
            
        except OAuth2Application.DoesNotExist:
            return JsonResponse({
                'error': 'invalid_client',
                'error_description': 'Cliente não encontrado'
            }, status=401)
            
        except Exception as e:
            print(f"[DEBUG] Erro: {str(e)}")
            return JsonResponse({
                'error': 'server_error',
                'error_description': 'Erro interno do servidor'
            }, status=500)
    
    return JsonResponse({
        'error': 'invalid_request',
        'error_description': 'Método não permitido'
    }, status=405)


@method_decorator(csrf_exempt, name='dispatch')
class TokenView(APIView):
    """
    Endpoint para obter tokens OAuth2.
    """
    permission_classes = []
    
    def post(self, request, *args, **kwargs):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        username = data.get('username')
        password = data.get('password')
        client_id = data.get('client_id')
        client_secret = data.get('client_secret', '')
        grant_type = data.get('grant_type')
        
        try:
            application = OAuth2Application.objects.get(client_id=client_id)
        except OAuth2Application.DoesNotExist:
            return Response({
                'error': 'invalid_client',
                'error_description': 'Cliente inválido'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        if application.client_type == 'confidential':
            if application.client_secret != client_secret:
                return Response({
                    'error': 'invalid_client',
                    'error_description': 'Client secret inválido'
                }, status=status.HTTP_401_UNAUTHORIZED)
        
        ALLOWED_GRANT_TYPES = ['password', 'authorization_code']
        if grant_type not in ALLOWED_GRANT_TYPES:
            return Response({
                'error': 'unsupported_grant_type',
                'error_description': f'Grant type must be one of: {", ".join(ALLOWED_GRANT_TYPES)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        user = authenticate(username=username, password=password)
        if user is None or not user.is_active:
            return Response({
                'error': 'invalid_grant',
                'error_description': 'Credenciais inválidas'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        # Gerar tokens
        expires = timezone.now() + timedelta(seconds=oauth2_settings.ACCESS_TOKEN_EXPIRE_SECONDS)
        access_token = AccessToken.objects.create(
            user=user,
            application=application,
            expires=expires,
            token=uuid.uuid4().hex,
            scope='read write'
        )
        
        refresh_token = RefreshToken.objects.create(
            user=user,
            application=application,
            token=uuid.uuid4().hex,
            access_token=access_token
        )
        
        token_data = {
            'access_token': access_token.token,
            'token_type': 'Bearer',
            'expires_in': oauth2_settings.ACCESS_TOKEN_EXPIRE_SECONDS,
            'refresh_token': refresh_token.token,
            'scope': access_token.scope
        }
        
        return Response(TokenSerializer(token_data).data)


@csrf_exempt
def refresh_token_view(request):
    """
    Endpoint para renovar tokens usando refresh token.
    Permite que o usuário permaneça logado sem precisar fazer login novamente.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            data = request.POST.dict()

        refresh_token_value = data.get('refresh_token')
        client_id = data.get('client_id')
        client_secret = data.get('client_secret')
        
        print(f"[REFRESH_TOKEN] Recebido refresh token: {refresh_token_value}")
        
        if not refresh_token_value:
            return JsonResponse({
                'error': 'invalid_request',
                'error_description': 'Refresh token não fornecido'
            }, status=400)
            
        try:
            # Verifica se o refresh token é válido
            refresh_token = RefreshToken.objects.get(
                token=refresh_token_value
                # O modelo RefreshToken não tem campo 'expires'
            )
            
            # Verifica se o client_id e client_secret estão corretos
            application = OAuth2Application.objects.get(client_id=client_id)
            
            if client_secret != application.client_secret:
                return JsonResponse({
                    'error': 'invalid_client',
                    'error_description': 'Client secret inválido'
                }, status=401)
            
            # Gera um novo access token
            token = uuid.uuid4().hex
            expires_in = oauth2_settings.ACCESS_TOKEN_EXPIRE_SECONDS
            expires = timezone.now() + timedelta(seconds=expires_in)
            
            # Invalida o access token anterior se ainda existir
            try:
                old_access_token = refresh_token.access_token
                old_access_token.delete()
            except:
                pass
            
            # Cria um novo access token
            access_token = AccessToken.objects.create(
                user=refresh_token.user,
                token=token,
                application=application,
                expires=expires,
                scope=refresh_token.access_token.scope if refresh_token.access_token else ''
            )
            
            # Atualiza o refresh token para apontar para o novo access token
            refresh_token.access_token = access_token
            refresh_token.save()
            
            print(f"[REFRESH_TOKEN] Novo token de acesso gerado: {token}")
            print(f"[REFRESH_TOKEN] Expira em: {expires}")
            
            return JsonResponse({
                'access_token': token,
                'token_type': 'Bearer',
                'expires_in': expires_in,
                'scope': access_token.scope
            })
            
        except RefreshToken.DoesNotExist:
            return JsonResponse({
                'error': 'invalid_grant',
                'error_description': 'Refresh token inválido ou expirado'
            }, status=400)
            
        except OAuth2Application.DoesNotExist:
            return JsonResponse({
                'error': 'invalid_client',
                'error_description': 'Cliente não encontrado'
            }, status=401)
            
        except Exception as e:
            print(f"[DEBUG] Erro: {str(e)}")
            return JsonResponse({
                'error': 'server_error',
                'error_description': 'Erro interno do servidor'
            }, status=500)
    
    return JsonResponse({
        'error': 'invalid_request',
        'error_description': 'Método não permitido'
    }, status=405)


class UserInfoView(APIView):
    """
    Endpoint para obter informações do usuário autenticado.
    """
    permission_classes = []

    def get(self, request, *args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        print(f"[USER_INFO] Authorization header: {auth_header}")

        if not auth_header.startswith('Bearer '):
            return Response({
                'error': 'invalid_request',
                'error_description': 'Token não fornecido'
            }, status=status.HTTP_401_UNAUTHORIZED)

        token = auth_header.split(' ')[1]
        print(f"[USER_INFO] Token recebido: {token}")

        try:
            access_token = AccessToken.objects.get(token=token)
            print(f"[USER_INFO] Token encontrado para usuário: {access_token.user}")

            if access_token.is_expired():
                return Response({
                    'error': 'invalid_token',
                    'error_description': 'Token expirado'
                }, status=status.HTTP_401_UNAUTHORIZED)

            user = access_token.user
            
            # Obter papéis (roles) do usuário
            role_assignments = UserRoleAssignment.objects.filter(user=user).select_related('role')
            roles = [
                {
                    'id': ra.role.id,
                    'name': ra.role.name,
                    'description': ra.role.description
                }
                for ra in role_assignments
            ]

            # Obter aplicações permitidas
            app_access = ApplicationAccess.objects.filter(
                Q(user=user) |
                Q(group__in=user.groups.all())
            ).select_related('application')
            applications = [
                {
                    'id': aa.application.id,
                    'name': aa.application.name, 
                    'group': aa.group.name if aa.group else None,
                    'client_id': aa.application.client_id
                }
                for aa in app_access
            ]

            return Response({
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'groups': [{ 'id': g.id, 'name': g.name } for g in user.groups.all()]
                },
                'roles': roles,
                'applications': applications
            })

        except AccessToken.DoesNotExist:
            return Response({
                'error': 'invalid_token',
                'error_description': 'Token inválido'
            }, status=status.HTTP_401_UNAUTHORIZED)

        except Exception as e:
            print(f"[USER_INFO] Erro inesperado: {str(e)}")
            return Response({
                'error': 'server_error',
                'error_description': 'Erro interno do servidor'
            }, status=status.HTTP_500)

 
@api_view(['POST'])
@permission_classes([AllowAny])
def logout_view(request):
    """
    Invalida o token OAuth2 do usuário.
    """
    try:
        # Obter o token do header
        auth = request.headers.get('Authorization')
        if not auth or not auth.startswith('Bearer '):
            return Response({'error': 'Token não fornecido'}, status=401)
            
        token = auth.split(' ')[1]
        print(f"[LOGOUT] Recebido token: {token}")
        
        # Invalidar o token
        try:
            access_token = AccessToken.objects.get(token=token)
            print(f"[LOGOUT] Token encontrado para usuário: {access_token.user}")
            
            # Invalidar o token
            print(f"[LOGOUT] Invalidando access token: {access_token.token}")
            access_token.delete()
            
            print("[LOGOUT] Access token invalidado com sucesso")
            
            # Tentar invalidar o refresh token se existir
            try:
                if hasattr(access_token, 'refresh_token') and access_token.refresh_token:
                    print(f"[LOGOUT] Invalidando refresh token: {access_token.refresh_token}")
                    access_token.refresh_token.delete()
                    print("[LOGOUT] Refresh token invalidado com sucesso")
                else:
                    print("[LOGOUT] Nenhum refresh token encontrado para invalidar")
            except Exception as e:
                print(f"[LOGOUT] Erro ao invalidar refresh token: {str(e)}")
                # Não retorna erro porque o importante é invalidar o access token
                
            return Response({
                'message': 'Logout realizado com sucesso',
                'details': 'Access token invalidado'
            })
            
        except AccessToken.DoesNotExist:
            print("[LOGOUT] Token não encontrado")
            return Response({
                'message': 'Token já estava inválido',
                'details': 'O token fornecido não existe mais'
            })
            
    except Exception as e:
        print(f"[LOGOUT] Erro: {str(e)}")
        return Response({'error': str(e)}, status=500)
