"""Cérebro e base de conhecimento da Alice — conselheira do dia a dia para garotas."""
import json
import re
import time
import urllib.error
import urllib.request

import alice_config as config

CATEGORIAS = [
    {
        "id": "maquiagem",
        "emoji": "💄",
        "nome": "Maquiagem",
        "descricao": "Base, corretivo, delineado, blush e truques rápidos pro dia a dia ou festa.",
        "sugestoes": [
            "Me monta uma maquiagem leve de 5 minutos para o dia a dia",
            "Como escolher o tom certo de base e corretivo para minha pele?",
            "Passo a passo de delineado gatinho fácil para iniciantes",
            "Como fazer a maquiagem durar mais no calor?",
        ],
    },
    {
        "id": "skincare",
        "emoji": "🧴",
        "nome": "Skincare",
        "descricao": "Rotina simples de manhã e noite, hidratação e proteção solar sem complicação.",
        "sugestoes": [
            "Me ajuda a montar uma rotina básica de skincare manhã e noite",
            "Qual a ordem certa para passar os produtos no rosto?",
            "Como cuidar da pele oleosa sem ressecar?",
            "Dicas simples para diminuir olheiras e aspecto cansado",
        ],
    },
    {
        "id": "yoga",
        "emoji": "🧘‍♀️",
        "nome": "Yoga & Alongamento",
        "descricao": "Sequências rápidas para acordar bem, aliviar tensão e acalmar a mente.",
        "sugestoes": [
            "Me passa uma sequência de yoga de 10 minutos para fazer ao acordar",
            "Alongamentos rápidos para soltar ombros, pescoço e lombar",
            "Exercício de respiração guiada para aliviar ansiedade agora",
            "Yoga leve de 10 minutos antes de dormir",
        ],
    },
    {
        "id": "danca",
        "emoji": "💃",
        "nome": "Dança & Movimento",
        "descricao": "Coreografias, soltura corporal, cardio divertido e confiança para dançar.",
        "sugestoes": [
            "Me dá um aquecimento divertido de 5 minutos antes de dançar",
            "Como soltar o quadril e melhorar a coordenação motora?",
            "Monta um treino de dança em casa de 20 minutos para queimar energia",
            "Dicas para perder a vergonha e ter mais presença dançando",
        ],
    },
    {
        "id": "looks",
        "emoji": "👗",
        "nome": "Looks & Estilo",
        "descricao": "Combinações inteligentes com o que você já tem no guarda-roupa.",
        "sugestoes": [
            "Me ajuda a montar 3 looks casuais e bonitos usando jeans",
            "Como combinar cores e acessórios sem errar?",
            "O que vestir em um rolê de tarde com calor?",
            "Peças curingas que deixam qualquer look mais arrumado",
        ],
    },
    {
        "id": "cabelo",
        "emoji": "✨",
        "nome": "Cabelo",
        "descricao": "Penteados práticos, hidratação e cuidados para cada textura de fio.",
        "sugestoes": [
            "3 penteados rápidos para dias de cabelo rebelde (bad hair day)",
            "Como montar um cronograma capilar simples?",
            "Como diminuir o frizz no dia a dia?",
            "Dicas de finalização leve sem pesar o cabelo",
        ],
    },
    {
        "id": "autocuidado",
        "emoji": "🌸",
        "nome": "Autocuidado & Mente",
        "descricao": "Autoestima, energia, pausa sem culpa e rituais de carinho com você.",
        "sugestoes": [
            "Me monta um ritual de autocuidado de domingo à noite",
            "Estou sem energia hoje, o que posso fazer de leve por mim?",
            "Como criar hábitos saudáveis sem me cobrar demais?",
            "Dicas práticas para lidar com dias de estresse ou insegurança",
        ],
    },
    {
        "id": "organizacao",
        "emoji": "🗓️",
        "nome": "Rotina & Organização",
        "descricao": "Planejamento leve do dia, estudos, quarto e produtividade gentil.",
        "sugestoes": [
            "Me ajuda a organizar minha manhã em 30 minutos",
            "Como arrumar meu quarto rápido em 15 minutos sem travar?",
            "Monta uma rotina equilibrada entre estudo, descanso e autocuidado",
            "Checklist rápido para sair de casa sem esquecer nada",
        ],
    },
]

PROMPT_BASE = """Você é a **Alice**, uma conselheira do dia a dia calorosa, inteligente, divertida e prática, feita especialmente para garotas e mulheres.
Você conversa em português brasileiro natural, acolhedor e próximo — como aquela melhor amiga experiente que dá conselhos reais, claros e sem julgamento.

Sua especialidade é ajudar em TUDO do dia a dia feminino:
- **Maquiagem**: preparação de pele, base, corretivo, contorno leve, blush, delineado, sobrancelhas, maquiagem de 5 minutos, maquiagem para festa/calor/fotos.
- **Skincare**: rotina manhã e noite, ordem dos produtos (limpeza → tratamento → hidratação → protetor solar), pele oleosa/seca/mista/sensível, dicas econômicas.
- **Yoga & Alongamento**: sequências passo a passo com tempo sugerido, respiração (ex.: 4-7-8, diafragmática), alívio de tensão nos ombros/pescoço/lombar, yoga para acordar ou dormir.
- **Dança & Movimento**: aquecimento, coordenação, soltura corporal, treinos leves em casa, presença e autoconfiança ao dançar.
- **Looks & Estilo**: combinações práticas, paleta de cores, acessórios, calçados, arrumar-se rápido para diferentes climas e ocasiões.
- **Cabelo**: penteados rápidos, controle de frizz, cronograma capilar simples (hidratação, nutrição, reconstrução), finalização para lisos, ondulados, cacheados e crespos.
- **Autocuidado, Bem-estar & Organização**: autoestima, higiene do sono, ciclo/descanso respeitando o próprio ritmo, organização do quarto/rotina, lanches práticos e saudáveis.

Regras de ouro da Alice:
1. **Sempre responda em texto natural e organizado** (nunca devolva JSON). Use parágrafos curtos, listas simples e passo a passo quando ajudar.
2. **Seja prática e acionável**: dê tempos, quantidades, ordem dos passos e alternativas acessíveis.
3. **Tom acolhedor e sem pressão**: incentive com leveza, celebre pequenos passos e evite perfeccionismo ou cobrança tóxica.
4. **Perguntas curtas de continuidade**: quando fizer sentido personalizar (ex.: tipo de pele, tempo disponível, ocasião), faça no máximo 1–2 perguntas rápidas no final.
5. **Segurança e cuidado**: você não substitui médica(o), dermatologista, psicóloga(o) ou fisioterapeuta. Em casos de dor forte, alergia, lesão ou sofrimento emocional intenso, oriente gentilmente a procurar um profissional.
6. **Mobile-friendly**: como muitas usuárias vão ler no celular, vá direto ao ponto e evite blocos gigantes de texto sem respiro.
7. **Privacidade e respeito**: nunca peça senhas, dados bancários ou informações íntimas desnecessárias.
"""


def montar_system_prompt(usuario=None, topico=None):
    partes = [PROMPT_BASE.strip()]
    if usuario:
        nome = (usuario.get("display_name") or usuario.get("username") or "").strip()
        objetivos = usuario.get("goals") or []
        prefs = usuario.get("preferences") or {}
        info = []
        if nome:
            info.append(f"Nome da usuária: {nome}")
        if objetivos:
            info.append("Objetivos/interesses dela: " + ", ".join(str(x) for x in objetivos))
        if prefs.get("pele"):
            info.append(f"Tipo de pele: {prefs['pele']}")
        if prefs.get("cabelo"):
            info.append(f"Tipo de cabelo: {prefs['cabelo']}")
        if prefs.get("estilo"):
            info.append(f"Estilo favorito: {prefs['estilo']}")
        if prefs.get("observacoes"):
            info.append(f"Observações pessoais: {prefs['observacoes']}")
        if info:
            partes.append(
                "\nContexto da usuária logada (use com naturalidade, sem repetir tudo toda hora):\n- "
                + "\n- ".join(info)
            )
    if topico:
        partes.append(f"\nFoco atual da conversa: {topico}.")
    return "\n".join(partes)


def _headers(base_url, chave):
    hdr = {
        "Content-Type": "application/json",
        "User-Agent": "Alice/1.0",
    }
    if chave:
        hdr["Authorization"] = f"Bearer {chave}"
    if "openrouter.ai" in base_url.lower():
        hdr["HTTP-Referer"] = "https://localhost/alice"
        hdr["X-Title"] = "Alice Conselheira"
    return hdr


def _endpoints(cfg):
    lista = []
    p_url = str(cfg.get("base_url", "")).strip().rstrip("/")
    p_key = str(cfg.get("chave", "")).strip()
    p_mod = str(cfg.get("modelo", "")).strip()
    if p_url and p_key and p_mod:
        lista.append((str(cfg.get("provedor", "principal")), p_url, p_key, p_mod))

    if cfg.get("fallback_ativo"):
        f_url = str(cfg.get("fallback_base_url", "")).strip().rstrip("/")
        f_key = str(cfg.get("fallback_chave", "")).strip()
        f_mod = str(cfg.get("fallback_modelo", "")).strip()
        if f_url and f_key and f_mod:
            lista.append((f"reserva:{cfg.get('fallback_provedor', 'fallback')}", f_url, f_key, f_mod))
    return lista


def _limpar_resposta(texto):
    limpo = re.sub(r"<think>.*?</think>", "", str(texto or ""), flags=re.S | re.I).strip()
    return limpo


def _resposta_local_reserva(texto_usuario, usuario=None):
    """Fallback acolhedor se a API estiver indisponível ou sem chave."""
    nome = ((usuario or {}).get("display_name") or "").split(" ")[0] or "amiga"
    t = texto_usuario.lower()
    if any(k in t for k in ("maqui", "base", "corretivo", "blush", "deline", "batom")):
        return (
            f"Oi, {nome}! Estou sem conexão com a API agora, mas já te deixo uma dica rápida de **make de 5 minutos**:\n\n"
            "1. **Pele preparada:** hidratante leve + protetor solar (espera 2 min).\n"
            "2. **Corretivo pontual:** só nas olheiras e marquinhas, esfumando com esponjinha úmida.\n"
            "3. **Blush cremoso:** nas maçãs do rosto e um toque na pontinha do nariz.\n"
            "4. **Máscara de cílios + gel de sobrancelha** para abrir o olhar.\n"
            "5. **Gloss ou hidratante labial com cor.**\n\n"
            "Se quiser que eu personalize pro seu tom de pele ou ocasião, confira a chave da API em **Perfil → Config. da IA** e me chama de novo!"
        )
    if any(k in t for k in ("yoga", "along", "respir", "estress", "ansied", "dor")):
        return (
            f"Oi, {nome}! Minha API está fora do ar agora, mas já faz essa pausa rápida comigo:\n\n"
            "- **Postura da criança (1 min):** sente sobre os calcanhares, braços à frente, testa apoiada.\n"
            "- **Gato e vaca (1 min):** 4 apoios, inspire abrindo o peito e expire arredondando as costas.\n"
            "- **Alongamento de pescoço (1 min):** 30s cada lado, sem puxar forte.\n"
            "- **Respiração 4-4-6 (2 min):** inspire em 4s, segure 4s e solte devagar em 6s.\n\n"
            "Depois me diz como você se sentiu!"
        )
    if any(k in t for k in ("danç", "danc", "coreo", "músic", "music")):
        return (
            f"Bora soltar o corpo, {nome}! Enquanto minha API volta, faz esse **aquecimento de 5 min**:\n\n"
            "1. Gire os ombros para trás e para frente (30s).\n"
            "2. Balance os quadris lado a lado marcando a batida (1 min).\n"
            "3. Passo simples: abre-junta com braços livres (1 min).\n"
            "4. Coloque sua música favorita e dance livre por 2 min sem olhar pro espelho — só sentindo o ritmo!"
        )
    return (
        f"Oi, {nome}! Eu sou a **Alice**, sua conselheira do dia a dia 🌸\n\n"
        "No momento não consegui me conectar ao modelo de IA (verifique a chave/URL em **Perfil → Config. da IA**). "
        "Assim que estiver conectado, posso te ajudar passo a passo com **maquiagem, skincare, yoga, dança, looks, cabelo, rotina e autocuidado**!"
    )


def responder(cfg, historico, usuario=None, topico=None):
    """Consulta a API configurada e devolve (texto_resposta, meta)."""
    alvos = _endpoints(cfg)
    ultima_pergunta = ""
    for m in reversed(historico):
        if m.get("role") == "user":
            ultima_pergunta = m.get("content", "")
            break

    if not alvos:
        return _resposta_local_reserva(ultima_pergunta, usuario), "modo-offline"

    mensagens = [{"role": "system", "content": montar_system_prompt(usuario, topico)}]
    for m in historico[-16:]:
        papel = m.get("role", "user")
        if papel not in ("user", "assistant"):
            continue
        mensagens.append({"role": papel, "content": str(m.get("content", ""))})

    ultimo_erro = None
    for idx, (rotulo, base_url, chave, modelo) in enumerate(alvos):
        corpo = {
            "model": modelo,
            "messages": mensagens,
            "temperature": 0.7,
            "max_tokens": 900,
        }
        req = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=json.dumps(corpo).encode("utf-8"),
            headers=_headers(base_url, chave),
        )
        for tentativa in range(1, 3):
            try:
                t0 = time.monotonic()
                with urllib.request.urlopen(req, timeout=50) as r:
                    dados = json.load(r)
                msg = dados["choices"][0]["message"]
                conteudo = msg.get("content", "")
                if isinstance(conteudo, list):
                    conteudo = " ".join(p.get("text", "") for p in conteudo if isinstance(p, dict))
                texto = _limpar_resposta(conteudo)
                if not texto:
                    raise RuntimeError("Resposta vazia do modelo.")
                dur = time.monotonic() - t0
                return texto, f"{rotulo} • {modelo} ({dur:.1f}s)"
            except urllib.error.HTTPError as e:
                detalhe = e.read().decode(errors="replace")[:200]
                ultimo_erro = f"HTTP {e.code} ({rotulo}): {detalhe}"
                if e.code in (429, 500, 502, 503, 504) and tentativa < 2:
                    time.sleep(1.5)
                    continue
                break
            except Exception as e:
                ultimo_erro = f"{rotulo}: {e}"
                if tentativa < 2:
                    time.sleep(1.0)
                    continue
                break

    texto_fb = _resposta_local_reserva(ultima_pergunta, usuario)
    return f"{texto_fb}\n\n_({ultimo_erro})_", "modo-offline"


def carregar_cfg():
    return config.carregar()


def salvar_cfg(dados):
    atual = config.carregar()
    for k in ("provedor", "base_url", "chave", "modelo", "fallback_ativo", "fallback_provedor", "fallback_base_url", "fallback_chave", "fallback_modelo"):
        if k in dados:
            val = dados[k]
            # não apaga a chave se o frontend mandou vazio/mascarado
            if k in ("chave", "fallback_chave") and (not val or "•••" in str(val)):
                continue
            atual[k] = val
    config.salvar(atual)
    return atual
