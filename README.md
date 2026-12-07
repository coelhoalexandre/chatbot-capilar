# Agente Especialista Capilar — Chatbot com IA Simbólica e Aprendizagem

Sistema web de recomendação de cuidados e produtos capilares desenvolvido para a disciplina de **Inteligência Artificial** (Ciência da Computação — UESC).

O projeto combina uma interface conversacional em **Next.js** com um motor de decisão em **Python puro** (sem bibliotecas prontas de Machine Learning), onde um Modelo de Linguagem (**Gemini**) atua exclusivamente como **Sensor** (interpretação da linguagem natural) e **Atuador** (geração da resposta), enquanto todo o raciocínio matemático ocorre nos algoritmos clássicos da disciplina.

---

## O que o projeto faz

1. **Triagem Conversacional com Memória (Agente Reativo com Estados):** Mantém uma checklist interna de 6 características capilares (`RESSECAMENTO`, `POROSIDADE`, `QUEBRA`, `INELASTICIDADE`, `FRIZZ` e `ASPEREZA`, em escala de `0` a `5`) aliada a uma janela deslizante das últimas `10` mensagens trocadas. Cada valor do estado carrega também a **origem** (`observado`, `regra_incremental` ou `apriori`), o que permite uma política de atualização em que **observações do usuário sempre vencem** e **inferências apenas elevam** o valor — nunca rebaixam um sintoma já estabelecido. Enquanto não houver sintomas suficientes (mínimo 2), o agente faz perguntas direcionadas.

2. **Regras de Domínio e Incrementais (piso de qualidade):** Antes de qualquer inferência estatística, o sistema aplica regras curadas por especialista:
   - **Implicações binárias:** `INELASTICIDADE >= 1 → QUEBRA >= 1`; `INELASTICIDADE >= 3 → QUEBRA >= 3`; `RESSECAMENTO >= 3 → POROSIDADE <= 3`; `QUEBRA >= 1 ou POROSIDADE >= 1 → FRIZZ >= 1`.
   - **Proporcionalidade:** `QUEBRA = 1 + max(0, INELASTICIDADE - 1)` (limitado a 5), de modo que `INELASTICIDADE=4` implica `QUEBRA=4` e `INELASTICIDADE=5` implica `QUEBRA=5`. O mesmo vale para `QUEBRA → FRIZZ` e `POROSIDADE → FRIZZ`.

   Essas regras garantem que o sistema nunca viole o conhecimento de domínio, independentemente do que o LLM ou o Apriori digam.

3. **Diagnóstico de Perfil (K-Means):** Classifica o cabelo do usuário em um dos 4 grupos (clusters) treinados sobre a base `cabelos.csv` utilizando distância Euclidiana parcial (considerando apenas os atributos já investigados) e identifica a intensidade de rotina recomendada (`NUTRIR`, `REPARAR` ou `ACIDIFICAR`, de `0` a `5`, via `tratamentos.csv`). O K-Means só é calculado quando há **pelo menos 2 sintomas** no estado; caso contrário, é marcado como ignorado.

4. **Descoberta de Padrões (Apriori-Tid):** Minera regras de associação (`SE ... ENTÃO ...`) por meio de listas de transações (TidLists) e interseção de conjuntos. Cada característica é discretizada em **faixas** (`>=1`, `>=2`, ..., `>=5`) em vez de níveis categóricos, permitindo capturar relações monotônicas do tipo "quanto mais X, mais Y". As regras são usadas para inferir sintomas faltantes (sempre **elevando** o valor, nunca reduzindo) e para sugerir sintomas a perguntar na triagem.

5. **Recomendação Adaptativa (Q-Learning):** Seleciona o produto cosmético ideal dentro de cada etapa prioritária usando política ε-greedy (`ε = 0.15`) e atualiza a utilidade `Q(s,a)` ao vivo conforme o feedback positivo (`+1`) ou negativo (`-1`) do usuário no chat. Quando a rotina tem **mais de uma etapa** acima do limiar (`2.5`), o Q-Learning escolhe **um produto por etapa** (até 3), e o feedback é aplicado a **todos** os produtos recomendados naquela rodada.

6. **Modo Dúvida (RAG Simples):** Quando o usuário faz uma pergunta conceitual (`"o que é porosidade?"`, `"para que serve acidificação?"`) e há conhecimento relevante na base `conhecimento.json`, o sistema responde usando **exclusivamente** os trechos curados — sem recomendar produtos e sem fazer perguntas de triagem.

7. **Painel Raio-X em Tempo Real:** A interface web exibe lado a lado o chat e os 4 painéis internos dos algoritmos funcionando a cada mensagem (checklist + origem, K-Means, regras Apriori, recomendações, tabela Q).

---

## Estrutura do Repositório

```text
chatbot-capilar/
├── backend/
│   ├── data/
│   │   ├── cabelos.csv              # Base de características capilares (0 a 5)
│   │   ├── tratamentos.csv          # Base de intensidade de rotina (0 a 5)
│   │   ├── catalogo_produtos.json   # Catálogo de produtos por etapa de rotina
│   │   ├── conhecimento.json        # Base de conceitos capilares (RAG simples)
│   │   ├── q_table.json             # Tabela Q(s, a) persistida em disco
│   │   └── sessoes.json             # Estado e histórico das sessões ativas (ignorado no Git)
│   ├── dados.py                     # Leitura e junção relacional dos CSVs pelo ID
│   ├── agente.py                    # Agente Reativo com Estados + janela de 10 mensagens + origem
│   ├── conhecimento.py              # Carregamento e busca por termos na base de conceitos
│   ├── kmeans.py                    # Implementação do K-Means em Python puro
│   ├── apriori_tid.py               # Implementação do Apriori-Tid em Python puro (faixas)
│   ├── q_learning.py                # Implementação do Q-Learning em Python puro
│   ├── llm_gemini.py                # Sensor e Atuador via API do Gemini
│   └── main.py                      # API REST com FastAPI
├── frontend/
│   └── src/app/page.tsx             # Interface Split View (Chat + Raio-X da IA) em Next.js
├── DOCS.md                          # Documentação técnica e matemática detalhada do backend
├── .gitignore
└── README.md
