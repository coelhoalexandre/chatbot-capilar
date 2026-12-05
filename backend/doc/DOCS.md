# Documentação Técnica e Acadêmica — Backend de IA (Chatbot Capilar)

Este documento consolida a arquitetura, os fundamentos teóricos da disciplina de Inteligência Artificial e a implementação em **Python puro** do backend do sistema de análise e recomendação capilar, seguido das instruções de execução e integração via API REST.

---

## 1. Visão Geral da Arquitetura de Inteligência Artificial

O sistema foi projetado seguindo a arquitetura de um **Agente Reativo com Estados** acoplado a um **Agente com Aprendizagem**. O princípio central do projeto é **não delegar a tomada de decisão a um Modelo de Linguagem (LLM)**:

1. **Sensores (`backend/llm_gemini.py`):** O modelo `gemini-3.5-flash-lite` atua exclusivamente como tradutor de entrada, convertendo a fala livre do usuário em atributos estruturados (`0` a `5`) ou sinais de recompensa (`+1` ou `-1`).
2. **Núcleo de Decisão (`backend/agente.py`, `kmeans.py`, `apriori_tid.py`, `q_learning.py`):** Toda a lógica de memória, agrupamento de perfil, descoberta de padrões e seleção de produtos ocorre em **Python puro**, reproduzindo passo a passo os algoritmos dos slides da disciplina (sem `scikit-learn`, `pandas`, `numpy` ou `mlxtend`).
3. **Atuadores (`backend/llm_gemini.py`):** O Gemini recebe o resultado matemático produzido pelos algoritmos e redige uma resposta conversacional clara, empática e em texto simples (sem formatação Markdown ou asteriscos, garantindo exibição limpa na interface web).

### Mapa de Arquivos do Backend

```text
backend/
├── data/
│   ├── cabelos.csv              # 297 registros com 6 queixas capilares (notas 0 a 5)
│   ├── tratamentos.csv         # 300 registros com intensidade de rotina (0 a 5)
│   ├── catalogo_produtos.json  # 4 etapas de rotina x 3 produtos cosméticos cada
│   ├── q_table.json            # Persistência automática da tabela Q(s, a)
│   └── sessoes.json            # Persistência em disco do estado e memória das sessões
├── dados.py                    # Leitura e junção relacional dos CSVs pelo ID
├── agente.py                   # Agente Reativo com Estados + janela de 5 mensagens
├── kmeans.py                   # Algoritmo K-Means (Agrupamento) em Python puro
├── apriori_tid.py              # Algoritmo Apriori-Tid (Regras de Associação) em Python puro
├── q_learning.py               # Algoritmo Q-Learning (Aprendizagem por Reforço)
├── llm_gemini.py               # Módulos Sensor e Atuador via Structured Outputs
└── main.py                     # Orquestração do pipeline e exposição via FastAPI
```

---

## 2. Base de Dados e Semântica das Escalas (`backend/dados.py`)

O módulo `dados.py` lê os arquivos `cabelos.csv` e `tratamentos.csv` utilizando apenas a biblioteca nativa `csv` e realiza a junção interna (*inner join*) pela chave `ID`:

* **Atributos de Entrada (`cabelos.csv` — escala $0$ a $5$):** Medem a severidade de cada queixa no cabelo do usuário (`RESSECAMENTO`, `POROSIDADE`, `QUEBRA`, `INELASTICIDADE`, `FRIZZ`, `ASPEREZA`), onde $0$ significa ausência da queixa e $5$ significa grau extremo.
* **Atributos de Rotina (`tratamentos.csv` — escala $0$ a $5$):** Medem o quanto o usuário precisa **intensificar cada etapa na sua rotina capilar** (`NUTRIR`, `REPARAR`, `ACIDIFICAR`):
  * Nota **$0$ ou $1$**: Não há necessidade de alterar a rotina atual (ex.: o registro `ID 3`, que possui apenas nota $1$ em porosidade e aspereza e $0$ nas demais queixas, apresenta nota $0$ em todos os tratamentos).
  * Nota **$5$**: Necessidade de aumentar drasticamente aquela etapa na rotina.

---

## 3. Algoritmos e Conceitos de IA Implementados

### 3.1. Agente Reativo com Estados e Memória Conversacional
* **Localização:** `backend/agente.py` (classe `AgenteCapilarEstado`) e `backend/data/sessoes.json`.
* **Fundamento Teórico:** Como uma consulta capilar ocorre em um ambiente **parcialmente observável** (o usuário revela sintomas aos poucos ao longo da conversa), um Agente Reativo Simples falharia por olhar apenas para a percepção instantânea. Implementamos a função `atualizar_estado()` inspirada no diagrama de *Agentes Reativos com Estados* dos slides.
* **Como se apresenta em Python:**
  * **Estado Interno (`self.estado`):** Um dicionário Python atuando como *checklist* da sessão (`{caracteristica: int | None}`), inicializado com `None` para que o agente saiba exatamente quais sintomas ainda não foram investigados (`sintomas_faltantes()`).
  * **Memória de Curto Prazo (`self.historico`):** Uma fila circular `collections.deque(maxlen=5)` que retém as últimas 5 mensagens trocadas, garantindo fluidez conversacional e resolução de referências sem estourar o contexto.
  * **Persistência de Sessão (`to_dict` / `from_dict`):** A cada turno, o estado da sessão (checklist, histórico de 5 mensagens e `ultima_recomendacao`) é serializado em `backend/data/sessoes.json`, garantindo que reinicializações do servidor não apaguem o contexto da consulta nem o vínculo com o feedback do Q-Learning.
  * **Transição de Modo (`pronto_para_recomendar()`):** Enquanto menos de 2 sintomas estiverem preenchidos, o agente opera em **Modo Triagem**; a partir de 2 sintomas identificados, aciona o pipeline de recomendação.

---

### 3.2. Agrupamento com K-Means
* **Localização:** `backend/kmeans.py` (função `distancia_euclidiana` e classe `KMeansPuro`).
* **Fundamento Teórico:** Método de aprendizagem não supervisionada que particiona a base de treinamento em $K = 4$ grupos ($C_1, \dots, C_4$) minimizando a dissimilaridade em relação aos centros de gravidade (centroides) de cada grupo.
* **Como se apresenta em Python:**
  1. **Métrica de Dissimilaridade (`distancia_euclidiana`):** Implementa diretamente a fórmula geométrica $d(x, y) = \sqrt{\sum_{i} (x_i - y_i)^2}$ usando `math.sqrt` e laços nativos.
  2. **Treinamento (`treinar`):**
     * Sorteia $K$ registros iniciais da base como centroides usando `random.Random(semente)`.
     * Repete até a convergência (quando nenhum ponto muda de grupo): atribui cada cabelo ao centroide de menor distância Euclidiana e recalcula cada centroide pela média aritmética de seus membros.
     * Ao final, calcula a intensidade média de rotina (`NUTRIR`, `REPARAR`, `ACIDIFICAR`) associada a cada cluster.
  3. **Classificação Parcial (`classificar`):** Quando o usuário informa apenas um subconjunto de queixas (ex.: só *frizz* e *ressecamento*), o método filtra `indices_informados` e calcula a distância Euclidiana **apenas nas dimensões conhecidas**, evitando distorcer o diagnóstico com zeros artificiais nos campos ainda `None`.

---

### 3.3. Mineração de Regras de Associação com Apriori-Tid
* **Localização:** `backend/apriori_tid.py` (função `discretizar_nota` e classe `AprioriTidPuro`).
* **Fundamento Teórico:** Variante do Apriori apresentada nos slides que evita múltiplas varreduras completas no banco de dados ao associar cada item candidato à sua lista de identificadores de transação (**TidLists**).
* **Como se apresenta em Python:**
  1. **Discretização:** Converte as notas numéricas ($0$ a $5$) em itens categóricos (`0–1` $\rightarrow$ `BAIXO`, `2–3` $\rightarrow$ `MEDIO`, `4–5` $\rightarrow$ `ALTO`), gerando itens como `RESSECAMENTO_ALTO` ou `NUTRIR_ALTO`.
  2. **Construção das TidLists (`treinar`):** Mapeia cada item de tamanho 1 para um conjunto nativo `set[int]` contendo os `ID`s dos registros onde aquele item ocorre.
  3. **Geração de Candidatos por Igual Prefixo:** Ordena lexicograficamente os itemsets frequentes de tamanho $k-1$ e une pares que compartilham o mesmo prefixo (`c1[:-1] == c2[:-1]`). O suporte do novo candidato é obtido pela interseção direta de conjuntos em Python (`tids_c1 & tids_c2`), descartando candidatos abaixo de `suporte_min` ($15\%$).
  4. **Extração e Consulta de Regras (`consultar`):** Gera regras do tipo $\text{Antecedente} \rightarrow \text{Consequente}$ com $\text{Confiança} = \frac{\text{Suporte}(A \cup B)}{\text{Suporte}(A)} \ge 70\%$. Durante o chat, seleciona regras cujo antecedente está contido no perfil atual do usuário (`ant.issubset(itens_usuario)`) e cujo consequente revela uma característica ou tratamento ainda não mencionado.

---

### 3.4. Aprendizagem por Reforço com Q-Learning
* **Localização:** `backend/q_learning.py` (classe `QLearningPuro`) e `backend/data/catalogo_produtos.json`.
* **Fundamento Teórico:** Aprendizagem livre de modelo (*model-free*) que estima a utilidade $Q(s, a)$ de executar uma ação $a$ (recomendar um produto específico) estando em um estado $s$ (a etapa de rotina prioritária identificada pelo K-Means: `NUTRIR`, `REPARAR`, `ACIDIFICAR` ou `MANTER_ROTINA`).
* **Como se apresenta em Python:**
  1. **Tabela Q (`self.q_table`):** Dicionário aninhado persistido em `q_table.json`, inicializado com $0.0$ para todos os pares `(etapa, produto_id)`.
  2. **Política $\epsilon$-Greedy / Gerador de Problemas (`escolher_produto`):** Com probabilidade $1 - \epsilon$ ($85\%$), explota o produto de maior valor $Q(s, a)$ via `max(scores, key=scores.get)`. Com probabilidade $\epsilon$ ($15\%$), realiza exploração sorteando um produto alternativo para descobrir melhores opções.
  3. **Regra de Atualização (`atualizar_q`):** Quando o usuário aprova ($r = +1$) ou rejeita ($r = -1$) a recomendação no chat, o sistema aplica a equação exata dos slides ($\alpha = 0.1$, $\gamma = 0.5$):
     $$Q(s,a) \leftarrow (1 - \alpha) Q(s,a) + \alpha \left(r + \gamma \max_{a'} Q(t, a')\right)$$
     Como cada recomendação encerra o episódio daquela consulta ($\max_{a'} Q(t, a') = 0$), a fórmula atualiza imediatamente o peso do produto e salva em disco.

---

## 4. Funcionamento e Uso da API REST (`backend/main.py`)

O servidor utiliza **FastAPI** para expor o agente inteligente ao frontend (Next.js) ou a qualquer cliente HTTP.

### 4.1. Como Executar o Backend

1. **Instalar dependências:**
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate        # No Windows: .venv\Scripts\activate
   pip install fastapi uvicorn pydantic google-genai
   ```
2. **Configurar a chave da API do Gemini:**
   ```bash
   export GEMINI_API_KEY="sua_chave_aqui"   # No Windows PowerShell: $env:GEMINI_API_KEY="sua_chave_aqui"
   ```
3. **Iniciar o servidor:**
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   *(Na inicialização, `main.py` carrega os CSVs, treina o `KMeansPuro` e o `AprioriTidPuro` em memória e carrega `q_table.json` e `sessoes.json`.)*

### 4.2. Endpoint Principal: `POST /api/chat`

Processa um turno completo de interação (Sensor $\rightarrow$ Atualização de Estado / Q-Learning $\rightarrow$ K-Means + Apriori-Tid + Seleção Q-Learning $\rightarrow$ Atuador).

* **URL:** `http://localhost:8000/api/chat`
* **Corpo da Requisição (`application/json`):**
  ```json
  {
    "session_id": "sessao-professor-01",
    "mensagem": "Meu cabelo está muito ressecado, áspero e com bastante frizz."
  }
  ```
* **Corpo da Resposta (`200 OK`):**
  ```json
  {
    "resposta": "Identifiquei um quadro acentuado de ressecamento, aspereza e frizz...",
    "debug_ia": {
      "checklist": {
        "RESSECAMENTO": 4,
        "POROSIDADE": null,
        "QUEBRA": null,
        "INELASTICIDADE": null,
        "FRIZZ": 4,
        "ASPEREZA": 4
      },
      "historico_5_mensagens": [
        { "role": "user", "content": "Meu cabelo está muito ressecado..." },
        { "role": "assistant", "content": "Identifiquei um quadro acentuado..." }
      ],
      "kmeans": {
        "cluster_vencedor": 2,
        "distancias": [
          { "cluster": 0, "distancia": 4.12 },
          { "cluster": 1, "distancia": 3.45 },
          { "cluster": 2, "distancia": 1.18 },
          { "cluster": 3, "distancia": 5.02 }
        ],
        "intensidade_rotina": {
          "NUTRIR": 3.93,
          "REPARAR": 2.40,
          "ACIDIFICAR": 3.01
        },
        "centroide": {
          "RESSECAMENTO": 3.93,
          "POROSIDADE": 3.32,
          "QUEBRA": 2.50,
          "INELASTICIDADE": 1.13,
          "FRIZZ": 3.65,
          "ASPEREZA": 3.31
        }
      },
      "regras_apriori": [
        {
          "antecedente": ["RESSECAMENTO_ALTO"],
          "consequente": ["NUTRIR_ALTO"],
          "suporte": 0.232,
          "confianca": 1.0
        }
      ],
      "recomendacao": {
        "etapa": "NUTRIR",
        "produto": {
          "id": "nut_argan",
          "nome": "Máscara de Óleo de Argan Puro",
          "ativo": "Ácidos Graxos + Vitamina E"
        },
        "q_valor": 0.0,
        "modo": "explotacao"
      },
      "q_table": { "...": "..." },
      "atualizacao_q": null
    }
  }
  ```

### 4.3. Fluxo de Feedback para Demonstração ao Vivo

Para demonstrar o aprendizado do **Q-Learning** durante a apresentação, basta enviar na mesma `session_id` uma mensagem de aprovação ou rejeição (ou clicar nos botões rápidos do frontend) após uma recomendação:

```json
{
  "session_id": "sessao-professor-01",
  "mensagem": "Não gostei desse produto, não funcionou."
}
```
O Sensor classifica a intenção como `feedback_negativo` ($r = -1.0$), o `QLearningPuro` atualiza `q_table["NUTRIR"]["nut_argan"]` para `-0.1` e retorna o cálculo exato no campo `debug_ia.atualizacao_q`, fazendo com que a próxima consulta passe a priorizar o segundo produto da lista (`nut_karite`).