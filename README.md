# Receita Odonto — Green Professional + Google Login

Aplicação Flask mobile-first para pesquisa de medicamentos, coleta de informações do paciente e visualização imediata de um resumo da receita.

## O que mudou

- Login **somente com Google**.
- Não existe cadastro local, senha própria ou criação de conta.
- **Qualquer conta Google** pode entrar; não há whitelist de domínio.
- O login permanece ao iniciar uma nova busca.
- A antiga caixa "Posologia protegida" foi removida.
- O resultado agora mostra imediatamente um **Resumo da Receita**, com paciente, medicamento, via, apresentações e a conta Google conectada.
- Dose, frequência, duração e quantidade continuam sem geração automática; o resumo informa que esses campos dependem de avaliação/protocolo profissional.
- Layout otimizado para celular e também responsivo no desktop.

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

## Configurar Google OAuth

No Google Cloud Console, crie um OAuth Client do tipo **Web application** e coloque no `.env`:

```env
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
```

Adicione a URL de callback autorizada:

### Local

```text
http://127.0.0.1:5000/auth/google/callback
```

### Produção

```text
https://SEU-DOMINIO.com/auth/google/callback
```

Em produção com HTTPS:

```env
SESSION_COOKIE_SECURE=1
```

O endpoint `/healthz` informa se as credenciais Google foram carregadas, sem expor os segredos.

## Segurança clínica

O "Resumo da Receita" é uma visualização de apoio e não uma prescrição digital assinada. A aplicação não calcula automaticamente dose, intervalo, duração ou quantidade de medicamentos de prescrição.
