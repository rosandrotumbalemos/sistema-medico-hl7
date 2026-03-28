#!/bin/bash
# =============================================================
# deploy_github.sh — Script de deploy no GitHub
# Execute uma vez no terminal dentro da pasta "sistema medico"
# =============================================================

set -e  # Para o script se qualquer comando falhar

GITHUB_TOKEN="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"
REPO_NAME="sistema-medico-hl7"
REPO_DESC="Sistema médico para integração HL7 v2.x via protocolo MLLP"

echo "🔍 Obtendo usuário do GitHub..."
GITHUB_USER=$(curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  https://api.github.com/user | python3 -c "import sys,json; print(json.load(sys.stdin)['login'])")

echo "✅ Usuário: $GITHUB_USER"

echo ""
echo "📁 Criando repositório privado no GitHub..."
curl -s \
  -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  https://api.github.com/user/repos \
  -d "{
    \"name\": \"$REPO_NAME\",
    \"description\": \"$REPO_DESC\",
    \"private\": true,
    \"auto_init\": false
  }" | python3 -c "
import sys, json
r = json.load(sys.stdin)
if 'html_url' in r:
    print('✅ Repositório criado:', r['html_url'])
elif 'errors' in r and r['errors'][0]['message'] == 'name already exists on this account':
    print('ℹ️  Repositório já existe — continuando com o push...')
else:
    print('⚠️  Resposta:', json.dumps(r, indent=2))
"

echo ""
echo "⚙️  Configurando git..."
git config --global user.name "$GITHUB_USER"
git config --global user.email "rosandromkt@gmail.com"

echo ""
echo "🗂️  Inicializando repositório local..."
git init
git branch -M main

echo ""
echo "📦 Adicionando arquivos..."
git add .gitignore
git add main.py server.py test_client.py requirements.txt
git add e6-ingest-api/

echo ""
echo "💾 Criando commit inicial..."
git commit -m "feat: sistema médico HL7 — Listener MLLP + E6 Ingest API

- Listener HL7/MLLP em Python 3.11 + asyncio (porta 2575)
- Suporte a mensagens ORU^R01, ORM^O01, ADT^A01
- E6 Ingest API em FastAPI + PostgreSQL
- Parser HL7 para resultado e pedido de exame
- Repasse automático para Core API
- Docker Compose para deploy completo"

echo ""
echo "🚀 Enviando para o GitHub..."
git remote add origin "https://$GITHUB_USER:$GITHUB_TOKEN@github.com/$GITHUB_USER/$REPO_NAME.git"
git push -u origin main

echo ""
echo "=============================================="
echo "✅ Deploy concluído com sucesso!"
echo "🔗 https://github.com/$GITHUB_USER/$REPO_NAME"
echo "=============================================="
