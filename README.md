# Agente Especialista Capilar — Chatbot com IA Simbólica e Aprendizagem

Sistema web de recomendação de cuidados e produtos capilares desenvolvido para a disciplina de **Inteligência Artificial** (Ciência da Computação — UESC).

O projeto combina uma interface conversacional em **Next.js** com um motor de decisão em **Python puro** (sem bibliotecas prontas de Machine Learning), onde um Modelo de Linguagem (**Gemini**) atua exclusivamente como **Sensor** (interpretação da linguagem natural) e **Atuador** (geração da resposta), enquanto todo o raciocínio matemático ocorre nos algoritmos clássicos da disciplina.

---

## O que o projeto faz

1. **Triagem Conversacional com Memória (`Agente Reativo com Estados`):** Mantém uma checklist interna de 6 características capilares (`RESSECAMENTO`, `POROSIDADE`, `QUEBRA`, `INELASTICIDADE`, `FRIZZ` e `ASPEREZA`, em escala de `0` a `5`) aliada a uma janela deslizante das últimas mensagens trocadas. Enquanto não houver sintomas suficientes, o agente faz perguntas direcionadas. Cada valor no estado carrega sua **origem** (`observado`, `regra_incremental`, `apriori`), permitindo que a política de atualização diferencie observação de inferência: observações podem reduzir um valor, inferências apenas elevam.

2. **Regras de Domínio e Incrementais (Piso de Qualidade):** Antes de qualquer algoritmo estatístico, um conjunto de regras curadas por especialista garante implicações capilares óbvias, como `INELASTICIDADE ≥ 1 → QUEBRA ≥ 1` e `RESSECAMENTO ≥ 3 → POROSIDADE ≤ 3`. Regras incrementais aplicam proporcionalidade (`QUEBRA = 1 + max(0, INELASTICIDADE − 1)`, limitado a 5), garantindo que o sistema nunca viole o conhecimento de domínio.

3. **Diagnóstico de Perfil (`K-Means`):** Classifica o cabelo do usuário em um dos 4 grupos (clusters) treinados sobre a base `cabelos.csv` utilizando distância Euclidiana parcial (considerando apenas os atributos já investigados) e identifica a intensidade de rotina recomendada (`NUTRIR`, `REPARAR` ou `ACIDIFICAR`, de `0` a `5`, via `tratamentos.csv`). O K-Means só é consultado quando há ao menos 2 sintomas preenchidos e o modo é de recomendação.

4. **Descoberta de Padrões (`Apriori-Tid`):** Minera regras de associação (`SE ... ENTÃO ...`) por meio de listas de transações (TidLists) e interseção de conjuntos. As características são discretizadas em **faixas** (`>=1`, `>=2`, ..., `>=5`), permitindo capturar relações monotônicas como `INELASTICIDADE_>=3 → QUEBRA_>=2`. As regras são usadas para inferir sintomas faltantes (sempre elevando, nunca reduzindo) e para enriquecer o contexto da triagem.

5. **Recomendação Adaptativa (`Q-Learning`):** Seleciona os produtos cosméticos ideais dentro das etapas prioritárias usando política ε-greedy e atualiza a utilidade `Q(s,a)` ao vivo conforme o feedback positivo (`+1`) ou negativo (`−1`) do usuário no chat. O sistema pode recomendar **1 a 3 produtos** por consulta: a etapa principal sempre entra; as secundárias só entram se sua intensidade atingir o limiar configurável (`2.5`). Todos os produtos recomendados recebem a mesma recompensa no feedback.

6. **Base de Conhecimento Conceitual (`conhecimento.json`):** Uma base curada de verbetes sobre conceitos capilares (porosidade, frizz, acidificação, hidratação, etc.) é consultada por busca textual. Quando o usuário faz uma pergunta conceitual (detectada por `?` ou gatilhos como "o que é", "para que serve"), o sistema responde no modo `duvida`, usando o verbete como fonte primária e evitando alucinações do LLM.

7. **Encerramento e Reabertura de Consulta:** Quando o usuário declara não ter queixas, o sistema recomenda um produto de manutenção e marca a consulta como encerrada. Mensagens seguintes são tratadas com despedida, a menos que o sensor detecte uma nova queixa — nesse caso, a consulta é reaberta com o estado zerado.

8. **Painel Raio-X em Tempo Real:** A interface web exibe lado a lado o chat e os painéis internos dos algoritmos funcionando a cada mensagem: estado interno, origem de cada valor, K-Means, regras Apriori, recomendações, tabela Q e conhecimento relevante.

---

## Estrutura do Repositório

```text
chatbot-capilar/
├── backend/
│   ├── data/
│   │   ├── cabelos.csv              # Base de características capilares (0 a 5)
│   │   ├── tratamentos.csv          # Base de intensidade de rotina (0 a 5)
│   │   ├── catalogo_produtos.json   # Catálogo de produtos por etapa de rotina
│   │   ├── conhecimento.json        # Base de conhecimento conceitual
│   │   ├── q_table.json             # Tabela Q(s, a) persistida em disco
│   │   └── sessoes.json             # Estado e histórico das sessões (ignorado no Git)
│   ├── dados.py                     # Leitura e junção relacional dos CSVs pelo ID
│   ├── agente.py                    # Agente Reativo com Estados + origem + memória
│   ├── conhecimento.py              # Carregamento e busca na base de conhecimento
│   ├── kmeans.py                    # Implementação do K-Means em Python puro
│   ├── apriori_tid.py               # Implementação do Apriori-Tid em Python puro
│   ├── q_learning.py                # Implementação do Q-Learning em Python puro
│   ├── llm_gemini.py                # Sensor e Atuador via API do Gemini
│   └── main.py                      # API REST com FastAPI
├── frontend/
│   └── src/app/page.tsx             # Interface Split View (Chat + Raio-X da IA) em Next.js
├── DOCS.md                          # Documentação técnica e matemática detalhada do backend
├── .gitignore
└── README.md
```

---

## Pré-requisitos

- **Python 3.10+**
- **Node.js 18+** e **npm**
- Uma chave gratuita de API do Google AI Studio (`GEMINI_API_KEY`), obtida em [aistudio.google.com/api-keys](https://aistudio.google.com/api-keys).

---

## Como Executar o Projeto

Para rodar o sistema completo, utilize **dois terminais** simultaneamente (um para o backend Python e outro para o frontend Next.js).

### 1. Iniciar o Backend (FastAPI + Python Puro)

No primeiro terminal, acesse a pasta `backend`, crie o ambiente virtual, instale as dependências e inicie o servidor:

**Windows (PowerShell):**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install fastapi uvicorn pydantic google-genai filelock
$env:GEMINI_API_KEY="SUA_CHAVE_AQUI"
uvicorn main:app --reload --port 8000
```

**Linux / macOS:**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn pydantic google-genai filelock
export GEMINI_API_KEY="SUA_CHAVE_AQUI"
uvicorn main:app --reload --port 8000
```

O servidor estará ativo em `http://localhost:8000`.

### 2. Iniciar o Frontend (Next.js)

No segundo terminal, acesse a pasta `frontend`, instale os pacotes e inicie a aplicação web:

```bash
cd frontend
npm install
npm run dev
```

Abra o navegador em **[http://localhost:3000](http://localhost:3000)**.

---

## Roteiro de Uso e Demonstração

1. **Triagem Inicial:** Envie uma queixa parcial no chat, como _"Meu cabelo está muito ressecado"_. Observe no painel direito o **Estado Interno** preencher `RESSECAMENTO = 5/5` enquanto o agente pergunta sobre outros sintomas antes de fechar o diagnóstico.

2. **Inferência Controlada:** Diga _"Também sinto ele bastante poroso e quebrando um pouco"_. Veja a checklist atualizar, as **regras de domínio** e o **Apriori-Tid** inferirem sintomas correlacionados (como `FRIZZ` a partir de `POROSIDADE`), e o painel exibir a origem de cada valor (`observado`, `regra_incremental` ou `apriori`).

3. **Diagnóstico Completo:** Com ao menos 2 sintomas, o **K-Means** aponta o cluster vencedor e a intensidade da rotina. O sistema seleciona 1 a 3 etapas prioritárias (principal + secundárias acima do limiar `2.5`) e o **Q-Learning** escolhe um produto por etapa.

4. **Aprendizagem por Reforço ao Vivo:** Abaixo da recomendação, clique em **👎 Não deu certo (−1)** ou **👍 Gostei (+1)** (ou envie o feedback por texto). Observe no painel **Tabela Q(s, a)** o valor de **cada produto recomendado** ser recalculado pela equação de atualização do Q-Learning, e o agente adaptar sua próxima recomendação. A checklist permanece congelada durante o feedback — só o Q-Learning reage.

5. **Dúvida Conceitual:** Pergunte _"O que é porosidade?"_ ou _"Para que serve acidificação?"_. O sistema entra no modo `duvida` e responde usando o verbete do `conhecimento.json` como fonte primária, sem recomendar produtos.

6. **Manutenção e Encerramento:** Diga _"Não tenho queixas"_. O sistema recomenda um produto de manutenção, marca a consulta como encerrada e responde com despedida nas mensagens seguintes. Se você relatar uma nova queixa depois, a consulta é reaberta com o estado zerado.

7. **Reiniciar Demonstração:** Clique em **Nova Sessão (Zerar Estado)** no canto superior direito para limpar a checklist e iniciar uma nova consulta do zero.

---

## Decisões de Projeto

- **LLM apenas como Sensor e Atuador:** O Gemini nunca decide a recomendação. Ele interpreta a mensagem (extraindo sintomas e intenção) e gera a resposta em linguagem natural. Todo o raciocínio (inferência, classificação, escolha de produto) é feito pelos algoritmos clássicos, garantindo determinismo e auditabilidade.
