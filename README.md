# Agente Especialista Capilar — Chatbot com IA Simbólica e Aprendizagem

Sistema web de recomendação de cuidados e produtos capilares desenvolvido para a disciplina de **Inteligência Artificial** (Ciência da Computação — UESC).

O projeto combina uma interface conversacional em **Next.js** com um motor de decisão em **Python puro** (sem bibliotecas prontas de Machine Learning), onde um Modelo de Linguagem (**Gemini**) atua exclusivamente como **Sensor** (interpretação da linguagem natural) e **Atuador** (geração da resposta), enquanto todo o raciocínio matemático ocorre nos algoritmos clássicos da disciplina.

---

## O que o projeto faz

1. **Triagem Conversacional com Memória (`Agente Reativo com Estados`):** Mantém uma _checklist_ interna de 6 características capilares (`RESSECAMENTO`, `POROSIDADE`, `QUEBRA`, `INELASTICIDADE`, `FRIZZ` e `ASPEREZA`, em escala de `0` a `5`) aliada a uma janela deslizante das últimas `5` mensagens trocadas. Enquanto não houver sintomas suficientes, o agente faz perguntas direcionadas.
2. **Diagnóstico de Perfil (`K-Means`):** Classifica o cabelo do usuário em um dos 4 grupos (_clusters_) treinados sobre a base `cabelos.csv` utilizando distância Euclidiana parcial (considerando apenas os atributos já investigados) e identifica a intensidade de rotina recomendada (`NUTRIR`, `REPARAR` ou `ACIDIFICAR`, de `0` a `5`, via `tratamentos.csv`).
3. **Descoberta de Padrões (`Apriori-Tid`):** Minera regras de associação (`SE ... ENTÃO ...`) por meio de listas de transações (`TidLists`) e interseção de conjuntos, revelando sintomas correlacionados e etapas de tratamento associadas ao perfil.
4. **Recomendação Adaptativa (`Q-Learning`):** Seleciona o produto cosmético ideal dentro da etapa prioritária usando política $\epsilon$-greedy e atualiza a utilidade $Q(s,a)$ ao vivo conforme o feedback positivo (`+1`) ou negativo (`-1`) do usuário no chat.
5. **Painel Raio-X em Tempo Real:** A interface web exibe lado a lado o chat e os 4 painéis internos dos algoritmos funcionando a cada mensagem.

---

## Estrutura do Repositório

```text
chatbot-capilar/
├── backend/
│   ├── data/
│   │   ├── cabelos.csv              # Base de características capilares (0 a 5)
│   │   ├── tratamentos.csv         # Base de intensidade de rotina (0 a 5)
│   │   ├── catalogo_produtos.json  # Catálogo de produtos por etapa de rotina
│   │   ├── q_table.json            # Tabela Q(s, a) persistida em disco
│   │   └── sessoes.json            # Estado e histórico das sessões ativas (ignorado no Git)
│   ├── dados.py                    # Leitura e junção relacional dos CSVs pelo ID
│   ├── agente.py                   # Agente Reativo com Estados + janela de 5 mensagens
│   ├── kmeans.py                   # Implementação do K-Means em Python puro
│   ├── apriori_tid.py              # Implementação do Apriori-Tid em Python puro
│   ├── q_learning.py               # Implementação do Q-Learning em Python puro
│   ├── llm_gemini.py               # Sensor e Atuador via API do Gemini
│   └── main.py                     # API REST com FastAPI
├── frontend/
│   └── src/app/page.tsx            # Interface Split View (Chat + Raio-X da IA) em Next.js
├── DOCS.md                         # Documentação técnica e matemática detalhada do backend
├── .gitignore
└── README.md
```

---

## Pré-requisitos

- **Python 3.10+**
- **Node.js 18+** e **npm**
- Uma chave gratuita de API do Google AI Studio (`GEMINI_API_KEY`), obtida em [aistudio.google.com/api-keys](https://aistudio.google.com/api-keys)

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
pip install fastapi uvicorn pydantic google-genai
$env:GEMINI_API_KEY="SUA_CHAVE_AQUI"
uvicorn main:app --reload --port 8000
```

**Linux / macOS:**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn pydantic google-genai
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
2. **Diagnóstico Completo:** Responda com mais características, por exemplo: _"Também sinto ele bastante poroso e quebrando um pouco"_. Veja a checklist atualizar para `3/6`, o **K-Means** apontar o cluster vencedor e a intensidade da rotina, e o **Apriori-Tid** exibir as regras de associação ativadas.
3. **Aprendizagem por Reforço ao Vivo:** Abaixo da recomendação do produto, clique em **👎 Não deu certo (-1)** ou **👍 Gostei (+1)** (ou envie o feedback por texto). Observe no painel **Tabela Q(s, a)** o valor do produto ser recalculado imediatamente pela equação de atualização do Q-Learning e o agente adaptar sua próxima recomendação.
4. **Reiniciar Demonstração:** Clique em **Nova Sessão (Zerar Estado)** no canto superior direito para limpar a checklist e iniciar uma nova consulta do zero.
