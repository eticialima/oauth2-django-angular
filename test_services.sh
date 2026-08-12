#!/bin/bash
# Script de teste rápido do sistema OAuth2

echo "=========================================="
echo "TESTE RÁPIDO DO SISTEMA OAUTH2"
echo "=========================================="
echo ""

# Cores para output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

test_passed=0
test_failed=0

# Função para testar endpoint
test_endpoint() {
    local name=$1
    local url=$2
    local expected=$3
    
    echo -n "Testando $name... "
    
    response=$(curl -s -o /dev/null -w "%{http_code}" --max-time 5 "$url" 2>/dev/null)
    
    if [ "$response" = "$expected" ]; then
        echo -e "${GREEN}✓ OK${NC} (HTTP $response)"
        ((test_passed++))
        return 0
    else
        echo -e "${RED}✗ FALHOU${NC} (HTTP $response, esperado $expected)"
        ((test_failed++))
        return 1
    fi
}

echo "1. Testando ServerCas (porta 9004)..."
test_endpoint "Admin do CAS" "http://127.0.0.1:9004/admin/" "302"
test_endpoint "Login CAS" "http://127.0.0.1:9004/api/oauth/login/?client_id=app-client-local" "200"

echo ""
echo "2. Testando ServerApp (porta 8001)..."
test_endpoint "Auth URL endpoint" "http://127.0.0.1:8001/api/oauth/auth-url/" "405"  # POST apenas
test_endpoint "Admin do ServerApp" "http://127.0.0.1:8001/admin/" "302"

echo ""
echo "3. Testando ClientApp (porta 4200)..."
if curl -s --max-time 5 http://localhost:4200/ | grep -q "html"; then
    echo -e "ClientApp Angular... ${GREEN}✓ OK${NC}"
    ((test_passed++))
else
    echo -e "ClientApp Angular... ${RED}✗ FALHOU${NC} (Não está rodando ou não responde)"
    ((test_failed++))
fi

echo ""
echo "=========================================="
echo "RESULTADO DOS TESTES"
echo "=========================================="
echo -e "Testes passados: ${GREEN}$test_passed${NC}"
echo -e "Testes falhados: ${RED}$test_failed${NC}"
echo ""

if [ $test_failed -eq 0 ]; then
    echo -e "${GREEN}✓ Todos os serviços estão funcionando!${NC}"
    echo ""
    echo "Você pode fazer login em:"
    echo "  http://localhost:4200"
    echo ""
    echo "Credenciais:"
    echo "  Username: admin"
    echo "  Password: 123"
    exit 0
else
    echo -e "${YELLOW}⚠ Alguns serviços não estão respondendo.${NC}"
    echo ""
    echo "Verifique se todos os serviços estão rodando:"
    echo "  ServerCas:  cd ServerCas && docker compose ps"
    echo "  ServerApp:  ps aux | grep 'manage.py runserver'"
    echo "  ClientApp:  ps aux | grep 'ng serve'"
    exit 1
fi
