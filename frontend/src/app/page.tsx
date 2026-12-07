"use client";

import React, { useEffect, useRef, useState } from "react";

// ============================================================================
// TIPAGEM DOS DADOS RETORNADOS PELO BACKEND (PYTHON PURO)
// ============================================================================

interface MensagemChat {
  role: "user" | "assistant";
  content: string;
}

interface DistanciaCluster {
  cluster: number;
  distancia: number;
}

interface ResultadoKMeans {
  cluster_vencedor: number;
  distancias: DistanciaCluster[];
  intensidade_rotina: Record<string, number>;
  centroide: Record<string, number>;
}

interface RegraApriori {
  antecedente: string[];
  consequente: string[];
  suporte: number;
  confianca: number;
}

interface RecomendacaoQLearning {
  etapa: string;
  produto: {
    id: string;
    nome: string;
    ativo: string;
  };
  q_valor: number;
  modo: "exploracao" | "explotacao";
}

interface AtualizacaoQ {
  q_anterior: number;
  q_novo: number;
  recompensa: number;
}

interface DebugIA {
  checklist: Record<string, number | null>;
  historico_5_mensagens: MensagemChat[];
  kmeans: ResultadoKMeans;
  regras_apriori: RegraApriori[];
  recomendacao: RecomendacaoQLearning | null;
  q_table: Record<string, Record<string, number>>;
  atualizacao_q: AtualizacaoQ | null;
}

type AbaTecnica = "todos" | "checklist" | "kmeans" | "apriori" | "qtable";

const CARACTERISTICAS_ORDEM = [
  "RESSECAMENTO",
  "POROSIDADE",
  "QUEBRA",
  "INELASTICIDADE",
  "FRIZZ",
  "ASPEREZA",
];

const NOMES_PRODUTOS: Record<string, string> = {
  nut_argan: "Óleo de Argan Puro",
  nut_karite: "Manteiga de Karité",
  nut_abacate: "Óleo de Abacate",
  rep_queratina: "Queratina Hidrolisada",
  rep_amino: "Aminoácidos da Seda",
  rep_colageno: "Colágeno Hidrolisado",
  aci_latico: "Ácido Lático pH 3.5",
  aci_maca: "Vinagre de Maçã",
  aci_hibisco: "Extrato de Hibisco",
  man_suave: "Shampoo Suave Diário",
  man_aloe: "Condicionador Aloe Vera",
  man_protetor: "Leave-in Protetor Leve",
};

const EXEMPLOS_RAPIDOS = [
  "Meu cabelo está muito ressecado e com bastante frizz",
  "Fiz descoloração, está quebrando e sem elasticidade",
  "Sinto os fios bem porosos e ásperos ao toque",
  "Meu cabelo é normal, macio e sem frizz",
];

export default function ChatbotCapilarWorkbench() {
  const [sessionId, setSessionId] = useState<string>("");
  const [mensagens, setMensagens] = useState<MensagemChat[]>([
    {
      role: "assistant",
      content:
        "Olá! Sou sua consultora especialista em cuidados capilares. Me conte como está o seu cabelo hoje (por exemplo, se sente ressecamento, frizz, quebra ou porosidade) para eu te indicar o melhor cuidado.",
    },
  ]);
  const [input, setInput] = useState<string>("");
  const [carregando, setCarregando] = useState<boolean>(false);
  const [erroApi, setErroApi] = useState<string | null>(null);
  const [debugIA, setDebugIA] = useState<DebugIA | null>(null);
  const [mostrarDetalhes, setMostrarDetalhes] = useState<boolean>(false);
  const [abaAtiva, setAbaAtiva] = useState<AbaTecnica>("todos");
  const [modoEscuro, setModoEscuro] = useState<boolean>(false);

  const fimChatRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setSessionId(`sessao-${Math.random().toString(36).substring(2, 8)}`);
  }, []);

  useEffect(() => {
    fimChatRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [mensagens, carregando]);

  function iniciarNovaSessao() {
    setSessionId(`sessao-${Math.random().toString(36).substring(2, 8)}`);
    setMensagens([
      {
        role: "assistant",
        content:
          "Pronto, começamos uma nova consulta! Como você está sentindo o seu cabelo hoje?",
      },
    ]);
    setDebugIA(null);
    setErroApi(null);
  }

  async function enviarMensagem(textoEnvio?: string) {
    const conteudo = (textoEnvio ?? input).trim();
    if (!conteudo || carregando || !sessionId) return;

    setErroApi(null);
    if (!textoEnvio) setInput("");
    setMensagens((prev) => [...prev, { role: "user", content: conteudo }]);
    setCarregando(true);

    try {
      const resposta = await fetch("http://localhost:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: sessionId,
          mensagem: conteudo,
        }),
      });

      if (!resposta.ok) {
        throw new Error(`Erro HTTP ${resposta.status} no servidor Python.`);
      }

      const dados = await resposta.json();
      setMensagens((prev) => [
        ...prev,
        { role: "assistant", content: dados.resposta },
      ]);
      setDebugIA(dados.debug_ia);
    } catch (err) {
      setErroApi(
        err instanceof Error
          ? err.message
          : "Falha ao conectar em http://localhost:8000",
      );
    } finally {
      setCarregando(false);
    }
  }

  const checklist = debugIA?.checklist ?? {};
  const historico = debugIA?.historico_5_mensagens ?? [];

  const sintomasPreenchidos = Object.values(checklist).filter(
    (v) => v !== null
  ).length;
  const qtdMemoria5 = historico.length;

  return (
    <div
      className={`caderno-capilar-root min-h-screen flex flex-col bg-[var(--surface)] text-[var(--on-surface)] transition-colors duration-200 ${
        modoEscuro ? "theme-dark" : "theme-light"
      }`}
    >
      {/* FONTES, ÍCONES E TOKENS DO DESIGN SYSTEM CADERNO CAPILAR */}
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Source+Code+Pro:wght@400;500;600&family=Source+Sans+3:wght@400;500;600;700&family=Source+Serif+4:ital,wght@0,500;0,600;1,500&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=block');

        .theme-light {
          --primary: #142175;
          --on-primary: #FFFFFF;
          --primary-container: #E2E4F6;
          --on-primary-container: #142175;
          --secondary: #8F4C35;
          --on-secondary: #FFFFFF;
          --secondary-container: #F7E4DC;
          --on-secondary-container: #55200C;
          --success: #1F6F54;
          --on-success: #FFFFFF;
          --success-container: #DDF0E7;
          --on-success-container: #124735;
          --error: #BA1A1A;
          --on-error: #FFFFFF;
          --error-container: #FFDAD6;
          --on-error-container: #93000A;
          --surface: #FAF9F5;
          --surface-container-lowest: #FFFFFF;
          --surface-container-low: #F5F4F0;
          --surface-container: #EFEEEA;
          --surface-container-high: #E9E8E4;
          --on-surface: #1B1C1A;
          --on-surface-variant: #454651;
          --outline: #767682;
          --outline-variant: #D4D3CE;
          --composer-shadow: 0 4px 16px rgba(27, 28, 26, 0.05);
        }

        .theme-dark {
          --primary: #BCC3FF;
          --on-primary: #192679;
          --primary-container: #2E3A8C;
          --on-primary-container: #E2E4F6;
          --secondary: #FFB59D;
          --on-secondary: #55200C;
          --secondary-container: #55200C;
          --on-secondary-container: #FFDBD0;
          --success: #6CD9A9;
          --on-success: #003824;
          --success-container: #124735;
          --on-success-container: #DDF0E7;
          --error: #FFB4AB;
          --on-error: #690005;
          --error-container: #93000A;
          --on-error-container: #FFDAD6;
          --surface: #161614;
          --surface-container-lowest: #11110F;
          --surface-container-low: #1D1D1B;
          --surface-container: #252522;
          --surface-container-high: #2E2E2B;
          --on-surface: #EAE8E1;
          --on-surface-variant: #C2C0B8;
          --outline: #8E8D85;
          --outline-variant: #383834;
          --composer-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
        }

        .caderno-capilar-root {
          font-family: 'Source Sans 3', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        .font-editorial {
          font-family: 'Source Serif 4', Georgia, serif;
        }
        .font-mono-tabular {
          font-family: 'Source Code Pro', monospace;
          font-variant-numeric: tabular-nums;
        }
        .material-symbols-outlined {
          font-family: 'Material Symbols Outlined';
          font-weight: normal;
          font-style: normal;
          display: inline-block;
          width: 1em;
          height: 1em;
          line-height: 1 !important;
          box-sizing: content-box;
          overflow: hidden;
          white-space: nowrap;
          direction: ltr;
          vertical-align: middle;
        }
      `}</style>

      {/* ===================================================================
          CABEÇALHO SUPERIOR (SLIM & EDITORIAL)
         =================================================================== */}
      <header className="sticky top-0 z-20 bg-[var(--surface)] border-b border-[var(--outline-variant)] px-6 py-2">
        <div className="max-w-[1520px] mx-auto flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div
              className="w-9 h-9 rounded-[12px] bg-[var(--secondary-container)] text-[var(--secondary)] flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <span className="material-symbols-outlined text-[20px]">spa</span>
            </div>
            <div className="flex flex-col">
              <h1 className="font-editorial text-[20px] leading-[26px] font-semibold text-[var(--on-surface)]">
                Consultora Especialista Capilar
              </h1>
              <p className="text-[13px] leading-[19px] text-[var(--on-surface-variant)]">
                Análise personalizada de rotina e recomendação de produtos
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Alternar Modo Claro / Escuro */}
            <button
              type="button"
              onClick={() => setModoEscuro((prev) => !prev)}
              aria-label={
                modoEscuro ? "Ativar modo claro" : "Ativar modo escuro"
              }
              title={modoEscuro ? "Ativar modo claro" : "Ativar modo escuro"}
              className="inline-flex items-center justify-center w-9 h-9 bg-[var(--surface-container-lowest)] text-[var(--on-surface)] border border-[var(--outline-variant)] hover:bg-[var(--surface-container-low)] rounded-[8px] transition-colors duration-150 cursor-pointer"
            >
              <span
                className="material-symbols-outlined text-[18px]"
                aria-hidden="true"
              >
                {modoEscuro ? "light_mode" : "dark_mode"}
              </span>
            </button>

            {/* Botão Detalhes Técnicos */}
            <button
              type="button"
              onClick={() => setMostrarDetalhes((prev) => !prev)}
              aria-expanded={mostrarDetalhes}
              title="Exibir ou ocultar o funcionamento interno dos algoritmos"
              className={`inline-flex items-center justify-center gap-2 border rounded-[8px] px-4 py-2 text-[14px] leading-[20px] font-semibold transition-colors duration-150 cursor-pointer ${
                mostrarDetalhes
                  ? "bg-[var(--primary-container)] text-[var(--on-primary-container)] border-[var(--primary)]"
                  : "bg-[var(--surface-container-lowest)] text-[var(--on-surface)] border-[var(--outline-variant)] hover:bg-[var(--surface-container-low)]"
              }`}
            >
              <span
                className="material-symbols-outlined text-[18px] text-[var(--primary)]"
                aria-hidden="true"
              >
                code
              </span>
              <span>
                {mostrarDetalhes
                  ? "Ocultar detalhes técnicos"
                  : "Detalhes técnicos"}
              </span>
            </button>

            {/* Botão Nova Consulta */}
            <button
              type="button"
              onClick={iniciarNovaSessao}
              className="inline-flex items-center justify-center gap-2 bg-[var(--surface-container-lowest)] text-[var(--on-surface)] border border-[var(--outline-variant)] hover:bg-[var(--surface-container-low)] rounded-[8px] px-4 py-2 text-[14px] leading-[20px] font-semibold transition-colors duration-150 cursor-pointer"
            >
              <span>Nova consulta</span>
            </button>
          </div>
        </div>
      </header>

      {/* ===================================================================
          CORPO PRINCIPAL: CHAT CENTRALIZADO OU SPLIT COM INSPETOR TÉCNICO
         =================================================================== */}
      <main
        className={`flex-1 w-full mx-auto px-6 py-6 transition-all duration-200 ${
          mostrarDetalhes
            ? "max-w-[1520px] grid grid-cols-1 lg:grid-cols-12 gap-6"
            : "max-w-[760px] flex flex-col gap-6"
        }`}
      >
        {/* ================================================================
            ÁREA DE CONVERSA
           ================================================================ */}
        <section
          className={`flex flex-col justify-between gap-4 flex-1 h-[calc(100vh-6.25rem)] min-h-[620px] ${
            mostrarDetalhes ? "lg:col-span-5" : "w-full"
          }`}
        >
          {/* Barra discreta de status */}
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-[var(--outline-variant)]">
            <div className="flex items-center gap-2">
              <span
                className="w-2 h-2 rounded-full bg-[var(--success)]"
                aria-hidden="true"
              />
              <span className="text-[12px] leading-[16px] tracking-[0.2px] font-semibold text-[var(--on-surface-variant)]">
                Atendimento ativo
              </span>
            </div>

            {mostrarDetalhes && (
              <div className="flex items-center gap-1.5 flex-wrap">
                <span
                  title="Sessão atual"
                  className="font-mono-tabular text-[12px] leading-[16px] bg-[var(--surface-container-low)] text-[var(--on-surface-variant)] border border-[var(--outline-variant)] rounded-[8px] px-2 py-1"
                >
                  {sessionId}
                </span>
                <span
                  title="Janela deslizante deque(maxlen=5)"
                  className="font-mono-tabular text-[12px] leading-[16px] bg-[var(--primary-container)] text-[var(--on-primary-container)] rounded-[8px] px-2 py-1"
                >
                  Memória: {qtdMemoria5}/5
                </span>
                <span
                  title="Atributos preenchidos na checklist interna"
                  className="font-mono-tabular text-[12px] leading-[16px] bg-[var(--success-container)] text-[var(--on-success-container)] rounded-[8px] px-2 py-1"
                >
                  Checklist: {sintomasPreenchidos}/6
                </span>
              </div>
            )}
          </div>

          {/* Fluxo de Mensagens (Editorial: Consultora no papel, Usuário em pílula) */}
          <div className="flex-1 flex flex-col gap-6 overflow-y-auto pr-1">
            {mensagens.map((msg, idx) =>
              msg.role === "user" ? (
                <div key={idx} className="flex justify-end">
                  <div className="bg-[var(--surface-container)] border border-[var(--outline-variant)] rounded-[16px] px-4 py-2.5 max-w-[82%]">
                    <p className="text-[15px] leading-[23px] text-[var(--on-surface)] whitespace-pre-line">
                      {msg.content}
                    </p>
                  </div>
                </div>
              ) : (
                <article key={idx} className="flex flex-col gap-1 max-w-prose">
                  <div className="flex items-center gap-1">
                    <span className="font-editorial text-[12px] leading-[16px] tracking-[0.2px] font-semibold text-[var(--secondary)]">
                      Consultora
                    </span>
                  </div>
                  <p className="text-[16px] leading-[26px] text-[var(--on-surface)] whitespace-pre-line">
                    {msg.content}
                  </p>
                </article>
              ),
            )}

            {carregando && (
              <article className="flex flex-col gap-1 max-w-prose">
                <span className="font-editorial text-[12px] leading-[16px] tracking-[0.2px] font-semibold text-[var(--secondary)]">
                  Consultora
                </span>
                <p className="text-[15px] leading-[23px] italic text-[var(--on-surface-variant)] animate-pulse">
                  Analisando o que você me contou...
                </p>
              </article>
            )}

            {erroApi && (
              <div className="bg-[var(--error-container)] text-[var(--on-error-container)] rounded-[8px] p-3 text-[13px] leading-[19px] flex items-start gap-2">
                <span
                  className="material-symbols-outlined text-[18px] shrink-0 mt-0.5"
                  aria-hidden="true"
                >
                  error
                </span>
                <span>
                  <strong>Erro de conexão:</strong> {erroApi}. Verifique se o
                  servidor está rodando na porta 8000.
                </span>
              </div>
            )}

            <div ref={fimChatRef} />
          </div>

          {/* Bloco inferior: Sugestões + Barra de Feedback + Compositor Flutuante */}
          <div className="flex flex-col gap-2 pt-2">
            {/* Sugestões Rápidas no início da conversa */}
            {mensagens.length <= 2 && (
              <div className="flex flex-col gap-1.5 bg-[var(--surface-container-low)] border border-[var(--outline-variant)] rounded-[12px] p-4">
                <p className="text-[12px] leading-[16px] tracking-[0.2px] font-semibold text-[var(--on-surface-variant)]">
                  Sugestões para começar:
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {EXEMPLOS_RAPIDOS.map((ex, i) => (
                    <button
                      key={i}
                      type="button"
                      onClick={() => enviarMensagem(ex)}
                      disabled={carregando}
                      className="inline-flex items-center text-left bg-[var(--surface-container-lowest)] hover:bg-[var(--surface-container)] border border-[var(--outline-variant)] text-[var(--on-surface)] rounded-[12px] px-2.5 py-1.5 text-[13px] leading-[19px] transition-colors duration-150 cursor-pointer disabled:opacity-50"
                    >
                      {ex}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Barra de Feedback da Recomendação */}
            {debugIA?.recomendacao && !carregando && (
              <div className="flex flex-wrap items-center justify-between gap-2 bg-[var(--surface-container-low)] border border-[var(--outline-variant)] rounded-[12px] px-4 py-2">
                <p className="text-[13px] leading-[19px] text-[var(--on-surface-variant)] truncate">
                  O que achou de{" "}
                  <strong className="font-semibold text-[var(--on-surface)]">
                    {debugIA.recomendacao.produto.nome}
                  </strong>
                  ?
                </p>
                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    type="button"
                    onClick={() =>
                      enviarMensagem(
                        "Gostei da recomendação, funcionou muito bem!",
                      )
                    }
                    className="inline-flex items-center gap-1 bg-[var(--success-container)] text-[var(--on-success-container)] hover:opacity-90 rounded-[8px] px-2.5 py-1 text-[12px] leading-[16px] tracking-[0.2px] font-semibold transition-opacity duration-150 cursor-pointer"
                  >
                    <span
                      className="material-symbols-outlined text-[16px]"
                      aria-hidden="true"
                    >
                      thumb_up
                    </span>
                    <span>Gostei</span>
                  </button>

                  <button
                    type="button"
                    onClick={() =>
                      enviarMensagem("Não gostei desse produto, não funcionou.")
                    }
                    className="inline-flex items-center gap-1 bg-[var(--error-container)] text-[var(--on-error-container)] hover:opacity-90 rounded-[8px] px-2.5 py-1 text-[12px] leading-[16px] tracking-[0.2px] font-semibold transition-opacity duration-150 cursor-pointer"
                  >
                    <span
                      className="material-symbols-outlined text-[16px]"
                      aria-hidden="true"
                    >
                      thumb_down
                    </span>
                    <span>Não deu certo</span>
                  </button>
                </div>
              </div>
            )}

            {/* Compositor Flutuante */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                enviarMensagem();
              }}
              style={{ boxShadow: "var(--composer-shadow)" }}
              className="bg-[var(--surface-container-lowest)] border border-[var(--outline-variant)] rounded-[16px] p-2 flex items-center gap-2"
            >
              <label htmlFor="chat-input" className="sr-only">
                Conte como está o seu cabelo
              </label>
              <input
                id="chat-input"
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Conte como está o seu cabelo..."
                disabled={carregando || !sessionId}
                className="flex-1 bg-transparent border-0 focus:outline-none focus:ring-0 text-[15px] leading-[23px] text-[var(--on-surface)] placeholder:text-[var(--on-surface-variant)] px-2 py-1"
              />
              <button
                type="submit"
                disabled={carregando || !input.trim() || !sessionId}
                aria-label="Enviar mensagem"
                className="inline-flex items-center justify-center w-9 h-9 bg-[var(--primary)] text-[var(--on-primary)] hover:opacity-90 disabled:opacity-40 rounded-[8px] transition-opacity duration-150 shrink-0 cursor-pointer disabled:cursor-not-allowed"
              >
                <span
                  className="material-symbols-outlined text-[18px]"
                  aria-hidden="true"
                >
                  arrow_upward
                </span>
              </button>
            </form>
          </div>
        </section>

        {/* ================================================================
            PAINEL DE DETALHES TÉCNICOS (ESTILO CADERNO DE LABORATÓRIO)
           ================================================================ */}
        {mostrarDetalhes && (
          <aside className="lg:col-span-7 flex flex-col gap-4 bg-[var(--surface-container-low)] border border-[var(--outline-variant)] rounded-[12px] p-6 overflow-y-auto lg:h-[calc(100vh-6.25rem)]">
            {!debugIA ? (
              <div className="flex-1 bg-[var(--surface-container-lowest)] border border-dashed border-[var(--outline-variant)] rounded-[10px] flex flex-col items-center justify-center p-8 text-center gap-2">
                <span
                  className="material-symbols-outlined text-[28px] text-[var(--primary)]"
                  aria-hidden="true"
                >
                  science
                </span>
                <h2 className="font-editorial text-[20px] leading-[26px] font-semibold text-[var(--on-surface)]">
                  Inspeção dos Algoritmos em Tempo Real
                </h2>
                <p className="text-[13px] leading-[19px] text-[var(--on-surface-variant)] max-w-md">
                  Envie uma mensagem no chat ao lado para acompanhar o
                  preenchimento do estado interno, o agrupamento K-Means, as
                  regras do Apriori-Tid e a Tabela Q(s, a).
                </p>
              </div>
            ) : (
              <>
                {/* Cabeçalho do Inspetor + Abas */}
                <div className="flex flex-col gap-2 border-b border-[var(--outline-variant)] pb-2">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <h2 className="font-editorial text-[20px] leading-[26px] font-semibold text-[var(--on-surface)]">
                      Inspeção dos Algoritmos em Tempo Real
                    </h2>
                    <span className="font-mono-tabular text-[12px] leading-[16px] text-[var(--on-surface-variant)]">
                      Pipeline Python • 4 estágios
                    </span>
                  </div>

                  {/* Abas Horizontais */}
                  <div
                    role="tablist"
                    aria-label="Estágios do pipeline de IA"
                    className="flex flex-wrap items-center gap-4 pt-1"
                  >
                    {(
                      [
                        { id: "todos", label: "Todos" },
                        { id: "checklist", label: "Checklist" },
                        { id: "kmeans", label: "K-Means" },
                        { id: "apriori", label: "Apriori" },
                        { id: "qtable", label: "Tabela Q" },
                      ] as { id: AbaTecnica; label: string }[]
                    ).map((tab) => {
                      const ativa = abaAtiva === tab.id;
                      return (
                        <button
                          key={tab.id}
                          type="button"
                          role="tab"
                          aria-selected={ativa}
                          onClick={() => setAbaAtiva(tab.id)}
                          className={`pb-1 border-b-2 text-[14px] leading-[20px] font-semibold transition-colors duration-150 cursor-pointer ${
                            ativa
                              ? "border-[var(--primary)] text-[var(--primary)]"
                              : "border-transparent text-[var(--on-surface-variant)] hover:text-[var(--on-surface)]"
                          }`}
                        >
                          {tab.label}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* GRADE SUPERIOR: 1. ESTADO INTERNO + 2. K-MEANS */}
                {(abaAtiva === "todos" ||
                  abaAtiva === "checklist" ||
                  abaAtiva === "kmeans") && (
                  <div
                    className={`grid gap-4 ${
                      abaAtiva === "todos"
                        ? "grid-cols-1 md:grid-cols-2"
                        : "grid-cols-1"
                    }`}
                  >
                    {/* ESTÁGIO 1: CHECKLIST INTERNA (0–5) */}
                    {(abaAtiva === "todos" || abaAtiva === "checklist") && (
                      <article className="bg-[var(--surface-container-lowest)] border border-[var(--outline-variant)] rounded-[10px] p-4 flex flex-col gap-3">
                        <header className="flex items-baseline justify-between gap-2 border-b border-[var(--outline-variant)] pb-1.5">
                          <h3 className="text-[16px] leading-[22px] font-semibold text-[var(--on-surface)]">
                            1. Estado Interno (0–5)
                          </h3>
                          <span className="font-mono-tabular text-[12px] leading-[16px] text-[var(--on-surface-variant)]">
                            Agente Reativo
                          </span>
                        </header>

                        <div className="flex flex-col gap-2.5">
                          {CARACTERISTICAS_ORDEM.map((carac) => {
                            const valor = debugIA.checklist[carac];
                            const preenchido =
                              valor !== null && valor !== undefined;
                            const percentual = preenchido
                              ? (valor / 5) * 100
                              : 0;

                            return (
                              <div key={carac}>
                                <div className="flex justify-between items-baseline mb-1">
                                  <span
                                    className={`font-mono-tabular text-[12px] leading-[16px] ${
                                      preenchido
                                        ? "text-[var(--on-surface)]"
                                        : "text-[var(--on-surface-variant)]"
                                    }`}
                                  >
                                    {carac}
                                  </span>
                                  {preenchido ? (
                                    <span className="font-mono-tabular text-[12px] leading-[16px] text-[var(--primary)] font-medium">
                                      {valor} / 5
                                    </span>
                                  ) : (
                                    <span className="text-[13px] leading-[19px] italic text-[var(--on-surface-variant)]">
                                      Não investigado
                                    </span>
                                  )}
                                </div>
                                <div className="w-full h-1.5 bg-[var(--surface-container)] rounded-full overflow-hidden">
                                  {preenchido && (
                                    <div
                                      className="h-full bg-[var(--primary)] rounded-full transition-all duration-300"
                                      style={{ width: `${percentual}%` }}
                                    />
                                  )}
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      </article>
                    )}

                    {/* ESTÁGIO 2: AGRUPAMENTO K-MEANS (k=4) */}
                    {(abaAtiva === "todos" || abaAtiva === "kmeans") && (
                      <article className="bg-[var(--surface-container-lowest)] border border-[var(--outline-variant)] rounded-[10px] p-4 flex flex-col justify-between gap-4">
                        <div className="flex flex-col gap-2">
                          <header className="flex items-center justify-between gap-2 border-b border-[var(--outline-variant)] pb-1.5">
                            <h3 className="text-[16px] leading-[22px] font-semibold text-[var(--on-surface)]">
                              2. Agrupamento K-Means (k=4)
                            </h3>
                                <span className="text-[12px] leading-[16px] tracking-[0.2px] font-semibold bg-[var(--primary-container)] text-[var(--on-primary-container)] rounded-[8px] px-2 py-1">
                                  {debugIA?.kmeans?.cluster_vencedor != null
                                    ? `Cluster ${debugIA.kmeans.cluster_vencedor} vencedor`
                                    : "Sem análise de cluster"}
                                </span>
                          </header>

                          <p className="text-[13px] leading-[19px] text-[var(--on-surface-variant)]">
                            Distância Euclidiana aos centroides (menor = mais
                            próximo):
                          </p>

                          <div className="grid grid-cols-4 gap-1.5">
                            {debugIA.kmeans.distancias.map((item) => {
                              const isVencedor =
                                item.cluster ===
                                debugIA.kmeans.cluster_vencedor;
                              return (
                                <div
                                  key={item.cluster}
                                  className={`rounded-[8px] border p-2 text-center ${
                                    isVencedor
                                      ? "bg-[var(--primary-container)] border-[var(--primary)] text-[var(--on-primary-container)]"
                                      : "bg-[var(--surface-container-low)] border-[var(--outline-variant)] text-[var(--on-surface)]"
                                  }`}
                                >
                                  <div
                                    className={`text-[12px] leading-[16px] tracking-[0.2px] font-semibold ${
                                      isVencedor
                                        ? "text-[var(--on-primary-container)]"
                                        : "text-[var(--on-surface-variant)]"
                                    }`}
                                  >
                                    Grupo {item.cluster}
                                  </div>
                                  <div className="font-mono-tabular text-[13px] leading-[18px] font-medium mt-0.5">
                                    {item.distancia.toFixed(2)}
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        </div>

                        <div className="border-t border-[var(--outline-variant)] pt-2.5 flex flex-col gap-1.5">
                          <p className="text-[13px] leading-[19px] text-[var(--on-surface-variant)]">
                            Intensidade de rotina do cluster (0 = manter, 5 =
                            aumentar):
                          </p>
                          <div className="grid grid-cols-3 gap-1.5">
                            {Object.entries(
                              debugIA.kmeans.intensidade_rotina,
                            ).map(([etapa, nota]) => (
                              <div
                                key={etapa}
                                className="bg-[var(--surface-container-low)] border border-[var(--outline-variant)] rounded-[8px] p-2 text-center"
                              >
                                <div className="font-mono-tabular text-[12px] leading-[16px] text-[var(--on-surface-variant)]">
                                  {etapa}
                                </div>
                                <div className="font-mono-tabular text-[13px] leading-[18px] font-medium text-[var(--primary)] mt-0.5">
                                  {nota.toFixed(2)}
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      </article>
                    )}
                  </div>
                )}

                {/* ESTÁGIO 3: REGRAS DE ASSOCIAÇÃO (APRIORI-TID) */}
                {(abaAtiva === "todos" || abaAtiva === "apriori") && (
                  <article className="bg-[var(--surface-container-lowest)] border border-[var(--outline-variant)] rounded-[10px] p-4 flex flex-col gap-3">
                    <header className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[var(--outline-variant)] pb-1.5">
                      <h3 className="text-[16px] leading-[22px] font-semibold text-[var(--on-surface)]">
                        3. Regras de Associação (Apriori-Tid)
                      </h3>
                      <span className="font-mono-tabular text-[12px] leading-[16px] text-[var(--on-surface-variant)]">
                        Interseção de TidLists (Suporte &amp; Confiança)
                      </span>
                    </header>

                    {debugIA.regras_apriori.length === 0 ? (
                      <p className="text-[13px] leading-[19px] italic text-[var(--on-surface-variant)]">
                        Nenhuma regra adicional ativada para a combinação atual
                        de sintomas.
                      </p>
                    ) : (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                        {debugIA.regras_apriori.map((regra, idx) => (
                          <div
                            key={idx}
                            className="bg-[var(--surface-container-low)] border border-[var(--outline-variant)] rounded-[8px] p-2.5 flex flex-col justify-between gap-1.5"
                          >
                            <div className="font-mono-tabular text-[12px] leading-[16px] text-[var(--on-surface)]">
                              <span className="text-[var(--secondary)] font-semibold">
                                SE{" "}
                              </span>
                              {regra.antecedente.join(" + ")}
                              <span className="text-[var(--primary)] font-semibold">
                                {" "}
                                → ENTÃO{" "}
                              </span>
                              {regra.consequente.join(" + ")}
                            </div>
                            <div className="flex items-center gap-4 font-mono-tabular text-[12px] leading-[16px] text-[var(--on-surface-variant)]">
                              <span>
                                Suporte:{" "}
                                <strong className="text-[var(--on-surface)]">
                                  {(regra.suporte * 100).toFixed(1)}%
                                </strong>
                              </span>
                              <span>
                                Confiança:{" "}
                                <strong className="text-[var(--success)]">
                                  {(regra.confianca * 100).toFixed(1)}%
                                </strong>
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </article>
                )}

                {/* ESTÁGIO 4: TABELA Q-LEARNING AO VIVO */}
                {(abaAtiva === "todos" || abaAtiva === "qtable") && (
                  <article className="bg-[var(--surface-container-lowest)] border border-[var(--outline-variant)] rounded-[10px] p-4 flex flex-col gap-3">
                    <header className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--outline-variant)] pb-1.5">
                      <div className="flex flex-col">
                        <h3 className="text-[16px] leading-[22px] font-semibold text-[var(--on-surface)]">
                          4. Aprendizagem por Reforço — Tabela Q(s, a)
                        </h3>
                        <p className="font-mono-tabular text-[12px] leading-[16px] text-[var(--on-surface-variant)]">
                          Q(s,a) ← (1 - α)Q(s,a) + α[r + γ max Q(t,a&apos;)] com
                          α=0.1
                        </p>
                      </div>

                      {debugIA.recomendacao && (
                        <span className="text-[12px] leading-[16px] tracking-[0.2px] font-semibold bg-[var(--secondary-container)] text-[var(--on-secondary-container)] rounded-[8px] px-2.5 py-1">
                          Escolhido: {debugIA.recomendacao.produto.nome} (
                          {debugIA.recomendacao.modo})
                        </span>
                      )}
                    </header>

                    {/* Banner de Reforço Aplicado */}
                    {debugIA.atualizacao_q && (
                      <div
                        className={`rounded-[8px] p-2.5 text-[13px] leading-[19px] flex items-center gap-2 ${
                          debugIA.atualizacao_q.recompensa > 0
                            ? "bg-[var(--success-container)] text-[var(--on-success-container)]"
                            : "bg-[var(--error-container)] text-[var(--on-error-container)]"
                        }`}
                      >
                        <span
                          className="material-symbols-outlined text-[18px] shrink-0"
                          aria-hidden="true"
                        >
                          {debugIA.atualizacao_q.recompensa > 0
                            ? "check_circle"
                            : "bolt"}
                        </span>
                        <span>
                          <strong>
                            Reforço aplicado (r ={" "}
                            {debugIA.atualizacao_q.recompensa > 0 ? "+1" : "-1"}
                            ):
                          </strong>{" "}
                          Valor Q atualizado de{" "}
                          <code className="font-mono-tabular text-[12px]">
                            {debugIA.atualizacao_q.q_anterior}
                          </code>{" "}
                          para{" "}
                          <strong className="font-mono-tabular text-[12px] underline">
                            {debugIA.atualizacao_q.q_novo}
                          </strong>
                        </span>
                      </div>
                    )}

                    {/* Colunas de Estados da Tabela Q */}
                    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-2">
                      {Object.entries(debugIA.q_table).map(
                        ([estado, acoes]) => {
                          const etapaAtiva =
                            debugIA.recomendacao?.etapa === estado;

                          return (
                            <div
                              key={estado}
                              className={`rounded-[8px] border p-2.5 flex flex-col gap-1.5 ${
                                etapaAtiva
                                  ? "bg-[var(--secondary-container)] border-[var(--secondary)]"
                                  : "bg-[var(--surface-container-low)] border-[var(--outline-variant)]"
                              }`}
                            >
                              <div
                                className={`font-mono-tabular text-[12px] leading-[16px] font-semibold border-b border-[var(--outline-variant)] pb-1 ${
                                  etapaAtiva
                                    ? "text-[var(--on-secondary-container)]"
                                    : "text-[var(--on-surface)]"
                                }`}
                              >
                                {estado}
                              </div>

                              <div className="flex flex-col gap-1">
                                {Object.entries(acoes).map(([prodId, qVal]) => {
                                  const prodEscolhido =
                                    debugIA.recomendacao?.produto.id === prodId;
                                  return (
                                    <div
                                      key={prodId}
                                      className={`flex items-center justify-between gap-1 text-[13px] leading-[19px] px-1.5 py-0.5 rounded-[4px] ${
                                        prodEscolhido
                                          ? "bg-[var(--surface-container-lowest)] text-[var(--on-surface)] font-semibold"
                                          : etapaAtiva
                                            ? "text-[var(--on-secondary-container)]"
                                            : "text-[var(--on-surface-variant)]"
                                      }`}
                                    >
                                      <span className="truncate">
                                        {NOMES_PRODUTOS[prodId] || prodId}
                                      </span>
                                      <span
                                        className={`font-mono-tabular text-[12px] leading-[16px] shrink-0 ${
                                          qVal > 0
                                            ? "text-[var(--success)]"
                                            : qVal < 0
                                              ? "text-[var(--error)]"
                                              : ""
                                        }`}
                                      >
                                        {qVal.toFixed(3)}
                                      </span>
                                    </div>
                                  );
                                })}
                              </div>
                            </div>
                          );
                        },
                      )}
                    </div>
                  </article>
                )}
              </>
            )}
          </aside>
        )}
      </main>
    </div>
  );
}
