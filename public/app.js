const state = {
  user: null,
  categories: [],
  conversations: [],
  currentConvId: null,
  currentTopic: "",
  routines: [],
  today: "",
  selectedEmoji: "🌸",
};

const EMOJIS = ["🌸", "✨", "🦋", "💖", "🌷", "🌙", "🎀", "🍓"];
const $ = (id) => document.getElementById(id);

function toast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), 2600);
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    credentials: "same-origin",
    ...opts,
  });
  const data = await res.json().catch(() => ({ ok: false, erro: "Erro inesperado." }));
  if (!res.ok) throw new Error(data.erro || `Erro ${res.status}`);
  return data;
}

function setAuthTab(mode) {
  const isLogin = mode === "login";
  $("tabLogin").classList.toggle("active", isLogin);
  $("tabRegister").classList.toggle("active", !isLogin);
  $("loginForm").classList.toggle("hidden", !isLogin);
  $("registerForm").classList.toggle("hidden", isLogin);
  $("loginError").textContent = "";
  $("regError").textContent = "";
}

function switchTab(tab) {
  const map = {
    chat: "viewChat",
    categories: "viewCategories",
    routines: "viewRoutines",
    profile: "viewProfile",
  };
  Object.values(map).forEach((id) => $(id).classList.add("hidden"));
  $(map[tab]).classList.remove("hidden");
  document.querySelectorAll(".bottom-nav button").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tab);
  });
  if (tab === "routines") loadRoutines();
  if (tab === "profile") loadConfigStatus();
}

function openDrawer(open) {
  $("drawer").classList.toggle("hidden", !open);
  $("drawerBackdrop").classList.toggle("hidden", !open);
  if (open) loadConversations();
}

function renderQuickChips() {
  const items = [
    "💄 Make de 5 min",
    "🧘‍♀️ Yoga de 10 min",
    "💃 Aquecimento dança",
    "🧴 Skincare básico",
    "👗 Look casual",
  ];
  const box = $("quickChips");
  box.innerHTML = "";
  items.forEach((txt) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip";
    b.textContent = txt;
    b.onclick = () => {
      $("chatInput").value = txt;
      sendMessage();
    };
    box.appendChild(b);
  });
}

function appendBubble(role, text, meta = "") {
  const box = $("chatMessages");
  const div = document.createElement("div");
  div.className = `bubble ${role === "user" ? "user" : "alice"}`;
  div.textContent = text;
  if (meta && role !== "user") {
    const m = document.createElement("div");
    m.className = "meta";
    m.textContent = meta;
    div.appendChild(m);
  }
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function showWelcome() {
  const box = $("chatMessages");
  box.innerHTML = "";
  const nome = (state.user?.display_name || "").split(" ")[0] || "amiga";
  appendBubble(
    "assistant",
    `Oi, ${nome}! Eu sou a Alice 🌸\nEstou aqui para te ajudar no dia a dia com maquiagem, skincare, yoga, dança, looks, cabelo, rotina e autocuidado.\n\nO que você quer ver agora?`
  );
}

async function loadCategories() {
  const data = await api("/api/categories");
  state.categories = data.categories || [];
  const grid = $("catGrid");
  grid.innerHTML = "";
  state.categories.forEach((cat) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "cat-card";
    card.innerHTML = `<span class="emoji">${cat.emoji}</span><h3>${cat.nome}</h3><p>${cat.descricao}</p>`;
    card.onclick = () => showCategoryDetail(cat);
    grid.appendChild(card);
  });
}

function showCategoryDetail(cat) {
  const detail = $("catDetail");
  detail.classList.remove("hidden");
  detail.innerHTML = `<h3 style="margin:0 0 4px">${cat.emoji} ${cat.nome}</h3><p style="margin:0 0 8px;font-size:13px;color:var(--muted)">Toque em uma ideia para conversar com a Alice:</p>`;
  cat.sugestoes.forEach((s) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sugg-item";
    btn.textContent = s;
    btn.onclick = () => {
      state.currentTopic = cat.nome;
      switchTab("chat");
      $("chatInput").value = s;
      sendMessage();
    };
    detail.appendChild(btn);
  });
  detail.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function loadConversations() {
  const data = await api("/api/conversations");
  state.conversations = data.conversations || [];
  const list = $("convList");
  list.innerHTML = "";
  if (!state.conversations.length) {
    list.innerHTML = `<div style="color:var(--muted);font-size:13px;padding:12px 4px">Nenhuma conversa ainda.</div>`;
    return;
  }
  state.conversations.forEach((c) => {
    const row = document.createElement("div");
    row.className = `conv-item ${c.id === state.currentConvId ? "active" : ""}`;
    const title = document.createElement("div");
    title.className = "conv-title";
    title.textContent = c.title;
    title.onclick = () => openConversation(c.id);
    const del = document.createElement("button");
    del.type = "button";
    del.className = "icon-btn";
    del.style.width = "28px";
    del.style.height = "28px";
    del.style.fontSize = "13px";
    del.textContent = "🗑";
    del.onclick = async (e) => {
      e.stopPropagation();
      await api(`/api/conversations/${c.id}`, { method: "DELETE" });
      if (state.currentConvId === c.id) {
        state.currentConvId = null;
        showWelcome();
      }
      loadConversations();
    };
    row.append(title, del);
    list.appendChild(row);
  });
}

async function openConversation(id) {
  state.currentConvId = id;
  openDrawer(false);
  switchTab("chat");
  const data = await api(`/api/conversations/${id}/messages`);
  const box = $("chatMessages");
  box.innerHTML = "";
  if (!data.messages.length) {
    showWelcome();
  } else {
    data.messages.forEach((m) => appendBubble(m.role, m.content, m.meta));
  }
}

function newChat() {
  state.currentConvId = null;
  state.currentTopic = "";
  openDrawer(false);
  switchTab("chat");
  showWelcome();
}

async function sendMessage() {
  const input = $("chatInput");
  const texto = input.value.trim();
  if (!texto) return;
  input.value = "";
  input.style.height = "auto";
  $("sendBtn").disabled = true;
  appendBubble("user", texto);

  const loading = document.createElement("div");
  loading.className = "bubble alice";
  loading.textContent = "Alice está pensando... ✨";
  $("chatMessages").appendChild(loading);
  $("chatMessages").scrollTop = $("chatMessages").scrollHeight;

  try {
    const res = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        conversation_id: state.currentConvId,
        topic: state.currentTopic,
        message: texto,
      }),
    });
    state.currentConvId = res.conversation_id;
    loading.remove();
    appendBubble("assistant", res.reply, res.meta === "modo-offline" ? "modo offline" : "");
  } catch (err) {
    loading.remove();
    appendBubble("assistant", `Ops! ${err.message}`);
  } finally {
    $("sendBtn").disabled = false;
    input.focus();
  }
}

async function loadRoutines() {
  const data = await api("/api/routines");
  state.routines = data.routines || [];
  state.today = data.today || "";
  const list = $("routineList");
  list.innerHTML = "";
  if (!state.routines.length) {
    list.innerHTML = `<div class="card" style="text-align:center;color:var(--muted)">Adicione sua primeira rotina acima 🌸</div>`;
    return;
  }
  state.routines.forEach((r) => {
    const done = r.done_date === state.today;
    const item = document.createElement("div");
    item.className = `routine-item ${done ? "done" : ""}`;
    const check = document.createElement("button");
    check.type = "button";
    check.className = "routine-check";
    check.textContent = done ? "✓" : "";
    check.onclick = async () => {
      await api(`/api/routines/${r.id}/toggle`, { method: "POST" });
      loadRoutines();
    };
    const title = document.createElement("div");
    title.className = "routine-title";
    title.textContent = r.title;
    const cat = document.createElement("span");
    cat.className = "routine-cat";
    cat.textContent = r.category;
    const del = document.createElement("button");
    del.type = "button";
    del.className = "icon-btn";
    del.style.width = "28px";
    del.style.height = "28px";
    del.style.fontSize = "13px";
    del.textContent = "✕";
    del.onclick = async () => {
      await api(`/api/routines/${r.id}`, { method: "DELETE" });
      loadRoutines();
    };
    item.append(check, title, cat, del);
    list.appendChild(item);
  });
}

function fillProfile() {
  const u = state.user;
  if (!u) return;
  state.selectedEmoji = u.avatar_emoji || "🌸";
  $("profileAvatarBig").textContent = state.selectedEmoji;
  $("profileNameLabel").textContent = u.display_name;
  $("profileEmailLabel").textContent = `@${u.username} • ${u.email}`;
  $("profName").value = u.display_name || "";
  $("profPele").value = u.preferences?.pele || "";
  $("profCabelo").value = u.preferences?.cabelo || "";
  $("profEstilo").value = u.preferences?.estilo || "";
  $("profObs").value = u.preferences?.observacoes || "";

  const row = $("emojiRow");
  row.innerHTML = "";
  EMOJIS.forEach((em) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `emoji-opt ${em === state.selectedEmoji ? "active" : ""}`;
    b.textContent = em;
    b.onclick = () => {
      state.selectedEmoji = em;
      $("profileAvatarBig").textContent = em;
      row.querySelectorAll(".emoji-opt").forEach((x) => x.classList.toggle("active", x.textContent === em));
    };
    row.appendChild(b);
  });
}

async function loadConfigStatus() {
  try {
    const cfg = await api("/api/config/status");
    $("cfgBaseUrl").value = cfg.base_url || "";
    $("cfgModelo").value = cfg.modelo || "";
    $("cfgStatus").textContent = cfg.tem_chave
      ? `✅ Chave configurada (${cfg.provedor || "API"})`
      : "⚠️ Nenhuma chave de API configurada (modo offline).";
  } catch {}
}

function enterApp(user) {
  state.user = user;
  $("authScreen").classList.add("hidden");
  $("appShell").classList.remove("hidden");
  fillProfile();
  renderQuickChips();
  showWelcome();
  loadCategories();
  loadConversations();
}

async function init() {
  $("tabLogin").onclick = () => setAuthTab("login");
  $("tabRegister").onclick = () => setAuthTab("register");

  $("loginForm").onsubmit = async (e) => {
    e.preventDefault();
    $("loginError").textContent = "";
    try {
      const res = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          identifier: $("loginIdent").value,
          password: $("loginPass").value,
        }),
      });
      enterApp(res.user);
    } catch (err) {
      $("loginError").textContent = err.message;
    }
  };

  $("registerForm").onsubmit = async (e) => {
    e.preventDefault();
    $("regError").textContent = "";
    try {
      const res = await api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          display_name: $("regName").value,
          username: $("regUser").value,
          email: $("regEmail").value,
          password: $("regPass").value,
        }),
      });
      enterApp(res.user);
      toast("Bem-vinda à Alice! 🌸");
    } catch (err) {
      $("regError").textContent = err.message;
    }
  };

  document.querySelectorAll(".bottom-nav button").forEach((b) => {
    b.onclick = () => switchTab(b.dataset.tab);
  });

  $("btnDrawer").onclick = () => openDrawer(true);
  $("btnCloseDrawer").onclick = () => openDrawer(false);
  $("drawerBackdrop").onclick = () => openDrawer(false);
  $("btnNewChat").onclick = newChat;
  $("btnDrawerNew").onclick = newChat;

  $("chatForm").onsubmit = (e) => {
    e.preventDefault();
    sendMessage();
  };
  $("chatInput").addEventListener("input", () => {
    const el = $("chatInput");
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 110) + "px";
  });
  $("chatInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  $("routineForm").onsubmit = async (e) => {
    e.preventDefault();
    const title = $("routineTitle").value.trim();
    if (!title) return;
    await api("/api/routines", {
      method: "POST",
      body: JSON.stringify({ category: $("routineCat").value, title }),
    });
    $("routineTitle").value = "";
    loadRoutines();
    toast("Rotina adicionada!");
  };

  $("btnSaveProfile").onclick = async () => {
    const res = await api("/api/profile", {
      method: "PUT",
      body: JSON.stringify({
        display_name: $("profName").value,
        avatar_emoji: state.selectedEmoji,
        preferences: {
          pele: $("profPele").value.trim(),
          cabelo: $("profCabelo").value.trim(),
          estilo: $("profEstilo").value.trim(),
          observacoes: $("profObs").value.trim(),
        },
      }),
    });
    state.user = res.user;
    fillProfile();
    toast("Perfil salvo! ✨");
  };

  $("btnSaveCfg").onclick = async () => {
    await api("/api/config", {
      method: "POST",
      body: JSON.stringify({
        base_url: $("cfgBaseUrl").value.trim(),
        modelo: $("cfgModelo").value.trim(),
        chave: $("cfgChave").value.trim(),
      }),
    });
    $("cfgChave").value = "";
    loadConfigStatus();
    toast("Configuração da IA salva!");
  };

  $("btnLogout").onclick = async () => {
    await api("/api/auth/logout", { method: "POST" });
    state.user = null;
    state.currentConvId = null;
    $("appShell").classList.add("hidden");
    $("authScreen").classList.remove("hidden");
    toast("Até logo! 🌸");
  };

  try {
    const me = await api("/api/auth/me");
    if (me.user) enterApp(me.user);
  } catch {}
}

init();
