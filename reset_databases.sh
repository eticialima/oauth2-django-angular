#!/bin/bash
# Script para resetar completamente os bancos de dados e recomeçar

echo "=========================================="
echo "RESET COMPLETO DO PROJETO"
echo "=========================================="
echo ""
echo "Este script vai:"
echo "  1. Parar todos os containers"
echo "  2. Remover volumes do PostgreSQL (ServerCas)"
echo "  3. Remover banco SQLite (ServerApp)"
echo "  4. Recriar tudo do zero"
echo ""
read -p "Deseja continuar? (s/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[SsYy]$ ]]
then
    echo "Cancelado."
    exit 1
fi

echo ""
echo "1. Parando containers do ServerCas..."
cd ServerCas
docker compose down -v

echo ""
echo "2. Removendo banco do ServerApp..."
cd ../ServerApp
rm -f db.sqlite3
echo "   ✓ db.sqlite3 removido"

echo ""
echo "3. Removendo migrações antigas (opcional)..."
find apps/*/migrations -name "*.py" ! -name "__init__.py" -type f -delete 2>/dev/null || true
echo "   ✓ Migrações limpas"

echo ""
echo "4. Aplicando migrações do ServerApp..."
if [ -f "../.venv/Scripts/python" ]; then
    ../.venv/Scripts/python manage.py migrate
elif [ -f "../.venv/bin/python" ]; then
    ../.venv/bin/python manage.py migrate
else
    python manage.py migrate
fi

echo ""
echo "5. Criando superusuário no ServerApp..."
if [ -f "../.venv/Scripts/python" ]; then
    PYTHON_CMD="../.venv/Scripts/python"
elif [ -f "../.venv/bin/python" ]; then
    PYTHON_CMD="../.venv/bin/python"
else
    PYTHON_CMD="python"
fi

$PYTHON_CMD manage.py shell << 'EOF'
from django.contrib.auth.models import User
try:
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser(
            username='admin',
            email='admin@localhost',
            password='123'
        )
        print('✓ Superusuário admin criado no ServerApp')
    else:
        print('✓ Superusuário admin já existe no ServerApp')
except Exception as e:
    print(f'Erro: {e}')
EOF

echo ""
echo "6. Recriando ServerCas com dados iniciais..."
cd ../ServerCas
docker compose up --build -d

echo ""
echo "=========================================="
echo "RESET COMPLETO!"
echo "=========================================="
echo ""
echo "Aguarde ~10 segundos para o ServerCas inicializar..."
sleep 10
echo ""
echo "Credenciais de acesso:"
echo "  Username: admin"
echo "  Password: 123"
echo ""
echo "Para visualizar logs do ServerCas:"
echo "  cd ServerCas && docker compose logs -f"
echo ""
echo "Para iniciar o ServerApp:"
echo "  cd ServerApp"
echo "  source ../.venv/Scripts/activate  # Windows Git Bash"
echo "  python manage.py runserver 0.0.0.0:8001"
echo ""
echo "Para iniciar o ClientApp:"
echo "  cd ClientApp"
echo "  npm start"
echo "=========================================="
