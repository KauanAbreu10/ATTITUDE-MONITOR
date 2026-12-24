# Deploy no Streamlit Cloud

## Passo a passo

### 1. Criar repositório no GitHub
1. Acesse github.com e crie uma conta (se não tiver)
2. Crie um novo repositório chamado `attitude-system`
3. Faça upload dos arquivos do projeto

### 2. Configurar Streamlit Cloud
1. Acesse share.streamlit.io
2. Faça login com sua conta GitHub
3. Clique em "New app"
4. Selecione o repositório `attitude-system`
5. Main file: `dashboard/app.py`

### 3. Configurar secrets (login)
1. No Streamlit Cloud, vá em Settings > Secrets
2. Cole o conteúdo:
```toml
[users]
kauan = "sua_senha_aqui"
admin = "admin123"
operador = "operador123"
```

### 4. Deploy
1. Clique em "Deploy"
2. Aguarde o build (~2 minutos)
3. Acesse o link gerado

## Usuários de teste
- Usuário: admin / Senha: admin123
- Usuário: kauan / Senha: sua_senha_aqui

## Observações
- O sistema fica público na internet
- Login obrigatório para acessar
- Dados são atualizados pelo coletor local
