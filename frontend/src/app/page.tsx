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

  const sintomasPreenchidos = debugIA
    ? Object.values(debugIA.checklist).filter((v) => v !== null).length
    : 0;
  const qtdMemoria5 = debugIA ? debugIA.historico_5_mensagens.length : 0;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* CABEÇALHO SUPERIOR */}
      <header className="border-b border-slate-800 bg-slate-900/80 px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-bold text-white tracking-tight">
            Consultora Especialista Capilar
          </h1>
          <p className="text-xs text-slate-400">
            Análise personalizada de rotina e recomendação de produtos
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            onClick={() => setMostrarDetalhes((prev) => !prev)}
            className={`text-xs border px-3 py-1.5 rounded-lg transition cursor-pointer flex items-center gap-1.5 ${
              mostrarDetalhes
                ? "bg-sky-500/20 border-sky-500/50 text-sky-300"
                : "bg-slate-800/80 hover:bg-slate-800 border-slate-700 text-slate-300"
            }`}
            title="Exibir ou ocultar o funcionamento interno dos algoritmos"
          >
            <span className="font-mono text-[11px]">&lt;/&gt;</span>
            {mostrarDetalhes
              ? "Ocultar detalhes técnicos"
              : "Detalhes técnicos"}
          </button>

          <button
            onClick={iniciarNovaSessao}
            className="text-xs bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 px-3 py-1.5 rounded-lg transition cursor-pointer"
          >
            Nova Consulta
          </button>
        </div>
      </header>

      {/* CORPO PRINCIPAL: CENTRALIZADO POR PADRÃO OU DIVIDIDO QUANDO DETALHES ESTÃO VISÍVEIS */}
      <main
        className={`flex-1 gap-4 p-4 w-full mx-auto transition-all ${
          mostrarDetalhes
            ? "grid grid-cols-1 lg:grid-cols-12 max-w-[1600px]"
            : "flex flex-col max-w-3xl"
        }`}
      >
        {/* ================================================================
            ÁREA DE CONVERSA
           ================================================================ */}
        <section
          className={`${
            mostrarDetalhes ? "lg:col-span-5" : "w-full"
          } bg-slate-900 border border-slate-800 rounded-xl flex flex-col h-[calc(100vh-5.5rem)] overflow-hidden`}
        >
          {/* Barra Superior do Chat */}
          <div className="px-4 py-2.5 bg-slate-800/60 border-b border-slate-800 flex items-center justify-between text-xs">
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
              <span className="text-slate-200 font-medium">
                Atendimento Online
              </span>
            </div>

            {mostrarDetalhes && (
              <div className="flex items-center gap-2">
                <span
                  title="Sessão atual"
                  className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700 font-mono text-[11px]"
                >
                  {sessionId}
                </span>
                <span
                  title="Janela deslizante deque(maxlen=5)"
                  className="px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 border border-indigo-500/30"
                >
                  Memória: {qtdMemoria5}/5
                </span>
                <span
                  title="Atributos preenchidos na checklist interna"
                  className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                >
                  Checklist: {sintomasPreenchidos}/6
                </span>
              </div>
            )}
          </div>

          {/* Lista de Mensagens */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {mensagens.map((msg, idx) => (
              <div
                key={idx}
                className={`flex ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-line ${
                    msg.role === "user"
                      ? "bg-emerald-600 text-white rounded-br-sm"
                      : "bg-slate-800 text-slate-100 border border-slate-700 rounded-bl-sm"
                  }`}
                >
                  {msg.content}
                </div>
              </div>
            ))}

            {carregando && (
              <div className="flex justify-start">
                <div className="bg-slate-800 border border-slate-700 text-slate-400 text-xs px-4 py-2.5 rounded-2xl animate-pulse">
                  Analisando o que você me contou...
                </div>
              </div>
            )}

            {erroApi && (
              <div className="bg-red-950/70 border border-red-700 text-red-200 text-xs p-3 rounded-lg">
                <strong>Erro de conexão:</strong> {erroApi}. Verifique se o
                servidor está rodando na porta 8000.
              </div>
            )}

            <div ref={fimChatRef} />
          </div>

          {/* Botões Rápidos de Feedback quando há recomendação */}
          {debugIA?.recomendacao && !carregando && (
            <div className="px-4 py-2 bg-slate-800/70 border-t border-slate-800 flex items-center justify-between gap-2">
              <span className="text-xs text-slate-300 truncate">
                O que achou de{" "}
                <strong className="text-white">
                  {debugIA.recomendacao.produto.nome}
                </strong>
                ?
              </span>
              <div className="flex gap-2 shrink-0">
                <button
                  onClick={() =>
                    enviarMensagem(
                      "Gostei da recomendação, funcionou muito bem!",
                    )
                  }
                  className="text-xs bg-emerald-600/80 hover:bg-emerald-600 text-white px-2.5 py-1 rounded-md transition cursor-pointer"
                >
                  👍 Gostei
                </button>
                <button
                  onClick={() =>
                    enviarMensagem("Não gostei desse produto, não funcionou.")
                  }
                  className="text-xs bg-rose-600/80 hover:bg-rose-600 text-white px-2.5 py-1 rounded-md transition cursor-pointer"
                >
                  👎 Não deu certo
                </button>
              </div>
            </div>
          )}

          {/* Sugestões Rápidas no início da conversa */}
          {mensagens.length <= 2 && (
            <div className="px-4 py-2 border-t border-slate-800/80 bg-slate-900/90">
              <p className="text-[11px] text-slate-400 mb-1.5">
                Sugestões para começar:
              </p>
              <div className="flex flex-wrap gap-1.5">
                {EXEMPLOS_RAPIDOS.map((ex, i) => (
                  <button
                    key={i}
                    onClick={() => enviarMensagem(ex)}
                    disabled={carregando}
                    className="text-[11px] bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 px-2.5 py-1 rounded-full transition cursor-pointer disabled:opacity-50"
                  >
                    {ex}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Campo de Entrada */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              enviarMensagem();
            }}
            className="p-3 border-t border-slate-800 bg-slate-900 flex gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Conte como está o seu cabelo..."
              disabled={carregando || !sessionId}
              className="flex-1 bg-slate-950 border border-slate-700 focus:border-emerald-500 focus:outline-none rounded-lg px-3.5 py-2 text-sm text-white placeholder-slate-500"
            />
            <button
              type="submit"
              disabled={carregando || !input.trim() || !sessionId}
              className="bg-emerald-600 hover:bg-emerald-500 disabled:bg-slate-700 disabled:text-slate-500 text-white font-medium text-sm px-4 py-2 rounded-lg transition cursor-pointer"
            >
              Enviar
            </button>
          </form>
        </section>

        {/* ================================================================
            PAINEL DE DETALHES TÉCNICOS (OCULTO POR PADRÃO)
           ================================================================ */}
        {mostrarDetalhes && (
          <section className="lg:col-span-7 flex flex-col gap-4 overflow-y-auto lg:h-[calc(100vh-5.5rem)] pr-1">
            {!debugIA ? (
              <div className="flex-1 bg-slate-900/50 border border-dashed border-slate-800 rounded-xl flex flex-col items-center justify-center p-8 text-center">
                <p className="text-slate-300 font-medium mb-1">
                  Inspeção dos Algoritmos em Tempo Real
                </p>
                <p className="text-xs text-slate-500 max-w-md">
                  Envie uma mensagem no chat ao lado para acompanhar o
                  preenchimento do estado interno, o agrupamento K-Means, as
                  regras do Apriori-Tid e a Tabela Q(s,a).
                </p>
              </div>
            ) : (
              <>
                {/* LINHA 1: ESTADO DO AGENTE + K-MEANS */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* CARD 1: CHECKLIST INTERNA (AGENTE COM ESTADOS) */}
                  <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                    <div className="flex items-center justify-between mb-3">
                      <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-400">
                        1. Estado Interno (Checklist 0–5)
                      </h2>
                      <span className="text-[11px] text-slate-400">
                        Agente Reativo c/ Estados
                      </span>
                    </div>

                    <div className="space-y-2.5">
                      {CARACTERISTICAS_ORDEM.map((carac) => {
                        const valor = debugIA.checklist[carac];
                        const preenchido =
                          valor !== null && valor !== undefined;
                        const percentual = preenchido ? (valor / 5) * 100 : 0;

                        return (
                          <div key={carac}>
                            <div className="flex justify-between text-xs mb-1">
                              <span
                                className={
                                  preenchido
                                    ? "text-slate-200 font-medium"
                                    : "text-slate-500"
                                }
                              >
                                {carac}
                              </span>
                              <span
                                className={
                                  preenchido
                                    ? "text-emerald-400 font-bold"
                                    : "text-slate-600 italic"
                                }
                              >
                                {preenchido
                                  ? `${valor} / 5`
                                  : "Não investigado"}
                              </span>
                            </div>
                            <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-emerald-500 transition-all duration-300"
                                style={{ width: `${percentual}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* CARD 2: AGRUPAMENTO K-MEANS & ROTINA */}
                  <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
                    <div>
                      <div className="flex items-center justify-between mb-3">
                        <h2 className="text-xs font-bold uppercase tracking-wider text-sky-400">
                          2. Agrupamento K-Means (k=4)
                        </h2>
                        <span className="text-[11px] bg-sky-500/20 text-sky-300 px-2 py-0.5 rounded border border-sky-500/30">
                          Cluster {debugIA.kmeans.cluster_vencedor} Vencedor
                        </span>
                      </div>

                      <p className="text-[11px] text-slate-400 mb-2">
                        Distância Euclidiana aos centroides (menor = mais
                        próximo):
                      </p>
                      <div className="grid grid-cols-4 gap-2 mb-4">
                        {debugIA.kmeans.distancias.map((item) => {
                          const isVencedor =
                            item.cluster === debugIA.kmeans.cluster_vencedor;
                          return (
                            <div
                              key={item.cluster}
                              className={`p-2 rounded-lg border text-center ${
                                isVencedor
                                  ? "bg-sky-500/20 border-sky-400 text-white"
                                  : "bg-slate-950 border-slate-800 text-slate-400"
                              }`}
                            >
                              <div className="text-[10px] uppercase">
                                Grupo {item.cluster}
                              </div>
                              <div className="text-sm font-bold mt-0.5">
                                {item.distancia.toFixed(2)}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>

                    {/* Intensidade da Rotina (tratamentos.csv) */}
                    <div className="border-t border-slate-800 pt-3">
                      <p className="text-[11px] text-slate-400 mb-2">
                        Intensidade de Rotina do Cluster (0 = manter, 5 =
                        aumentar):
                      </p>
                      <div className="grid grid-cols-3 gap-2">
                        {Object.entries(debugIA.kmeans.intensidade_rotina).map(
                          ([etapa, nota]) => (
                            <div
                              key={etapa}
                              className="bg-slate-950 border border-slate-800 rounded-lg p-2 text-center"
                            >
                              <div className="text-[10px] text-slate-400">
                                {etapa}
                              </div>
                              <div className="text-sm font-bold text-sky-300">
                                {nota.toFixed(2)}
                              </div>
                            </div>
                          ),
                        )}
                      </div>
                    </div>
                  </div>
                </div>

                {/* LINHA 2: REGRAS DE ASSOCIAÇÃO (APRIORI-TID) */}
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                  <div className="flex items-center justify-between mb-2">
                    <h2 className="text-xs font-bold uppercase tracking-wider text-purple-400">
                      3. Regras de Associação (Apriori-Tid)
                    </h2>
                    <span className="text-[11px] text-slate-400">
                      Interseção de TidLists (Suporte & Confiança)
                    </span>
                  </div>

                  {debugIA.regras_apriori.length === 0 ? (
                    <p className="text-xs text-slate-500 italic">
                      Nenhuma regra adicional ativada para a combinação atual de
                      sintomas.
                    </p>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                      {debugIA.regras_apriori.map((regra, idx) => (
                        <div
                          key={idx}
                          className="bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs flex flex-col justify-between"
                        >
                          <div className="text-slate-200">
                            <span className="text-purple-400 font-semibold">
                              SE{" "}
                            </span>
                            {regra.antecedente.join(" + ")}
                            <span className="text-emerald-400 font-semibold">
                              {" "}
                              → ENTÃO{" "}
                            </span>
                            {regra.consequente.join(" + ")}
                          </div>
                          <div className="flex gap-3 mt-1.5 text-[11px] text-slate-400">
                            <span>
                              Suporte:{" "}
                              <strong className="text-slate-200">
                                {(regra.suporte * 100).toFixed(1)}%
                              </strong>
                            </span>
                            <span>
                              Confiança:{" "}
                              <strong className="text-emerald-400">
                                {(regra.confianca * 100).toFixed(1)}%
                              </strong>
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* LINHA 3: TABELA Q-LEARNING AO VIVO */}
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                    <div>
                      <h2 className="text-xs font-bold uppercase tracking-wider text-amber-400">
                        4. Aprendizagem por Reforço — Tabela Q(s, a)
                      </h2>
                      <p className="text-[11px] text-slate-400">
                        Q(s,a) ← (1 - α)Q(s,a) + α[r + γ max Q(t,a&apos;)] com
                        α=0.1
                      </p>
                    </div>

                    {debugIA.recomendacao && (
                      <span className="text-[11px] bg-amber-500/20 text-amber-300 border border-amber-500/30 px-2.5 py-1 rounded">
                        Escolhido:{" "}
                        <strong>{debugIA.recomendacao.produto.nome}</strong> (
                        {debugIA.recomendacao.modo})
                      </span>
                    )}
                  </div>

                  {debugIA.atualizacao_q && (
                    <div
                      className={`mb-3 p-2.5 rounded-lg border text-xs flex items-center justify-between ${
                        debugIA.atualizacao_q.recompensa > 0
                          ? "bg-emerald-950/60 border-emerald-500/50 text-emerald-200"
                          : "bg-rose-950/60 border-rose-500/50 text-rose-200"
                      }`}
                    >
                      <span>
                        <strong>
                          Reforço Aplicado (r ={" "}
                          {debugIA.atualizacao_q.recompensa > 0 ? "+1" : "-1"}):
                        </strong>{" "}
                        Valor Q atualizado de{" "}
                        <code>{debugIA.atualizacao_q.q_anterior}</code> para{" "}
                        <strong className="underline">
                          {debugIA.atualizacao_q.q_novo}
                        </strong>
                      </span>
                    </div>
                  )}

                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    {Object.entries(debugIA.q_table).map(([estado, acoes]) => {
                      const etapaAtiva = debugIA.recomendacao?.etapa === estado;

                      return (
                        <div
                          key={estado}
                          className={`rounded-lg border p-2.5 ${
                            etapaAtiva
                              ? "bg-amber-500/10 border-amber-500/50"
                              : "bg-slate-950 border-slate-800"
                          }`}
                        >
                          <div className="text-[11px] font-bold text-slate-300 mb-2 border-b border-slate-800 pb-1">
                            {estado}
                          </div>
                          <div className="space-y-1.5">
                            {Object.entries(acoes).map(([prodId, qVal]) => {
                              const prodEscolhido =
                                debugIA.recomendacao?.produto.id === prodId;
                              return (
                                <div
                                  key={prodId}
                                  className={`flex items-center justify-between text-[11px] px-1.5 py-1 rounded ${
                                    prodEscolhido
                                      ? "bg-amber-500/25 text-amber-200 font-semibold"
                                      : "text-slate-400"
                                  }`}
                                >
                                  <span className="truncate pr-1">
                                    {NOMES_PRODUTOS[prodId] || prodId}
                                  </span>
                                  <span
                                    className={`font-mono ${
                                      qVal > 0
                                        ? "text-emerald-400"
                                        : qVal < 0
                                          ? "text-rose-400"
                                          : "text-slate-400"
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
                    })}
                  </div>
                </div>
              </>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
