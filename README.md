# Alice — Sua conselheira do dia a dia 🌸

## Arquivos principais
- `Alice.exe` — executável pronto (inicia o servidor e abre o navegador automaticamente).
- `alice_server.py` — servidor web mobile-first com login, sessões e API.
- `alice_brain.py` — cérebro e base de conhecimento da Alice.
- `alice_db.py` — banco SQLite (usuárias, login PBKDF2-SHA256, conversas e rotinas).
- `alice_config.py` — configurações (lê `config.json` e variáveis de ambiente na nuvem).
- `public/` — interface PWA responsiva para celular.
- `Dockerfile`, `Procfile`, `render.yaml` — prontos para hospedar na nuvem.
- `backup_original/` — backup dos arquivos antigos.

## Rodar no PC (executável)
Dê dois cliques em `Alice.exe` (mantenha `config.json` na mesma pasta para usar sua chave de API).

## Hospedar na nuvem (celular de qualquer lugar)
1. Suba esta pasta para um repositório no GitHub (o `.gitignore` já protege `config.json` e `alice.db`).
2. No **Render** (render.com), crie um **New Blueprint** ou **Web Service** apontando para o repositório — ele já usa o `render.yaml` e o `Dockerfile`.
3. Configure as variáveis de ambiente:
   - `ALICE_API_KEY` = sua chave da API
   - `ALICE_BASE_URL` = `https://openrouter.ai/api/v1`
   - `ALICE_MODEL` = `nvidia/nemotron-3.5-super-vl:free`
4. Abra o link `https://...onrender.com` no celular (e use **Adicionar à tela inicial** para instalar como app).
