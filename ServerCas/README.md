# ServerAuth 

## Fluxo OAuth2 com Django OAuth Toolkit

## Visão Geral do Fluxo

O fluxo de autenticação utilizando OAuth2 com Django OAuth Toolkit segue as seguintes etapas:

1. O usuário acessa a aplicação e é redirecionado para a página de login.
2. Após o login, o Django OAuth Toolkit gera um código de autorização.
3. Esse código é enviado para o callback do Angular.
4. O Angular faz uma requisição para o endpoint `/token/` com o código recebido.
5. O Django OAuth Toolkit valida o código e emite um novo Access Token.

---

## Componentes do OAuth2

### Access Tokens
- **O que são:** Tokens de curta duração que permitem acesso aos recursos protegidos.
- **Como são usados:** Enviados no cabeçalho das requisições para autenticar o usuário.
- **Por que são criados a cada logout:** Como medida de segurança. Quando um usuário faz logout, o token atual é invalidado e um novo é gerado no próximo login.

### Grants
- **O que são:** Representam a autorização temporária (código de autorização) concedida pelo usuário à aplicação.
- **Função:** Usados apenas durante o processo de autenticação para trocar por um Access Token.
- **Ciclo de vida:** Criados após um login bem-sucedido e invalidados (deletados) após serem trocados por um Access Token.

### Refresh Tokens
- **O que são:** Tokens de longa duração que permitem obter novos Access Tokens sem que o usuário precise fazer login novamente.
- **Quando usar:** Devem ser utilizados quando o Access Token expira.
- **Implementação:** A configuração `REFRESH_TOKEN_EXPIRE_SECONDS: 86400` (24 horas) já está definida, mas a emissão de Refresh Tokens pode precisar ser habilitada na sua implementação.

### ID Tokens
- **O que são:** Usados principalmente em OpenID Connect (extensão do OAuth2) para fornecer informações de identidade do usuário.
- **Seu caso:** Se você não precisa de OpenID Connect, então ID Tokens não são necessários.

---

## Configuração no Django OAuth Toolkit
A configuração foi atualizada para atender aos requisitos de tempo de sessão (1 semana para o usuário permanecer logado e 10 minutos para o token de acesso):

```python
OAUTH2_PROVIDER = {
    "ACCESS_TOKEN_EXPIRE_SECONDS": 600,  # Tempo de vida do Access Token (10 minutos)
    "REFRESH_TOKEN_EXPIRE_SECONDS": 604800,  # Tempo de vida do Refresh Token (7 dias)
    "ROTATE_REFRESH_TOKENS": True,  # Para gerar um novo Refresh Token ao utilizar o atual
    "ALLOW_REFRESH": True,  # Permite a utilização de Refresh Tokens
}
```

## Fluxo de Refresh Token Implementado

Foi implementado um fluxo completo de refresh token que permite que o usuário permaneça logado por até 1 semana sem precisar fazer login novamente. O fluxo funciona da seguinte forma:

1. Quando o Access Token expira (após 10 minutos)
2. A aplicação cliente faz uma requisição para o endpoint `/refresh-token/` com o Refresh Token
3. O servidor valida o Refresh Token e emite um novo Access Token
4. A aplicação cliente continua fazendo requisições com o novo Access Token

### Endpoint de Refresh Token

Um novo endpoint foi adicionado para permitir a renovação de tokens:

```
POST /refresh-token/
```

Parâmetros necessários:
- `refresh_token`: O refresh token obtido anteriormente
- `client_id`: O ID do cliente OAuth
- `client_secret`: O segredo do cliente OAuth

Resposta:
```json
{
    "access_token": "novo_token_de_acesso",
    "token_type": "Bearer",
    "expires_in": 600,
    "scope": "read write"
}
```

docker exec -it serveroauth python -Xutf8 manage.py dumpdata --indent 2 > initial_data.json
